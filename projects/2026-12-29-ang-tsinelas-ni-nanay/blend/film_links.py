"""film_links.py: the frames of all shots (frames/<shot>/) once more in one folder film/, for the checks that want the whole film in one place.
Hard links: they take no space, and Windows makes them without special rights.

  python3 film_links.py [--drafts DIR]              DIR/frames/Sxx/film_NNNN.png to DIR/film/film_NNNN.png
  python3 film_links.py --stand-ins OUT [--drafts DIR]
        for a half-size test of the edit before all shots are rendered: OUT/Sxx/film_NNNN.png, where a missing frame gets its nearest neighbour.
        Then: build_edit.py -- --frames OUT --render --percent 50 --tag half --blend OUT/test.blend
"""
import glob
import os
import shutil
import sys

import timing as T

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[1:]
opt = lambda n, d=None: args[args.index(n) + 1] if n in args else d  # noqa: E731
DRAFTS = opt("--drafts", os.path.join(os.path.dirname(os.path.dirname(PROJECT)), "renders", "drafts", os.path.basename(PROJECT)))


def link(src, dst, test=False):
    """Gives a picture a second name. In film/ a picture that has no other name is never removed."""
    if os.path.exists(dst) and os.path.samefile(src, dst):
        return
    if os.path.lexists(dst):
        if not (test or os.path.islink(dst) or os.stat(dst).st_nlink > 1):
            raise SystemExit(f"{dst} is a picture of its own, not a link: move it first")
        os.remove(dst)
    try:
        os.link(src, dst)
    except OSError:
        if not test:
            raise
        shutil.copyfile(src, dst)       # NTFS gives one file at most 1,023 names


frames = {int(p[-8:-4]): p for p in glob.glob(os.path.join(DRAFTS, "frames", "S*", "film_[0-9][0-9][0-9][0-9].png"))}
if not frames:
    raise SystemExit(f"no frames under {os.path.join(DRAFTS, 'frames')}")
out = opt("--stand-ins")
if out:
    if os.path.abspath(out) == os.path.abspath(os.path.join(DRAFTS, "frames")):
        raise SystemExit("stand-ins never go into the real frames folder")
    have, missing = sorted(frames), 0
    for name, _, a, b in T.shots():
        os.makedirs(os.path.join(out, name), exist_ok=True)
        for f in range(a, b + 1):
            missing += f not in frames
            link(frames.get(f) or frames[min(have, key=lambda q: abs(q - f))], os.path.join(out, name, f"film_{f:04d}.png"), test=True)
    print(f"{T.length()} frames in {out}, {missing} of them stand-ins")
else:
    film = os.path.join(DRAFTS, "film")
    os.makedirs(film, exist_ok=True)
    for f, p in frames.items():
        link(p, os.path.join(film, f"film_{f:04d}.png"))
    print(f"{len(frames)} of {T.length()} frames in {film}")
