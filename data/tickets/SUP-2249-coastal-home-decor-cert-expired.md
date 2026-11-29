# SUP-2249 – Storefront showing "connection not private" (BYO certificate expired)

- **Customer:** Coastal Home Decor
- **Account ID:** ACR-14022 (Growth plan)
- **Product:** Storefront
- **Error codes:** CERT_EXPIRED_495
- **Severity:** Sev 1
- **Opened:** 2026-08-26 08:10 IST via phone · **Resolved:** 2026-08-26 08:55 IST
- **Engineer:** Imran Shaikh · **Runbooks used:** RB-012, RB-011
- **Status:** Resolved

## Customer report
> "Customers WhatsApp kar rahe hain ki website pe 'your connection is not private' aa raha hai. shop.coastalhome.example khul hi nahi raha properly."
> (Meera Pillai, Founder)

## Steps tried
1. Settings → Domains: BYO certificate, *expired on 2026-08-25*.
2. Expiry emails (30/14/3 days) had gone to a former employee's address.

## Root cause
The bring-your-own certificate expired and nobody renewed it, because the alert emails reached an inactive mailbox.

## Resolution
1. Shared the always-on fallback URL `coastalhome.acmeretail.example` for social posts.
2. Switched the domain to a **Managed certificate**. Issuance completed in 9 minutes; site secure again at 08:55.
3. The customer updated the notification email under Settings → Notifications.

## Commitments made to the customer
- None beyond confirming that Managed certificates renew automatically.

## Notes
Recommend Managed certificates to every Growth merchant using BYO who doesn't have a strong reason for it.
