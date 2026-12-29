"""bakuran.py: the yard of Nanay's house. Chunky toy shapes with real surfaces: earth, grass that grows in from the edges, a house with a tin
roof and a porch, the wall where the children keep their tally, the aratiles tree, coconut palms, a washing line, plants in old cans, a bamboo
fence, hills in the haze, a sky with real scattering and volumetric clouds. The house looks towards -y; the open ground lies before it.

  materials(); B = build(coll, sc)          B holds places that shots need (B["pader"], B["puno"], ...)
Metres. Leaves and grass are instances (Geometry Nodes), so the yard stays light."""
import math

import bpy
import numpy as np
from mathutils import Vector

import kit as X
import laruan as L
import look

D = bpy.data
BAHAY = dict(x0=-5.4, x1=-.4, y0=3.0, y1=7.6, h=2.75)                          # the walls of the house
PADER = dict(x0=1.5, x1=7.2, y=6.0, h=1.75)                                    # the tally wall
PUNO = (3.7, 3.5)                                                              # the aratiles tree
NIYOG = ((-9.6, 6.2, 7.4, 1.1), (-7.6, 10.4, 8.6, -1.2), (8.6, 10.5, 8.2, 1.4), (1.6, 13.5, 8.8, -1.0))


# --- surfaces -----------------------------------------------------------------------------------------------------------------------------

def layo(g, c, dulo=170.0, hangin="#BFDCEB"):
    """The colour of far things drowns in the air."""
    d = X.V(g, g.node("ShaderNodeCameraData").outputs["View Distance"]); q = 1.0 - g.math("EXPONENT", d * (-1.0 / dulo)); return g.mix(q, c, "#000000"), hangin, q * .95


def materials():
    K = X.shader

    def lupa(g):
        p = g.pos(); a, b, f = g.noise(p, .42, 4.0, .55), g.noise(p, 3.1, 5.0, .6), g.noise(p, 34.0, 4.0, .65)
        c = g.mix(g.step(a, .35, .65), "#B27C4C", "#CE9D66"); c = g.mix(g.step(b, .35, .70) * .5, c, "#99683F"); c = g.mix(g.step(f, .58, .72) * .35, c, "#DDB988")
        r = g.mix(g.step(b, .3, .7), "#47842F", "#6FA83E"); r = g.mix(g.step(a, .4, .7) * .5, r, "#8ABB4C"); m = g.step(g.attr("damo") + (b - .5) * .7 + (f - .5) * .25, .42, .58)
        c, e, q = layo(g, g.mix(m, c, r)); g.out(c, .93, g.bump(b * .5 + f * .25 + m * .4, .7, .025), 0, e, q * .75, spec=.15)
    K("lupa", "#B27C4C", lupa)

    def damo(g):
        u, v, _ = g.uv().xyz; r = X.V(g, g.node("ShaderNodeObjectInfo").outputs["Random"]); g.out(g.mix(v, g.mix(r, "#2F6B24", "#4B8A2E"), g.mix(r, "#79B441", "#A9CC5A")), .55, spec=.35, sheen=.2)
    K("damo", "#5E9A38", damo)

    def dahon(a, b, c):
        def f(g):
            u, v, _ = g.uv().xyz; r = X.V(g, g.node("ShaderNodeObjectInfo").outputs["Random"]); k = g.mix(r, a, b); k = g.mix(g.step(r, .82, .95), k, c); rib = g.step(g.abs(u - .5), .06, .02); k = g.mix(rib * .35, k, "#D7E8A0")
            b_ = g.out(k, .42, g.bump(rib, .4, .004), spec=.45, coat=.10); b_.inputs["Subsurface Weight"].default_value = .22; b_.inputs["Subsurface Radius"].default_value = (.4, 1.0, .1); b_.inputs["Subsurface Scale"].default_value = .03
        return f
    K("dahon", "#4E9136", dahon("#2F7A2C", "#5BA63C", "#A6C84A")); K("dahon_dilim", "#24591F", lambda g: g.out(g.mix(g.noise(g.coord(), 6.0, 3.0), "#173F16", "#2C6A25"), .8, spec=.1)); K("dahon_niyog", "#6FA540", dahon("#4F8F33", "#83B548", "#C7C65A")); K("dahon_saging", "#6DB23E", dahon("#57A336", "#86C24C", "#B5CF5A"))
    K("balat_puno", "#7A5C42", lambda g: g.out(g.mix(g.noise(g.stretch(g.coord(), 1, 1, .22), 13.0, 5.0, .65), "#5E4330", "#A07F5E"), .9, g.bump(g.noise(g.stretch(g.coord(), 1, 1, .22), 13.0, 5.0, .65), .9, .02), spec=.15))
    K("niyog_puno", "#A48E72", lambda g: g.out(g.mix(g.step(g.fract(g.uv().xyz[0] / .16), .0, .25), "#6E5A45", g.mix(g.noise(g.coord(), 9.0, 4.0), "#9A8468", "#C2AE90")), .9, g.bump(g.step(g.fract(g.uv().xyz[0] / .16), .0, .25), .8, .015), spec=.15))

    def pinta(h, h2=None, luma=.35):                                            # painted plaster: brushed, a little worn at the foot
        def f(g):
            p = g.pos(); z = p.xyz[2]; a, b, c_ = g.noise(p, .9, 4.0, .6), g.noise(p, 7.0, 5.0, .62), g.noise(p, 90.0, 3.0, .6); k = g.mix(g.step(a, .35, .7) * .55, h, h2 or X_halo(h, "#FFFFFF", .22)); k = g.mix(g.step(z + (b - .5) * .5, .55, .0) * .5, k, "#A88B68"); k = g.mix(g.step(b, .66, .74) * luma, k, X_halo(h, "#6B5F55", .55)); g.out(k, .80, g.bump(b * .35 + c_ * .3, .45, .008), spec=.25)
        return f
    for n, h in (("pinta_melon", "#F0A878"), ("pinta_krema", "#F6E2B8"), ("pinta_asul", "#4C8FC2"), ("pinta_puti", "#F3EEE2"), ("pinta_pula", "#C8483A"), ("semento", "#BDB4A4")): K(n, h, pinta(h))

    def tabla(h):
        def f(g):
            u, v, _ = g.uv().xyz; r = g.rnd(); q = g.vec(u * 1.6 + r * 17.0, v * 15.0 + r * 9.0, 0.0); n = g.noise(q, 1.0, 5.0, .62, .6); k = g.mix(r * .5, h, X_halo(h, "#FFFFFF", .30)); k = g.mix(g.step(n, .45, .72) * .5, k, X_halo(h, "#2A1408", .42)); g.out(k, .68, g.bump(n, .5, .006), spec=.3)
        return f
    for n, h in (("tabla_krema", "#EBCF98"), ("tabla", "#A87548"), ("tabla_dilim", "#6E4A30"), ("tabla_puti", "#EFE6D2")): K(n, h, tabla(h))

    def yero(h):
        def f(g):
            u, v, _ = g.uv().xyz; r = g.rnd(); p = g.pos(); n, s = g.noise(p, 1.1, 5.0, .62), g.noise(g.vec(u * 5.0 + r * 30.0, v * .6, r * 7.0), 1.5, 5.0, .66); k = g.mix(r * .30, h, X_halo(h, "#FFFFFF", .25)); k = g.mix(g.step(n * .6 + s * .5 + r * .1, .62, .80) * .75, k, "#8A4A28"); g.out(k, .46, g.bump(s, .3, .004), metal=.10, spec=.45)
        return f
    for n, h in (("yero_pula", "#B8503A"), ("yero_abo", "#A9AFAE"), ("yero_berde", "#5E9A7A")): K(n, h, yero(h))

    def hollow(g):
        x, y, z = g.coord("Object").xyz; row = g.floor(z / .20); a, b = g.fract(x / .40 + g.math("PINGPONG", row, 1.0) * .5), g.fract(z / .20); e = g.min(g.min(a, 1.0 - a) * 2.0, g.min(b, 1.0 - b)); p = g.pos(); n, f = g.noise(p, 1.3, 5.0, .6), g.noise(p, 60.0, 4.0, .7); w = g.node("ShaderNodeTexWhiteNoise", noise_dimensions="2D"); g.put(w.inputs["Vector"], g.vec(g.floor(x / .40 + g.math("PINGPONG", row, 1.0) * .5), row, 0.0))
        k = g.mix(X.V(g, w.outputs["Value"]) * .5, "#A8A296", "#8C877D"); k = g.mix(g.step(n, .45, .75) * .35, k, "#6F6B62"); k = g.mix(g.step(e, .10, .05), k, "#C9C2B2"); g.out(k, .94, g.bump(g.step(e, .03, .11) * .8 + f * .35, .8, .012), spec=.15)
    K("hollow", "#9C968A", hollow)
    K("kawayan", "#C9AE62", lambda g: g.out(g.mix(g.step(g.abs(g.fract(g.uv().xyz[0] * 3.4) - .5), .46, .49), g.mix(g.rnd() * .7 + g.noise(g.coord(), 5.0, 4.0) * .3, "#D9C077", "#9BA653"), "#7A6432"), .40, g.bump(g.step(g.abs(g.fract(g.uv().xyz[0] * 3.4) - .5), .44, .49), .7, .008), coat=.25))
    for n, h, r in (("lata_pula", "#D8402F", .30), ("lata_asul", "#2F6FB8", .30), ("lata_dilaw", "#F2B632", .30), ("plastik_asul", "#2E86D1", .35), ("plastik_rosas", "#F06C9B", .35), ("banga", "#C06A3E", .75), ("aluminyo", "#C9CCD0", .30)): K(n, h, lambda g, h=h, r=r, n=n: g.out(g.mix(g.noise(g.coord(), 9.0, 4.0) * .3, h, X_halo(h, "#5A3A28", .35)), r, g.bump(g.noise(g.coord(), 45.0, 3.0), .12, .003), metal=.85 if n == "aluminyo" else 0.0, coat=.15))
    K("dilim", "#2A211C", lambda g: g.out("#1E1713", .95, spec=.05)); K("salamin_bintana", "#8FB9C9", lambda g: g.out("#6E98A8", .08, spec=.6, coat=.5)); K("tubig_batya", "#BFE3EE", lambda g: g.out("#A9D5E2", .06, g.bump(g.noise(g.coord(), 9.0, 3.0), .25, .01), spec=.7, coat=.6)); K("bula_sabon", "#FFFFFF", lambda g: g.out("#FFFFFF", .35, spec=.5, sheen=.5))
    K("bulaklak_pula", "#E23A4A", lambda g: g.out(g.mix(g.uv().xyz[1], "#B21E3A", "#FF5A5E"), .5, spec=.3, sheen=.3)); K("aratiles", "#D42F35", lambda g: g.out("#D42F35", .28, spec=.5, coat=.4)); K("buko", "#7FA03E", lambda g: g.out(g.mix(g.noise(g.coord(), 3.0, 3.0), "#6C9434", "#B49A4A"), .45, spec=.4)); K("tali", "#D8CBB0", lambda g: g.out("#D8CBB0", .8))
    lab = [("puti", "#F4F1EA"), ("pula", "#D9483B"), ("asul", "#3E78B8"), ("dilaw", "#F2C044"), ("rosas", "#EE8FB0"), ("berde", "#58A06A")]
    for n, h in lab: K("labada_" + n, h, lambda g, h=h: g.out(g.mix(g.noise(g.uv(), 4.0, 4.0) * .3, h, X_halo(h, "#5A5550", .3)), .88, g.bump(g.noise(g.uv(), 8.0, 5.0), .45, .01), spec=.15, sheen=.3))

    def bundok(g):
        p = g.pos(); n = g.noise(p, .05, 6.0, .6); c, e, q = layo(g, g.mix(g.step(n, .35, .65), "#3F7A3A", "#7BA653"), 120.0, "#A9CDE4"); g.out(c, .95, None, 0, e, q * .8, spec=.05)
    K("bundok", "#7FA98C", bundok)
    K("kurtina", "#F7D9C0", lambda g: g.out(g.mix(g.step(g.voronoi(g.vec(g.uv().xyz[0] * 9.0, g.uv().xyz[1] * 9.0, 0.0), 1.0), .30, .24), "#F4E3CF", "#E8697F"), .85, spec=.15, sheen=.3))


