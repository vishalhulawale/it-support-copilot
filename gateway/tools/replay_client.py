"""Stream WAV files to the gateway WebSocket at real-time speed and print what comes back.

Used for end-to-end tests without a browser, and by eval/ (latency report, code-switch test),
which import `run_call` from here.

Usage (from gateway/, venv active, gateway running on :8080):
    python tools/replay_client.py ../data/audio/cust_err_pay_502_take_a.wav
    python tools/replay_client.py CUSTOMER.wav --engineer-wav ENGINEER.wav
"""

import argparse
import asyncio
import json
import os
import sys
import time
import wave
from pathlib import Path

import websockets

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.protocol import BYTES_PER_MS, Speaker, make_audio_frame  # noqa: E402

CHUNK_MS = 100
# Point the evals at Cloud Run with COPILOT_URL=wss://.../ws/call and COPILOT_KEY=<access key> (env vars, so
# the key never appears on a command line).
DEFAULT_URL = os.environ.get("COPILOT_URL", "ws://localhost:8080/ws/call")


def read_pcm(path: str, tail_s: float = 0.0) -> bytes:
    """Read a 16 kHz mono PCM16 WAV and append `tail_s` seconds of silence.

    A live mic keeps sending (near-)silence after the speaker stops, which is what lets
    Chirp's endpointing close the phrase quickly. Replay mimics that.
    """
    with wave.open(path, "rb") as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2), \
            "need 16 kHz mono PCM16 WAV (see data/audio/README.md for the ffmpeg command)"
        return w.readframes(w.getnframes()) + bytes(int(tail_s * 1000) * BYTES_PER_MS)


async def send_audio(ws, speaker: Speaker, pcm: bytes, t0: float):
    step = CHUNK_MS * BYTES_PER_MS
    for i in range(0, len(pcm), step):
        await ws.send(make_audio_frame(speaker, pcm[i:i + step]))
        # pace at real time: sleep until the wall clock catches up with the audio sent
        sent_s = (i + step) / BYTES_PER_MS / 1000
        await asyncio.sleep(max(0.0, sent_s - (time.perf_counter() - t0)))


async def run_call(customer_wav: str, engineer_wav: str | None = None, url: str = DEFAULT_URL,
                   tail_s: float = 2.0, on_event=None, wait_after_s: float = 15.0) -> list[dict]:
    """Play one call through the gateway. Returns every event received, each with
    `_clientMs` (ms since audio started, measured here). Waits for the final `cost` event."""
    events: list[dict] = []
    async with websockets.connect(url, max_size=None) as ws:
        await ws.send(json.dumps({"type": "start", "replay": True, "key": os.environ.get("COPILOT_KEY", "")}))
        ready = json.loads(await ws.recv())
        events.append(ready)
        t0 = time.perf_counter()
        senders = [send_audio(ws, Speaker.CUSTOMER, read_pcm(customer_wav, tail_s), t0)]
        if engineer_wav:
            senders.append(send_audio(ws, Speaker.ENGINEER, read_pcm(engineer_wav, tail_s), t0))

        async def receive():
            async for raw in ws:
                ev = json.loads(raw)
                ev["_clientMs"] = int((time.perf_counter() - t0) * 1000)
                events.append(ev)
                if on_event:
                    on_event(ev)

        rx = asyncio.create_task(receive())
        await asyncio.gather(*senders)
        await asyncio.sleep(0.5)
        await ws.send(json.dumps({"type": "stop"}))
        try:
            await asyncio.wait_for(rx, timeout=wait_after_s)  # gateway closes after the cost event
        except (TimeoutError, websockets.ConnectionClosed):
            pass
    return events


def print_event(ev: dict) -> None:
    t = f"[{ev['_clientMs']:>6} ms]"
    kind = ev.get("type")
    if kind == "transcript":
        tag = "FINAL  " if ev["isFinal"] else "interim"
        print(f"{t} {ev['speaker']:8} {tag} {ev['lang'] or '-':6} lag={ev['lagMs']} ms | {ev['text']}")
    elif kind == "insight":
        e = ev["entities"]
        print(f"{t}   insight #{ev['sourceSeq']} {'F' if ev['isFinal'] else 'i'} {ev['timing']} "
              f"sent={ev['sentiment']} codes={e['errorCodes']} acct={e['accountIds']} | {ev['normalizedText']}")
    elif kind == "fixcard":
        print(f"{t} ** FIX CARD {ev['timing']} fromInterim={ev['fromInterim']}: {ev['title']}")
        for st in ev["steps"]:
            print("        -", st)
        print("        reply:", ev["reply"])
        print("        cites:", [c["title"] for c in ev["citations"]])
    elif kind == "cost":
        print(f"{t} COST total ${ev['totalUsd']} / ₹{ev['totalInr']}  missing prices: {ev['missingPrices']}")
        for i in ev["items"]:
            print(f"        {i['name']:45} {i['qty']:>12} {i['unit']:7} ${i['usd']}")
    else:
        print(t, "<-", {k: v for k, v in ev.items() if k != "_clientMs"})


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("wav")
    p.add_argument("--engineer-wav")
    p.add_argument("--url", default=DEFAULT_URL)
    p.add_argument("--tail", type=float, default=2.0, help="seconds of silence streamed after the audio")
    a = p.parse_args()
    asyncio.run(run_call(a.wav, a.engineer_wav, a.url, a.tail, on_event=print_event))
