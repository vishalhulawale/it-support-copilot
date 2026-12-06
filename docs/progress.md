# Progress log

## Current milestone: M5 – Deploy, polish, demo (M1–M4 done; M0 GE web-app check waiting on Cloud Identity)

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
| Cloud Run (M5, 29 Nov) | service `copilot-gateway`, us-central1, https://copilot-gateway-818923029074.us-central1.run.app (min 0 / max 2, CPU always on, timeout 3600 s); runtime SA `copilot-gateway@…` with 6 least-privilege roles; secret `copilot-client-key` (extension access key); image in Artifact Registry `cloud-run-source-deploy` |
| Local | gcloud default project + ADC quota project set; `.env` filled (except `GE_APP_ID`) |

Local environment notes: Python 3.12.10 installed. gcloud 594.0.1 lives in `C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin`. Claude Code's shell needs that folder prepended to PATH until it's restarted.

### Dev tools
- ElevenLabs: hosted connector `claude.ai ElevenLabs` (https://api.elevenlabs.io/v1/mcp, OAuth, authorized from the claude.ai web session). No API key stored locally. Use: synthetic Hinglish customer audio for replay mode and latency tests. Also used (29 Nov) for the 15 code-switch test clips (4 Hindi voices); swap in human recordings before the video.
- ffmpeg 9.0.2 installed (winget): used to convert recordings to 16 kHz mono PCM16 WAV.

### Spike A – Chirp 3 streaming: DONE (29 Nov 2026)
- Test clip: synthetic Hinglish customer (ElevenLabs, Metro Gadgets / ACR-10156 / ERR_PAY_502), MP3 + README in `data/audio/` (WAVs git-ignored, regenerate with ffmpeg).
- `spikes/spike_a_chirp3_stream.py` (STT v2 gRPC, `SpeechAsyncClient`, `google-cloud-speech==2.41.0`). Full table in `spikes/README.md`.
- **Region changed:** `asia-south1` rejects chirp_3 + hi-IN (`PERMISSION_DENIED … no longer generally available`). Using **`us`** (`.env`, `.env.example`, setup.md updated). `eu` is equally fast.
- **Must use `endpointing_sensitivity=SUPERSHORT`.** Standard endpointing only emits an interim every ~5 s. Supershort gives one final per phrase, **0.71–0.89 s** after the phrase ends.
- Error codes come back mangled (`ERR पे 502`, `ERR 502`, `ACR 10156`) → M2 entity extraction must map them to the catalogue; consider STT phrase hints (model adaptation).

### Gemini Enterprise (29 Nov 2026)
- Trial active: subscription `free_trial_gemini`, **tier Gemini Enterprise Plus**, 50 licenses, **expires 29 Dec 2026** (after the hackathon). Plus means custom ADK agent registration (Spike C) is allowed.
- App `support-copilot`, ID `support-copilot_1795958822610`, location global (in `.env` as `GE_APP_ID`). No data store connected yet.
- "Plans & billing" in the GE console shows paid subscriptions only. The trial is listed under **Manage users → Gemini Enterprise licenses**.

### Spike B – streamAssist: WORKS but TOO SLOW for live path (29 Nov 2026)
- Data store `acme-kb` created + imported (36/36) via REST. Attached to the app via the console (REST patch refused; see spikes/README.md).
- streamAssist grounded only with `toolsSpec.vertexAiSearchSpec.dataStoreSpecs=[acme-kb]`; **first text ~19 s** (planner thinking).
- Data-store Search API: **~1.4 s** fresh query, correct hits. Answer API: ~5 s first text. Full table in spikes/README.md.

- **Decided (user, 29 Nov):** option 1. Live path = data-store search + Gemini Flash; streamAssist for the GE app / "Deep answer" / post-call. CLAUDE.md updated.

### Spike C – ADK agent: DEPLOYED + REGISTERED (29 Nov 2026)
- `agent/copilot_agent/agent.py` (hello-world, tool `get_runbook_for_error`), `agent/deploy.py` (local | deploy | remote | delete), `agent/register_ge.py` (register | list | unregister).
- Versions: google-adk 2.15.1, google-cloud-aiplatform 2.10.0 (`vertexai.Client(...).agent_engines.create(agent=AdkApp(...))`).
- **Model:** `gemini-2.5-flash` returns 404 for this project. **`gemini-3.5-flash` works, only on the `global` endpoint** (`gemini-3-flash-preview` also works). The agent pins the Gemini client to global. Use the same model in the gateway (M2).
- Created with the user's OK: bucket `gs://echoops-copilot-6836-agent-staging` (us-central1); Discovery Engine service agent granted `roles/aiplatform.user` + `roles/aiplatform.viewer`;
  Agent Engine `projects/818923029074/locations/us-central1/reasoningEngines/1667294209679294464` (min 0 / max 1 instances, 1 vCPU, 2 GiB);
  GE agent "Support Copilot Agent", ID `12043862248064298139`, ENABLED.
- Remote query works (tool call → "open RB-001"). streamAssist with `agentsSpec` routes to it but returns "Confirmation is required to execute the agent" (UI confirmation step).

### M1 – Audio pipeline (29 Nov 2026, in progress)
- Gateway (`gateway/`): FastAPI WS `/ws/call`. Frames are a 1-byte speaker tag + PCM16 16 kHz; one Chirp 3 stream per speaker (us, supershort), roll-over at 240 s (after a final) or 285 s hard limit. Events include `lagMs` (result time − gateway arrival of that audio). 11 pytest tests.
- `gateway/tools/replay_client.py`: streams WAVs at real-time pace, optionally both speakers. **Two simultaneous streams: phrase finals 0.75–1.19 s lag.**
- Extension (`extension/`): toolbar icon opens the side panel and arms tab capture (stream ID in the SW → offscreen doc). Start/Stop in the panel. Mic via the offscreen doc (`permission.html` grants it once). AudioWorklet downsampler (6 node tests). Replay mode plays `replay/cust_err_pay_502_take_a.mp3` aloud and streams it as the customer.
- Chrome test (29 Nov): load unpacked, Replay mode, mic and a real Meet call all work.
- Domain `itsupportcopilot.xyz` bought (Namecheap, 29 Nov) for Cloud Identity → GCP Organization → GE web app.

### M2 – Understanding + grounded fix (29 Nov 2026)
- `gateway/app/llm.py`: Gemini JSON calls (pydantic schemas): understanding `{intent, entities, sentiment, normalizedText, searchQuery, hinglish}` and fix card `{title, steps, sourceIds, reply}`. 429/5xx/timeout retry with backoff, 8 s per-request timeout.
- `gateway/app/retrieval.py`: acme-kb chunk search (~1.0–1.9 s).
- `gateway/app/brain.py`: per call. Understands every customer final plus debounced interims; hedges a 2nd request after 2.5 s; one card per error-code set; intent-only card on a final is superseded by the error-code card.
- Model choice (measured): gemini-3.5-flash p50 4.1 s (max 178 s!) vs **gemini-3.5-flash-lite p50 1.2 s** → live path uses flash-lite.
- **Replay result:** insight (Latin Hinglish + entities) ~2 s after each phrase; **fix card 4.2 s after "ERR pay 502" is spoken** (search 1.0 s + write 1.4 s), ~12 s before the customer finishes. An intent-only card even appears before the code is said. Exit criterion met.
- Panel: Latin-script transcript with error code / account highlights, entity chips, mood meter, fix card (steps, copyable Hinglish reply, citation links), latency badge.
- Chirp 3 + SUPERSHORT gives few interims for this clip, so "speculative from interim" rarely fires; finals arrive ~0.85 s after each phrase anyway.
- Tests: 25 pytest, 10 node.
- User-tested 29 Nov: new panel in Replay looks fine; **real Meet call works** (M1 exit met).

### M3 – Actions with approval (29 Nov 2026)
- Cloud (user-approved): Firestore `(default)` Native in asia-south1; `roles/datastore.user` for the Agent Engine service agent; agent redeployed in place; call notes imported into acme-kb.
- Gateway: `POST /calls/{id}/ticket/draft` (Gemini drafts per POL-001 in ~2 s, **saves nothing**) and `POST /calls/{id}/ticket/approve` (Firestore `tickets/` + `calls/`, call note `gs://…-copilot-kb/kb/calls/<ticketId>-<customer>.txt` + incremental import). CORS only for `chrome-extension://` origins. Runbooks come from the citations actually shown.
- Panel: Create ticket → editable draft ("Not saved yet") → Approve & save / Discard / Copy message.
- Agent tools: `get_call_notes`, `draft_ticket` (POL-001 severity, never saved), `draft_customer_summary`. Model gemini-3.5-flash-lite. `deploy.py update` keeps the resource name, so the GE registration still works.
- Verified: real approve → Firestore docs, KB note searchable minutes later (top hit for "what did we promise Metro Gadgets"); deployed agent answers with both commitments word for word.
- Change vs CLAUDE.md: call summaries go to Cloud Storage (what acme-kb indexes), not a Drive folder.
- Not done (stretch): Gmail draft, Live API voice command.
- User-tested the panel ticket flow in Chrome (29 Nov). 30 Nov: agent tested in the GE web app (as admin@itsupportcopilot.xyz): "What did we promise Metro Gadgets?" → commitments from SUP-1129-154700.

### M4 – Metrics (29 Nov 2026)
- **Latency** (`eval/latency_report.py`, 5 dual-stream replays): final transcript p50 0.91 s / p95 1.07 s (customer), 0.92 / 1.15 s (engineer at the same time); entities 2.1 s; search 1.0 s; card write 1.3 s; **fix card p50 4.3 s / p95 4.8 s from the triggering words, ~10 s before the customer stops talking**. An earlier run had a worse tail (p95 2.7 s / 7.6 s), noted in `docs/metrics.md`.
- **Cost**: the gateway meters STT seconds per stream, Gemini tokens per model (plus hedges), and searches; sends a `cost` event at call end (panel card "This call cost …"); writes numbers-only `metrics/{callId}` to Firestore. Per demo call: 0.85 min STT, ~9.0k in / 1.2k out tokens, 2 searches. Prices pre-filled from the official pages (29 Nov) in `gateway/pricing.yaml`.
- **Code-switching**: `eval/codeswitch/` has 15 utterances, a reading script (README), `convert.py`, `run_codeswitch.py` and WER + entity exact-match scoring (9 eval tests). **Measured 29 Nov on 15 synthetic TTS clips: WER 2.7%, error codes 13/13, account IDs 3/3.** Fixes it drove: error-code catalogue in the understanding prompt (`gateway/app/error_codes.py`, was 5/13), account IDs canonicalised in code. Next: re-run with the user's own recordings (`recordings/cs01.m4a`…, then `convert.py` + `run_codeswitch.py`).
- `docs/metrics.md` is generated by `eval/build_metrics_doc.py` (latency, code-switching, cost).

### M5 – Deploy, polish, demo (29 Nov 2026)
- **Pop-out window** (`panel.html?view=wide`, "Pop out ⧉" button): transcript | fix + reply + similar past tickets | customer (mood, entities, latency, cost). Gateway sends `related` = SUP-* hits from the same search (no extra query). Verified with a local preview harness replaying a recorded call.
- **Cloud Run deployed** (`gateway/Dockerfile`, `gateway/deploy.sh`, `docs/deploy.md`). Access key: WebSocket ignores audio until `start` carries the key (Secret Manager → `CLIENT_KEY`); ticket endpoints need `X-Copilot-Key`. Verified: wrong key rejected (log line), 401 without key, full call works. `/healthz` is reserved by Cloud Run's front end → use `/health`.
- **Re-measured on Cloud Run (23:05)**: final transcript p50 0.60 s / p95 0.75 s (customer), 0.58 / 0.81 s (engineer, simultaneous); search 0.18 s; card write 1.0 s; **fix card p50 2.7 s / p95 2.9 s, ~11 s before the customer stops talking**. Code-switching WER 2.2 %, codes 13/13, accounts 3/3. Cost $0.028 (₹2.62) per demo call; ≈ $0.49 (₹45) per 10-min call.
- Evals can target Cloud Run: `COPILOT_URL=wss://…/ws/call COPILOT_KEY=$(gcloud secrets versions access latest --secret copilot-client-key)`.
- `docs/demo-script.md` (90 s Hinglish call, shot list ≤ 2 min, Plan B with Replay mode) and root `README.md`.
- **UI polish (29–30 Nov):** light/dark toggle (light default); redesign — 2–3 px radii, cobalt accent, saffron/slate speaker rails, latency stat pills with on-target dots, numbered fix steps, reply quote block, big cost total, call timer, Replay switch; three columns only ≥ 900 px wide. Extension icon (headset + code mark, `extension/icons/`) also used in the panel header.
- **Deep answer button (30 Nov, deployed — revision copilot-gateway-00003-967):** on each fix card. `POST /calls/{id}/deep-answer` (needs `X-Copilot-Key`) builds a question from the customer's last lines + error codes + card title, calls streamAssist (v1, pinned to acme-kb, `gateway/app/deep_answer.py`) and streams NDJSON to the panel, which renders the markdown answer as it arrives (`extension/richtext.js`, DOM nodes only) with sources. Read-only, nothing saved. Measured 30 Nov: first words 19–25 s, done 29–36 s, 9 cited sources. Counted as `streamAssist` on the cost card at $0.10/query (GE overage price — upper bound; docs don't say if API calls use the licence pool). `deploy.sh` passes `GE_APP_ID`; the runtime SA already has `discoveryengine.editor`. Verified on Cloud Run 30 Nov: replay call fix card 2.6 s, then Deep answer first words 21 s at the client (streams through Cloud Run, not buffered), done 29 s, 9 sources; 401 without key. Only counted on the cost card if pressed while the call is running (the card is emitted at call end).

