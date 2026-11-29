"""Stream WAV files to the gateway WebSocket at real-time speed and print transcripts.

Used for end-to-end tests without a browser, and later for the M4 latency report
(both streams at once: --engineer-wav).

Usage (from gateway/, venv active, gateway running on :8080):
    python tools/replay_client.py ../data/audio/cust_err_pay_502_take_a.wav
    python tools/replay_client.py CUSTOMER.wav --engineer-wav ENGINEER.wav
"""

import argparse
import asyncio
import json
import sys
import time
import wave
from pathlib import Path

import websockets

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.protocol import BYTES_PER_MS, Speaker, make_audio_frame  # noqa: E402

CHUNK_MS = 100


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


async def main(args):
    async with websockets.connect(args.url, max_size=None) as ws:
        await ws.send(json.dumps({"type": "start", "replay": True}))
        print("<-", await ws.recv())
        t0 = time.perf_counter()
        senders = [send_audio(ws, Speaker.CUSTOMER, read_pcm(args.wav, args.tail), t0)]
        if args.engineer_wav:
            senders.append(send_audio(ws, Speaker.ENGINEER, read_pcm(args.engineer_wav, args.tail), t0))

        async def receive():
            async for raw in ws:
                ev = json.loads(raw)
                if ev.get("type") == "transcript":
                    tag = "FINAL  " if ev["isFinal"] else "interim"
                    print(f"[{int((time.perf_counter() - t0) * 1000):>6} ms] {ev['speaker']:8} {tag} "
                          f"{ev['lang'] or '-':6} lag={ev['lagMs']} ms | {ev['text']}")
                elif ev.get("type") == "insight":
                    e = ev["entities"]
                    print(f"[{int((time.perf_counter() - t0) * 1000):>6} ms]   insight #{ev['sourceSeq']} "
                          f"{'F' if ev['isFinal'] else 'i'} {ev['timing']} sent={ev['sentiment']} "
                          f"codes={e['errorCodes']} acct={e['accountIds']} | {ev['normalizedText']}")
                elif ev.get("type") == "fixcard":
                    print(f"[{int((time.perf_counter() - t0) * 1000):>6} ms] ** FIX CARD {ev['timing']} "
                          f"fromInterim={ev['fromInterim']}: {ev['title']}")
                    for st in ev["steps"]:
                        print("        -", st)
                    print("        reply:", ev["reply"])
                    print("        cites:", [c["title"] for c in ev["citations"]])
                else:
                    print(f"[{int((time.perf_counter() - t0) * 1000):>6} ms] <-", ev)

        rx = asyncio.create_task(receive())
        await asyncio.gather(*senders)
        await asyncio.sleep(0.5)
        await ws.send(json.dumps({"type": "stop"}))
        try:
            await asyncio.wait_for(rx, timeout=8)
        except (TimeoutError, websockets.ConnectionClosed):
            pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("wav")
    p.add_argument("--engineer-wav")
    p.add_argument("--url", default="ws://localhost:8080/ws/call")
    p.add_argument("--tail", type=float, default=2.0, help="seconds of silence streamed after the audio")
    asyncio.run(main(p.parse_args()))
