"""Gateway entry point: FastAPI app with the call WebSocket.

Run locally (from gateway/, venv active):
    uvicorn app.main:app --port 8080 --reload

FastAPI ~ Spring WebFlux: `@app.websocket(...)` is like a @Controller mapping, and each
connection runs as an asyncio task (a lightweight coroutine, not a thread).
"""

import asyncio
import json
import logging
import uuid

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from .protocol import FrameError, Speaker, parse_audio_frame
from .stt import SpeakerStream, make_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("gateway")

app = FastAPI(title="Support Voice Copilot gateway")
_stt_client = None  # created lazily, shared by all calls (gRPC channels are reusable)


@app.get("/healthz")
async def healthz():
    return {"ok": True}


@app.websocket("/ws/call")
async def call_socket(ws: WebSocket):
    global _stt_client
    await ws.accept()
    if _stt_client is None:
        _stt_client = make_client()

    # All outgoing messages go through one queue + one sender task, because several
    # tasks (one per speaker) produce events and a WebSocket must not be written concurrently.
    outbox: asyncio.Queue = asyncio.Queue()

    async def sink(event: dict) -> None:
        await outbox.put(event)

    async def sender():
        while True:
            event = await outbox.get()
            if event is None:
                return
            await ws.send_text(json.dumps(event, ensure_ascii=False))

    streams: dict[Speaker, SpeakerStream] = {}
    tasks: list[asyncio.Task] = [asyncio.create_task(sender())]
    call_id = None

    def stream_for(speaker: Speaker) -> SpeakerStream:
        if speaker not in streams:  # open the STT session on the first audio from that speaker
            s = SpeakerStream(speaker, _stt_client, sink)
            streams[speaker] = s
            tasks.append(asyncio.create_task(s.run()))
            log.info("call %s: STT stream opened for %s", call_id, speaker.label)
        return streams[speaker]

    try:
        while True:
            msg = await ws.receive()
            if msg["type"] == "websocket.disconnect":
                break
            if msg.get("bytes") is not None:
                try:
                    speaker, pcm = parse_audio_frame(msg["bytes"])
                except FrameError as e:
                    await sink({"type": "error", "message": str(e)})
                    continue
                stream_for(speaker).push(pcm)
            elif msg.get("text") is not None:
                data = json.loads(msg["text"])
                if data.get("type") == "start":
                    call_id = data.get("callId") or uuid.uuid4().hex[:12]
                    log.info("call %s started (replay=%s)", call_id, data.get("replay"))
                    await sink({"type": "ready", "callId": call_id})
                elif data.get("type") == "stop":
                    break
    except WebSocketDisconnect:
        pass
    finally:
        for s in streams.values():
            s.close()
        # Let the STT sessions flush their last final results (bounded wait).
        await asyncio.wait([t for t in tasks[1:]], timeout=5) if len(tasks) > 1 else None
        await outbox.put(None)
        try:
            await asyncio.wait_for(tasks[0], timeout=2)
        except Exception:
            pass
        for t in tasks:
            t.cancel()
        log.info("call %s ended", call_id)
