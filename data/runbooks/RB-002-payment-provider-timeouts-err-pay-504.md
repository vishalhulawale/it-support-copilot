# RB-002 – Payment provider timeouts (ERR_PAY_504)

Product: Payments Hub · Error codes: ERR_PAY_504 · Last reviewed: 2026-09-18 · Owner: Payments Support

## Symptoms
- Checkout spinner runs for about 25 s, then "Payment is taking longer than expected".
- Failed payments list shows `ERR_PAY_504`. Usually intermittent: 5–40 % of attempts.
- Often several merchants report it at the same time. That points to a processor-wide issue.

## Likely causes
1. NovaPay degraded performance (most common during sale events and bank maintenance windows, typically 23:00–02:00 IST).
2. A specific issuing bank is slow (only one card BIN range affected).
3. Rarely: Acme egress proxy saturation (Platform team).

## Diagnose
1. Check status.novapay.example and the internal `#processor-status` channel.
2. Admin console → Payments Hub → **Latency by processor** (last 1 h). NovaPay p95 above 15 s confirms cause 1.
3. Filter failed payments by card BIN. One BIN prefix accounting for over 70 % → cause 2.
4. If all processors are slow, including SwiftUPI → Platform on-call (cause 3).

## Fix / workaround
- Processor incident: enable **Fallback routing → SwiftUPI** for affected merchants, and post a status update. No merchant-side action needed.
- Single bank: nothing to fix on our side. Advise shoppers to use another card or UPI.
- Recover orders with **Retry payment link** once latency is normal again.
- **Important:** a timeout doesn't mean the shopper wasn't charged. Use **Reconcile with processor** (Orders → ⋮) before retrying, to avoid double charges (RB-003).

## What to tell the customer
- English: "Our payment partner is responding slowly right now. It's not a configuration problem on your side. I've enabled UPI fallback, and we'll share an update in 30 minutes."
- Hinglish: "Abhi hamare payment partner ki taraf se response slow aa raha hai, aapki setting mein koi problem nahi hai. Maine UPI fallback on kar diya hai, 30 minute mein update dete hain."

## Escalate when
Over 20 % failures for more than 15 min → Sev 1, Payments on-call.

## Related
RB-001 · RB-003 · POL-001 · SUP-2240
