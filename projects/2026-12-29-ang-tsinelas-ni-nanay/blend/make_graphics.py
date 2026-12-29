"""The film's flat graphics, drawn with Pillow (no bpy): the subtitles. The other words in the picture (1, 2, 3, SABLAY!, SAPUL! and the
closing question) are 3D letters in the shots. The question is spoken while its letters come up word by word, so it has no subtitle.

  uv run --offline --with pillow python make_graphics.py

Subtitles: every chunk of timing.LINES on at most two lines, white with a dark outline and a soft shadow. As in the user's study of
Facebook Reels, only the key words carry a colour (timing.KEY: yellow, cyan or red): a key word turns to its colour with a small jump
when it is spoken and keeps it. A chunk comes in with a short pop. The text sits low, as the user asked, not in the middle of the
picture: the last baseline is y 1365 (71 % down) and the ink stays inside x 140 to 940, clear of the Reels buttons on the right and of
the caption and name band below. A chunk is on screen at least MIN_ON seconds (the master prompt's 1.1 s): where the voice runs on too
fast for one of timing's chunks, REGROUP splits that line's words differently for the subtitles (the words stay letter for letter).

Writes one transparent 1080 x 1920 PNG per state into assets/graphics/subs/ and subs.json beside them: [first frame, end frame, file]
on the film's clock, which build_edit.py lays on the timeline.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timing as T  # noqa: E402
import typeset  # noqa: E402

GRAPHICS = os.path.join(HERE, "..", "assets", "graphics")
FONT = os.path.join(HERE, "..", "assets", "fonts", "Inter-ExtraBold.ttf")
SUBS = os.path.join(GRAPHICS, "subs")
W, H = 1080, 1920
SIZE, LEADING = 62, 77          # subtitle size and line spacing in pixels
LAST_BASELINE = 1365            # the last subtitle line's baseline
X0, X1 = 140, 940               # the ink stays between these
ONE_LINE_MAX = 700              # longer than this: two balanced lines
MIN_ON = 1.1                    # a chunk stays at least this long (seconds)
NO_SUB = (35,)                  # the closing question: it stands in the picture as 3D letters
# lines whose subtitles are grouped otherwise than timing's chunks, so that no chunk flashes by: line: the number of words per chunk
REGROUP = {21: (6,),           # "Sa duyan," was on for 0.90 s
           33: (7,)}           # "Patingin nga ulit" was on for 0.67 s
# chunks that come in so many frames after their first word starts, not EARLY frames before it, so that the chunk before them stays MIN_ON
ON_WORD = {(0, 1): 0, (12, 1): 1}
# where a chunk breaks when the balanced split would tear words that belong together ("/" is the break)
BREAKS = []
WHITE, INK = (255, 255, 255), (14, 14, 20)
COLOURS = {T.YELLOW: (255, 212, 40), T.CYAN: (104, 232, 255), T.RED: (255, 92, 78)}
STROKE, SHADOW_DY = 7, 5
HOLD = 0.6                      # a chunk stays this long after its last word, or until the next one
EARLY = 2                       # a chunk is on screen this many frames before its first word
POP_IN = ((0.90, 0.55), (0.98, 0.9), (1.025, 1.0))      # (size, opacity) of a chunk's first frames
JUMP = (1.13, 1.10, 1.05, 1.02)                         # size of a key word in the frames after it is spoken
ROOM = 7                        # a jumping word grows at most this many pixels on each side, so that it does not touch its neighbours


def font(size=SIZE):
    return ImageFont.truetype(FONT, size)


def sub_chunks():
    """[(line, chunk, start, end, [(word, start, end)], text)] of the subtitles, in film seconds: timing's chunks, regrouped where
    REGROUP says so."""
    out, lines = [], {}
    for i, j, s, e, words in T.chunks():
        if i not in NO_SUB:
            lines.setdefault(i, []).append(words)
    for i in sorted(lines):
        groups = lines[i]
        if i in REGROUP:
            words = [w for ws in groups for w in ws]
            if sum(REGROUP[i]) != len(words):
                raise SystemExit(f"REGROUP {i}: {sum(REGROUP[i])} words, the line has {len(words)}")
            cuts = [sum(REGROUP[i][:k]) for k in range(len(REGROUP[i]) + 1)]
            groups = [words[a:b] for a, b in zip(cuts, cuts[1:])]
        for j, ws in enumerate(groups):
            out.append((i, j, ws[0][1], ws[-1][2], ws, " ".join(w[0] for w in ws)))
    if " ".join(c[5] for c in out) != " ".join(T.line_text(i) for i in range(len(T.LINES)) if i not in NO_SUB):
        raise SystemExit("the subtitles do not say what timing.LINES says")
    return out


def keys(i, text):
    """{word number: colour} of a subtitle chunk of line i: timing.KEY's words for that line, wherever its chunks now break."""
    want = {q: c for (li, _), ws in T.KEY.items() if li == i for q, c in ws.items()}
    return {k: COLOURS[want[T.bare(w)]] for k, w in enumerate(text.split()) if T.bare(w) in want}


