"""Gemini Flash calls: (1) understand a customer utterance, (2) write the fix card.

SDK: google-genai 2.34.0, Vertex AI backend, async client (`client.aio`).
Models: gemini-3.5-flash-lite by default (see config.py for the measurements), "global" endpoint.
Thinking is set to MINIMAL (Gemini 3.x can't turn thinking fully off; MINIMAL is the
documented lowest-latency level).

Structured output: we pass a pydantic model as `response_schema`, so Gemini must answer
with JSON of that shape. pydantic ~ Jackson DTO + Bean Validation in one class.
"""

import asyncio
import json
import random
import re
import time

from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field, ValidationError

from .config import settings
from .error_codes import catalogue_text


# ---------- output schemas ----------------------------------------------------

class Entities(BaseModel):
    errorCodes: list[str] = Field(default_factory=list)
    accountIds: list[str] = Field(default_factory=list)
    products: list[str] = Field(default_factory=list)


class Understanding(BaseModel):
    intent: str = ""                 # short snake_case label, e.g. "checkout_failure"
    entities: Entities = Field(default_factory=Entities)
    sentiment: float = 0.0           # -1 (angry) .. 1 (happy)
    normalizedText: str = ""         # latest utterance in Latin script (Hinglish)
    searchQuery: str = ""            # English query for the knowledge base, "" if nothing to search yet
    hinglish: bool = False           # customer mixes Hindi in -> reply in Hinglish


class FixCard(BaseModel):
    title: str
    steps: list[str]                 # 2-4 short imperative steps for the engineer
    sourceIds: list[int]             # indexes of the snippets the card is based on
    reply: str                       # what the engineer can say to the customer, now


# ---------- prompts -------------------------------------------------------------

UNDERSTAND_SYSTEM = """You analyse a live IT support call for "Acme Retail Cloud" (a SaaS e-commerce platform).
The customer's speech comes from speech-to-text and may be Hindi in Devanagari, English, or a mix (Hinglish).
Return JSON only.
- normalizedText: the LATEST utterance rewritten in Latin script, Hinglish style (Hindi words transliterated,
  English words kept in English). Fix obvious STT errors in technical terms.
- entities: use everything said so far.
  errorCodes: codes the customer actually said, written EXACTLY as in the catalogue below. Customers read them
  loosely ("ERR पे 502", "pay wala 502" -> "ERR_PAY_502"; "DB timeout 5003" -> "DB_TIMEOUT_5003";
  "auth 423 locked" -> "AUTH_423_LOCKED"); STT may garble letters ("WH6401" -> "WH_SIG_401").
  Only if no catalogue code fits, write the spoken code in upper case with underscores.
  Never add a code for a symptom that has no spoken code, and never add browser/OS error names.
  Catalogue:
""" + catalogue_text() + """
  accountIds: like "ACR-10156" (spoken "ACR 10156"). products: Acme features mentioned (checkout, SSO, webhooks ...).
- intent: short snake_case label of the customer's problem, "" if unclear.
- sentiment: customer mood from -1 (very upset) to 1 (happy); 0 neutral.
- searchQuery: a short English query to find the fix in runbooks (include error codes and key symptoms/causes),
  or "" if there is no concrete problem yet.
- hinglish: true if the customer speaks Hindi or Hinglish."""

FIXCARD_SYSTEM = """You help a support engineer on a live call for "Acme Retail Cloud".
Use ONLY the numbered knowledge snippets. Return JSON:
- title: the likely cause/fix in under 10 words.
- steps: 2 to 4 short imperative steps for the engineer, most likely fix first, with concrete commands/settings from the snippets.
- sourceIds: the snippet numbers you used.
- reply: one or two sentences the engineer can say to the customer right now (acknowledge + next step).
  If the customer speaks Hinglish, write the reply in natural Hinglish in Latin script; otherwise in English.
If the snippets don't cover the problem, give steps to gather more information and an empty sourceIds."""


# ---------- client ---------------------------------------------------------------

