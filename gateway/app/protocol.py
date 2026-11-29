"""WebSocket wire format between the extension and the gateway.

Client → gateway
  * binary frame: 1 byte speaker tag + PCM16 mono little-endian 16 kHz audio (~100 ms = 3200 bytes)
      tag 0 = customer (Meet tab audio), tag 1 = engineer (microphone)
  * text frame (JSON): {"type": "start", "callId": "...", "replay": false}
                       {"type": "stop"}

Gateway → client (JSON text frames)
  {"type": "ready", "callId": ...}
  {"type": "transcript", "speaker": "customer", "text": ..., "isFinal": true,
   "lang": "hi-IN", "audioEndMs": 10360, "lagMs": 780, "seq": 12}
  {"type": "error", "message": ...}
"""

from enum import IntEnum

BYTES_PER_MS = 32  # 16 000 samples/s * 2 bytes / 1000


class Speaker(IntEnum):
    CUSTOMER = 0
    ENGINEER = 1

    @property
    def label(self) -> str:
        return self.name.lower()


class FrameError(ValueError):
    pass


def parse_audio_frame(frame: bytes) -> tuple[Speaker, bytes]:
    """Split a binary frame into (speaker, pcm). Raises FrameError on bad input."""
    if len(frame) < 3:
        raise FrameError(f"frame too short: {len(frame)} bytes")
    try:
        speaker = Speaker(frame[0])
    except ValueError:
        raise FrameError(f"unknown speaker tag {frame[0]}") from None
    pcm = frame[1:]
    if len(pcm) % 2:
        raise FrameError("PCM16 payload must have an even number of bytes")
    return speaker, pcm


def make_audio_frame(speaker: Speaker, pcm: bytes) -> bytes:
    """Inverse of parse_audio_frame (used by the replay client and tests)."""
    return bytes([int(speaker)]) + pcm


def pcm_ms(pcm: bytes) -> int:
    return len(pcm) // BYTES_PER_MS
