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
