import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import fmt_ms, md_table, percentile  # noqa: E402
from latency_report import stages_from  # noqa: E402


def test_percentile():
    assert percentile([], 50) is None
    assert percentile([5], 95) == 5
    assert percentile([1, 2, 3, 4], 50) == 2.5
    assert abs(percentile(list(range(1, 101)), 95) - 95.05) < 1e-9


def test_format_and_table():
    assert fmt_ms(None) == "–" and fmt_ms(850) == "850 ms" and fmt_ms(4499) == "4.50 s"
    assert md_table(["a", "b"], [[1, 2]]).splitlines()[2] == "| 1 | 2 |"


def test_stages_and_lead_time():
    ev = [
        {"type": "transcript", "speaker": "customer", "isFinal": False, "lagMs": 400, "_clientMs": 1000},
        {"type": "transcript", "speaker": "customer", "isFinal": True, "lagMs": 800, "_clientMs": 2000},
        {"type": "transcript", "speaker": "engineer", "isFinal": True, "lagMs": 900, "_clientMs": 2100},
        {"type": "fixcard", "key": "codes:ERR_PAY_502", "_clientMs": 5000,
         "timing": {"searchMs": 1000, "cardMs": 1400, "sinceAudioMs": 4200}},
        {"type": "transcript", "speaker": "customer", "isFinal": True, "lagMs": 850, "_clientMs": 17000},
    ]
    s = stages_from(ev)
    assert s["stt_interim"] == [400] and s["stt_final_customer"] == [800, 850]
    assert s["stt_final_engineer"] == [900] and s["fix_card"] == [4200]
    assert s["lead"] == [12000]