def layout(text, f):
    """[words of a line]: one line if short, else the two-line split with the narrower longest line (or the one BREAKS gives)."""
    words = text.split()
    width = lambda ws: typeset.length(" ".join(ws), f)  # noqa: E731
    if width(words) <= ONE_LINE_MAX or len(words) < 2:
        return [words]
    own = {b.replace(" / ", " "): len(b.split(" / ")[0].split()) for b in BREAKS}
    best = own.get(text) or min(range(1, len(words)), key=lambda k: max(width(words[:k]), width(words[k:])))
    lines = [words[:best], words[best:]]
    if max(width(l) for l in lines) > X1 - X0 - 2 * STROKE:
        raise SystemExit(f"subtitle too wide even on two lines: {text!r}")
    return lines


def draw(text, lit, size, alpha, path, f):
    """One state: `lit` is {word number: (colour, size)}; `size` and `alpha` are the whole chunk's. Returns the ink box."""
    lines = layout(text, f)
    img, shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0)), Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d, ds = ImageDraw.Draw(img), ImageDraw.Draw(shadow)
    space = f.getlength(" ")
    mid = LAST_BASELINE - (len(lines) - 1) * LEADING / 2 - SIZE * 0.36
    k = 0
    late = []
    for li, ws in enumerate(lines):
        y = LAST_BASELINE - (len(lines) - 1 - li) * LEADING
        x = W / 2 - typeset.length(" ".join(ws), f) / 2
        for w in ws:
            col, s = lit.get(k, (WHITE, 1.0))
            if s > 1.0:
                late.append((w, x, y, col, min(s, 1 + 2 * ROOM / typeset.length(w, f))))
            else:
                put(d, ds, w, x, y, col, size, f, mid)
            x += typeset.length(w, f) + space
            k += 1
    for w, x, y, col, s in late:              # a jumping word is drawn over its neighbours
        put(d, ds, w, x, y, col, s * size, f, mid, s)
    out = Image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(4)), img)
    if alpha < 1.0:
        out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
    out.save(path, compress_level=6)
    return out.getbbox()


def put(d, ds, w, x, y, col, scale, f, mid, own=1.0, size=SIZE, stroke=STROKE, drop=SHADOW_DY):
    """A word at (x, y), scaled about the chunk's middle and, when it jumps, about its own."""
    whole = scale / own
    cx, cy = x + typeset.length(w, f) / 2, y - size * 0.36
    cx, cy = W / 2 + (cx - W / 2) * whole, mid + (cy - mid) * whole
    g = f if abs(scale - 1) < 1e-6 else font(size * scale)
    px, py = cx - typeset.length(w, g) / 2, cy + size * 0.36 * scale
    st = max(1, round(stroke * scale))
    typeset.draw(ds, px, py + drop, w, g, (0, 0, 0, 165), stroke=st, ink=(0, 0, 0, 165))
    typeset.draw(d, px, py, w, g, col + (255,), stroke=st, ink=INK + (255,))


