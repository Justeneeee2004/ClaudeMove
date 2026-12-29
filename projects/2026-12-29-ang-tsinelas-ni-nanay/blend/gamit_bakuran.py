"""gamit_bakuran.py: the things that only play in the yard: the court's tub and ladle, the snake, the hammock with its palms and coconut, the
wet sheet, falling leaves, the shoes on the doorstep, and the three quick throws (goose, flower pot, bicycle)."""
import math

import bpy
import numpy as np

import bakuran
import kit as X
import laruan as L
from eksena import V, harap, mj, quat, rotm, unit  # noqa: F401
from laruan import halo

D = bpy.data
A3 = lambda *v: np.array(v, float)  # noqa: E731


def kulay(key, h, rough=.5, **k):
    """A plain painted surface with a little life in it."""
    X.shader(key, h, lambda g: g.out(g.mix(g.noise(g.coord(), 14.0, 4.0) * .35, h, halo(h, "#2A1A10", .28)), rough, g.bump(g.noise(g.coord(), 60.0, 3.0), .15, .002), **k)); return key


# --- the court ----------------------------------------------------------------------------------------------------------------------------

def hukuman(coll, x, y):
    """A crate with the washing tub upside down on it: the judge's bench. Its top is at z = .575."""
    g = X.Geo(41)
    for z in (.045, .160, .275): [g.box(-.41, sy - .012, z, .41, sy + .012, z + .095, "tabla", .006, 2) for sy in (-.25, .25)]; [g.box(sx - .012, -.25, z, sx + .012, .25, z + .095, "tabla", .006, 2) for sx in (-.40, .40)]
    for sx in (-.36, .36):
        for sy in (-.215, .215): g.box(sx - .028, sy - .028, 0, sx + .028, sy + .028, .365, "tabla_dilim", .005, 1)
    for i in range(5): g.box(-.42, -.262 + i * .105, .368, .42, -.262 + i * .105 + .098, .388, "tabla", .006, 2)
    g.lathe([(0, .575), (.325, .575), (.342, .566), (.425, .415), (.452, .408), (.460, .398), (.452, .389), (.436, .392), (.415, .408), (.325, .555), (0, .555)], "aluminyo", X.at(0, 0, 0), 48)
    for a in (0, 180): q = math.radians(a); g.tube([(.44 * math.cos(q) - .05 * math.sin(q) * s, .44 * math.sin(q) + .055 * s, .47 + .0 * s) if abs(s) == 1 else (.475 * math.cos(q), .475 * math.sin(q) + .035 * s, .47) for s in (-1, -.5, .5, 1)], .008, "aluminyo", 8)
    return g.done("Hukuman", coll, (x, y, 0), sharp=40)


def sandok(coll):
    """A tin ladle; the handle lies along +y with the grip at the origin, the cup at the far end."""
    g = X.Geo(42); g.tube([(0, -.09, .004), (0, -.03, 0), (0, .12, -.004), (0, .20, -.004)], [.010, .010, .008, .007], "aluminyo", 10); g.lathe([(0, -.040), (.030, -.036), (.052, -.018), (.060, .008), (.063, .010), (.063, .004), (.054, -.022), (.031, -.041), (0, -.045)], "aluminyo", X.at(0, .245, .0), 26); return g.done("Sandok", coll, sharp=40)


def papel(coll, w=.30, h=.235):
    """A drawing in crayon: the slipper has wings. The sheet stands in the xz plane, its face to -y, the origin in its middle."""
    X.shader("papel", "#FBF8EE", lambda g: g.out(g.mix(g.noise(g.coord(), 30.0, 4.0) * .3, "#FDFBF4", "#E9E2CE"), .9, spec=.1)); [X.shader("krayola_" + n, c, lambda g, c=c: g.out(g.mix(g.step(g.noise(g.coord(), 420.0, 2.0, .7), .42, .62) * .55, c, "#FBF8EE"), .95, spec=.05), shadow=False) for n, c in (("pula", "#D8262C"), ("asul", "#2A62C8"), ("dilaw", "#F0A818"))]
    U, W = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(-1, 1, 11), indexing="ij"); Y = .010 * np.cos(U * 2.6) + .006 * np.sin(W * 3 + U); g = X.Geo(43); y_ = lambda x, z: .010 * math.cos(x / w * 5.2) + .006 * math.sin(z / h * 6 + x / w * 2)  # noqa: E731
    for k in (0, .0012): g.add(X.s_grid(np.stack([U * w / 2, Y + k, W * h / 2], -1), np.stack([U, W], -1), k > 0), "papel")
    def guhit(P, m, r=.0040): g.tube([(x, y_(x, z) - .0018, z) for x, z in P], r, "krayola_" + m, 6)
    e = lambda cx, cz, a, b, t0=0, t1=360, rot=0, n=26: [(cx + a * math.cos(t) * math.cos(rot) - b * math.sin(t) * math.sin(rot), cz + a * math.cos(t) * math.sin(rot) + b * math.sin(t) * math.cos(rot)) for t in np.radians(np.linspace(t0, t1, n))]  # noqa: E731
    guhit(e(0, -.030, .092, .036, rot=.10), "pula", .0052); guhit([(-.045, -.020), (-.02, .002), (.03, -.018)], "pula"); guhit([(-.045, -.045), (-.02, .002)], "pula")
    for s in (-1, 1):                                                           # the wings
        for j in range(3): guhit(e(.012 + s * .034 - .004 * j, .012 + .020 * j, .050 - .010 * j, .013, 20 if s > 0 else 0, 340 if s > 0 else 330, s * .75, 16), "asul", .0034)
    guhit(e(-.112, .082, .016, .016), "dilaw", .0050); [guhit([(-.112 + .024 * math.cos(a), .082 + .024 * math.sin(a)), (-.112 + .034 * math.cos(a), .082 + .034 * math.sin(a))], "dilaw", .003) for a in np.arange(0, 6.2, .785)]
    return g.done("Papel", coll, sharp=None)


