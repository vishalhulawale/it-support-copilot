# SUP-2287 – New theme release rolled back automatically (DEPLOY_ERR_HEALTHCHECK)

- **Customer:** UrbanThreads Fashion
- **Account ID:** ACR-12051 (Enterprise plan)
- **Product:** Deploy Console
- **Error codes:** DEPLOY_ERR_HEALTHCHECK
- **Severity:** Sev 3 (auto-rollback worked; no ongoing impact)
- **Opened:** 2026-10-10 13:30 IST via Google Meet call · **Resolved:** 2026-10-10 14:10 IST
- **Engineer:** Imran Shaikh · **Runbooks used:** RB-013
- **Status:** Resolved

## Customer report
> "Humne festive theme deploy kiya, 5 minute live raha aur phir purana theme wapas aa gaya. Deploy Console mein DEPLOY_ERR_HEALTHCHECK likha hai. Kya hua?"
> (Vikram Singh, E-commerce Manager)

## Steps tried
1. Health report: canary error rate 9 %; first bad request `GET /collections/festive` → 500.
2. Error sample: template referenced `/assets/festive-banner@2x.webp`, which wasn't included in the release bundle.

## Root cause
A missing image asset in the theme made the collection template throw during render.

## Resolution
1. Explained that the canary caught it and only 10 % of shoppers saw errors for about 5 minutes; no orders were affected.
2. The customer added the missing asset and redeployed. The canary passed and the release went to 100 % at 14:05.

## Commitments made to the customer
- Imran promised to share how to run the **theme preview check** locally before deploying. Sent the same day.
