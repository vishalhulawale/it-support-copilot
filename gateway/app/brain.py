"""Per-call "brain": turns customer transcripts into insights and fix cards.

Flow for every customer transcript event (interim or final):
  1. understand (Gemini Flash) -> normalized Hinglish text, entities, sentiment, search query
     - finals: always
     - interims: debounced (only when enough new text arrived, and one at a time)
  2. ACCOUNT LOOKUP: each new account ID -> Firestore `accounts/{id}` -> "account" event (Customer column).
  3. SPECULATIVE RETRIEVAL: as soon as an understanding has a new error code (even from an
     interim result, while the customer is still talking) -> search acme-kb -> Gemini writes
     the fix card. One card per distinct set of error codes; intent-only cards on finals.

Everything runs as background asyncio tasks so the audio path is never blocked.
asyncio.create_task(...) ~ CompletableFuture.runAsync(...) on a single event-loop thread.
"""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable

from .config import settings
from .llm import Understanding

log = logging.getLogger(__name__)

Emit = Callable[[dict], Awaitable[None]]

INTERIM_MIN_NEW_CHARS = 12      # only re-understand an interim when it grew this much
HEDGE_AFTER_S = 2.5             # Gemini p50 ~1.4 s but with 7-8 s outliers: fire a 2nd request
MAX_CARDS_PER_CALL = 4


async def hedged(factory: Callable[[], Awaitable], hedge_after_s: float, on_hedge=lambda: None):
    """Run factory(); if it hasn't finished after `hedge_after_s`, start a second identical
    call and return whichever finishes first successfully (cuts tail latency)."""
    first = asyncio.create_task(factory())
    done, _ = await asyncio.wait({first}, timeout=hedge_after_s)
    if done:
        return first.result()
    on_hedge()
    second = asyncio.create_task(factory())
    pending = {first, second}
    error = None
    while pending:
        done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
        for t in done:
            if t.exception() is None:
                for p in pending:
                    p.cancel()
                    # the loser may still fail before the cancel lands: consume its error quietly
                    p.add_done_callback(lambda x: x.cancelled() or x.exception())
                return t.result()
            error = t.exception()
    raise error


def similar_tickets(snippets: list[dict], limit: int = 3) -> list[dict]:
    """Past tickets / call notes (titles starting SUP-) among the search hits, for the "Similar tickets" list.
    They come from the same search as the fix card, so this costs no extra query."""
    out, seen = [], set()
    for s in snippets:
        if s["title"].upper().startswith("SUP-") and s["title"] not in seen:
            seen.add(s["title"])
            out.append({"title": s["title"], "uri": s["uri"]})
    return out[:limit]


def card_key(u: Understanding, is_final: bool) -> str | None:
    """Which 'problem' this understanding points to, or None if not worth a fix card yet."""
    if not u.searchQuery:
        return None
    if u.entities.errorCodes:
        return "codes:" + ",".join(sorted(set(u.entities.errorCodes)))
    if is_final and u.intent:
        return "intent:" + u.intent
    return None


