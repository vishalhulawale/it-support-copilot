# RB-008 – API rate limits (RATE_429)

Product: Public API · Error codes: RATE_429 · Last reviewed: 2026-11-05 · Owner: Developer Support

## Symptoms
API returns `429 Too Many Requests` with body `{"error":"RATE_429"}` and headers `Retry-After`, `X-RateLimit-Limit`, `X-RateLimit-Remaining`.

## Limits by plan (per account, all API keys combined)
| Plan | Requests / second | Burst | Bulk endpoints (`/v2/bulk/*`) |
|---|---|---|---|
| Starter | 10 | 20 | not available |
| Growth | 50 | 100 | 2 concurrent jobs |
| Enterprise | 200 | 400 | 10 concurrent jobs |

## Likely causes
1. **Catalogue or inventory sync scripts** calling `PUT /v2/products/{id}` once per SKU in a tight loop (most common). Thousands of SKUs exceed 50 rps within seconds.
2. A retry loop without back-off after an earlier error, which multiplies traffic.
3. A sale event: storefront traffic grows and the merchant's middleware polls orders every second.

## Diagnose
Developer → **API usage** → per-endpoint graph for the last 24 h. A flat line at the plan limit means it's being throttled.

## Fix
- Switch per-SKU updates to **`POST /v2/bulk/inventory`** (up to 5,000 SKUs per job).
- Honour `Retry-After`; use exponential back-off with jitter (1 s, 2 s, 4 s, max 30 s).
- Replace order polling with the **`order.created` webhook** (RB-010).
- **Temporary limit increase** for a sale event: up to 2× for 72 h. Request it via the Account Manager at least 2 business days ahead. Support cannot raise limits directly.

## What to tell the customer
- English: "Your sync job sends one request per product, so it hits the 50-per-second limit on the Growth plan. Moving it to the bulk inventory endpoint takes it down to a few calls, and the 429s stop."
- Hinglish: "Aapka sync script har product ke liye alag call kar raha hai, isliye Growth plan ki 50 per second limit hit ho rahi hai. Bulk inventory endpoint use karenge to 429 band ho jayega."

## Related
RB-010 · RB-015 · SUP-2244, SUP-2310
