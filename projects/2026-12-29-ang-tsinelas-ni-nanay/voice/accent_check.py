"""Which syllable does a Tagalog narrator lift? Every word of a take against the dictionary stress in say_it.txt. Measured, not heard.

  uv run --offline --with numpy --with pillow python voice/accent_check.py TAKE.mp3 TEXT.txt [--sheet OUT.png word@second ...]

1. Lays every sound of the text on the recording: a small hidden Markov model with three states a sound, trained on the take itself, phrase
   by phrase between the pauses delivery.py finds.
2. Compares the last two vowels of each word by length, pitch and level. What a lifted syllable looks like is learnt from the take's other
   words, never from the word being judged.
3. Prints the words that look wrong or unclear, least likely first. The list is where to listen, not a verdict: before a vowel, in a short
   function word or at a phrase end the measure is weak, so look at the sheet (spectrogram, pitch, sound borders) before believing it.

On the two takes of Ang Babae sa Pisong Pilak it agreed with the dictionary on 91 % of the words for Ramon and 78 % for a narrator the user disliked.
"""
import re
import sys
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import delivery as D  # noqa: E402

SR, HOP, WIN = D.SR, 80, 400
VOWELS = "aeiou"
AS_SAID = {"mga": "maNa", "ng": "naN", "nang": "naN", "siya": "sya", "niya": "nya", "iyon": "?iyon", "siyudad": "syudad",
           # English words and names as a Filipino narrator says them
           "runway": "ranwey", "avenue": "?abenyu", "airport": "?erport", "international": "?internasyonal", "nineteen": "nayntin", "thirty-seven": "tertiseben", "eighty-nine": "?eytinayn",
           "years": "yirs", "ten": "ten", "minutes": "minits", "terminal": "terminal", "nagche-check": "nagtsetsek", "in": "?in", "march": "marts", "fifteen": "piptin", "forty-one": "portiwan",
           "nag-take": "nagteyk", "off": "?op", "flight": "playt", "philippine": "pilipin", "airlines": "?erlayns", "bus": "bas", "building": "bildiN", "two": "tu", "floors": "plors",
           "fifty-two": "piptitu", "december": "disember", "forty-eight": "porti?eyt", "triangle": "trayaNgol", "restaurant": "restoran", "na-traffic": "natrapik", "laurie": "lori",
           "nielson": "nilson", "paseo": "paseyo", "baguio": "bagyo",
           # Ilista Mo Muna
           "tv": "tibi", "audition": "?odisyon", "role": "rol", "billboard": "bilbord", "edsa": "?edsa", "van": "ban", "next": "nekst",
           "nagpa-practice": "nagpapraktis",
           # an earlier film: years, dates and names as the voice was sent them
           "eighteen": "?eytin", "forty-four": "portipor", "thirty": "terti", "thirty-one": "tertiwan", "mey": "mey", "three": "tri", "july": "julay",
           "narciso": "narsiso", "clavería": "klaberiya", "krus": "krus", "santa": "santa",
           # an earlier film
           "new": "nyu", "year": "yir", "according": "?akordiN", "height": "hayt", "mam": "mam", "nag-college": "nagkolids", "tuition": "tyuwisyon"}
bare = lambda w: re.sub(r"[^\w\-]", "", w).lower()  # noqa: E731


def sounds(word):
    """The sounds of a word, one letter each: N is ng, j is dy, ? the catch in the throat."""
    w = bare(word)
    if w in AS_SAID:
        return AS_SAID[w]
    w = re.sub(r"d[yi](?=[aeou])", "j", w.replace("ng", "N").replace("f", "p").replace("v", "b").replace("z", "s").replace("ñ", "ny"))
    out = ""
    for i, c in enumerate(w):
        if c in VOWELS and (i == 0 or w[i - 1] in VOWELS or w[i - 1] == "-"):
            out += "?"
        out += "" if c == "-" else c
    return out