class CallBrain:
    def __init__(self, gemini, search, emit: Emit, now=time.monotonic, accounts=None):
        self.gemini = gemini
        self.search = search
        self.accounts = accounts              # AccountDirectory, or None (no account lookups)
        self.account: dict | None = None      # first account found on this call (for the ticket draft)
        self.looked_up: set[str] = set()      # account IDs already looked up
        self.account_lookups = 0
        self.emit = emit
        self.now = now
        self.history: list[str] = []          # raw customer finals
        self.dialogue: list[dict] = []        # finals from both speakers, for the ticket draft
        self._dialogue_by_seq: dict[int, dict] = {}
        self.card_list: list[dict] = []       # fix cards shown (for the ticket draft)
        self.started = time.time()
        self.tasks: set[asyncio.Task] = set()
        self.cards: set[str] = set()          # card keys already started
        self.superseded: set[str] = set()     # intent-only cards replaced by an error-code card
        self.error_codes: list[str] = []      # merged over the call
        self.account_ids: list[str] = []
        self.products: list[str] = []
        self._interim_busy = False
        self._pending_interim: dict | None = None
        self._last_interim_len = 0
        self.metrics = {"gemini_calls": 0, "gemini_hedges": 0, "searches": 0,
                        "tokens_in": 0, "tokens_out": 0, "tokens_thinking": 0}
        self.by_model: dict[str, dict] = {}   # per-model token counts for the cost card
        self.deep_answers = 0                 # "Deep answer" (streamAssist) requests on this call

    # ---- entry point (called for every transcript event, never blocks) ----

    def on_transcript(self, ev: dict) -> None:
        if not ev.get("text"):
            return
        if ev["isFinal"]:
            line = {"speaker": ev["speaker"], "text": ev["text"], "normalized": None}
            self.dialogue.append(line)
            if ev["speaker"] == "customer":
                self._dialogue_by_seq[ev["seq"]] = line
        if ev["speaker"] != "customer":
            return  # only the customer's speech drives insights and fix cards
        ev = {**ev, "receivedAt": self.now()}
        if ev["isFinal"]:
            self._last_interim_len = 0
            self._spawn(self._understand(ev, list(self.history)))
            self.history.append(ev["text"])
        elif len(ev["text"]) - self._last_interim_len >= INTERIM_MIN_NEW_CHARS:
            if self._interim_busy:
                self._pending_interim = ev    # only the newest waiting interim matters
            else:
                self._start_interim(ev)

    def _start_interim(self, ev: dict) -> None:
        self._interim_busy = True
        self._last_interim_len = len(ev["text"])
        self._spawn(self._understand(ev, list(self.history)))

    def _spawn(self, coro) -> None:
        t = asyncio.create_task(coro)
        self.tasks.add(t)
        t.add_done_callback(self.tasks.discard)

    def entities(self) -> dict:
        return {"errorCodes": self.error_codes, "accountIds": self.account_ids, "products": self.products}

    async def close(self) -> None:
        for t in list(self.tasks):
            t.cancel()

    # ---- steps ----

    def _ms_since_audio(self, ev: dict) -> int:
        """Latency from the moment the gateway received the audio to now."""
        return int((ev.get("lagMs") or 0) + (self.now() - ev["receivedAt"]) * 1000)

    def _model(self, name: str) -> dict:
        return self.by_model.setdefault(name, {"calls": 0, "in": 0, "out": 0, "thinking": 0, "hedges": 0})

    def _count(self, usage: dict) -> None:
        self.metrics["gemini_calls"] += 1
        self.metrics["tokens_in"] += usage["in"]
        self.metrics["tokens_out"] += usage["out"]
        self.metrics["tokens_thinking"] += usage["thinking"]
        m = self._model(usage.get("model", "unknown"))
        m["calls"] += 1
        for k in ("in", "out", "thinking"):
            m[k] += usage[k]

    def _hedge_counter(self, model: str):
        def on_hedge():
            self.metrics["gemini_hedges"] += 1
            self._model(model)["hedges"] += 1
        return on_hedge

    def usage(self, stt_seconds: dict[str, float]) -> dict:
        """Everything that costs money on this call (see pricing.py)."""
        return {"sttSeconds": stt_seconds, "gemini": self.by_model, "searches": self.metrics["searches"],
                "streamAssist": self.deep_answers,  # only when the engineer presses "Deep answer"
                "agentEngineCalls": 0,
                "firestoreReads": self.account_lookups}  # the agent is post-call / Gemini Enterprise app only

    @staticmethod
    def _merge(into: list[str], new: list[str]) -> None:
        for x in new:
            if x and x not in into:
                into.append(x)

    async def _understand(self, ev: dict, history: list[str]) -> None:
        try:
            u, usage, ms = await hedged(lambda: self.gemini.understand(history, ev["text"]),
                                        HEDGE_AFTER_S, self._hedge_counter(settings.understand_model))
            self._count(usage)
        except Exception as e:
            log.warning("understand failed: %s", e)
            return
        finally:
            if not ev["isFinal"]:
                self._interim_busy = False
                nxt, self._pending_interim = self._pending_interim, None
                if nxt:
                    self._start_interim(nxt)

        if ev["isFinal"] and ev["seq"] in self._dialogue_by_seq:
            self._dialogue_by_seq[ev["seq"]]["normalized"] = u.normalizedText
        self._merge(self.error_codes, u.entities.errorCodes)
        self._merge(self.account_ids, u.entities.accountIds)
        self._merge(self.products, u.entities.products)
        for acct in self.account_ids:
            if self.accounts and acct not in self.looked_up:
                self.looked_up.add(acct)
                self._spawn(self._lookup_account(acct))
        await self.emit({
            "type": "insight", "sourceSeq": ev["seq"], "isFinal": ev["isFinal"],
            "normalizedText": u.normalizedText, "intent": u.intent, "sentiment": u.sentiment,
            "hinglish": u.hinglish,
            "entities": {"errorCodes": self.error_codes, "accountIds": self.account_ids,
                         "products": self.products},
            "timing": {"llmMs": ms, "sinceAudioMs": self._ms_since_audio(ev)},
        })

        key = card_key(u, ev["isFinal"])
        if key and key not in self.cards and len(self.cards) < MAX_CARDS_PER_CALL:
            self.cards.add(key)
            if key.startswith("codes:"):
                # An error code is more specific than an intent-only guess: drop those cards.
                for old in [k for k in self.cards if k.startswith("intent:")]:
                    self.superseded.add(old)
                    await self.emit({"type": "fixcard_superseded", "key": old, "by": key})
            self._spawn(self._fix_card(key, u, ev))

    async def _lookup_account(self, account_id: str) -> None:
        try:
            view, ms = await self.accounts.lookup(account_id)
            self.account_lookups += 1
        except Exception as e:
            log.warning("account lookup %s failed: %s", account_id, e)
            return
        if view is None:
            await self.emit({"type": "account_unknown", "accountId": account_id})
            return
        self.account = self.account or view
        await self.emit({"type": "account", "account": view, "timing": {"lookupMs": ms}})

    async def _fix_card(self, key: str, u: Understanding, ev: dict) -> None:
        await self.emit({"type": "fixcard_pending", "key": key, "query": u.searchQuery,
                         "fromInterim": not ev["isFinal"],
                         "timing": {"sinceAudioMs": self._ms_since_audio(ev)}})  # = retrieval started
        try:
            snippets, search_ms = await self.search.search(u.searchQuery)
            self.metrics["searches"] += 1
            card, usage, card_ms = await hedged(
                lambda: self.gemini.fix_card(u, self.history + [ev["text"]], snippets),
                HEDGE_AFTER_S + 1.0, self._hedge_counter(settings.card_model))
            self._count(usage)
        except Exception as e:
            log.warning("fix card failed: %s", e)
            await self.emit({"type": "fixcard_error", "key": key, "message": str(e)[:200]})
            return

        if key in self.superseded:
            return
        cited, seen = [], set()
        for i in card.sourceIds:
            if 0 <= i < len(snippets) and snippets[i]["title"] not in seen:
                seen.add(snippets[i]["title"])
                cited.append({"title": snippets[i]["title"], "uri": snippets[i]["uri"]})
        self.card_list.append({"title": card.title, "steps": card.steps, "citations": cited})
        related = similar_tickets(snippets)
        await self.emit({
            "type": "fixcard", "key": key, "title": card.title, "steps": card.steps,
            "reply": card.reply, "citations": cited, "related": related, "fromInterim": not ev["isFinal"],
            "timing": {"searchMs": search_ms, "cardMs": card_ms,
                       "sinceAudioMs": self._ms_since_audio(ev)},
        })
