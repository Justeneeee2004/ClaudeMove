"""sheets.py: pictures to look at. Numbers find places, only eyes find faults: look at every shot in rows and at every cut before the film goes out.

  uv run --offline --with numpy --with pillow python sheets.py rows OUT.jpg WIDTH COLUMNS FRAME.png ...     frames side by side with their numbers
  uv run --offline --with numpy --with pillow python sheets.py cuts FILM.mp4 OUTDIR                          the two frames before and after every cut
                                                                                and the first and last six, from the finished film (a few seconds)
"""
import os
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

import timing as T

FFMPEG = shutil.which("ffmpeg") or os.path.expanduser("~/.local/bin/ffmpeg")
W, H = 135, 240


def rows(out, width, columns, *files):
    w, c = int(width), int(columns)
    first = Image.open(files[0])
    h = round(w * first.height / first.width)
    sheet = Image.new("RGB", (c * (w + 4), -(-len(files) // c) * (h + 4)))
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGB").resize((w, h), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 60, 13), fill=0)
        d.text((2, 1), (re.findall(r"film_(\d+)", f) or [os.path.basename(f)[:9]])[0], fill="white")
        sheet.paste(im, ((i % c) * (w + 4), (i // c) * (h + 4)))
    sheet.save(out, quality=88)
    print(out, sheet.size, len(files), "frames")


def cuts(film, out):
    os.makedirs(out, exist_ok=True)
    shots, last = T.shots()[1:], T.length()
    ends = [*range(1, 7), *range(last - 5, last + 1)]
    want = {q for _, _, a, _ in shots for q in (a - 2, a - 1, a, a + 1)} | set(ends)
    p = subprocess.Popen([FFMPEG, "-v", "error", "-i", film, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    k, i = {}, 0
    while len(b := p.stdout.read(W * H * 3)) == W * H * 3:
        i += 1
        if i in want:
            k[i] = Image.fromarray(np.frombuffer(b, np.uint8).reshape(H, W, 3))
    if i != last:
        print(f"NOT RIGHT: {i} frames in the film, {last} in timing.py")
    for s in range(0, len(shots), 24):
        im = Image.new("RGB", (4 * (4 * W + 14), 6 * (H + 14)), (30, 30, 30))
        d = ImageDraw.Draw(im)
        for j, (name, _, a, _) in enumerate(shots[s:s + 24]):
            x, y = (j % 4) * (4 * W + 14), (j // 4) * (H + 14)
            d.text((x + 2, y), f"{name} from frame {a}, {(a - 1) / T.FPS:.2f} s", fill="yellow")
            for c, q in enumerate((a - 2, a - 1, a, a + 1)):
                im.paste(k[q], (x + c * W, y + 12))
        im.save(os.path.join(out, f"cuts_{s // 24 + 1}.jpg"), quality=88)
    im = Image.new("RGB", (12 * W, H))
    for c, q in enumerate(ends):
        im.paste(k[q], (c * W, 0))
    im.save(os.path.join(out, "ends.jpg"), quality=90)
    print(f"{i} frames, {len(shots)} cuts: cuts_1.jpg ... and ends.jpg in {out}")


dict(rows=rows, cuts=cuts)[sys.argv[1]](*sys.argv[2:])
