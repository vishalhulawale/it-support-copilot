# EchoOps – Voice Copilot for IT Support (Build with Gemini hackathon prototype)

You are helping me build a working prototype for the hack2skill "Build with Google Gemini" hackathon. Our idea was shortlisted. The prototype is due **6 Dec 2026** (check the hackathon dashboard for the exact time). Today is 29 Nov 2026, so we have about 7 days. Optimise for a reliable, impressive 1–2 minute demo video, not for production completeness.

## About me
- Senior Java developer (9 years, Spring Boot). Beginner in Python and in building LLM apps.
- **All backend services and scripts are Python** (gateway, agent, spikes, eval). The only non-Python code is the Chrome extension, which has to be JavaScript.
- Because I'm new to Python, keep it simple and add short comments explaining anything non-obvious. When a Python idiom has a close Java/Spring equivalent (e.g. `async`/`await` vs CompletableFuture, FastAPI dependency injection vs Spring beans, pydantic vs Jackson DTOs), mention it in a one-line comment the first time. Explain new Google Cloud concepts in one or two lines the first time they come up.
- Python stack: Python 3.12, a `venv` per service, dependencies pinned in `requirements.txt`, `pytest` for tests. Gateway uses FastAPI + uvicorn (async WebSockets) and the official async Google Cloud client libraries.
- I'm on Windows with Chrome. Ask me before assuming other tools are installed.

## The product (what judges already saw in our deck)
A real-time voice copilot for IT/SaaS support engineers. It runs as a **Chrome extension beside a Google Meet call**, listens to both sides of the call in **English, Hindi and Hinglish**, and while the customer is still talking it:
1. Shows a live transcript with error codes and account IDs highlighted
2. Finds the fix in company knowledge through **Gemini Enterprise** and shows it with sources
3. Suggests a ready-to-say reply
4. Shows customer sentiment
5. After the call, drafts a ticket that the engineer approves with one click. **Nothing is sent or saved without engineer approval.**

Do not use a product name anywhere in code, UI or docs. Use "Support Voice Copilot" or just "copilot". Team name is EchoOps.

## Reviewer feedback we MUST address in the demo
1. **Prove sub-second response latency** across simultaneous customer and engineer audio streams.
2. **Demonstrate seamless Hindi–English code-switching.**
3. **Validate measured AI cost per call.**

Every milestone below should move one of these forward. The demo must show real numbers on screen, not claims.

## Architecture (keep consistent with our deck)

```
Chrome extension (MV3)
  ├─ tabCapture → Meet tab audio  = CUSTOMER stream
  ├─ getUserMedia mic             = ENGINEER stream
  └─ side panel / pop-out UI (transcript, fix card, reply, sentiment, approve buttons)
        │  WebSocket (two labelled 16 kHz PCM16 mono streams + JSON events)
        ▼
Cloud Run gateway (Python 3.12, FastAPI + uvicorn, asyncio)
  ├─ Speech-to-Text v2, Chirp 3 streaming  (one stream per speaker)
  ├─ Gemini Flash: intent, entities (error codes, account IDs), sentiment, reply draft,
  │                Hinglish normalisation (Devanagari → Latin script)
  ├─ Gemini Enterprise data store search (acme-kb) → Gemini Flash writes the fix card with citations
  ├─ Gemini Enterprise streamAssist: optional "Deep answer" button (read-only, ~20 s)
  ├─ Firestore: call sessions, approved tickets, per-call metrics
  └─ Latency + cost metering for every call
        │
        ▼
ADK agent (Python) on Vertex AI Agent Engine, registered in the Gemini Enterprise app
  └─ Post-call actions: ticket draft, customer summary. Also answers
     "what did we promise customer X?" inside the Gemini Enterprise app.
```

**Important design rule for latency:** the live in-call path goes **directly** from the gateway to Chirp 3, Gemini Flash and the Gemini Enterprise data store Search API. (Decided 29 Nov 2026 after Spike B: streamAssist takes ~19 s to first text; data-store search takes ~1.4 s. streamAssist stays for the Gemini Enterprise app, the "Deep answer" button and post-call work.) Do NOT route every utterance through the ADK agent on Agent Engine (extra network hop). The agent is for post-call actions and the Gemini Enterprise app.
(29 Nov 2026, M2: the live path uses **gemini-3.5-flash-lite** on the global endpoint, thinking MINIMAL. Measured p50 1.2 s vs 4.1 s for gemini-3.5-flash, which also had a 178 s outlier. Both are configurable in `gateway/app/config.py`.)

