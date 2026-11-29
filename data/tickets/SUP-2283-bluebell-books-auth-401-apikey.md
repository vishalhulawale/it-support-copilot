# SUP-2283 – New integration failing with AUTH_401_APIKEY

- **Customer:** Bluebell Books
- **Account ID:** ACR-10937 (Enterprise plan)
- **Product:** Public API
- **Error codes:** AUTH_401_APIKEY
- **Severity:** Sev 3
- **Opened:** 2026-10-06 16:00 IST via chat · **Resolved:** 2026-10-06 16:20 IST
- **Engineer:** Karan Mehta · **Runbooks used:** RB-007
- **Status:** Resolved

## Customer report
> "We just went live with our new ERP connector and every call returns 401 AUTH_401_APIKEY. Sandbox mein sab theek chal raha tha."
> (Sarah D'Souza, IT Admin)

## Steps tried
1. Developer → Logs: `detail = wrong_environment`. Calls to `api.acmeretail.example` used an `sk_test_` key.

## Root cause
The ERP connector's production config still had the sandbox key.

## Resolution
The customer created a live key (`sk_live_...`), stored it in their vault, and redeployed the connector. Calls succeeded.

## Commitments made to the customer
- None.

## Notes
Advised setting an IP allow-list on the new live key.
