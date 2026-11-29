# Setup – Support Voice Copilot (EchoOps)

Follow the sections in order. Each step says **when** it's needed.
All commands are for **PowerShell on Windows** unless marked otherwise.

## Who does what

- **You (human):** install the local tools (§0) and the Google Cloud CLI, and log in (§1, §2.3 login lines). You also do the few steps only a person can: accepting terms or a trial in the console, and choosing the billing account.
- **Claude Code:** runs every resource-creating command in §2–§11 from this repo's terminal. Before each group of commands, Claude shows you what it will create and what it costs, and waits for your OK (CLAUDE.md working rule). The commands stay written out here, so you can see exactly what was run and repeat it by hand if needed.

> 💰 **Cost rule:** enabling APIs and creating empty resources costs nothing. You pay for *usage*: Speech-to-Text minutes, Gemini tokens, Gemini Enterprise queries, and Cloud Run while it runs. Check billing **every day** (§12).

| § | Section | Who | Needed for |
|---|---|---|---|
| 0 | Local tools | **You** | everything |
| 1 | Install and configure the Google Cloud CLI | **You** | everything |
| 2 | GCP project, billing, local credentials | Claude (login lines: **you**) | everything |
| 3 | Budget alert | Claude (console fallback: you) | before spending anything |
| 4 | Enable APIs | Claude | Spikes A–C |
| 5 | Region choices | (reference) | Spikes A–C |
| 6 | Upload seed data to Cloud Storage | Claude | Spike B |
| 7 | Gemini Enterprise: edition, data store, app | **You** accept edition/trial; Claude does the rest | Spike B, C |
| 8 | Agent Engine prerequisites | Claude | Spike C, M3 |
| 9 | Firestore | Claude | M3 |
| 10 | Gateway service account (Cloud Run) | Claude | M5 |
| 11 | `.env` file | Claude | Spikes onwards |
| 12 | Daily billing check | **You** | every day |
| 13 | Troubleshooting | either | when stuck |

### Your hand-over checklist
When these work, tell Claude "gcloud is ready":
```powershell
gcloud --version
gcloud auth list                                   # your account has a *
gcloud auth application-default print-access-token # prints a long token (ADC works)
py -3.12 --version
```
You don't need a project yet. Claude can create it in §2.1 once you OK it, or you can create it in the console and give Claude the Project ID.

---

## 0. Local tools

Check what's already installed (paste each line into PowerShell):

```powershell
git --version
py --version          # Python launcher; we want 3.12.x
gcloud --version      # after §1
```

**Python 3.12** (if `py --version` fails or shows something other than 3.12):
1. Download the Windows installer (64-bit) from https://www.python.org/downloads/windows/ and pick the latest **3.12.x**.
2. In the installer, tick **"Add python.exe to PATH"**, then click **Install Now**.
3. Open a **new** PowerShell window and run `py -3.12 --version`.

> Why 3.12 and not the newest? Google's Python client libraries and ADK always support 3.12. A brand-new Python release sometimes lags behind for a few weeks.

**Allow venv activation scripts** (one-time; PowerShell blocks scripts by default):
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

---

## 1. Install and configure the Google Cloud CLI

**Install**
1. Download the installer: https://cloud.google.com/sdk/docs/install#windows (`GoogleCloudSDKInstaller.exe`).
2. Run it with the defaults. On the last screen, leave **"Run gcloud init"** ticked.
3. A terminal opens running `gcloud init`:
   - *"You must log in to continue"* → **Y**. A browser opens; sign in with the Google account that has the hackathon credits.
   - *"Pick cloud project"* → if you haven't created the project yet, choose **Create a new project** (or Ctrl+C, do §2 first, then re-run `gcloud init`).
   - *"Configure a default Compute Region and Zone?"* → **n** (we set regions per service).

**Already-open terminals (and Claude Code) don't see the new PATH.** Restart them, or for the current PowerShell session only:
```powershell
$env:Path = "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin;" + $env:Path
```

**Check it worked**
```powershell
gcloud config list     # shows account and project
gcloud auth list       # your account has a * next to it
```

**Two kinds of login**
- `gcloud auth login` lets the **gcloud command itself** act as you. `gcloud init` already did this.
- `gcloud auth application-default login` creates **Application Default Credentials (ADC)**: a local credential file that the **Python client libraries** pick up automatically. That's how our spikes and the local gateway authenticate, with **no service-account key file** anywhere. Run it in §2, after the project exists.

---

## 2. GCP project, billing, local credentials

### 2.1 Create the project (Claude runs)
```powershell
# Project IDs are globally unique, so add a suffix
$PROJECT_ID = "echoops-copilot-" + (Get-Random -Minimum 1000 -Maximum 9999)
gcloud projects create $PROJECT_ID --name="echoops-copilot"
```
Console alternative: https://console.cloud.google.com/projectcreate

