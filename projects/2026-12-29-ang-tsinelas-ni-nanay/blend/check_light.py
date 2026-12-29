"""check_light.py <frames dir> S24 S26 ... : light that jumps. In a part of the picture where nothing moves, brightness should change
little by little; when it changes in one single frame, a lamp, a shadow or the haze switched. Prints per shot the frames where this
happens in three or more blocks of the picture. Run it on the finished frames, before the cut:
    uv run --offline --with numpy --with pillow python blend/check_light.py <frames dir> S24 S26
    uv run --offline --with numpy --with pillow python blend/check_light.py --test"""
import glob, os, sys
from multiprocessing import Pool

import numpy as np
from PIL import Image


def steps(A, lim=1.2):
    """A (n, 240, 135) grey pictures: [(index of the first frame after the step, blocks, mean change)]."""
    d = np.diff(A, axis=0)[:, :, :135].reshape(len(A) - 1, 16, 15, 9, 15).transpose(0, 1, 3, 2, 4).reshape(len(A) - 1, 144, 225); m = np.median(d, 2); r = np.abs(d - m[..., None]).mean(2); out = []
    for i in range(len(m)):
        nb = [j for j in range(max(0, i - 4), min(len(m), i + 5)) if j != i]; q = (np.abs(m[i]) > lim) & (np.abs(m[i]) > 3 * np.abs(m[nb]).max(0)) & (r[i] < .75 * np.abs(m[i]))
        if q.sum() >= 3: out.append((i + 1, int(q.sum()), round(float(m[i][q].mean()), 1)))
    return out


def shot(a):
    p = sorted(glob.glob(f"{a[0]}/{a[1]}/film_*.png")); A = np.stack([np.asarray(Image.open(q).convert("L").resize((135, 240), Image.BOX), np.float32) for q in p]); return a[1], len(p), [(int(os.path.basename(p[i])[5:9]), n, c) for i, n, c in steps(A)]


if __name__ == "__main__":
    if "--test" in sys.argv:
        rng = np.random.default_rng(1); A = np.repeat(rng.uniform(60, 180, (1, 240, 135)), 20, 0) + np.arange(20)[:, None, None] * .2 + rng.normal(0, .2, (20, 240, 135)); assert steps(A) == []; A[12:, :120] += 4; o = steps(A); assert [q[0] for q in o] == [12] and o[0][1] == 72, o; print("check_light: ok"); sys.exit()
    bad = 0
    with Pool(9) as P:
        for n, k, o in P.imap(shot, [(sys.argv[1], s) for s in sys.argv[2:]]): bad += bool(o); print(n, k, "frames", o or "ok")
    print(bad, "shots with a light step")
