# RB-009 – Webhook signature failures (WH_SIG_401)

Product: Webhooks · Error codes: WH_SIG_401 · Last reviewed: 2026-10-09 · Owner: Developer Support

## Symptoms
- Developer → Webhooks → Deliveries shows `401` responses from the merchant's endpoint, tagged `WH_SIG_401`.
- The merchant's server logs "invalid signature".

## How signing works
Each delivery has a header `Acme-Signature: t=<unix_ts>,v1=<hex HMAC-SHA256>`. The signed string is `<t>.<raw request body>`, using the endpoint's **signing secret** (`whsec_...`).

## Likely causes
1. **The signing secret was rolled** in Developer → Webhooks, but the merchant's server still uses the old one. After a roll, the old secret stays valid for **24 h only**.
2. The merchant verifies a **re-serialised JSON body** instead of the raw bytes (common with Express `body-parser`, Spring `@RequestBody`, Django `request.data`).
3. The merchant rejects timestamps older than 5 min while their server clock is wrong.

## Diagnose
1. Deliveries tab → note when 401s started → compare with *Secret rolled at* on the endpoint.
2. Use **Send test event**. If it fails too, the problem is in their verification code or secret.

## Fix
- Update the secret in the merchant's config / secret store, then **Resend failed deliveries** (Deliveries → filter failed → Resend, up to 7 days back).
- Verify against the raw body bytes. Sample code: docs → Webhooks → Verifying signatures.

## What to tell the customer
- Hinglish: "Aapne kal webhook secret roll kiya tha, aur purana secret 24 ghante baad band ho jaata hai. Server config mein naya whsec_ wala secret daal dijiye, phir main failed deliveries resend kar deta hoon."

## Related
RB-010 · SUP-2261
