## How to read these numbers

**1. Latency with simultaneous streams.** Speech-to-Text runs one Chirp 3 stream per speaker (Chirp 3
streaming has no diarisation), and both run at the same time in every test. The engineer's stream adds no
measurable delay to the customer's: final transcripts for both arrive in about **0.6 s at p50** (p95 0.8 s).
The fix card doesn't wait for the end of the sentence. It is built as soon as an error code or a clear
problem is understood, so in the demo call it is on screen **about 11 s before the customer stops talking**, 2.7 s (p50) after the
words that triggered it.
For the engineer, the answer is effectively instant when the customer finishes.

Where the time goes (p50, Cloud Run): speech endpointing + final transcript ≈ 0.6 s → Gemini Flash-Lite
understanding ≈ 0.9 s → knowledge search ≈ 0.2 s → Gemini writes the fix card ≈ 1.0 s.

Honesty notes:
- Earlier runs from a laptop in India (29 Nov 2026, 21:36 and 21:39) were slower: transcript p50 0.9 s,
  fix card p50 4.3–4.5 s, and one run had a long tail (fix card p95 7.6 s) when the shared `global` Gemini
  endpoint returned 429s. We retry with backoff and send a second "hedged" request after 2.5 s to cut
  the tail. The numbers below are from the deployed gateway on Cloud Run (us-central1, 23:05).
- Sub-second holds for the **transcript** (p50 and p95). Fix cards take ~2.7 s from the triggering words;
  that is fast enough because they arrive while the customer is still speaking, not after.
- The replay client runs on a laptop in India; the times are measured inside the gateway, from when it
  received the audio, so the network hop from the engineer's browser to Cloud Run is not included.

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
- All tables below use the current prompt (with the catalogue): it added ≈ 2.5k input tokens per call
  (≈ +$0.0008).

**3. Cost.** Usage is counted on every call by the gateway (audio seconds per stream, Gemini tokens per
model, search queries) and multiplied by the unit prices in `gateway/pricing.yaml`. The panel shows the
total at the end of each call, and Firestore keeps it per call in `metrics/{callId}`.
