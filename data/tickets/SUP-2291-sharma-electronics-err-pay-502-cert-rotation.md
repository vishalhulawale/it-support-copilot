# SUP-2291 – Checkout failing with ERR_PAY_502 after NovaPay certificate rotation

- **Customer:** Sharma Electronics
- **Account ID:** ACR-10482 (Growth plan, Bring your own processor credentials)
- **Product:** Payments Hub
- **Error codes:** ERR_PAY_502
- **Severity:** Sev 1 (100 % of card payments failing)
- **Opened:** 2026-10-14 11:42 IST via Google Meet call · **Resolved:** 2026-10-14 12:21 IST (39 min)
- **Engineer:** Ananya Rao · **Runbooks used:** RB-001, RB-011
- **Status:** Resolved

## Customer report
> "Hello, haan, humare checkout pe subah se payment fail ho raha hai. Error aa raha hai ERR_PAY_502. Card se koi bhi payment nahi ho raha, sirf UPI chal raha hai. Kal raat humari IT team ne NovaPay pe certificate rotate kiya tha, uske baad se hi problem hai. Diwali sale chal rahi hai, bahut orders lose ho rahe hain."
> (Rajesh Sharma, Owner)

## Steps tried
1. The customer had already cleared cache and tried different browsers (no effect).
2. Connection health showed `TLS handshake failed: certificate_unknown`.
3. Processor credentials showed *Certificate valid from 2025-10-20*, the old certificate.

## Root cause
The merchant's IT team rotated the mTLS client certificate in the NovaPay portal on 13 Oct at 23:30 IST but did not upload the new certificate to Acme. From then on, every NovaPay handshake failed.

## Resolution
1. Enabled **Fallback routing → SwiftUPI** at 11:50 so UPI orders continued.
2. The customer downloaded the full-chain bundle + key from NovaPay → Developer → Certificates and uploaded them under Settings → Payments → Processor credentials.
3. Test connection → `200 OK`. ₹1 test order succeeded at 12:14.
4. Sent **Retry payment links** to 214 shoppers with failed card payments since 23:30.
5. Turned fallback routing off at 12:21.

## Commitments made to the customer
- RCA document by **2026-10-17** (Sev 1, 3 business days). Sent on 2026-10-16.
- Ananya to send the "before rotating" checklist from RB-011 to their IT team. Done the same day.
- The customer asked about a fee waiver for lost Diwali orders. Told them "I'll check with the Account Manager and confirm in writing"; **no credit promised** (per POL-001).

## Notes
The customer was unaware that Acme accepts a *pending* certificate up to 7 days before activation. Recommended Certificate expiry alerts; the customer enabled them.