# --- fruit, leaves ------------------------------------------------------------------------------------------------------------------------

def aratiles(coll, name="Bunga"):
    g = X.Geo(44); g.ball(0, 0, 0, .050, .050, .052, "aratiles", 3); g.tube([(0, 0, .024), (.004, 0, .054), (.012, 0, .075)], [.0035, .003, .003], "dahon_saging", 6); return g.done(name, coll, sharp=None)


def sangang_mataas(coll, likod=False):
    """A leafy branch behind the place where Buboy sits: where the snake lives. likod: we stand behind it (shot 21), so the leaves that would
    hang before the lens are left out."""
    g = X.Geo(45); P = bakuran.sanga(g, (3.76, 3.56, 1.72), (1.90, 3.92, 2.74), .075, .026, seed=27, baluktot=.08, n=11); g.done("Sangang_mataas", coll, sharp=None)
    B = [(1.98, 4.02, 2.82, .34, .30, .20), (2.42, 4.08, 2.78, .30, .28, .17), (2.98, 4.12, 2.62, .30, .26, .17), (3.42, 4.10, 2.36, .22, .22, .14), (3.30, 4.16, 1.92, .20, .18, .14), (2.18, 4.10, 2.30, .22, .20, .15)] if not likod else [(1.95, 3.80, 2.86, .30, .26, .16), (2.45, 3.70, 2.90, .28, .22, .14), (3.10, 3.52, 2.80, .26, .20, .13)]
    o = bakuran.yungib("Dahon_mataas", coll, B, seed=12, gaspang=.2); bakuran.lagay("mataas", o, D.collections["Mga_dahon"], 175.0, 14, (.75, 1.2), (.15, .95)); return P


def ulan_ng_dahon(e, n, c, sp, t0, dur=1.5, seed=5, laki=(.8, 1.35), pataas=1.2, lapad=.9):
    """Leaves torn off at t0 round c: each tumbles down on its own way. sp: how far they are spread at the start."""
    r = np.random.default_rng(seed); me = [o.data for o in D.collections["Mga_dahon"].objects]; t = np.maximum(e.t - t0, 0); out = []
    for i in range(n):
        p0 = np.array(c) + r.normal(0, 1, 3) * np.array(sp); v = np.array([r.normal(0, lapad), r.normal(0, lapad), r.uniform(.1, pataas)]); vt = r.uniform(.9, 1.7); ph, w = r.random() * 6.28, r.uniform(4, 8); k = 1 - np.exp(-t * 3.2)
        P = p0 + v * (k / 3.2)[:, None] + np.stack([.09 * np.sin(w * t + ph) * k, .07 * np.cos(w * .8 * t + ph) * k, -vt * (t - k / 3.2)], 1); P[:, 2] = np.maximum(P[:, 2], .012 + .004 * (i % 5)); land = P[:, 2] <= .03
        ax = unit(r.normal(0, 1, 3)); an = r.uniform(180, 520) * t; j = int(np.argmax(land)) if land.any() else len(t); an[j:] = an[min(j, len(t) - 1)]; P[j:, :2] = P[min(j, len(t) - 1), :2]
        o = D.objects.new(f"Dahon_hulog_{i}", me[i % len(me)]); e.C.objects.link(o); e.bakas(o, P, rotm(ax, an + ph * 57), np.full(e.N, r.uniform(*laki))); e.nakikita(o, [(e.t0 - .1, False), (t0, True)] if t0 > e.t0 else [(e.t0 - .1, True)]); out.append(o)
    return out


# --- the snake ----------------------------------------------------------------------------------------------------------------------------

def ahas_mats():
    def b(g):
        u, v, _ = g.uv().xyz; w = g.abs(g.fract(v / .062) - .5) * 2.0; s = g.abs(g.fract(u + .25) - .5) * 2.0; k = g.mix(g.step(w + s * .8, 1.05, .92), "#5DBB3A", "#2E7D2B"); k = g.mix(g.step(g.sin(u * 6.2832), -.52, -.68), k, "#F2E58C"); q = g.voronoi(g.vec(u * 26.0, v / .009, 0.0), 1.0); g.out(k, .30, g.bump(q, .28, .0012), spec=.5, coat=.35)
    X.shader("ahas", "#5DBB3A", b); kulay("ahas_ulo", "#62C23E", .28, coat=.4); kulay("ahas_bibig", "#E46A7A", .35, coat=.3); kulay("ahas_dila", "#C4172E", .4); X.shader("ahas_puti", "#FFFFFF", lambda g: g.out("#FFFFFF", .15, spec=.6, coat=.6)); X.shader("ahas_itim", "#141010", lambda g: g.out("#141010", .15, spec=.6, coat=.6)); X.shader("bituin", "#FFC414", lambda g: g.out("#FFC414", .35, emit="#FFB400", glow=.8))