### Deck alignment check (6 Dec 2026)
- Compared the code with `docs/idea-submisson-ppt.pdf`. Core flow matches. Different from the deck: live fixes use data-store search, not streamAssist; the ADK agent is post-call only. Not built: voice commands (Live API), account/Cloud Logging lookup, Google Chat escalation, Gmail send, BigQuery analytics, DLP/audit logs → mention as roadmap in the video.
- **Added the frustration/escalation alert** (deck slides 4, 6, 9): `extension/mood.js` (smoothing, label, alert with hysteresis: on at mood ≤ −0.5, off above −0.2), banner under the mood meter, 5 node tests. Also fixed: a neutral sentence (sentiment 0) used to reset the mood history, and the mood label colour used CSS variables that didn't exist.

- **Customer context panel** (deck slides 5, 6, 7, 9, 11 "account lookup"): each new account ID heard on the call → Firestore `accounts/{id}` (`gateway/app/accounts.py`, one read per ID, hits cached) → `account` event → Customer column shows plan, region, payments setup, contact, last deploy, open + recent tickets; top bar shows "Name · ID". Ticket draft uses the account's exact company name. 10 demo accounts in `data/accounts.json` (same customers/IDs as the seed tickets), seeded with `gateway/tools/seed_accounts.py --write --gcloud-token`. Firestore reads are counted (`usage.firestoreReads`), not priced (free quota; asia-south1 price unconfirmed). Tests: 6 pytest, 3 node.
- Deployed 6 Dec: revision `copilot-gateway-00004-bc9`. Verified with a replay call on Cloud Run: account card ~1.2 s after "ACR 10156", fix card 2.8 s, cost ₹2.04.
- **"Draft in Gmail" button** in the ticket sheet (deck: "Send summary · Gmail"): opens Gmail's compose window (public `mail.google.com/mail/?view=cm` URL) pre-filled with subject + the drafted customer message; the engineer presses Send in Gmail. No OAuth/Gmail API, extension-only (no redeploy). 2 node tests.
- **gcloud on this machine:** the default configuration is a work account. Use the separate configuration `echoops` (your Gmail account, project echoops-copilot-6836): prefix commands with `CLOUDSDK_ACTIVE_CONFIG_NAME=echoops`. ADC is the work account, so Python tools that need GCP use `--gcloud-token` (seed script) or run on Cloud Run.

