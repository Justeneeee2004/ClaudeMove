"""One source for the words and the timing of "Ang Tsinelas ni Nanay": the narration split into subtitle chunks, the key words that keep a
colour, and which shot plays under which line. Plain Python (no bpy), so the Blender scripts, the subtitles, the sound and the checks all
read the same table.

Every line of story.py has its shot (S01 to S36); some have a second or third one: the dog under a slipper (S16b), his eye in the silence
after the twist (S20b), the switch (S23b), three quick throws (S24b to d), the slipper on her foot (S34b) and so on. voice/lay_voice.py lays
Ramon's take on the film's clock and writes timing.json; the shots are animated and cut to it. Every Blender scene runs on the film's own
clock: frame 1 is second 0, and a shot's frames carry the same numbers in the scene, in the PNG names and in the film.

The sets: Bakuran (the yard with the house, the tree, the hammock and the chalk wall) and Kalye (the street before the gate: in the rain, at
the fiesta, before sunrise).
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
MEASURED = os.path.join(HERE, "timing.json")
NARRATION_TXT = os.path.join(os.path.dirname(HERE), "narration.txt")
FPS = 30
LEAD = 0.10          # a shot cuts in this long before its first word
TAIL = 2.9           # the film runs this long after the last word: the closing question stays up to read

# (subtitle chunks, shots). The chunks of a line, joined with spaces, are exactly the line of story.py. A shot is (name, set, where it
# starts): a chunk number, or (chunk, seconds) for a cut so long after the last word of that chunk.
LINES = [
    (["Bakit laging sablay", "ang tsinelas ni Nanay?"], [("S01", "Bakuran", 0)]),
    (["Isandaang beses niya akong binato.", "Ni minsan, hindi ako tinamaan."], [("S02", "Bakuran", 0)]),
    (["Ako si Buboy,", "pinakamakulit sa barangay."], [("S03", "Bakuran", 0)]),
    (["Batas naming mga bata:", "huwag kang lilingon!"], [("S04", "Bakuran", 0)]),
    (["Una, sa puno ng aratiles."], [("S05", "Bakuran", 0)]),
    (["“Buboy! Lumingon ka!”"], [("S06", "Bakuran", 0)]),
    (["Siyempre, hindi ako lumingon.", "Sablay!"], [("S07", "Bakuran", 0)]),
    (["Pangalawa, sa duyan.", "“Lumingon ka!”", "Nagtulug-tulugan ako."], [("S08", "Bakuran", 0)]),
    (["Dumaan sa ibabaw ng ilong ko.", "Sablay ulit!"], [("S09", "Bakuran", 0)]),
    (["Pangatlo, naliligo ako sa ulan."], [("S10", "Kalye", 0)]),
    (["“Buboy! Lumingon ka!”"], [("S11", "Kalye", 0)]),
    (["Lumampas, at namatay ang ilaw", "sa buong kalye."], [("S12", "Kalye", 0)]),
    (["Sablay na nga,", "nag-brownout pa!"], [("S13", "Kalye", 0)]),
    (["Nanay, zero.", "Buboy, isandaan."], [("S14", "Bakuran", 0)]),
    (["Lumaki ako,", "at napudpod ang tsinelas."], [("S15", "Bakuran", 0)]),
    (["Isang pista, sa tumbang preso:", "sampung hagis ko, sampung sablay."], [("S16", "Kalye", 0), ("S16b", "Kalye", (1, -1.0))]),
    (["“Tabi, anak.”", "Hinubad ni Nanay ang tsinelas."], [("S17", "Kalye", 0)]),
    (["Isang hagis.", "Lipad ang lata!"], [("S18", "Kalye", 0)]),
    (["“'Nay, asintado ka pala!", "E bakit sa akin, laging sablay?”"], [("S19", "Kalye", 0)]),
    (["“Anak, sino'ng may sabing", "ikaw ang inaasinta ko?”"], [("S20", "Kalye", 0), ("S20b", "Kalye", (1, .35))]),
    (["Sa puno, may ahas."], [("S21", "Bakuran", 0)]),
    (["Sa duyan,", "may nahuhulog na niyog."], [("S22", "Bakuran", 0)]),
    (["Sa ulan, may putol na kable.", "Kaya pinatay niya ang ilaw."], [("S23", "Kalye", 0), ("S23b", "Kalye", 1)]),
    (["Isandaang hagis.", "Isandaang tama."], [("S24", "Bakuran", 0), ("S24b", "Bakuran", (0, .12)), ("S24c", "Bakuran", (0, .67)), ("S24d", "Bakuran", (0, 1.22)), ("S24e", "Bakuran", 1)]),
    (["“Bakit hindi mo sinabi, 'Nay?”"], [("S25", "Kalye", 0)]),
    (["“Lagi kong sinasabi, anak:", "lumingon ka.”"], [("S26", "Kalye", 0)]),
    (["Akala ko, galit siya.", "Takot pala."], [("S27", "Bakuran", 0)]),
    (["At ni minsan,", "hindi ako lumingon."], [("S28", "Bakuran", 0)]),
    (["Ngayon, malabo na ang mata ni Nanay,", "at pa-abroad na ako."], [("S29", "Kalye", 0), ("S29b", "Kalye", 1)]),
    (["“Buboy! Lumingon ka!”"], [("S30", "Kalye", 0)]),
    (["Sa unang pagkakataon,", "sapul ako."], [("S31", "Kalye", 0)]),
    (["Kaya lumingon ako."], [("S32", "Kalye", 0)]),
    (["Walang ahas.", "Walang niyog.", "Si Nanay lang."], [("S33", "Bakuran", 0), ("S33b", "Bakuran", 1), ("S33c", "Kalye", 2)]),
    (["“Patingin nga ulit", "ng mukha mo, anak.”"], [("S34", "Kalye", 0), ("S34b", "Kalye", (1, .40)), ("S34c", "Kalye", (1, 2.10))]),
    (["Isandaang hagis para iligtas ako.", "Isa, para lumingon ako."], [("S35", "Bakuran", 0), ("S35b", "Bakuran", 1)]),
    (["Ikaw, anong sigaw ng nanay mo", "ang naririnig mo pa rin?"], [("S36", "Bakuran", 0)]),
]
END_SHOT = ("S36", "Bakuran")                                   # the last shot carries the closing question and the end card
PART_ENDS = {0, 3, 6, 8, 12, 14, 19, 23, 27, 34}               # lines that end a part of the story: a longer pause after them
# key words that keep a colour for the whole chunk (letters only, lower case): red is a miss or a danger, yellow what counts, cyan the water
YELLOW, CYAN, RED = "yellow", "cyan", "red"
KEY = {
    (0, 0): {"sablay": RED}, (1, 0): {"isandaang": YELLOW}, (3, 1): {"lilingon": YELLOW}, (5, 0): {"lumingon": YELLOW}, (6, 1): {"sablay": RED}, (7, 1): {"lumingon": YELLOW}, (8, 1): {"sablay": RED},
    (9, 0): {"ulan": CYAN}, (10, 0): {"lumingon": YELLOW}, (12, 0): {"sablay": RED}, (13, 1): {"isandaan": YELLOW}, (15, 1): {"sablay": RED}, (17, 1): {"lipad": YELLOW}, (18, 1): {"sablay": RED},
    (19, 1): {"ikaw": YELLOW}, (20, 0): {"ahas": RED}, (21, 1): {"niyog": RED}, (22, 0): {"kable": RED}, (23, 1): {"tama": YELLOW}, (25, 1): {"lumingon": YELLOW}, (26, 1): {"takot": YELLOW}, (27, 1): {"lumingon": YELLOW},
    (29, 0): {"lumingon": YELLOW}, (30, 1): {"sapul": YELLOW}, (31, 0): {"lumingon": YELLOW}, (32, 0): {"ahas": RED}, (32, 1): {"niyog": RED}, (32, 2): {"nanay": YELLOW}, (33, 1): {"mukha": YELLOW}, (34, 1): {"lumingon": YELLOW}, (35, 0): {"sigaw": YELLOW},
}


def bare(word):
    return re.sub(r"[^0-9a-zA-Zà-ÿ-]", "", word).strip("-").lower()


def line_text(i):
    return " ".join(LINES[i][0])


def narration_text():
    return " ".join(line_text(i) for i in range(len(LINES))) + "\n"


def check_text():
    """The table must say exactly what narration.txt says, and every key word must be in its chunk."""
    with open(NARRATION_TXT, encoding="utf-8") as fh:
        want = fh.read()
    norm = lambda s: re.sub(r"\s+", " ", s).strip()  # noqa: E731
    a, b = norm(want), norm(narration_text())
    if a != b:
        k = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
        raise SystemExit(f"timing.py and narration.txt differ at letter {k}: {a[k - 20:k + 20]!r} / {b[k - 20:k + 20]!r}")
    for (i, j), words in KEY.items():
        have = {bare(w) for w in LINES[i][0][j].split()}
        if set(words) - have:
            raise SystemExit(f"key words not in chunk {i},{j}: {set(words) - have}")
    return True


_cache = {}


def _load(path=MEASURED):
    if path not in _cache:
        with open(path, encoding="utf-8") as fh:
            _cache[path] = json.load(fh)
    return _cache[path]


def chunks(picture=False):
    """[(line, chunk, start, end, [(word, start, end)])] in film seconds."""
    return [(r[0], r[1], r[2], r[3], [tuple(w) for w in r[4]]) for r in _load()["chunks"]]


def sounds():
    """[(sound, start, end, word number, line)] of the whole film: what the lips say."""
    return [tuple(s) for s in _load()["sounds"]]


def loud():
    """The voice's level at every film frame, 0 to about 1 (index 0 is frame 1)."""
    return _load()["loud"]


