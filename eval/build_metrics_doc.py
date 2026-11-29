"""Assemble docs/metrics.md from the latest eval results (latency, code-switching, cost).

Usage (repo root): gateway\\.venv\\Scripts\\python eval\\build_metrics_doc.py
"""

from datetime import datetime

from common import RESULTS, ROOT

SECTIONS = [
    ("latency.md", "Run `eval/latency_report.py`."),
    ("codeswitch.md", "Record the 15 utterances (`eval/codeswitch/README.md`), then run "
                      "`eval/codeswitch/run_codeswitch.py`."),
    ("cost.md", "Run `eval/latency_report.py` (it also measures cost per call)."),
]

parts = [f"# Measured metrics – Support Voice Copilot (EchoOps)\n\n"
         f"Generated {datetime.now():%Y-%m-%d %H:%M} from `eval/results/`. Every number below was measured "
         f"on real Google Cloud calls (Chirp 3, Gemini, Gemini Enterprise data store), not estimated.\n\n"
         f"Reviewer asks: (1) sub-second latency with simultaneous customer + engineer streams, "
         f"(2) Hindi–English code-switching, (3) measured AI cost per call.\n"]
notes = ROOT / "eval" / "metrics_notes.md"   # hand-written interpretation, kept next to the scripts
if notes.exists():
    parts.append(notes.read_text(encoding="utf-8"))
for name, todo in SECTIONS:
    f = RESULTS / name
    title = name[:-3].replace("codeswitch", "code-switching").capitalize()
    parts.append(f.read_text(encoding="utf-8") if f.exists() else f"## {title}\n\n_Not measured yet._ {todo}\n")
(ROOT / "docs" / "metrics.md").write_text("\n".join(parts), encoding="utf-8")
print("written docs/metrics.md")
