import pytest

from app.audio_clock import AudioClock
from app.protocol import FrameError, Speaker, make_audio_frame, parse_audio_frame, pcm_ms
from app.stt import should_restart


# --- protocol -------------------------------------------------------------

def test_round_trip_customer_frame():
    pcm = b"\x01\x00" * 1600  # 100 ms of 16 kHz PCM16
    speaker, out = parse_audio_frame(make_audio_frame(Speaker.CUSTOMER, pcm))
    assert speaker is Speaker.CUSTOMER
    assert out == pcm
    assert pcm_ms(out) == 100


def test_engineer_tag():
    speaker, _ = parse_audio_frame(bytes([1]) + b"\x00\x00")
    assert speaker is Speaker.ENGINEER and speaker.label == "engineer"


@pytest.mark.parametrize("frame", [b"", b"\x00", bytes([7, 0, 0]), bytes([0, 1, 2, 3])])
def test_bad_frames_rejected(frame):
    with pytest.raises(FrameError):
        parse_audio_frame(frame)


# --- audio clock ------------------------------------------------------------

class FakeTime:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_lag_is_measured_from_arrival_of_the_covering_chunk():
    t = FakeTime()
    clock = AudioClock(now=t)
    for _ in range(5):            # five 100 ms chunks arriving at t = 0.0, 0.1, ... 0.4 s
        clock.on_chunk(100)
        t.t += 0.1
    t.t = 1.0                      # result arrives at t = 1.0 s
    assert clock.lag_ms(250) == 800   # 250 ms of audio sits in chunk #3, which arrived at 0.2 s
    assert clock.lag_ms(500) == 600   # last chunk arrived at 0.4 s
    assert clock.lag_ms(501) is None  # audio not received yet
    assert clock.total_ms == 500


# --- STT roll-over policy -----------------------------------------------------

@pytest.mark.parametrize("age,final,expected", [
    (10, True, False),     # young session: never restart
    (241, False, False),   # old, but mid-sentence: wait for a final
    (241, True, True),     # old and a sentence just ended: restart now
    (286, False, True),    # too old: restart even mid-sentence
])
def test_should_restart(age, final, expected):
    assert should_restart(age, final, soft_s=240, hard_s=285) is expected
