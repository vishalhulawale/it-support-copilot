## Latency – 2026-11-29 21:39

5 replays of the ERR_PAY_502 call, **customer and engineer streams at the same time** (2 × Chirp 3 streams, us), gateway on this PC, Gemini gemini-3.5-flash-lite (global), knowledge search on acme-kb.
Measured from the moment the gateway received the audio at the end of the utterance.

| Stage | n | p50 | p95 | max |
|---|---|---|---|---|
| Interim transcript (any speaker) | 5 | 905 ms | 931 ms | 937 ms |
| Final transcript – customer | 35 | 906 ms | 1.07 s | 1.38 s |
| Final transcript – engineer (simultaneous stream) | 35 | 921 ms | 1.15 s | 1.53 s |
| Entities + Hinglish text ready | 35 | 2.12 s | 2.41 s | 2.44 s |
| Knowledge search started | 10 | 2.00 s | 2.33 s | 2.44 s |
| Knowledge search duration | 10 | 1.02 s | 1.02 s | 1.03 s |
| Fix card written by Gemini (duration) | 10 | 1.31 s | 1.47 s | 1.53 s |
| **Fix card ready (from the triggering words)** | 10 | 4.34 s | 4.78 s | 5.00 s |
| Fix card shown before the customer stopped talking | 5 | 10.06 s | 10.34 s | 10.41 s |