X_halo = L.halo


# --- plants -------------------------------------------------------------------------------------------------------------------------------

def dahon_mesh(name, w, h, mat, tiklop=.22, kurba=.25, n=5):
    """One leaf in the xy plane, its stalk at the origin, pointing to +y, its upper side to +z."""
    t = np.linspace(0, 1, n + 1); q = w / 2 * np.sin(np.clip(t * .94 + .04, 0, 1) * math.pi) ** .75; z = -kurba * h * t ** 2
    P = np.stack([np.stack([-q, t * h, z + q * tiklop], 1), np.stack([0 * q, t * h, z], 1), np.stack([q, t * h, z + q * tiklop], 1)], 1); uv = np.stack(np.meshgrid(t, [0, .5, 1], indexing="ij"), -1)[..., ::-1]
    g = X.Geo(1); g.add(X.s_grid(P, uv, True), mat); return D.objects.new(name, g.mesh(name, None))


def tukal(name, seed, n=8, h=(.10, .22)):
    """A tuft of grass: broad soft blades."""
    r = np.random.default_rng(seed); g = X.Geo(seed)
    for _ in range(n):
        a, H_, b, w = r.random() * 6.28, r.uniform(*h), r.uniform(.03, .11), r.uniform(.007, .012); t = np.linspace(0, 1, 5); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); o = d * r.uniform(0, .035)
        c = o + d * (b * t ** 1.8)[:, None] + np.array([0, 0, 1]) * (H_ * t * (1 - .12 * t))[:, None]; q = (w * (1 - t ** 2.2) + .0012)[:, None]; P = np.stack([c - s * q, c + s * q], 1); g.add(X.s_grid(P, np.stack(np.meshgrid(t, [0, 1], indexing="ij"), -1)[..., ::-1]), "damo")
    return D.objects.new(name, g.mesh(name, None))


