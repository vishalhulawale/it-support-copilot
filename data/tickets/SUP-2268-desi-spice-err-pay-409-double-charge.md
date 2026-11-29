# SUP-2268 – Shoppers report double charges; API returning ERR_PAY_409

- **Customer:** Desi Spice Co
- **Account ID:** ACR-13591 (Growth plan, custom checkout via API)
- **Product:** Payments Hub
- **Error codes:** ERR_PAY_409
- **Severity:** Sev 2
- **Opened:** 2026-09-16 12:00 IST via Google Meet call · **Resolved:** 2026-09-17 18:00 IST
- **Engineer:** Priya Nair · **Runbooks used:** RB-003
- **Status:** Resolved

## Customer report
> "Teen customers ne complain kiya ki unka paisa do baar kata. Aur hamare logs mein kabhi kabhi ERR_PAY_409 aata hai. Something is wrong with your payments."
> (Farhan Qureshi, CTO)

## Steps tried
1. Checked the 3 orders: two had one captured attempt + one *authorised, auto-void pending* (temporary bank holds). One order had **two captured** attempts.
2. API logs: the merchant used `cartId` as the `Idempotency-Key`. When a shopper changed the quantity and paid again, the same key arrived with a different amount → `ERR_PAY_409`. Their client then retried **without** an idempotency key, creating a second capture.

## Root cause
Idempotency key reused across different payment attempts, plus a fallback retry without any key.

## Resolution
1. Refunded the duplicate capture on the one real double-charged order.
2. Explained to the customer that the other two were temporary holds that clear in 5–7 working days.
3. The customer changed the key to `cartId:attemptNumber` and removed the key-less retry. No new 409s in 7 days.

## Commitments made to the customer
- Refund of ₹2,340 for the duplicate capture, initiated 2026-09-16 (shopper receives it in 5–7 working days).
- Priya to share a sequence diagram of the correct retry flow. Sent 2026-09-17.
