import subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
# FFmpeg decodes: the av package of this environment does not take the options faster-whisper gives it
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
m = WhisperModel("small", device="cpu", compute_type="int8", local_files_only=True)
lang = sys.argv[2] if len(sys.argv) > 2 else "tl"
seg, info = m.transcribe(np.frombuffer(raw, np.float32).copy(), language=lang, beam_size=5, word_timestamps=False)
for s in seg:
    print(f"{s.start:6.2f} {s.end:6.2f} {s.text}")
