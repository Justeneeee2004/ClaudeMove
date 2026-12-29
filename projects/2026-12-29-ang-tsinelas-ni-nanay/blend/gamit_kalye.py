"""gamit_kalye.py: the things of the street: rain and splashes, the water from the broken gutter, shampoo, the torn cable and its sparks, the can
of tumbang preso and its chalk ring, a very patient dog, a plastic chair, a tricycle, the luggage of a man who leaves. Things that move are
baked for the shot (e: eksena.Eksena); things that stand lie with their foot on z = 0 and look towards -y."""
import math

import bpy
import numpy as np
from mathutils import Matrix

import kit as X
import look
from gamit_bakuran import A3, kulay
from kilos import mj, mv, rotm, spring, unit, wob

D = bpy.data


# --- water --------------------------------------------------------------------------------------------------------------------------------

def _ulan_mat():
    X.shader("ulan", "#BFD6EA", lambda g: g.out("#C9D6E2", .20, spec=.5, emit="#B7CBDF", glow=.15), shadow=False); X.shader("tilamsik", "#E6F1FA", lambda g: g.out("#E6F1FA", .08, spec=.8, emit="#CFE2F4", glow=.42), shadow=False)


def _pili(g, name, lo, hi, seed, W=None):
    """A random vector per point (per point and round, with W)."""
    if W is None:
        rv = g.node("FunctionNodeRandomValue", data_type="FLOAT_VECTOR"); look._sock(rv, "Min", "VECTOR").default_value, look._sock(rv, "Max", "VECTOR").default_value = lo, hi; rv.inputs["Seed"].default_value = seed; return X.V(g, look._sock(rv, "Value", "VECTOR", True))
    wn = g.node("ShaderNodeTexWhiteNoise", noise_dimensions="4D"); i = X.V(g, g.node("GeometryNodeInputIndex").outputs[0]); g.put(wn.inputs["Vector"], g.vec(i, i * .37, float(seed))); g.put(wn.inputs["W"], W); return X.V(g, wn.outputs["Color"])


def _bigay(g, P, n, inst, K, mat, rot=None):
    pts = g.node("GeometryNodePoints"); pts.inputs["Count"].default_value = n; g.put(pts.inputs["Position"], P); iop = g.node("GeometryNodeInstanceOnPoints"); g.put(iop.inputs["Points"], pts.outputs[0]); g.put(iop.inputs["Instance"], inst.outputs["Mesh"]); g.put(iop.inputs["Scale"], K)
    if rot is not None: g.put(iop.inputs["Rotation"], rot)
    sm = g.node("GeometryNodeSetMaterial"); g.put(sm.inputs["Geometry"], iop.outputs["Instances"]); sm.inputs["Material"].default_value = D.materials[X.M[mat]]; return X.V(g, sm.outputs["Geometry"])


def _oras(g): return X.V(g, g.node("GeometryNodeInputSceneTime").outputs["Seconds"])


def _gn(e, name, build): ob = X.obj(name, D.meshes.new(name), e.C); X.geometry_nodes(ob, "GN_" + name, build); ob.visible_shadow = False; ob["no_bevel"] = True; return ob


def ulan(e, x0, y0, x1, y1, taas=5.6, n=2600, bilis=9.0, lapad=.0034, haba=.17, hilig=(.45, -.15), seed=5, layo=(.7, 1.7)):
    """Rain in a box, drawn as instances: threads that fall and lean with the wind. While a thread goes back up it is not there, nor is one near the lens. After e.kamera()."""
    _ulan_mat(); cam = e.sc.camera

    def build(g, geo):
        x, y, r = _pili(g, "u", (x0, y0, 0), (x1, y1, 1), seed).xyz; u = g.fract(_oras(g) * (bilis / taas) + r); P = g.vec(x + (u - .5) * hilig[0], y + (u - .5) * hilig[1], (1.0 - u) * taas); c = g.node("GeometryNodeObjectInfo"); c.inputs["Object"].default_value = cam
        k = g.step(u, .025, .045) * g.step(u, .975, .955) * g.step(g.vmath("DISTANCE", P, X.V(g, c.outputs["Location"])), *layo); w = g.fract(r * 91.7); m = g.node("GeometryNodeMeshCube"); m.inputs["Size"].default_value = (lapad, lapad, haba); q = k * (w * .8 + .5)
        return _bigay(g, P, n, m, g.vec(q, q, k * (w * .7 + .6)), "ulan", g.vec(math.atan2(hilig[1], taas), -math.atan2(hilig[0], taas), 0.0))
    return _gn(e, "Ulan", build)


