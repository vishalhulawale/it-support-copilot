"""Register / list / unregister the deployed agent in the Gemini Enterprise app.

API: Discovery Engine **v1alpha** `engines.assistants.agents` (the version Google's
"Register and manage an ADK agent" guide uses). Plain REST, because there is no stable
Python client method for it yet.

Usage (from agent/, venv active):
    python register_ge.py register      # uses the resource name in agent/.deployed
    python register_ge.py list
    python register_ge.py unregister AGENT_ID
"""

import json
import os
import sys
from pathlib import Path

import google.auth
import google.auth.transport.requests
import requests  # installed with google-auth
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
load_dotenv(HERE.parent / ".env")
PROJECT = os.environ["GCP_PROJECT_ID"]
APP_ID = os.environ["GE_APP_ID"]
BASE = (f"https://discoveryengine.googleapis.com/v1alpha/projects/{PROJECT}/locations/global/"
        f"collections/default_collection/engines/{APP_ID}/assistants/default_assistant/agents")


def headers() -> dict:
    # Application Default Credentials = the same login gcloud uses for client libraries.
    creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    creds.refresh(google.auth.transport.requests.Request())
    return {"Authorization": f"Bearer {creds.token}", "X-Goog-User-Project": PROJECT,
            "Content-Type": "application/json"}


def main(cmd: str, arg: str | None):
    if cmd == "register":
        engine = (HERE / ".deployed").read_text().strip()
        body = {
            "displayName": "Support Copilot Agent",
            "description": "Answers questions about past Acme Retail Cloud support calls: what we "
                           "promised a customer, open tickets and next actions, and the runbook "
                           "for an error code.",
            "adkAgentDefinition": {"provisionedReasoningEngine": {"reasoningEngine": engine}},
            # Visible to every user of the Gemini Enterprise app (not only the person who registered it).
            "sharingConfig": {"scope": "ALL_USERS"},
        }
        r = requests.post(BASE, headers=headers(), data=json.dumps(body), timeout=60)
    elif cmd == "list":
        r = requests.get(BASE, headers=headers(), timeout=60)
    elif cmd == "unregister" and arg:
        r = requests.delete(f"{BASE}/{arg}", headers=headers(), timeout=60)
    else:
        sys.exit(__doc__)
    print(r.status_code)
    print(json.dumps(r.json(), indent=2) if r.text else "")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2] if len(sys.argv) > 2 else None)
