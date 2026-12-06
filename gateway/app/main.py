"""Gateway entry point: FastAPI app with the call WebSocket.

Run locally (from gateway/, venv active):
    uvicorn app.main:app --port 8080 --reload

FastAPI ~ Spring WebFlux: `@app.websocket(...)` is like a @Controller mapping, and each
connection runs as an asyncio task (a lightweight coroutine, not a thread).
"""

import asyncio
import secrets
import json
import logging
import uuid

from collections import OrderedDict

from fastapi import Depends, FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from .accounts import AccountDirectory
from .actions import TicketDraft, cited_sources, ticket_prompt
from .brain import CallBrain
from .deep_answer import DeepAnswer, deep_question
from .config import settings
from .llm import Gemini, draft_ticket
from .pricing import compute_cost, load_prices
from .protocol import FrameError, Speaker, parse_audio_frame
from .retrieval import KnowledgeSearch
from .stt import SpeakerStream, make_client
from .store import TicketStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("gateway")

app = FastAPI(title="Support Voice Copilot gateway")
# The side panel (origin chrome-extension://<id>) calls the HTTP endpoints below.
app.add_middleware(CORSMiddleware, allow_origin_regex=r"chrome-extension://.*",
                   allow_methods=["GET", "POST"], allow_headers=["content-type", "x-copilot-key"])
# Created lazily on the first call and shared by all calls (like singleton Spring beans);
# the underlying gRPC/HTTP channels are reusable and expensive to open.
_stt_client = None
_gemini = None
_search = None
_store = None
_deep = None
_accounts = AccountDirectory()   # Firestore client is created on the first lookup
CALLS: "OrderedDict[str, CallBrain]" = OrderedDict()  # recent calls, kept in memory for post-call actions
MAX_CALLS = 20


def key_ok(given: str | None) -> bool:
    """True when no key is configured (local dev) or the given key matches (constant-time compare)."""
    return not settings.client_key or secrets.compare_digest(given or "", settings.client_key)


async def require_key(x_copilot_key: str | None = Header(default=None)):
    # FastAPI dependency (~ a Spring HandlerInterceptor) for the HTTP endpoints.
    if not key_ok(x_copilot_key):
        raise HTTPException(401, "access key missing or wrong")


@app.get("/health")   # Cloud Run's front end reserves /healthz, so use /health there
@app.get("/healthz")
async def healthz():
    return {"ok": True}


@app.websocket("/ws/call")
async def call_socket(ws: WebSocket):
    global _stt_client, _gemini, _search
    await ws.accept()
    if _stt_client is None:
        _stt_client, _gemini, _search = make_client(), Gemini(), KnowledgeSearch()

    # All outgoing messages go through one queue + one sender task, because several
    # tasks (one per speaker) produce events and a WebSocket must not be written concurrently.
    outbox: asyncio.Queue = asyncio.Queue()

    async def emit(event: dict) -> None:
        await outbox.put(event)

    brain = CallBrain(_gemini, _search, emit, accounts=_accounts)

    async def sink(event: dict) -> None:  # STT events: to the panel, and customer text to the brain
        await outbox.put(event)
        if event.get("type") == "transcript":
            brain.on_transcript(event)

    async def sender():
        while True:
            event = await outbox.get()
            if event is None:
                return
            await ws.send_text(json.dumps(event, ensure_ascii=False))

    streams: dict[Speaker, SpeakerStream] = {}
    tasks: list[asyncio.Task] = [asyncio.create_task(sender())]
    call_id = None
    authorized = key_ok(None)   # with a key configured, nothing is processed until a valid "start"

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
                if not authorized:
                    continue   # never open (paid) STT streams for an unauthenticated client
                try:
                    speaker, pcm = parse_audio_frame(msg["bytes"])
                except FrameError as e:
                    await sink({"type": "error", "message": str(e)})
                    continue
                stream_for(speaker).push(pcm)
            elif msg.get("text") is not None:
                data = json.loads(msg["text"])
                if data.get("type") == "start":
                    if not key_ok(data.get("key")):
                        log.warning("rejected a call with a missing/wrong access key")
                        await sink({"type": "error", "message": "Access key missing or wrong (Settings → Access key)."})
                        break
                    authorized = True
                    call_id = data.get("callId") or uuid.uuid4().hex[:12]
                    CALLS[call_id] = brain
                    while len(CALLS) > MAX_CALLS:
                        CALLS.popitem(last=False)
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
        # ...and give in-flight insights / fix cards a moment to finish.
        if brain.tasks:
            await asyncio.wait(list(brain.tasks), timeout=6)
        await brain.close()
        log.info("call %s metrics: %s", call_id, brain.metrics)
        if call_id:
            stt_seconds = {sp.label: s.clock.total_ms / 1000 for sp, s in streams.items()}
            usage = brain.usage(stt_seconds)
            cost = compute_cost(usage, load_prices())   # re-read so edits to pricing.yaml apply at once
            await outbox.put({"type": "cost", "callId": call_id, "usage": usage, **cost})
            log.info("call %s cost: $%s (missing prices: %s)", call_id, cost["totalUsd"], cost["missingPrices"])
            asyncio.create_task(_save_metrics(call_id, usage, cost))
        await outbox.put(None)
        try:
            await asyncio.wait_for(tasks[0], timeout=2)
        except Exception:
            pass
        for t in tasks:
            t.cancel()
        log.info("call %s ended", call_id)