def talsik(e, x0, y0, x1, y1, n=900, taas=.075, dalas=4.4, laki=.0065, sahig=.012, seed=9, mat="ulan"):
    """Drops that jump off the road where the rain hits it, every time somewhere else."""
    _ulan_mat()

    def build(g, geo):
        i = X.V(g, g.node("GeometryNodeInputIndex").outputs[0]); q = _oras(g) * dalas + g.fract(i * .6180339); u, c = g.fract(q), g.floor(q); a, b, h = _pili(g, "t", 0, 1, seed, c).xyz; w = g.fract(h * 37.1) * 6.283; m = g.node("GeometryNodeMeshIcoSphere"); m.inputs["Radius"].default_value, m.inputs["Subdivisions"].default_value = laki / 2, 1
        P = g.vec(a * (x1 - x0) + x0 + g.cos(w) * u * .05, b * (y1 - y0) + y0 + g.sin(w) * u * .05, u * (1.0 - u) * (h * .8 + .4) * (4 * taas) + sahig); k = g.step(u, .04, .14) * g.step(u, .96, .84); return _bigay(g, P, n, m, k * (h * .8 + .6), mat)
    return _gn(e, f"Talsik_{seed}", build)


def wisik(e, P, n=150, v=(.35, 1.25), up=(.0, 1.5), buhay=.45, laki=.017, seed=4, mat="tilamsik", K=None, bigat=4.9, lapad=.10):
    """Drops (or sparks) that spray from a moving place P (N, 3): each its own way out, up and down again. K: how strong, over time."""
    _ulan_mat()

    def build(g, geo):
        i = X.V(g, g.node("GeometryNodeInputIndex").outputs[0]); q = _oras(g) * (1.0 / buhay) + g.fract(i * .6180339); u, c = g.fract(q), g.floor(q); a, b, h = _pili(g, "w", 0, 1, seed, c).xyz; w, s = a * 6.283, u * buhay; r = s * (b * (v[1] - v[0]) + v[0]) + g.fract(b * 17.3) * lapad; m = g.node("GeometryNodeMeshIcoSphere"); m.inputs["Radius"].default_value, m.inputs["Subdivisions"].default_value = laki / 2, 1
        return _bigay(g, g.vec(g.cos(w) * r, g.sin(w) * r, s * (h * (up[1] - up[0]) + up[0]) - s * s * bigat), n, m, g.step(u, .03, .12) * g.step(u, .97, .80) * (h * .9 + .5), mat)
    o = _gn(e, f"Wisik_{seed}", build); P = np.broadcast_to(np.asarray(P, float), (e.N, 3)); e.bakas(o, P)
    if K is not None: on = np.asarray(K) > .02; d = np.flatnonzero(np.diff(on.astype(int))); e.nakikita(o, [(e.t0 - .1, bool(on[0]))] + [(float(e.t[j + 1]), bool(on[j + 1])) for j in d])
    return o