def _b(g, x, y, z, a, b, c, mat, sub=3): return g.ball(x, y, z, 2 * a, 2 * b, 2 * c, mat, sub)      # a ball by its half sizes


def bituin(g, x, y, z, r, mat="bituin", kapal=.3):
    """A thick five-pointed star facing -y."""
    a = np.radians(90 + np.arange(10) * 36); q = np.where(np.arange(10) % 2 == 0, r, r * .46); P = np.stack([x + q * np.cos(a), np.zeros(10), z + q * np.sin(a)], 1); k = r * kapal; V_ = np.concatenate([P + [0, y - k * .2, 0], P + [0, y + k, 0], [[x, y - k, z]]]); F = [(i, (i + 1) % 10, 20) for i in range(10)] + [(i, i + 10, (i + 1) % 10 + 10, (i + 1) % 10) for i in range(10)] + [tuple(range(19, 9, -1))]
    g.add((V_, F, [np.zeros((len(f), 2)) for f in F]), mat)


def ahas(e, C, R, r=.026, name="Ahas"):
    """A green snake: C (N, K, 3): the line of its body over time, from the tail to the neck; R (N, 3, 3): the turn of the head (nose along -y).
    Returns dict(katawan, ulo, panga, mata, bituin): the jaw turns by shots (rotation_euler x), eyes and stars are switched by shots."""
    ahas_mats(); C = np.asarray(C, float); N, K, _ = C.shape; s = np.linspace(0, 1, K); rr = r * np.interp(s, [0, .10, .35, .80, .93, 1], [.12, .42, .95, 1.0, .78, .72]); seg = 14; ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C[N // 2], axis=0), axis=1))])
    def anyo(P):                                                                # rings carried along the line without twisting
        T_ = unit(np.gradient(P, axis=0)); u2 = np.empty((K, 3)); q = A3(0, 0, 1.0) if abs(T_[0, 2]) < .9 else A3(0, -1.0, 0)
        for i in range(K): q = q - T_[i] * (q @ T_[i]); q = q / np.linalg.norm(q); u2[i] = q
        sd = np.cross(T_, u2); a = np.linspace(0, 2 * math.pi, seg, endpoint=False); return (P[:, None] + rr[:, None, None] * (np.cos(a)[None, :, None] * sd[:, None] + np.sin(a)[None, :, None] * u2[:, None])).reshape(-1, 3)
    A = np.stack([anyo(C[i]) for i in range(N)]); F = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(K - 1) for j in range(seg)] + [tuple(range(seg))[::-1], tuple((K - 1) * seg + j for j in range(seg))]
    uv = [np.array([[j / seg, ln[i]], [(j + 1) / seg, ln[i]], [(j + 1) / seg, ln[i + 1]], [j / seg, ln[i + 1]]]) for i in range(K - 1) for j in range(seg)] + [np.zeros((seg, 2))] * 2; g = X.Geo(46); g.add((A[0], F, uv), "ahas"); k = g.done(name, e.C, sharp=None); e.hugis(k, A)
    h = r / .026; root = X.empty(name + "_ulo", e.C); e.bakas(root, C[:, -1], R); g = X.Geo(47)
    _b(g, 0, -.052 * h, .010 * h, .046 * h, .074 * h, .030 * h, "ahas_ulo", 4); _b(g, 0, -.046 * h, -.004 * h, .039 * h, .064 * h, .014 * h, "ahas_bibig", 3); [_b(g, sx * .012 * h, -.120 * h, .020 * h, .0035 * h, .004 * h, .0035 * h, "ahas_itim", 2) for sx in (-1, 1)]
    for sx in (-1, 1): g.lathe([(0, 0), (.0045 * h, 0), (.0035 * h, -.010 * h), (0, -.024 * h)], "ahas_puti", X.at(sx * .018 * h, -.104 * h, -.008 * h), 10)
    up = g.done(name + "_itaas", e.C, parent=root, sharp=None); g = X.Geo(48); _b(g, 0, -.050 * h, -.004 * h, .040 * h, .066 * h, .016 * h, "ahas_ulo", 4); _b(g, 0, -.050 * h, .003 * h, .034 * h, .058 * h, .012 * h, "ahas_bibig", 3)
    tl = [(0, -.05 * h, .014 * h), (.002 * h, -.10 * h, .020 * h), (0, -.142 * h, .012 * h)]; g.tube(tl, [.007 * h, .0055 * h, .004 * h], "ahas_dila", 8); [g.tube([tl[-1], (sx * .010 * h, -.160 * h, .010 * h), (sx * .019 * h, -.172 * h, .016 * h)], [.004 * h, .003 * h, .0015 * h], "ahas_dila", 7) for sx in (-1, 1)]; jaw = g.done(name + "_panga", e.C, (0, .006 * h, -.008 * h), parent=root, sharp=None)
    g = X.Geo(49)
    for sx in (-1, 1): _b(g, sx * .026 * h, -.040 * h, .036 * h, .0195 * h, .0195 * h, .0215 * h, "ahas_puti", 3); _b(g, sx * .028 * h, -.0535 * h, .039 * h, .0088 * h, .0085 * h, .0125 * h, "ahas_itim", 3)
    mata = g.done(name + "_mata", e.C, parent=root, sharp=None); g = X.Geo(50); [bituin(g, sx * .027 * h, -.052 * h, .040 * h, .026 * h) for sx in (-1, 1)]; st = g.done(name + "_bituin", e.C, parent=root, sharp=30); return dict(katawan=k, ulo=root, itaas=up, panga=jaw, mata=mata, bituin=st)


