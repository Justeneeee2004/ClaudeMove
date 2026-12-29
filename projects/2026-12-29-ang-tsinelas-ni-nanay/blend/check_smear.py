"""Finds frames that are smeared while their neighbours are sharp: a motion blur that belongs to no motion in the shot.

  uv run --offline --with numpy --with pillow python check_smear.py [DIR] [--ratio 0.72]      (default: renders/drafts/<id>/film)

EEVEE sometimes blurs one frame from a wrong earlier camera or object place (the first frame of a run, or the frame on which something new
appears). In such a frame the fine detail of the whole picture falls for one or two frames and comes back. The sharpness of a frame is the
mean step between neighbouring pixels, in nine fields; a frame is listed when it falls below ratio times the lower of its neighbours
(two frames before and two after) in at least five fields, or on the first frame of a shot below ratio times the next two. About 20 s.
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
RATIO = float(args[args.index("--ratio") + 1]) if "--ratio" in args else 0.72
DIR = args[0] if args and not args[0].startswith("--") else os.path.join(DRAFTS, "film")


def sharp(f):
    p = os.path.join(DIR, f"film_{f:04d}.png")
    if not os.path.exists(p):
        return None
    im = Image.open(p).convert("L")
    if im.size[0] > 540:
        im = im.resize((540, 960), Image.BOX)
    a = np.asarray(im, np.float32)
    dx, dy = np.abs(np.diff(a, axis=1))[:-1], np.abs(np.diff(a, axis=0))[:, :-1]
    h, w = dx.shape
    out = []
    for r in range(3):
        for c in range(3):
            s = (slice(r * h // 3, (r + 1) * h // 3), slice(c * w // 3, (c + 1) * w // 3))
            out += [dx[s].mean(), dy[s].mean()]
    return np.array(out, np.float32).reshape(9, 2)


def main():
    last = T.length()
    with ProcessPoolExecutor(8) as pool:
        got = list(pool.map(sharp, range(1, last + 1), chunksize=32))
    found = []
    for n, _, a, b in T.shots():
        for f in range(a, b + 1):
            me = got[f - 1]
            if me is None:
                continue
            before = [got[q - 1] for q in (f - 2, f - 1) if q >= a and got[q - 1] is not None]
            after = [got[q - 1] for q in (f + 1, f + 2) if q <= b and got[q - 1] is not None]
            if not after:
                continue
            ref = np.max(after, 0) if not before else np.minimum(np.max(before, 0), np.max(after, 0))
            low = (me / np.maximum(ref, 0.05)).min(1)              # the direction that lost most, per field
            real = ref.max(1) > 0.6                                # fields with some detail to lose
            k = int(((low < RATIO) & real).sum())
            if real.sum() and k >= max(3, 0.55 * real.sum()):
                found.append((n, f, k, int(real.sum()), float(np.median(low[real])), "first frame" if f == a else ""))
    print(f"check_smear: {last} frames in {DIR}")
    for n, f, k, m, v, note in found:
        print(f"  {n} frame {f}: detail falls to {v:.2f} of its neighbours in {k} of {m} fields {note}")
    print(f"  {len(found)} smeared frames")


if __name__ == "__main__":
    main()
