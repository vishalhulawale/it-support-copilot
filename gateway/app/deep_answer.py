"""Deep answer: an on-demand, read-only, grounded answer from the Gemini Enterprise assistant.

API: Discovery Engine **v1** `AssistantService.StreamAssist` (google-cloud-discoveryengine 0.20.7),
the same call Spike B verified on 29 Nov 2026 (~19 s to the first answer text). That is far too slow
for the live path, so the engineer asks for it with a button; the fast fix card stays the default.
The search tool is pinned to our data store (acme-kb), so answers come from Acme runbooks + tickets.
"""

import asyncio
import time
from collections.abc import AsyncIterator

from google.cloud import discoveryengine_v1 as de

from .config import settings

TIMEOUT_S = 90  # streamAssist usually finishes in 20-40 s; give up after this


def deep_question(dialogue: list[dict], entities: dict, card_title: str | None = None,
                  max_lines: int = 6) -> str:
    """The question we send to the assistant, built from the call so far (pure, unit-tested).
    Uses the customer's last lines (Hinglish-normalised when available) and the entities we found."""
    said = [(d.get("normalized") or d["text"]).strip() for d in dialogue if d["speaker"] == "customer"]
    said = [s for s in said if s][-max_lines:]
    parts = ["A customer on an Acme Retail Cloud support call said:"]
    parts += [f'- "{s}"' for s in said] or ["- (nothing yet)"]
    if entities.get("errorCodes"):
        parts.append("Error codes: " + ", ".join(entities["errorCodes"]) + ".")
    if entities.get("accountIds"):
        parts.append("Account: " + ", ".join(entities["accountIds"]) + ".")
    if card_title:
        parts.append(f'Our quick suggestion so far: "{card_title}".')
    parts.append("Using Acme's runbooks and past support tickets, give the support engineer a deeper answer: "
                 "the most likely root cause, how to confirm it, the complete fix, and what to check if it "
                 "still fails. Mention similar past tickets by ID. Be concise and cite your sources.")
    return "\n".join(parts)


class DeepAnswer:
    def __init__(self):
        self.client = de.AssistantServiceAsyncClient()
        # Every Gemini Enterprise app has one built-in assistant called "default_assistant".
        self.assistant = self.client.assistant_path(
            project=settings.project, location=settings.ge_location, collection="default_collection",
            engine=settings.ge_app_id, assistant="default_assistant")
        self.data_store = (f"projects/{settings.project}/locations/{settings.ge_location}/"
                           f"collections/default_collection/dataStores/{settings.data_store}")

    async def stream(self, question: str) -> AsyncIterator[dict]:
        """Yields {"type": "text", "text": <next chunk>} while the answer streams in, then one
        {"type": "done", "citations": [...], "firstTextMs": ..., "totalMs": ..., "state": ...}.
        An `async def` with `yield` is an async generator (~ a reactive Flux you iterate with `async for`)."""
        request = de.StreamAssistRequest(
            name=self.assistant, query=de.Query(text=question),
            tools_spec=de.StreamAssistRequest.ToolsSpec(
                vertex_ai_search_spec=de.StreamAssistRequest.ToolsSpec.VertexAiSearchSpec(
                    data_store_specs=[de.SearchRequest.DataStoreSpec(data_store=self.data_store)])))
        t0 = time.perf_counter()
        ms = lambda: int((time.perf_counter() - t0) * 1000)  # noqa: E731 - tiny local helper
        first_text, citations, state = None, {}, None

        async with asyncio.timeout(TIMEOUT_S):   # Python 3.11+: cancels the block after TIMEOUT_S
            stream = await self.client.stream_assist(request=request)
            async for resp in stream:
                state = resp.answer.state.name
                for reply in resp.answer.replies:
                    gc = reply.grounded_content
                    # "thought" parts are the model's planning, not the answer: skip them.
                    if gc.content.text and not gc.content.thought:
                        if first_text is None:
                            first_text = ms()
                        yield {"type": "text", "text": gc.content.text}
                    for ref in gc.text_grounding_metadata.references:
                        dm = ref.document_metadata
                        key = dm.uri or dm.document or dm.title
                        if key and key not in citations:
                            citations[key] = {"title": dm.title or key, "uri": dm.uri or ""}
        yield {"type": "done", "citations": list(citations.values()), "firstTextMs": first_text,
               "totalMs": ms(), "state": state}
