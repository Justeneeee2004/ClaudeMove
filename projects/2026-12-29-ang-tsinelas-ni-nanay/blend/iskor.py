"""iskor.py: the chalk on the wall. The children's tally: NANAY with one round zero, BUBOY with a hundred marks in bundles of five.

Every chalk object carries numbers that shots can change: hanggang (0 to 1: how much of it is written), kupas (0 to 1: how far the years have
washed it out), ilaw (how many marks shine yellow, counted from the first), hila (metres: how far below its start something is wiped away)."""
import math

import bpy
import numpy as np

import kit as X
from bakuran import PADER
from laruan import bagay

D = bpy.data
Y = PADER["y"] - .006                                                           # the chalk lies on the front of the wall
NANAY_X, BUBOY_X = 3.98, 5.14                                                   # where the two columns begin
SERO = (4.40, .98)                                                              # the middle of the round zero
_e = lambda cx, cz, rx, rz, a0=90, a1=450, n=26: [(cx + rx * math.cos(math.radians(a)), cz + rz * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]  # noqa: E731
TITIK = {                                                                       # letters as a child draws them: strokes in a box 0.6 wide and 1 high
    "N": [[(0, 0), (.02, 1)], [(.02, 1), (.56, .02)], [(.56, .02), (.58, 1)]], "A": [[(0, 0), (.30, 1)], [(.30, 1), (.60, 0)], [(.12, .36), (.50, .38)]], "Y": [[(0, 1), (.30, .50)], [(.60, 1), (.30, .50)], [(.30, .50), (.28, 0)]],
    "B": [[(.04, 0), (.02, 1)], [(.02, 1), (.30, 1.0), (.48, .90), (.50, .72), (.38, .56), (.04, .52)], [(.04, .52), (.36, .50), (.56, .38), (.56, .16), (.40, .02), (.04, 0)]], "U": [[(.02, 1), (.02, .30), (.12, .06), (.30, 0), (.48, .06), (.58, .30), (.58, 1)]], "O": [_e(.30, .50, .30, .50)],
    "0": [_e(.30, .50, .29, .50)], "1": [[(.12, .76), (.32, 1), (.31, 0)]], "2": [[(.06, .78), (.16, .96), (.34, 1), (.52, .88), (.52, .68), (.04, 0), (.58, .02)]], "!": [[(.2, 1), (.2, .30)], [(.2, .10), (.2, .06)]], "=": [[(.05, .62), (.55, .62)], [(.05, .36), (.55, .36)]]}


def materyal(kulay="#FFFDF4", dilaw="#FFC414", key="tisa_sulat"):
    def b(g):
        u, r = g.attr("haba"), g.attr("bilang"); p = g.pos(); on = g.step(g.attr("simula") + u * g.attr("tagal"), bagay(g, "hanggang"), bagay(g, "hanggang") - .012); lit = g.step(r, bagay(g, "ilaw"), bagay(g, "ilaw") - .6) * g.gt(bagay(g, "ilaw"), .01); gr = g.noise(p, 210.0, 3.0, .7); big = g.noise(p, 9.0, 4.0, .6); ku = bagay(g, "kupas")
        a = g.step(gr - ku * .22, .30, .50) * on * (1.0 - ku * g.step(big, .30 + .0, .62) * .92); k = g.mix(g.noise(p, 160.0, 2.0) * .5, kulay, "#D5CFC0"); k = g.mix(lit, k, dilaw); g.out(k, .95, None, 0, g.mix(lit, "#FFFDF4", "#FFB400"), .12 + lit * .95, g.clamp(a + lit * .35 * on), spec=.05)
    X.shader(key, kulay, b, shadow=False); return D.materials[X.M[key]]


def guhit(name, strokes, coll, w=.015, seed=7, y=Y, bilang=None, kunat=.0016, key="tisa_sulat", **props):
    """Chalk strokes: a list of lines [(x, z), ...] on the wall. bilang: a number for each (what ilaw counts); they are written one after the other."""
    m = materyal(key=key); r = np.random.default_rng(seed); V, F, U, B, S0, S1 = [], [], [], [], [], []; L_ = [float(np.linalg.norm(np.diff(np.array(s), axis=0), axis=1).sum()) for s in strokes]; tot = sum(L_) or 1; c0 = 0.0
    for j, s in enumerate(strokes):
        s = np.array(s, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]); n = max(6, int(d[-1] / .018)); q = np.linspace(0, d[-1], n); c = np.stack([np.interp(q, d, s[:, i]) for i in (0, 1)], 1)
        if len(s) > 2:
            k_ = np.array([.25, .5, .25])
            for _ in range(2): c[1:-1] = np.stack([np.convolve(c[:, i], k_, "valid") for i in (0, 1)], 1)
        t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; nr = np.stack([-t[:, 1], t[:, 0]], 1); c = c + nr * np.cumsum(r.normal(0, kunat * .5, n))[:, None] * .6 + nr * r.normal(0, kunat * .35, n)[:, None]; hw = w / 2 * r.uniform(.80, 1.12, n); o = len(V)
        for i in range(n):
            for sg in (-1, 1): p = c[i] + nr[i] * sg * hw[i]; V.append((p[0], 0.0, p[1])); U.append(q[i] / max(d[-1], 1e-6)); B.append(j + 1 if bilang is None else bilang[j]); S0.append(c0 / tot); S1.append(L_[j] / tot)
        F += [(o + 2 * i, o + 2 * i + 1, o + 2 * i + 3, o + 2 * i + 2) for i in range(n - 1)]; c0 += L_[j]
    me = D.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(m)
    for n_, v in (("haba", U), ("bilang", B), ("simula", S0), ("tagal", S1)): me.attributes.new(n_, "FLOAT", "POINT").data.foreach_set("value", np.array(v, np.float32))
    o = D.objects.new(name, me); coll.objects.link(o); o.location = (0, y, 0); o.visible_shadow = False; o["no_bevel"] = True
    for k, v in dict(dict(hanggang=1.02, kupas=0.0, ilaw=0.0), **props).items(): o[k] = float(v)
    return o


