"""Latency report: replay a call N times with BOTH streams active, then p50/p95 per stage.

All times are measured from the moment the gateway received the audio at the end of the
utterance (so they include speech-to-text endpointing, Gemini, search, and queueing), except
"lead time", which is how long before the customer stopped talking the fix card was on screen.

Usage (repo root, gateway running on :8080):
    gateway\\.venv\\Scripts\\python eval\\latency_report.py --runs 5
Writes eval/results/latency.md (+ .json with the raw numbers).
"""

import argparse
import asyncio
import json
import sys
import time
from collections import defaultdict
from datetime import datetime

from common import RESULTS, ROOT, fmt_ms, md_table, percentile
from replay_client import DEFAULT_URL, run_call

CUSTOMER = ROOT / "data/audio/cust_err_pay_502_take_a.wav"
ENGINEER = ROOT / "data/audio/cust_err_pay_502_take_b.wav"   # second voice, played at the same time

STAGES = [
    ("stt_interim", "Interim transcript (any speaker)"),
    ("stt_final_customer", "Final transcript – customer"),
    ("stt_final_engineer", "Final transcript – engineer (simultaneous stream)"),
    ("insight", "Entities + Hinglish text ready"),
    ("retrieval_start", "Knowledge search started"),
    ("search", "Knowledge search duration"),
    ("card_write", "Fix card written by Gemini (duration)"),
    ("fix_card", "**Fix card ready (from the triggering words)**"),
    ("lead", "Fix card shown before the customer stopped talking"),
]


def stages_from(events: list[dict]) -> dict[str, list[float]]:
    s = defaultdict(list)
    for e in events:
        t = e.get("type")
        if t == "transcript" and e.get("lagMs") is not None:
            if e["isFinal"]:
                s[f"stt_final_{e['speaker']}"].append(e["lagMs"])
            else:
                s["stt_interim"].append(e["lagMs"])
        elif t == "insight" and e["isFinal"]:
            s["insight"].append(e["timing"]["sinceAudioMs"])
        elif t == "fixcard_pending":
            s["retrieval_start"].append(e["timing"]["sinceAudioMs"])
        elif t == "fixcard":
            s["search"].append(e["timing"]["searchMs"])
            s["card_write"].append(e["timing"]["cardMs"])
            s["fix_card"].append(e["timing"]["sinceAudioMs"])
    # lead time: last customer final arrives at the client minus the error-code card's arrival
    code_cards = [e["_clientMs"] for e in events if e.get("type") == "fixcard" and e["key"].startswith("codes:")]
    finals = [e["_clientMs"] for e in events if e.get("type") == "transcript" and e["isFinal"]
              and e["speaker"] == "customer"]
    if code_cards and finals:
        s["lead"].append(max(finals) - min(code_cards))
    return s


async def main(args):
    all_stages, costs = defaultdict(list), []
    for i in range(args.runs):
        t = time.perf_counter()
        events = await run_call(str(CUSTOMER), str(ENGINEER), args.url)
        (RESULTS / "raw").mkdir(parents=True, exist_ok=True)
        (RESULTS / "raw" / f"latency_run{i + 1}.json").write_text(
            json.dumps(events, ensure_ascii=False), encoding="utf-8")
        for k, v in stages_from(events).items():
            all_stages[k].extend(v)
        cost = next((e for e in events if e.get("type") == "cost"), None)
        if cost:
            costs.append(cost)
        print(f"run {i + 1}/{args.runs} done in {time.perf_counter() - t:.0f} s, "
              f"{sum(1 for e in events if e.get('type') == 'fixcard')} fix cards")
        await asyncio.sleep(args.pause)

    rows = []
    for key, label in STAGES:
        v = all_stages.get(key, [])
        rows.append([label, len(v), fmt_ms(percentile(v, 50)), fmt_ms(percentile(v, 95)),
                     fmt_ms(max(v) if v else None)])
    table = md_table(["Stage", "n", "p50", "p95", "max"], rows)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    models = ", ".join(costs[-1]["usage"]["gemini"]) if costs else "?"
    where = "on Cloud Run (us-central1)" if "run.app" in args.url else "on this PC"
    md = (f"## Latency – {stamp}\n\n"
          f"{args.runs} replays of the ERR_PAY_502 call, **customer and engineer streams at the same time** "
          f"(2 × Chirp 3 streams, us), gateway {where}, Gemini {models} (global), "
          f"knowledge search on acme-kb.\n"
          f"Measured from the moment the gateway received the audio at the end of the utterance.\n\n{table}\n")
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "latency.md").write_text(md, encoding="utf-8")
    (RESULTS / "latency.json").write_text(json.dumps({"runs": args.runs, "stamp": stamp, "stages": all_stages},
                                                     indent=1), encoding="utf-8")
    print("\n" + md)
    print(f"written {RESULTS / 'latency.md'}")
    if costs:
        cost_md = cost_section(costs, stamp)
        (RESULTS / "cost.md").write_text(cost_md, encoding="utf-8")
        print(cost_md)