class Gemini:
    def __init__(self):
        self.client = genai.Client(vertexai=True, project=settings.project, location=settings.vertex_location)

    def _config(self, system: str, schema) -> types.GenerateContentConfig:
        return types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.2,
            response_mime_type="application/json",
            response_schema=schema,
            thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.MINIMAL),
        )

    async def _call(self, model: str, system: str, schema, prompt: str):
        t0 = time.perf_counter()
        for attempt in range(RETRIES + 1):
            try:
                resp = await asyncio.wait_for(
                    self.client.aio.models.generate_content(
                        model=model, contents=prompt, config=self._config(system, schema)),
                    timeout=settings.llm_timeout_s)
                break
            except (errors.APIError, TimeoutError) as e:
                # 429 = the shared "global" capacity is busy; 5xx/timeout = transient. Back off and retry.
                code = getattr(e, "code", 504)
                if attempt == RETRIES or not is_retryable(code):
                    raise
                await asyncio.sleep(backoff_s(attempt))
        ms = int((time.perf_counter() - t0) * 1000)
        return parse_json(resp.text, schema), {**usage_of(resp), "model": model}, ms

    async def understand(self, history: list[str], latest: str):
        prompt = ("Earlier customer utterances (oldest first):\n"
                  + ("\n".join(f"- {h}" for h in history[-6:]) or "- (none)")
                  + f"\n\nLATEST utterance:\n{latest}")
        u, usage, ms = await self._call(settings.understand_model, UNDERSTAND_SYSTEM, Understanding, prompt)
        u.entities.accountIds = canonical_accounts(u.entities.accountIds)
        return u, usage, ms

    async def fix_card(self, u: Understanding, transcript: list[str], snippets: list[dict]):
        numbered = "\n\n".join(f"[{i}] {s['title']}\n{s['text']}" for i, s in enumerate(snippets))
        prompt = (f"Customer problem: {u.searchQuery}\nError codes: {', '.join(u.entities.errorCodes) or '-'}\n"
                  f"Customer speaks Hinglish: {u.hinglish}\n"
                  f"What the customer said:\n" + "\n".join(transcript[-6:])
                  + f"\n\nKnowledge snippets:\n{numbered}")
        return await self._call(settings.card_model, FIXCARD_SYSTEM, FixCard, prompt)


# ---------- post-call -----------------------------------------------------------------

async def draft_ticket(gemini: "Gemini", prompt: str):
    from .actions import TICKET_SYSTEM, TicketDraft  # local import avoids a cycle
    return await gemini._call(settings.ticket_model, TICKET_SYSTEM, TicketDraft, prompt)


# ---------- helpers (pure, unit-tested) --------------------------------------------

RETRIES = 3


ACCOUNT_RE = re.compile(r"ACR[\s_-]*(\d{5})(?!\d)", re.I)


def canonical_accounts(ids: list[str]) -> list[str]:
    """'ACR12051', 'acr 12051', 'ACR-12051' -> one 'ACR-12051' (the model sometimes returns several spellings)."""
    out = []
    for i in ids:
        m = ACCOUNT_RE.search(i.replace(" ", ""))
        acct = f"ACR-{m.group(1)}" if m else i.strip()
        if acct and acct not in out:   # keep order, drop duplicates
            out.append(acct)
    return out


def is_retryable(code: int | None) -> bool:
    return code == 429 or (code is not None and code >= 500)


def backoff_s(attempt: int) -> float:
    """0.4 s, 0.8 s, 1.6 s ... plus jitter so parallel calls don't retry in lock-step."""
    return 0.4 * (2 ** attempt) + random.uniform(0, 0.2)


def parse_json(text: str | None, schema: type[BaseModel]):
    """Parse model output into `schema`. Tolerates ```json fences. Raises ValueError on garbage."""
    if not text:
        raise ValueError("empty model response")
    t = text.strip()
    if t.startswith("```"):
        t = t.strip("`")
        t = t[t.find("\n") + 1:] if "\n" in t else t
    try:
        return schema.model_validate(json.loads(t))
    except (json.JSONDecodeError, ValidationError) as e:
        raise ValueError(f"bad model JSON: {e}") from e


def usage_of(resp) -> dict:
    u = resp.usage_metadata
    if u is None:
        return {"in": 0, "out": 0, "thinking": 0}
    return {"in": u.prompt_token_count or 0,
            "out": u.candidates_token_count or 0,
            "thinking": u.thoughts_token_count or 0}
