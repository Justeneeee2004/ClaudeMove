"""Finds surfaces that change their colour or pattern from one frame to the next and stay so (or change back): what check_flicker.py misses
when it happens at the start of a shot, where there is no frame before it.

  uv run --offline --with numpy --with pillow python -B check_repaint.py [--dir DIR] [--shots S28,S29] [--jobs 5] [--least 5]

Why it exists: Blender draws the first frames of a run with a first build of each material and later with an optimised one. A pattern that comes
from fract(sin(i * a) * 43758.5) is not the same in the two (Lola's quilt: a white patch turned dotted after one frame of S28).

Every picture is made four times smaller. The change from frame f to f + 1 is measured in fields of 24 x 24 pixels of the film and compared with
the usual change in the same field in the six steps around it. A field that changes by far more than usual, in a shot that hardly moves there,
is listed. Things that begin to move are listed too: every line is a place to look at.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timing as T  # noqa: E402

DRAFTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "renders", "drafts", os.path.basename(os.path.dirname(HERE)))
args = sys.argv[1:]
opt = lambda n, d: args[args.index(n) + 1] if n in args else d  # noqa: E731
DIR = opt("--dir", os.path.join(DRAFTS, "film"))
LEAST = float(opt("--least", 5))


def small(f):
    p = os.path.join(DIR, f"film_{f:04d}.png")
    if not os.path.exists(p):
        return None
    return np.asarray(Image.open(p).convert("RGB").resize((270, 480), Image.BOX), np.float32)


def fields(d):
    """mean over 6 x 6 points of the small picture (24 x 24 of the film)"""
    h, w = d.shape[0] // 6, d.shape[1] // 6
    return d[:h * 6, :w * 6].reshape(h, 6, w, 6).mean((1, 3))


def shot(job):
    name, a, b = job
    steps, last = [], small(a)
    for f in range(a + 1, b + 1):
        now = small(f)
        steps.append(None if now is None or last is None else fields(np.abs(now - last).mean(2)))
        last = now
    out = []
    for k, s in enumerate(steps):
        if s is None:
            continue
        near = [steps[j] for j in range(max(0, k - 3), min(len(steps), k + 4)) if j != k and steps[j] is not None]
        if len(near) < 3:
            continue
        usual = np.median(np.stack(near), 0)
        score = s - 2.0 * usual
        y, x = np.unravel_index(int(np.argmax(score)), score.shape)
        n = int((score > LEAST).sum())
        if n:
            out.append((a + k, a + k + 1, n, float(score[y, x]), float(usual[y, x]), x * 24 + 12, y * 24 + 12))
    return name, a, out


if __name__ == "__main__":
    want = opt("--shots", None)
    jobs = [(n, a, b) for n, _, a, b in T.shots() if want is None or n in want.split(",")]
    with ProcessPoolExecutor(int(opt("--jobs", 5))) as ex:
        for name, a, out in ex.map(shot, sorted(jobs, key=lambda j: j[1] - j[2])):
            first = [o for o in out if o[1] - a <= 6]
            rest = sorted((o for o in out if o[1] - a > 6), key=lambda o: -o[3] * min(o[2], 12))[:4]
            for tag, group in (("start", first), ("later", rest)):
                for f, g, n, v, u, x, y in group:
                    print(f"{name:5s} {tag} {f} to {g}: {n:4d} fields, most {v:5.1f} (usually {u:4.1f}) at {x}, {y}")
