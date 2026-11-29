"""Spike A: stream a WAV file to Speech-to-Text v2 (Chirp 3) at real-time speed
and print interim/final results with timings.

API used: Cloud Speech-to-Text **v2**, gRPC StreamingRecognize, model "chirp_3",
via the official `google-cloud-speech` library (SpeechAsyncClient, google.cloud.speech_v2).

Usage (from the spikes/ folder, venv active):
    python spike_a_chirp3_stream.py ../data/audio/cust_err_pay_502_take_a.wav
    python spike_a_chirp3_stream.py FILE.wav --region eu --lang hi-IN en-IN

Auth: uses Application Default Credentials (`gcloud auth application-default login`).
"""

import argparse
import asyncio  # Python's built-in event loop: async/await ~ CompletableFuture chains, but reads like sync code
import os
import sys
import time
import wave
from pathlib import Path

from dotenv import load_dotenv
from google.api_core.client_options import ClientOptions
from google.cloud.speech_v2 import SpeechAsyncClient
from google.cloud.speech_v2.types import cloud_speech

CHUNK_MS = 100  # same chunk size the extension will send
SAMPLE_RATE = 16000
BYTES_PER_MS = SAMPLE_RATE * 2 // 1000  # 16-bit mono = 2 bytes per sample -> 32 bytes per ms


def read_pcm(path: str) -> bytes:
    """Return raw PCM16 bytes from a 16 kHz mono WAV (fails loudly on anything else)."""
    with wave.open(path, "rb") as w:
        assert w.getframerate() == SAMPLE_RATE, f"need 16 kHz, got {w.getframerate()}"
        assert w.getnchannels() == 1, "need mono"
        assert w.getsampwidth() == 2, "need 16-bit samples"
        return w.readframes(w.getnframes())


class Clock:
    """Milliseconds since the first audio chunk was sent."""

    def __init__(self):
        self.t0 = None

    def start(self):
        self.t0 = time.perf_counter()

    def ms(self) -> int:
        return int((time.perf_counter() - self.t0) * 1000)


async def run(args):
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")  # repo-root .env
    project = os.environ["GCP_PROJECT_ID"]

    # Chirp 3 needs a regional/multi-regional endpoint, e.g. "us-speech.googleapis.com".
    # A "recognizer" is a saved config resource; "_" means "no saved recognizer, use the inline config".
    client = SpeechAsyncClient(
        client_options=ClientOptions(api_endpoint=f"{args.region}-speech.googleapis.com")
    )
    recognizer = f"projects/{project}/locations/{args.region}/recognizers/_"

    config = cloud_speech.RecognitionConfig(
        # We send raw PCM (no WAV header), so the format is declared explicitly.
        explicit_decoding_config=cloud_speech.ExplicitDecodingConfig(
            encoding=cloud_speech.ExplicitDecodingConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=SAMPLE_RATE,
            audio_channel_count=1,
        ),
        language_codes=args.lang,
        model=args.model,
        features=cloud_speech.RecognitionFeatures(enable_automatic_punctuation=True),
    )
    streaming_config = cloud_speech.StreamingRecognitionConfig(
        config=config,
        streaming_features=cloud_speech.StreamingRecognitionFeatures(
            interim_results=True,
            # How quickly the model decides an utterance ended. SHORT/SUPERSHORT = faster finals,
            # but may cut a speaker who pauses mid-sentence.
            endpointing_sensitivity=cloud_speech.StreamingRecognitionFeatures.EndpointingSensitivity[
                f"ENDPOINTING_SENSITIVITY_{args.endpointing.upper()}"
            ],
        ),
    )

    pcm = read_pcm(args.wav)
    chunk_bytes = CHUNK_MS * BYTES_PER_MS  # 3200 bytes, well under the 25 KB per-message limit
    audio_ms_total = len(pcm) // BYTES_PER_MS
    clock = Clock()
    sent = {"audio_ms": 0, "end_ms": None}  # shared with the generator below

    # Async generator = the request stream. First message carries the config, then audio.
    # We sleep between chunks to simulate a live microphone (Google expects ~real-time pacing).
    async def requests():
        yield cloud_speech.StreamingRecognizeRequest(
            recognizer=recognizer, streaming_config=streaming_config
        )
        clock.start()
        for i in range(0, len(pcm), chunk_bytes):
            yield cloud_speech.StreamingRecognizeRequest(audio=pcm[i : i + chunk_bytes])
            sent["audio_ms"] = min(audio_ms_total, (i + chunk_bytes) // BYTES_PER_MS)
            # Sleep until the wall clock catches up with the audio we've sent.
            await asyncio.sleep(max(0, sent["audio_ms"] - clock.ms()) / 1000)
        sent["end_ms"] = clock.ms()
        print(f"[{sent['end_ms']:>6} ms] -- all audio sent ({audio_ms_total} ms), closing stream --")

    print(f"model={args.model} endpointing={args.endpointing} region={args.region} lang={args.lang} file={args.wav} ({audio_ms_total} ms audio)\n")
    first_interim_ms = None
    finals = []  # (wall_ms, text, lang)

    # await -> opens the gRPC stream; then `async for` reads responses as they arrive.
    stream = await client.streaming_recognize(requests=requests())
    async for response in stream:
        now = clock.ms() if clock.t0 else 0
        for result in response.results:
            if not result.alternatives:
                continue
            text = result.alternatives[0].transcript
            # result_end_offset = how far into the audio this result reaches.
            # lag = wall time now - that audio position = how far behind real time the transcript is.
            audio_pos = int(result.result_end_offset.total_seconds() * 1000)
            lag = now - audio_pos
            kind = "FINAL  " if result.is_final else "interim"
            print(f"[{now:>6} ms] {kind} lang={result.language_code or '-':6} "
                  f"audio@{audio_pos:>6} lag={lag:>5} ms | {text}")
            if first_interim_ms is None:
                first_interim_ms = now
            if result.is_final:
                finals.append((now, text, result.language_code))

    print("\n=== Summary ===")
    print(f"first result      : {first_interim_ms} ms after first audio chunk")
    if finals and sent["end_ms"] is not None:
        print(f"last final        : {finals[-1][0]} ms "
              f"({finals[-1][0] - sent['end_ms']} ms after audio ended)")
    print("final transcript  :")
    for _, text, lang in finals:
        print(f"  [{lang}] {text}")


def main():
    # Windows consoles default to cp1252, which can't print Devanagari.
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("wav", help="16 kHz mono PCM16 WAV file")
    p.add_argument("--region", default="us", help="Speech location: us | eu (chirp_3 multi-regions)")
    p.add_argument("--model", default="chirp_3", help="STT model (chirp_3 is the plan; others for comparison)")
    p.add_argument("--endpointing", default="standard", choices=["standard", "short", "supershort"])
    p.add_argument("--lang", nargs="+", default=["hi-IN", "en-IN"], help="language codes, or 'auto'")
    asyncio.run(run(p.parse_args()))  # asyncio.run ~ starting the event loop and blocking on main()


if __name__ == "__main__":
    main()
