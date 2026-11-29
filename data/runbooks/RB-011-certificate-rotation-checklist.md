# RB-011 – Certificate rotation checklist (processor mTLS, SSO, custom domains)

Products: Payments Hub, Identity, Storefront · Error codes: ERR_PAY_502, CERT_CHAIN_INCOMPLETE, AUTH_401_SSO, CERT_EXPIRED_495 · Last reviewed: 2026-11-21 · Owner: Support Engineering

Certificate changes cause about **one third of all Sev 1 incidents** at Acme Retail Cloud. Use this checklist whenever a merchant says "we renewed / rotated a certificate" or the trouble began right after a security change.

## Which certificate is it?
| Certificate | Where it lives in Acme | Symptom when wrong | Runbook |
|---|---|---|---|
| Processor mTLS client cert (NovaPay) | Settings → Payments → Processor credentials | ERR_PAY_502 on all card payments | RB-001 |
| IdP SAML signing cert | Settings → Security → SSO | AUTH_401_SSO for all users | RB-005 |
| Custom domain TLS cert (BYO cert) | Settings → Domains | CERT_EXPIRED_495, browser warnings | RB-012 |
| Merchant webhook endpoint cert | Merchant's own server | WH_DELIVERY_FAILED (`tls_error`) | RB-010 |

## Full chain: the most common mistake
A valid upload contains, **in this order**, in one PEM file:
1. the leaf (merchant's) certificate
2. the intermediate CA certificate(s)

Don't include the root CA. If the intermediate is missing, Acme shows `CERT_CHAIN_INCOMPLETE` and NovaPay rejects the handshake with `unknown_ca`, which the merchant sees as `ERR_PAY_502`.

**Quick check** (engineer's laptop, with OpenSSL):
```
openssl crl2pkcs7 -nocrl -certfile bundle.pem | openssl pkcs7 -print_certs -noout
```
You should see at least 2 `subject=` lines. One line means the intermediate is missing.

**Key matches cert?**
```
openssl x509 -noout -modulus -in leaf.pem | openssl md5
openssl rsa  -noout -modulus -in key.pem  | openssl md5
```
The two hashes must be identical.

## Before rotating (send this to the merchant)
1. Upload the new certificate to Acme **before** activating it at NovaPay / the IdP. Acme accepts a *pending* certificate and tries both for 7 days.
2. Schedule the rotation outside peak hours (avoid 19:00–23:00 IST and sale days).
3. After rotating, click **Test connection** and place a ₹1 test order.

## After an outage caused by rotation
- Recover failed orders (RB-001, step 5).
- Sev 1 → RCA within 3 business days (POL-001).
- Suggest turning on **Certificate expiry alerts** (Settings → Notifications), which email 30, 14 and 3 days before expiry.

## Related
RB-001 · RB-005 · RB-012 · SUP-2291, SUP-2317, SUP-2329
