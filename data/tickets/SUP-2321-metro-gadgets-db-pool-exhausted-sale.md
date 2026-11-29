# SUP-2321 – Storefront 503s during flash sale (DB_POOL_EXHAUSTED)

- **Customer:** Metro Gadgets Hub
- **Account ID:** ACR-10156 (Enterprise plan)
- **Product:** Storefront
- **Error codes:** DB_POOL_EXHAUSTED, DB_TIMEOUT_5003
- **Severity:** Sev 1 (about 30 % of page loads failing)
- **Opened:** 2026-11-14 20:02 IST via Google Meet call · **Resolved:** 2026-11-14 20:40 IST
- **Engineer:** Rohit Verma · **Runbooks used:** RB-014, POL-001
- **Status:** Resolved

## Customer report
> "Flash sale 8 baje start hui aur site pe 503 aa raha hai. Something went wrong page. Please jaldi dekhiye, iPhone deal live hai!"
> (Sanjay Kulkarni, Head of E-commerce)

## Steps tried
1. Pool usage: 120/120 (Enterprise). Top queries: one query family from the **"Recently viewed" storefront app** using 64 % of DB time, with N+1 queries per product tile.
2. No heavy exports were running. Platform status was normal.

## Root cause
A third-party storefront app ran one query per product tile on high-traffic listing pages. Under flash-sale load, this exhausted the pool.

## Resolution
1. With the customer's OK, disabled the "Recently viewed" app at 20:18 (Apps → Disable). Pool usage dropped to 35/120; 503s stopped by 20:21.
2. Paged Platform on-call per POL-001 (Sev 1) to confirm there was no platform issue. Confirmed at 20:30.

## Commitments made to the customer
- RCA by **2026-11-19**. Sent on 2026-11-18.
- Rohit promised to contact the app developer with the query evidence. Done on 2026-11-15; the developer shipped a fix on 2026-11-21.
- The customer asked about a pool increase for the next sale. Told them Enterprise can request a temporary increase through the Account Manager 3 business days ahead; no promise made.
