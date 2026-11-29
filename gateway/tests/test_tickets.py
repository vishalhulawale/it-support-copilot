"""M3: drafting never saves; only the approve endpoint writes, with the engineer's edits."""

from dataclasses import replace

from fastapi.testclient import TestClient

from app import main
from app.actions import TicketDraft, call_notes_text, ticket_prompt
from app.brain import CallBrain
from app.store import slug, ticket_doc

DRAFT = TicketDraft(title="Checkout failing with ERR_PAY_502 after cert rotation", customer="Metro Gadgets",
                    accountIds=["ACR-10156"], errorCodes=["ERR_PAY_502"], severity="Sev 1",
                    summary="s", commitments=["Call back in 30 min"])


class FakeStore:
    def __init__(self):
        self.saved = []

    async def save_approved(self, call_id, ticket, record):
        self.saved.append((call_id, ticket, record))
        return {"ticketId": "SUP-TEST", "kbDoc": "gs://b/kb/calls/x.txt"}


def make_call(monkeypatch):
    async def emit(e):
        pass
    brain = CallBrain(None, None, emit)
    brain.dialogue = [{"speaker": "customer", "text": "ERR पे 502", "normalized": "ERR pay 502"},
                      {"speaker": "engineer", "text": "main check karta hoon", "normalized": None}]
    main.CALLS["c1"] = brain

    async def fake_draft(gemini, prompt):
        assert "Customer: ERR pay 502" in prompt and "Engineer: main check karta hoon" in prompt
        return DRAFT, {"in": 1, "out": 1, "thinking": 0}, 12
    monkeypatch.setattr(main, "draft_ticket", fake_draft)
    store = FakeStore()
    monkeypatch.setattr(main, "_store", store)
    return store


def test_draft_does_not_save(monkeypatch):
    store = make_call(monkeypatch)
    r = TestClient(main.app).post("/calls/c1/ticket/draft")
    assert r.status_code == 200 and r.json()["draft"]["severity"] == "Sev 1"
    assert store.saved == []


def test_approve_saves_the_edited_ticket(monkeypatch):
    store = make_call(monkeypatch)
    edited = {**DRAFT.model_dump(), "severity": "Sev 2"}
    r = TestClient(main.app).post("/calls/c1/ticket/approve", json=edited)
    assert r.json()["ticketId"] == "SUP-TEST"
    (call_id, ticket, record), = store.saved
    assert call_id == "c1" and ticket.severity == "Sev 2"
    assert record["dialogue"][0]["normalized"] == "ERR pay 502"


def test_unknown_call_and_bad_body(monkeypatch):
    make_call(monkeypatch)
    client = TestClient(main.app)
    assert client.post("/calls/nope/ticket/draft").status_code == 404
    assert client.post("/calls/c1/ticket/approve", json={"customer": "x"}).status_code == 422  # no title


def test_ticket_doc_and_notes():
    d = ticket_doc(DRAFT, "c1", "SUP-1129-210501", "gs://b/x.txt")
    assert d["customerKey"] == "metro-gadgets" and d["status"] == "open" and d["approvedBy"] == "engineer"
    notes = call_notes_text("SUP-1", DRAFT.model_dump(), "2026-11-29")
    assert "Metro Gadgets" in notes and "- Call back in 30 min" in notes and "ACR-10156" in notes
    assert slug("  Metro Gadgets Pvt. Ltd ") == "metro-gadgets-pvt-ltd"


def test_ticket_prompt_uses_normalized_text():
    p = ticket_prompt([{"speaker": "customer", "text": "देव", "normalized": "dev"}], {"errorCodes": []}, [])
    assert "Customer: dev" in p and "देव" not in p


def test_resolution_status_and_cited_sources():
    from app.actions import cited_sources, is_resolved
    assert not is_resolved("") and not is_resolved("Not resolved on call.")
    assert is_resolved("Customer uploaded the new bundle; test order passed.")
    cards = [{"citations": [{"title": "RB-001"}, {"title": "SUP-2291"}]}, {"citations": [{"title": "RB-001"}]}]
    assert cited_sources(cards) == ["RB-001", "SUP-2291"]


# ---------- access key (Cloud Run) ----------

def test_http_endpoints_need_the_key_when_one_is_configured(monkeypatch):
    store = make_call(monkeypatch)
    monkeypatch.setattr(main, "settings", replace(main.settings, client_key="s3cret"))
    client = TestClient(main.app)
    assert client.post("/calls/c1/ticket/draft").status_code == 401
    assert client.post("/calls/c1/ticket/draft", headers={"x-copilot-key": "nope"}).status_code == 401
    assert client.post("/calls/c1/ticket/draft", headers={"x-copilot-key": "s3cret"}).status_code == 200
    assert store.saved == []


def test_socket_rejects_wrong_key_and_ignores_audio(monkeypatch):
    monkeypatch.setattr(main, "settings", replace(main.settings, client_key="s3cret"))
    opened = []
    monkeypatch.setattr(main, "_stt_client", object())       # skip creating real Google clients
    monkeypatch.setattr(main, "_gemini", None)
    monkeypatch.setattr(main, "_search", None)
    monkeypatch.setattr(main, "SpeakerStream", lambda *a: opened.append(a))
    with TestClient(main.app).websocket_connect("/ws/call") as ws:
        ws.send_bytes(bytes([0]) + b"\x00\x00" * 160)     # audio before start: ignored
        ws.send_json({"type": "start", "key": "wrong"})
        assert ws.receive_json()["type"] == "error"
    assert opened == []


def test_no_key_configured_means_no_check(monkeypatch):
    make_call(monkeypatch)
    monkeypatch.setattr(main, "settings", replace(main.settings, client_key=""))
    assert TestClient(main.app).post("/calls/c1/ticket/draft").status_code == 200