# --- the hammock --------------------------------------------------------------------------------------------------------------------------

DUYAN = dict(x=4.6, y0=-4.95, y1=-1.65, z=1.62, lalim=.98)                      # the two palms, the height of the knots, how deep it hangs


def bunga_mat():
    X.shader("niyog_bunga", "#A98046", lambda g: g.out(g.mix(g.step(g.noise(g.stretch(g.coord(), 1, 1, .16), 34.0, 5.0, .65), .30, .72), "#8A6234", "#C6A066"), .82, g.bump(g.noise(g.stretch(g.coord(), 1, 1, .16), 34.0, 5.0, .65), .8, .006), spec=.2)); kulay("niyog_talukap", "#3E2412", .6)


def niyog_bunga(coll, name="Niyog_bunga", r=.135):
    """A ripe coconut in its husk: three soft edges, a cap where the stalk was."""
    bunga_mat(); V_, F, _ = X.s_ball(4); a = np.arctan2(V_[:, 1], V_[:, 0]); q = np.hypot(V_[:, 0], V_[:, 1]); k = 1 + .06 * np.cos(3 * a) * q; z = V_[:, 2]; P = V_ * np.stack([k, k, np.where(z < 0, 1.24, 1.10)], 1) * r; g = X.Geo(51); g.add((P, F, [np.zeros((len(f), 2)) for f in F]), "niyog_bunga")
    for i in range(3): b = i * 2.094 + .5; g.ball(.030 * math.cos(b), .030 * math.sin(b), r * 1.07, .036, .036, .016, "niyog_talukap", 2)
    return g.done(name, coll, sharp=None)


def _tela_z(s): return -DUYAN["lalim"] + .62 * np.abs(s) ** 2.1                 # how deep the middle of the cloth hangs under the knots, s: -1..1 along it


def sa_tela(e, phi):
    """Two functions: where a place given for the resting hammock is while it swings (phi: degrees over time), and how high the cloth is at y."""
    q = DUYAN; ym, hy = (q["y0"] + q["y1"]) / 2, (q["y1"] - q["y0"]) / 2 - .52; G = np.broadcast_to(rotm((0, 1, 0), phi), (e.N, 3, 3)); c = A3(q["x"], ym, q["z"])
    return (lambda p, balik=False: np.einsum("nji,nj->ni" if balik else "nij,nj->ni", G, np.broadcast_to(np.asarray(p, float), (e.N, 3)) - c) + c), (lambda y: q["z"] + float(_tela_z((y - ym) / hy)))


def duyan(e, phi, palms=True, lubog=()):
    """Two palms with a striped hammock between them, along y. phi: how far it swings (degrees, over time). lubog: (x, y, z, r): the cloth gives way
    under something round there (the head)."""
    q = DUYAN; ym, hl = (q["y0"] + q["y1"]) / 2, (q["y1"] - q["y0"]) / 2; c = e.C
    if palms:
        for y, b, s in ((q["y0"], .5, 91), (q["y1"], -.4, 92)): bakuran.niyog(c, q["x"], y, 6.6, b, s)
    def tela(g):
        u, v, _ = g.uv().xyz; f = g.fract(u * 5.5); k = g.mix(g.gt(f, .34), "#D8453A", "#F4E7C8"); k = g.mix(g.gt(f, .62), k, "#2F74B5"); k = g.mix(g.gt(f, .82), k, "#F2B83A"); w = g.sin(v * 900.0) * .5 + .5; n = g.sin(u * 520.0) * .5 + .5; g.out(g.mix(w * .14, k, "#5A3A28"), .92, g.bump(w * .5 + n * .5, .5, .003), spec=.12, sheen=.35)
    X.shader("duyan", "#D8453A", tela); ax = X.empty("Duyan", c, (q["x"], ym, q["z"])); hy = hl - .52                                                # the cloth ends .52 m before the palms
    s, a = np.linspace(-1, 1, 41), np.linspace(-1, 1, 25); S_, A_ = np.meshgrid(s, a, indexing="ij"); wd = .050 + .33 * (1 - np.abs(S_) ** 2.6) ** .72; zc = _tela_z
    P = np.stack([wd * np.sin(A_ * 1.12) / math.sin(1.12), S_ * hy, zc(S_) + .135 * (1 - np.abs(S_) ** 3) * (1 - np.cos(A_ * 1.12)) / (1 - math.cos(1.12)) + .010 * np.sin(A_ * 19 + S_ * 3) * np.abs(S_) ** 2], -1); g = X.Geo(52)
    for lx, ly, lz, r in lubog: d = np.hypot(P[..., 0] - (lx - q["x"]), P[..., 1] - (ly - ym)); P[..., 2] = np.minimum(P[..., 2], P[..., 2] * (w := X.smooth(r * .75, r * 1.9, d)) + (lz - q["z"]) * (1 - w))
    for k in (0, .010): g.add(X.s_grid(P + np.array([0, 0, -k]), np.stack([A_ * .5, S_ * hy], -1), k == 0), "duyan")
    for sg in (-1, 1):
        kn = A3(0, sg * (hl - .15), -.05)
        for b in np.linspace(-1, 1, 9): p = A3((.050 + .012 * abs(b)) * math.sin(b * 1.12) / math.sin(1.12), sg * hy, zc(1.0) + .012 * abs(b)); g.tube([tuple(p), tuple((p + kn) / 2 + A3(b * .012, 0, -.012)), tuple(kn)], .0045, "tali", 6)
        g.tube([tuple(kn), (0, sg * (hl - .06), 0), (0, sg * hl, .03)], .013, "tali", 8); g.ball(0, sg * (hl - .15), -.05, .026, .034, .026, "tali", 2)
    o = g.done("Duyan_tela", c, parent=ax, sharp=None); e.bakas(ax, R=rotm((0, 1, 0), phi)); del o; g = X.Geo(53)
    for y, sg in ((q["y0"], 1), (q["y1"], -1)):                                 # the rope round the trunk
        t = np.linspace(0, 6 * math.pi, 70); b = .5 * (q["z"] / 6.6) ** 1.7 if sg > 0 else -.4 * (q["z"] / 6.6) ** 1.7; g.tube([(q["x"] + b + .185 * math.cos(x), y + .185 * math.sin(x) + (.25 * b * math.sin(q["z"] / 6.6 * 2.2)), q["z"] + .03 + .012 * x / 6.28 * 1.6) for x in t], .012, "tali", 7)
    g.done("Duyan_lubid", c, sharp=None)