### 2.2 Link billing / credits (Claude runs; you confirm which account)
```powershell
gcloud billing accounts list        # you tell Claude which one holds the $100 credits
gcloud billing projects link $PROJECT_ID --billing-account=XXXXXX-XXXXXX-XXXXXX
gcloud billing projects describe $PROJECT_ID   # billingEnabled: true
```
Console check: Billing → **Credits** shows the remaining balance.

### 2.3 Point gcloud and ADC at the project
```powershell
gcloud config set project $PROJECT_ID

# YOU run this one: ADC for the Python libraries (opens the browser once).
# Do it during hand-over (§1) if you haven't already.
gcloud auth application-default login

# Tell ADC which project to bill API calls to ("quota project").
# Without this, Speech-to-Text and Discovery Engine calls from your laptop can fail with
# "API requires a quota project".
gcloud auth application-default set-quota-project $PROJECT_ID

# Note the project number - several IAM steps below need it
gcloud projects describe $PROJECT_ID --format="value(projectNumber)"
```

As project **Owner**, your own account already has every permission the spikes need locally. The service account (§10) is only for Cloud Run.

---

## 3. Budget alert (do this before any spike)

A budget only **emails** you; it does **not** stop spending. That's why we also check daily (§12).

**Claude runs** (CLI version):
> **Lessons from our run (29 Nov):**
> - The budget currency **must match the billing account currency**. Our "hackathon" account bills in **INR**, so `100USD` failed with `INVALID_ARGUMENT`. We used `8500INR` (≈ $100). Check with `gcloud billing accounts describe <ID>` → `currencyCode`.
> - On a brand-new project, budget creation fails for a few minutes with `USER_PROJECT_DENIED ... serviceusage.services.use`, even for an Owner. It's propagation: retry every ~45 s (it succeeded after several retries, about 8 min after project creation).

```powershell
gcloud services enable billingbudgets.googleapis.com
gcloud billing budgets create --billing-account=XXXXXX-XXXXXX-XXXXXX `
  --display-name="echoops-100" --budget-amount=8500INR --billing-project=$PROJECT_ID `
  --filter-projects="projects/$PROJECT_ID" --credit-types-treatment=exclude-all-credits `
  --threshold-rule=percent=0.25 --threshold-rule=percent=0.50 `
  --threshold-rule=percent=0.75 --threshold-rule=percent=0.90 `
  --threshold-rule=percent=1.0,basis=forecasted-spend
```
`exclude-all-credits` matters: otherwise the credits net your cost to $0 and the alert never fires. Alert emails go to billing admins (you).

**Console fallback** (if the CLI command is refused):
1. https://console.cloud.google.com/billing → pick the credits billing account → **Budgets & alerts** → **Create budget**.
2. **Name:** `echoops-100`. **Projects:** `echoops-copilot`. **Services:** all.
3. **Credits:** *untick* "Discounts / Promotions and others" in the cost calculation. Otherwise credits net your cost to $0 and the alert never fires.
4. **Budget type:** Specified amount → **$100**.
5. **Thresholds:** 25 %, 50 %, 75 %, 90 % (actual spend). Add 100 % on *forecasted* spend.
6. **Notifications:** "Email alerts to billing admins and users" ✔ → **Finish**.

---

## 4. Enable APIs

Enabling an API is free. Run once:

```powershell
gcloud services enable `
  speech.googleapis.com `
  aiplatform.googleapis.com `
  discoveryengine.googleapis.com `
  storage.googleapis.com `
  firestore.googleapis.com `
  run.googleapis.com `
  artifactregistry.googleapis.com `
  cloudbuild.googleapis.com `
  secretmanager.googleapis.com `
  iam.googleapis.com `
  cloudresourcemanager.googleapis.com
```

| API | Why |
|---|---|
| `speech` | Speech-to-Text v2, Chirp 3 (live transcripts) |
| `aiplatform` | Vertex AI: Gemini Flash and Agent Engine |
| `discoveryengine` | Gemini Enterprise: data stores, app, streamAssist |
| `storage` | Seed-data bucket, Agent Engine staging bucket |
| `firestore` | Call sessions, approved tickets, metrics |
| `run`, `artifactregistry`, `cloudbuild` | Deploying the gateway (M5) |
| `secretmanager` | Secrets on Cloud Run (M5) |

Check: `gcloud services list --enabled`

---

## 5. Region choices