def agos(e, a, B_, r0=.034, r1=.062, name="Agos"):
    """The water that falls from the gutter at a onto the moving place B_ (N, 3): a rope of water whose streaks run down."""
    def f(g):
        t = X.V(g, g.node("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name="oras").outputs["Fac"]); u, v, _ = g.uv().xyz; n = g.noise(g.vec(u * 9.0, v * .9 + t * 3.6, t * .5), 1.0, 3.0, .6, .5); m = g.noise(g.vec(u * 26.0, v * 1.7 + t * 5.2, 3.0), 1.0, 3.0, .6); h = n * .65 + m * .35; w = g.step(h, .50, .64)
        g.out(g.mix(w, "#7FA6C6", "#FFFFFF"), .05, g.bump(h, 1.0, .03), alpha=g.step(h, .40, .60) * .80 + .07, spec=.9, emit="#D8EAFA", glow=w * .55 + .05)
    X.shader("agos", "#CFE2F0", f, shadow=False); B_ = np.broadcast_to(np.asarray(B_, float), (e.N, 3)); a = np.asarray(a, float); K, sg = 18, 18; q = np.linspace(0, 1, K); an = np.linspace(0, 2 * math.pi, sg + 1); A = []
    for n in range(e.N):
        c = a + (B_[n] - a) * np.stack([q ** .8, q ** .8, q ** 1.15], 1); r = (r0 + (r1 - r0) * q ** 2.0)[:, None] * (1 + .16 * np.sin(q * 15 - e.t[n] * 26)[:, None] + .22 * np.sin(3 * an[None] + q[:, None] * 9 - e.t[n] * 19) * (q[:, None] + .2)); A.append(np.stack([c[:, None, 0] + r * np.cos(an), c[:, None, 1] + r * np.sin(an) * .8, np.repeat(c[:, None, 2], sg + 1, 1)], -1).reshape(-1, 3))
    m = sg + 1; F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(K - 1) for j in range(sg)]; UV = [A3(j / sg, i / K, (j + 1) / sg, i / K, (j + 1) / sg, (i + 1) / K, j / sg, (i + 1) / K).reshape(4, 2) for i in range(K - 1) for j in range(sg)]
    g = X.Geo(41); g.add((A[0], F, UV), "agos"); o = g.done(name, e.C, sharp=None); o.visible_shadow = False; o["oras"] = 0.0; e.hugis(o, np.stack(A)); e.isulat(o, '["oras"]', e.t); return o


def bula(e, name, seed=12):
    """Shampoo: a high tuft of foam on the head, some behind the ears, a blob on the nose."""
    def f(g): n = g.voronoi(g.coord(), 95.0); m = g.noise(g.coord(), 30.0, 3.0); g.out(g.mix(g.step(n, .0, .35) * .35, g.mix(m * .30, "#FFFFFF", "#DDEBFA"), "#C5D6EC"), .55, g.bump(n * .8 + m * .5, .55, .006), spec=.4, sheen=.3, emit="#DCE9F8", glow=.10)
    X.shader("bula", "#FFFFFF", f); k = e.k[name]; r = np.random.default_rng(seed); g = X.Geo(seed); q = np.array(k.rig["ulo"]); b = np.array(k.rig["bloke"]); c, h = q[:3] - k.H0["head"], b[:3] * q[3]
    for i in range(46):                                                         # a cap of blobs over the crown
        a, w = r.random() * 6.283, math.sqrt(r.random()) * .92; x, y = w * math.cos(a), w * math.sin(a); s = r.uniform(.062, .105); g.ball(c[0] + x * h[0] * 1.0, c[1] + y * h[1] * .98, c[2] + h[2] * (1.06 - .20 * w ** 5) + .034, s, s, s * .85, "bula", 3)
    for i in range(9): u = i / 8; s = .110 * (1 - u) ** .7 + .026; g.ball(c[0] + .040 * math.sin(u * 4.0) * u, c[1] - .01 + .015 * u, c[2] + h[2] + .070 + .160 * u, s, s, s * .95, "bula", 3)     # a horn
    for sg in (-1, 1): [g.ball(c[0] + sg * (h[0] + .012), c[1] + .02 + dy, c[2] + dz, s, s, s, "bula", 3) for dy, dz, s in ((0, h[2] * .55, .066), (.03, h[2] * .25, .052), (-.02, h[2] * .20, .036))]
    o = g.done("Bula_" + name, e.C, sharp=None); R, P = k.gp("head"); e.bakas(o, np.broadcast_to(P, (e.N, 3)), np.broadcast_to(R, (e.N, 3, 3))); D.collections["Tao_" + name].objects.link(o); return o


# --- the torn cable -----------------------------------------------------------------------------------------------------------------------

def kable(e, dulo, taas=(-2.45, 8.14, 4.72), talon=0.0, r=.017):
    """A cable torn off its post: it hangs down and its end lies on the road at dulo, or (N, 3) of it. talon: how much it swings, over time."""
    kulay("kable_putol", "#141417", .5, spec=.4); kulay("tanso", "#D98A4A", .35, metal=.8); t = e.t; E_ = np.broadcast_to(np.asarray(dulo, float), (e.N, 3)); a = np.asarray(taas, float); K, sg = 46, 9; q = np.linspace(0, 1, K); an = np.linspace(0, 2 * math.pi, sg, endpoint=False); A, dd = [], []; talon = np.broadcast_to(np.asarray(talon, float), (e.N,))
    for n in range(e.N):
        d = E_[n]; b = np.array([d[0] - .12, d[1] + .16, .035]); sw = A3(.05, .03, 0) * math.sin(t[n] * 2.3) + A3(.10, .05, 0) * talon[n] * math.sin(t[n] * 23); p = [a, a + A3(.04, -.02, -1.5) + sw, A3(b[0] - .42, b[1] + .30, 1.05) + sw * 1.5, b + A3(-.10, .07, .16) + sw]; h = q[: K - 10] / q[K - 11]; C = ((1 - h) ** 3)[:, None] * p[0] + (3 * h * (1 - h) ** 2)[:, None] * p[1] + (3 * h * h * (1 - h))[:, None] * p[2] + (h ** 3)[:, None] * p[3]
        u = np.linspace(0, 1, 11)[1:]; L_ = ((1 - u) ** 2)[:, None] * p[3] + (2 * u * (1 - u))[:, None] * (b + sw * .6) + (u * u)[:, None] * d; C = np.concatenate([C, L_]); T_ = unit(np.gradient(C, axis=0)); s = unit(np.cross(T_, A3(.3, 1, .12))); v = np.cross(s, T_); A.append((C[:, None] + r * (np.cos(an)[None, :, None] * s[:, None] + np.sin(an)[None, :, None] * v[:, None])).reshape(-1, 3)); dd.append(T_[-1])
    F = [(i * sg + j, i * sg + (j + 1) % sg, (i + 1) * sg + (j + 1) % sg, (i + 1) * sg + j) for i in range(K - 1) for j in range(sg)] + [tuple(range((K - 1) * sg, K * sg))]; g = X.Geo(42); g.add((A[0], F, [np.zeros((len(f), 2)) for f in F]), "kable_putol"); o = g.done("Kable_putol", e.C, sharp=None); gal = np.ptp(E_, 0).max() + np.ptp(talon) > 0
    if gal: e.hugis(o, np.stack(A))
    g = X.Geo(43); rr = np.random.default_rng(2); [g.tube([(0, 0, 0), (rr.normal(0, .010), rr.normal(0, .010), .035), (rr.normal(0, .022), rr.normal(0, .022), .070)], .0032, "tanso", 6) for _ in range(9)]; w = g.done("Tanso", e.C, sharp=None); dd = np.array(dd); z = dd; x = unit(np.cross(A3(0, 0, 1.0), z)); e.bakas(w, E_, np.stack([x, np.cross(z, x), z], -1)); return o, w


def kidlat_mat():
    X.shader("koryente", "#2E8BFF", lambda g: g.out_glow("#2B86FF", 7.0), shadow=False); X.shader("koryente_puti", "#EAF6FF", lambda g: g.out_glow("#D8EEFF", 11.0), shadow=False); X.shader("siklab", "#CDEBFF", lambda g: g.out_glow("#CFEBFF", 16.0), shadow=False)


def _putol(r, a, b, n, gulo):
    """A jagged line from a to b."""
    q = np.linspace(0, 1, n); P = a + (b - a) * q[:, None]; w = np.sin(q * math.pi) ** .5; P = P + r.normal(0, gulo, (n, 3)) * w[:, None] * A3(1, 1, .7); P[:, 2] = np.maximum(P[:, 2], .018); return P


def kuryente(e, dulo, landas, t0, t1, mula, bilis=.55, n=3, lakas=1.0, seed=8):
    """Blue sparks on the water: from the end of the cable dulo (N, 3) they jump about and run along landas (points on the road) to its last point.
    bilis: how long that takes (s). Between t0 and t1; a new pattern every two frames. mula: where the camera is about, so that the threads stay
    thin near the lens. Returns the light they give."""
    kidlat_mat(); r = np.random.default_rng(seed); L_ = np.asarray(landas, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L_, axis=0), axis=1))]); dulo = np.broadcast_to(np.asarray(dulo, float), (e.N, 3)); W_ = np.zeros(e.N); mula = np.asarray(mula, float)
    for i in range(0, e.N, 2):
        t = e.t[i]
        if not t0 <= t < t1: continue
        g = X.Geo(int(r.integers(1, 9999))); u = min(1.0, (t - t0) / bilis); s = max(d[-1] * u, .12); q = np.linspace(0, s, max(4, int(s / .055))); C = np.stack([np.interp(q, d, L_[:, j]) for j in range(3)], 1); p0 = dulo[i]; C[0] = p0

        def sinulid(P, px, m="koryente"):                                       # a thread px pixels thick, in pieces, so that each is as thin as its distance asks
            for a in range(0, len(P) - 1, 4): v = P[a:a + 5]; g.tube([tuple(x) for x in v], px * .00036 * max(np.linalg.norm(v.mean(0) - mula), .35), m, 5)
        for k in range(3): j = r.normal(0, .018 + .024 * k, C.shape) * A3(1, 1, .30); j[0] = 0; P = C + j; P[:, 2] = np.maximum(P[:, 2], .016); sinulid(P, [6.0, 3.2, 2.4][k] * r.uniform(.7, 1.2), "koryente" if k else "koryente_puti")                                          # along the way he stands on
        for k in range(n + int(5 * u)):                                        # side threads that crawl over the puddle
            c = C[int(r.integers(0, len(C)))]; a = r.random() * 6.283; b = c + A3(math.cos(a), math.sin(a), 0) * r.uniform(.10, .38); sinulid(_putol(r, c, b, 9, .020), r.uniform(1.4, 2.8))
        for k in range(4): a = r.random() * 6.283; b = p0 + A3(math.cos(a) * .16, math.sin(a) * .16, r.uniform(.0, .17)); sinulid(_putol(r, p0, b, 7, .016), r.uniform(1.8, 3.6), "koryente" if k else "koryente_puti")
        o = g.done(f"Koryente_{i:03d}", e.C, sharp=None); o.visible_shadow = False; e.nakikita(o, [(e.t0 - .1, bool(i < 2)), (float(t), True), (float(t) + 2 / 30, False)] if i >= 2 else [(e.t0 - .1, True), (float(t) + 2 / 30, False)]); W_[i:i + 2] = r.uniform(.55, 1.25)
    o = e.ilaw("Koryente", dulo[0] + A3(0, 0, .25), dulo[0], 1.0, (.45, .74, 1), .18, kind="POINT", spec=.6, shadow=False); o.data.volume_factor = 0.0; e.isulat(o.data, "energy", W_ * 42 * lakas); return o


