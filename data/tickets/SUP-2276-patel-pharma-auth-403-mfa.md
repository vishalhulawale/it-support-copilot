# SUP-2276 – Store manager can't pass MFA (AUTH_403_MFA) after phone change

- **Customer:** Patel Pharma Retail
- **Account ID:** ACR-11215 (Enterprise plan)
- **Product:** Identity
- **Error codes:** AUTH_403_MFA, AUTH_423_LOCKED
- **Severity:** Sev 3
- **Opened:** 2026-09-26 09:40 IST via phone · **Resolved:** 2026-09-26 10:05 IST
- **Engineer:** Rohit Verma · **Runbooks used:** RB-006
- **Status:** Resolved

## Customer report
> "Mera naya phone hai, authenticator app mein code daal raha hoon to verification failed aata hai. Ab account bhi lock ho gaya."
> (Dinesh Patel, Store Manager)

## Steps tried
1. User activity: 5 failed MFA attempts, then `AUTH_423_LOCKED`. All from the store's known office IP (not suspicious).
2. The user had installed a fresh authenticator app on the new phone without moving the Acme entry.

## Root cause
The MFA secret was still on the old phone; codes from the new app could never match.

## Resolution
1. Per the security rule, Rohit did **not** reset MFA on request. Instead he asked the merchant's Owner (Hetal Patel) to do it.
2. The Owner clicked **Unlock** and **Reset MFA** for the user. The user re-enrolled on the new phone.

## Commitments made to the customer
- None.

## Notes
Suggested the merchant enable *backup codes* for all staff.
