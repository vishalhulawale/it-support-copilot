"""Spike B2: latency of the faster Gemini Enterprise data-store APIs, as alternatives
to streamAssist for the live in-call path.

Same Gemini Enterprise app + data store (acme-kb), two APIs (Discovery Engine v1):
  - search : servingConfigs.search with chunk results (retrieval only, no generation)
  - answer : servingConfigs.streamAnswer (grounded answer + citations, streamed)

Usage: python spike_b2_search_answer.py [question] --runs 5
The first call of each API is a warm-up (TLS + auth) and is reported separately.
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


def now_ms(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


async def do_search(client, serving_config: str, q: str) -> tuple[int, list[str]]:
    t0 = time.perf_counter()
    req = de.SearchRequest(
        serving_config=serving_config, query=q, page_size=5,
        content_search_spec=de.SearchRequest.ContentSearchSpec(
            search_result_mode=de.SearchRequest.ContentSearchSpec.SearchResultMode.CHUNKS))
    pager = await client.search(request=req)
    titles = []
    async for r in pager:  # iterating the pager may fetch more pages; we stop at page_size
        titles.append(r.chunk.document_metadata.title)
        if len(titles) >= 5:
            break
    return now_ms(t0), titles


async def do_answer(client, serving_config: str, q: str) -> tuple[int, int, list[str], str]:
    t0 = time.perf_counter()
    req = de.AnswerQueryRequest(
        serving_config=serving_config, query=de.Query(text=q),
        answer_generation_spec=de.AnswerQueryRequest.AnswerGenerationSpec(include_citations=True))
    first, text, titles = None, "", []
    stream = await client.stream_answer_query(request=req)
    async for resp in stream:
        if resp.answer.answer_text and first is None:
            first = now_ms(t0)
        text = resp.answer.answer_text or text  # each chunk carries the answer so far
        for ref in resp.answer.references:
            t = ref.chunk_info.document_metadata.title or ref.unstructured_document_info.title
            if t and t not in titles:
                titles.append(t)
    return first, now_ms(t0), titles, text


async def run(args):
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    project, app = os.environ["GCP_PROJECT_ID"], os.environ["GE_APP_ID"]
    sc = (f"projects/{project}/locations/global/collections/default_collection/"
          f"engines/{app}/servingConfigs/default_search")
    search_client = de.SearchServiceAsyncClient()
    answer_client = de.ConversationalSearchServiceAsyncClient()

    s_times, a_first, a_total = [], [], []
    for i in range(args.runs + 1):  # run 0 = warm-up
        st, titles = await do_search(search_client, sc, args.question)
        af, at, atitles, text = await do_answer(answer_client, sc, args.question)
        label = "warm-up" if i == 0 else f"run {i}"
        print(f"[{label}] search={st} ms  answer first text={af} ms  answer done={at} ms")
        if i == 0:
            print("  search hits :", titles)
            print("  answer cites:", atitles)
            print("  answer text :", text[:600].replace("\n", " "), "...\n")
        else:
            s_times.append(st); a_first.append(af or at); a_total.append(at)

    def stat(v):
        v = sorted(v)
        return f"min={v[0]} median={v[len(v) // 2]} max={v[-1]}"
    print(f"\nsearch          : {stat(s_times)}")
    print(f"answer 1st text : {stat(a_first)}")
    print(f"answer done     : {stat(a_total)}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("question", nargs="?", default=DEFAULT_Q)
    p.add_argument("--runs", type=int, default=5)
    asyncio.run(run(p.parse_args()))


if __name__ == "__main__":
    main()