### Waiting on the user
- [x] GE web app identity (DONE 30 Nov): console → app → Integration shows "choose an identity provider" (**Use Google Identity** vs Workforce Identity Federation). Needed to open the GE web app and test the agent end to end.
  - **BLOCKED (29 Nov):** "Use Google Identity" fails with `Error while setting up AclConfig: Project 818923029074 does not belong to any GCP Organization.` The GE **web app** needs the project inside an Organization (Cloud Identity or Workspace). The **APIs** (search, streamAssist, agent registration, Agent Engine) all work without one. Options presented to the user.
  - **30 Nov:** Cloud Identity Free signed up (business EchoOps, super-admin `admin@itsupportcopilot.xyz`), domain verified by a TXT record in Namecheap. Organization **itsupportcopilot.xyz (ID 249276280802)** created 30 Nov (via Cloud console → Google Cloud Setup → Organization, after creating an empty `echoops-org-bootstrap` project as the admin; no billing). The admin is Organization Administrator. Then (30 Nov, user approved all steps):
    - Admin granted Organization Policy Administrator; org policy **Domain restricted sharing (`iam.allowedPolicyMemberDomains`) set to Allow all** (secure-by-default would block the Gmail owner and Cloud Run `allUsers`). Other 25 default policies left on. Watch out: the Cloud Build default-service-account policies (`cloudbuild.*`) now apply — if `deploy.sh deploy` fails on the build step, that's the first suspect.
    - Gmail account granted Project Creator + Project Mover on the org; `gcloud beta projects move echoops-copilot-6836 --organization 249276280802`. Verified after: `/health` 200, `allUsers` invoker intact, full replay call (transcript 0.58 s, fix 2.65 s, ₹2.61).
    - GE identity set to Google Identity via API (`aclConfig.idpConfig.idpType = GSUITE`; the console only offered "Confirm Workforce Identity"). Web app: https://vertexaisearch.cloud.google.com/home/cid/952500e3-02b8-4070-ad83-4eb735d927b3
    - `admin@itsupportcopilot.xyz` granted `roles/discoveryengine.user` on the project (has a Plus licence). Agent shared with ALL_USERS (`sharingConfig`) and its description updated; `agent/register_ge.py` now sets both.
    - `echoops-org-bootstrap` shut down (deleted after 30 Dec 2026).

