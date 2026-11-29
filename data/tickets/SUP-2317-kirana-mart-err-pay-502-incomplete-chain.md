# SUP-2317 – ERR_PAY_502 continued after certificate upload (missing intermediate CA)

- **Customer:** Kirana Mart Online
- **Account ID:** ACR-11730 (Growth plan, Bring your own processor credentials)
- **Product:** Payments Hub
- **Error codes:** ERR_PAY_502, CERT_CHAIN_INCOMPLETE
- **Severity:** Sev 1
- **Opened:** 2026-11-10 09:15 IST via Google Meet call · **Resolved:** 2026-11-10 09:52 IST (37 min)
- **Engineer:** Rohit Verma · **Runbooks used:** RB-001, RB-011
- **Status:** Resolved

## Customer report
> "We rotated our NovaPay certificate yesterday and we DID upload the new one in Acme, but checkout is still failing with error pay 502. Test connection bhi fail ho raha hai. Humne do baar upload kiya, same issue."
> (Neha Gupta, Tech Lead)

## Steps tried
1. The customer had uploaded the new certificate twice. Test connection showed `CERT_CHAIN_INCOMPLETE`.
2. Connection health: `TLS handshake failed: unknown_ca`.
3. Rohit asked the customer to run the OpenSSL check from RB-011: only **one** `subject=` line, so the file contained only the leaf certificate.

## Root cause
The customer exported only the leaf certificate (`cert.pem`) from NovaPay instead of the **full chain bundle**. NovaPay couldn't build a trust chain to its CA and rejected the handshake.

## Resolution
1. Customer downloaded *Download bundle* (leaf + intermediate) from NovaPay → Developer → Certificates.
2. Re-uploaded; Test connection → `200 OK – handshake succeeded`.
3. Sent Retry payment links for 87 failed orders.

## Commitments made to the customer
- Rohit promised to raise a product request so the upload page **warns** about a missing intermediate before saving. Logged as feature request FR-512; customer to be informed when it ships (no date promised).
- RCA by **2026-11-13**. Sent on 2026-11-12.

## Notes
This is the second time in a month that a missing intermediate caused ERR_PAY_502 after a rotation (see also SUP-2291). RB-011 was updated with the OpenSSL check.
