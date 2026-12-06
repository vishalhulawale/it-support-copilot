"""Post-call actions: draft a support ticket + customer summary from the call.

Drafting never saves anything. Saving happens only in store.py, and only when the
engineer presses "Approve & save" in the panel.
"""

from pydantic import BaseModel, Field


class TicketDraft(BaseModel):
    title: str
    customer: str = ""                    # company name, e.g. "Metro Gadgets"
    accountIds: list[str] = Field(default_factory=list)
    errorCodes: list[str] = Field(default_factory=list)
    severity: str = "Sev 3"               # "Sev 1".."Sev 4" (POL-001)
    summary: str = ""
    stepsTried: list[str] = Field(default_factory=list)
    resolution: str = ""                  # "" if not resolved on the call
    commitments: list[str] = Field(default_factory=list)  # what the engineer promised
    nextActions: list[str] = Field(default_factory=list)
    runbooks: list[str] = Field(default_factory=list)     # e.g. "RB-001-checkout-failing-err-pay-502"
    customerSummary: str = ""             # short message the engineer can send to the customer


TICKET_SYSTEM = """You write the support ticket for a call that just ended at "Acme Retail Cloud" (SaaS e-commerce).
You get the call transcript (Customer / Engineer, Hinglish in Latin script), detected entities and the fix cards shown.
Return JSON. Follow the severity policy POL-001:
- Sev 1: revenue stopped / most shoppers blocked, no workaround (e.g. checkout failing with ERR_PAY_502/504), storefront down, all admins locked out, any security issue.
- Sev 2: major feature broken but a workaround exists (one payment method down with fallback, SSO down but password login works, webhooks failing).
- Sev 3: partial impact, few users. Sev 4: question or cosmetic.
Rules:
- Only state facts from the transcript. Don't invent steps that weren't discussed; put suggested-but-not-done fixes in nextActions.
- commitments: only things the ENGINEER actually promised on the call (e.g. "call back in 30 min", "RCA within 3 business days").
  Never add refunds, credits or release dates unless the engineer said them.
- resolution: what fixed it, or "" if it was not resolved on the call.
- title: under 12 words, include the main error code.
- runbooks: the source titles of the fix cards that are relevant.
- customerSummary: 3-5 sentences the engineer can send the customer after the call: problem, what was done, next steps
  and commitments. Use the customer's language style (Hinglish in Latin script if they spoke Hinglish, else English).
  Never promise refunds, credits or SLA payouts."""


def cited_sources(cards: list[dict]) -> list[str]:
    out = []
    for c in cards:
        for x in c["citations"]:
            if x["title"] not in out:
                out.append(x["title"])
    return out


def is_resolved(resolution: str) -> bool:
    r = resolution.strip().lower()
    return bool(r) and not r.startswith(("not resolved", "unresolved", "pending", "no "))


def ticket_prompt(dialogue: list[dict], entities: dict, cards: list[dict], account: dict | None = None) -> str:
    lines = [f"{'Customer' if d['speaker'] == 'customer' else 'Engineer'}: {d.get('normalized') or d['text']}"
             for d in dialogue]
    card_txt = "\n".join(
        f"- {c['title']} (sources: {', '.join(x['title'] for x in c['citations']) or '-'}); steps: {' | '.join(c['steps'])}"
        for c in cards) or "- none"
    # The account record (Firestore) gives the exact company name, so the ticket doesn't depend on how STT heard it.
    account_txt = (f"\n\nAccount record: {account['accountId']} = {account['name']} ({account['plan']} plan). "
                   "Use this exact company name as the customer.") if account else ""
    return (f"Transcript:\n" + ("\n".join(lines) or "(empty)")
            + f"\n\nDetected entities: error codes {entities.get('errorCodes')}, account IDs {entities.get('accountIds')}"
            + account_txt
            + f"\n\nFix cards shown to the engineer:\n{card_txt}")


def call_notes_text(ticket_id: str, ticket: dict, call_date: str) -> str:
    """Plain-text call note that goes into the knowledge base (searchable by Gemini Enterprise)."""
    def bullets(items):
        return "\n".join(f"- {x}" for x in items) or "- none"
    return f"""# {ticket_id} – {ticket['customer']} – {ticket['title']}

Call date: {call_date}
Customer: {ticket['customer']}
Account IDs: {', '.join(ticket['accountIds']) or '-'}
Error codes: {', '.join(ticket['errorCodes']) or '-'}
Severity: {ticket['severity']}
Source: Support Voice Copilot call note, approved by the engineer.

## Summary
{ticket['summary']}

## Steps tried
{bullets(ticket['stepsTried'])}

## Resolution
{ticket['resolution'] or 'Not resolved on the call.'}

## Commitments made to the customer
{bullets(ticket['commitments'])}

## Next actions
{bullets(ticket['nextActions'])}

## Runbooks used
{bullets(ticket['runbooks'])}
"""
