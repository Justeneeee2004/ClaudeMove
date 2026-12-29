"""Lays Ramon's take of "Ang Tsinelas ni Nanay" on the film's clock: longer pauses between the lines and the script's silences, without a
new take. Copied from the earlier DailyFacts films.

  uv run --offline --with numpy python voice/lay_voice.py

This script
1. finds every word of the script in the take's alignment (the delivery tags are skipped; 'Nay and sino'ng were sent
   spelled as the voice should say them) and moves a word that the alignment starts inside a silence to the speech onset;
2. cuts the take in the middle of the silence between two lines (and inside a line where INNER asks for a beat), never in speech;
3. sets the speed of each line (RATE, RATES), with FFmpeg's atempo;
4. lengthens the pause after each line to at least GAP or AFTER (room for what is only seen: the word SABLAY, the falling can, the silence
   after the twist, the slipper on her foot), never shortens one;
5. evens the level of the lines out (each moves most of the way to the middle loudness) and holds the peaks with a gentle compressor;
6. writes assets/audio/vo/narration_film.wav (48 kHz, already on the film's clock) and blend/timing.json: the time of every subtitle word,
   of every sound for the lips (the take's own letters, squeezed into each word's measured time) and the level of the voice at every frame.
"""
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PROJECT, "blend"))
import timing as T  # noqa: E402

VO = os.path.join(PROJECT, "assets", "audio", "vo")
TAKE = os.path.join(VO, "ramon_v4", "take.mp3")
OUT = os.path.join(VO, "narration_film.wav")
SR = 48000
SPOKEN = {"“'Nay,": "“Nay,", "'Nay?”": "Nay?”", "sino'ng": "sinong"}      # what the voice was sent; the subtitles keep the script's spelling
VOICE_START = 0.15                              # the first word starts here: the hook speaks from the first frame
RATE = 1.0
RATES = {0: 0.985, 19: 0.96, 24: 0.96, 25: 0.95, 26: 0.96, 27: 0.95, 28: 0.97, 30: 0.97, 31: 0.95, 32: 0.96, 33: 0.95, 34: 0.96, 35: 0.95}     # slower from the twist on
GAP = dict(sentence=0.55, part=0.95, hook=1.25)  # the least pause after a line, seconds of film
AFTER = {0: 1.25, 1: .70, 4: .55, 5: .55, 6: 1.00, 7: .45, 8: 1.05, 9: .45, 10: .55, 11: .60, 12: .95, 13: 1.05, 14: .75, 15: .60, 16: .75, 17: 1.05, 18: .55, 19: 2.55, 20: .60, 21: .60, 22: .75, 23: 1.00,
         24: .55, 25: .95, 26: .90, 27: 2.30, 28: .75, 29: .50, 30: .55, 31: 1.00, 32: .60, 33: 4.00, 34: .90}
# {(line index, word, its nth time in the line): the pause before it}
INNER = {(1, "ni", 0): .40, (6, "sablay", 0): .80, (8, "sablay", 0): .70, (13, "buboy", 0): .42, (15, "sampung", 0): .40, (16, "hinubad", 0): .55, (17, "lipad", 0): 1.05, (18, "e", 0): .40, (22, "kaya", 0): .50,
         (23, "isandaang", 1): 1.90, (26, "takot", 0): .60, (32, "walang", 1): .45, (32, "si", 0): .50, (34, "isa", 0): .75}
WIN, HOP = 1200, 480                            # 25 ms window, 10 ms hop
BELOW_P95 = 35.0
SNAP_LEAD = 0.02
EVEN, MOST = 0.7, 4.0                           # how much of a line's distance from the middle loudness is taken away, at most dB
SQUEEZE = "acompressor=threshold=-22dB:ratio=2.6:attack=4:release=90:knee=6:detection=rms"
K_WEIGHT = "highpass=f=60:p=2:t=q:w=0.5,treble=g=4:f=1500:t=q:w=0.707"
FFMPEG = shutil.which("ffmpeg") or os.path.expanduser("~/.local/bin/ffmpeg")