def lagay(name, ob, protos, density, seed=1, scale=(.8, 1.2), hilig=(.1, .9), attr=None, keep=True, patayo=False):
    """Instances of protos over ob, standing out along its surface (patayo: straight up), each leaning by hilig (radians) to a random side.
    attr: a number on the points that thins them out."""
    def build(g, geo):
        d = g.node("GeometryNodeDistributePointsOnFaces"); g.put(d.inputs["Mesh"], geo); d.inputs["Seed"].default_value = seed
        if attr:
            a = g.node("GeometryNodeInputNamedAttribute", data_type="FLOAT"); a.inputs["Name"].default_value = attr; f = X.V(g, next(s for s in a.outputs if s.type == "VALUE")); g.put(d.inputs["Density"], g.step(f, .45, .75) * density)
        else: d.inputs["Density"].default_value = density
        iop = g.node("GeometryNodeInstanceOnPoints"); g.put(iop.inputs["Points"], d.outputs["Points"]); look._pick(g, iop, protos, seed + 1)
        rr = g.node("FunctionNodeRandomValue", data_type="FLOAT_VECTOR"); look._sock(rr, "Min", "VECTOR").default_value, look._sock(rr, "Max", "VECTOR").default_value = (hilig[0], -.35, 0), (hilig[1], .35, 6.283); rr.inputs["Seed"].default_value = seed + 2; e = look._sock(rr, "Value", "VECTOR", True)
        if patayo: g.put(iop.inputs["Rotation"], e)
        else:
            q = g.node("FunctionNodeRotateRotation"); q.rotation_space = "LOCAL"; g.put(q.inputs[0], d.outputs["Rotation"]); g.put(q.inputs[1], e); g.put(iop.inputs["Rotation"], q.outputs[0])
        rs = g.node("FunctionNodeRandomValue", data_type="FLOAT"); look._sock(rs, "Min", "VALUE").default_value, look._sock(rs, "Max", "VALUE").default_value = scale; rs.inputs["Seed"].default_value = seed + 3; g.put(iop.inputs["Scale"], look._sock(rs, "Value", "VALUE", True))
        if not keep: return X.V(g, iop.outputs["Instances"])
        j = g.node("GeometryNodeJoinGeometry"); g.nt.links.new(iop.outputs["Instances"], j.inputs[0]); g.put(j.inputs[0], geo); return X.V(g, j.outputs[0])
    X.geometry_nodes(ob, "Lagay_" + name, build); ob["no_bevel"] = True; return ob


def yungib(name, coll, blobs, mat="dahon_dilim", seed=1, sub=3, gaspang=.16):
    """The inside of a crown: soft lumps the leaves stand on."""
    g = X.Geo(seed); V, F, _ = X.s_ball(sub)
    for i, (x, y, z, a, b, c) in enumerate(blobs):
        k = 1 + gaspang * X.perlin(V[:, 0] * 2.2 + i * 7.1 + V[:, 2] * 1.3, V[:, 1] * 2.2 - i * 3.7 + V[:, 2], seed + i); g.add((V * k[:, None] * [a, b, c] + [x, y, z], F, [np.zeros((len(f), 2)) for f in F]), mat)
    return g.done(name, coll, sharp=None)


def sanga(g, a, b, r0, r1, mat="balat_puno", baluktot=.12, seed=1, n=9):
    """A crooked branch from a to b."""
    r = np.random.default_rng(seed); a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, n); w = np.cumsum(r.normal(0, 1, (n, 3)), 0); w = (w - w[0] - (w[-1] - w[0]) * t[:, None]) * baluktot * np.linalg.norm(b - a) / 3
    P = a + (b - a) * t[:, None] + w; g.tube([tuple(p) for p in P], [float(q) for q in r0 + (r1 - r0) * t ** .8], mat, 12); return P


def puno_aratiles(coll, x, y, protos, seed=4):
    """The aratiles tree: a crooked trunk, a branch low enough for a child, flat shady layers of leaves, red berries."""
    g = X.Geo(seed); T = np.array([x, y, 0.0]); tr = sanga(g, T + [0, 0, -.15], T + [.10, .05, 1.75], .20, .145, seed=3, baluktot=.10); top = tr[-1]
    for k, (a, L_, z) in enumerate(((200, 1.75, .95), (320, 1.65, 1.15), (80, 1.7, 1.25), (140, 1.5, 1.75), (20, 1.5, 1.9), (265, 1.55, 1.7))):
        b = top + [math.cos(math.radians(a)) * L_, math.sin(math.radians(a)) * L_, z]; P = sanga(g, top + [0, 0, -.12 * (k % 2)], b, .095, .035, seed=20 + k, baluktot=.22)
        for j in (4, 6): sanga(g, P[j], P[j] + [math.cos(k * 2.1 + j) * .6, math.sin(k * 2.1 + j) * .6, .45], .035, .014, seed=40 + 7 * k + j)
    low = sanga(g, tr[5], T + [-1.65, -.35, 1.62], .085, .055, seed=9, baluktot=.12)                            # the branch Buboy climbs on
    g.done("Puno_aratiles", coll, sharp=None); r = np.random.default_rng(seed); B = [(x + .1, y, 3.65, 1.35, 1.3, .62)]
    for k in range(9): a = k * .70 + r.random() * .3; d = 1.25 + .35 * (k % 2); B.append((x + math.cos(a) * d, y + math.sin(a) * d, 3.05 + .42 * (k % 3) + r.uniform(-.1, .1), r.uniform(.72, .95), r.uniform(.72, .95), r.uniform(.36, .48)))
    B.append((low[-1][0] - .05, low[-1][1], low[-1][2] + .10, .42, .40, .26)); o = yungib("Dahon_aratiles", coll, B, seed=seed); lagay("aratiles", o, protos, 165.0, seed, (.75, 1.25), (.15, .95)); g = X.Geo(seed + 1)
    for k in range(46): bx, by, bz, ra, rb, rc = B[int(r.integers(1, len(B)))]; a = r.random() * 6.28; g.ball(bx + math.cos(a) * ra * .95, by + math.sin(a) * rb * .95, bz - rc * r.uniform(.4, .95) - .05, .05, .05, .055, "aratiles", 2)
    g.done("Bunga_aratiles", coll, sharp=None); return dict(sanga=low, tuktok=top)


