## How to read these numbers

**1. Latency with simultaneous streams.** Speech-to-Text runs one Chirp 3 stream per speaker (Chirp 3
streaming has no diarisation), and both run at the same time in every test. The engineer's stream adds no
measurable delay to the customer's: final transcripts for both arrive in about **0.9 s at p50**.
The fix card doesn't wait for the end of the sentence. It is built as soon as an error code or a clear
problem is understood, so in the demo call it is on screen **about 10 s before the customer stops talking**.
For the engineer, the answer is effectively instant when the customer finishes.

Where the time goes (p50): speech endpointing + final transcript ≈ 0.9 s → Gemini Flash-Lite understanding ≈ 1.1 s
→ knowledge search ≈ 1.0 s → Gemini writes the fix card ≈ 1.3 s.

Honesty notes:
- Two 5-run reports on 29 Nov 2026 (21:36 and 21:39) had the same p50 but different tails: the first had
  transcript p95 2.7 s and fix-card p95 7.6 s, the second 1.07 s and 4.8 s. The tail comes from shared
  Google endpoints (the `global` Gemini endpoint returned 429s during the day). We retry with backoff
  and send a second "hedged" request after 2.5 s to cut the tail.
- Sub-second holds for the **transcript** at p50. Fix cards take ~4–5 s from the triggering words. That is
  fast enough because they arrive while the customer is still speaking, not after.
- Measured with the gateway on a laptop in India talking to Google's `us` and `global` endpoints; Cloud Run
  in us-central1 should be the same or faster.

**2. Code-switching.** Chirp 3 is given `hi-IN` and `en-IN` together and returns Hindi in Devanagari with
English terms in Latin script (see the language tags). Gemini then rewrites each phrase into Latin-script
Hinglish and canonicalises spoken codes ("ERR पे 502" → `ERR_PAY_502`, "ACR 10156" → `ACR-10156`) before
search and display.

Honesty notes:
- The 15 test clips (29 Nov 2026) are **synthetic**: ElevenLabs text-to-speech with four different Indian
  Hindi voices (2 male, 2 female), Hindi words written in Devanagari so they are pronounced naturally.
  Studio-clean TTS is easier than a real phone/Meet call; human recordings will replace them before the video.
- The first run scored only 5/13 error codes: speech was right, but Gemini invented its own spellings
  (`ERR_DB_5003` for `DB_TIMEOUT_5003`). We now give the understanding prompt Acme's error-code catalogue
  (`gateway/app/error_codes.py`, kept in sync with the KB by a test) → 13/13. Account IDs are canonicalised
  in code (`ACR-` + 5 digits), not by the model.
- The scorer treats spacing ("roll back"/"rollback") and spoken code forms ("DB time out 5003") the same in
  reference and transcript; real slips ("pe" → "par", "key" → "ki") still count.
- The latency and cost tables below were measured before the catalogue was added to the prompt
  (≈ +350 input tokens per understanding call, ≈ +$0.0005 per call).

**3. Cost.** Usage is counted on every call by the gateway (audio seconds per stream, Gemini tokens per
model, search queries) and multiplied by the unit prices in `gateway/pricing.yaml`. The panel shows the
total at the end of each call, and Firestore keeps it per call in `metrics/{callId}`.