def decode(path, *more):
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), *more, "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def stretch(x, rate):
    r = subprocess.run([FFMPEG, "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={rate:.4f}", "-f", "f32le", "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).copy()


def speech_mask(x):
    env = np.sqrt(np.convolve(x.astype(np.float64) ** 2, np.ones(WIN) / WIN, "same"))[::HOP]
    db = 20 * np.log10(env + 1e-9)
    return db > np.percentile(db, 95) - BELOW_P95, db


def loudness(k):
    f = np.array([np.mean(k[i:i + 4800] ** 2) for i in range(0, max(1, len(k) - 4800), 2400)])
    return 10 * np.log10(f[f > f.max() * 0.03].mean())


def words_of_take(mask):
    """[[line, chunk, index, word, start, end]] in the take's seconds, the starts moved to the voice where the alignment is early."""
    al = json.load(open(os.path.splitext(TAKE)[0] + ".alignment.json", encoding="utf-8"))["alignment"]
    chars, t0, t1 = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    text = "".join(chars)
    fps = SR / HOP
    at, out = 0, []
    for i, (caps, _) in enumerate(T.LINES):
        for j, chunk in enumerate(caps):
            for k, w in enumerate(chunk.split()):
                s = SPOKEN.get(w, w)
                p = text.index(s, at)
                between = re.sub(r"\[[^\]]*\]", "", text[at:p])
                if between.strip():
                    raise SystemExit(f"the take's text differs before {s!r}: {text[at:p]!r}")
                letters = [q for q in range(p, p + len(s)) if text[q].isalnum()]
                a, b = t0[letters[0]], t1[letters[-1]]
                f0, f1 = int(a * fps), min(len(mask) - 1, int(b * fps) + 1)
                if not mask[f0] and mask[f0:f1 + 1].any():           # the alignment starts this word inside a silence
                    a = (f0 + int(np.argmax(mask[f0:f1 + 1]))) / fps - SNAP_LEAD
                on = np.nonzero(mask[int(a * fps):f1 + 1])[0]
                if len(on):                                          # nor does a word end long after its sound
                    b = min(b, (int(a * fps) + on[-1]) / fps + 0.04)
                b = max(b, a + 0.05); out.append([i, j, k, w, a, b, letters_of(text, t0, t1, p, p + len(s), a, b)])
                at = p + len(s)
    return out


def letters_of(text, t0, t1, p, q, a, b):
    """The sounds of a word (letters p to q of the take) as [(sound, start, end)], stretched from the alignment's times to the measured a and b."""
    out, i = [], p
    while i < q:
        c = text[i].lower(); n = 2 if text[i:i + 2].lower() == "ng" else 1
        if c.isalpha(): out.append([{"c": "k", "f": "p", "v": "b", "x": "s", "z": "s"}.get(c, c) if n == 1 else "N", t0[i], t1[i + n - 1]])
        i += n
    u, v = out[0][1], out[-1][2]
    return [(c, a + (x - u) / max(v - u, 1e-6) * (b - a), a + (y - u) / max(v - u, 1e-6) * (b - a)) for c, x, y in out]


def cut_between(mask, db, a, b):
    """The middle of the longest silence between seconds a and b (or the quietest moment, if there is no silence)."""
    fps = SR / HOP
    i0, i1 = int(a * fps), int(b * fps) + 1
    seg = ~mask[i0:i1]
    best, run, start = None, 0, None
    for n, s in enumerate(list(seg) + [False]):
        if s:
            start = n if start is None else start
        elif start is not None:
            if best is None or n - start > best[1] - best[0]:
                best = (start, n)
            start = None
    if best is None or best[1] - best[0] < 3:
        return (i0 + int(np.argmin(db[i0:i1]))) / fps, False
    return (i0 + (best[0] + best[1]) / 2) / fps, True


def main():
    T.check_text()
    y = decode(TAKE)
    k_y = decode(TAKE, "-af", K_WEIGHT)
    mask, db = speech_mask(y)
    words = words_of_take(mask)
    n = len(T.LINES)
    first = {i: next(w for w in words if w[0] == i) for i in range(n)}
    last = {i: [w for w in words if w[0] == i][-1] for i in range(n)}
    # the pieces of the take: one per line, more where INNER asks for a beat
    bounds = [(i, first[i][4], last[i][5]) for i in range(n)]
    pieces, used = [], set()          # [line, source start, source end, first word, last word, pause wanted after it]
    cuts = [max(0.0, first[0][4] - 0.30)]
    for i in range(n - 1):
        c, clean = cut_between(mask, db, last[i][5], first[i + 1][4])
        if not clean:
            print(f"   no silence between lines {i + 1} and {i + 2}: cut at the quietest point, {c:.2f} s")
        cuts.append(c)
    cuts.append(min(len(y) / SR, last[n - 1][5] + 0.60))
    for i in range(n):
        ws = [w for w in words if w[0] == i]
        seen = {}
        beats = []
        for q, w in enumerate(ws):
            bw = T.bare(w[3])
            nth = seen[bw] = seen.get(bw, -1) + 1
            if (i, bw, nth) in INNER:
                beats.append((q, INNER[(i, bw, nth)]))
        used.update((i, T.bare(ws[q][3])) for q, _ in beats)
        a_, q0 = cuts[i], 0
        for q, extra in beats:
            c, clean = cut_between(mask, db, ws[q - 1][5], ws[q][4])
            if not clean:
                print(f"   no silence before {ws[q][3]!r} in line {i + 1}: cut at the quietest point, {c:.2f} s")
            pieces.append(dict(line=i, a=a_, b=c, words=ws[q0:q], pause=extra, inner=True))
            a_, q0 = c, q
        pieces.append(dict(line=i, a=a_, b=cuts[i + 1], words=ws[q0:], pause=None))
    missing = {k[:2] for k in INNER} - used
    if missing:
        raise SystemExit(f"beats asked for before words that are not there: {missing}")
    for p in pieces:
        if p["pause"] is None:
            i = p["line"]
            p["pause"] = AFTER.get(i, GAP["hook"] if i == 0 else GAP["part"] if i in T.PART_ENDS else GAP["sentence"])
        p["rate"] = RATES.get(p["line"], RATE)
    # where each piece goes: its first word at VOICE_START, then each pause at least as long as asked
    loud = np.array([loudness(k_y[int(p["a"] * SR):int(p["b"] * SR)]) for p in pieces])
    gain = np.clip(EVEN * (np.median(loud) - loud), -MOST, MOST)
    out, pos, laid = [], None, []
    for q, p in enumerate(pieces):
        z = stretch(y[int(p["a"] * SR):int(p["b"] * SR)], p["rate"]) * 10 ** (gain[q] / 20)
        f = int(0.010 * SR)
        z[:f] *= np.linspace(0, 1, f)
        z[-f:] *= np.linspace(1, 0, f)
        lead = (p["words"][0][4] - p["a"]) / p["rate"]             # from the piece's start to its first word, in film seconds
        if pos is None:
            start = VOICE_START - lead
            if start < 0:
                z, lead, start = z[int(-start * SR):], lead + start, 0.0
        else:
            prev = pieces[q - 1]
            natural = (prev["b"] - prev["words"][-1][5]) / prev["rate"] + lead
            start = pos + max(0.0, prev["pause"] - natural)
        laid.append((start, z))
        p["start"] = start
        p["map"] = lambda t, p=p: p["start"] + (t - p["a"]) / p["rate"]
        pos = start + len(z) / SR
    voice_end = pieces[-1]["map"](pieces[-1]["words"][-1][5])
    film = np.zeros(int((voice_end + T.TAIL + 1.0) * SR), np.float32)
    for start, z in laid:
        s = int(round(start * SR))
        film[s:s + len(z)] += z[:len(film) - s]
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", SQUEEZE, "-c:a", "pcm_s24le", OUT],
                   input=film.tobytes(), check=True)
    new = {}
    for p in pieces:
        for i, j, k, w, s, e, _ in p["words"]:
            new.setdefault((i, j), []).append([w, round(float(p["map"](s)), 3), round(float(p["map"](e)), 3)])
    chunks = [[i, j, ws[0][1], ws[-1][2], ws] for (i, j), ws in sorted(new.items())]
    table = dict(source=os.path.relpath(TAKE, os.path.join(PROJECT, "blend")), voice_start=VOICE_START, rate=RATE, rates=RATES, gap=GAP, after=AFTER,
                 voice_end=round(float(voice_end), 3), segments=[[0.0, 9999.0, 0.0]], chunks=chunks)
    lay = np.interp                                # the lips: every letter of the take, squeezed into its word's measured time
    table["sounds"], n_ = [], 0
    for p in pieces:
        for w in p["words"]:
            for c, u, v in w[6]:
                table["sounds"].append([c, round(float(p["map"](u)), 3), round(float(p["map"](v)), 3), n_, w[0]])
            n_ += 1
    lv = 20 * np.log10(np.array([np.sqrt(np.mean(film[max(0, int(f / 30 * SR) - 1600):int(f / 30 * SR) + 1600].astype(float) ** 2) + 1e-12) for f in range(int(len(film) / SR * 30))])); top = np.percentile(lv[lv > lv.max() - 30], 92); table["loud"] = [round(float(v), 3) for v in np.clip(1 + (lv - top) / 24, 0, 1.25)]
    with open(T.MEASURED, "w", encoding="utf-8") as fh:
        json.dump(table, fh, ensure_ascii=False)
    T._cache.clear(); del lay
    # report
    sh = T.shots()
    lens = [(b - a + 1) / T.FPS for _, _, a, b in sh]
    print(f"{len(pieces)} pieces, speed {min(p['rate'] for p in pieces)} to {max(p['rate'] for p in pieces)}; level gains {gain.min():+.1f} to {gain.max():+.1f} dB")
    print(f"voice {VOICE_START:.2f} to {voice_end:.2f} s; film {T.length()} frames = {T.length() / T.FPS:.2f} s ({int(T.length() / T.FPS // 60)}:{T.length() / T.FPS % 60:05.2f})")
    print(f"hook (shot 1) {lens[0]:.2f} s; closing shot {lens[-1]:.2f} s; shots {min(lens):.2f} to {max(lens):.2f} s, mean {np.mean(lens):.2f}")
    print("shots outside 2 to 7 s:", [(sh[q][0], round(v, 2)) for q, v in enumerate(lens) if not 2.0 <= v <= 7.0])
    gaps = [pieces[q + 1]["map"](pieces[q + 1]["words"][0][4]) - pieces[q]["map"](pieces[q]["words"][-1][5]) for q in range(len(pieces) - 1)]
    print(f"pauses after pieces: median {np.median(gaps):.2f} s, least {min(gaps):.2f}, most {max(gaps):.2f}")


if __name__ == "__main__":
    main()