def features(y):
    """13 mel cepstra, energy and their slopes, every 5 ms."""
    n, k = 1 + max(0, (len(y) - WIN) // HOP), np.arange(26)
    y = np.append(y[0], y[1:] - 0.97 * y[:-1])
    power = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(y, WIN)[::HOP][:n] * np.hamming(WIN), 512)) ** 2
    mel = lambda f: 1127 * np.log(1 + f / 700)  # noqa: E731
    e = np.floor(513 * 700 * (np.exp(np.linspace(mel(60), mel(7600), 28) / 1127) - 1) / SR).astype(int)
    bank = np.zeros((26, 257))
    for i in range(26):
        a, b, c = e[i], max(e[i] + 1, e[i + 1]), max(e[i + 1] + 1, e[i + 2])
        bank[i, a:b], bank[i, b:c] = (np.arange(a, b) - a) / (b - a), (c - np.arange(b, c)) / (c - b)
    E = np.log(np.maximum(power @ bank.T, 1e-8))
    C = np.maximum(E, E.max() - 16) @ np.cos(np.pi / 26 * (k[:, None] + 0.5) * np.arange(14)[None])
    C = (C - C.mean(0)) / C.std(0)
    p = np.pad(C, ((4, 4), (0, 0)), "edge")
    return np.hstack([C, 0.7 * ((p[6:-2] - p[2:-6]) / 1.5 + (p[8:] - p[:-8]) / 2.0)])


def align(y, text, rounds=26):
    """[(word, [(sound, start, end)], last of its phrase)] in seconds."""
    _, rows = D.profile(y, text)
    X, fr = features(y), SR / HOP
    words, at, chains = re.sub(r"\[[^\]]*\]", " ", text).split(), 0, []
    for a, b, _, _, t in rows:
        ws = words[at:at + len(t.split())]
        at += len(ws)
        st, own = [("sil", 0)], [(-1, -1)]                    # silence, sounds with an optional pause between words, silence
        for i, w in enumerate(ws):
            if i:
                st.append(("sp", 0))
                own.append((-1, -1))
            for j, c in enumerate(sounds(w)):
                for k in range(1 if c == "?" else 3):
                    st.append((c, k))
                    own.append((i, j))
        chains.append((max(0, int((a - 0.12) * fr)), min(len(X), int((b + 0.12) * fr)), st + [("sil", 0)], own + [(-1, -1)], ws))
    names = sorted({s for c in chains for s in c[2]})
    ix, gv, seg = {s: i for i, s in enumerate(names)}, X.var(0), []
    for a, b, st, _, _ in chains:                             # to begin with: spread over the phrase, vowels longer than consonants
        w = np.array([0.0 if s[0] in ("sil", "sp") else 3.4 if s[0] in VOWELS else 2.2 for s in st])
        w = w / w.sum() * max(1, b - a - 48)
        w[[0, -1]] = 24
        seg.append(np.searchsorted(np.cumsum(w) / w.sum() * (b - a), np.arange(b - a) + 0.5).clip(0, len(st) - 1))
    for it in range(rounds):
        lab = np.concatenate([np.array([ix[s] for s in ch[2]])[g] for ch, g in zip(chains, seg)])
        fx = np.vstack([X[ch[0]:ch[1]] for ch in chains])
        mu, va = np.zeros((len(names), X.shape[1])), np.zeros((len(names), X.shape[1]))
        for i, s in enumerate(names):
            z = fx[lab == i]
            if len(z) < 6:                                    # a rare state borrows from its sound's other states
                kin = fx[np.isin(lab, [ix[q] for q in names if q[0] == s[0]])]
                z = np.vstack([z, kin]) if len(kin) else fx[:50]
            mu[i], va[i] = z.mean(0), (z.var(0) * len(z) + gv * 6) / (len(z) + 6)
        va = np.maximum(va, gv * (0.5 if it < 6 else 0.12))
        for q, (a, b, st, _, _) in enumerate(chains):
            idx = np.array([ix[s] for s in st])
            LB = -0.5 * (np.log(va[idx]).sum(1)[None] + ((X[a:b][:, None] - mu[idx][None]) ** 2 / va[idx][None]).sum(2))
            n, m = LB.shape
            skip = np.array([i >= 2 and st[i - 1][0] in ("sp", "?") for i in range(m)])
            sc, back = np.full(m, -1e12), np.zeros((n, m), np.int8)
            sc[0] = LB[0, 0]
            for t in range(1, n):
                ways = np.stack([sc, np.concatenate([[-1e12], sc[:-1]]), np.where(skip, np.concatenate([[-1e12, -1e12], sc[:-2]]), -1e12)])
                back[t] = ways.argmax(0)
                sc = ways.max(0) + LB[t]
            s, g = m - 1, np.zeros(n, int)
            for t in range(n - 1, -1, -1):
                g[t] = s
                s -= int(back[t, s])
            seg[q] = g
    out = []
    for (a, _, _, own, ws), g in zip(chains, seg):
        who = [own[s] for s in g]
        for i, w in enumerate(ws):
            r = []
            for j, c in enumerate(sounds(w)):
                f = [k for k, o in enumerate(who) if o == (i, j)]
                if f:
                    r.append((c, round((a + f[0]) / fr, 3), round((a + f[-1] + 1) / fr, 3)))
            out.append((w, r, i == len(ws) - 1))
    return out