def higa(k, saan, taas, phi, y, tuhod=(0, 0), ulo=18, pasok=.035):
    """Somebody lies in the hammock, the feet towards -y: hips at y, back and legs follow the cloth."""
    k.reset(); q = DUYAN; k.place(q["x"], y, 0, 0); k.turn("root", x=-88, y=phi)
    for s, g, b in (("L", 1, tuhod[0]), ("R", -1, tuhod[1])): k.turn("upperleg01." + s, x=29 + b * .55, z=g * 6); k.turn("lowerleg01." + s, x=-5 - b); k.turn("foot." + s, x=-26)
    for b, w in (("spine04", .30), ("spine03", .25), ("spine02", .25), ("spine01", .20)): k.turn(b, x=ulo * w)
    hip = (k.at("upperleg01.L") + k.at("upperleg01.R")) / 2; k.T = k.T + saan((q["x"], y, taas(y) + k.rig["upo"] + pasok)) - hip; k._c = {}; k.leg_done = True


# --- the wet sheet ------------------------------------------------------------------------------------------------------------------------

def kumot(e, A, B, t_drop, sahig=.02, w=.74, h=.62, mat="labada_puti", seed=3):
    """A wet sheet between two hands (A, B: its upper corners over time) that falls into a heap from t_drop on."""
    r = np.random.default_rng(seed); nu, nv = 23, 17; U, W = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij"); t = e.t - t_drop; i0 = int(np.clip(np.searchsorted(e.t, t_drop), 0, e.N - 1)); out = np.empty((e.N, nu * nv, 3)); f1, f2, f3 = r.random(3) * 6
    heap = np.stack([(U - .5) * .50 + .05 * np.sin(W * 17 + f1), (W - .5) * .42 + .05 * np.sin(U * 15 + f2), .012 + .085 * np.exp(-((U - .5) ** 2 + (W - .5) ** 2) * 7) * (1 + .7 * np.sin(U * 21 + f3) * np.sin(W * 19)) + .016 * (1 + np.sin(U * 31 + W * 13))], -1)
    for n in range(e.N):
        m = min(n, i0); a, b = A[m], B[m]; ax = b - a; ln = np.linalg.norm(ax[:2]) + 1e-6; nr = A3(-ax[1], ax[0], 0) / ln; hold = a + ax * U[..., None] - A3(0, 0, 1) * (h * W + .10 * np.sin(np.pi * U) * (1 - W * .3))[..., None] + nr * (.045 * np.sin(U * 17 + f1) * (.35 + W) + .02 * np.sin(e.t[n] * 5 + U * 6) * W)[..., None]
        if t[n] > 0:
            c = (a + b) / 2; lag = np.clip(t[n] - .05 * np.abs(U - .5) * 2, 0, None); fall = hold.copy(); fall[..., 2] -= 4.9 * lag ** 2; k = mj((t[n] - .10) / .34); g_ = heap + A3(c[0], c[1], sahig); z = np.maximum(fall[..., 2], g_[..., 2]); q = fall * (1 - k) + g_ * k; q[..., 2] = np.minimum(np.maximum(q[..., 2], g_[..., 2]), np.maximum(z, g_[..., 2])); hold = q
        out[n] = hold.reshape(-1, 3)
    g = X.Geo(54); g.add(X.s_grid(out[0].reshape(nu, nv, 3), np.stack([U * w, W * h], -1)), mat); o = g.done("Kumot_basa", e.C, sharp=None); m = o.modifiers.new("kapal", "SOLIDIFY"); m.thickness, m.offset = .008, 0; e.hugis(o, out); return o


# --- shoes on the doorstep ----------------------------------------------------------------------------------------------------------------

