## Latency – 2026-11-29 23:05

5 replays of the ERR_PAY_502 call, **customer and engineer streams at the same time** (2 × Chirp 3 streams, us), gateway on Cloud Run (us-central1), Gemini gemini-3.5-flash-lite (global), knowledge search on acme-kb.
Measured from the moment the gateway received the audio at the end of the utterance.

| Stage | n | p50 | p95 | max |
|---|---|---|---|---|
| Interim transcript (any speaker) | 5 | 630 ms | 679 ms | 690 ms |
| Final transcript – customer | 35 | 604 ms | 745 ms | 974 ms |
| Final transcript – engineer (simultaneous stream) | 35 | 578 ms | 805 ms | 842 ms |
| Entities + Hinglish text ready | 35 | 1.53 s | 1.80 s | 1.80 s |
| Knowledge search started | 10 | 1.42 s | 1.54 s | 1.60 s |
| Knowledge search duration | 10 | 184 ms | 351 ms | 439 ms |
| Fix card written by Gemini (duration) | 10 | 1.04 s | 1.17 s | 1.17 s |
| **Fix card ready (from the triggering words)** | 10 | 2.71 s | 2.89 s | 2.96 s |
| Fix card shown before the customer stopped talking | 5 | 11.32 s | 11.62 s | 11.65 s |