def stress(say):
    """0: the last syllable is strong, 1: the one before it; None for anything else."""
    s = say.split("-")
    up = [i for i, x in enumerate(s) if re.sub(r"[^A-Za-z]", "", x).isupper()]
    return len(s) - 1 - up[-1] if up and len(s) > 1 else None


def measure(y, laid, say):
    db, f0, _, _ = D.track(y)
    db, f0 = np.asarray(db, float), np.asarray(f0, float)
    st = np.where(f0 > 0, 12 * np.log2(np.maximum(f0, 1) / np.median(f0[f0 > 0])), np.nan)
    out = []
    for w, r, end in laid:
        k = bare(w)
        want = stress(say[k]) if k in say else None
        v = [i for i, x in enumerate(r) if x[0] in VOWELS]
        if want not in (0, 1) or len(v) < 2 or k in ("mga", "siya", "niya", "iyon"):
            continue
        i, j = v[-2:]
        between = [x[0] for x in r[i + 1:j] if x[0] != "?"]
        before = [x[0] for x in r[:i] if x[0] != "?"][-1:]
        if not between or before == [r[i][0]]:                # totoo, buong, kaaway: vowels that run together have no border to measure
            continue

        def look(q):
            a, b = r[q][1:]
            if q + 1 < len(r) and r[q + 1][0] in "wy" and (q + 2 >= len(r) or r[q + 2][0] not in VOWELS):
                b = r[q + 1][2]                               # ay, aw, oy count as one vowel
            s = slice(int(a * 100), max(int(a * 100) + 1, int(b * 100 + 0.5)))
            p = st[s][~np.isnan(st[s])]
            return b - a, p.max() if len(p) else np.nan, db[s].max()
        (d1, p1, l1), (d2, p2, l2) = look(i), look(j)
        dp = 0.0 if np.isnan(p1) or np.isnan(p2) else float(np.clip(p1 - p2, -8, 8))
        long, closed = np.log((d1 + 0.02) / (d2 + 0.02)), float(len(between) > 1)
        out.append(dict(word=w, key=k, say=say[k], want=want, t=r[0][1], ms=(round(d1 * 1000), round(d2 * 1000)), pitch=dp, level=l1 - l2, end=end,
                        x=[long, dp / 3, np.clip(l1 - l2, -12, 12) / 5, end, closed, len(r) > j + 1, 1.0, end * dp / 3, end * long, closed * long]))
    return out


def judge(found):
    """Adds how likely each word is lifted where the dictionary says, by logistic regression on all other words."""
    F, y = np.array([t["x"] for t in found], float), np.array([t["want"] for t in found], float)
    for t in found:
        keep, b = np.array([q["key"] != t["key"] for q in found]), np.zeros(F.shape[1])
        for _ in range(40):
            p = 1 / (1 + np.exp(-F[keep] @ b))
            b += np.linalg.solve(F[keep].T @ (F[keep] * (p * (1 - p) + 1e-6)[:, None]) + np.eye(len(b)), F[keep].T @ (y[keep] - p) - b)
        p = 1 / (1 + np.exp(-np.array(t["x"], float) @ b))
        t["ok"] = float(p if t["want"] else 1 - p)
    return found