### Known facts and constraints (verify each against current Google docs before coding)
- streamAssist is for **read-only conversational retrieval** over Gemini Enterprise data stores. It does **not** run mutative actions, and it does **not** route to ADK/A2A agents registered in Gemini Enterprise. Write actions (tickets etc.) are our own code.
- Registering a custom ADK agent in Gemini Enterprise needs the **Standard or Plus** edition (or their 30-day trial). Business edition can't. If our access turns out to be Business only, tell me and we fall back to a no-code agent.
- Chirp 3 streaming does **not** do speaker diarization. That's why we capture two separate streams and label them ourselves.
- Speech-to-Text and the Live API expect **16 kHz, 16-bit PCM, mono, little-endian**. Browser audio is usually 48 kHz float32, so downsample in an AudioWorklet.
- Chrome `tabCapture`: get the stream ID in the service worker after a user gesture, then consume it in an **offscreen document**. Capturing a tab mutes it for the user, so route the captured audio back to the speakers with an AudioContext. Record from the offscreen document, not a content script.
- Chirp 3 may return Hindi words in Devanagari. Normalise to Latin script (Hinglish) with Gemini Flash before searching and before showing in the UI.
- Exact model names, API versions, SDK method names, supported regions for chirp_3, and pricing **change often**. Before writing any client code for a Google API, look up the current official docs (web search) and tell me which version you're using. Never guess an SDK method.

## Repo layout
```
echoops/
  CLAUDE.md
  extension/        Chrome MV3 extension, plain JavaScript (no build step unless needed)
  gateway/          Python 3.12, FastAPI + uvicorn, requirements.txt, pytest
  agent/            Python ADK agent + deploy script
  spikes/           M0 risk spikes (Python scripts)
  data/             Seed runbooks (markdown) and past tickets (JSON/markdown) for the data store
  eval/             Code-switching test set + scripts
  docs/             metrics.md, demo-script.md, setup.md
```

## Milestones (do them in order; show me a short plan before each one)

### M0 – Setup and three risk spikes (Day 1, 29–30 Nov)
- Write `docs/setup.md`: GCP project, APIs to enable, service account and roles, budget alert on the $100 credits, Gemini Enterprise app + data store setup. Give me click-by-click console steps where needed.
- Seed data: write 12–15 realistic runbooks and 15–20 past tickets for a fictional SaaS company "Acme Retail Cloud" (payments, login/SSO, API rate limits, webhooks, deploy rollbacks, certificate expiry, DB timeouts). Include error codes like `ERR_PAY_502`, `AUTH_401_SSO`, `RATE_429`. I'll upload them to Drive / Cloud Storage for the data store.
- **Spike A:** small Python script that streams a WAV file to Chirp 3 and prints interim and final results with timestamps. Test with one Hinglish recording.
- **Spike B:** small Python script that calls streamAssist with a question like "checkout failing with ERR_PAY_502 after cert rotation" and prints the answer and citations, with timing.
- **Spike C:** hello-world ADK agent deployed to Agent Engine and registered in Gemini Enterprise.
- Exit criteria: all three spikes work, and I know our real latency for STT and streamAssist. If a spike fails, stop and tell me the options.

### M1 – Audio pipeline end to end (Day 2)
- Extension: side panel with Start/Stop. On Start, capture the Meet tab audio + mic, downsample to 16 kHz PCM16, send ~100 ms chunks over one WebSocket with a speaker tag.
- Gateway: WebSocket endpoint, one Chirp 3 streaming session per speaker, handles stream restarts before Google's session time limit.
- Panel shows the live transcript labelled Customer / You with language tags.
- **Replay mode:** a dev option that streams a pre-recorded customer WAV instead of the tab audio. We'll use it for a reliable demo take and for repeatable latency tests.
- Exit: I can speak Hinglish on a Meet call and see both transcripts live.