def _sapatos1(g, uri, sg, x, y, hd):
    """One shoe, its sole on z = 0, the toes to -y; sg: 1 left, -1 right."""
    q = dict(iskwela=dict(L=.200, W=.040, sw=.050, sol=.016, sakong=.030, H=(.030, .052, .060, .078, .080), katad="sap_itim", suwelas="sap_goma", tali="sap_itim_tali"),
             bola=dict(L=.262, W=.052, sw=.062, sol=.032, sakong=.034, H=(.042, .066, .084, .150, .160), katad="sap_puti", suwelas="sap_suwelas_puti", tali="sap_pula"),
             lalaki=dict(L=.285, W=.050, sw=.058, sol=.014, sakong=.034, H=(.036, .054, .068, .086, .088), katad="sap_kape", suwelas="sap_goma", tali="sap_kape_tali"))[uri]
    L_, W_ = q["L"], q["W"]; M_ = X.at(x, y, 0, rz=hd); s = np.linspace(0, 1, 23); yy = -L_ / 2 + L_ * s; hw = W_ * (1 - np.abs(2 * s - 1) ** 5) ** .5 * np.interp(s, [0, .30, .62, 1], [.96, 1.10, .84, .92]); mid = sg * .010 * np.cos(s * math.pi); up = np.interp(s, [0, .18, .40, .66, 1], q["H"]); th = np.linspace(0, math.pi, 17)
    P = np.stack([np.stack([mid + hw * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / 3.2), yy, q["sol"] * .8 + up * np.abs(np.sin(a)) ** (2 / 2.7)], -1) for a in th], 1); g.add(X.s_grid(P, np.stack(np.meshgrid(yy, th * W_, indexing="ij"), -1), True), q["katad"], M_)
    a = np.linspace(0, 2 * math.pi, 44, endpoint=False); ys = np.cos(a) * -L_ * .515; si = (ys / L_ + .5).clip(0, 1); ws = q["sw"] * (1 - np.abs(np.cos(a)) ** 5) ** .5 * np.interp(si, [0, .30, .62, 1], [.96, 1.06, .84, .92]) * np.sign(np.sin(a)); xs = np.interp(si, s, mid) + ws; n = len(a); R_ = [(0, .97), (.003, 1.0), (q["sol"] - .003, 1.0), (q["sol"], .97)]; V_ = np.concatenate([np.stack([xs * k, ys * k, np.full(n, z)], 1) for z, k in R_])
    F = [tuple(range(n)), tuple(range(3 * n, 4 * n))[::-1]] + [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(3) for j in range(n)]; g.add((V_, F, [np.zeros((len(f), 2)) for f in F]), q["suwelas"], M_)
    if q["sakong"] > q["sol"] + .005: g.cbox(0, L_ * .36, q["sol"] * .5 - .001, W_ * 1.75, L_ * .25, q["sol"] + .002, q["suwelas"], .006, 2)
    m_ = np.array(M_); pt = lambda v: tuple(m_[:3, :3] @ np.array(v, float) + m_[:3, 3]); z1 = q["sol"] * .8 + q["H"][-2]; cy = L_ * .22; b = np.linspace(0, 2 * math.pi, 30, endpoint=False)  # noqa: E731
    ring = [(mid[16] + W_ * .66 * math.cos(t), cy + L_ * .225 * math.sin(t), z1 - .004 + .010 * math.sin(t)) for t in b]; g.tube([pt(v) for v in ring], .0068, q["katad"], 8, closed=True); g.add((np.array([pt((v[0], v[1], v[2] + .0015)) for v in ring]), [tuple(range(30))], [np.zeros((30, 2))]), "sap_loob")
    for i in range(3 if uri != "bola" else 5):                                  # the laces
        sy = np.interp(i, [0, 4], [.30, .52]); zt = q["sol"] * .8 + np.interp(sy, [0, .18, .40, .66, 1], q["H"]) + .003; w = W_ * .46; cx = np.interp(sy, s, mid); g.tube([pt(v) for v in ((cx - w, -L_ / 2 + L_ * sy, zt - .010), (cx, -L_ / 2 + L_ * (sy + .01), zt + .001), (cx + w, -L_ / 2 + L_ * sy, zt - .010))], .0034, q["tali"], 7)
    if uri == "bola":
        for sd in (-1, 1):                                                      # a stripe on each side
            k = np.linspace(.36, .74, 9); hh = np.interp(k, s, hw) * 1.005; P = np.stack([np.stack([np.interp(k, s, mid) + sd * hh, -L_ / 2 + L_ * k, q["sol"] + .016 + z + .040 * (k - .36)], -1) for z in (0, .016)], 1); g.add(X.s_grid(P, None, sd < 0), "sap_pula", M_)


def sapatos(coll, uri, x, y, z, hd=0.0, agwat=.115, seed=1):
    """A pair of shoes side by side: iskwela (black leather), bola (high basketball shoes), lalaki (a man's brown ones)."""
    for k, h, r in (("sap_itim", "#1C1A1C", .28), ("sap_itim_tali", "#2A282A", .7), ("sap_goma", "#1A1413", .7), ("sap_puti", "#F1EEE8", .5), ("sap_suwelas_puti", "#FBF8F2", .55), ("sap_pula", "#D42A30", .45), ("sap_kape", "#7A4422", .34), ("sap_kape_tali", "#4A2816", .7), ("sap_loob", "#15100E", .95)): kulay(k, h, r)
    g = X.Geo(seed); _sapatos1(g, uri, 1, agwat / 2, 0, 3); _sapatos1(g, uri, -1, -agwat / 2, .008, -4); return g.done("Sapatos_" + uri, coll, (x, y, z), (0, 0, hd), sharp=50)


