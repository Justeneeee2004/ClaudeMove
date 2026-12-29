"""The cover: one frame of the film with two short lines of type, everything that has to be read inside the middle 4:5 of the
9:16 picture (y 285 to 1635), where a feed that crops the cover still shows it. Copied from an earlier film.

  uv run --offline --with pillow python make_cover.py FRAME.png OUT.jpg [--top 330]

The lines are the film's title: ANG TSINELAS in white, NI NANAY in the film's yellow; they do not give the answer away. Inter
ExtraBold with the dark edge and soft shadow of the film's subtitles. --top sets where the first line starts, so the type can
sit where the picture is quiet.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(os.path.dirname(HERE), "assets", "fonts", "Inter-ExtraBold.ttf")
WHITE, YELLOW, INK = (255, 255, 255), (255, 196, 20), (8, 12, 20)
LINES = [([("ANG TSINELAS", WHITE)], 1.0), ([("NI NANAY", YELLOW)], 1.36)]     # (parts, size against the first line)
SAFE_TOP, SAFE_BOTTOM, MAX_W = 285, 1635, 900


def main():
    src, out = sys.argv[1:3]
    top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 330
    base = Image.open(src).convert("RGB").resize((1080, 1920), Image.LANCZOS).convert("RGBA")
    text, shadow = (Image.new("RGBA", base.size, (0, 0, 0, 0)) for _ in range(2))
    dt, ds = ImageDraw.Draw(text), ImageDraw.Draw(shadow)

    def put(x, y, t, font, col):
        edge = max(6, round(font.size * 0.085))
        ds.text((x + 6, y + 8), t, font=font, fill=(0, 0, 0, 170), stroke_width=edge, stroke_fill=(0, 0, 0, 170))
        dt.text((x, y), t, font=font, fill=col + (255,), stroke_width=edge, stroke_fill=INK + (255,))

    def run(parts, y, font):
        x = 540 - sum(font.getlength(t) for t, _ in parts) / 2
        for t, col in parts:
            put(x, y, t, font, col)
            x += font.getlength(t)

    size = 170
    while max(sum(ImageFont.truetype(FONT, round(size * k)).getlength(t) for t, _ in parts) for parts, k in LINES) > MAX_W:
        size -= 2
    y = top
    for parts, k in LINES:
        font = ImageFont.truetype(FONT, round(size * k))
        run(parts, y, font)
        y += round(font.size * 1.22)
    shadow = shadow.filter(ImageFilter.GaussianBlur(7))
    img = Image.alpha_composite(Image.alpha_composite(base, shadow), text).convert("RGB")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out, quality=94)
    b = text.getbbox()
    inside = SAFE_TOP <= b[1] and b[3] <= SAFE_BOTTOM and 70 <= b[0] and b[2] <= 1010
    print(f"cover {img.size[0]} x {img.size[1]}, first line {size} px, ink x {b[0]} to {b[2]}, y {b[1]} to {b[3]}"
          f" ({'inside' if inside else 'OUTSIDE'} the middle 4:5): {out}")
    if not inside:
        raise SystemExit("the type leaves the middle 4:5 of the cover")


if __name__ == "__main__":
    main()
