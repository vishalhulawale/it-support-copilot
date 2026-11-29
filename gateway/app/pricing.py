"""Per-call cost: measured usage x unit prices from gateway/pricing.yaml.

Usage dict (built by CallBrain.usage()):
    {"sttSeconds": {"customer": 31.2, "engineer": 30.8},
     "gemini": {"gemini-3.5-flash-lite": {"calls": 9, "in": 9000, "out": 1100, "thinking": 0, "hedges": 2}},
     "searches": 2, "streamAssist": 0, "agentEngineCalls": 0}
"""

from pathlib import Path

import yaml

PRICING_FILE = Path(__file__).resolve().parents[1] / "pricing.yaml"


def load_prices(path: Path = PRICING_FILE) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _get(prices: dict, *keys):
    for k in keys:
        if not isinstance(prices, dict):
            return None
        prices = prices.get(k)
    return prices


def compute_cost(usage: dict, prices: dict) -> dict:
    items, missing = [], []

    def add(name: str, qty: float, unit: str, unit_price, per: float = 1.0):
        if not qty:
            return
        if unit_price is None:
            missing.append(name)
            usd = None
        else:
            usd = qty * float(unit_price) / per
        items.append({"name": name, "qty": round(qty, 3), "unit": unit, "usd": usd})

    stt_min = sum(usage.get("sttSeconds", {}).values()) / 60
    add("Speech-to-Text (Chirp 3, both streams)", stt_min, "min", _get(prices, "speech_to_text", "per_minute"))

    for model, u in usage.get("gemini", {}).items():
        # Hedged duplicates were cancelled, but the request was already sent: estimate them
        # at the average tokens per call of that model (upper bound).
        factor = 1 + (u.get("hedges", 0) / u["calls"] if u.get("calls") else 0)
        tin = u.get("in", 0) * factor
        tout = (u.get("out", 0) + u.get("thinking", 0)) * factor
        add(f"{model} input", tin, "tokens", _get(prices, "gemini", model, "input_per_1m"), 1_000_000)
        add(f"{model} output", tout, "tokens", _get(prices, "gemini", model, "output_per_1m"), 1_000_000)

    add("Knowledge search (acme-kb)", usage.get("searches", 0), "queries",
        _get(prices, "data_store_search", "per_1000_queries"), 1000)
    add("streamAssist (Deep answer)", usage.get("streamAssist", 0), "queries", _get(prices, "stream_assist", "per_query"))
    add("Agent Engine", usage.get("agentEngineCalls", 0), "calls", _get(prices, "agent_engine", "per_call"))

    known = [i["usd"] for i in items if i["usd"] is not None]
    total = sum(known)
    rate = _get(prices, "currency", "usd_to_inr")
    return {
        "items": items,
        "totalUsd": round(total, 6),
        "totalInr": round(total * float(rate), 4) if rate is not None else None,
        "missingPrices": missing,
        "complete": not missing,
        "pricesCheckedOn": prices.get("checked_on"),
    }
