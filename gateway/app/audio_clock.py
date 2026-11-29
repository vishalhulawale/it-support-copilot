"""Maps 'audio position' to 'wall-clock time the gateway received that audio'.

Chirp 3 tells us how far into the audio a result reaches (result_end_offset). To measure
transcript latency we need to know *when* that piece of audio arrived at the gateway:
    lag = time result arrived - time the audio it covers arrived
"""

import bisect
import time


class AudioClock:
    def __init__(self, now=time.monotonic):
        self._now = now
        self._ends: list[int] = []      # cumulative audio ms at the end of each chunk
        self._walls: list[float] = []   # monotonic seconds when that chunk arrived
        self.total_ms = 0

    def on_chunk(self, chunk_ms: int) -> None:
        self.total_ms += chunk_ms
        self._ends.append(self.total_ms)
        self._walls.append(self._now())

    def arrival_of(self, audio_ms: int) -> float | None:
        """Wall time when the chunk containing `audio_ms` arrived (None if not yet received)."""
        i = bisect.bisect_left(self._ends, audio_ms)
        if i >= len(self._ends):
            return None
        return self._walls[i]

    def lag_ms(self, audio_ms: int) -> int | None:
        t = self.arrival_of(audio_ms)
        return None if t is None else int((self._now() - t) * 1000)
