"""Acme Retail Cloud's error-code catalogue (same codes as data/error-codes.md, kept in sync by a test).

Why it lives in the gateway: customers read codes aloud loosely ("DB timeout five zero zero three",
"auth 423"), and without the catalogue Gemini invents its own spelling (ERR_DB_5003). Giving it the
real list makes the highlighted code and the search query match the runbooks exactly.
"""

# code -> how customers tend to describe it (short, for the prompt)
KNOWN_CODES: dict[str, str] = {
    "ERR_PAY_502": "payment 502 / bad gateway from processor",
    "ERR_PAY_504": "payment 504 / processor timeout",
    "ERR_PAY_409": "payment 409 / duplicate charge",
    "ERR_PAY_UPI_408": "UPI 408 / collect request expired",
    "AUTH_401_SSO": "SSO 401 / SAML login rejected",
    "AUTH_403_MFA": "MFA 403",
    "AUTH_423_LOCKED": "auth 423 / user locked",
    "AUTH_401_APIKEY": "API key 401 / wrong or revoked key",
    "RATE_429": "429 / too many requests / rate limit",
    "WH_SIG_401": "webhook signature 401",
    "WH_DELIVERY_FAILED": "webhook delivery failed",
    "CERT_CHAIN_INCOMPLETE": "certificate chain incomplete / missing intermediate",
    "CERT_EXPIRED_495": "certificate expired 495",
    "DEPLOY_ERR_HEALTHCHECK": "deploy failed health check / auto rollback",
    "DB_TIMEOUT_5003": "DB timeout 5003",
    "DB_POOL_EXHAUSTED": "DB connection pool exhausted",
    "INV_SYNC_422": "inventory sync 422",
}


def catalogue_text() -> str:
    """One line per code, for the understanding prompt."""
    return "\n".join(f"  {code}: {hint}" for code, hint in KNOWN_CODES.items())