def salita(text, x, z, h, puwang=.86, seed=3):
    """The strokes of a word, its lower left corner at (x, z), letters h high; returns (strokes, right edge)."""
    r = np.random.default_rng(seed); out = []
    for c in text:
        if c == " ": x += h * .45; continue
        a, dz, k = math.radians(r.normal(0, 2.2)), r.normal(0, .025) * h, r.uniform(.94, 1.06)
        for s in TITIK[c]: out.append([(x + (px * math.cos(a) - pz * math.sin(a)) * h * k * .95, z + dz + (px * math.sin(a) + pz * math.cos(a)) * h * k) for px, pz in s])
        x += h * (.42 if c in "1!" else puwang * .84)
    return out, x


def tala(n=100, x=BUBOY_X, z=1.27, laki=.170, hanay=5, seed=7):
    """n marks in fives: four strokes and one across."""
    r = np.random.default_rng(seed); S = []
    for i in range(n):
        k = i // 5; row, col = k // hanay, k % hanay; ox, oz, j = x + col * laki * 1.40, z - row * laki * 1.42, i % 5
        if j < 4: S.append([(ox + j * laki * .24 + r.normal(0, .004), oz + r.normal(0, .006)), (ox + j * laki * .24 + r.normal(0, .008), oz - laki + r.normal(0, .008))])
        else: S.append([(ox - laki * .14, oz - laki * .80), (ox + laki * .88, oz - laki * .16)])
    return S


def iskor(coll, kupas=0.0, sero=True, isandaan=True):
    """The whole score as the children left it. Returns the objects by name."""
    A = {}; h = .165; s, _ = salita("NANAY", NANAY_X, 1.45, h, seed=3); A["nanay"] = guhit("Tisa_nanay", s, coll, .017, 3, kupas=kupas); s, x = salita("BUBOY", BUBOY_X, 1.45, h, seed=9); A["buboy"] = guhit("Tisa_buboy", s, coll, .017, 9, kupas=kupas)
    if isandaan: s, _ = salita("100", BUBOY_X + .86, 1.43, .21, .92, seed=12); A["isandaan"] = guhit("Tisa_100", s + [_e(BUBOY_X + 1.09, 1.53, .30, .155, 100, 470, 40)], coll, .020, 12, kupas=kupas)
    A["linya"] = guhit("Tisa_linya", [[(NANAY_X - .06, 1.38), (4.6, 1.385), (5.6, 1.375), (6.42, 1.385)], [(5.02, 1.64), (5.03, 1.0), (5.015, .30)]], coll, .013, 5, kupas=kupas)
    if sero: A["sero"] = guhit("Tisa_sero", [_e(SERO[0], SERO[1], .150, .215, 96, 470, 44)], coll, .024, 6, kupas=kupas)
    A["tala"] = guhit("Tisa_tala", tala(), coll, .015, 7, kupas=kupas); return A


def laro(coll, kupas=0.0):
    """What else children draw on a wall: a sun, a house, a slipper with wings, a girl."""
    S = [_e(2.05, 1.38, .10, .10)] + [[(2.05 + .14 * math.cos(a), 1.38 + .14 * math.sin(a)), (2.05 + .20 * math.cos(a), 1.38 + .20 * math.sin(a))] for a in np.arange(0, 6.28, .785)]
    S += [[(2.55, .55), (2.55, .95), (3.0, .95), (3.0, .55), (2.55, .55)], [(2.48, .93), (2.78, 1.22), (3.07, .93)], [(2.72, .55), (2.72, .78), (2.84, .78), (2.84, .55)]]
    S += [_e(3.42, 1.22, .20, .085), [(3.26, 1.22), (3.40, 1.30), (3.52, 1.20)], [(3.36, 1.30), (3.28, 1.46), (3.40, 1.44), (3.44, 1.31)], [(3.50, 1.29), (3.60, 1.44), (3.70, 1.38), (3.60, 1.26)]]
    S += [_e(1.95, .86, .075, .085), [(1.95, .77), (1.95, .50)], [(1.80, .68), (2.10, .68)], [(1.95, .50), (1.85, .30)], [(1.95, .50), (2.05, .30)]]
    return guhit("Tisa_laro", S, coll, .012, 21, kupas=kupas)