| Service | Region | Why |
|---|---|---|
| Speech-to-Text Chirp 3 | `us` (multi-region) | **Measured in Spike A (29 Nov 2026):** `asia-south1` rejects chirp_3 + hi-IN ("no longer generally available in region asia-south1"). `us` and `eu` both work; `us` was marginally faster. |
| Gemini Flash (Vertex AI) | `global` endpoint | Best availability for the newest models |
| Gemini Enterprise app + data store | `global` | Console default for apps |
| Firestore, Cloud Run, buckets | `asia-south1` (bucket exists) | **Open:** STT is now in `us`, so Cloud Run in `us-central1` may be faster overall. Decide in M1 by measuring. |
| Agent Engine | `us-central1` | Widest support; latency doesn't matter for post-call work. Confirmed in Spike C. |

> ⚠️ Chirp 3's region list changes. Before Spike A, I'll check the [Chirp 3 model page](https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3) and the [STT locations page](https://docs.cloud.google.com/speech-to-text/docs/locations) again.

---

## 6. Upload seed data to Cloud Storage (before Spike B)

Gemini Enterprise indexes **TXT, PDF, HTML, DOCX, PPTX, XLSX** from Cloud Storage. Markdown (`.md`) is **not** on the list, so we upload `.txt` copies. The text stays markdown-formatted, which still reads fine for retrieval.

```powershell
cd C:\Workspace\personal\it-support-copilot
$PROJECT_ID = (gcloud config get-value project)
$BUCKET = "gs://$PROJECT_ID-copilot-kb"

# 1. Create the bucket (free while it's this small)
gcloud storage buckets create $BUCKET --location=asia-south1 --uniform-bucket-level-access

# 2. Make .txt copies in data/upload (git-ignored)
New-Item -ItemType Directory -Force data\upload | Out-Null
Get-ChildItem data -Recurse -Filter *.md | Where-Object { $_.Name -ne "README.md" } | ForEach-Object {
  Copy-Item $_.FullName ("data\upload\" + $_.BaseName + ".txt")
}

# 3. Upload
gcloud storage cp "data\upload\*.txt" "$BUCKET/kb/"
gcloud storage ls "$BUCKET/kb/"
```

Re-run steps 2–3 whenever the seed data changes, then **re-import** in the data store (§7.3).

---

## 7. Gemini Enterprise: edition, data store, app (before Spike B)

> **Gemini Enterprise** is Google's agentic search/assistant product. You connect **data stores** (indexed company content), and an **app** puts search, chat and agents on top of them. `streamAssist` is the API that asks the app a question and streams back a grounded answer with citations.

### 7.1 ⚠️ Check edition and identity first (possible blocker) – **you do this**
Accepting a trial or subscription is a contract and billing decision, so you do it in the console. Claude then creates the data store and app (§7.2–7.4) through the Discovery Engine REST API, or walks you through the console clicks if the API route isn't supported.

1. Console → search **"Gemini Enterprise"** → open it. On first visit it asks you to **start a trial / subscribe** and choose an **edition**.
2. Pick **Standard** or **Plus** (a trial if offered). **Registering our ADK agent (Spike C) needs Standard or Plus.** Business edition can't register custom agents.
3. It may ask you to configure an **identity provider**. Choose **Google Identity**.

**Tell me before clicking anything that asks for payment.** Also tell me if:
- only **Business** is available → Spike C falls back to a no-code agent;
- it refuses because the account is a **personal Gmail** with no organisation (Google Workspace / Cloud Identity). Some Gemini Enterprise features need an org. If this happens, take a screenshot and we'll decide together.

Pricing reference (check the current numbers): https://cloud.google.com/gemini-enterprise and https://docs.cloud.google.com/gemini/enterprise/docs/editions

### 7.2 Create the data store
1. Gemini Enterprise → **Data stores** → **Create data store**.
2. Source: **Cloud Storage**.
3. **Unstructured data import → Documents.** Sync: **One time**.
4. Select **Folder** → `<your-project-id>-copilot-kb/kb`.
5. Location: **global**. Name: `acme-kb`.
6. Parsing: default (digital parser) is fine for text files. If asked about **chunking**, enable it with the defaults. Chunking improves citations.
7. **Create.** Indexing takes ~5–20 min. Open the data store → **Data** / **Activity** tabs to watch progress. You should end up with **36 documents** (15 runbooks, 1 policy, 19 tickets, 1 error-code catalogue).

### 7.3 Re-import after changing seed data
Data store → **Data** → **Import data** → same Cloud Storage folder → **Import**.

### 7.4 Create the app
1. Gemini Enterprise → **Apps** → **Create app**.
2. Name: `support-copilot`. Location: **global**.
3. Select data store **`acme-kb`** → **Create**.
4. Copy the **App ID** (Apps list → ID column). Put it in `.env` as `GE_APP_ID`.

### 7.5 Smoke test in the console
App → **Preview**, then ask:
> checkout failing with ERR_PAY_502 after cert rotation

Expected: an answer that mentions the mTLS client certificate / intermediate chain, citing `RB-001` and `RB-011` and at least one past ticket. If citations come back empty, indexing hasn't finished yet.

Docs: [Create app](https://docs.cloud.google.com/gemini/enterprise/docs/create-app) · [Import from Cloud Storage](https://docs.cloud.google.com/gemini/enterprise/docs/connect-cloud-storage) · [streamAssist](https://docs.cloud.google.com/gemini/enterprise/docs/get-answers-from-streamassist)

---

## 8. Agent Engine prerequisites (before Spike C)

> **Vertex AI Agent Engine** is a managed runtime that hosts our Python ADK agent. You deploy code to it and get back a "reasoning engine" resource that Gemini Enterprise can call.

```powershell
$PROJECT_ID = (gcloud config get-value project)
$PROJECT_NUMBER = (gcloud projects describe $PROJECT_ID --format="value(projectNumber)")

# Staging bucket: ADK uploads the packaged agent here during deploy
gcloud storage buckets create "gs://$PROJECT_ID-agent-staging" --location=us-central1 --uniform-bucket-level-access

# Gemini Enterprise calls the agent as the Discovery Engine service agent.
# That account needs Vertex AI User + Viewer (per Google's registration guide).
# The service agent may only appear after the first Gemini Enterprise app exists (§7.4).
gcloud projects add-iam-policy-binding $PROJECT_ID `
  --member="serviceAccount:service-$PROJECT_NUMBER@gcp-sa-discoveryengine.iam.gserviceaccount.com" `
  --role="roles/aiplatform.user"
gcloud projects add-iam-policy-binding $PROJECT_ID `
  --member="serviceAccount:service-$PROJECT_NUMBER@gcp-sa-discoveryengine.iam.gserviceaccount.com" `
  --role="roles/aiplatform.viewer"
```

The agent and its Agent Engine instance must be in the **same project** as the Gemini Enterprise app.
Docs: [Register an ADK agent](https://docs.cloud.google.com/gemini/enterprise/docs/register-and-manage-an-adk-agent)

---

## 9. Firestore (before M3)

> **Firestore** is a serverless document database: JSON-like documents in collections, much like a managed MongoDB. Native mode has a free daily quota that our prototype stays well inside.

```powershell
gcloud firestore databases create --location=asia-south1 --type=firestore-native
```
The location **can't be changed later**.

---

## 10. Gateway service account (M5, for Cloud Run)

Locally we use your ADC (§2.3). On Cloud Run, the gateway runs as this service account. **No key file is ever created.**

```powershell
$PROJECT_ID = (gcloud config get-value project)
$SA = "copilot-gateway@$PROJECT_ID.iam.gserviceaccount.com"

gcloud iam service-accounts create copilot-gateway --display-name="Copilot gateway"

foreach ($role in @(
  "roles/speech.client",                 # Chirp 3 streaming
  "roles/aiplatform.user",               # Gemini Flash
  "roles/discoveryengine.user",          # streamAssist (see note)
  "roles/datastore.user",                # Firestore read/write
  "roles/secretmanager.secretAccessor",  # read secrets
  "roles/logging.logWriter"
)) {
  gcloud projects add-iam-policy-binding $PROJECT_ID --member="serviceAccount:$SA" --role=$role
}
```

> streamAssist needs the permission `discoveryengine.assistants.assist`. If Cloud Run returns `PERMISSION_DENIED` on it, swap `roles/discoveryengine.user` for `roles/discoveryengine.editor`. We'll confirm the minimum role during M5.

---

## 11. `.env` file

```powershell
Copy-Item .env.example .env
notepad .env
```
Fill in the project ID and number, `GE_APP_ID` and `SEED_BUCKET`. `.env` is git-ignored. Never commit it.

---

## 12. Daily billing check (2 minutes)

1. https://console.cloud.google.com/billing → **Reports** → filter project `echoops-copilot`, group by **Service**, last 7 days.
2. Billing → **Credits** → remaining balance.
3. After the demo: set Cloud Run **min instances back to 0** (M5).

Expected spend for the whole hackathon: well under $20, *excluding* any Gemini Enterprise subscription charge after a trial ends.

---

## 13. Troubleshooting

| Symptom | Fix |
|---|---|
| `API requires a quota project` / `403 ... quota project` | `gcloud auth application-default set-quota-project <PROJECT_ID>` |
| `Could not automatically determine credentials` | `gcloud auth application-default login` |
| `PERMISSION_DENIED: ... has not been used in project` | API not enabled. Re-run §4 and wait 1–2 min. |
| `.\venv\Scripts\Activate.ps1 cannot be loaded` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| Chirp 3 `model not supported in location` | Switch `STT_LOCATION` to `us` and tell me |
| streamAssist answer has no citations | Data store still indexing (§7.2), or files weren't `.txt` |