- [ ] Reload the extension, set Settings → Gateway URL (`bash gateway/deploy.sh url`) + Access key (`bash gateway/deploy.sh key`, copies to clipboard), try the pop-out on a real Meet call.
- [ ] Record the 15 code-switch lines in your own voice (replaces the synthetic clips).
- [ ] Demo take: teammate as the customer; `bash gateway/deploy.sh warm` before, `cool` after. Check billing daily.

### Next steps (Claude; each needs the user's OK)
1. ~~Test the agent in the GE web app~~ done 30 Nov → M0 complete. For the 1:38 shot, sign in to the web app as admin@itsupportcopilot.xyz (the Gmail account isn't a user of the org's app).
2. Polish from the user's real-call feedback on the pop-out; Day 7 buffer.

### Open risks / decisions
- **Gemini Enterprise edition:** resolved, Plus trial. Resolved 30 Nov: the web app is used with the org identity admin@itsupportcopilot.xyz.
- **Drive vs Cloud Storage for call summaries (M3):** the Drive connector usually needs Google Workspace. If we don't have it, propose writing summaries to the Cloud Storage bucket with periodic data-store sync. To be decided in M3. The architecture hasn't changed yet.
- **Chirp 3 region:** resolved → `us`. **New open question:** Cloud Run/Firestore region (`asia-south1` vs `us-central1`) now that STT is in the US. Measure in M1. The bucket is already in asia-south1 (that's fine; it's only read by the data store).
- **Gemini Flash model ID:** `gemini-2.5-flash` is GA; Gemini 3 Flash showed as preview in search results. Pick in M2 after checking the current model list.

### Measured numbers
| Stage | Value | Source |
|---|---|---|
| STT phrase final, after phrase ends (us, supershort) | 0.71–0.89 s | Spike A, 29 Nov |
| STT last final after audio ends | 0.88 s | Spike A, 29 Nov |
| streamAssist first text (grounded) | ~19 s | Spike B, 29 Nov |
| Data-store search (fresh query) | 1.40–1.51 s | Spike B2, 29 Nov |
| Answer API first text | 5.1–6.4 s | Spike B2, 29 Nov |
