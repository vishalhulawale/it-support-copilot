"""Support copilot ADK agent (post-call work + the Gemini Enterprise app).

Tools:
  get_call_notes(customer)          -> approved tickets/commitments for a customer (Firestore)
  draft_ticket(...)                 -> a ticket DRAFT following POL-001 (never saved by the agent)
  draft_customer_summary(customer)  -> facts for a customer follow-up message (never sent by the agent)

The agent is read-only: saving tickets happens only in the copilot panel after the engineer
approves. ADK reads each tool's type hints and docstring to describe it to the model, much like
Spring reads annotations.
"""

import os
import re

from google.adk.agents import Agent
from google.adk.models.google_llm import Gemini
from google.cloud import firestore

# gemini-3.5-flash-lite on the "global" endpoint: faster and steadier than 3.5-flash in our tests
# (29 Nov 2026). Agent Engine runs in us-central1, so pin the Gemini client to global explicitly.
MODEL = Gemini(
    model=os.environ.get("AGENT_MODEL", "gemini-3.5-flash-lite"),
    client_kwargs={"vertexai": True, "location": "global"},
)

_db = None


def db() -> firestore.Client:
    """Created on first use (not at import), so deploying/pickling the agent needs no credentials."""
    global _db
    if _db is None:
        _db = firestore.Client(project=os.environ.get("GOOGLE_CLOUD_PROJECT") or None)
    return _db


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def matches_customer(ticket: dict, customer: str) -> bool:
    """Loose match: 'metro gadget' finds 'Metro Gadgets'; an account ID like ACR-10156 matches too."""
    q = slug(customer)
    if not q:
        return False
    key = ticket.get("customerKey") or slug(ticket.get("customer", ""))
    accounts = [slug(a) for a in ticket.get("accountIds", [])]
    return q in accounts or q in key or (len(key) > 3 and key in q) or q.rstrip("s") in key


def _tickets_for(customer: str, limit: int = 5) -> list[dict]:
    # Prototype scale (tens of tickets): read the collection and filter in Python.
    # In production: an indexed customerKey field + order_by(createdAt).
    rows = [d.to_dict() for d in db().collection("tickets").stream()]
    rows = [t for t in rows if matches_customer(t, customer)]
    rows.sort(key=lambda t: str(t.get("ticketId", "")), reverse=True)  # SUP-MMDD-HHMMSS sorts by time
    return rows[:limit]


def get_call_notes(customer: str) -> dict:
    """Get approved support tickets and the commitments we made to a customer on past calls.

    Args:
        customer: Customer company name (e.g. "Metro Gadgets") or account ID (e.g. "ACR-10156").

    Returns:
        A dict with up to 5 most recent tickets: id, title, severity, status, summary,
        commitments, next actions and resolution.
    """
    tickets = _tickets_for(customer)
    if not tickets:
        return {"status": "not_found", "customer": customer}
    keep = ["ticketId", "customer", "accountIds", "errorCodes", "title", "severity", "status", "summary",
            "commitments", "nextActions", "resolution", "runbooks"]
    return {"status": "ok", "customer": customer, "tickets": [{k: t.get(k) for k in keep} for t in tickets]}


def suggest_severity(error_codes: list[str], workaround_available: bool, security_issue: bool) -> str:
    """POL-001 rules, deterministic so the agent and the panel agree."""
    if security_issue:
        return "Sev 1"
    codes = {c.upper() for c in error_codes}
    if codes & {"ERR_PAY_502", "ERR_PAY_504"} and not workaround_available:
        return "Sev 1"
    if codes & {"ERR_PAY_502", "ERR_PAY_504", "AUTH_401_SSO", "WH_SIG_401"}:
        return "Sev 2"
    if codes:
        return "Sev 3"
    return "Sev 4"


def draft_ticket(customer: str, problem: str, error_codes: list[str], account_ids: list[str],
                 steps_tried: list[str], workaround_available: bool = False,
                 security_issue: bool = False) -> dict:
    """Draft a support ticket following the severity policy POL-001. This only DRAFTS: it is not saved.

    Args:
        customer: Customer company name.
        problem: One or two sentences describing the problem.
        error_codes: Error codes mentioned, e.g. ["ERR_PAY_502"].
        account_ids: Customer account IDs, e.g. ["ACR-10156"].
        steps_tried: Steps already tried on the call.
        workaround_available: True if the customer has a working workaround.
        security_issue: True for suspected account takeover or leaked keys.

    Returns:
        A ticket draft with a suggested severity. The engineer must review and approve it in the copilot panel.
    """
    severity = suggest_severity(error_codes, workaround_available, security_issue)
    return {
        "status": "draft_not_saved",
        "ticket": {"customer": customer, "title": problem[:90], "severity": severity,
                   "errorCodes": error_codes, "accountIds": account_ids, "summary": problem,
                   "stepsTried": steps_tried, "commitments": [], "resolution": ""},
        "policy": "Sev 1 first response 15 min, updates every 30 min, RCA within 3 business days. "
                  "Never promise refunds, credits or release dates.",
        "next": "Review and approve this draft in the Support Voice Copilot panel to save it.",
    }


def draft_customer_summary(customer: str) -> dict:
    """Collect the facts for a follow-up message to a customer about their latest ticket. Nothing is sent.

    Args:
        customer: Customer company name or account ID.

    Returns:
        The latest ticket's facts (problem, next steps, commitments) to base the message on.
    """
    tickets = _tickets_for(customer, limit=1)
    if not tickets:
        return {"status": "not_found", "customer": customer}
    t = tickets[0]
    return {"status": "ok", "ticketId": t.get("ticketId"), "customer": t.get("customer"),
            "title": t.get("title"), "summary": t.get("summary"), "nextActions": t.get("nextActions"),
            "commitments": t.get("commitments"), "resolution": t.get("resolution"),
            "approvedMessageFromCall": t.get("customerSummary"),
            "rules": "Draft only; the engineer sends it. Never promise refunds, credits or SLA payouts."}


# ADK looks for a module-level variable called `root_agent`.
root_agent = Agent(
    name="support_copilot_agent",
    model=MODEL,
    description=("Support Voice Copilot for Acme Retail Cloud: past calls, commitments to customers, "
                 "ticket drafts and customer follow-up drafts."),
    instruction=(
        "You help IT support engineers at Acme Retail Cloud after customer calls.\n"
        "- Questions about a customer's history or what we promised them: call get_call_notes and answer "
        "with ticket IDs, severity, status and the exact commitments.\n"
        "- 'Draft a ticket': call draft_ticket with what the user told you.\n"
        "- 'Write a follow-up / summary for <customer>': call draft_customer_summary and write a short "
        "message from its facts (Hinglish in Latin script if asked, else English).\n"
        "You never send or save anything; say that drafts must be approved in the copilot panel. "
        "Never promise refunds, credits or release dates. Keep answers short."
    ),
    tools=[get_call_notes, draft_ticket, draft_customer_summary],
)