def states():
    """[(chunk text, first frame, end frame, {lit words}, size, alpha)]: abutting runs of equal frames."""
    cs = sub_chunks()
    end_film = T.length() + 1
    cuts = [a for _, _, a, _ in T.shots()]

    def first(n):
        """A chunk comes in just before its first word; where a shot cuts in for it, exactly on the cut."""
        s = T.frame(cs[n][2])
        near = [c for c in cuts if -1 <= s - c <= 5]
        early = -ON_WORD[cs[n][:2]] if cs[n][:2] in ON_WORD else EARLY
        return near[0] if near and n else max(s - early, T.frame(cs[n - 1][3]) if n else 1)
    out = []
    for n, (i, j, s, e, words, text) in enumerate(cs):
        f0 = first(n)
        nxt = first(n + 1) if n + 1 < len(cs) else end_film
        f1 = min(nxt, T.frame(e + HOLD), end_film)
        # an old chunk does not hang over into the next shot for a few frames
        over = [c for c in cuts if T.frame(e) <= c < f1]
        if over:
            f1 = over[0]
        key = keys(i, text)
        run = None
        for f in range(f0, f1):
            size, alpha = POP_IN[f - f0] if f - f0 < len(POP_IN) else (1.0, 1.0)
            lit = {}
            for k, col in key.items():
                a = f - T.frame(words[k][1])
                if a >= 0:
                    lit[k] = (col, JUMP[a] if a < len(JUMP) else 1.0)
            st = (text, tuple(sorted(lit.items())), size, alpha)
            if run and run[0] == st:
                run[2] = f + 1
            else:
                run = [st, f, f + 1, i, j]
                out.append(run)
    return [(r[0], r[1], r[2], r[3], r[4]) for r in out]


def main():
    os.makedirs(SUBS, exist_ok=True)
    for name in os.listdir(SUBS):
        if name.startswith("sub_") and name.endswith(".png") or name == "subs.json":
            os.remove(os.path.join(SUBS, name))
    f = font()
    table, boxes = [], []
    rows = states()
    for (text, lit, size, alpha), f0, f1, i, j in rows:
        name = f"sub_{i:02d}_{j:02d}_{f0:04d}.png"
        boxes.append(draw(text, dict(lit), size, alpha, os.path.join(SUBS, name), f))
        table.append([f0, f1, name])
    bad = [(a, b) for a, b in zip(table, table[1:]) if a[1] > b[0]]
    if bad:
        raise SystemExit(f"subtitle states overlap: {bad[:3]}")
    with open(os.path.join(SUBS, "subs.json"), "w") as fh:
        json.dump(table, fh)
    cs = sub_chunks()
    two = sum(len(layout(c[5], f)) == 2 for c in cs)
    left, top = min(b[0] for b in boxes), min(b[1] for b in boxes)
    right, bottom = max(b[2] for b in boxes), max(b[3] for b in boxes)
    on = {}
    for (text, *_), f0, f1, i, j in rows:
        a, b = on.get((i, j), (f0, f1))
        on[(i, j)] = (min(a, f0), max(b, f1))
    text_of = {(c[0], c[1]): c[5] for c in cs}
    short = sorted(((b - a) / T.FPS, i, j) for (i, j), (a, b) in on.items())
    print(f"make_graphics: {len(on)} chunks ({two} on two lines), {len(rows)} states; ink x {left}..{right}, y {top}..{bottom}")
    print("shortest on screen:", ", ".join(f"{text_of[(i, j)]!r} {t:.2f} s" for t, i, j in short[:4]))
    under = [(text_of[(i, j)], round(t, 2)) for t, i, j in short if t < MIN_ON - 1e-9]
    if under:
        print("  UNDER", MIN_ON, "s:", under)
    for c in cs:
        ls = layout(c[5], f)
        if len(ls) == 2:
            print(f"  two lines {c[0]},{c[1]}: {' '.join(ls[0])} / {' '.join(ls[1])}")


if __name__ == "__main__":
    main()
