# SUP-2272 – Storefront and admin slow, DB_TIMEOUT_5003 during order export

- **Customer:** FreshBasket Grocers
- **Account ID:** ACR-13308 (Growth plan)
- **Product:** Storefront, Admin
- **Error codes:** DB_TIMEOUT_5003, DB_POOL_EXHAUSTED
- **Severity:** Sev 2
- **Opened:** 2026-09-22 11:20 IST via Google Meet call · **Resolved:** 2026-09-22 11:45 IST
- **Engineer:** Imran Shaikh · **Runbooks used:** RB-014
- **Status:** Resolved

## Customer report
> "Store bahut slow chal raha hai, admin bhi 503 de raha hai. Pichhle aadhe ghante se. We didn't change anything."
> (Lakshmi Iyer, Operations Head)

## Steps tried
1. Database → Pool usage: pinned at 40/40 since 10:52.
2. Top queries: an orders CSV export covering **2024-01-01 to today** was using 78 % of DB time, started by a finance team member at 10:51.

## Root cause
A 2-year orders export ran on the primary database and held connections, starving the storefront.

## Resolution
1. Cancelled the export (Database → Running jobs → Cancel). Pool usage dropped to 6/40 within a minute.
2. Set up a **Scheduled export** on the read replica for the finance team, delivered to their email at 06:00 daily.

## Commitments made to the customer
- Imran promised to send a short guide on Scheduled exports for the finance team. Sent the same day.
