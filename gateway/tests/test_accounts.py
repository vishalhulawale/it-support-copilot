"""Account lookup: the panel view, caching, and the brain emitting one "account" event per ID."""

import asyncio
import json
from pathlib import Path

from app.accounts import AccountDirectory, account_view
from app.actions import ticket_prompt
from app.brain import CallBrain
from app.llm import Entities, Understanding

DOC = {
    "accountId": "ACR-10156", "name": "Metro Gadgets Hub", "plan": "Enterprise", "region": "Mumbai",
    "internalNote": "not for the panel",
    "recentTickets": [
        {"id": "SUP-1", "title": "old", "date": "2026-01-01", "status": "Resolved", "severity": "Sev 3"},
        {"id": "SUP-3", "title": "newest", "date": "2026-11-14", "status": "Resolved", "severity": "Sev 1"},
        {"id": "SUP-2", "title": "mid", "date": "2026-06-01", "status": "Resolved", "severity": "Sev 2"},
        {"id": "SUP-0", "title": "oldest", "date": "2025-01-01", "status": "Resolved", "severity": "Sev 4"},
    ],
}


def test_view_keeps_known_fields_and_newest_three_tickets():
    v = account_view(DOC)
    assert "internalNote" not in v
    assert v["name"] == "Metro Gadgets Hub" and v["lastDeploy"] is None   # missing field -> None
    assert [t["id"] for t in v["recentTickets"]] == ["SUP-3", "SUP-2", "SUP-1"]


def test_seed_file_is_consistent():
    accounts = json.loads((Path(__file__).resolve().parents[2] / "data" / "accounts.json").read_text("utf-8"))
    ids = [a["accountId"] for a in accounts]
    assert len(ids) == len(set(ids)) and "ACR-10156" in ids   # the demo account
    for a in accounts:
        assert a["name"] and a["plan"] in ("Growth", "Enterprise") and a["recentTickets"]


# --- fake Firestore: just enough of collection().document().get() ---

class FakeSnap:
    def __init__(self, data):
        self.exists = data is not None
        self._data = data

    def to_dict(self):
        return self._data


class FakeDb:
    def __init__(self, docs):
        self.docs, self.reads = docs, 0

    def collection(self, name):
        assert name == "accounts"
        return self

    def document(self, doc_id):
        self._id = doc_id
        return self

    async def get(self):
        self.reads += 1
        return FakeSnap(self.docs.get(self._id))


async def test_lookup_caches_hits_but_not_misses():
    db = FakeDb({"ACR-10156": DOC})
    d = AccountDirectory(db)
    assert (await d.lookup("ACR-10156"))[0]["name"] == "Metro Gadgets Hub"
    await d.lookup("ACR-10156")
    assert db.reads == 1
    assert (await d.lookup("ACR-99999"))[0] is None
    await d.lookup("ACR-99999")
    assert db.reads == 3   # a miss is re-read, so seeding later works without a restart


class AcctGemini:
    async def understand(self, history, latest):
        accts = ["ACR-10156"] if "10156" in latest else (["ACR-99999"] if "99999" in latest else [])
        return Understanding(entities=Entities(accountIds=accts), normalizedText=latest), \
            {"in": 1, "out": 1, "thinking": 0}, 1


async def test_brain_looks_up_each_account_once():
    out = []

    async def emit(e):
        out.append(e)
    brain = CallBrain(AcctGemini(), None, emit, accounts=AccountDirectory(FakeDb({"ACR-10156": DOC})))
    for i, text in enumerate(["account ACR 10156", "haan 10156 hi hai", "aur 99999 bhi"]):
        brain.on_transcript({"type": "transcript", "speaker": "customer", "seq": i, "text": text,
                             "isFinal": True, "lagMs": 0})
        await asyncio.sleep(0)
    while brain.tasks:
        await asyncio.wait(list(brain.tasks))
    found = [e for e in out if e["type"] == "account"]
    assert len(found) == 1 and found[0]["account"]["plan"] == "Enterprise"
    assert [e["accountId"] for e in out if e["type"] == "account_unknown"] == ["ACR-99999"]
    assert brain.account["name"] == "Metro Gadgets Hub"
    assert brain.usage({})["firestoreReads"] == 2


def test_ticket_prompt_names_the_account():
    p = ticket_prompt([], {"errorCodes": [], "accountIds": ["ACR-10156"]}, [], account_view(DOC))
    assert "ACR-10156 = Metro Gadgets Hub (Enterprise plan)" in p
    assert "Account record" not in ticket_prompt([], {}, [])
