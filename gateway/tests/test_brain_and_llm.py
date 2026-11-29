import asyncio

import pytest

from app.brain import CallBrain, card_key, hedged
from app.llm import Entities, FixCard, Understanding, parse_json


# --- parse_json (Gemini output) ---------------------------------------------------

def test_parse_plain_json():
    u = parse_json('{"intent":"checkout_failure","entities":{"errorCodes":["ERR_PAY_502"]},'
                   '"sentiment":-0.5,"normalizedText":"checkout fail ho raha hai"}', Understanding)
    assert u.entities.errorCodes == ["ERR_PAY_502"]
    assert u.entities.accountIds == []          # missing lists default to empty
    assert u.searchQuery == ""


def test_parse_fenced_json():
    card = parse_json('```json\n{"title":"t","steps":["a","b"],"sourceIds":[0],"reply":"r"}\n```', FixCard)
    assert card.steps == ["a", "b"]


@pytest.mark.parametrize("bad", [None, "", "not json", '{"title": 1}'])
def test_parse_rejects_garbage(bad):
    with pytest.raises(ValueError):
        parse_json(bad, FixCard)


# --- card_key ----------------------------------------------------------------------

def U(codes=(), intent="", q="q"):
    return Understanding(intent=intent, entities=Entities(errorCodes=list(codes)), searchQuery=q)


def test_card_key_rules():
    assert card_key(U(["RATE_429", "ERR_PAY_502"]), False) == "codes:ERR_PAY_502,RATE_429"
    assert card_key(U(intent="login_issue"), False) is None      # intent alone: wait for a final
    assert card_key(U(intent="login_issue"), True) == "intent:login_issue"
    assert card_key(U(["ERR_PAY_502"], q=""), True) is None       # nothing to search


# --- hedged ------------------------------------------------------------------------

async def test_hedged_fast_call_no_hedge():
    hedges = []
    async def fast():
        return "ok"
    assert await hedged(fast, 0.1, lambda: hedges.append(1)) == "ok"
    assert hedges == []


async def test_hedged_second_request_wins_when_first_is_slow():
    calls = []
    async def factory():
        calls.append(1)
        await asyncio.sleep(1.0 if len(calls) == 1 else 0.01)
        return len(calls)
    assert await hedged(factory, 0.05) == 2
    assert len(calls) == 2


# --- CallBrain with fakes ------------------------------------------------------------

class FakeGemini:
    def __init__(self):
        self.understand_calls = []

    async def understand(self, history, latest):
        self.understand_calls.append(latest)
        codes = ["ERR_PAY_502"] if "502" in latest else []
        u = Understanding(intent="checkout_failure", entities=Entities(errorCodes=codes),
                          normalizedText=latest, searchQuery="checkout ERR_PAY_502" if codes else "")
        return u, {"in": 10, "out": 5, "thinking": 0}, 5

    async def fix_card(self, u, transcript, snippets):
        return FixCard(title="Fix", steps=["a", "b"], sourceIds=[0, 0, 9], reply="r"), \
            {"in": 100, "out": 20, "thinking": 0}, 7


class FakeSearch:
    def __init__(self):
        self.queries = []

    async def search(self, q, k=5):
        self.queries.append(q)
        return [{"title": "RB-001", "uri": "gs://kb/RB-001.md", "text": "..."}], 3


def ev(seq, text, final, speaker="customer"):
    return {"type": "transcript", "speaker": speaker, "seq": seq, "text": text, "isFinal": final, "lagMs": 800}


async def run_brain(events):
    g, s, out = FakeGemini(), FakeSearch(), []

    async def emit(e):
        out.append(e)
    brain = CallBrain(g, s, emit)
    for e in events:
        brain.on_transcript(e)
        await asyncio.sleep(0)          # let tasks start, like real events arriving over time
    while brain.tasks:
        await asyncio.wait(list(brain.tasks))
    return brain, g, s, out


async def test_speculative_card_from_interim_only_once():
    brain, g, s, out = await run_brain([
        ev(1, "checkout fail ho raha hai, ERR pe 502", False),   # interim already has the code
        ev(2, "checkout fail ho raha hai, ERR pe 502 aa raha", True),
    ])
    cards = [e for e in out if e["type"] == "fixcard"]
    assert len(cards) == 1 and cards[0]["fromInterim"] is True
    assert s.queries == ["checkout ERR_PAY_502"]                 # one search, not two
    assert cards[0]["citations"] == [{"title": "RB-001", "uri": "gs://kb/RB-001.md"}]  # deduped, bad index dropped
    assert brain.metrics["searches"] == 1 and brain.metrics["tokens_in"] == 10 + 10 + 100


async def test_engineer_and_tiny_interims_are_ignored():
    _, g, _, _ = await run_brain([
        ev(1, "hello", False),                           # < 12 chars: debounced
        ev(2, "main check karta hoon", True, "engineer"),
    ])
    assert g.understand_calls == []