def niyog(coll, x, y, h, bend, seed):
    """A coconut palm: a ringed trunk, feathered fronds of broad blades, nuts."""
    r = np.random.default_rng(seed); g = X.Geo(seed); t = np.linspace(0, 1, 24); tr = np.stack([bend * t ** 1.7, .25 * bend * np.sin(t * 2.2), h * t], 1); top = tr[-1]; g.tube([tuple(q) for q in tr], [float(.19 - .075 * u + .05 * math.exp(-u * 14)) for u in t], "niyog_puno", 16)
    for k in range(6): a = k * 1.05 + .3; g.ball(top[0] + .24 * math.cos(a), top[1] + .24 * math.sin(a), top[2] - .20 - .08 * (k % 2), .27, .27, .31, "buko", 3)
    for k in range(19):
        a, e, L_ = 2.4 * k + r.random() * .3, math.radians(np.interp(k, [0, 18], [68, -14]) + r.uniform(-6, 6)), r.uniform(2.3, 2.9); n = 25; u = np.linspace(0, 1, n); d = np.array([math.cos(a), math.sin(a), 0]); sd = np.array([-d[1], d[0], 0])
        rib = top + d * (L_ * np.cos(e) * u + .10)[:, None] + np.array([0, 0, 1]) * (L_ * (math.sin(e) * u - .66 * u ** 2.2))[:, None]; g.tube([tuple(q) for q in rib[::3]], [float(q) for q in np.linspace(.034, .008, len(rib[::3]))], "dahon_niyog", 6); tg = np.gradient(rib, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
        for sg in (-1, 1):
            l = .62 * np.sin(np.clip(u * .90 + .12, 0, 1) * math.pi) ** .55; tip = rib + sg * sd * (l * .82)[:, None] + tg * (l * .46)[:, None] - np.array([0, 0, 1]) * (l * r.uniform(.28, .48, n))[:, None]; w = tg * .040; mid = (rib + tip) / 2 + np.array([0, 0, .04]); V = np.stack([rib - w * .8, rib + w * .8, mid + w, mid - w, tip], 1).reshape(-1, 3)
            F = [f for i in range(2, n) for f in ((5 * i, 5 * i + 1, 5 * i + 2, 5 * i + 3), (5 * i + 3, 5 * i + 2, 5 * i + 4))]; g.add((V, F, [np.array(q) for i in range(2, n) for q in (((0, 0), (1, 0), (1, .5), (0, .5)), ((0, .5), (1, .5), (.5, 1)))]), "dahon_niyog")
    return g.done(f"Niyog_{seed}", coll, (x, y, -.05), sharp=60)


def saging(coll, x, y, h, seed):
    """A banana plant: a thick soft stem and broad torn leaves."""
    r = np.random.default_rng(seed); g = X.Geo(seed); g.tube([(0, 0, -.1), (.02, .01, h * .5), (0, .03, h)], [.15, .13, .08], "dahon_saging", 14)
    for k in range(9):
        a, e, L_ = 2.4 * k + r.random() * .5, math.radians(r.uniform(30, 78)), r.uniform(1.5, 2.2); n = 40; u = np.linspace(0, 1, n); d = np.array([math.cos(a), math.sin(a), 0]); sd = np.array([-d[1], d[0], 0]); rib = np.array([0, 0, h - .05]) + d * (L_ * math.cos(e) * u + .25 * u ** 2)[:, None] + np.array([0, 0, 1]) * (L_ * (math.sin(e) * u - .95 * u ** 2.2))[:, None]
        g.tube([tuple(q) for q in rib[::3]], [float(q) for q in np.linspace(.028, .006, len(rib[::3]))], "dahon_saging", 6); wd = .32 * np.sin(np.clip((u - .12) / .88, 0, 1) ** .7 * math.pi) ** .6
        for sg in (-1, 1):
            i = 4
            while i < n - 1:                                                    # torn along the veins into strips
                j = min(n - 1, i + int(r.integers(5, 12))); s = slice(i, j + 1); dr = r.uniform(.10, .45); q5 = np.linspace(0, 1, 5); P = np.stack([rib[s] + sg * sd * (wd[s] * q)[:, None] - np.array([0, 0, 1]) * (wd[s] * q ** 1.6 * dr)[:, None] - d * (.03 * q * (np.linspace(0, 1, j + 1 - i) - .5))[:, None] for q in q5], 1)
                g.add(X.s_grid(P, np.stack(np.meshgrid(u[s], .5 + sg * q5 / 2, indexing="ij"), -1)[..., ::-1]), "dahon_saging"); i = j
    return g.done(f"Saging_{seed}", coll, (x, y, 0), sharp=None)


# --- the house and what people put round it ------------------------------------------------------------------------------------------------

def alon_yero(g, x0, x1, eave, ridge, mat, seed=1, alon=.145, taas=.020):
    """A slope of corrugated sheets from the eave to the ridge, both (y, z): big round waves, every sheet a little askew."""
    r = np.random.default_rng(seed); (y0, z0), (y1, z1) = eave, ridge; L_ = math.hypot(y1 - y0, z1 - z0); dy, dz = (y1 - y0) / L_, (z1 - z0) / L_; nr = np.array([0, -dz, dy]) * (1 if dy > 0 else -1); nx = max(1, round((x1 - x0) / .87)); w = (x1 - x0) / nx
    for i in range(nx):
        a, b = x0 + i * w - .05, x0 + (i + 1) * w + .05; u, v = np.linspace(a, b, int((b - a) / alon * 8) + 1), np.linspace(r.uniform(-.06, .05), L_, 6); U, W = np.meshgrid(u, v, indexing="ij"); P = np.stack([U + r.normal(0, .004) * W, y0 + dy * W, z0 + dz * W], -1) + nr * (.010 + .012 * (i % 2) + taas * np.sin(U * (6.2832 / alon)))[..., None]
        for k in (0, -.012): g.add(X.s_grid(P + nr * k, np.stack([U, W], -1), (dy < 0) != (k < 0)), mat)


def lata(g, x, y, z, seed, uri=0):
    """A plant in an old can or a clay pot."""
    r = np.random.default_rng(seed); m = ("lata_pula", "lata_asul", "lata_dilaw", "banga")[seed % 4]; h = r.uniform(.18, .26); q = r.uniform(.095, .125); at = X.at(x, y, z)
    if m == "banga": g.lathe([(q * .72, 0), (q, h * .85), (q * 1.12, h * .86), (q * 1.12, h), (q * .95, h), (q * .9, h * .8), (0, h * .8)], m, at, 24)
    else: g.lathe([(q, 0), (q * 1.03, .008), (q, .018), (q, h - .018), (q * 1.03, h - .008), (q, h), (q * .92, h), (q * .92, h - .03), (0, h - .03)], m, at, 24)
    n = 9 if uri == 0 else 16
    for k in range(n):
        a = k * 2.4; t = np.linspace(0, 1, 7); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0])
        if uri == 0: H_, b, w = r.uniform(.30, .48), r.uniform(.02, .10), .026                                       # snake plant: stiff blades
        else: H_, b, w = r.uniform(.12, .34), r.uniform(.14, .26), .040
        c = d * (.03 + b * t ** 1.7)[:, None] + np.array([0, 0, 1]) * (h - .03 + H_ * (t - (.45 if uri else .0) * t ** 2.4))[:, None]; q_ = (w * np.sin(np.clip(t * .82 + .18, 0, 1) * math.pi) ** .6 + .001)[:, None]
        P = np.stack([c - s * q_, c + np.array([0, 0, -.006]), c + s * q_], 1) + [x, y, z]; g.add(X.s_grid(P, np.stack(np.meshgrid(t, [0, .5, 1], indexing="ij"), -1)[..., ::-1]), "dahon_saging" if uri == 0 else "dahon")


