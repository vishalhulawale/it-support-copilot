# SUP-2240 – ERR_PAY_502 during sale caused by NovaPay outage (not a certificate issue)

- **Customer:** UrbanThreads Fashion
- **Account ID:** ACR-12051 (Enterprise plan, Acme-managed processor credentials)
- **Product:** Payments Hub
- **Error codes:** ERR_PAY_502, ERR_PAY_504
- **Severity:** Sev 1
- **Opened:** 2026-08-14 21:05 IST via Google Meet call · **Resolved:** 2026-08-14 22:40 IST (1 h 35 min)
- **Engineer:** Karan Mehta · **Runbooks used:** RB-001, RB-002
- **Status:** Resolved

## Customer report
> "Independence Day sale abhi start hui hai aur 40 percent payments fail ho rahe hain. Kuch ERR_PAY_502 aur kuch 504. Kya aapne kuch change kiya hai? We haven't touched any settings."
> (Vikram Singh, E-commerce Manager)

## Steps tried
1. Connection health: **green**, handshake OK, so it wasn't a certificate problem.
2. Errors showed `upstream_status=503` and `504` from NovaPay; Latency by processor showed NovaPay p95 at 22 s.
3. `#processor-status` confirmed a NovaPay incident affecting several merchants.

## Root cause
NovaPay had a partial outage (its card authorisation cluster was overloaded) from 20:58 to 22:31 IST. Not caused by the merchant or by Acme.

## Resolution
1. Enabled **Fallback routing → SwiftUPI** at 21:12. The failure rate dropped from 40 % to 6 %.
2. Payments on-call opened a case with NovaPay (per POL-001, support doesn't contact the processor directly).
3. After recovery at 22:31: ran **Reconcile with processor** before sending Retry payment links (to avoid double charges, RB-003). 1,032 retry links sent.

## Commitments made to the customer
- Status update every 30 min during the incident (done: 4 updates).
- Share NovaPay's incident report once received. Forwarded on 2026-08-19.
- The customer asked for an SLA credit. Karan said he'd check with the Account Manager; **nothing promised on the call**. The Account Manager later approved a goodwill credit (outside support).

## Notes
**Lesson:** ERR_PAY_502 doesn't always mean a certificate problem. Check Connection health first: green health plus upstream 5xx means a processor incident (RB-002).
