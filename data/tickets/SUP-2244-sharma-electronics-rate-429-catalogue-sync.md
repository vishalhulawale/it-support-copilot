# SUP-2244 – RATE_429 errors from nightly catalogue sync

- **Customer:** Sharma Electronics
- **Account ID:** ACR-10482 (Growth plan)
- **Product:** Public API
- **Error codes:** RATE_429
- **Severity:** Sev 3
- **Opened:** 2026-08-19 10:30 IST via email, then call · **Resolved:** 2026-08-21 16:00 IST
- **Engineer:** Priya Nair · **Runbooks used:** RB-008
- **Status:** Resolved

## Customer report
> "Our nightly price and stock sync is failing half way with 429 Too Many Requests. Around 3,000 products update nahi ho rahe."
> (Amit Joshi, Developer at Sharma Electronics)

## Steps tried
1. API usage graph: flat at 50 rps (the Growth limit) from 02:00 to 02:40 every night.
2. Logs: one `PUT /v2/products/{id}` per SKU, about 8,000 calls, with immediate retries on 429 and no back-off.

## Root cause
The sync script sent per-SKU updates in a tight loop and retried instantly on 429, which multiplied traffic.

## Resolution
- Shared the `POST /v2/bulk/inventory` example (5,000 SKUs per job) and the back-off guidance from RB-008.
- The customer rewrote the job to use 2 bulk calls. The next night's sync finished in 3 minutes with zero 429s.

## Commitments made to the customer
- Priya promised a sample bulk-inventory script in Python. Sent 2026-08-20.
- The customer asked for a permanent limit increase. Explained that limits are per plan; a temporary 2× raise for sales goes through the Account Manager.

## Notes
The same customer later had a Sev 1 payments issue (SUP-2291).
