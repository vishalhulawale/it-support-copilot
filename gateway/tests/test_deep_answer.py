"""Deep answer: question built from the call, NDJSON streaming, counted on the cost card, nothing saved."""

import json
from dataclasses import replace

from fastapi.testclient import TestClient

from app import main
from app.brain import CallBrain
from app.deep_answer import deep_question
from app.pricing import compute_cost, load_prices

DIALOGUE = [
    {"speaker": "customer", "text": "ERR पे 502", "normalized": "ERR pay 502"},
    {"speaker": "engineer", "text": "main check karta hoon", "normalized": None},
    {"speaker": "customer", "text": "kal raat cert rotate kiya", "normalized": None},
]


def test_question_uses_customer_lines_entities_and_card():
    q = deep_question(DIALOGUE, {"errorCodes": ["ERR_PAY_502"], "accountIds": ["ACR-10156"]},
                      "NovaPay mTLS certificate mismatch")
    assert '"ERR pay 502"' in q                       # normalised text preferred over Devanagari
    assert '"kal raat cert rotate kiya"' in q          # raw text when not normalised yet
    assert "main check karta hoon" not in q            # engineer lines are left out
    assert "ERR_PAY_502" in q and "ACR-10156" in q and "NovaPay mTLS" in q


def test_question_keeps_only_the_last_lines():
    many = [{"speaker": "customer", "text": f"line {i}", "normalized": None} for i in range(10)]
    q = deep_question(many, {}, None, max_lines=3)
    assert "line 6" not in q and "line 7" in q and "line 9" in q


class FakeDeep:
    def __init__(self):
        self.questions = []

    async def stream(self, question):
        self.questions.append(question)
        yield {"type": "text", "text": "Root cause: the NovaPay "}
        yield {"type": "text", "text": "chain is incomplete."}
        yield {"type": "done", "citations": [{"title": "RB-001", "uri": "gs://b/RB-001.md"}],
               "firstTextMs": 15000, "totalMs": 21000, "state": "SUCCEEDED"}


def make_call(monkeypatch, deep):
    async def emit(e):
        pass
    brain = CallBrain(None, None, emit)
    brain.dialogue = list(DIALOGUE)
    brain.error_codes = ["ERR_PAY_502"]
    main.CALLS["d1"] = brain
    monkeypatch.setattr(main, "_deep", deep)
    monkeypatch.setattr(main, "settings", replace(main.settings, client_key=""))
    return brain


def test_endpoint_streams_ndjson_and_counts_usage(monkeypatch):
    deep = FakeDeep()
    brain = make_call(monkeypatch, deep)
    r = TestClient(main.app).post("/calls/d1/deep-answer", json={"cardTitle": "NovaPay fix"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/x-ndjson")
    events = [json.loads(l) for l in r.text.splitlines() if l.strip()]
    assert [e["type"] for e in events] == ["question", "text", "text", "done"]
    assert "NovaPay fix" in events[0]["text"] and "ERR_PAY_502" in deep.questions[0]
    assert events[-1]["citations"][0]["title"] == "RB-001"
    assert brain.deep_answers == 1 and brain.usage({})["streamAssist"] == 1


def test_endpoint_reports_errors_in_the_stream(monkeypatch):
    class Broken:
        async def stream(self, question):
            raise RuntimeError("permission denied")
            yield  # makes this an async generator
    make_call(monkeypatch, Broken())
    r = TestClient(main.app).post("/calls/d1/deep-answer", json={})
    events = [json.loads(l) for l in r.text.splitlines() if l.strip()]
    assert events[-1] == {"type": "error", "message": "permission denied"}


def test_endpoint_needs_the_access_key_and_a_known_call(monkeypatch):
    make_call(monkeypatch, FakeDeep())
    monkeypatch.setattr(main, "settings", replace(main.settings, client_key="k"))
    c = TestClient(main.app)
    assert c.post("/calls/d1/deep-answer", json={}).status_code == 401
    assert c.post("/calls/nope/deep-answer", json={}, headers={"x-copilot-key": "k"}).status_code == 404


def test_deep_answers_are_priced():
    cost = compute_cost({"streamAssist": 2}, load_prices())
    item, = [i for i in cost["items"] if i["name"].startswith("streamAssist")]
    assert item["usd"] == 0.2 and cost["complete"]
