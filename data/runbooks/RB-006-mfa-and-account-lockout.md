# RB-006 – MFA failures and account lockout (AUTH_403_MFA, AUTH_423_LOCKED)

Product: Identity · Error codes: AUTH_403_MFA, AUTH_423_LOCKED · Last reviewed: 2026-09-27 · Owner: Identity Support

## Symptoms
- `AUTH_403_MFA`: the user enters a 6-digit code and sees "Verification failed".
- `AUTH_423_LOCKED`: "Your account is locked. Try again in 30 minutes."

## Likely causes
- **AUTH_403_MFA:** the phone's clock is wrong (TOTP codes depend on time), or the user switched phones without moving their authenticator app.
- **AUTH_423_LOCKED:** 5 failed sign-ins in 15 min. Often a saved old password in a browser or an integration retrying with old credentials.

## Diagnose
1. Admin console → Identity → **User activity** → filter by user email.
2. Lots of failures from one IP that isn't the user's office → possible credential stuffing → **treat as security, Sev 1** (POL-001).

## Fix
- **Time drift:** on Android, Google Authenticator → ⋮ → *Time correction for codes → Sync now*. On iPhone, enable *Set automatically* in Date & Time.
- **New phone:** the merchant's Owner or an Admin resets MFA: Settings → Users → user → **Reset MFA**. Support can reset MFA only for the Owner, and only after verifying identity with the registered phone number via a call-back.
- **Lockout:** wait 30 min, or an Admin clicks **Unlock** on the user. Then find and update the stale saved password.

## What to tell the customer
- Hinglish: "Aapke phone ka time thoda aage-peeche hai isliye MFA code fail ho raha hai. Authenticator app mein 'Sync now' kar dijiye, phir naya code daaliye."

## Security rule
Never reset MFA or unlock an account based only on an email or chat request. Always do a call-back to the registered number.

## Related
RB-005 · SUP-2276
