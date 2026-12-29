"""Delivery profile of a narration whose text is known: pace, pauses by punctuation, pitch, sentence endings, breath and level.

  uv run --offline --with numpy python voice/delivery.py jobs.json OUT.json

jobs.json is a list of {"name", "audio", "text" (a file, or the words themselves), "from", "to" (seconds, optional)}. The text is split at
its punctuation, and the phrases are laid on the speech between the pauses of the audio (dynamic programming on syllable counts), so the
same method serves every engine and voice. It measures; it does not judge an accent. Nothing leaves the machine.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np

SR, HOP = 16000, 160
PAUSE = 0.12                                    # seconds: a gap this long counts as a pause


def load(path, a=None, b=None):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32).astype(np.float64)
    return y[int((a or 0) * SR):int(b * SR) if b else None]


def syllables(text):
    n = 0
    for w in re.findall(r"[A-Za-zÀ-ÿ'’]+", text.replace("-", " ")):
        w = w.lower()
        n += {"mga": 2, "ng": 1, "naia": 3, "size": 1, "box": 1, "shoes": 1, "nineteen": 2, "forty": 2, "two": 1, "freeze": 1, "screen": 1, "nurse": 1, "nursing": 2, "day": 1,
              "rubber": 2, "lotion": 2, "video": 3, "call": 1, "abroad": 2, "imported": 3}.get(w) or max(1, len(re.findall(r"[aeiouy](?![aeiou]?$)|[aeiou]", w)))
    return n


def phrases(text):
    text = re.sub(r"\[[^\]]*\]", " ", text)
    out = []
    for para in re.split(r"\n\s*\n", text.strip()):
        parts = [p.strip() for p in re.findall(r"[^,.;:?!…]+[,.;:?!…]*[\"”]?", para.replace("\n", " ")) if re.search(r"\w", p)]
        for k, p in enumerate(parts):
            t = p.rstrip("\"” ")
            kind = "stop" if t[-1:] in ".?!…" else "comma"
            out.append([p, syllables(p), "para" if k == len(parts) - 1 else kind, t[-1:] == "?"])
    return out


def track(y):
    """Per 10 ms: level (dB), pitch (Hz or 0), harmonicity (0 to 1), share of energy above 2 kHz."""
    W = 640
    n = 1 + (len(y) - W) // HOP
    idx = np.arange(W)[None] + HOP * np.arange(n)[:, None]
    F = y[idx]
    F = F - F.mean(axis=1, keepdims=True)
    db = 10 * np.log10((F ** 2).mean(axis=1) + 1e-10)
    S = np.abs(np.fft.rfft(F * np.hanning(W), 2048)) ** 2
    ac = np.fft.irfft(S)[:, :W]
    win = np.fft.irfft(np.abs(np.fft.rfft(np.hanning(W), 2048)) ** 2)[:W]
    ac = ac / (ac[:, :1] + 1e-12) / (win / win[0] + 1e-3)
    lo, hi = SR // 400, SR // 65
    seg = ac[:, lo:hi]
    top = seg.max(axis=1)
    f0 = path(seg, lo)
    fr = np.fft.rfftfreq(2048, 1 / SR)
    high = S[:, fr > 2000].sum(axis=1) / (S.sum(axis=1) + 1e-12)
    return db, f0, np.clip(top, 0, 1), high


def path(seg, lo, keep=6):
    """Pitch by the cheapest path through each frame's best periods: a strong period is cheap, a jump in pitch or in and out of voicing costs.
    So one frame cannot jump an octave on its own."""
    n = len(seg)
    up = np.zeros_like(seg, bool)
    up[:, 1:-1] = (seg[:, 1:-1] >= seg[:, :-2]) & (seg[:, 1:-1] > seg[:, 2:])
    s = np.where(up, seg, -1.0)
    lag = np.arange(seg.shape[1]) + lo
    s = np.where(up, s - 0.02 * np.log2(lag / lo), -1.0)       # of two equal periods the shorter one is the true one
    k = np.argsort(-s, axis=1)[:, :keep]
    val = np.take_along_axis(s, k, axis=1)
    lg = np.log2(SR / (k + lo))
    cost = np.concatenate([np.where(val > 0.3, 1 - val, 9.0), np.full((n, 1), 0.52)], axis=1)       # the last state is "no voice"
    lg = np.concatenate([lg, np.zeros((n, 1))], axis=1)
    D, B = cost[0].copy(), np.zeros((n, keep + 1), int)
    for i in range(1, n):
        jump = 0.9 * np.abs(lg[i][None] - lg[i - 1][:, None])
        jump[:, -1] = 0.12
        jump[-1, :] = 0.12
        jump[-1, -1] = 0.0
        tot = D[:, None] + jump
        B[i] = tot.argmin(axis=0)
        D = tot.min(axis=0) + cost[i]
    j, f0 = int(D.argmin()), np.zeros(n)
    for i in range(n - 1, -1, -1):
        if j < keep:
            f0[i] = 2 ** lg[i, j]
        j = B[i, j]
    return f0


def lay(ph, runs, gaps, rate):
    """Which gap follows which phrase. cost: how far each stretch is from its syllables at the voice's own rate, plus gaps left unused and stops without a gap."""
    n, m = len(ph), len(runs)
    INF = 1e18
    best = np.full((n + 1, m + 1), INF)
    back = {}
    best[0, 0] = 0
    miss = {"comma": 0.10, "stop": 0.9, "para": 3.0}
    for i in range(n):
        for j in range(m):
            if best[i, j] >= INF:
                continue
            for i2 in range(i + 1, min(n, i + 5) + 1):
                syl = sum(p[1] for p in ph[i:i2])
                c0 = sum(miss[p[2]] for p in ph[i:i2 - 1])
                for j2 in range(j + 1, min(m, j + 5) + 1):
                    talk = sum(b - a for a, b in runs[j:j2])
                    c = best[i, j] + c0 + 6 * np.log(talk * rate / syl) ** 2 + sum(0.35 + 2.5 * g for g in gaps[j:j2 - 1])
                    if c < best[i2, j2]:
                        best[i2, j2] = c
                        back[(i2, j2)] = (i, j)
    i, j, cuts = n, m, []
    while i or j:
        pi, pj = back[(i, j)]
        cuts.append((pi, i, pj, j))
        i, j = pi, pj
    return cuts[::-1], best[n, m]