def sheet(y, laid, picks, out):
    """Spectrogram (0 to 5 kHz), pitch in red and sound borders in blue of single words, given as word@second."""
    from PIL import Image, ImageDraw, ImageFont
    _, f0, _, _ = D.track(y)
    font, cells, W = ImageFont.load_default(18), [], 620
    for q in picks:
        w, t = q.split("@")
        i = min((i for i, x in enumerate(laid) if x[1]), key=lambda i: abs(laid[i][1][0][1] - float(t)) + (0 if bare(laid[i][0]).startswith(bare(w)[:4]) else 9))
        a, b = laid[i][1][0][1] - 0.12, laid[i][1][-1][2] + 0.12
        seg = np.array([y[max(0, int((a + x / W * (b - a)) * SR) - 80):][:160] * np.hanning(160) for x in range(W)])
        P = 20 * np.log10(np.abs(np.fft.rfft(seg, 1024))[:, :320] + 1e-6)
        img = Image.fromarray((255 - np.clip((P - P.max() + 55) / 55, 0, 1).T[::-1] * 255).astype(np.uint8)).resize((W, 260)).convert("RGB")
        c = Image.new("RGB", (W, 330), "white")
        c.paste(img, (0, 26))
        d, at = ImageDraw.Draw(c), lambda s: (s - a) / (b - a) * W  # noqa: E731
        d.text((4, 3), f"{laid[i][0]}  {laid[i][1][0][1]:.2f} s", fill=(200, 0, 0), font=font)
        for k in range(max(0, i - 1), min(len(laid), i + 2)):
            for s, p, _ in laid[k][1]:
                if a < p < b:
                    d.line((at(p), 26, at(p), 300), fill=(0, 120, 255) if k == i else (170, 170, 170))
                    d.text((at(p) + 3, 302), s, fill=(0, 0, 0) if k == i else (150, 150, 150), font=font)
        for k in range(max(0, int(a * 100)), min(len(f0), int(b * 100))):
            if f0[k] > 0:
                x, yy = at(k / 100), 286 - (f0[k] - 60) * 1.3
                d.ellipse((x - 3, yy - 3, x + 3, yy + 3), fill=(230, 0, 0))
        cells.append(c)
    S = Image.new("RGB", (3 * 630, -(-len(cells) // 3) * 336), (90, 90, 90))
    for i, c in enumerate(cells):
        S.paste(c, (i % 3 * 630 + 5, i // 3 * 336 + 3))
    S.save(out)


def main():
    take, text = sys.argv[1], open(sys.argv[2], encoding="utf-8").read()
    say = {c[0]: c[2] for c in (line.strip().split("|") for line in open(os.path.join(HERE, "say_it.txt"), encoding="utf-8") if not line.startswith("#")) if len(c) == 4}
    y = D.load(take)
    laid = align(y, text)
    if "--sheet" in sys.argv:
        k = sys.argv.index("--sheet")
        sheet(y, laid, sys.argv[k + 2:], sys.argv[k + 1])
        return
    found = judge(measure(y, laid, say))
    ok = np.array([t["ok"] for t in found])
    print(f"{len(found)} words measured: {np.mean(ok > 0.5):.0%} lifted where the dictionary puts the stress, {np.mean(ok < 0.25):.0%} clearly not")
    for t in sorted(found, key=lambda t: t["ok"]):
        if t["ok"] < 0.6:
            print(f"  {t['t']:7.2f} s  {t['word']:16s} {t['say']:22s} {t['ok']:.2f}   last two vowels {t['ms'][0]:3d} / {t['ms'][1]:3d} ms, pitch {t['pitch']:+.1f} semitones, level {t['level']:+.1f} dB{', phrase end' if t['end'] else ''}")


if __name__ == "__main__":
    main()
