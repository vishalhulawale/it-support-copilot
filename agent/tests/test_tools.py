from copilot_agent import agent as a


class FakeDoc:
    def __init__(self, d):
        self.d = d

    def to_dict(self):
        return self.d


class FakeDb:
    def __init__(self, rows):
        self.rows = rows

    def collection(self, name):
        assert name == "tickets"
        return self

    def stream(self):
        return [FakeDoc(r) for r in self.rows]


ROWS = [
    {"ticketId": "SUP-1129-154700", "customer": "Metro Gadgets", "customerKey": "metro-gadgets",
     "accountIds": ["ACR-10156"], "severity": "Sev 1", "commitments": ["Call back in 30 min"]},
    {"ticketId": "SUP-1128-100000", "customer": "Metro Gadgets", "customerKey": "metro-gadgets",
     "accountIds": ["ACR-10156"], "severity": "Sev 3", "commitments": []},
    {"ticketId": "SUP-1129-090000", "customer": "Kirana Mart", "customerKey": "kirana-mart", "accountIds": []},
]


def test_get_call_notes_matches_loosely_and_sorts_newest_first(monkeypatch):
    monkeypatch.setattr(a, "_db", FakeDb(ROWS))
    for q in ["Metro Gadgets", "metro gadget", "ACR-10156"]:
        r = a.get_call_notes(q)
        assert [t["ticketId"] for t in r["tickets"]] == ["SUP-1129-154700", "SUP-1128-100000"], q
    assert r["tickets"][0]["commitments"] == ["Call back in 30 min"]
    assert a.get_call_notes("Nobody Ltd")["status"] == "not_found"


def test_severity_policy():
    assert a.suggest_severity(["ERR_PAY_502"], False, False) == "Sev 1"
    assert a.suggest_severity(["ERR_PAY_502"], True, False) == "Sev 2"
    assert a.suggest_severity(["RATE_429"], False, False) == "Sev 3"
    assert a.suggest_severity([], False, True) == "Sev 1"
    assert a.suggest_severity([], False, False) == "Sev 4"


def test_draft_ticket_is_never_saved():
    r = a.draft_ticket("Metro Gadgets", "Checkout failing", ["ERR_PAY_502"], ["ACR-10156"], [])
    assert r["status"] == "draft_not_saved" and r["ticket"]["severity"] == "Sev 1"


def test_customer_summary_uses_latest_ticket(monkeypatch):
    monkeypatch.setattr(a, "_db", FakeDb(ROWS))
    r = a.draft_customer_summary("Metro Gadgets")
    assert r["ticketId"] == "SUP-1129-154700"
