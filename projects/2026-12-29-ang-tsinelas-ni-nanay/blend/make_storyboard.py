"""The storyboard with pictures: every shot of STORY.md's table beside a frame of the film, six to a page, as one PDF.

  uv run --offline --with pillow python make_storyboard.py [--frames DIR] [--pages DIR]

Reads the table in STORY.md (shot, time, when and where, place, narration, what is seen, camera, sound) and the film's frames
from render_shot.py. The times on the cards are those of the finished film (timing.py). Writes storyboard.pdf beside STORY.md; --pages
also writes the pages as PNG.
"""
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timing as T  # noqa: E402
import typeset  # noqa: E402

PROJECT = os.path.dirname(HERE)
ID = "2026-12-29-ang-tsinelas-ni-nanay"
FRAMES = os.path.join(os.path.dirname(os.path.dirname(PROJECT)), "renders", "drafts", ID, "film")
W, H, M, HEAD, GAP = 2480, 1754, 64, 118, 34
COLS, ROWS = 3, 2
PAPER, CARD, INK, SOFT, SEA, GOLD = (243, 238, 226), (255, 253, 247), (28, 30, 38), (98, 100, 108), (12, 92, 124), (178, 120, 10)
# the film frame on each card (a little past the middle of the shot when not listed). The frames are the shots' own, without subtitles
PICK = dict(S01=45, S02=229, S03=329, S04=356, S05=482, S06=567, S07=672, S08=818, S09=880, S10=1027, S11=1092, S12=1124, S13=1271, S14=1399, S15=1468, S16=1602, S17=1757, S18=1873, S19=1955,
            S20=2110, S21=2253, S22=2331, S23=2412, S24=2569, S25=2679, S26=2774, S27=2845, S28=2991, S29=3142, S30=3216, S31=3300, S32=3366, S33=3480, S34=3545, S35=3801, S36=4004)


def font(size, bold=False):
    return ImageFont.truetype(os.path.join(PROJECT, "assets", "fonts", "Inter-ExtraBold.ttf" if bold else "Inter-SemiBold.ttf"), size)


def rows():
    """[(row of the table, first frame, last frame)]"""
    with open(os.path.join(PROJECT, "STORY.md"), encoding="utf-8") as fh:
        found = [[c.strip() for c in line.strip().strip("|").split("|")] for line in fh if re.match(r"\| S\d\d \|", line)]
    span = {}
    for name, _, a, b in T.shots():
        q = span.setdefault(name[:3], [a, b])                                    # S16b belongs to line 16
        q[1] = b
    if [r[0] for r in found] != list(span):
        raise SystemExit("the table in STORY.md and timing.py do not list the same shots")
    return [(r, *span[r[0]]) for r in found]


def wrap(d, text, f, width):
    out, line = [], ""
    for w in text.split():
        t = f"{line} {w}".strip()
        if typeset.length(t, f) <= width or not line:
            line = t
        else:
            out.append(line)
            line = w
    return out + [line]


def para(d, x, y, text, f, col, width, lead):
    for ln in wrap(d, text, f, width):
        typeset.draw(d, x, y, ln, f, col, anchor="la")
        y += lead
    return y


def clock(f):
    s = (f - 1) / T.FPS
    return f"{int(s // 60)}:{int(s % 60):02d}"


def main():
    frames = os.path.abspath(sys.argv[sys.argv.index("--frames") + 1]) if "--frames" in sys.argv else FRAMES
    data, pages = rows(), []
    n = COLS * ROWS
    cw = (W - 2 * M - (COLS - 1) * GAP) // COLS
    ch = (H - HEAD - M - (ROWS - 1) * GAP) // ROWS
    ph = ch - 40
    pw = round(ph * 9 / 16)
    total = -(-len(data) // n)
    low = []
    for p in range(total):
        im = Image.new("RGB", (W, H), PAPER)
        d = ImageDraw.Draw(im)
        d.text((M, 40), "ANG TSINELAS NI NANAY", font=font(44, True), fill=INK)
        t = f"Storyboard of the film, page {p + 1} of {total}"
        d.text((W - M - d.textlength(t, font=font(28)), 52), t, font=font(28), fill=SOFT)
        for k, (r, a, b) in enumerate(data[p * n:(p + 1) * n]):
            x, y = M + (k % COLS) * (cw + GAP), HEAD + (k // COLS) * (ch + GAP)
            d.rounded_rectangle((x, y, x + cw, y + ch), 18, fill=CARD, outline=(214, 206, 188), width=2)
            f = PICK.get(r[0], a + round((b - a) * .55))
            assert a <= f <= b, (r[0], f)
            pic = Image.open(os.path.join(frames, f"film_{f:04d}.png")).convert("RGB").resize((pw, ph), Image.LANCZOS)
            mask = Image.new("L", (pw, ph), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, pw, ph), 12, fill=255)
            im.paste(pic, (x + 20, y + 20), mask)
            tx, tw, ty = x + pw + 44, cw - pw - 64, y + 20
            d.text((tx, ty), r[0], font=font(40, True), fill=SEA)
            s = f"{clock(a)}  ({(b - a + 1) / T.FPS:.1f} s)"
            d.text((tx + d.textlength(r[0], font=font(40, True)) + 16, ty + 15), s, font=font(21), fill=SOFT)
            ty = para(d, tx, ty + 56, r[2], font(20), GOLD, tw, 25) + 11
            ty = para(d, tx, ty, r[4], font(24, True), INK, tw, 31) + 13
            for label, text in (("Seen", r[5]), ("Camera", r[6]), ("Sound", r[7])):
                d.text((tx, ty), label, font=font(17, True), fill=SEA)
                ty = para(d, tx, ty + 22, text, font(17), INK, tw, 21.5) + 8
            low.append((y + ch - ty, r[0]))
        pages.append(im)
    out = os.path.join(PROJECT, "storyboard.pdf")
    pages[0].save(out, save_all=True, append_images=pages[1:], resolution=212, quality=88)
    if "--pages" in sys.argv:
        folder = sys.argv[sys.argv.index("--pages") + 1]
        os.makedirs(folder, exist_ok=True)
        for k, im in enumerate(pages):
            im.save(os.path.join(folder, f"page_{k + 1}.png"))
    if min(low)[0] < 0:
        raise SystemExit(f"text runs out of its card: {sorted(low)[:6]}")
    print(f"storyboard: {len(data)} shots on {total} pages, {os.path.getsize(out) / 1e6:.1f} MB, tightest card {min(low)[0]} px free ({min(low)[1]}): {out}")


if __name__ == "__main__":
    main()