# --- three quick throws -------------------------------------------------------------------------------------------------------------------

def gansa(coll, e, ulo, leeg=None, pakpak=0.0):
    """A goose that faces -x, its feet on the ground at the origin. ulo: (x, z) of the head over time, seen from the feet; returns dict(ulo=..., ibaba=...):
    the head and the lower half of the beak turn by shots."""
    for k, h, r in (("gansa_puti", "#F7F4EC", .8), ("gansa_tuka", "#F08A1E", .4)): kulay(k, h, r)
    kulay("itim_mata", "#120E0E", .15); g = X.Geo(71); g.ball(.06, 0, .30, .46, .27, .27, "gansa_puti", 4, ry=-10); g.ball(-.10, 0, .345, .20, .19, .22, "gansa_puti", 3); [g.ball(.29 + .03 * k, 0, .345 + .022 * k, .17, .13 - .02 * k, .055, "gansa_puti", 3, ry=-32) for k in range(3)]
    for s in (-1, 1): g.tube([(.05, s * .055, .20), (.055, s * .06, .11), (.045, s * .06, .02)], [.022, .013, .013], "gansa_tuka", 8); [g.tube([(.045, s * .06, .018), (-.035, s * .06 + d, .010)], [.012, .007], "gansa_tuka", 7) for d in (-.034, 0, .034)]; g.ball(-.002, s * .06, .010, .085, .075, .014, "gansa_tuka", 2)
    o = g.done("Gansa", coll, sharp=None); W_ = []
    for s in (-1, 1):                                                           # wings half open
        g = X.Geo(72); u = np.linspace(0, 1, 13); v = np.linspace(-1, 1, 9); P = np.stack([np.stack([.30 * u ** 1.0 + .03 * v * 0 + .10 * (v + .2) * (1 - u * .5), s * (.02 + .20 * u ** .8), .16 * np.sin(u * 2.2) + .012 * (1 - v ** 2)], -1) for v in v], 1); [g.add(X.s_grid(P + [0, 0, k], None, k > 0), "gansa_puti") for k in (0, .016)]; [g.ball(.12 + .055 * j, s * (.10 + .03 * j), .12 + .004 * j, .16, .035, .022, "gansa_puti", 2, rz=s * 20) for j in range(4)]; w = g.done("Gansa_pakpak", coll, (-.03, s * .10, .37), sharp=None); w.parent = o; W_.append(w)
    K = 22; q = np.linspace(0, 1, K); C = np.empty((e.N, K, 3)); hx, hz = (np.broadcast_to(np.asarray(v, float), (e.N,)) for v in ulo)
    for n in range(e.N): p0, p3 = A3(-.13, 0, .36), A3(hx[n], 0, hz[n]); p1, p2 = p0 + A3(-.08, 0, .16), p3 + A3(.16, 0, .02); C[n] = ((1 - q) ** 3)[:, None] * p0 + (3 * q * (1 - q) ** 2)[:, None] * p1 + (3 * q * q * (1 - q))[:, None] * p2 + (q ** 3)[:, None] * p3
    sg = 14; r = np.interp(q, [0, .25, 1], [.075, .046, .040]); A = []
    for n in range(e.N):
        T_ = unit(np.gradient(C[n], axis=0)); sd = np.tile(A3(0, 1.0, 0), (K, 1)); u2 = np.cross(T_, sd); a = np.linspace(0, 2 * math.pi, sg, endpoint=False); A.append((C[n][:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * sd[:, None] + np.sin(a)[None, :, None] * u2[:, None])).reshape(-1, 3))
    F = [(i * sg + j, i * sg + (j + 1) % sg, (i + 1) * sg + (j + 1) % sg, (i + 1) * sg + j) for i in range(K - 1) for j in range(sg)]; g = X.Geo(73); g.add((A[0], F, [np.zeros((4, 2))] * len(F)), "gansa_puti"); nk = g.done("Gansa_leeg", coll, sharp=None); nk.parent = o; e.hugis(nk, np.stack(A))
    h = X.empty("Gansa_ulo", coll, parent=o); g = X.Geo(74); g.ball(-.03, 0, .012, .125, .092, .092, "gansa_puti", 4); g.ball(-.115, 0, .012, .115, .056, .034, "gansa_tuka", 3); [g.ball(-.055, s * .038, .030, .030, .022, .036, "ahas_puti2", 3) for s in (-1, 1)]; [g.ball(-.062, s * .047, .031, .015, .012, .021, "itim_mata", 2) for s in (-1, 1)]; kulay("ahas_puti2", "#FFFFFF", .15); g.done("Gansa_bungo", coll, parent=h, sharp=None)
    g = X.Geo(75); g.ball(-.045, 0, 0, .105, .048, .022, "gansa_tuka", 3); j = g.done("Gansa_ibaba", coll, (-.060, 0, -.006), parent=h, sharp=None); e.bakas(h, np.stack([hx, 0 * hx, hz], 1)); return dict(lahat=o, ulo=h, ibaba=j, pakpak=W_)


