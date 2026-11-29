# SUP-2296 – Webhook endpoint auto-disabled after delivery timeouts (WH_DELIVERY_FAILED)

- **Customer:** Zest Footwear
- **Account ID:** ACR-12764 (Growth plan)
- **Product:** Webhooks
- **Error codes:** WH_DELIVERY_FAILED
- **Severity:** Sev 2
- **Opened:** 2026-10-20 10:00 IST via Google Meet call · **Resolved:** 2026-10-21 12:00 IST
- **Engineer:** Ananya Rao · **Runbooks used:** RB-010
- **Status:** Resolved

## Customer report
> "Orders aa hi nahi rahe OMS mein, aur humein email aaya ki webhook endpoint disabled ho gaya. Again webhooks problem!"
> (Arjun Malhotra, Backend Engineer)

## Steps tried
1. Deliveries: `error = timeout`, `duration_ms` about 10,000 on every attempt for 3 days → auto-disabled.
2. The customer's new OMS release called a slow ERP API **before** responding to the webhook (12–20 s).

## Root cause
Synchronous processing in the webhook handler pushed responses past the 10 s timeout.

## Resolution
1. The customer changed the handler to reply `200` immediately and queue the work.
2. Ananya re-enabled the endpoint and resent 1,480 failed deliveries (last 3 days). All delivered.

## Commitments made to the customer
- Ananya promised to check the delivery success rate the next day and email a summary. Sent on 2026-10-21: 99.8 % success.

## Notes
Second webhook issue for this customer in 6 weeks (see SUP-2261). Suggested setting up an alert on their side for webhook 4xx/5xx rates.