async def test_entities_are_merged_across_the_call():
    brain, _, _, out = await run_brain([ev(1, "ERR pe 502", True), ev(2, "aur kuch nahi", True)])
    last = [e for e in out if e["type"] == "insight"][-1]
    assert last["entities"]["errorCodes"] == ["ERR_PAY_502"]


# --- retry policy ----------------------------------------------------------------------

def test_retry_policy():
    from app.llm import backoff_s, is_retryable
    assert is_retryable(429) and is_retryable(503)
    assert not is_retryable(400) and not is_retryable(None)
    assert 0.4 <= backoff_s(0) < 0.6 and 1.6 <= backoff_s(2) < 1.8


async def test_error_code_card_supersedes_intent_card():
    g = FakeGemini()
    orig = g.understand

    async def understand(history, latest):
        u, usage, ms = await orig(history, latest)
        u.searchQuery = u.searchQuery or "checkout failing"
        return u, usage, ms
    g.understand = understand
    s, out = FakeSearch(), []

    async def emit(e):
        out.append(e)
    brain = CallBrain(g, s, emit)
    brain.on_transcript(ev(1, "checkout fail ho raha hai", True))
    await asyncio.sleep(0)
    brain.on_transcript(ev(2, "ERR pe 502", True))
    while brain.tasks:
        await asyncio.wait(list(brain.tasks))
    types_ = [(e["type"], e.get("key")) for e in out if e["type"].startswith("fixcard")]
    assert ("fixcard_superseded", "intent:checkout_failure") in types_
    assert [k for t, k in types_ if t == "fixcard"] == ["codes:ERR_PAY_502"]


# --- cost -------------------------------------------------------------------------------

def test_cost_with_and_without_prices():
    from app.pricing import compute_cost
    usage = {"sttSeconds": {"customer": 60, "engineer": 30},
             "gemini": {"m": {"calls": 2, "in": 1_000_000, "out": 100_000, "thinking": 100_000, "hedges": 1}},
             "searches": 4, "streamAssist": 0, "agentEngineCalls": 0}
    prices = {"currency": {"usd_to_inr": 80}, "speech_to_text": {"per_minute": 0.02},
              "gemini": {"m": {"input_per_1m": 0.1, "output_per_1m": 0.4}},
              "data_store_search": {"per_1000_queries": 4.0}}
    c = compute_cost(usage, prices)
    by = {i["name"]: i["usd"] for i in c["items"]}
    assert by["Speech-to-Text (Chirp 3, both streams)"] == 0.03            # 1.5 min * 0.02
    assert abs(by["m input"] - 0.15) < 1e-9                                 # 1M * 1.5 (hedge) * 0.1
    assert abs(by["m output"] - 0.12) < 1e-9                                # 200k * 1.5 * 0.4
    assert by["Knowledge search (acme-kb)"] == 0.016
    assert c["complete"] and abs(c["totalUsd"] - 0.316) < 1e-6 and abs(c["totalInr"] - 25.28) < 1e-3

    empty = compute_cost(usage, {})
    assert not empty["complete"] and empty["totalInr"] is None and len(empty["missingPrices"]) == 4


def test_shipped_pricing_yaml_loads():
    from app.pricing import load_prices
    p = load_prices()
    assert "gemini-3.5-flash-lite" in p["gemini"]


def test_error_code_catalogue_matches_kb():
    # The gateway's copy must list exactly the codes in the KB's catalogue (data/error-codes.md).
    import re
    from pathlib import Path
    from app.error_codes import KNOWN_CODES
    from app.llm import UNDERSTAND_SYSTEM
    md = (Path(__file__).resolve().parents[2] / "data" / "error-codes.md").read_text(encoding="utf-8")
    kb = set(re.findall(r"^\| ([A-Z][A-Z0-9_]+) \|", md, flags=re.M))
    assert kb == set(KNOWN_CODES)
    assert all(code in UNDERSTAND_SYSTEM for code in KNOWN_CODES)


def test_canonical_accounts_dedupes_spellings():
    from app.llm import canonical_accounts
    assert canonical_accounts(["ACR-12051", "ACR12051", "acr 12051"]) == ["ACR-12051"]
    assert canonical_accounts(["ACR 13591", "ACR-10937"]) == ["ACR-13591", "ACR-10937"]


def test_similar_tickets_picks_past_tickets_from_search_hits():
    from app.brain import similar_tickets
    hits = [{"title": "RB-001-x", "uri": "a"}, {"title": "SUP-2240-urbanthreads", "uri": "b"},
            {"title": "SUP-2240-urbanthreads", "uri": "b"}, {"title": "SUP-1129-154700-metro", "uri": "c"}]
    assert [t["title"] for t in similar_tickets(hits)] == ["SUP-2240-urbanthreads", "SUP-1129-154700-metro"]
