# RB-015 – Inventory sync errors (INV_SYNC_422)

Product: Inventory Sync · Error codes: INV_SYNC_422 · Last reviewed: 2026-10-15 · Owner: Merchant Support

## Symptoms
- Stock levels on the storefront don't match the merchant's warehouse / ERP.
- Inventory Sync → Runs shows *Completed with errors*; the error report lists rows with `INV_SYNC_422`.

## Validation rules (each failing row is skipped; other rows still import)
| Reason code | Rule |
|---|---|
| `sku_not_found` | SKU must already exist in the catalogue (case-sensitive) |
| `invalid_quantity` | Whole number from 0 to 1,000,000; no decimals, no negatives |
| `unknown_warehouse` | Warehouse code must match Settings → Locations (e.g. `BLR-01`, `DEL-02`) |
| `duplicate_row` | The same SKU + warehouse appears twice in one file |

## Likely causes
1. The ERP export changed SKU case or added spaces (`ABC-123 ` vs `ABC-123`).
2. A new warehouse was added in the ERP but not in Acme Locations.
3. The quantity column is exported with decimals (`12.0`) from Excel.

## Fix
- Download the error report (Runs → run → **Error rows CSV**), fix, and re-upload only those rows.
- Turn on **Trim whitespace** and **Case-insensitive SKU match** under Inventory Sync → Settings.
- Add the missing warehouse under Settings → Locations, then re-run.
- For large catalogues, use `POST /v2/bulk/inventory` instead of per-SKU calls (RB-008).

## What to tell the customer
- Hinglish: "Aapki file mein kuch SKUs ke end mein space aa raha hai aur DEL-03 warehouse Acme mein add nahi hai. Settings mein 'Trim whitespace' on kar dijiye aur DEL-03 location add kar dijiye, phir sync dobara chalaiye."

## Related
RB-008 · SUP-2279
