"""Spike B: ask the Gemini Enterprise app a question via streamAssist and print
the streamed answer, citations and timings.

API used: Discovery Engine **v1** `assistants.streamAssist` (read-only grounded answers),
via `google-cloud-discoveryengine` (discoveryengine_v1.AssistantServiceAsyncClient.stream_assist).

Usage (from spikes/, venv active):
    python spike_b_stream_assist.py
    python spike_b_stream_assist.py "checkout failing with ERR_PAY_502 after cert rotation" --runs 3
    python spike_b_stream_assist.py "..." --raw     # dump every raw response (debugging)
"""

import argparse
import asyncio
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from google.cloud import discoveryengine_v1 as de

DEFAULT_Q = "checkout failing with ERR_PAY_502 after cert rotation"


async def ask(client, assistant_name: str, question: str, raw: bool, data_store: str | None,
              model: str | None) -> dict:
    """Run one streamAssist call. Returns timings in ms."""
    request = de.StreamAssistRequest(name=assistant_name, query=de.Query(text=question))
    if data_store:
        # Point the assistant's search tool explicitly at our data store.
        request.tools_spec = de.StreamAssistRequest.ToolsSpec(
            vertex_ai_search_spec=de.StreamAssistRequest.ToolsSpec.VertexAiSearchSpec(
                data_store_specs=[de.SearchRequest.DataStoreSpec(data_store=data_store)]))
    if model:
        request.generation_spec = de.StreamAssistRequest.GenerationSpec(model_id=model)
    t0 = time.perf_counter()
    ms = lambda: int((time.perf_counter() - t0) * 1000)  # noqa: E731 - tiny local helper

    first_response = first_text = None
    answer_parts, references, state, n = [], {}, None, 0

    stream = await client.stream_assist(request=request)  # opens the server stream
    async for resp in stream:  # each item is one StreamAssistResponse chunk
        n += 1
        if first_response is None:
            first_response = ms()
        if raw:
            print(f"--- raw #{n} @ {ms()} ms ---\n{resp}")
        state = resp.answer.state.name
        for reply in resp.answer.replies:
            gc = reply.grounded_content
            # "thought" parts are the model's planning, not the answer: skip them.
            if gc.content.text and not gc.content.thought:
                if first_text is None:
                    first_text = ms()
                    print(f"[{first_text:>6} ms] first answer text")
                answer_parts.append(gc.content.text)
            for ref in gc.text_grounding_metadata.references:
                dm = ref.document_metadata
                key = dm.uri or dm.document or dm.title
                if key:
                    references[key] = dm.title or key
    total = ms()

    print(f"\n=== Answer (state={state}) ===\n{''.join(answer_parts).strip() or '(no answer text)'}")
    print("\n=== Citations ===")
    for uri, title in references.items():
        print(f"- {title}  <{uri}>")
    if not references:
        print("(none)")
    print(f"\nresponses={n}  first response={first_response} ms  "
          f"first answer text={first_text} ms  done={total} ms")
    return {"first_response": first_response, "first_text": first_text, "total": total}


async def run(args):
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    project = os.environ["GCP_PROJECT_ID"]
    location = os.environ.get("GE_LOCATION", "global")
    app_id = os.environ["GE_APP_ID"]

    # "global" uses the default endpoint; regional apps would need e.g. us-discoveryengine.googleapis.com.
    client = de.AssistantServiceAsyncClient()
    # Every Gemini Enterprise app has one built-in assistant called "default_assistant".
    name = client.assistant_path(project=project, location=location,
                                 collection="default_collection", engine=app_id,
                                 assistant="default_assistant")
    print(f"assistant={name}\nquestion={args.question!r}\n")

    results = []
    for i in range(args.runs):
        print(f"\n########## run {i + 1}/{args.runs}")
        ds = (f"projects/{project}/locations/{location}/collections/default_collection/"
              f"dataStores/{args.data_store}") if args.data_store else None
        results.append(await ask(client, name, args.question, args.raw, ds, args.model))

    if args.runs > 1:
        print("\n=== Timings over runs (ms) ===")
        for k in ("first_response", "first_text", "total"):
            vals = sorted(r[k] for r in results if r[k] is not None)
            if vals:
                print(f"{k:15}: min={vals[0]} median={vals[len(vals) // 2]} max={vals[-1]}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("question", nargs="?", default=DEFAULT_Q)
    p.add_argument("--runs", type=int, default=1)
    p.add_argument("--data-store", help="force search over this data store ID, e.g. acme-kb")
    p.add_argument("--model", help="generationSpec.modelId, e.g. gemini-2.5-flash")
    p.add_argument("--raw", action="store_true", help="print every raw response")
    asyncio.run(run(p.parse_args()))


if __name__ == "__main__":
    main()