def bahay(coll):
    """The house: melon-coloured blocks below, cream planks above, a tin roof, a porch with posts, a door with a curtain, a window."""
    b = BAHAY; x0, x1, y0, y1, h = b["x0"], b["x1"], b["y0"], b["y1"], b["h"]; g = X.Geo(5); r = np.random.default_rng(5); z1 = 1.28; dx, wx = -1.45, -3.75
    g.box(x0 - .10, y0 - 1.75, -.30, x1 + .10, y1 + .1, .16, "semento", .03, 2); g.box(dx - .75, y0 - 2.15, -.3, dx + .75, y0 - 1.7, .08, "semento", .03, 2)
    g.box(x0, y0, .10, dx - .52, y0 + .16, z1, "pinta_melon", .02, 2); g.box(dx + .52, y0, .10, x1, y0 + .16, z1, "pinta_melon", .02, 2); g.box(x0, y0, .10, x0 + .16, y1, z1, "pinta_melon", .02, 2); g.box(x1 - .16, y0, .10, x1, y1, z1, "pinta_melon", .02, 2); g.box(x0, y1 - .16, .1, x1, y1, z1, "pinta_melon")
    g.box(x0 - .03, y0 - .03, z1 - .02, dx - .52, y0 + .10, z1 + .07, "tabla_puti", .012, 2); g.box(dx + .52, y0 - .03, z1 - .02, x1 + .03, y0 + .10, z1 + .07, "tabla_puti", .012, 2)

    def hilera(a, c, z0, zt, gap=None):                                         # upright planks along the front
        n = round((c - a) / .215); w = (c - a) / n
        for i in range(n):
            u = a + i * w; q = (u + w / 2 - gap[0]) if gap else 9
            if gap and abs(q) < gap[1]:
                g.box(u + .004, y0 + .015, z0, u + w - .004, y0 + .06, gap[2], "tabla_krema", .008, 2); g.box(u + .004, y0 + .015, gap[3], u + w - .004, y0 + .06, zt, "tabla_krema", .008, 2)
            else: g.box(u + .004, y0 + .015 + r.uniform(-.004, .004), z0, u + w - .004, y0 + .06, zt, "tabla_krema", .008, 2)
    hilera(x0, dx - .52, z1 + .05, h, (wx, .74, 1.34, 2.36)); hilera(dx + .52, x1, z1 + .05, h); hilera(dx - .52, dx + .52, 2.26, h); g.box(x0, y1 - .06, z1, x1, y1, h, "tabla_krema")
    for x in (x0 + .03, x1 - .03):                                              # and along the sides, up into the gable
        n = 21; w = (y1 - y0 - .06) / n
        for i in range(n): y = y0 + .06 + (i + .5) * w; t_ = h + 1.20 * (1 - abs(2 * (y - y0) / (y1 - y0) - 1)) - .02; g.cbox(x + r.uniform(-.004, .004), y, (z1 + t_) / 2, .05, w - .008, t_ - z1, "tabla_krema", .008, 2)
    for x in (dx - .56, dx + .56): g.box(x - .055, y0 - .05, .16, x + .055, y0 + .12, 2.30, "tabla_puti", .014, 2)
    g.box(dx - .64, y0 - .05, 2.22, dx + .64, y0 + .12, 2.34, "tabla_puti", .014, 2); g.box(dx - .60, y0 + .5, .1, dx + .60, y0 + .54, 2.3, "dilim")
    for x in (wx - .80, wx + .80): g.box(x - .05, y0 - .05, 1.28, x + .05, y0 + .10, 2.42, "tabla_puti", .014, 2)
    for z in (1.30, 2.40): g.box(wx - .88, y0 - .07, z - .05, wx + .88, y0 + .10, z + .05, "tabla_puti", .014, 2)
    g.box(wx - .02, y0 - .02, 1.3, wx + .02, y0 + .06, 2.4, "tabla_puti", .008, 2); g.box(wx - .8, y0 + .40, 1.2, wx + .8, y0 + .44, 2.4, "dilim")
    for s_ in (-1, 1):                                                          # curtains tied to the sides
        U, W = np.meshgrid(np.linspace(0, 1, 25), np.linspace(0, 1, 13), indexing="ij"); wd = .74 * (1 - .52 * np.sin(np.clip(W * 1.25, 0, 1) * math.pi / 2)); P = np.stack([wx + s_ * (.78 - U * wd), y0 + .16 + .028 * np.sin(U * 26), 2.36 - W * 1.02], -1); g.add(X.s_grid(P, np.stack([U * .8, W], -1)), "kurtina")
    U, W = np.meshgrid(np.linspace(0, 1, 33), np.linspace(0, 1, 15), indexing="ij"); P = np.stack([dx - .50 + U * (.98 - .34 * np.sin(np.clip(W * 1.2, 0, 1) * math.pi / 2)), y0 + .14 + .034 * np.sin(U * 32), 2.22 - W * 1.92], -1); g.add(X.s_grid(P, np.stack([U * 1.0, W * 1.9], -1)), "kurtina")
    # the roof, and the porch under its own lower slope
    ym = (y0 + y1) / 2; alon_yero(g, x0 - .45, x1 + .45, (y0 - .45, h - .08), (ym, h + 1.25), "yero_pula", 3); alon_yero(g, x0 - .45, x1 + .45, (y1 + .45, h - .08), (ym, h + 1.25), "yero_pula", 4); g.pole((x0 - .47, ym, h + 1.28), (x1 + .47, ym, h + 1.28), .09, "yero_pula", 12)
    alon_yero(g, x0 - .30, x1 + .30, (y0 - 1.95, 2.22), (y0 + .02, 2.66), "yero_abo", 6); g.box(x0 - .1, y0 - 1.72, 2.08, x1 + .1, y0 - 1.60, 2.20, "tabla", .012, 2)
    for x in (x0 + .05, dx - .95, x1 - .05): g.box(x - .06, y0 - 1.72, .1, x + .06, y0 - 1.60, 2.10, "tabla", .016, 2)
    g.box(x0 + .55, y0 - .62, .50, x0 + 1.25, y0 - .16, .56, "tabla", .014, 2); [g.box(x - .03, y - .03, .12, x + .03, y + .03, .52, "tabla", .008, 2) for x in (x0 + .62, x0 + 1.18) for y in (y0 - .55, y0 - .22)]
    for k, (x, y, z) in enumerate(((x0 + .30, y0 - 1.42, .16), (x0 + .68, y0 - 1.50, .16), (dx - 1.35, y0 - 1.48, .16), (x1 - .32, y0 - 1.45, .16), (x1 - .28, y0 - 1.02, .16), (wx - .45, y0 - .16, 1.35), (wx + .42, y0 - .16, 1.35))): lata(g, x, y, z, 11 + k, k % 2)
    g.box(wx - .85, y0 - .30, 1.29, wx + .85, y0 - .04, 1.33, "tabla_puti", .01, 2)
    return g.done("Bahay", coll, sharp=38)


def damit(g, u, w, h, mat, uri, seed=1):
    """A piece of washing that hangs from the line: u its middle, uri: kumot (sheet), kamiseta (shirt), salawal (shorts)."""
    r = np.random.default_rng(seed); n = 33; U, W = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(0, 1, 25), indexing="ij"); hw = np.ones_like(W) * w
    if uri == "kamiseta": hw = w * np.interp(W, [0, .02, .30, .34, 1], [1.0, 1.0, 1.12, .62, .66])
    if uri == "salawal": hw = w * np.interp(W, [0, 1], [.82, 1.0])
    y = .030 * np.sin(U * 15 + r.random() * 6) * (.3 + W) + .02 * np.sin(W * 6 + r.random() * 6); P = np.stack([u + U * hw, y, -W * h], -1); F = X.s_grid(P, np.stack([U * w, W * h], -1)); V, f, uv = F
    if uri == "salawal": keep = [i for i, q in enumerate(f) if not (abs(V[list(q)][:, 0].mean() - u) < .03 * w / .4 and V[list(q)][:, 2].mean() < -.42 * h)]; F = (V, [f[i] for i in keep], [uv[i] for i in keep])
    g.add(F, mat)


