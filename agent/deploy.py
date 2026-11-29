"""Test the agent locally, or deploy it to Vertex AI Agent Engine.

SDK: google-cloud-aiplatform (vertexai.Client(...).agent_engines.create) + google-adk.
Agent Engine (now also called "Agent Runtime") is a managed service that runs our agent
code in containers and gives it an API, roughly like a managed Spring Boot host for one app.

Usage (from agent/, venv active):
    python deploy.py local "which runbook for ERR_PAY_502?"   # runs on this PC, calls Gemini
    python deploy.py deploy                                    # creates the Agent Engine resource
    python deploy.py update                                    # redeploys code in place (same resource name)
    python deploy.py remote "which runbook for ERR_PAY_502?"   # queries the deployed agent
    python deploy.py delete                                    # deletes the deployed agent
The deployed resource name is saved in agent/.deployed (git-ignored).
"""

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
load_dotenv(HERE.parent / ".env")
PROJECT = os.environ["GCP_PROJECT_ID"]
LOCATION = os.environ.get("AGENT_ENGINE_LOCATION", "us-central1")
STAGING_BUCKET = f"gs://{PROJECT}-agent-staging"
STATE_FILE = HERE / ".deployed"

# ADK talks to Gemini through Vertex AI (not the consumer API key) when these are set.
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "TRUE")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", PROJECT)
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", LOCATION)

import vertexai  # noqa: E402  (import after env vars are set)
from vertexai.agent_engines import AdkApp  # noqa: E402

from copilot_agent.agent import root_agent  # noqa: E402

# Pin the same versions locally and remotely (Google's advice; avoids pickle mismatches).
REQUIREMENTS = [
    "google-adk==2.15.1",
    "google-cloud-aiplatform[agent_engines,adk]==2.10.0",
    "cloudpickle==3.1.3",
    "pydantic==2.14.4",
    "google-cloud-firestore==2.34.1",
]


def engine_config() -> dict:
    return {
        "display_name": "support-copilot-agent",
        "description": "Support Voice Copilot post-call agent (EchoOps)",
        "staging_bucket": STAGING_BUCKET,
        "requirements": REQUIREMENTS,
        "extra_packages": ["copilot_agent"],  # our package folder, uploaded with the agent
        # Keep cost low: scale to zero when idle, one small instance max.
        "min_instances": 0,
        "max_instances": 1,
        "resource_limits": {"cpu": "1", "memory": "2Gi"},
        "container_concurrency": 3,
    }


async def print_stream(stream):
    """Print the agent's text replies and tool calls from an event stream."""
    async for event in stream:
        for part in (event.get("content") or {}).get("parts", []):
            if part.get("text"):
                print("AGENT:", part["text"].strip())
            if part.get("function_call"):
                print("TOOL CALL:", part["function_call"].get("name"), part["function_call"].get("args"))


async def main(cmd: str, message: str):
    client = vertexai.Client(project=PROJECT, location=LOCATION)

    if cmd == "local":
        app = AdkApp(agent=root_agent)
        await print_stream(app.async_stream_query(user_id="local-dev", message=message))

    elif cmd == "deploy":
        remote = client.agent_engines.create(agent=AdkApp(agent=root_agent), config=engine_config())
        name = remote.api_resource.name
        STATE_FILE.write_text(name)
        print("Deployed:", name)

    elif cmd == "update":
        # Same resource name, so the Gemini Enterprise registration keeps pointing at it.
        name = STATE_FILE.read_text().strip()
        client.agent_engines.update(name=name, agent=AdkApp(agent=root_agent), config=engine_config())
        print("Updated:", name)

    elif cmd == "remote":
        remote = client.agent_engines.get(name=STATE_FILE.read_text().strip())
        await print_stream(remote.async_stream_query(user_id="remote-test", message=message))

    elif cmd == "delete":
        name = STATE_FILE.read_text().strip()
        client.agent_engines.delete(name=name, force=True)
        STATE_FILE.unlink()
        print("Deleted:", name)

    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    os.chdir(HERE)  # extra_packages paths are relative to agent/
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "", " ".join(sys.argv[2:]) or "Hi"))
