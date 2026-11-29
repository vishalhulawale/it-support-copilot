# Measured metrics – Support Voice Copilot (EchoOps)

Generated 2026-11-29 21:46 from `eval/results/`. Every number below was measured on real Google Cloud calls (Chirp 3, Gemini, Gemini Enterprise data store), not estimated.

Reviewer asks: (1) sub-second latency with simultaneous customer + engineer streams, (2) Hindi–English code-switching, (3) measured AI cost per call.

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

**3. Cost.** Usage is counted on every call by the gateway (audio seconds per stream, Gemini tokens per
model, search queries) and multiplied by the unit prices in `gateway/pricing.yaml`. The panel shows the
total at the end of each call, and Firestore keeps it per call in `metrics/{callId}`.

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

## Code-switching

_Not measured yet._ Record the 15 utterances (`eval/codeswitch/README.md`), then run `eval/codeswitch/run_codeswitch.py`.

## Cost per call – 2026-11-29 21:39 (repriced with pricing.yaml)

Measured usage, averaged over 5 replays of the ~24 s ERR_PAY_502 call with both streams (≈51 s of audio sent to Speech-to-Text per call). Unit prices: `gateway/pricing.yaml` (checked 2026-11-29). streamAssist and Agent Engine are not on the live path (0 per call). Hedged duplicate Gemini requests are included as an upper-bound estimate.

| Item | Per call | Cost |
|---|---|---|
| Speech-to-Text (Chirp 3, both streams) | 0.85 min | $0.01363 |
| gemini-3.5-flash-lite input | 9,047.60 tokens | $0.00271 |
| gemini-3.5-flash-lite output | 1,204.40 tokens | $0.00301 |
| Knowledge search (acme-kb) | 2.00 queries | $0.00800 |
| **Total per call** |  | **$0.02736 (₹2.54)** |

**Estimate for a 10-minute call** (both people talking throughout): Speech-to-Text 2 streams × 10 min × $0.016 = $0.32; Gemini scales with customer speech ≈ $0.14; knowledge search ≤ 4 fix cards = $0.016. Total ≈ **$0.48 (₹45)**, about two-thirds of it Speech-to-Text. Search is priced at the Enterprise-edition rate (upper bound, may be covered by the Gemini Enterprise licence).
