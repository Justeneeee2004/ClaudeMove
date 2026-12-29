"""How long will Ramon take to read this script? Learned from an earlier take, before any credit is spent.
Copied from an earlier film; SPOKEN holds this script's English words and numbers as they are said.

  python3 voice/predict.py [TIMING.json] [narration.txt]

Speech time is counted by syllable, and every comma, full stop and paragraph end gets the pause he made there on average. It is an
estimate: English words and numbers are counted as they are spoken (SPOKEN), and the real take will set the timing.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
REFERENCE = PROJECT                             # an earlier film of yours with narration.txt and blend/timing.json
SPOKEN = {"nag-brownout": "nag-brawnawt", "pa-abroad": "pa-abrod", "zero": "siro", "mga": "manga", "ng": "nang", "sinong": "sinong"}


def syllables(word):
    w = re.sub(r"[^\w\- ]", "", word).lower()
    return max(1, len(re.findall(r"[aeiou]", SPOKEN.get(w, w))))


def rates(path):
    """(seconds a syllable, {pause after: seconds}) from a measured take."""
    d = json.load(open(path, encoding="utf-8"))
    paragraphs = open(os.path.join(REFERENCE, "narration.txt"), encoding="utf-8").read().split("\n\n")
    words = [w for c in d["chunks"] for w in c[-1]]
    ends, n = set(), 0
    for p in paragraphs:
        n += len(p.split())
        ends.add(n - 1)
    said, count, pauses = 0.0, 0, {}
    for i, w in enumerate(words):
        text, a, b = w[0], w[1], w[2]
        said, count = said + b - a, count + syllables(text)
        if i + 1 < len(words):
            kind = "paragraph" if i in ends else "stop" if text[-1] in ".?!:" else "comma" if text[-1] == "," else "none"
            pauses.setdefault(kind, []).append(max(0.0, words[i + 1][1] - b))
    return said / count, {k: sum(v) / len(v) for k, v in pauses.items()}


def predict(text, start=0.45, ref=os.path.join(REFERENCE, "blend", "timing.json")):
    """[(paragraph, sentence, start, end)]"""
    per, gap = rates(ref)
    t, out = start, []
    for i, p in enumerate([p for p in text.strip().split("\n\n") if p.strip()]):
        cur, a = [], t
        ws = p.split()
        for k, w in enumerate(ws):
            t += per * syllables(w)
            cur.append(w)
            end = w.rstrip("”")[-1:] in ".?!:"          # a closing quote after the stop still ends the sentence
            if end:
                out.append((i, " ".join(cur), a, t))
            t += gap["paragraph"] if k + 1 == len(ws) else gap["stop"] if end else gap["comma"] if w[-1] == "," else gap["none"]
            if end:
                cur, a = [], t
    return out


if __name__ == "__main__":
    text = open(sys.argv[2] if len(sys.argv) > 2 else os.path.join(PROJECT, "narration.txt"), encoding="utf-8").read()
    per, gap = rates(sys.argv[1] if len(sys.argv) > 1 else os.path.join(REFERENCE, "blend", "timing.json"))
    print(f"{per:.3f} s a syllable; pauses " + ", ".join(f"{k} {v:.2f} s" for k, v in gap.items()))
    last = None
    for i, s, a, b in predict(text):
        if i != last:
            print()
        last = i
        print(f"{int(a) // 60}:{a % 60:05.2f} to {int(b) // 60}:{b % 60:05.2f}  {len(s.split()):2d}  {s}")
    print(f"\n{len(text.split())} words, {len(text.strip())} characters")
