"""Reads every subtitle back from the finished film with the Mac's own text recognition and compares it with the approved script.

  uv run --offline --with pillow python -B check_subtitles.py FILM.mp4 OUTDIR

The lines are the subtitles as shown (make_graphics.sub_chunks, with its regrouping).

OUTDIR gets one picture per subtitle and the compiled reader (read_text.swift, needs Apple's swiftc). The recognition is not perfect: it may add
a dash or mix up an apostrophe and a letter, so look at the pictures of the lines it calls DIFFERENT before changing anything.
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_graphics as G  # noqa: E402
import timing as T  # noqa: E402

BIN = os.path.expanduser("~/.local/bin/")


def cut(film, out, n, t, k, y=1215, h=200):
    path = os.path.join(out, f"c{n:02d}.png")
    subprocess.run([BIN + "ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", film, "-frames:v", "1", "-vf",
                    f"crop={int(1080 * k)}:{int(h * k)}:0:{int(y * k)},scale=1620:-2:flags=lanczos", path], check=True)
    return path


def norm(s):
    return re.sub(r"\s+", " ", s.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")).strip()


def loose(s):
    return re.sub(r"[^a-z0-9]", "", norm(s).lower())


def main(film, out):
    os.makedirs(out, exist_ok=True)
    reader = os.path.join(out, "read_text")
    if not os.path.exists(reader):
        subprocess.run(["swiftc", "-O", "-o", reader, os.path.join(HERE, "read_text.swift")], check=True)
    h = int(subprocess.run([BIN + "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=height", "-of", "csv=p=0", film],
                           capture_output=True, text=True, check=True).stdout.strip())
    want = [(n, text, (a + b) / 2) for n, (_, _, a, b, ws, text) in enumerate(G.sub_chunks())]
    with ThreadPoolExecutor(3) as ex:
        pictures = list(ex.map(lambda x: cut(film, out, x[0], x[2], h / 1920), want))
    read = dict(line.partition("\t")[::2] for line in subprocess.run([reader] + pictures, capture_output=True, text=True, check=True).stdout.splitlines())
    same = near = 0
    for (n, text, t), path in zip(want, pictures):
        got = read.get(os.path.basename(path), "")
        if norm(got) == norm(text):
            same += 1
        elif loose(got) == loose(text):
            near += 1
            print(f"  letters same, marks not  {t:6.2f} s  want {text!r}  read {got!r}")
        else:
            print(f"  DIFFERENT                {t:6.2f} s  want {text!r}  read {got!r}  look at {path}")
    print(f"{len(want)} subtitles: {same} read exactly, {near} with other marks, {len(want) - same - near} different")


if __name__ == "__main__":
    main(*sys.argv[1:3])
