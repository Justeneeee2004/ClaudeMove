"""Measures the film's sound. Claude cannot hear: these are numbers, and a person still has to listen.

  uv run --offline --with numpy python check_sound.py [FILM.mp4]

The four stems of make_audio.py: 1. how far the voice stands above music, background and effects together, for every subtitle and every
shot, in the band of speech (300 to 4000 Hz) and over the whole band as the ear weighs it (K-weighting), at least 8 dB; 2. the
silences: how loud everything but the voice is there; 3. for each thing that must be heard, whether its effect stands out of everything
else there (the best third-octave band from 250 Hz up, against voice, music and background) and, for the short ones, whether it starts on its frame;
4. sudden steps in a stem (clicks that nobody asked for). With a film: its loudness (-14 LUFS), its true peak (below -1 dBTP), and
whether its sound is the stems', at the right moment. About 10 seconds.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import wave

import numpy as np

import timing as T
from make_audio import A_, ILAW_12, ILAW_23, TAMA, TANG_18, Z_, kweight, w
from soundkit import SR, band

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "..", "assets", "audio")
FFMPEG = shutil.which("ffmpeg") or os.path.expanduser("~/.local/bin/ffmpeg")
at = lambda f: (f - 1) / T.FPS  # noqa: E731


def load(name):
    with wave.open(os.path.join(AUDIO, name + ".wav")) as fh:
        raw = np.frombuffer(fh.readframes(fh.getnframes()), np.uint8).reshape(-1, 3)
        ch = fh.getnchannels()
    x = raw[:, 0].astype(np.int32) | raw[:, 1].astype(np.int32) << 8 | raw[:, 2].astype(np.int32) << 16
    return np.where(x >= 1 << 23, x - (1 << 24), x).reshape(-1, ch) / 8388608.0


db = lambda x: 20 * math.log10(max(1e-7, float(np.sqrt(np.mean(np.square(x))))))  # noqa: E731
cut = lambda x, p, q: x[int(p * SR):int(q * SR)]  # noqa: E731
stereo = {k: load(k) for k in ("voice", "music", "ambience", "sfx")}
n = min(len(x) for x in stereo.values())
v, mu, am, fx = (stereo[k][:n].mean(1) for k in ("voice", "music", "ambience", "sfx"))

if len(sys.argv) > 1:
    err = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", sys.argv[1], "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(err[err.rindex("{"):err.rindex("}") + 1])
    ok = abs(float(m["input_i"]) + 14) <= 0.5 and float(m["input_tp"]) < -1
    print(f"film: {m['input_i']} LUFS, true peak {m['input_tp']} dBTP, range {m['input_lra']} LU: {'ok' if ok else 'NOT AT ITS LEVEL'}")
    pcm = subprocess.run([FFMPEG, "-v", "error", "-i", sys.argv[1], "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    film = np.frombuffer(pcm, np.float32).astype(float)
    mine, worst = v + mu + am + fx, (1.0, 0)
    for s in range(2, int(n / SR) - 3, 7):                                        # one second in seven: is it the same sound, and how far off
        a, b = cut(mine, s, s + 1), cut(film, s, s + 1)
        if len(b) < len(a) or db(a) < -55:
            continue
        size = 1 << 17
        c = np.fft.irfft(np.fft.rfft(b, size) * np.conj(np.fft.rfft(a, size)), size)
        k = int(np.argmax(c))
        k = k - size if k > size // 2 else k
        r = float(c.max() / math.sqrt(np.sum(a * a) * np.sum(b * b)))
        worst = max(worst, (abs(k) / SR * 1000, s)) if worst[1] else (abs(k) / SR * 1000, s)
        if r < 0.9 or abs(k) / SR > 0.012:
            print(f"  at {s} s the film's sound is not the stems' (likeness {r:.2f}, {k / SR * 1000:+.1f} ms)")
    print(f"film's sound against the stems: at most {worst[0]:.1f} ms apart")

for title, one in (("300 to 4000 Hz", lambda x: band(x, lo=300, hi=4000)), ("the whole band, K-weighted", kweight)):
    vb, rest = one(v), one(mu + am + fx)
    caps, low = [], []
    for i, j, a, b, words in T.chunks():
        caps.append((db(np.concatenate([cut(vb, p, q) for _, p, q in words])) - db(np.concatenate([cut(rest, p, q) for _, p, q in words])), f"{i + 1}.{j + 1} at {a:.1f} s"))
    for name, _, a, b in T.shots():
        said = [(p, q) for i, j, s, e, ws in T.chunks() for _, p, q in ws if a <= T.frame(p) <= b]
        if said:
            low.append((db(np.concatenate([cut(vb, p, q) for p, q in said])) - db(np.concatenate([cut(rest, p, q) for p, q in said])), name))
    caps.sort()
    low.sort()
    print(f"voice above all the rest, {title}: least shot {', '.join(f'{s} {d:.1f}' for d, s in low[:4])} dB; least subtitle {', '.join(f'{s}: {d:.1f} dB' for d, s in caps[:3])}; "
          f"middle {caps[len(caps) // 2][0]:.1f} dB: {'ok' if min(low[0][0], caps[0][0]) >= 8 else 'BELOW 8 dB'}")

every = mu + am + fx
quiet = (("his eye, all but the slipper", A_("20b") + 1.20, A_("21") - .04, mu + am), ("after 'lumingon'", 100.40, A_("29") - .03, every), ("after 'anak'", w(34, 6, 1) + .16, 118.90, every))
print("silences (dBFS): " + "; ".join(f"{q}, {a:.1f} to {b:.1f} s: {db(cut(x, a, b)):.0f}" for q, a, b, x in quiet))

# (what, film second): the effects that somebody must hear, each on the frame of its picture; in capitals the sharp ones, which must start on it
marks = [("slow turn S01", .08), ("everything S01", 2.60), ("fence S02", 4.6), ("breath S02", w(2, 5) + .5), ("branch S03", A_("03") + .4), ("POP S03", Z_("03") - .20), ("LADLE one S04", A_("04") + .16), ("LADLE two S04", A_("04") + .52), ("LADLE three S04", A_("04") + .88), ("they run S04", w(4, 4) + .02),
         ("FINGER S04", w(4, 6) - .06), ("leaf S05", A_("05") + 1.1), ("BITE S05", w(5, 2) + .10), ("WET SHEET S06", A_("06") + .17), ("echo S06", w(6, 2, 1) + .45), ("he sings S07", A_("07") + .60), ("LEAVES S07", w(7, 3, 1) + .34), ("rope S08", A_("08") + .4), ("snore S08", w(8, 5) + .3),
         ("slow turn S09", w(9, 3)), ("TOK S09", w(9, 5, 1) + .24), ("rolling S09", w(9, 5, 1) + .7), ("he sings S10", A_("10") + 1.1), ("crackle S11", w(11, 2, 1) + .15), ("water S12", 37.40), ("CLACK S12", 37.53), ("LAMP one S12", ILAW_12[0][1]), ("LAMP three S12", ILAW_12[2][1]), ("LAMP last S12", ILAW_12[6][1]),
         ("EYES S13", 41.20), ("giggles S13", 42.5), ("cheer S14", w(14, 3, 1) + .4), ("rooster S15", A_("15") + .4), ("DOOR one S15", A_("15") + .82), ("DOOR three S15", w(15, 4) + .22), ("TIN S16", A_("16") + .36 + 1.06 + .54), ("WOOD S16", A_("16") + .36 + 2.12 + .52), ("DOG'S HEAD S16b", 54.63), ("BARK S16b", 55.65),
         ("STEP S17", A_("17") + .55), ("flags S17", 57.6), ("whup S18", 60.75), ("TANG S18", TANG_18), ("gasp S18", TANG_18 + .45), ("CAN one S19", A_("19") + .34), ("CAN two S19", A_("19") + .90), ("laugh S19", w(19, 3, 1) + .3), ("whup S20b", 72.8), ("TANG S21", TAMA["21"]), ("the fall S22", A_("22") + 1.2), ("TOK S22", TAMA["22"]),
         ("crackle S23", 79.6), ("CLACK S23b", TAMA["23b"]), ("GOOSE S24b", TAMA["24b"] - .17), ("TANG S24b", TAMA["24b"]), ("TANG S24c", TAMA["24c"]), ("TANG S24d", TAMA["24d"]), ("RUN S24e", TAMA["24e"]), ("cloth S26", 90.70), ("WET SHEET S27", A_("27") + .17), ("breath S27", 96.6), ("his laugh S28", A_("28") + .5), ("her breath S28", w(28, 2, 1) + .8),
         ("engine S29", A_("29") + 1.0), ("wheels S29b", A_("29b") + .6), ("whup S31", 108.8), ("POK S31", w(31, 3) - .04), ("ROAD S31", 109.86), ("leaf S33", A_("33") + 1.08), ("rope S33b", A_("33b") + .5), ("STEP S33c", 115.40), ("slipper S34b", 119.2), ("FOOT S34b", 119.97),
         ("hand on the wall S35", A_("35") + .4), ("CHALK one S35", A_("35") + .96), ("CHALK three S35", A_("35") + 1.82), ("CHALK the last S35b", w(35, 7) - .02), ("slipper off S36", Z_("36") - 1.1), ("last whup S36", Z_("36") - .15)]
at = lambda t: t  # noqa: E731
other = v + mu + am
size = 1 << 13
win = np.hanning(size)
hz = np.fft.rfftfreq(size, 1 / SR)
edges = 250 * 2 ** (np.arange(0, 18) / 3)                                         # what a phone's speaker can give back
dull = []
for what, f in marks:
    best = -99.0
    for shift in (-0.03, 0.03, 0.09, 0.15):                                       # it may ring on past the word that covers it
        i = max(0, int((at(f) + shift) * SR))
        a, b = (np.abs(np.fft.rfft(np.pad(x[i:i + size], (0, max(0, size - len(x[i:i + size])))) * win)) ** 2 for x in (fx, other))
        for lo, hi in zip(edges[:-1], edges[1:]):
            k = (hz >= lo) & (hz < hi)
            if a[k].sum() > 1e-6 * size:                                          # loud enough to count at all
                best = max(best, 10 * math.log10(a[k].sum() / max(1e-12, b[k].sum())))
    if best < 3:
        dull.append(f"{what} {at(f):.2f} s ({best:.0f} dB)")
hop, late = 48, []
sharp = [m for m in marks if m[0].split(" S")[0].isupper() or m[0].split()[0].isupper()]
for what, f in sharp:
    i0 = max(0, int((at(f) - 0.09) * SR))
    x = np.abs(fx[i0:int((at(f) + 0.13) * SR)])
    e = np.array([x[k:k + 4 * hop].max() for k in range(0, len(x) - 4 * hop, hop)])
    k = int(np.argmax(e[6:] - e[:-6])) + 9
    late.append(((i0 + k * hop) / SR - at(f), what, f))
off = [f"{s} {f:.2f} s {d * 1000:+.0f} ms" for d, s, f in late if abs(d) > 0.034]
print(f"effects that must be heard: {len(marks)} looked at, {len(marks) - len(dull)} stand out by 3 dB or more in some band; the others: {', '.join(dull) or 'none'}")
print(f"effects on their frame: {len(sharp)} looked at, {len(sharp) - len(off)} within one frame; the others: {', '.join(off) or 'none'}")
for name in stereo:
    x = stereo[name][:n]
    d = np.abs(np.diff(x, axis=0)).max(1)
    k = np.where(d / (np.convolve(d, np.ones(480) / 480, "same") + 2e-4) > 26)[0]
    where = sorted({float(round(i / SR, 2)) for i in k})
    print(f"  {name}: peak {20 * math.log10(np.abs(x).max()):.1f} dBFS, sudden steps at {where[:14] if where else 'no place'}")
