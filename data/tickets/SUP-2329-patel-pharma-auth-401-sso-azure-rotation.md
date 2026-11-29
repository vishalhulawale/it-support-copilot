# SUP-2329 – SSO broken after Azure AD (Entra ID) certificate rotation (AUTH_401_SSO)

- **Customer:** Patel Pharma Retail
- **Account ID:** ACR-11215 (Enterprise plan)
- **Product:** Identity
- **Error codes:** AUTH_401_SSO
- **Severity:** Sev 1 (Owner account was also SSO-only; no break-glass configured)
- **Opened:** 2026-11-20 09:05 IST via Google Meet call · **Resolved:** 2026-11-20 09:50 IST
- **Engineer:** Ananya Rao · **Runbooks used:** RB-005, RB-011
- **Status:** Resolved

## Customer report
> "Hamare 60 stores ke managers koi bhi login nahi kar pa rahe. AUTH_401_SSO aa raha hai. Kal humari IT team ne Azure mein certificate rotate kiya tha. Owner account bhi SSO se hi hai."
> (Hetal Patel, Owner)

## Steps tried
1. SSO events: `signature_invalid` since 2026-11-19 22:00.
2. The Owner had never set a break-glass password, so nobody could reach Settings to upload new metadata.

## Root cause
The merchant's IT team made a new Entra ID SAML signing certificate active without uploading the federation metadata to Acme. With no break-glass login, the customer was fully locked out.

## Resolution
1. Identity verification by call-back to the Owner's registered number (per RB-006 security rule).
2. Identity on-call uploaded the new federation metadata XML on the customer's behalf (emailed from the Owner's verified address).
3. Logins restored at 09:48. The Owner then set a break-glass password and MFA.

## Commitments made to the customer
- RCA by **2026-11-25**. Sent on 2026-11-24.
- Ananya promised a 30-minute session with their IT team on certificate rotation (RB-011 checklist). Scheduled for **2026-12-02 15:00 IST**; still open.
- Ananya promised to confirm whether Acme can accept a *pending* IdP certificate like it does for NovaPay. Answer pending from the Identity team.

## Notes
Third certificate-rotation incident in 6 weeks (SUP-2291, SUP-2317). Support Engineering is considering proactive outreach to merchants with certificates expiring within 30 days.
