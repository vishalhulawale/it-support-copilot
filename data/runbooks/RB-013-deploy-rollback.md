# RB-013 – Storefront release failed / rollback (DEPLOY_ERR_HEALTHCHECK)

Product: Deploy Console · Error codes: DEPLOY_ERR_HEALTHCHECK · Last reviewed: 2026-11-26 · Owner: Platform Support

## Background
Merchants on Growth and Enterprise publish storefront theme and code changes through **Deploy Console**. Every release goes to **10 % of traffic (canary) for 10 minutes**. If error rate rises above 2 % or the health check (`/healthz`) fails 3 times, Deploy Console stops the release and **rolls back automatically**, marking it `DEPLOY_ERR_HEALTHCHECK`.

## Symptoms
- The merchant says "deploy fail ho gaya" or "my new theme went live and then disappeared".
- Some shoppers saw broken pages for a few minutes (the canary 10 %).
- Or: the release went to 100 % and the site is broken, because the problem only appears under specific traffic (the auto-rollback missed it).

## Diagnose
1. Deploy Console → Releases → failed release → **Health report**: failing check, error samples, the first bad request.
2. Common findings:
   - A theme references an asset path that doesn't exist (`404` on `/assets/...`), so the page fails to render.
   - A new app script throws on checkout pages only.
   - An environment variable or secret is missing in the new release config.

## Manual rollback (when a bad release reached 100 %)
1. Deploy Console → Releases → pick the **last release marked Healthy** → **Roll back to this release**.
2. Takes about 2 minutes; traffic shifts gradually. Watch the error-rate graph return to baseline.
3. **Data is not rolled back:** orders and products are untouched; only theme and code change.
4. Freeze further deploys: Deploy Console → Settings → **Deploy freeze** (until the fix is verified).

## What to tell the customer
- English: "The new release failed its health checks, so it was rolled back automatically. No orders were affected. The health report shows a missing asset. Once it's fixed, you can redeploy and the canary will verify it first."
- Hinglish: "Naya release health check mein fail hua, isliye system ne automatically purane version pe rollback kar diya, orders pe koi asar nahi hua. Health report mein ek missing asset dikh raha hai, use fix karke dobara deploy kar dijiye."

## Escalate when
Rollback itself fails or doesn't restore error rates within 10 min → Platform on-call, Sev 1.

## Related
RB-014 · SUP-2287, SUP-2334