async def _save_metrics(call_id: str, usage: dict, cost: dict) -> None:
    """Operational numbers only (no transcript, no customer data) -> Firestore metrics/{callId}."""
    global _store
    try:
        if _store is None:
            _store = TicketStore()
        await _store.save_metrics(call_id, {"usage": usage, "cost": cost})
    except Exception:
        log.exception("saving metrics for call %s failed", call_id)


# ---------- post-call actions (HTTP, so they work after the WebSocket has closed) ----------

def _brain(call_id: str) -> CallBrain:
    brain = CALLS.get(call_id)
    if brain is None:
        raise HTTPException(404, f"unknown or expired call {call_id}")
    return brain


@app.post("/calls/{call_id}/ticket/draft", dependencies=[Depends(require_key)])
async def ticket_draft(call_id: str):
    """Draft only. Nothing is stored here."""
    brain = _brain(call_id)
    if not brain.dialogue:
        raise HTTPException(400, "nothing was said on this call yet")
    draft, usage, ms = await draft_ticket(_gemini, ticket_prompt(brain.dialogue, brain.entities(), brain.card_list, brain.account))
    brain._count(usage)
    # Runbooks come from the citations we actually showed, not from the model's memory.
    draft.runbooks = cited_sources(brain.card_list) or draft.runbooks
    return {"draft": draft.model_dump(), "llmMs": ms}


class DeepAnswerRequest(BaseModel):   # request body (~ a Jackson DTO)
    cardTitle: str | None = None        # the fix card the button was pressed on (adds context)


@app.post("/calls/{call_id}/deep-answer", dependencies=[Depends(require_key)])
async def deep_answer(call_id: str, req: DeepAnswerRequest):
    """Read-only grounded answer from the Gemini Enterprise assistant, streamed as NDJSON
    (one JSON object per line) so the panel can show text as it arrives. Nothing is saved."""
    global _deep
    brain = _brain(call_id)
    if not brain.dialogue:
        raise HTTPException(400, "nothing was said on this call yet")
    if _deep is None:
        _deep = DeepAnswer()
    question = deep_question(brain.dialogue, brain.entities(), req.cardTitle)
    brain.deep_answers += 1   # counted on the call's cost card (if the call is still running)
    log.info("call %s: deep answer requested", call_id)

    def line(obj: dict) -> str:
        return json.dumps(obj, ensure_ascii=False) + "\n"

    async def lines():
        yield line({"type": "question", "text": question})
        try:
            async for ev in _deep.stream(question):
                yield line(ev)
        except TimeoutError:
            yield line({"type": "error", "message": "The assistant took too long. Try again."})
        except Exception as e:
            log.warning("deep answer failed: %s", e)
            yield line({"type": "error", "message": str(e)[:200]})

    return StreamingResponse(lines(), media_type="application/x-ndjson")


@app.post("/calls/{call_id}/ticket/approve", dependencies=[Depends(require_key)])
async def ticket_approve(call_id: str, ticket: TicketDraft):
    """The engineer approved (possibly edited) the draft: now, and only now, we save it.
    FastAPI validates the JSON body into TicketDraft for us (like @RequestBody @Valid)."""
    global _store
    brain = _brain(call_id)
    if _store is None:
        _store = TicketStore()
    record = {"callId": call_id, "startedAt": brain.started, "dialogue": brain.dialogue,
              "entities": brain.entities(), "fixCards": brain.card_list, "metrics": brain.metrics}
    saved = await _store.save_approved(call_id, ticket, record)
    log.info("call %s: ticket %s approved and saved", call_id, saved["ticketId"])
    return saved
