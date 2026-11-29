# Support Voice Copilot – EchoOps

A real-time voice copilot for IT/SaaS support engineers, built for the hack2skill **Build with Google Gemini**
hackathon. It runs as a Chrome extension beside a Google Meet call and listens to **both sides of the call in
English, Hindi and Hinglish**. While the customer is still talking, it:

1. shows a live transcript (Hindi turned into Latin-script Hinglish) with error codes and account IDs highlighted,
2. finds the fix in company knowledge (Gemini Enterprise data store) and shows it with sources,
3. suggests a ready-to-say reply in the customer's own style, plus similar past tickets,
4. tracks customer sentiment,
5. after the call, drafts a ticket that the engineer edits and approves. **Nothing is saved without approval.**

Every call also reports its latency and its **measured cost** (≈ ₹2.6 / $0.03 for the demo call).

## Measured results (29 Nov 2026, gateway on Cloud Run; details in [docs/metrics.md](docs/metrics.md))
| Reviewer ask | Result |
|---|---|
| Latency, customer + engineer streams at the same time | Final transcript **p50 0.6 s** (p95 0.8 s) for both speakers; fix card 2.7 s after the error code is said, ~11 s **before** the customer stops talking |
| Hindi–English code-switching (15 utterances) | **WER 2.2 %**, error codes **13/13**, account IDs **3/3** |
| Cost per call | **$0.028 (₹2.62)** for the 24 s demo call; ≈ $0.49 (₹45) for a 10-minute call |

## Architecture
```
Chrome extension (MV3, plain JS)
  ├─ tabCapture (offscreen doc) → Meet tab audio  = CUSTOMER stream
  ├─ getUserMedia mic                             = ENGINEER stream
  ├─ AudioWorklet: 48 kHz float → 16 kHz PCM16, 100 ms chunks, 1-byte speaker tag
  └─ side panel / three-column pop-out (transcript | fix + reply + similar tickets | customer)
        │ one WebSocket (binary audio + JSON events)
        ▼
Gateway – Python 3.12, FastAPI + uvicorn on Cloud Run
  ├─ Speech-to-Text v2, Chirp 3 streaming, one stream per speaker (hi-IN + en-IN)
  ├─ Gemini 3.5 Flash-Lite: Hinglish normalisation, entities, sentiment, search query (JSON schema)
  ├─ Speculative retrieval: Gemini Enterprise data store search (acme-kb) as soon as a code appears
  ├─ Gemini 3.5 Flash-Lite writes the fix card + reply with citations
  ├─ Ticket draft → engineer approval → Firestore + call note indexed back into acme-kb
  └─ Per-stage latency stamps and per-call cost metering (gateway/pricing.yaml)
        │
ADK agent on Vertex AI Agent Engine, registered in the Gemini Enterprise app
  └─ get_call_notes / draft_ticket / draft_customer_summary
     ("What did we promise Metro Gadgets?" inside Gemini Enterprise)
```

## Repo layout
| Folder | What |
|---|---|
| `extension/` | Chrome MV3 extension (no build step) + `node --test` unit tests |
| `gateway/` | FastAPI gateway, `pytest` tests, `Dockerfile`, `deploy.sh`, `pricing.yaml` |
| `agent/` | ADK agent + `deploy.py` for Agent Engine |
| `data/` | Seed runbooks, past tickets, error-code catalogue, synthetic demo audio |
| `eval/` | Latency report, code-switching test set and scoring, metrics doc builder |
| `spikes/` | M0 risk spikes (Chirp 3, streamAssist, Agent Engine) |
| `docs/` | [setup](docs/setup.md), [deploy](docs/deploy.md), [metrics](docs/metrics.md), [demo script](docs/demo-script.md), [progress](docs/progress.md) |

## Run it locally (Windows, Git Bash or PowerShell)
Prerequisites: Python 3.12, Chrome, `gcloud` logged in with Application Default Credentials
(`gcloud auth application-default login`), and the Google Cloud setup in [docs/setup.md](docs/setup.md).

1. **Configure:** create `.env` in the repo root (git-ignored):
   ```
   GCP_PROJECT_ID=...        GCP_PROJECT_NUMBER=...
   STT_LOCATION=us           VERTEX_LOCATION=global     GE_LOCATION=global
   GE_APP_ID=...             SEED_BUCKET=gs://...       FIRESTORE_LOCATION=asia-south1
   ```
2. **Gateway:**
   ```
   cd gateway
   python -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   .venv\Scripts\python -m pytest -q
   .venv\Scripts\python -m uvicorn app.main:app --port 8080
   ```
3. **Extension:** `chrome://extensions` → Developer mode → **Load unpacked** → `extension/`.
   Click the toolbar icon on your Meet tab to open the panel, then **Grant microphone access** once
   (Settings). Press **Start** (or turn on **Replay recording** to play the bundled customer recording).
   The **pop-out** button (top right) opens the three-column view.
4. **Tests:** `cd extension && node --test test/` · `cd gateway && .venv\Scripts\python -m pytest -q` ·
   `gateway\.venv\Scripts\python -m pytest -q eval/tests`

## Deploy
Gateway to Cloud Run: see [docs/deploy.md](docs/deploy.md) (`bash gateway/deploy.sh setup | deploy | warm | cool | url | key`).
Agent to Agent Engine: `agent/deploy.py`. Then set the panel's **Settings → Gateway URL** and **Access key**.

## Re-measure
With the gateway running (local or Cloud Run):
```
gateway\.venv\Scripts\python eval\latency_report.py --runs 5
gateway\.venv\Scripts\python eval\codeswitch\run_codeswitch.py
gateway\.venv\Scripts\python eval\build_metrics_doc.py
```

## Notes
- The demo company "Acme Retail Cloud", its customers, runbooks and tickets are fictional.
- Demo and test audio is synthetic (ElevenLabs text-to-speech); see `eval/metrics_notes.md`.
- No keys or service-account files are stored anywhere: local runs use ADC, Cloud Run uses its service
  account, and the extension's access key lives in Secret Manager.