# --- things of the fiesta -----------------------------------------------------------------------------------------------------------------

def lata_preso(coll, yupi=0.0, r=.056, h=.142, name="Lata"):
    """The can of tumbang preso: an old milk can. yupi: how deep the dent is (m)."""
    kulay("lata_bakal", "#C4C9CE", .30, metal=.85); kulay("lata_krema", "#F4E7C8", .42); kulay("lata_asul", "#2B62A8", .42); kulay("lata_dilaw", "#F2B92E", .42); g = X.Geo(90); S_ = lambda P, m: g.lathe(P, m, seg=56, cap0=False, cap1=False)  # noqa: E731
    z = lambda a, b, q=r, n=7: [(q, v) for v in np.linspace(a, b, n)]  # noqa: E731
    S_([(0, .005), (r - .006, .005), (r - .003, 0), (r + .001, .001), (r + .0015, .005), (r - .001, .008)] + z(.010, .018, r - .001, 3), "lata_bakal"); S_(z(.018, .048), "lata_asul"); S_(z(.048, .096), "lata_krema"); S_(z(.096, .124), "lata_asul"); S_(z(.124, h - .008, r - .001, 3) + [(r + .0015, h - .004), (r, h), (r - .003, h - .001), (r - .005, h - .007), (r * .72, h - .007), (r * .70, h - .0045), (r * .42, h - .0045), (r * .40, h - .007), (0, h - .007)], "lata_bakal")
    a = np.linspace(0, 2 * math.pi, 22, endpoint=False)
    for k in range(3): c = -math.pi / 2 + k * 2 * math.pi / 3; P = np.stack([(r + .0012) * np.cos(c + .017 * np.cos(a) / r), (r + .0012) * np.sin(c + .017 * np.cos(a) / r), .072 + .017 * np.sin(a)], 1); g.add((P, [tuple(range(22))], [np.zeros((22, 2))]), "lata_dilaw")
    o = g.done(name, coll, sharp=40)
    if yupi:
        V = np.array([v.co for v in o.data.vertices]); f = np.arctan2(V[:, 1], V[:, 0]); df = np.angle(np.exp(1j * (f - math.radians(-62)))); k = np.exp(-(df / .62) ** 2 - ((V[:, 2] - .074) / .034) ** 2); rr = np.hypot(V[:, 0], V[:, 1]); q = 1 - yupi * k / r * np.clip(rr / r, 0, 1); V[:, 0] *= q; V[:, 1] *= q; V[:, 2] -= .010 * (np.cos(f - math.radians(-62)) > 0) * np.cos(f - math.radians(-62)) * V[:, 2] / h * (yupi / .024); o.data.vertices.foreach_set("co", V.ravel()); o.data.update()
    return o


