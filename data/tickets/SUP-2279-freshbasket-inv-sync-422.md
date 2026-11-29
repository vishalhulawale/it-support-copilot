# SUP-2279 – Inventory sync completed with errors (INV_SYNC_422)

- **Customer:** FreshBasket Grocers
- **Account ID:** ACR-13308 (Growth plan)
- **Product:** Inventory Sync
- **Error codes:** INV_SYNC_422
- **Severity:** Sev 3
- **Opened:** 2026-09-30 15:10 IST via email · **Resolved:** 2026-10-01 11:00 IST
- **Engineer:** Priya Nair · **Runbooks used:** RB-015
- **Status:** Resolved

## Customer report
> "Website pe stock galat dikh raha hai. Sync run 'completed with errors' bol raha hai, 1,200 rows fail."
> (Lakshmi Iyer, Operations Head)

## Steps tried
1. Error rows CSV: 940 rows `sku_not_found`, 260 rows `unknown_warehouse` (`DEL-03`).
2. The `sku_not_found` rows had trailing spaces after the SKU (new ERP export template).

## Root cause
A new ERP export template added trailing whitespace to SKUs; a new Delhi warehouse `DEL-03` existed in the ERP but not in Acme Locations.

## Resolution
1. Enabled **Trim whitespace** in Inventory Sync settings.
2. The customer added the `DEL-03` location.
3. Re-ran the sync: 0 errors.

## Commitments made to the customer
- Priya promised to check that their scheduled 06:00 sync ran cleanly the next morning and to email confirmation. Confirmed on 2026-10-01.
