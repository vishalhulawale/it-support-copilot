# RB-010 – Webhook delivery failures (WH_DELIVERY_FAILED)

Product: Webhooks · Error codes: WH_DELIVERY_FAILED · Last reviewed: 2026-10-21 · Owner: Developer Support

## Symptoms
- The merchant's ERP or OMS stops receiving new orders; the merchant says "orders aa hi nahi rahe system mein".
- Deliveries tab shows timeouts or 5xx, then `WH_DELIVERY_FAILED` after **8 attempts over 24 h** (back-off: 1 min, 5 min, 15 min, 1 h, 2 h, 4 h, 8 h, 8 h).
- After **3 consecutive days** of failures, the endpoint is **auto-disabled** and the Owner gets an email.

## Likely causes
1. The merchant's endpoint is slow: we time out after **10 s**. Typical cause: processing the order synchronously before replying.
2. The endpoint is down, or its TLS certificate has expired (we refuse invalid certificates).
3. A firewall or WAF blocks our IP ranges after an infra change. Our egress IPs are listed under Developer → Webhooks → *IP ranges*.

## Diagnose
Deliveries → open a failed attempt → read `response_status`, `duration_ms`, `error` (`timeout`, `tls_error`, `connection_refused`).

## Fix
- Reply `200` immediately and process the event asynchronously (queue).
- Renew the endpoint certificate (see RB-012 for how to check expiry).
- Allow-list our IP ranges.
- Re-enable the endpoint (Developer → Webhooks → **Enable**), then **Resend** failed deliveries (up to 7 days), or use `GET /v2/orders?updated_since=` to back-fill.

## What to tell the customer
- Hinglish: "Aapka endpoint 10 second se zyada time le raha hai, isliye hamare webhooks timeout ho rahe hain. Pehle turant 200 return kijiye aur processing background mein kijiye. Endpoint main re-enable kar deta hoon aur missed orders resend ho jayenge."

## Related
RB-009 · RB-008 · SUP-2296
