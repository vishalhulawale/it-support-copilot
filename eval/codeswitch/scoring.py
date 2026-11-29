"""Scoring for the code-switch test: WER after Latin-script normalisation + entity exact match.

Normalisation (applied to BOTH expected and hypothesis):
  1. error codes / account IDs in any spoken-ish spelling ("ERR pay 502", "ERR_PAY_502",
     "ACR 10156", "DB time out 5003", "pay 504" with the ERR dropped) become one canonical token,
     so a code counts as one word;
  2. lower-case, punctuation removed;
  3. spacing variants joined ("roll back" -> "rollback") and common Hinglish transliteration
     variants folded (hu/hun -> hoon, nahin -> nahi, wakt -> waqt ...),
     because "nahin" vs "nahi" is a spelling choice, not a recognition error.
"""

import re

KNOWN_CODES = [
    "ERR_PAY_502", "ERR_PAY_504", "ERR_PAY_409", "ERR_PAY_UPI_408", "AUTH_401_SSO", "AUTH_403_MFA",
    "AUTH_423_LOCKED", "AUTH_401_APIKEY", "RATE_429", "WH_SIG_401", "WH_DELIVERY_FAILED",
    "CERT_CHAIN_INCOMPLETE", "CERT_EXPIRED_495", "DEPLOY_ERR_HEALTHCHECK", "DB_TIMEOUT_5003",
    "DB_POOL_EXHAUSTED", "INV_SYNC_422",
]

VARIANTS = {
    "hu": "hoon", "hun": "hoon", "hoon": "hoon", "hai": "hai", "hain": "hain",
    "nahin": "nahi", "nhi": "nahi", "nahi": "nahi",
    "kijie": "kijiye", "wakt": "waqt", "vakt": "waqt",
    "humne": "hamne", "hamne": "hamne", "humara": "hamara", "hamaara": "hamara", "humare": "hamare",
    "mai": "main", "me": "mein", "mei": "mein",
    "pay": "pay", "plz": "please", "pls": "please",
    "ok": "okay", "thanks": "thank",
}

ACCOUNT_RE = re.compile(r"\bACR[\s_-]*(\d[\s]*\d[\s]*\d[\s]*\d[\s]*\d)\b", re.I)


# How a code part may be said aloud besides its letters ("ERR" -> "error", or dropped altogether).
SPOKEN = {"ERR": r"(?:err|error)?", "CERT": r"(?:cert|certificate)"}

# Words STT or the model may split or join differently; spacing is a spelling choice, not an error.
JOINED = {"roll back": "rollback", "nova pay": "novapay", "web hooks": "webhooks", "time out": "timeout",
          "health check": "healthcheck", "log in": "login"}


def _part(p: str) -> str:
    if p in SPOKEN:
        return SPOKEN[p]
    # letters/digits may be spaced out: "D B", "time out", "health check", "5 0 0 3"
    return r"\s?".join(re.escape(ch) for ch in p)


def _code_pattern(code: str) -> re.Pattern:
    parts = [_part(p) for p in code.split("_")]
    return re.compile(r"\b" + r"[\s_-]*".join(parts) + r"\b", re.I)


CODE_PATTERNS = [(c, _code_pattern(c)) for c in sorted(KNOWN_CODES, key=len, reverse=True)]


def normalise(text: str) -> list[str]:
    t = ACCOUNT_RE.sub(lambda m: " acr" + re.sub(r"\s", "", m.group(1)) + " ", text)
    for code, pat in CODE_PATTERNS:
        t = pat.sub(" " + code.lower() + " ", t)
    t = t.lower()
    for split, joined in JOINED.items():
        t = re.sub(r"\b" + split + r"\b", joined, t)
    t = re.sub(r"[^\w\s]", " ", t)          # keeps underscores inside code tokens
    return [VARIANTS.get(w, w) for w in t.split()]


def wer(reference: list[str], hypothesis: list[str]) -> tuple[float, int]:
    """Word error rate = (substitutions + deletions + insertions) / len(reference)."""
    r, h = reference, hypothesis
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (r[i - 1] != h[j - 1]))
            prev, d[j] = d[j], cur
    errors = d[len(h)]
    return (errors / len(r) if r else float(bool(h))), errors


def entity_match(expected: list[str], got: list[str]) -> bool:
    return {e.upper() for e in expected} == {g.upper() for g in got}