def sampayan(coll, a, b, seed=2):
    """A washing line between two places, with a wooden peg on every corner; each piece is an object of its own that can swing."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L_ = np.linalg.norm(d); t = np.linspace(0, 1, 25); sag = .16; line = a + d * t[:, None] - np.array([0, 0, 1]) * (4 * sag * t * (1 - t))[:, None]; g = X.Geo(seed); g.tube([tuple(q) for q in line], .008, "tali", 6); g.done("Sampayan", coll, sharp=None); out = []
    u = .35
    for k, (w, h, m, uri) in enumerate(((.52, .62, "labada_dilaw", "kamiseta"), (.95, 1.05, "labada_puti", "kumot"), (.40, .46, "labada_asul", "salawal"), (.55, .66, "labada_rosas", "kamiseta"), (.90, .95, "labada_berde", "kumot"), (.50, .60, "labada_pula", "kamiseta"))):
        if u + w > L_ - .15: break
        s = (u + w / 2) / L_; p = a + d * s; z = p[2] - 4 * sag * s * (1 - s); g = X.Geo(k); damit(g, 0, w, h, m, uri, k)
        for sg in (-1, 1): g.cbox(sg * w * .38, 0, .012, .018, .028, .075, "tabla", .005, 1)
        o = g.done(f"Labada_{k}", coll, (p[0], p[1], z), sharp=None); o.rotation_euler = (0, 0, math.atan2(d[1], d[0])); X.drive(o, "rotation_euler", f"{.10 + .03 * (k % 3):.3f}*sin(frame*{.085 + .011 * k:.3f}+{k * 1.7:.2f})+.05", 0); out.append(o); u += w + .16
    return out


def tala(coll, n, x, z, laki=.17, pangalan="Tala", lapis="tisa", y=None, hanay_=10):
    """n chalk marks in fives, as children count: four strokes and one across. Returns the object; its shape is one flat drawing before the wall."""
    r = np.random.default_rng(7); g = X.Geo(3); y = PADER["y"] - .012 if y is None else y

    def guhit(a, b, w=.016):
        a, b = np.array(a), np.array(b); t = np.linspace(0, 1, 9); d = b - a; q = np.array([-d[1], d[0]]) / np.linalg.norm(d); c = a + d * t[:, None] + q * (np.cumsum(r.normal(0, .0016, 9)))[:, None]; hw = w / 2 * r.uniform(.78, 1.1, 9); P = np.stack([np.column_stack([c + q * s * hw[:, None], np.full(9, 0.0)])[:, [0, 2, 1]] for s in (-1, 1)], 1); g.add(X.s_grid(P, np.stack(np.meshgrid(t * np.linalg.norm(d), [0, w], indexing="ij"), -1), True), lapis)
    for i in range(n):
        k = i // 5; row, col = k // hanay_, k % hanay_; ox, oz = x + col * laki * 1.42, z - row * laki * 1.45; j = i % 5
        if j < 4: guhit((ox + j * laki * .24 + r.normal(0, .004), oz + r.normal(0, .006)), (ox + j * laki * .24 + r.normal(0, .008), oz - laki + r.normal(0, .008)))
        else: guhit((ox - laki * .12, oz - laki * .78), (ox + laki * .86, oz - laki * .18))
    o = g.done(pangalan, coll, (0, y, 0), sharp=None); o.visible_shadow = False; return o


def pader(coll):
    """The wall of hollow blocks where the tally is kept."""
    X.shader("tisa", "#F6F3EA", lambda g: g.out(g.mix(g.noise(g.pos(), 160.0, 2.0) * .5, "#FFFDF4", "#D5CFC0"), .95, None, 0, "#FFFDF4", .12, g.step(g.noise(g.pos(), 210.0, 3.0, .7), .30, .52)), shadow=False)
    p = PADER; g = X.Geo(8); g.box(0, -.10, -.3, p["x1"] - p["x0"], .10, p["h"], "hollow", .012, 2); g.box(-.04, -.14, p["h"], p["x1"] - p["x0"] + .04, .14, p["h"] + .07, "semento", .014, 2); return g.done("Pader", coll, (p["x0"], p["y"] + .10, 0), sharp=40)


def bakod(coll, pts, seed=3, taas=1.05):
    """A bamboo fence through pts: upright poles of uneven height, two rails, cord at the crossings."""
    r = np.random.default_rng(seed); g = X.Geo(seed)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        L_ = math.hypot(bx - ax, by - ay); n = int(L_ / .165)
        for i in range(n + 1): s = i / n; x, y = ax + (bx - ax) * s, ay + (by - ay) * s; h = taas + r.uniform(-.10, .10); g.pole((x + r.normal(0, .008), y, -.1), (x + r.normal(0, .015), y + r.normal(0, .01), h), r.uniform(.030, .038), "kawayan", 9)
        nx, ny = -(by - ay) / L_ * .06, (bx - ax) / L_ * .06
        for z in (.34, .80): g.pole((ax + nx, ay + ny, z), (bx + nx, by + ny, z + r.normal(0, .02)), .034, "kawayan", 9)
    return g.done(f"Bakod_{seed}", coll, sharp=50)


def halaman(coll, protos, bul, spots, seed=6):
    """Bushes of gumamela: leafy lumps with red flowers."""
    r = np.random.default_rng(seed); B = [(x, y, s * .62, s * .62, s * .55, s * .62) for x, y, s in spots]; o = yungib(f"Halaman_{seed}", coll, B, seed=seed, sub=3, gaspang=.22); lagay(f"halaman_{seed}", o, protos, 190.0, seed + 5, (.55, .95), (.2, 1.0)); f = yungib(f"Bulaklak_{seed}", coll, [(x, y, z, a * 1.10, b * 1.10, c * 1.10) for x, y, z, a, b, c in B], seed=seed); lagay(f"bulaklak_{seed}", f, bul, 4.5, seed + 9, (.8, 1.2), (.0, .5), keep=False); return o


def bulaklak_mesh():
    g = X.Geo(2)
    for k in range(5):
        a = k * 2 * math.pi / 5; t, s = np.linspace(0, 1, 6), np.linspace(-1, 1, 5); T, S = np.meshgrid(t, s, indexing="ij"); w = .030 * np.sin(np.clip(T * .80 + .10, 0, 1) * math.pi) ** .6; x, y, z = T * .062, S * w, .028 * T ** 1.4 + .006 * np.cos(S * 3) - .016 * T ** 4; P = np.stack([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z + .004 * k / 5], -1); g.add(X.s_grid(P, np.stack([S * .5 + .5, T], -1)), "bulaklak_pula")
    g.tube([(0, 0, 0), (.004, 0, .03), (.012, 0, .062)], [.004, .003, .005], "lata_dilaw", 6); return D.objects.new("Bulaklak", g.mesh("Bulaklak", None))


def taas(x, y):
    """The height of the ground."""
    x, y = np.asarray(x, float), np.asarray(y, float); r = np.hypot(x * .8, y + 1.0); return X.fbm(x * .35, y * .35, 3, 4) * .10 * X.smooth(3.0, 8.0, r) + X.smooth(26, 90, np.hypot(x, y)) * (2.0 + 5.0 * X.fbm(x * .02 + 3, y * .02, 5, 3)) * X.smooth(2, 30, y)


def luntian(x, y):
    """Where grass grows: 0 on the trodden ground, 1 outside."""
    x, y = np.asarray(x, float), np.asarray(y, float); n = X.fbm(x * .55, y * .55, 11, 3) * .9; a = np.hypot((x + .3) / 4.4, (y + 1.2) / 5.4) + n * .28; daan = np.hypot((x - 1.0) / 1.5, np.maximum(-y - 4.0, 0) * .02) + n * .3; laba = np.hypot((x + 4.75) / 1.30, (y + 1.62) / .74) + n * .22; return np.clip(np.minimum(X.smooth(.80, 1.12, a), np.where(y < -3.5, X.smooth(.8, 1.25, daan), 1)) * X.smooth(.82, 1.12, laba), 0, 1)


def build(coll, sc, malayo=True, seed=1):
    """The whole yard."""
    B = {}; xs = np.unique(np.concatenate([-np.geomspace(260, 12, 26), np.linspace(-12, 12, 130), np.geomspace(12, 260, 26)])); ys = np.unique(np.concatenate([-np.geomspace(60, 14, 10), np.linspace(-14, 12, 140), np.geomspace(12, 420, 34)])); gx, gy = np.meshgrid(xs, ys, indexing="ij"); lup = X.terrain("Lupa", coll, xs, ys, taas(gx, gy), "lupa", {"damo": luntian(gx, gy)}); lup["no_bevel"] = True
    D_ = look.prototypes("Mga_dahon", [dahon_mesh(f"Dahon_{i}", w, h, "dahon", k, q) for i, (w, h, k, q) in enumerate(((.075, .150, .25, .20), (.085, .135, .15, .30), (.065, .165, .30, .25)))]); T_ = look.prototypes("Mga_tukal", [tukal(f"Tukal_{i}", i + 3) for i in range(5)]); F_ = look.prototypes("Mga_bulaklak", [bulaklak_mesh()])
    xs, ys = np.linspace(-13, 13, 105), np.linspace(-9.5, 15, 99); gx, gy = np.meshgrid(xs, ys, indexing="ij"); m = luntian(gx, gy); b = BAHAY; m = np.where((gx > b["x0"] - .15) & (gx < b["x1"] + .15) & (gy > b["y0"] - 1.8) & (gy < b["y1"] + .15), 0, m)
    d = X.terrain("Damuhan", coll, xs, ys, taas(gx, gy), "lupa", {"damo": m}); lagay("damo", d, T_, 62.0, 5, (.7, 1.45), (0, .22), "damo", keep=False, patayo=True); B["damo"] = d
    bahay(coll); pader(coll); B["puno"] = puno_aratiles(coll, *PUNO, D_)
    for k, (x, y, h, q) in enumerate(NIYOG): niyog(coll, x, y, h, q, 60 + k)
    for k, (x, y, h) in enumerate(((5.2, 8.6, 2.3), (7.4, 8.0, 2.0), (-7.4, 7.8, 2.2), (3.4, 9.4, 2.5), (-6.6, 5.6, 1.7))): saging(coll, x, y, h, 80 + k)
    B["labada"] = sampayan(coll, (-5.35, 1.30, 2.02), (-8.7, -2.1, 2.05)); g = X.Geo(12); g.pole((-8.72, -2.12, -.1), (-8.70, -2.10, 2.25), .045, "kawayan", 10); g.done("Tukod", coll, sharp=50)
    bakod(coll, [(-10.5, -5.0), (-10.2, 3.6)], 3); bakod(coll, [(7.6, 5.6), (9.4, 1.0), (9.8, -4.5)], 4); halaman(coll, D_, F_, ((-9.4, 2.4, .85), (-9.8, .9, .70), (-6.3, 3.2, .75), (.45, 6.0, .80), (.95, 6.35, .95), (8.0, 4.4, .90), (8.7, 3.0, .75), (9.1, 1.4, .85), (7.4, 5.2, .7)), 6)
    g = X.Geo(13); mx, my = 2.35, 2.15; at = X.at(mx, my, 0)                    # the wash tub, a bucket, a stool
    g.lathe([(0, .012), (.34, .012), (.43, .19), (.455, .20), (.46, .215), (.44, .222), (.415, .20), (.33, .035), (0, .03)], "aluminyo", at, 40); g.lathe([(0, .135), (.385, .135)], "tubig_batya", at, 40, cap0=False, cap1=False); r = np.random.default_rng(4)
    for _ in range(46): a, q = r.random() * 6.28, .33 * math.sqrt(r.random()); s = r.uniform(.03, .085); g.ball(mx + q * math.cos(a), my + q * math.sin(a), .145, s, s, s * .8, "bula_sabon", 2)
    g.lathe([(0, .0), (.125, 0), (.155, .27), (.168, .275), (.168, .29), (.148, .29), (.12, .03), (0, .03)], "plastik_asul", X.at(3.05, 1.85, 0), 30); g.box(1.40, 2.0, .24, 1.75, 2.35, .28, "tabla", .012, 2); [g.box(x - .02, y - .02, 0, x + .02, y + .02, .25, "tabla", .006, 1) for x in (1.45, 1.70) for y in (2.05, 2.30)]
    g.done("Labahan", coll, sharp=40)
    g = X.Geo(14); r = np.random.default_rng(14)
    for _ in range(90): x, y = r.uniform(-7, 8), r.uniform(-8, 6); s = r.uniform(.025, .085); g.rock(x, y, float(taas(x, y)) + s * .12, s * 1.3, s, s * .7, "semento", sub=2, rz=r.uniform(0, 180))
    g.done("Mga_bato", coll, sharp=50)
    r = np.random.default_rng(21); q = X.Geo(16); V, F, uv = X.s_grid(np.array([[[-.03, 0, .010], [0, 0, 0], [.03, 0, .010]], [[-.036, .06, .022], [0, .06, .008], [.036, .06, .022]], [[-.004, .13, .016], [0, .13, .012], [.004, .13, .016]]]), np.array([[[0, 0], [.5, 0], [1, 0]], [[0, .5], [.5, .5], [1, .5]], [[0, 1], [.5, 1], [1, 1]]], float), True)
    for n, (c0, c1) in dict(tuyo=("#8A5528", "#B9813F"), tuyo_dilaw=("#D9A73A", "#C98B2E"), tuyo_berde=("#6E9A38", "#8FB04A")).items(): X.shader(n, c0, lambda g_, c0=c0, c1=c1: g_.out(g_.mix(g_.rnd(), c0, c1), .7, spec=.25))
    for k in range(230):                                                        # leaves the tree has dropped
        a, d_ = r.random() * 6.28, abs(r.normal(0, 2.6)); x, y = (PUNO[0] - 1.2 + d_ * math.cos(a), PUNO[1] - 1.4 + d_ * math.sin(a)) if k < 150 else (r.uniform(-6.5, 7), r.uniform(-7.5, 2.0)); s_ = r.uniform(.55, 1.0)
        if b["x0"] - .2 < x < b["x1"] + .2 and y > b["y0"] - 1.9: continue
        q.add((V, F, uv), ("tuyo", "tuyo_dilaw", "tuyo_berde")[int(r.integers(0, 3))], X.at(x, y, float(taas(x, y)) + .004, rx=r.uniform(-8, 8), ry=r.uniform(-14, 14), rz=r.uniform(0, 360), s=s_))
    q.done("Tuyong_dahon", coll, sharp=None)
    xs, ys = np.linspace(-7, 7.5, 60), np.linspace(-8, 2.5, 44); gx, gy = np.meshgrid(xs, ys, indexing="ij"); n = X.fbm(gx * .8, gy * .8, 17, 3); d = X.terrain("Damo_kalat", coll, xs, ys, taas(gx, gy), "lupa", {"damo": np.where((gx > b["x0"] - .3) & (gx < b["x1"] + .3) & (gy > b["y0"] - 2.3), 0, X.smooth(.16, .42, n) * .9)}); lagay("kalat", d, T_, 13.0, 8, (.35, .75), (0, .3), "damo", keep=False, patayo=True)
    if malayo:                                                                  # trees behind the fence, then hills in the haze
        r = np.random.default_rng(31); B_, g = [], X.Geo(15)
        for k in range(26):
            a = math.radians(r.uniform(14, 166)); q = r.uniform(17, 38); x, y = q * math.cos(a), q * math.sin(a) + 2; h = r.uniform(4.0, 7.5); z = float(taas(x, y)); g.pole((x, y, z - .3), (x, y, z + h * .55), .22, "balat_puno", 8)
            for j in range(5): t = j * 1.257 + r.random(); B_.append((x + math.cos(t) * h * .24, y + math.sin(t) * h * .24, z + h * (.60 + .11 * (j % 3)), h * .27, h * .27, h * .20))
        g.done("Puno_malayo_puno", coll, sharp=None); o = yungib("Puno_malayo", coll, B_, seed=9, sub=3, gaspang=.2); lagay("malayo", o, look.prototypes("Dahon_malaki", [dahon_mesh("Dahon_m", .34, .55, "dahon", .2, .3, 3)]), 7.0, 3, (.7, 1.3), (.15, .9))
        n, m_ = 90, 12; a = np.radians(np.linspace(5, 175, n))
        for q, h, s in ((210, 30, 1), (330, 62, 2)): t = np.linspace(0, 1, m_); H_ = h * (.35 + .9 * X.fbm(np.linspace(0, 7, n), np.full(n, s * 3.3), s, 4).clip(-.3, 1) + .35); P = np.stack([np.stack([(q + 60 * v) * np.cos(a), (q + 60 * v) * np.sin(a), H_ * math.sin(v * math.pi / 2) - 3], -1) for v in t], 1); g = X.Geo(s); g.add(X.s_grid(P, np.stack(np.meshgrid(np.linspace(0, 1, n), t, indexing="ij"), -1)), "bundok"); g.done(f"Bundok_{s}", coll, sharp=None)
    return B


# --- the sky ------------------------------------------------------------------------------------------------------------------------------

def ulap(coll, heaps, base=300.0, thick=620.0, cell=380.0, density=.05, wind=(5.0, 0.0), seed=0.0, shade=(.50, .60, .78), lit=(1.18, 1.14, 1.06), sun=(0, 0, 1)):
    """Volumetric cumulus where the picture wants it: heaps = (direction in degrees, distance m, radius m, strength). Flat underneath, round
    tops; the light is worked out here (EEVEE's own shadow inside a volume is too coarse for clouds this far away)."""
    H_ = [(math.cos(math.radians(a)) * d, math.sin(math.radians(a)) * d, r, k) for a, d, r, k in heaps]; S = Vector(sun).normalized()

    def b(g):
        x, y, z = g.coord("Object").xyz; t = g.value("frame / 30.0"); x, y = x - t * wind[0], y - t * wind[1]; h = (z - base) * (1.0 / thick); big = 0.0
        for hx, hy, r, k in H_: big = g.max(big, g.math("EXPONENT", ((x - hx) ** 2.0 + (y - hy) ** 2.0) * (-1.0 / (r * r))) * k)

        def field(dx):
            u = g.vec((x + S.x * dx) * (1.0 / cell) + seed, (y + S.y * dx) * (1.0 / cell), (z + S.z * dx) * (1.0 / cell)); n = g.noise(u, 1.0, 6.0, .56); u = g.vmath("ADD", u, g.vmath("SCALE", g.vec(n, n * .7, n * .4), scale=.35)); return n * .60 + (1.0 - g.voronoi(u, 2.2, "F1")) * .28 + (1.0 - g.voronoi(u, 5.5, "F1")) * .10
        f = field(0.0); d = g.step(f - .80 + big * .52 - h * (.30 + .10 * h), .0, .05) * g.step(h, .0, .03) * g.step(h, 1.0, .85); face, near = g.step(f - field(cell * .10), -.05, .09), g.step(f - field(cell * .035), -.03, .05)
        k = g.clamp((face * .55 + near * .35 + .12) * g.lerp(g.clamp(h * 2.2), .55, 1.0)); c = g.mix(k, (*shade, 1), (*lit, 1)); v = g.node("ShaderNodeVolumePrincipled"); g.put(v.inputs["Color"], (.06, .06, .06, 1)); g.put(v.inputs["Density"], d * density); g.put(v.inputs["Emission Color"], c); g.put(v.inputs["Emission Strength"], d * density); o = g.node("ShaderNodeOutputMaterial"); g.nt.links.new(v.outputs[0], o.inputs["Volume"])
    X.shader("ulap", "#F4F6F8", b); q = X.Geo(2); m = max(d + 2.0 * r for _, d, r, _ in heaps); q.box(-m, -m, base, m, m, base + thick, "ulap"); o = q.done("Ulap", coll); o["no_bevel"] = True; o.visible_shadow = False; return o


def langit(sc, az=-52.0, el=43.0, sun=3.9, sky=.115, color=(1, .93, .80), aerosol=1.1, heaps=(), end=4200.0, lupa_="#8C7350", ilaw=.95):
    """The world: a sky with real scattering behind the set; the light it gives has a dim warm ground under the horizon. A sun, and clouds."""
    w = D.worlds.new(sc.name + "_Langit"); sc.world = w; g = X.G(w.node_tree)
    for n in list(w.node_tree.nodes): w.node_tree.nodes.remove(n)
    x, y, z = g.coord("Generated").xyz; v = g.vmath("NORMALIZE", g.vec(x, y, g.max(z, .012))); n = g.node("ShaderNodeTexSky", sky_type="MULTIPLE_SCATTERING"); n.sun_elevation, n.sun_rotation, n.sun_disc, n.aerosol_density = math.radians(el), look.sun_rotation(az), False, aerosol; g.put(n.inputs["Vector"], v); c = g.vmath("SCALE", X.V(g, n.outputs[0]), scale=sky)
    a, b = g.node("ShaderNodeBackground"), g.node("ShaderNodeBackground"); g.put(a.inputs[0], c); g.put(b.inputs[0], g.mix(g.step(z, -.05, .02), lupa_, c)); b.inputs[1].default_value = ilaw; lp = g.node("ShaderNodeLightPath"); m = g.node("ShaderNodeMixShader"); g.put(m.inputs[0], lp.outputs["Is Camera Ray"]); L_ = w.node_tree.links; L_.new(b.outputs[0], m.inputs[1]); L_.new(a.outputs[0], m.inputs[2]); o = g.node("ShaderNodeOutputWorld"); L_.new(m.outputs[0], o.inputs[0])
    u = Vector((math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); s = D.lights.new("Araw", "SUN"); s.energy, s.color, s.angle = sun, color, math.radians(1.2); so = D.objects.new("Araw", s); sc.collection.objects.link(so); so.rotation_euler = u.to_track_quat("Z", "Y").to_euler()
    if heaps: ulap(sc.collection, heaps, sun=u); sc.eevee.volumetric_samples = 96
    look.volume_range(sc, end, .1, .92); return so, u