### M2 – Understanding and grounded fix (Day 3)
- On each interim/final customer segment, call Gemini Flash with a strict JSON output schema: `{intent, entities:{errorCodes[], accountIds[], products[]}, sentiment:-1..1, normalizedText}`.
- **Speculative retrieval:** as soon as an error code or clear intent appears in an interim result, start the data-store search (then Gemini Flash for the fix card). Don't wait for the sentence to finish. Debounce so we don't spam queries.
- Fix card: title, 2–4 steps, citations (source title + link), and a short ready-to-say reply in the customer's language style (Hinglish if they spoke Hinglish).
- Sentiment meter in the panel.
- Exit: on the `ERR_PAY_502` scenario, the fix card with citations appears while the customer is still talking or within ~2 s of them finishing.

### M3 – Actions with approval (Day 4)
- "Create ticket" button: gateway (or ADK agent) drafts the ticket (title, summary, steps tried, severity, customer, error codes). Panel shows the draft, engineer edits/approves, then save to Firestore. Nothing is saved before approval.
- Deploy the ADK agent with tools: `draft_ticket`, `draft_customer_summary`, `get_call_notes(customer)`. Register it in Gemini Enterprise so I can ask "what did we promise Acme Retail?" there. Save each call summary as a doc in the Drive folder the data store indexes.
- Stretch only if time allows: Gmail draft of the customer summary, one Live API voice command ("show recent errors").

### M4 – Prove the three reviewer asks (Day 5)
- **Latency:** stamp every stage per utterance: audio chunk received, first interim transcript, final transcript, entities ready, retrieval started, first retrieval result, fix card rendered in the panel. Show a small latency badge in the panel (e.g. "transcript 420 ms · fix 1.6 s"). Write `eval/latency_report` that runs the replay WAVs N times with both streams active and outputs p50/p95 per stage as a markdown table.
- **Code-switching:** `eval/codeswitch/` with 15 short Hinglish support utterances (I'll record them, give me the script to read), expected transcripts, and expected entities. Script computes word error rate (after Latin-script normalisation) and exact-match rate for error codes / account IDs. Output a markdown table.
- **Cost per call:** count per call: STT minutes for each stream, Gemini input/output tokens per model, data-store search queries, streamAssist queries, Agent Engine calls. Multiply by unit prices from `gateway/pricing.yaml` (I'll fill in from the official pricing pages; you put clearly marked placeholders and the URLs). Show a "This call cost ₹X / $Y" card at the end of each call and store it in Firestore.
- Exit: `docs/metrics.md` has real latency, accuracy and cost tables I can screenshot for the video.

### M5 – Deploy, polish, demo (Day 6)
- Deploy the gateway to Cloud Run (min instances 1 during the demo to avoid cold starts, then scale back to 0). Point the extension to it.
- UI polish to match our mockup: three columns in the pop-out (transcript | fix + reply + similar tickets | customer context + sentiment), action bar at the bottom, 4 px corners, Material-style.
- `docs/demo-script.md`: a 90-second Hinglish support call scenario (ERR_PAY_502 after a cert rotation) with exact lines for "customer" and "engineer", and the shot list for the video.
- README with setup and run steps.

### Day 7 (5–6 Dec): buffer, record the demo video, submit.

## Working rules
- Before each milestone, show me a short plan and the files you'll touch. Then build in small steps and commit after each working step with clear messages.
- **Ask me before**: creating or deleting cloud resources, deploying, enabling paid APIs, or anything that costs money. Keep total spend well under $100 and remind me to check billing daily.
- Never commit secrets, keys or service-account JSON. Use Secret Manager on Cloud Run and a git-ignored `.env` locally.
- Prefer simple, readable code over clever abstractions. This is a 7-day prototype.
- Write unit tests for the parts that are easy to break: audio downsampling, JSON parsing of Gemini output, metric calculations.
- If something in this plan is wrong, outdated, or not possible with the current APIs, say so plainly and propose the closest working alternative. Don't silently change the architecture.
- Keep a running `docs/progress.md` with what works, what's blocked, and today's next step, so a new session can pick up immediately.
- At the end of each day, list 2–3 things worth a short build-in-public LinkedIn post or YouTube short (with what to screen-record).
