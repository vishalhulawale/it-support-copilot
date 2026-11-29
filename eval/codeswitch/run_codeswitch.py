"""Code-switching test: play each recorded utterance through the real gateway pipeline
(Chirp 3 -> Gemini normalisation + entities) and score it.

Usage (repo root, gateway running on :8080):
    gateway\\.venv\\Scripts\\python eval\\codeswitch\\run_codeswitch.py
    gateway\\.venv\\Scripts\\python eval\\codeswitch\\run_codeswitch.py --only cs01 cs05
Audio: eval/codeswitch/audio/<id>.wav (16 kHz mono PCM16; see README for recording + convert.py).
Writes eval/results/codeswitch.md and .json.
"""

import argparse
import asyncio
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import RESULTS, md_table  # noqa: E402
from replay_client import DEFAULT_URL, run_call  # noqa: E402
from scoring import entity_match, normalise, wer  # noqa: E402


def hypothesis_from(events: list[dict]) -> dict:
    finals = [e for e in events if e.get("type") == "transcript" and e["isFinal"] and e["speaker"] == "customer"]
    insights = {e["sourceSeq"]: e for e in events if e.get("type") == "insight" and e["isFinal"]}
    raw = " ".join(f["text"] for f in finals)
    latin = " ".join((insights.get(f["seq"]) or {}).get("normalizedText") or f["text"] for f in finals)
    last = [e for e in events if e.get("type") == "insight"]
    ents = last[-1]["entities"] if last else {"errorCodes": [], "accountIds": []}
    return {"raw": raw, "latin": latin, "errorCodes": ents["errorCodes"], "accountIds": ents["accountIds"],
            "langs": dict(Counter(f["lang"] for f in finals))}


async def main(args):
    items = json.loads((HERE / "utterances.json").read_text(encoding="utf-8"))
    if args.only:
        items = [i for i in items if i["id"] in args.only]
    results, skipped = [], []
    for it in items:
        wav = HERE / "audio" / f"{it['id']}.wav"
        if not wav.exists():
            skipped.append(it["id"])
            continue
        events = await run_call(str(wav), None, args.url, tail_s=2.0, wait_after_s=12)
        hyp = hypothesis_from(events)
        ref = normalise(it["expected"])
        w, errors = wer(ref, normalise(hyp["latin"]))
        codes_needed = bool(it["errorCodes"] or it["accountIds"])
        res = {**it, "hyp": hyp, "wer": w, "wordErrors": errors, "refWords": len(ref),
               "codesOk": entity_match(it["errorCodes"], hyp["errorCodes"]),
               "accountsOk": entity_match(it["accountIds"], hyp["accountIds"]),
               "hasEntities": codes_needed}
        results.append(res)
        print(f"{it['id']} WER {w:5.1%}  codes {'OK ' if res['codesOk'] else 'MISS'} "
              f"accts {'OK ' if res['accountsOk'] else 'MISS'} langs {hyp['langs']} | {hyp['latin']}")

    if not results:
        sys.exit(f"No audio found in {HERE / 'audio'} (expected <id>.wav). See eval/codeswitch/README.md.")

    total_err = sum(r["wordErrors"] for r in results)
    total_ref = sum(r["refWords"] for r in results)
    code_items = [r for r in results if r["errorCodes"]]
    acct_items = [r for r in results if r["accountIds"]]
    rows = [[r["id"], r["mix"], f"{r['wer']:.0%}", "✓" if r["codesOk"] else "✗", "✓" if r["accountsOk"] else "✗",
             ", ".join(f"{k}×{v}" for k, v in r["hyp"]["langs"].items()),
             r["hyp"]["latin"].replace("|", "/")[:90]] for r in results]
    by_mix = {}
    for r in results:
        e, n = by_mix.get(r["mix"], (0, 0))
        by_mix[r["mix"]] = (e + r["wordErrors"], n + r["refWords"])
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    summary = md_table(["Metric", "Value"], [
        ["Utterances", f"{len(results)} (skipped: {', '.join(skipped) or 'none'})"],
        ["**WER (Latin-script Hinglish, after normalisation)**", f"**{total_err / total_ref:.1%}**"],
        *[[f"WER – {m}", f"{e / n:.1%}"] for m, (e, n) in sorted(by_mix.items())],
        ["**Error-code exact match**", f"**{sum(r['codesOk'] for r in code_items)}/{len(code_items)}**"],
        ["**Account-ID exact match**", f"**{sum(r['accountsOk'] for r in acct_items)}/{len(acct_items)}**"],
        ["False entities on utterances without codes",
         f"{sum(not r['codesOk'] for r in results if not r['errorCodes'])}"],
    ])
    md = (f"## Code-switching (Hindi–English) – {stamp}\n\n"
          f"Pipeline: Chirp 3 streaming (`hi-IN` + `en-IN`, us) → Gemini normalises to Latin-script Hinglish "
          f"and extracts entities. WER after normalisation (codes as one token, lower-case, no punctuation, "
          f"common transliteration variants folded; see `eval/codeswitch/scoring.py`).\n\n{summary}\n\n"
          + md_table(["ID", "Mix", "WER", "Code", "Acct", "Chirp language tags", "Copilot text"], rows) + "\n")
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "codeswitch.md").write_text(md, encoding="utf-8")
    (RESULTS / "codeswitch.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n" + md)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--only", nargs="*")
    p.add_argument("--url", default=DEFAULT_URL)
    asyncio.run(main(p.parse_args()))