def profile(y, text):
    db, f0, harm, high = track(y)
    ref = np.percentile(db, 95)
    floor = np.percentile(db, 2)
    loud = db > max(ref - 30, floor + 7)       # a take with room noise needs a higher threshold for its pauses
    on = np.nonzero(loud)[0]
    a, b = on[0], on[-1]
    runs, gaps, i = [], [], a
    while i <= b:
        j = i
        while j <= b and loud[j]:
            j += 1
        e = j
        while j <= b and not loud[j]:
            j += 1
        if runs and (i - last_e) * HOP / SR < PAUSE:
            runs[-1][1] = e * HOP / SR
        else:
            if runs:
                gaps.append((i - last_e) * HOP / SR)
            runs.append([i * HOP / SR, e * HOP / SR])
        last_e, i = e, j
    ph = phrases(text)
    total = sum(p[1] for p in ph)
    rate = total / sum(e - s for s, e in runs)
    cuts, cost = lay(ph, runs, gaps, rate)
    v = f0[(f0 > 0) & (db > ref - 25)]
    med = float(np.median(v))
    st = np.where(f0 > 0, 12 * np.log2(np.maximum(f0, 1) / med), np.nan)
    st[(np.abs(st) > 14) | (db < ref - 28)] = np.nan
    pauses = {"comma": [], "stop": [], "para": []}
    ends, tops, lev, rates, inner, rows, falls = [], [], [], [], 0, [], []
    for i0, i1, j0, j1 in cuts:
        s, e = runs[j0][0], runs[j1 - 1][1]
        talk = sum(q - p for p, q in runs[j0:j1])
        gap = gaps[j1 - 1] if j1 - 1 < len(gaps) else None
        kind = ph[i1 - 1][2]
        if gap is not None:
            pauses[kind].append(gap)
        inner += (j1 - j0 - 1)
        for p in ph[i0:i1 - 1]:
            pauses[p[2]].append(0.0)
        A, B = int(s * SR / HOP), int(e * SR / HOP)
        x = st[A:B]
        ok = np.nonzero(~np.isnan(x))[0]
        if len(ok) > 12:
            tail = x[ok[-12:]]
            body = x[ok[: max(12, int(len(ok) * 0.7))]]
            ends.append(float(np.median(tail)))
            tops.append(float(np.percentile(body, 90)))
            falls.append(float(np.median(body) - np.median(tail)))
        lev.append(float(10 * np.log10(np.mean(10 ** (db[A:B] / 10)))))
        rates.append(sum(p[1] for p in ph[i0:i1]) / talk)
        rows.append([round(s, 2), round(e, 2), round(gap, 2) if gap is not None else None, kind, " ".join(p[0] for p in ph[i0:i1])])
    # breath: in the pauses, sound above the floor that has no pitch and lies mostly high
    breath = 0
    for (s, e), (s2, _) in zip(runs[:-1], runs[1:]):
        A, B = int(e * SR / HOP) + 3, int(s2 * SR / HOP) - 2
        z = db[A:B]
        if len(z) > 8 and ((z > max(floor + 10, ref - 58)) & (harm[A:B] < 0.45)).sum() >= 8:
            breath += 1
    span = runs[-1][1] - runs[0][0]
    words = len(re.findall(r"[\w'’-]+", re.sub(r"\[[^\]]*\]", " ", text)))
    q = lambda x, p: round(float(np.percentile(x, p)), 2) if len(x) else None  # noqa: E731
    voiced = (f0 > 0) & (db > ref - 25)
    return dict(seconds=round(span, 1), words_per_min=round(words / span * 60), syllables_per_s=round(total / sum(e - s for s, e in runs), 2),
                phrase_rate_spread=round(float(np.std(np.log(rates))) * 100), silent_share=round(sum(gaps) / span * 100),
                pause_comma=[q(pauses["comma"], 50), q(pauses["comma"], 90)], pause_sentence=[q(pauses["stop"], 50), q(pauses["stop"], 90)],
                pause_paragraph=[q(pauses["para"], 50), q(pauses["para"], 90)], pauses_inside_phrases_per_min=round(inner / span * 60, 1),
                pitch_hz=round(med), pitch_range_st=round(float(np.nanpercentile(st, 90) - np.nanpercentile(st, 10)), 1),
                phrase_top_st=round(float(np.median(tops)), 1), phrase_end_st=round(float(np.median(ends)), 1), fall_st=round(float(np.median(falls)), 1),
                ends_falling=round(100 * float(np.mean(np.array(falls) > 1.0))), level_spread_db=round(float(np.std(lev)), 1),
                harmonicity=round(float(np.mean(harm[voiced])), 3), above_2khz=round(100 * float(np.mean(high[voiced])), 1), breaths_per_min=round(breath / span * 60, 1) if ref - floor > 45 else "noise", noise_below_speech_db=round(ref - floor),
                fit_cost=round(cost / len(ph), 2)), rows


def main():
    jobs = json.load(open(sys.argv[1], encoding="utf-8"))
    out = {}
    for j in jobs:
        text = open(j["text"], encoding="utf-8").read() if os.path.exists(j["text"]) else j["text"]
        out[j["name"]], rows = profile(load(j["audio"], j.get("from"), j.get("to")), text)
        out[j["name"]]["phrases"] = rows
    json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    keys = [k for k in next(iter(out.values())) if k != "phrases"]
    w = max(len(k) for k in keys)
    names = list(out)
    print(" " * w, *(f"{n[:13]:>14}" for n in names))
    for k in keys:
        print(f"{k:{w}}", *(f"{str(out[n][k]).replace(' ', ''):>14}" for n in names))


if __name__ == "__main__":
    main()
