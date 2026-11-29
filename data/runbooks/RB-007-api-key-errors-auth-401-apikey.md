# RB-007 – API key errors (AUTH_401_APIKEY)

Product: Public API · Error codes: AUTH_401_APIKEY · Last reviewed: 2026-09-05 · Owner: Developer Support

## Symptoms
API calls return `401 {"error":"AUTH_401_APIKEY","detail":"..."}`.

## Likely causes (from the `detail` field)
| detail | Meaning | Fix |
|---|---|---|
| `key_missing` | No `Authorization: Bearer <key>` header | Fix the client code; check that the proxy doesn't strip headers |
| `key_revoked` | Key revoked in Developer → API keys | Create a new key; update the secret store |
| `wrong_environment` | A `sk_test_` key used against `api.acmeretail.example` (live), or `sk_live_` against sandbox | Use the right key for the base URL |
| `ip_not_allowed` | The key has an IP allow-list and the call came from elsewhere | Add the new egress IP (common after moving to a new cloud region) |

## Diagnose
Developer → Logs → filter status 401 → read `detail` and `source_ip`.

## Leaked key procedure (security, Sev 1)
If a key was committed to a public repo or shared in chat: **revoke it immediately** (Developer → API keys → Revoke), create a new one, then review Developer → Logs for unknown IPs over the last 30 days.

## What to tell the customer
- Hinglish: "Aap sandbox wali key live URL pe use kar rahe ho, isliye 401 aa raha hai. Live ke liye sk_live_ wali key lagaiye."

## Related
RB-008 · SUP-2283
