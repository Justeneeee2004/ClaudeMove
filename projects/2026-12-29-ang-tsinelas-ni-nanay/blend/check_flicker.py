"""Things that show for one frame only: a pencil that whips round, a surface that blinks, a smear. The scan follows the motion: every
block of 32 pixels is looked for in the frame before and in the frame after, up to 48 pixels away in every direction. What fits neither
of them, much worse than the frames around it, is listed. check_frames.py compares without following, so its list is full of plain motion.

  uv run --offline --with numpy --with pillow python -B check_flicker.py [DIR] [--shots S01,S02] [--least 7] [--jobs 5]

Prints for each finished shot the strongest places: frame, x and y in the picture, strength (levels of 255 above the usual). Places to look
at: an eye that blinks, a sign that flips or a cut in the light belong to the film. About 0.15 seconds a frame on one process.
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
DIR = args[0] if args and not args[0].startswith("--") else os.path.join(DRAFTS, "film")
LEAST = float(opt("--least", 7))
ONLY = opt("--shots", "").split(",") if "--shots" in args else None
W, H, B, R = 272, 480, 8, 12           # the picture at a quarter, its blocks, and how far a block is looked for
SHIFTS = [(dx, dy) for dy in range(-R, R + 1, 2) for dx in range(-R, R + 1, 2)]


def small(f):
    im = Image.open(os.path.join(DIR, f"film_{f:04d}.png")).convert("L")
    return np.asarray(im.resize((W, H), Image.BOX), np.int16)


def misfit(c, q):
    """How badly each block of c fits its best place in q: the mean step per pixel."""
    pad = np.pad(q, R, mode="edge")
    best = np.full((H // B, W // B), 1e9, np.float32)
    for dx, dy in SHIFTS:
        d = np.abs(c - pad[R + dy:R + dy + H, R + dx:R + dx + W])
        best = np.minimum(best, d.reshape(H // B, B, W // B, B).sum((1, 3)))
    return best / (B * B)


def look(part):
    a, b, lo, hi = part                 # the shot's ends, and the frames of this part
    S = {f: small(f) for f in range(max(a, lo - 1), min(b, hi + 1) + 1)}
    out = []
    for f in range(lo, hi + 1):
        e = [misfit(S[f], S[g]) for g in (f - 1, f + 1) if g in S and a <= g <= b]
        out.append(np.minimum(e[0], e[-1]) if len(e) == 2 else np.zeros_like(e[0]))
    return out


if __name__ == "__main__":
    done = [s for s in T.shots() if (not ONLY or s[0] in ONLY) and all(os.path.exists(os.path.join(DIR, f"film_{f:04d}.png")) for f in range(s[2], s[3] + 1))]
    parts = [(n, (a, b, k, min(b, k + 23))) for n, _, a, b in done for k in range(a, b + 1, 24)]
    with ProcessPoolExecutor(int(opt("--jobs", 5))) as ex:
        got = list(ex.map(look, [p for _, p in parts]))
    for name, _, a, b in done:
        E = np.stack([x for (n, _), g in zip(parts, got) if n == name for x in g])
        near = np.stack([np.median(E[max(0, t - 5):t + 6], 0) for t in range(len(E))])
        s = E - near
        hits = []
        for _ in range(8):
            t, y, x = np.unravel_index(s.argmax(), s.shape)
            if s[t, y, x] < LEAST:
                break
            hits.append(f"f{a + t} ({int((x + .5) * 1080 / (W // B))}, {int((y + .5) * 1920 / (H // B))}) {s[t, y, x]:.0f}")
            s[max(0, t - 1):t + 2, max(0, y - 4):y + 5, max(0, x - 4):x + 5] = 0
        print(f"{name}: " + ("; ".join(hits) if hits else "nothing"))
