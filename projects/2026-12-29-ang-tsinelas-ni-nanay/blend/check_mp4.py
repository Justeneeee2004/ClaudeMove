"""Is frame n of the finished film the rendered picture n? Finds frames that are missing, doubled or in the wrong place.

  uv run --offline --with numpy python -B check_mp4.py FILM.mp4 [FRAMES_DIR]

Both are read small and grey, only the part above the subtitles is compared, and the constant difference of the colour conversion is taken out first.
Every frame of the film must fit its own picture at least as well as the two before it and the two after it. Takes about 15 to 45 seconds.
"""
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
FRAMES = os.path.join(os.path.dirname(os.path.dirname(PROJECT)), "renders", "drafts", os.path.basename(PROJECT), "film")
FFMPEG = shutil.which("ffmpeg") or os.path.expanduser("~/.local/bin/ffmpeg")
W, H, CUT, PART = 108, 192, 120, 500


def read(source):
    raw = subprocess.run([FFMPEG, "-v", "error"] + source + ["-vf", f"scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W)[:, :CUT].astype(np.float32)


def main(film, folder=FRAMES):
    count = len([f for f in os.listdir(folder) if f.startswith("film_") and f.endswith(".png")])
    with ThreadPoolExecutor(3) as ex:
        pictures = np.concatenate(list(ex.map(
            lambda a: read(["-start_number", str(a), "-i", os.path.join(folder, "film_%04d.png"), "-frames:v", str(min(PART, count - a + 1))]),
            range(1, count + 1, PART))))
    frames = read(["-i", film])
    print(f"{len(frames)} frames in the film, {len(pictures)} pictures")
    n = min(len(frames), len(pictures))
    x, y = pictures[:n].ravel()[::97], frames[:n].ravel()[::97]
    gain, offset = np.polyfit(x, y, 1)
    levels = np.arange(0, 256, 8)
    near = [(x > v - 4) & (x <= v + 4) for v in levels]
    curve = [np.median(y[m]) if m.sum() > 50 else gain * v + offset for m, v in zip(near, levels)]
    pictures = np.interp(pictures, levels, curve).astype(np.float32)
    own = np.abs(frames[:n] - pictures[:n]).mean((1, 2))
    print(f"difference to the own picture: mean {own.mean():.2f}, largest {own.max():.2f} at frame {own.argmax() + 1} (of 255)")
    wrong = set()
    for k in (-2, -1, 1, 2):
        a, b = max(0, -k), min(n, n - k)
        wrong |= {int(a + i + 1) for i in np.where(np.abs(frames[a:b] - pictures[a + k:b + k]).mean((1, 2)) < own[a:b] - 0.05)[0]}
    ok = not wrong and len(frames) == len(pictures)
    print("every frame is its own picture, in the right order: ok" if ok else f"NOT RIGHT: {len(wrong)} frames fit a neighbour better: {sorted(wrong)[:40]}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