def cost_section(costs: list[dict], stamp: str) -> str:
    """Average measured usage and cost per call over the runs (prices from gateway/pricing.yaml)."""
    from app.pricing import load_prices
    prices = load_prices()
    n = len(costs)
    agg = {}
    for c in costs:
        for i in c["items"]:
            a = agg.setdefault(i["name"], {"qty": 0.0, "unit": i["unit"], "usd": 0.0, "priced": True})
            a["qty"] += i["qty"] / n
            if i["usd"] is None:
                a["priced"] = False
            else:
                a["usd"] += i["usd"] / n
    rows = [[name, f"{a['qty']:,.2f} {a['unit']}", f"${a['usd']:.5f}" if a["priced"] else "price missing"]
            for name, a in agg.items()]
    total = sum(a["usd"] for a in agg.values() if a["priced"])
    complete = all(a["priced"] for a in agg.values())
    rate = (prices.get("currency") or {}).get("usd_to_inr")
    inr = f" (₹{total * rate:.2f})" if rate else ""
    rows.append(["**Total per call**", "", f"**${total:.5f}{inr}**" + ("" if complete else " + unpriced items")])
    secs = sum(costs[-1]["usage"]["sttSeconds"].values())
    md = (f"## Cost per call – {stamp}\n\n"
          f"Measured usage, averaged over {n} replays of the ~24 s ERR_PAY_502 call with both streams "
          f"(≈{secs:.0f} s of audio sent to Speech-to-Text per call). Unit prices: `gateway/pricing.yaml` "
          f"(checked {prices.get('checked_on') or 'not yet'}). streamAssist and Agent Engine are not on the "
          f"live path (0 per call). Hedged duplicate Gemini requests are included as an upper-bound estimate.\n\n"
          + md_table(["Item", "Per call", "Cost"], rows) + "\n")
    return md + ten_minute_estimate(agg, costs[-1]["usage"]["sttSeconds"], prices, rate)


def ten_minute_estimate(agg: dict, stt_seconds: dict, prices: dict, rate: float | None) -> str:
    """Scale the measured call to a 10-minute call: STT scales with call length (both streams),
    Gemini with how long the customer talks, search is capped by the number of fix cards (max 4)."""
    stt_rate = (prices.get("speech_to_text") or {}).get("per_minute")
    search_rate = (prices.get("data_store_search") or {}).get("per_1000_queries")
    cust_s = stt_seconds.get("customer") or 0
    if not (stt_rate and search_rate and cust_s):
        return ""
    stt = 2 * 10 * stt_rate
    gemini = sum(a["usd"] for name, a in agg.items() if name.startswith("gemini")) / (cust_s / 60) * 10
    search = 4 * search_rate / 1000
    total = stt + gemini + search
    inr = f" (₹{total * rate:.0f})" if rate else ""
    return (f"\n**Estimate for a 10-minute call** (both people talking throughout): Speech-to-Text 2 streams × "
            f"10 min × ${stt_rate} = ${stt:.2f}; Gemini scales with customer speech ≈ ${gemini:.2f}; knowledge "
            f"search ≤ 4 fix cards = ${search:.3f}. Total ≈ **${total:.2f}{inr}**, about "
            f"{stt / total:.0%} of it Speech-to-Text. Search is priced at the Enterprise-edition rate "
            f"(upper bound, may be covered by the Gemini Enterprise licence).\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", type=int, default=5)
    p.add_argument("--url", default=DEFAULT_URL)
    p.add_argument("--pause", type=float, default=2.0, help="seconds between runs")
    asyncio.run(main(p.parse_args()))
