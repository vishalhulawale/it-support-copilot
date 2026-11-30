#!/usr/bin/env bash
# Deploy the gateway to Cloud Run. Run from the repo root in Git Bash:
#   bash gateway/deploy.sh setup    # once: runtime service account + IAM + access-key secret
#   bash gateway/deploy.sh deploy   # build (Cloud Build) + deploy a new revision
#   bash gateway/deploy.sh warm     # keep 1 instance warm (recording day: no cold start)
#   bash gateway/deploy.sh cool     # back to 0 instances when idle (stop paying for idle time)
#   bash gateway/deploy.sh url      # print the wss:// URL for the extension
#   bash gateway/deploy.sh key      # copy the access key (for the extension Settings) to the clipboard
# See docs/deploy.md for what each step creates and costs.
set -euo pipefail

# Settings from the repo-root .env (project, bucket, locations). Values are never printed.
set -a; source <(grep -E '^[A-Z_]+=' .env | tr -d '\r'); set +a
PROJECT="$GCP_PROJECT_ID"
REGION="${RUN_REGION:-us-central1}"      # close to the `us` Speech-to-Text and `global` Gemini endpoints
SERVICE="copilot-gateway"
SA_NAME="copilot-gateway"
SA="$SA_NAME@$PROJECT.iam.gserviceaccount.com"
SECRET="copilot-client-key"
BUCKET="${SEED_BUCKET#gs://}"; BUCKET="${BUCKET%/}"
G="gcloud --project=$PROJECT --quiet"

case "${1:-}" in
setup)
  # 1) Runtime identity (like an IAM role attached to a server): no key files anywhere.
  $G iam service-accounts describe "$SA" >/dev/null 2>&1 \
    || $G iam service-accounts create "$SA_NAME" --display-name="Support Voice Copilot gateway (Cloud Run)"
  # 2) Least privilege: only what the live path and the ticket approval use.
  for role in roles/speech.client roles/aiplatform.user roles/discoveryengine.editor roles/datastore.user; do
    $G projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$SA" --role="$role" \
      --condition=None --format=none
  done
  # Call notes are written to the KB bucket only.
  gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --project="$PROJECT" \
    --member="serviceAccount:$SA" --role=roles/storage.objectUser --format=none
  # 3) Access key the extension must send. Generated here, stored in Secret Manager, never printed.
  $G services enable secretmanager.googleapis.com
  if ! $G secrets describe "$SECRET" >/dev/null 2>&1; then
    python -c "import secrets; print(secrets.token_urlsafe(24), end='')" \
      | $G secrets create "$SECRET" --replication-policy=automatic --data-file=-
  fi
  $G secrets add-iam-policy-binding "$SECRET" --member="serviceAccount:$SA" \
    --role=roles/secretmanager.secretAccessor --format=none
  echo "setup done: $SA, secret $SECRET"
  ;;
deploy)
  # --source builds gateway/Dockerfile with Cloud Build and stores the image in Artifact Registry.
  # --timeout 3600: WebSocket calls are capped by the request timeout (default 5 min, max 60 min).
  # --no-cpu-throttling: CPU stays on after a response, so background work (KB import, metrics) finishes.
  $G run deploy "$SERVICE" --source gateway --region "$REGION" \
    --service-account "$SA" --allow-unauthenticated \
    --timeout 3600 --concurrency 20 --cpu 1 --memory 1Gi \
    --min-instances 0 --max-instances 2 --no-cpu-throttling \
    --set-env-vars "GCP_PROJECT_ID=$PROJECT,STT_LOCATION=$STT_LOCATION,VERTEX_LOCATION=$VERTEX_LOCATION,GE_LOCATION=$GE_LOCATION,SEED_BUCKET=$SEED_BUCKET,GE_APP_ID=$GE_APP_ID" \
    --set-secrets "CLIENT_KEY=$SECRET:latest"
  ;;
warm) $G run services update "$SERVICE" --region "$REGION" --min-instances 1 ;;
cool) $G run services update "$SERVICE" --region "$REGION" --min-instances 0 ;;
url)
  u=$($G run services describe "$SERVICE" --region "$REGION" --format='value(status.url)')
  echo "${u/https:/wss:}/ws/call"
  ;;
key)  # copied to the clipboard, never printed
  $G secrets versions access latest --secret "$SECRET" | clip.exe && echo "access key copied to clipboard" ;;
*) sed -n '2,9p' "$0"; exit 1 ;;
esac
