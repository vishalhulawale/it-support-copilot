# RB-014 – Database timeouts (DB_TIMEOUT_5003, DB_POOL_EXHAUSTED)

Products: Storefront, Public API · Error codes: DB_TIMEOUT_5003, DB_POOL_EXHAUSTED · Last reviewed: 2026-11-17 · Owner: Platform Support

## Symptoms
- Storefront pages or the admin dashboard load slowly, then show "Something went wrong (503)".
- API responses: `503 {"error":"DB_TIMEOUT_5003"}` or `{"error":"DB_POOL_EXHAUSTED"}`.
- Often during sale events or right after a merchant runs a big export or report.

## Background
Each merchant tenant has a connection pool (Growth: 40 connections, Enterprise: 120). A query running longer than 5 s is cancelled with `DB_TIMEOUT_5003`. When every connection is busy for more than 2 s, new requests get `DB_POOL_EXHAUSTED`.

## Likely causes
1. A **heavy admin report or CSV export** over a long date range (for example, all orders for 2 years) holding connections.
2. **Unfiltered API list calls**, e.g. `GET /v2/orders` without `updated_since`, paginating through everything every few minutes.
3. A **custom storefront app** doing N+1 queries on the product listing page.
4. A platform-wide database incident (check `#platform-status`).

## Diagnose
Admin console → Accounts → `ACR-xxxxx` → **Database → Top queries (last 1 h)** and **Pool usage**. Look for one query family above 50 % of DB time, or pool usage pinned at 100 %.

## Fix
- Cancel long-running exports (Database → Running jobs → Cancel); ask the merchant to use **Scheduled exports**, which run on a read replica.
- Add `updated_since` and `limit=100` to API list calls; use webhooks instead of polling (RB-010).
- Disable the offending storefront app (Apps → Disable) and contact its developer.
- Sale events: Enterprise merchants can request a temporary pool increase via the Account Manager 3 business days ahead.

## What to tell the customer
- Hinglish: "Aapke account pe ek bada orders export chal raha hai jo database connections hold kar raha hai, isliye store slow hai. Main use cancel kar raha hoon. Aage se Scheduled export use kijiye, wo replica pe chalta hai aur store ko slow nahi karta."

## Escalate when
Pool exhausted with no obvious heavy query, or several merchants affected → Platform on-call, Sev 1.

## Related
RB-008 · RB-010 · RB-013 · SUP-2272, SUP-2321