def segments():
    """Where the voice goes: the laid voice is one file on the film's clock."""
    return [tuple(s) for s in _load()["segments"]]


def frame(t):
    """Film seconds to a frame number (frame 1 is second 0)."""
    return int(round(t * FPS)) + 1


def shots():
    """[(name, set, first frame, last frame)] over the whole film, without gaps."""
    cs = {(c[0], c[1]): c for c in chunks()}
    rows = [[name, place, frame(cs[(i, k[0])][3] + k[1] if isinstance(k, tuple) else cs[(i, k)][2] - LEAD)] for i, (_, sh) in enumerate(LINES) for name, place, k in sh]
    rows[0][2] = 1
    end = frame(chunks()[-1][3] + TAIL) - 1
    return [(n, p, f, (rows[k + 1][2] - 1 if k + 1 < len(rows) else end)) for k, (n, p, f) in enumerate(rows)]


def length():
    """The number of frames in the film."""
    return shots()[-1][3]


def shot(name):
    return next(s for s in shots() if s[0].upper() == name.upper())


def word(i, j, k=0, end=False):
    """The film frame on which word k of a chunk starts (or ends): what the labels and the sounds of the shots are timed to."""
    c = next(c for c in chunks() if c[0] == i and c[1] == j)
    return frame(c[4][k][2 if end else 1])


def words_of(i):
    """Every word of line i: [(chunk, index in chunk, word, start, end)] in film seconds."""
    return [(c[1], k, w[0], w[1], w[2]) for c in chunks() if c[0] == i for k, w in enumerate(c[4])]


if __name__ == "__main__":
    check_text()
    for n, p, a, b in shots():
        print(f"{n:5s} {p:8s} {a:5d} {b:5d}  {(a - 1) / FPS:7.2f} s  {(b - a + 1) / FPS:5.2f} s long")
    cs = chunks()
    print(f"film {length()} frames, {length() / FPS:.2f} s, {len(shots())} shots, {len(cs)} subtitle chunks, {sum(len(c[4]) for c in cs)} words")
