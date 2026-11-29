"""Support copilot ADK agent.

Spike C version: a hello-world agent with one tool, to prove the deploy → Agent Engine
→ Gemini Enterprise registration path. M3 replaces the tool with draft_ticket,
draft_customer_summary and get_call_notes.

ADK = Google's Agent Development Kit. An `Agent` is an LLM plus instructions plus
Python functions it may call ("tools"). ADK reads each tool's type hints and docstring
to describe it to the model, much like Spring reads annotations.
"""

from google.adk.agents import Agent
from google.adk.models.google_llm import Gemini

# Checked 29 Nov 2026: gemini-2.5-flash is gone for this project, and gemini-3.5-flash only answers on
# the "global" Vertex AI endpoint (not us-central1, where Agent Engine runs). So we pin the
# Gemini client to global here instead of relying on GOOGLE_CLOUD_LOCATION.
MODEL = Gemini(
    model="gemini-3.5-flash",
    client_kwargs={"vertexai": True, "location": "global"},
)


def get_runbook_for_error(error_code: str) -> dict:
    """Look up which runbook covers a support error code.

    Args:
        error_code: An Acme Retail Cloud error code, e.g. "ERR_PAY_502".

    Returns:
        A dict with the runbook ID and title, or status "not_found".
    """
    # Hard-coded for the spike; M3 reads real data.
    runbooks = {
        "ERR_PAY_502": ("RB-001", "Checkout failing with ERR_PAY_502"),
        "AUTH_401_SSO": ("RB-005", "SSO login failures"),
        "RATE_429": ("RB-008", "API rate limits"),
    }
    hit = runbooks.get(error_code.strip().upper())
    if not hit:
        return {"status": "not_found", "error_code": error_code}
    return {"status": "ok", "error_code": error_code, "runbook_id": hit[0], "title": hit[1]}


# ADK looks for a module-level variable called `root_agent`.
root_agent = Agent(
    name="support_copilot_agent",
    model=MODEL,
    description="Support Voice Copilot helper for Acme Retail Cloud support engineers.",
    instruction=(
        "You help IT support engineers at Acme Retail Cloud. "
        "When the user mentions an error code, call get_runbook_for_error and tell them "
        "which runbook to open. Keep answers short. You never send or save anything."
    ),
    tools=[get_runbook_for_error],
)
