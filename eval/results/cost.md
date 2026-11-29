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