def paso(coll):
    """A flower pot; its foot on z = 0."""
    kulay("paso", "#C4633A", .75); kulay("lupa_paso", "#4A3020", .95); kulay("talulot", "#E8325A", .5); kulay("tangkay", "#3E8A36", .5); kulay("gitna_bulaklak", "#FFC93C", .5); g = X.Geo(76); g.lathe([(0, 0), (.062, 0), (.084, .115), (.096, .116), (.098, .148), (.086, .149), (.080, .128), (0, .128)], "paso", seg=36); g.lathe([(0, .134), (.081, .130)], "lupa_paso", seg=26, cap0=False, cap1=False)
    for i, (a, h, b) in enumerate(((0, .20, .03), (2.1, .15, .07), (4.0, .17, .06))):
        t = A3(b * math.cos(a), b * math.sin(a), .13 + h); g.tube([(.01 * math.cos(a), .01 * math.sin(a), .12), tuple(t * [.6, .6, .7]), tuple(t)], .0055, "tangkay", 7); [g.ball(t[0] + .032 * math.cos(q), t[1] + .032 * math.sin(q) * .5 - .01, t[2] + .032 * math.sin(q), .040, .020, .040, "talulot", 2) for q in np.arange(0, 6.2, 1.05)]; g.ball(t[0], t[1] - .018, t[2], .030, .022, .030, "gitna_bulaklak", 2); [g.ball(t[0] * .7 + s * .035, t[1] * .7, .13 + h * .42, .080, .034, .014, "tangkay", 2, ry=s * -35) for s in (-1, 1)]
    return g.done("Paso", coll, sharp=45)


def bisikleta(coll, r=.215):
    """A child's bicycle that faces -y. Returns dict(kuwadro, harap, likod): the two wheels turn about x. The saddle is at (0, .13, .545), the grips at (+-.19, -.27, .70)."""
    for k, h, q in (("bis_pula", "#D42F2F", .3), ("bis_goma", "#1B1A1C", .8), ("bis_bakal", "#C9CDD2", .3), ("bis_upuan", "#2A2526", .5), ("bis_dilaw", "#F6BE2C", .5)): kulay(k, h, q)
    ya, yb = -.36, .36; g = X.Geo(77); T_ = lambda *P, r=.0145, m="bis_pula": g.tube([tuple(p) for p in P], r, m, 10)  # noqa: E731
    bb, st, hd1, hd2 = (0, .06, .20), (0, .135, .47), (0, -.235, .50), (0, -.255, .40); T_(bb, (0, .14, .52)); T_(st, hd1); T_(bb, hd2, r=.017); T_((0, -.225, .56), hd2, r=.018); T_((0, -.215, .64), (0, -.225, .55), m="bis_bakal", r=.011)
    for s in (-1, 1): T_((s * .012, .128, .44), (s * .042, yb, r), r=.0095); T_((s * .012, .06, .20), (s * .042, yb, r), r=.0095); T_((s * .030, -.262, .40), (s * .040, ya, r), r=.012)
    g.ball(0, -.262, .40, .085, .040, .036, "bis_pula", 2); T_((-.20, -.255, .695), (-.13, -.235, .69), (-.05, -.215, .64), (.05, -.215, .64), (.13, -.235, .69), (.20, -.255, .695), r=.011, m="bis_bakal"); [T_((s * .205, -.257, .695), (s * .13, -.236, .69), r=.0165, m="bis_goma") for s in (-1, 1)]
    g.ball(0, .16, .545, .135, .20, .055, "bis_upuan", 3); g.ball(0, .06, .548, .060, .14, .040, "bis_upuan", 2); g.cyl(0, .06, .185, .215, .045, "bis_bakal", 18, ry=90); T_((-.10, .10, .13), (.10, .02, .27), r=.009, m="bis_bakal"); [g.cbox(s * .115, .06 + s * -.045, .20 + s * .075, .07, .050, .018, "bis_goma", .006, 2) for s in (-1, 1)]; [g.ball(s * .20, -.262, .695, .05, .05, .05, "bis_dilaw", 2) for s in (-1, 1)]
    k = g.done("Bisikleta", coll, sharp=40); W_ = []
    for y in (ya, yb):
        g = X.Geo(78); a = np.linspace(0, 2 * math.pi, 40, endpoint=False); g.tube([(0, (r - .022) * math.cos(t), (r - .022) * math.sin(t)) for t in a], .0225, "bis_goma", 12, closed=True); g.tube([(0, (r - .046) * math.cos(t), (r - .046) * math.sin(t)) for t in a], .011, "bis_bakal", 10, closed=True); g.cyl(0, 0, -.034, .034, .018, "bis_bakal", 14, ry=90); [g.tube([(.010 * (-1) ** i, 0, 0), (0, (r - .05) * math.cos(t), (r - .05) * math.sin(t))], .0032, "bis_bakal", 6) for i, t in enumerate(np.arange(0, 6.28, .5236))]; W_.append(g.done("Gulong", coll, (0, y, r), parent=k, sharp=40))
    return dict(kuwadro=k, harap=W_[0], likod=W_[1])


def tisa(coll):
    """A stick of chalk along +y, its writing end at the origin."""
    kulay("tisa_piraso", "#FBF8F0", .95); g = X.Geo(79); g.tube([(0, 0, 0), (0, .058, 0)], [.0055, .0062], "tisa_piraso", 12); return g.done("Tisa", coll, sharp=40)
