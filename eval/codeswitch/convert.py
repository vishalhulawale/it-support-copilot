"""Convert your recordings to what Speech-to-Text expects (16 kHz, mono, PCM16 WAV).

Put the recordings in eval/codeswitch/recordings/ named cs01.m4a, cs02.m4a ... (any format
ffmpeg reads: m4a from Windows Sound Recorder, mp3, wav ...), then run:
    gateway\\.venv\\Scripts\\python eval\\codeswitch\\convert.py
Output: eval/codeswitch/audio/<id>.wav (git-ignored, like all .wav files).
"""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC, DST = HERE / "recordings", HERE / "audio"

if not shutil.which("ffmpeg"):
    sys.exit("ffmpeg not found on PATH")
DST.mkdir(exist_ok=True)
files = sorted(p for p in SRC.glob("cs*.*") if p.is_file()) if SRC.exists() else []
if not files:
    sys.exit(f"No recordings in {SRC} (expected cs01.m4a, cs02.m4a, ...)")
for f in files:
    out = DST / f"{f.stem}.wav"
    # -af: trim leading silence (>0.3 s quiet) so the test isn't dominated by "waiting to speak"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f),
                    "-af", "silenceremove=start_periods=1:start_silence=0.3:start_threshold=-45dB",
                    "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(out)], check=True)
    print("ok", out.name)
