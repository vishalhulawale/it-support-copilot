# Acme Retail Cloud – Error code catalogue

Last reviewed: 2026-11-02 · Owner: Support Engineering

Every error that merchants see in the Acme Retail Cloud dashboard, API responses or webhook logs. Use the runbook column to find the fix.

| Error code | Product | HTTP | Meaning | Runbook |
|---|---|---|---|---|
| ERR_PAY_502 | Payments Hub | 502 | Payments Hub could not get a valid response from the payment processor (NovaPay). Most often a TLS / mTLS handshake failure after a certificate change. | RB-001, RB-011 |
| ERR_PAY_504 | Payments Hub | 504 | Payment processor did not answer within 25 s. Usually a processor-side incident. | RB-002 |
| ERR_PAY_409 | Payments Hub | 409 | Duplicate payment attempt rejected by the idempotency check. | RB-003 |
| ERR_PAY_UPI_408 | Payments Hub | 408 | UPI collect request expired before the shopper approved it. | RB-004 |
| AUTH_401_SSO | Identity | 401 | SAML assertion rejected (signature, audience, or clock skew). | RB-005 |
| AUTH_403_MFA | Identity | 403 | MFA challenge failed or not completed. | RB-006 |
| AUTH_423_LOCKED | Identity | 423 | User locked after 5 failed sign-in attempts in 15 min. | RB-006 |
| AUTH_401_APIKEY | Public API | 401 | API key missing, revoked, or from the wrong environment (sandbox vs live). | RB-007 |
| RATE_429 | Public API | 429 | Rate limit exceeded for the account's plan. | RB-008 |
| WH_SIG_401 | Webhooks | 401 | Merchant endpoint rejected our signature (usually a stale signing secret). | RB-009 |
| WH_DELIVERY_FAILED | Webhooks | – | Webhook retries exhausted (8 attempts over 24 h). | RB-010 |
| CERT_CHAIN_INCOMPLETE | Payments Hub / Storefront | – | Uploaded certificate is missing its intermediate CA. | RB-011, RB-012 |
| CERT_EXPIRED_495 | Storefront | 495 | Custom domain TLS certificate has expired. | RB-012 |
| DEPLOY_ERR_HEALTHCHECK | Deploy Console | – | New storefront release failed health checks; automatic rollback started. | RB-013 |
| DB_TIMEOUT_5003 | Storefront / API | 503 | Database query exceeded 5 s. | RB-014 |
| DB_POOL_EXHAUSTED | Storefront / API | 503 | No free database connections for the account's tenant. | RB-014 |
| INV_SYNC_422 | Inventory Sync | 422 | Inventory feed row failed validation (SKU, quantity, or warehouse code). | RB-015 |

## Reading error codes on a call
- Customers often read codes aloud loosely: "error pay five zero two", "E-R-R pay 502", "pay wala 502 error". All mean `ERR_PAY_502`.
- "Four two nine", "too many requests", "rate limit lag gaya" → `RATE_429`.
- "SSO 401", "login SSO se nahi ho raha" → `AUTH_401_SSO`.
- Always confirm the account ID (`ACR-` + 5 digits) before looking at logs.
