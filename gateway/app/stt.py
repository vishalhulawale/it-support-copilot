"""One Chirp 3 streaming session per speaker, with automatic roll-over.

API: Speech-to-Text v2 gRPC StreamingRecognize (google-cloud-speech 2.41.0,
SpeechAsyncClient), model chirp_3, us multi-region, SUPERSHORT endpointing (Spike A).

Google ends a streaming session after ~5 minutes, so `SpeakerStream.run()` keeps opening
new sessions. It rolls over right after a final result once the session is older than
`soft_restart_s` (so we don't cut a sentence), or unconditionally at `hard_restart_s`.
Audio waits in an asyncio.Queue between sessions, so nothing is lost.
"""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable

from google.api_core.client_options import ClientOptions
from google.cloud.speech_v2 import SpeechAsyncClient
from google.cloud.speech_v2.types import cloud_speech as cs

from .audio_clock import AudioClock
from .config import settings
from .protocol import Speaker, pcm_ms

log = logging.getLogger(__name__)

EventSink = Callable[[dict], Awaitable[None]]
_CLOSE = object()  # sentinel put on the queue to end the stream


def make_client() -> SpeechAsyncClient:
    # chirp_3 needs a regional endpoint, e.g. us-speech.googleapis.com
    return SpeechAsyncClient(
        client_options=ClientOptions(api_endpoint=f"{settings.stt_location}-speech.googleapis.com"))


def streaming_config() -> cs.StreamingRecognitionConfig:
    return cs.StreamingRecognitionConfig(
        config=cs.RecognitionConfig(
            explicit_decoding_config=cs.ExplicitDecodingConfig(
                encoding=cs.ExplicitDecodingConfig.AudioEncoding.LINEAR16,
                sample_rate_hertz=settings.sample_rate,
                audio_channel_count=1),
            language_codes=settings.stt_languages,
            model=settings.stt_model,
            features=cs.RecognitionFeatures(enable_automatic_punctuation=True)),
        streaming_features=cs.StreamingRecognitionFeatures(
            interim_results=True,
            endpointing_sensitivity=cs.StreamingRecognitionFeatures.EndpointingSensitivity
            .ENDPOINTING_SENSITIVITY_SUPERSHORT))


def should_restart(age_s: float, just_got_final: bool,
                   soft_s: float = settings.stt_soft_restart_s,
                   hard_s: float = settings.stt_hard_restart_s) -> bool:
    """Roll-over policy, kept pure so it is easy to unit test."""
    return age_s >= hard_s or (just_got_final and age_s >= soft_s)


class SpeakerStream:
    def __init__(self, speaker: Speaker, client: SpeechAsyncClient, sink: EventSink):
        self.speaker = speaker
        self.client = client
        self.sink = sink
        self.queue: asyncio.Queue = asyncio.Queue()
        self.clock = AudioClock()
        self.seq = 0
        self.sessions = 0
        self._closed = False
        self._session_offset_ms = 0  # call-audio position where the current session started
        self._restart = asyncio.Event()

    def push(self, pcm: bytes) -> None:
        """Called for every audio frame from the WebSocket. Never blocks."""
        if not self._closed:
            self.clock.on_chunk(pcm_ms(pcm))
            self.queue.put_nowait(pcm)

    def close(self) -> None:
        self._closed = True
        self.queue.put_nowait(_CLOSE)

    async def run(self) -> None:
        recognizer = f"projects/{settings.project}/locations/{settings.stt_location}/recognizers/_"
        while not (self._closed and self.queue.empty()):
            self.sessions += 1
            self._restart.clear()
            started = time.monotonic()
            sent = {"ms": 0}

            async def requests():  # async generator = the outgoing gRPC request stream
                yield cs.StreamingRecognizeRequest(recognizer=recognizer,
                                                   streaming_config=streaming_config())
                while True:
                    if self._restart.is_set() or time.monotonic() - started >= settings.stt_hard_restart_s:
                        return  # ends this session; the next loop iteration opens a new one
                    try:
                        item = await asyncio.wait_for(self.queue.get(), timeout=0.5)
                    except TimeoutError:
                        continue
                    if item is _CLOSE:
                        return
                    sent["ms"] += pcm_ms(item)
                    yield cs.StreamingRecognizeRequest(audio=item)

            try:
                stream = await self.client.streaming_recognize(requests=requests())
                async for resp in stream:
                    for result in resp.results:
                        if not result.alternatives:
                            continue
                        await self._emit(result)
                        if should_restart(time.monotonic() - started, result.is_final):
                            self._restart.set()
            except Exception as e:  # keep the call alive; report and start a new session
                log.exception("STT session failed (%s)", self.speaker.label)
                await self.sink({"type": "error", "speaker": self.speaker.label,
                                 "message": f"STT: {type(e).__name__}: {str(e)[:200]}"})
                await asyncio.sleep(0.5)
            self._session_offset_ms += sent["ms"]

    async def _emit(self, result) -> None:
        self.seq += 1
        audio_end = self._session_offset_ms + int(result.result_end_offset.total_seconds() * 1000)
        await self.sink({
            "type": "transcript",
            "speaker": self.speaker.label,
            "seq": self.seq,
            "text": result.alternatives[0].transcript.strip(),
            "isFinal": result.is_final,
            "lang": result.language_code,
            "audioEndMs": audio_end,
            "lagMs": self.clock.lag_ms(audio_end),
        })
