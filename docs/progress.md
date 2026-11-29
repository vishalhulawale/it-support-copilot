# Progress log

## Current milestone: M0 – Setup and three risk spikes

### Done (29 Nov 2026)
- CLAUDE.md: **all backend services are Python** (FastAPI gateway, Python spikes, Python ADK agent). The extension stays JavaScript.
- `docs/setup.md`: full setup guide with a **who-does-what** split. The user installs gcloud and logs in; Claude runs all resource creation after the user OKs each step.
- `.gitignore`, `.env.example`.
- Seed knowledge base in `data/`: error-code catalogue, POL-001 severity policy, 15 runbooks (RB-001…RB-015), 19 past tickets (SUP-2240…SUP-2334). The demo path is `ERR_PAY_502` after cert rotation → RB-001, RB-011, SUP-2291, SUP-2317, SUP-2240.

### Cloud resources created (29 Nov 2026, with the user's OK)
| Resource | Value |
|---|---|
| Project | `echoops-copilot-6836` (number `818923029074`) |
| Billing | "hackathon" account `014AEC-5DF22E-B18CD0` (**currency INR**) |
| Budget | `echoops-100`: ₹8,500 (≈ $100), credits excluded, alerts 25/50/75/90 % + 100 % forecast |
| APIs | speech, aiplatform, discoveryengine, storage, firestore, run, artifactregistry, cloudbuild, secretmanager, iam, cloudresourcemanager, billingbudgets |
| Bucket | `gs://echoops-copilot-6836-copilot-kb` (asia-south1), 36 KB docs under `kb/` |
| Local | gcloud default project + ADC quota project set; `.env` filled (except `GE_APP_ID`) |

Local environment notes: Python 3.12.10 installed. gcloud 594.0.1 lives in `C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin`. Claude Code's shell needs that folder prepended to PATH until it's restarted.

### Dev tools
- ElevenLabs: hosted connector `claude.ai ElevenLabs` (https://api.elevenlabs.io/v1/mcp, OAuth, authorized from the claude.ai web session). No API key stored locally. Use: synthetic Hinglish customer audio for replay mode and latency tests. The code-switching eval still uses the user's real recordings.
- ffmpeg 9.0.2 installed (winget): used to convert recordings to 16 kHz mono PCM16 WAV.

### Waiting on the user
- [ ] Activate the Gemini Enterprise edition/trial in the console (setup §7.1). **Watch for:** Business-only edition, or a personal-Gmail/no-org block

### Next steps (Claude; each needs the user's OK)
1. Data store `acme-kb` from the bucket + app `support-copilot` (setup §7.2–7.4), console smoke test
2. Spike A (Chirp 3 streaming, Python). Can start now, before Gemini Enterprise is ready; needs one Hinglish WAV from the user
3. Spike B (streamAssist, Python), Spike C (ADK agent)

### Open risks / decisions
- **Gemini Enterprise edition & identity:** custom ADK agent registration needs Standard/Plus. A personal Gmail account may not be enough. Unknown until §7.1.
- **Drive vs Cloud Storage for call summaries (M3):** the Drive connector usually needs Google Workspace. If we don't have it, propose writing summaries to the Cloud Storage bucket with periodic data-store sync. To be decided in M3. The architecture hasn't changed yet.
- **Chirp 3 region:** `asia-south1` planned; Spike A confirms it.
- **Gemini Flash model ID:** `gemini-2.5-flash` is GA; Gemini 3 Flash showed as preview in search results. Pick in M2 after checking the current model list.

### Measured numbers
None yet (Spikes A/B produce the first STT and streamAssist latencies).
