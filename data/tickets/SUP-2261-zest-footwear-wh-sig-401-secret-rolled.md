# SUP-2261 – Webhooks rejected with WH_SIG_401 after secret roll

- **Customer:** Zest Footwear
- **Account ID:** ACR-12764 (Growth plan)
- **Product:** Webhooks
- **Error codes:** WH_SIG_401
- **Severity:** Sev 2
- **Opened:** 2026-09-09 14:20 IST via chat, then call · **Resolved:** 2026-09-09 15:05 IST
- **Engineer:** Karan Mehta · **Runbooks used:** RB-009
- **Status:** Resolved

## Customer report
> "Hamare OMS mein kal shaam se naye orders nahi aa rahe. Webhook logs mein 401 dikh raha hai."
> (Arjun Malhotra, Backend Engineer)

## Steps tried
1. Deliveries: 401s started on 2026-09-08 at 13:02 IST.
2. The endpoint showed *Secret rolled at 2026-09-07 13:00*, so the 24 h grace period for the old secret ended exactly when the failures began.

## Root cause
A team member rolled the webhook signing secret during a security review but didn't update the OMS configuration.

## Resolution
1. The customer updated the `whsec_` secret in their secret manager and restarted the service.
2. Karan resent 312 failed deliveries from the past 26 hours. All 200.

## Commitments made to the customer
- None.

## Notes
Suggested that the customer restrict who can roll secrets (Settings → Users → Roles → Developer).
