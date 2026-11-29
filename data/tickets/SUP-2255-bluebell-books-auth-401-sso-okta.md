# SUP-2255 – All staff unable to log in via Okta SSO (AUTH_401_SSO)

- **Customer:** Bluebell Books
- **Account ID:** ACR-10937 (Enterprise plan)
- **Product:** Identity
- **Error codes:** AUTH_401_SSO
- **Severity:** Sev 2 (Owner could still log in with break-glass password)
- **Opened:** 2026-09-02 10:05 IST via Google Meet call · **Resolved:** 2026-09-02 10:30 IST
- **Engineer:** Ananya Rao · **Runbooks used:** RB-005
- **Status:** Resolved

## Customer report
> "Since morning none of our 35 staff can sign in. Okta se redirect hota hai aur phir 'Sign-in failed AUTH_401_SSO'."
> (Sarah D'Souza, IT Admin)

## Steps tried
1. SSO events: `failure_reason = signature_invalid` on every attempt since 06:00.
2. The IdP certificate fingerprint in Acme didn't match Okta's active certificate.

## Root cause
Okta automatically rotated the SAML signing certificate for the app at 06:00 (the old certificate had reached its expiry). Acme still had the old certificate.

## Resolution
- The customer downloaded the new IdP metadata XML from Okta and uploaded it in Settings → Security → SSO. Logins worked immediately.

## Commitments made to the customer
- Ananya promised to share how to subscribe to Okta's certificate-rotation notifications. Sent the same day.

## Notes
Reminded the customer about break-glass login at `/login?sso=0` for the Owner account.
