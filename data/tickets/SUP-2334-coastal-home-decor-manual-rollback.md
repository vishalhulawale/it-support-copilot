# SUP-2334 – Checkout button broken after release; manual rollback

- **Customer:** Coastal Home Decor
- **Account ID:** ACR-14022 (Growth plan)
- **Product:** Deploy Console, Checkout
- **Error codes:** DEPLOY_ERR_HEALTHCHECK (manual), none shown to shoppers
- **Severity:** Sev 1 (shoppers couldn't proceed to checkout on mobile)
- **Opened:** 2026-11-25 17:40 IST via Google Meet call · **Resolved:** 2026-11-25 18:05 IST
- **Engineer:** Imran Shaikh · **Runbooks used:** RB-013
- **Status:** Resolved

## Customer report
> "Aaj dopahar naya release kiya tha. Mobile pe 'Proceed to checkout' button kaam hi nahi kar raha, kuch orders nahi aaye 3 ghante se. Desktop pe theek hai."
> (Meera Pillai, Founder)

## Steps tried
1. The release had passed the canary: `/healthz` was fine and the server error rate was normal, so the auto-rollback didn't trigger.
2. Browser console on mobile: a JavaScript error in a new sticky-header script blocked the click handler, on mobile layouts only.

## Root cause
A front-end script error affecting only mobile viewports. Server-side health checks couldn't see it.

## Resolution
1. Deploy Console → Releases → last *Healthy* release → **Roll back to this release** at 17:52. Mobile checkout worked by 17:55.
2. Turned on **Deploy freeze** until the customer's developer fixes the script.
3. Sent Retry payment links / cart-recovery emails for 46 abandoned mobile carts.

## Commitments made to the customer
- Imran promised to raise a feature request for **client-side error monitoring in canary checks** (FR-538). No date promised.
- Lift the deploy freeze once the customer confirms the fix. Still open as of 2026-11-26.
