"""Looks at the film's own frames, before any encoding: is every one there, is none black or empty, and does nothing flicker?

  uv run --offline --with numpy --with pillow python check_frames.py [DIR] [--json found.json]      (default: renders/drafts/<id>/film)

Inside a shot a picture may only change steadily. Each frame is compared with its two neighbours, block by block (40 pixels at full
size): a block that jumps away for one or two frames and comes back is a flash. A thing that crosses a block that fast does the same,
so every line of the report is a place to look at, not a fault. It also lists frames that are equal to the one before (a stalled
animation) and prints the largest steps between neighbours. About 20 seconds on 8 processes.
"""
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timing as T  # noqa: E402

DRAFTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "renders", "drafts", os.path.basename(os.path.dirname(HERE)))
args = sys.argv[1:]
DIR = args[0] if args and not args[0].startswith("--") else os.path.join(DRAFTS, "film")
GW, GH = 27, 48                # blocks of 40 x 40 pixels at full size (20 at half)


def small(f):
    p = os.path.join(DIR, f"film_{f:04d}.png")
    if not os.path.exists(p):
        return None
    im = Image.open(p).convert("RGB")
    size = im.size
    a = np.asarray(im.resize((GW * 4, GH * 4), Image.BOX), np.float32)
    return a.reshape(GH, 4, GW, 4, 3).mean((1, 3)), a.mean(), a.std(), size


def main():
    t = time.time()
    last = T.length()
    with ProcessPoolExecutor(8) as pool:
        got = list(pool.map(small, range(1, last + 1), chunksize=32))
    gone = [i + 1 for i, g in enumerate(got) if g is None]
    if gone:
        raise SystemExit(f"{len(gone)} frames missing: {gone[:12]}")
    sizes = {g[3] for g in got}
    print(f"check_frames: {last} frames, {sizes}, all there")
    print("  dark (mean under 25 of 255):", [i + 1 for i, g in enumerate(got) if g[1] < 25] or "none", "   flat (no detail):", [i + 1 for i, g in enumerate(got) if g[2] < 6] or "none")
    x = np.stack([g[0] for g in got])
    found, same, step = [], [], []
    for n, _, a, b in T.shots():
        for f in range(a, b + 1):
            i = f - 1
            if f > a:
                d = np.abs(x[i] - x[i - 1]).mean()
                step.append((float(d), n, f))
                if d < 0.02:
                    same.append(f)
            for w in (1, 2):                      # one or two frames that jump away and come back
                if a < f and f + w <= b:
                    j, k = i - 1, i + w
                    here = x[i:i + w].mean(0)
                    away = np.minimum(np.abs(here - x[j]), np.abs(here - x[k])).mean(-1)
                    back = np.abs(x[k] - x[j]).mean(-1)
                    s = away - 1.3 * back
                    whole = float(np.median(np.sign(here - x[j]).mean(-1) * away))
                    if s.max() > 16:
                        r, c = np.unravel_index(int(s.argmax()), s.shape)
                        found.append((float(s.max()), n, f, w, int((s > 12).sum()), c * 40 + 20, r * 40 + 20, whole))
    print(f"  equal to the frame before: {len(same)} {same[:20]}")
    print("  largest steps inside shots:", ", ".join(f"{n} {f} ({d:.0f})" for d, n, f in sorted(step, reverse=True)[:12]))
    print(f"  jumps that come back: {len(found)}")
    for s, n, f, w, k, cx, cy, _ in sorted(found, reverse=True)[:60]:
        print(f"    {n} frame {f}{'+1' if w == 2 else ''}  strength {s:.0f}  blocks {k}  at x {cx} y {cy}")
    if "--json" in args:
        import json
        with open(args[args.index("--json") + 1], "w") as fh:
            json.dump([dict(shot=n, frame=f, two=w == 2, strength=round(s), blocks=int(k), x=int(cx), y=int(cy)) for s, n, f, w, k, cx, cy, _ in found], fh)
    print(f"  {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