def bilog(coll, x, y, r=.44, z=.020, w=.034, seed=3):
    """A chalk ring on the road, drawn in one go by a child."""
    X.shader("tisa_daan", "#F6F2E6", lambda g: g.out("#F3EFE2", .95, alpha=g.step(g.noise(g.pos(), 60.0, 4.0, .7) + g.noise(g.pos(), 9.0, 2.0) * .35, .50, .68), spec=.1), shadow=False); a = np.linspace(.2, .2 + 2 * math.pi * 1.03, 96); q = r * (1 + .035 * np.sin(a * 2 + seed) + .016 * np.sin(a * 5 + 1)) + np.linspace(0, .022, 96); P = np.stack([np.stack([x + (q + s * w / 2) * np.cos(a), y + (q + s * w / 2) * np.sin(a) * .96, np.full(96, z)], 1) for s in (-1, 1)], 1); g = X.Geo(91); g.add(X.s_grid(P), "tisa_daan"); o = g.done("Bilog", coll, sharp=None); o.visible_shadow = False
    if D.objects["Bilog"].data.polygons[0].normal.z < 0: o.data.flip_normals()
    return o


def aso(coll, x=0.0, y=0.0, hd=0.0):
    """A dog that sits, looks towards -y and lets everything happen. Returns dict(katawan, ulo, mata, talukap): head, pupils and lids move by shots."""
    def bal(h, h2):
        def f(g): p = g.coord(); n = g.noise(g.stretch(p, 1.0, 1.0, .35), 42.0, 4.0, .65); g.out(g.mix(n * .6, h, h2), .88, g.bump(n, .5, .006), spec=.2, sheen=.35)
        return f
    X.shader("aso_kayumanggi", "#C98F52", bal("#C98F52", "#A56B34")); X.shader("aso_krema", "#F1DDB8", bal("#F4E3C4", "#D9BC8C")); X.shader("aso_dilim", "#7A4A24", bal("#7A4A24", "#5A3418")); kulay("aso_ilong", "#17110F", .25, coat=.5); kulay("aso_puti", "#FBF8F0", .15); kulay("aso_itim", "#0E0A09", .12)
    g = X.Geo(92); B_ = lambda x, y, z, a, b, c, m, r=.03, **k: g.cbox(x, y, z, a, b, c, m, r, 4, **k)  # noqa: E731
    B_(0, .075, .215, .215, .215, .335, "aso_kayumanggi", .055, rx=-20); B_(0, -.040, .225, .135, .060, .20, "aso_krema", .025, rx=-14); B_(0, .145, .080, .250, .200, .155, "aso_kayumanggi", .055)
    for s in (-1, 1): B_(s * .118, .10, .085, .085, .205, .165, "aso_kayumanggi", .038); B_(s * .118, -.045, .024, .078, .135, .048, "aso_krema", .020); B_(s * .062, -.060, .125, .064, .070, .230, "aso_kayumanggi", .024); B_(s * .062, -.085, .025, .076, .115, .050, "aso_krema", .021)
    b = g.done("Aso", coll, (x, y, 0), (0, 0, hd), sharp=None); g = X.Geo(94); g.tube([(0, 0, 0), (.05, .09, .015), (.13, .13, .05), (.17, .12, .12)], [.026, .025, .022, .012], "aso_kayumanggi", 12); bt = g.done("Aso_buntot", coll, (0, .235, .045), parent=b, sharp=None)
    g = X.Geo(93); B_(0, 0, .085, .235, .205, .190, "aso_kayumanggi", .055); B_(0, -.125, .045, .128, .120, .098, "aso_krema", .036); B_(0, -.095, .118, .046, .040, .110, "aso_krema", .018); g.ball(0, -.188, .078, .058, .036, .042, "aso_ilong", 3); g.tube([(-.040, -.180, .030), (-.012, -.189, .020), (0, -.187, .028), (.012, -.189, .020), (.040, -.180, .030)], .0040, "aso_itim", 7)
    for s in (-1, 1): B_(s * .128, .010, .118, .034, .105, .150, "aso_dilim", .016, ry=s * 14); g.ball(s * .062, -.094, .108, .066, .040, .072, "aso_puti", 3)
    u = g.done("Aso_ulo", coll, (0, .012, .385), parent=b, sharp=None); M_, L_ = [], []
    for s in (-1, 1):
        q = X.Geo(95); q.ball(0, 0, 0, .040, .014, .044, "aso_itim", 3); q.ball(-.007, -.006, .009, .012, .006, .012, "aso_puti", 2); M_.append(q.done(f"Aso_mata_{s}", coll, (s * .062, -.1105, .108), parent=u, sharp=None)); q = X.Geo(96); q.ball(0, 0, 0, .076, .052, .084, "aso_kayumanggi", 3); L = q.done(f"Aso_talukap_{s}", coll, (s * .062, -.092, .112), parent=u, sharp=None)
        me = L.data; co = np.array([v.co for v in me.vertices]); co[:, 2] = np.maximum(co[:, 2], 0); me.vertices.foreach_set("co", co.ravel()); me.update(); L_.append(L)
    return dict(katawan=b, ulo=u, mata=M_, talukap=L_, buntot=bt)


