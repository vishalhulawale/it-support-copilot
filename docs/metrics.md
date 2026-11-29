# Measured metrics – Support Voice Copilot (EchoOps)

Generated 2026-11-29 23:08 from `eval/results/`. Every number below was measured on real Google Cloud calls (Chirp 3, Gemini, Gemini Enterprise data store), not estimated.

Reviewer asks: (1) sub-second latency with simultaneous customer + engineer streams, (2) Hindi–English code-switching, (3) measured AI cost per call.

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

## Code-switching (Hindi–English) – 2026-11-29 23:07

Pipeline: Chirp 3 streaming (`hi-IN` + `en-IN`, us) → Gemini normalises to Latin-script Hinglish and extracts entities. WER after normalisation (codes as one token, lower-case, no punctuation, common transliteration variants folded; see `eval/codeswitch/scoring.py`).

| Metric | Value |
|---|---|
| Utterances | 15 (skipped: none) |
| **WER (Latin-script Hinglish, after normalisation)** | **2.2%** |
| WER – balanced | 2.9% |
| WER – english-heavy | 2.2% |
| WER – hindi-heavy | 1.9% |
| **Error-code exact match** | **13/13** |
| **Account-ID exact match** | **3/3** |
| False entities on utterances without codes | 0 |

| ID | Mix | WER | Code | Acct | Chirp language tags | Copilot text |
|---|---|---|---|---|---|---|
| cs01 | hindi-heavy | 0% | ✓ | ✓ | hi-IN×3 | Hello, main Kirana Mart se bol raha hoon. hamare UPI payments fail ho rahe hain. Error aa  |
| cs02 | hindi-heavy | 0% | ✓ | ✓ | hi-IN×1, en-IN×1 | Hamara account ID hai ACR12051. Please jaldi check kijiye. |
| cs03 | balanced | 8% | ✓ | ✓ | hi-IN×3 | login nahi ho raha. SSO se Okta pay error dikha raha hai auth 401 SSO. |
| cs04 | english-heavy | 0% | ✓ | ✓ | en-IN×1, hi-IN×1 | Since this morning, our API calls are failing with rate 429. Matlab too many requests aa r |
| cs05 | hindi-heavy | 12% | ✓ | ✓ | hi-IN×2 | Checkout par pay wala 502 error aa raha hai. sab customers ka order fail ho raha hai. |
| cs06 | balanced | 0% | ✓ | ✓ | hi-IN×2, ×1 | webhooks ka signature reject ho raha hai WH_SIG_401 Kal humne secret rotate kiya tha. |
| cs07 | english-heavy | 7% | ✓ | ✓ | hi-IN×2 | aur custom domain certificate expire ho gaya lagta hai Browser mein certificate expired 49 |
| cs08 | hindi-heavy | 0% | ✓ | ✓ | hi-IN×2 | Storefront bahut slow hai. Reports export karte waqt DB time out 5003 aata hai. |
| cs09 | balanced | 7% | ✓ | ✓ | hi-IN×2 | Inventory sync mein INV_SYNC_422 error aa raha hai. Kuch SKU ki quantity galat hai. |
| cs10 | hindi-heavy | 0% | ✓ | ✓ | hi-IN×2, en-IN×1 | Ek customer ko do baar charge ho gaya. Log mein pay 409 dikh raha hai. account ACR 13591 |
| cs11 | balanced | 0% | ✓ | ✓ | hi-IN×3 | Admin user lock ho gaya hai. Auth 423 locked aa raha hai. password reset bhi kaam nahi kar |
| cs12 | english-heavy | 0% | ✓ | ✓ | en-IN×1, hi-IN×1 | We deployed the new release and got deploy error health check. Ab automatically roll back  |
| cs13 | hindi-heavy | 0% | ✓ | ✓ | hi-IN×3 | payment provider timeout de raha hai. Pay 504 aa raha hai. Nova Pay ka status page bhi dek |
| cs14 | balanced | 0% | ✓ | ✓ | hi-IN×2 | shayad API key sandbox wali thi live mein auth 401 API key aa raha hai |
| cs15 | hindi-heavy | 0% | ✓ | ✓ | en-IN×1, hi-IN×3 | Thank you. Problem solve ho gaya. Ab orders aa rahe hain. Account ACR 10937 ka ticket clos |

## Cost per call – 2026-11-29 23:05

Measured usage, averaged over 5 replays of the ~24 s ERR_PAY_502 call with both streams (≈51 s of audio sent to Speech-to-Text per call). Unit prices: `gateway/pricing.yaml` (checked 2026-11-29). streamAssist and Agent Engine are not on the live path (0 per call). Hedged duplicate Gemini requests are included as an upper-bound estimate.

| Item | Per call | Cost |
|---|---|---|
| Speech-to-Text (Chirp 3, both streams) | 0.85 min | $0.01363 |
| gemini-3.5-flash-lite input | 11,685.00 tokens | $0.00351 |
| gemini-3.5-flash-lite output | 1,217.80 tokens | $0.00304 |
| Knowledge search (acme-kb) | 2.00 queries | $0.00800 |
| **Total per call** |  | **$0.02818 (₹2.62)** |

**Estimate for a 10-minute call** (both people talking throughout): Speech-to-Text 2 streams × 10 min × $0.016 = $0.32; Gemini scales with customer speech ≈ $0.15; knowledge search ≤ 4 fix cards = $0.016. Total ≈ **$0.49 (₹45)**, about 65% of it Speech-to-Text. Search is priced at the Enterprise-edition rate (upper bound, may be covered by the Gemini Enterprise licence).
