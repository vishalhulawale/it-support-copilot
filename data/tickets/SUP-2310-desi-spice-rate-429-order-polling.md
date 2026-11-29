# SUP-2310 – RATE_429 during sale from order polling middleware

- **Customer:** Desi Spice Co
- **Account ID:** ACR-13591 (Growth plan)
- **Product:** Public API
- **Error codes:** RATE_429
- **Severity:** Sev 2 (orders reaching the warehouse late during the sale)
- **Opened:** 2026-11-04 19:15 IST via Google Meet call · **Resolved:** 2026-11-05 13:00 IST
- **Engineer:** Karan Mehta · **Runbooks used:** RB-008, RB-010
- **Status:** Resolved

## Customer report
> "Sale chal rahi hai aur hamara warehouse system orders 20-30 minute late le raha hai. Logs mein bahut saare 429 Too Many Requests."
> (Farhan Qureshi, CTO)

## Steps tried
1. API usage: `GET /v2/orders` called every second **without** `updated_since`, paging through all open orders (about 40 calls per cycle).
2. Combined with storefront traffic, the account stayed at the 50 rps Growth limit.

## Root cause
Full order polling every second instead of incremental fetches or webhooks.

## Resolution
1. Immediate: the customer reduced polling to every 15 s and added `updated_since`. 429s stopped within 10 minutes.
2. Next day: moved to the `order.created` and `order.updated` webhooks, with a 10-minute `updated_since` reconciliation job.

## Commitments made to the customer
- The customer asked for a temporary 2× limit for the next sale on **2026-11-28**. Karan forwarded it to the Account Manager and said he'd confirm in writing. The Account Manager approved it on 2026-11-07 for 27–29 Nov.
