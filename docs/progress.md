# Progress log

## Current milestone: M0 – Setup and three risk spikes

### Done (29 Nov 2026)
- CLAUDE.md: **all backend services are Python** (FastAPI gateway, Python spikes, Python ADK agent). The extension stays JavaScript.
- `docs/setup.md`: full setup guide with a **who-does-what** split. The user installs gcloud and logs in; Claude runs all resource creation after the user OKs each step.
- `.gitignore`, `.env.example`.
- Seed knowledge base in `data/`: error-code catalogue, POL-001 severity policy, 15 runbooks (RB-001…RB-015), 19 past tickets (SUP-2240…SUP-2334). The demo path is `ERR_PAY_502` after cert rotation → RB-001, RB-011, SUP-2291, SUP-2317, SUP-2240.

### Waiting on the user
- [ ] Install Python 3.12 (setup §0)
- [ ] Install the Google Cloud CLI, `gcloud init`, `gcloud auth application-default login` (setup §1), then say "gcloud is ready"
- [ ] Tell Claude which billing account holds the $100 credits

### Next steps (Claude, after hand-over; each needs the user's OK)
1. Create project, link billing, budget alert, enable APIs (setup §2–4)
2. Bucket + upload seed data (setup §6)
3. **User:** activate Gemini Enterprise edition/trial (setup §7.1). **Watch for:** Business-only edition, or a personal-Gmail/no-org block
4. Data store + app (setup §7.2–7.4), console smoke test
5. Spike A (Chirp 3 streaming, Python), Spike B (streamAssist, Python), Spike C (ADK agent)

### Open risks / decisions
- **Gemini Enterprise edition & identity:** custom ADK agent registration needs Standard/Plus. A personal Gmail account may not be enough. Unknown until §7.1.
- **Drive vs Cloud Storage for call summaries (M3):** the Drive connector usually needs Google Workspace. If we don't have it, propose writing summaries to the Cloud Storage bucket with periodic data-store sync. To be decided in M3. The architecture hasn't changed yet.
- **Chirp 3 region:** `asia-south1` planned; Spike A confirms it.
- **Gemini Flash model ID:** `gemini-2.5-flash` is GA; Gemini 3 Flash showed as preview in search results. Pick in M2 after checking the current model list.

### Measured numbers
None yet (Spikes A/B produce the first STT and streamAssist latencies).