def upuan(coll, x, y, hd=0.0, mat="plastik_puti"):
    """The white plastic chair every fiesta has."""
    g = X.Geo(97); B_ = lambda x, y, z, a, b, c, r=.012, **k: g.cbox(x, y, z, a, b, c, mat, r, 3, **k)  # noqa: E731
    B_(0, 0, .415, .43, .42, .026, .012); [B_(s * .195, q, .205, .040, .045, .415, .010, rx=-4 * (1 if q > 0 else -1), ry=s * 4) for s in (-1, 1) for q in (-.17, .17)]; [B_(-.135 + .054 * i, .215 + .02, .635, .034, .014, .40, .006, rx=-9) for i in range(6)]; B_(0, .272, .850, .43, .022, .085, .011, rx=-9); [B_(s * .198, .235, .63, .034, .024, .45, .010, rx=-9) for s in (-1, 1)]
    for s in (-1, 1): B_(s * .225, .03, .625, .046, .40, .022, .010); B_(s * .222, -.155, .52, .034, .030, .21, .010)
    return g.done("Upuan", coll, (x, y, 0), (0, 0, hd), sharp=40)


# --- the morning he leaves ----------------------------------------------------------------------------------------------------------------

def traysikel(coll, x, y, hd=0.0):
    """A tricycle that looks towards -y: motorcycle with its sidecar (on the driver's right) and one roof over both."""
    for k, h, q in (("tr_dilaw", "#F3BE2A", .32), ("tr_asul", "#2D62B5", .32), ("tr_puti", "#F2EEE4", .35), ("tr_goma", "#19181A", .8), ("tr_itim", "#24201F", .5), ("tr_berde", "#2F9A63", .32)): kulay(k, h, q, coat=.3)
    kulay("tr_bakal", "#C9CDD2", .25, metal=.85); X.shader("tr_ilaw", "#FFF1CE", lambda g: g.out("#FFF6E0", .2, emit="#FFE7B4", glow=7.0)); g = X.Geo(98); T_ = lambda *P, r=.016, m="tr_bakal": g.tube([tuple(p) for p in P], r, m, 10); a = np.linspace(0, 2 * math.pi, 34, endpoint=False)  # noqa: E731

    def gulong(x, y, r=.27): g.tube([(x, y + (r - .045) * math.cos(t), r + (r - .045) * math.sin(t)) for t in a], .046, "tr_goma", 12, closed=True); g.tube([(x, y + (r - .095) * math.cos(t), r + (r - .095) * math.sin(t)) for t in a], .017, "tr_bakal", 8, closed=True); g.cyl(x, y, r - .05, r + .05, .042, "tr_bakal", 14, ry=90); [T_((x, y, r), (x, y + (r - .09) * math.cos(t), r + (r - .09) * math.sin(t)), r=.006) for t in np.arange(0, 6.28, .785)]
    gulong(.42, -.66); gulong(.42, .62); gulong(-.78, .30, .25)
    T_((.42 - .07, -.66, .27), (.42 - .07, -.56, .72), (.42, -.50, .98), r=.022); T_((.42 + .07, -.66, .27), (.42 + .07, -.56, .72), (.42, -.50, .98), r=.022); g.cbox(.42, -.67, .60, .13, .40, .025, "tr_asul", .012, 3, rx=-6); g.cbox(.42, -.18, .82, .24, .44, .20, "tr_asul", .07, 4, rx=5); g.cbox(.42, .28, .84, .25, .62, .10, "tr_itim", .045, 4); g.cbox(.42, .10, .46, .24, .44, .30, "tr_bakal", .05, 3); g.cbox(.42, .42, .62, .20, .46, .16, "tr_asul", .05, 3)
    T_((.42 - .36, -.38, 1.06), (.42 - .16, -.46, 1.02), (.42 + .16, -.46, 1.02), (.42 + .36, -.38, 1.06), r=.015); [T_((.42 + s * .37, -.375, 1.062), (.42 + s * .25, -.42, 1.04), r=.021, m="tr_goma") for s in (-1, 1)]; g.ball(.42, -.60, .92, .20, .16, .20, "tr_bakal", 3); g.ball(.42, -.655, .92, .165, .08, .165, "tr_ilaw", 3)
    g.cbox(-.42, .10, .36, .78, 1.30, .10, "tr_itim", .03, 3); g.cbox(-.42, -.50, .60, .78, .16, .50, "tr_dilaw", .07, 4, rx=-12); g.cbox(-.80, .15, .64, .05, 1.10, .50, "tr_dilaw", .022, 3); g.cbox(-.42, .70, .82, .78, .06, .92, "tr_dilaw", .025, 3); g.cbox(-.42, .42, .66, .68, .46, .12, "tr_itim", .045, 4); g.cbox(-.42, .62, .92, .68, .10, .46, "tr_itim", .04, 4)
    g.cbox(-.42, -.590, .60, .60, .02, .16, "tr_asul", .008, 2, rx=-12); [g.cbox(-.832, .15, z, .012, 1.0, .05, m, .004, 2) for z, m in ((.72, "tr_asul"), (.62, "tr_puti"), (.52, "tr_berde"))]; [g.ball(-.42 + s * .30, -.60, .74, .11, .07, .11, "tr_ilaw", 3) for s in (-1, 1)]
    for px, py in ((-.80, -.46), (-.80, .70), (-.05, -.46), (-.05, .70)): T_((px, py, .55), (px, py + .02, 1.56), r=.019)
    g.cbox(-.22, .08, 1.60, 1.34, 1.52, .065, "tr_dilaw", .03, 4); g.cbox(-.22, -.68, 1.585, 1.30, .05, .13, "tr_asul", .02, 3); T_((-.76, -.47, .86), (-.76, -.47, 1.50), (-.09, -.47, 1.50), (-.09, -.47, .86), r=.012); [g.cbox(-.22 + (i - 3) * .17, -.715, 1.50, .13, .012, .10, ("tr_puti", "tr_berde", "tr_dilaw")[i % 3], .004, 1) for i in range(7)]
    return g.done("Traysikel", coll, (x, y, 0), (0, 0, hd), sharp=40)


