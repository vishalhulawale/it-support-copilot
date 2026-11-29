# Deploying the gateway to Cloud Run

Cloud Run runs our container and gives it an HTTPS/WSS URL; it scales to zero when unused.
Everything is scripted in `gateway/deploy.sh` (Git Bash, from the repo root).

| Step | Command | Creates | Cost |
|---|---|---|---|
| Once | `bash gateway/deploy.sh setup` | Service account `copilot-gateway` with least-privilege roles (below); Secret Manager secret `copilot-client-key` holding a random access key | Secret Manager: cents at most |
| Each release | `bash gateway/deploy.sh deploy` | Cloud Build builds `gateway/Dockerfile`; image in Artifact Registry (`cloud-run-source-deploy`); new Cloud Run revision of `copilot-gateway` in us-central1 | Build minutes inside the free 2,500/month |
| Recording day | `bash gateway/deploy.sh warm` … `cool` | min instances 1 → 0 | ≈ $0.07/hour while an instance runs; free tier covers ~66 h/month |
| Extension | `bash gateway/deploy.sh url` and `bash gateway/deploy.sh key` | Prints the `wss://…/ws/call` URL; copies the access key to the clipboard | – |

Prices checked 29 Nov 2026 (us-central1, instance-based billing: $0.000018/vCPU-s, $0.000002/GiB-s;
[Cloud Run pricing](https://cloud.google.com/run/pricing), [Cloud Build pricing](https://cloud.google.com/build/pricing)).

## Choices
- **Region us-central1**: next to the `us` Speech-to-Text and `global` Gemini endpoints we already use.
- **`--timeout 3600`**: Cloud Run caps a WebSocket by the request timeout (default 5 min, max 60 min).
  Calls longer than an hour would need a reconnect; demo calls are ~2 min.
- **`--no-cpu-throttling`** (instance-based billing): ticket approval and end-of-call metrics finish in
  background tasks after the response; with request-based billing their CPU would be throttled.
- **`--max-instances 2`, `--concurrency 20`**: caps spend; one instance easily handles a few calls.
- **`--allow-unauthenticated` + access key**: the extension can't do Google sign-in for a WebSocket, so the
  URL is public but the gateway ignores everything until the `start` message carries the right key
  (`CLIENT_KEY`, injected from Secret Manager). Audio before that never opens a (paid) STT stream.
  The ticket endpoints need the same key in the `X-Copilot-Key` header. The key travels inside the
  WebSocket message, not the URL, so it never appears in request logs.
- **No `.env` in the image**: settings come from `--set-env-vars`; Google credentials come from the
  service account (no key files).

## Runtime service account roles
| Role | Why |
|---|---|
| `roles/speech.client` | Chirp 3 streaming recognition |
| `roles/aiplatform.user` | Gemini on Vertex AI |
| `roles/discoveryengine.editor` | Knowledge search + importing call notes into `acme-kb` |
| `roles/datastore.user` | Firestore tickets, calls, metrics |
| `roles/storage.objectUser` on the KB bucket only | Writing call-note files |
| `roles/secretmanager.secretAccessor` on `copilot-client-key` only | Reading the access key |

## Point the extension at Cloud Run
1. `bash gateway/deploy.sh url` → paste into the panel's **Settings → Gateway URL**.
2. `bash gateway/deploy.sh key` → paste into **Settings → Access key**.
3. To go back to local development, set the URL to `ws://localhost:8080/ws/call` (the key is ignored
   by a local gateway with no `CLIENT_KEY`).

## Turning it off
`bash gateway/deploy.sh cool` stops idle cost. To remove everything:
`gcloud run services delete copilot-gateway --region us-central1`, then delete the secret, the
service account and the `cloud-run-source-deploy` image repository.
