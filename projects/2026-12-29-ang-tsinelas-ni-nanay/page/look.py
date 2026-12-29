"""The look test for Stop 1: puts the test renders into pictures for the script page, the short clip of the first shot, and one sheet to send.

  uv run -q --offline --with numpy --with pillow python page/look.py FACES_DIR CLIP_DIR FULL_FRAME.png OLD_FRAME.png

FACES_DIR: hanay.png and sheet_<who>.png from blend/tingin.py; CLIP_DIR: g_0001.png ... from blend/hook.py (galaw 1-105). Writes to
renders/drafts/<project>/look, which page/make_page.py puts into the page.
"""
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); PROJECT = os.path.dirname(HERE); sys.path.insert(0, os.path.join(PROJECT, "blend"))
import typeset  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(PROJECT)), "renders", "drafts", os.path.basename(PROJECT), "look")
FONT = os.path.join(PROJECT, "assets", "fonts", "Inter-ExtraBold.ttf")
HOOK = [["Bakit", "laging", "sablay"], ["ang", "tsinelas", "ni", "Nanay?"]]


def subtitle(w):
    """The hook as the film will show it: Inter ExtraBold 62 px on 1080, the last line at y 1365, the word that counts in yellow."""
    k = w / 1080; im = Image.new("RGBA", (w, round(1920 * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, round(62 * k)); sp = f.getlength(" ")
    for ln, y in zip(HOOK, (1365 - 78, 1365)):
        x = w / 2 - typeset.length(" ".join(ln), f) / 2
        for q in ln:
            typeset.draw(d, x, y * k, q, f, (255, 196, 20, 255) if q == "sablay" else (255, 255, 255, 255), stroke=round(8 * k), ink=(16, 14, 12, 255)); x += typeset.length(q, f) + sp
    sh = im.split()[3].filter(ImageFilter.GaussianBlur(9 * k)).point(lambda v: v * .55); dark = Image.new("RGBA", im.size, (0, 0, 0, 0)); dark.putalpha(sh); dark.alpha_composite(im); return dark


def jpg(im, name, w, q=84):
    im = im.convert("RGB"); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS) if im.width != w else im; im.save(os.path.join(OUT, name), quality=q, optimize=True, progressive=True); return im


def main(faces, clip, full, old):
    os.makedirs(OUT, exist_ok=True); A = lambda n: Image.open(os.path.join(faces, n)).convert("RGB")  # noqa: E731
    row = A("hanay.png"); row = row.crop((110, 235, 1890, 1040)); jpg(row, "lineup.jpg", 1600)
    for who in ("buboy", "nanay", "nanay_tanda", "buboy_laki"): jpg(A(f"sheet_{who}.png"), f"{who}.jpg", 1500, 82)
    first = Image.open(full).convert("RGBA"); first.alpha_composite(subtitle(1080)); jpg(first, "first_frame.jpg", 720, 88)
    o = Image.open(old).convert("RGB"); jpg(o.crop((60, 200, 540, 680)), "before.jpg", 560); b = A("buboy_luha.png"); c = b.width; jpg(b.crop((round(c * .08), round(c * .12), round(c * .92), round(c * .96))), "after.jpg", 560)
    s = os.path.join(OUT, "sub.png"); w = Image.open(os.path.join(clip, "g_0001.png")).width; w += w % 2; subtitle(w).save(s)
    subprocess.run([shutil.which("ffmpeg") or os.path.expanduser("~/.local/bin/ffmpeg"), "-v", "error", "-y", "-framerate", "30", "-i", os.path.join(clip, "g_%04d.png"), "-loop", "1", "-framerate", "30", "-i", s, "-filter_complex",
                    f"[0]scale={w}:-2:flags=lanczos,format=rgba[a];[1]scale={w}:-2[b];[a][b]overlay=0:0:enable='lt(t,2.75)':shortest=1,scale=720:1280:flags=lanczos:out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-preset", "slow",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", os.path.join(OUT, "hook.mp4")], check=True); os.remove(s)
    # one sheet to send: the first frame on the left, the people and their faces on the right
    H, gap = 1620, 18; f0 = first.convert("RGB").resize((round(H * 9 / 16), H), Image.LANCZOS); R = 1500; lu = row.resize((R, round(row.height * R / row.width)), Image.LANCZOS); y = lu.height + gap; hh = (H - y - gap) // 2
    im = Image.new("RGB", (f0.width + R + 3 * gap, H + 2 * gap), (24, 27, 30)); im.paste(f0, (gap, gap)); x = f0.width + 2 * gap; im.paste(lu, (x, gap)); s1, s2 = A("sheet_buboy.png"), A("sheet_nanay.png")
    for i, sh in enumerate((s1, s2)):                                          # four of the eight faces each
        c = sh.width // 4; pick = [(0, 0), (1, 0), (2, 0), (0, 1)] if i == 0 else [(0, 0), (1, 0), (2, 1), (3, 1)]; e = (R - 3 * gap) // 4
        for k, (cx, cy) in enumerate(pick): q = min(.82, .93 * e / hh); t = sh.crop((cx * c, cy * c, cx * c + c, cy * c + c)).crop((round(c * (1 - q) / 2), round(c * .06), round(c * (1 + q) / 2), round(c * .06) + round(c * q * hh / e))).resize((e, hh), Image.LANCZOS); im.paste(t, (x + k * (e + gap), gap + y + i * (hh + gap)))
    jpg(im, "look_sheet.jpg", im.width, 90)
    for n_ in sorted(os.listdir(OUT)): print(n_, round(os.path.getsize(os.path.join(OUT, n_)) / 1024), "KB")


if __name__ == "__main__":
    main(*sys.argv[1:5])