def maleta(coll, name="Maleta", taas=.84):
    """A suitcase on wheels: its foot at the origin, its handle's grip at (0, 0, taas + .033); broad side towards x."""
    kulay("mal_teal", "#1F6F78", .42, coat=.2); kulay("mal_dilim", "#1D2226", .5); kulay("mal_bakal", "#B9BEC4", .3, metal=.8); g = X.Geo(99); g.cbox(0, 0, .345, .235, .40, .575, "mal_teal", .045, 4); [g.cbox(0, -.150 + .060 * i, .345, .250, .022, .50, "mal_teal", .009, 2) for i in range(6)]; g.cbox(0, 0, .345, .012 + .235, .408, .016, "mal_dilim", .004, 2)
    for a in (-1, 1): [g.cyl(a * .080, b * .150, -.028, .028, .033, "mal_dilim", 16, ry=90) for b in (-1, 1)]; g.cbox(0, a * .150, .052, .20, .045, .03, "mal_dilim", .008, 2); g.pole((0, a * .085, .62), (0, a * .085, taas - .015), .0085, "mal_bakal", 10)
    g.cbox(0, 0, taas, .030, .205, .034, "mal_dilim", .013, 3); o = g.done(name, coll, sharp=40); o.data.transform(Matrix.Translation((0, 0, .033))); return o


