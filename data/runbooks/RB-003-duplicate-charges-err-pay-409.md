# RB-003 – Duplicate charges and ERR_PAY_409

Product: Payments Hub · Error codes: ERR_PAY_409 · Last reviewed: 2026-08-22 · Owner: Payments Support

## Symptoms
- A shopper says they were charged twice for one order, or
- The merchant's API integration gets `409 ERR_PAY_409 duplicate_payment_attempt`.

## Background
Every payment request needs an `Idempotency-Key` header. Retries with the same key within 24 h return the original result instead of charging again. `ERR_PAY_409` means "this key was already used with a *different* request body".

## Diagnose
1. Get the order ID and the shopper's bank reference (UTR / ARN).
2. Orders → order → **Payment attempts** tab. Two *captured* attempts = real double charge. One captured + one *authorised, auto-void pending* = the bank shows a temporary hold that drops off in 5–7 working days.
3. For API merchants: check request logs (Developer → Logs) for repeated keys with different amounts. That usually means the merchant reuses the cart ID as the idempotency key after the cart changes.

## Fix
- Real double capture: Orders → **Refund** the duplicate attempt (full amount). Refunds reach the shopper in 5–7 working days.
- Temporary hold: explain it. No action needed.
- API integration: the key must be unique per *payment attempt*, e.g. `cartId + ":" + attemptNumber`.

## What to tell the customer
- English: "One payment is captured; the other is only a temporary hold that the bank releases on its own in 5–7 working days. If both had been captured, I'd start a refund right now."
- Hinglish: "Ek payment captured hai aur doosra sirf temporary hold hai, woh 5–7 working days mein bank khud release kar dega. Agar dono captured hote to main abhi refund initiate kar deta."

## Related
RB-002 · SUP-2268
