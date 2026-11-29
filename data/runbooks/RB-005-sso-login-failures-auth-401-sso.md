# RB-005 – SSO login failures (AUTH_401_SSO)

Product: Identity · Error codes: AUTH_401_SSO · Last reviewed: 2026-11-21 · Owner: Identity Support
Severity guide: Sev 1 if no admin can sign in at all; Sev 2 if password login still works for at least one admin.

## Symptoms
- Merchant staff click "Sign in with SSO" and land on "Sign-in failed (AUTH_401_SSO)".
- Usually **everyone** in the merchant's organisation is affected at once.

## Likely causes (most common first)
1. **The IdP signing certificate was rotated** (Okta, Azure AD / Entra ID, Google Workspace), but the new certificate wasn't uploaded to Acme. The error detail says `signature_invalid`.
2. **Clock skew** on a self-hosted IdP (ADFS, Keycloak): the assertion arrives with `NotBefore` in the future. The error detail says `assertion_not_yet_valid`.
3. **Audience / Entity ID mismatch** after the merchant recreated the SAML app in their IdP. The error detail says `audience_mismatch`. It must be exactly `https://login.acmeretail.example/saml/ACR-xxxxx`.
4. A user was not assigned to the SAML app in the IdP (only one user affected): `user_not_assigned`.

## Diagnose
1. Get the account ID and one affected user's email.
2. Admin console → Accounts → `ACR-xxxxx` → **Identity → SSO events** (last 1 h) → open a failed event and read `failure_reason`.
3. Compare **IdP certificate fingerprint** (Identity → SSO settings) with the one in the merchant's IdP.

## Fix
- `signature_invalid`: merchant downloads the new signing certificate (or the metadata XML) from the IdP → Acme **Settings → Security → SSO → Upload metadata**. Takes effect immediately.
- `assertion_not_yet_valid`: merchant syncs the IdP server clock with NTP. Temporary relief: Identity → SSO settings → *Allowed clock skew* up to 180 s (Identity on-call approval needed above 120 s).
- `audience_mismatch`: set the Entity ID in the IdP to the exact value above.
- `user_not_assigned`: assign the user to the app in the IdP.

## Workaround
**Break-glass login:** the merchant's Owner account can always sign in with password + MFA at `/login?sso=0`. Remind them it exists.

## What to tell the customer
- English: "Your identity provider's signing certificate looks like it was renewed, and Acme still has the old one. If you upload the new metadata XML under Security → SSO, everyone can log in again straight away."
- Hinglish: "Aapke IdP ka signing certificate renew hua hai aur Acme mein abhi purana wala hai. Security → SSO mein naya metadata XML upload kar dijiye, sabka login turant chalu ho jayega. Tab tak Owner account se /login?sso=0 pe password se login kar sakte hain."

## Escalate when
Correct metadata uploaded and SSO events still show `signature_invalid` → Identity on-call.

## Related
RB-006 · RB-011 · SUP-2255, SUP-2329