def bakpak(e, name, kulay_="#5E7C46"):
    """A backpack on somebody's back: it hangs on the upper spine; two straps over the shoulders."""
    kulay("bak_tela", kulay_, .85, sheen=.3); kulay("bak_dilim", "#33422A", .8); kulay("bak_tan", "#C79A5C", .7); k = e.k[name]; b = "spine02"; c = k.H0[b]; h = abs(k.H0["upperarm01.L"][0]); zt = k.H0["upperarm01.L"][2]; g = X.Geo(100); y = .098 + .016; z = zt - .175
    g.cbox(0, y + .080, z, h * 1.42, .155, .43, "bak_tela", .055, 5); g.cbox(0, y + .172, z - .075, h * 1.12, .075, .205, "bak_tela", .032, 4); g.cbox(0, y + .176, z + .040, h * 1.14, .072, .030, "bak_dilim", .012, 2); g.cbox(0, y + .100, z + .150, h * 1.36, .150, .020, "bak_dilim", .008, 2); g.tube([(-.045, y + .05, z + .205), (-.030, y + .05, z + .255), (.030, y + .05, z + .255), (.045, y + .05, z + .205)], .011, "bak_dilim", 8)
    [g.cbox(s * h * .36, y + .214, z - .055, .022, .014, .075, "bak_tan", .005, 2) for s in (-1, 1)]
    for s in (-1, 1): P = [(s * h * .52, y + .02, z + .19), (s * h * .54, y - .06, zt + .072), (s * h * .56, -.02, zt + .084), (s * h * .56, -.106, zt + .030), (s * h * .60, -.126, zt - .11), (s * h * .78, -.090, zt - .24), (s * h * .86, .02, zt - .30), (s * h * .66, y + .01, zt - .33)]; g.tube(P, .0165, "bak_dilim", 10)
    g.V = [v - c for v in g.V]; o = g.done("Bakpak_" + name, e.C, sharp=40); R, P = k.gp(b); e.bakas(o, np.broadcast_to(P, (e.N, 3)), np.broadcast_to(R, (e.N, 3, 3))); D.collections["Tao_" + name].objects.link(o); return o
