"""kalye.py: the street before Nanay's gate. It runs along y (-18 to 42) and is five metres wide; chunky houses with tin roofs on both sides,
posts with lamps and far too many wires, a sari-sari store, the gate on the left at y = 0 with Nanay's house behind it, a broken gutter at
y = 4.7 and the big switch on the post at y = 8.3. One set for three nights: rain, fiesta, the hour before sunrise. What only the fiesta has
is called Pista_* and hidden; what shines has the property "ilaw" (0 to 1) on its object; the road has "basa" (how wet) and "patak" (rings of rain).

  materials(); build(coll, sc)            metres"""
import math
import os

import bpy
import numpy as np

import bakuran as B
import kit as X
import laruan as L
import look

D = bpy.data
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts", "Inter-ExtraBold.ttf")
A3 = lambda *v: np.array(v, float)  # noqa: E731
HARAP = 3.05                                                                    # the fronts of the houses stand at x = -HARAP and HARAP
POSTE = ((2.45, 3.6), (-2.45, 8.3), (2.45, 13.2), (-2.45, 18.6), (2.45, 23.8), (-2.45, 29.2), (2.45, 34.6), (-2.45, -5.9), (2.45, -10.8), (-2.45, -16.0))      # the first seven are what one sees down the street
LAMPARA = [(x - math.copysign(1.35, x), y, 4.02) for x, y in POSTE]             # where the lamps hang
TUBO = A3(-1.50, 4.70, 2.20)                                                    # the broken end of the gutter: here the water comes down
KAHON = A3(-2.40, 8.13, 1.06)                                                   # the big switch on its post
KABLE = A3(-1.15, 7.45, .02)                                                    # where the torn cable touches the road
TARANGKAHAN = (-2.92, 0.0)                                                      # the gate
LATA = A3(0.0, 6.5, 0.0)                                                        # the can of tumbang preso


def halaga(g, n):
    """A number kept on the object."""
    return X.V(g, g.node("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=n).outputs["Fac"])


def materials():
    B.materials(); K = X.shader

    def pinta(h, luma=.35):
        def f(g):
            p = g.pos(); z = p.xyz[2]; a, b, c_ = g.noise(p, .9, 4.0, .6), g.noise(p, 7.0, 5.0, .62), g.noise(p, 90.0, 3.0, .6); k = g.mix(g.step(a, .35, .7) * .55, h, L.halo(h, "#FFFFFF", .22)); k = g.mix(g.step(z + (b - .5) * .5, .55, .0) * .5, k, "#8F7A60"); k = g.mix(g.step(b, .66, .74) * luma, k, L.halo(h, "#6B5F55", .55)); g.out(k, .80, g.bump(b * .35 + c_ * .3, .45, .008), spec=.25)
        return f
    for n, h in (("pinta_berde", "#8FBF92"), ("pinta_rosas", "#EBA3A6"), ("pinta_dilaw", "#F3CE6E"), ("pinta_langit", "#97C6DC"), ("pinta_lila", "#B7A3D6"), ("poste", "#AAA497")): K(n, h, pinta(h))
    for n, h in (("tabla_berde", "#7FB08A"), ("tabla_langit", "#86B7CF"), ("tabla_rosas", "#E3A59B"), ("tabla_pula", "#B54A38"), ("tabla_asul", "#3F6FA5")):
        def t(g, h=h):
            u, v, _ = g.uv().xyz; r = g.rnd(); n_ = g.noise(g.vec(u * 1.6 + r * 17.0, v * 15.0 + r * 9.0, 0.0), 1.0, 5.0, .62, .6); k = g.mix(r * .5, h, L.halo(h, "#FFFFFF", .25)); g.out(g.mix(g.step(n_, .45, .72) * .5, k, L.halo(h, "#2A1408", .42)), .68, g.bump(n_, .5, .006), spec=.3)
        K(n, h, t)

    def kalsada(g):                                                             # old concrete: slabs, cracks, dust at its edges; wet it turns dark and holds puddles
        p = g.pos(); x, y, _ = p.xyz; a, b, f = g.noise(p, .45, 4.0, .55), g.noise(p, 2.6, 5.0, .6), g.noise(p, 46.0, 4.0, .7); nz = g.node("ShaderNodeTexNoise"); g.put(nz.inputs["Vector"], p); nz.inputs["Scale"].default_value = 1.7; q = g.vmath("ADD", p, g.vmath("SCALE", X.V(g, nz.outputs["Color"]), scale=.45))
        lam = g.step(g.abs(g.voronoi(q, .62, "DISTANCE_TO_EDGE")), .012, .004) * g.step(a, .46, .56); dugt = g.step(g.abs(g.fract(y / 4.2) - .5), .4965, .4985); gil = g.step(g.abs(x) + (b - .5) * .5, 1.95, 2.55)
        k = g.mix(g.step(a, .35, .68), "#B0A797", "#958D80"); k = g.mix(g.step(b, .45, .72) * .45, k, "#7F786E"); k = g.mix(g.step(f, .55, .75) * .25, k, "#D2CABB"); k = g.mix(gil * .8, k, "#B08A60"); k = g.mix(g.max(lam, dugt) * .75, k, "#4A443E")
        basa = halaga(g, "basa"); sanaw = g.step(g.attr("tubig") + (a - .5) * .7 + (b - .5) * .35, .44, .56) * basa; k = g.mix(basa * .50, k, "#2B2723"); k = g.mix(sanaw * .75, k, "#14161A")
        t = halaga(g, "patak"); h = None                                        # rings where drops fall: every cell its own beat
        for i, s in enumerate((3.4, 5.1, 7.3)):
            v = g.node("ShaderNodeTexVoronoi", voronoi_dimensions="2D"); g.put(v.inputs["Vector"], g.vec(x + i * 7.7, y + i * 3.1, 0.0)); v.inputs["Scale"].default_value = s; r1 = X.V(g, v.outputs["Color"]).xyz[0]; u = g.fract(t * (1.5 + .3 * i) + r1 * 7.0); d = X.V(g, v.outputs["Distance"]) - u * .52; w = g.math("EXPONENT", d * d * -900.0) * (1.0 - u); h = w if h is None else h + w
        rg = g.lerp(sanaw, g.lerp(basa, .90, .27), .035); bm = g.bump((b * .4 + f * .35 - g.max(lam, dugt) * .8) * (1.0 - sanaw), .7, .012); bm = g.bump(h * (.25 + sanaw) * basa, .55, .010, bm); g.out(k, rg, bm, spec=g.lerp(basa, .2, .85))
    K("kalsada", "#A69C8C", kalsada)

    def ilawan(h, lakas, patay="#3A4650", bahagi=.0):
        def f(g): on = halaga(g, "ilaw") * (g.gt(g.rnd(), bahagi) if bahagi else 1.0); g.out(patay, .18, spec=.5, emit=h, glow=on * lakas)
        return f
    K("bintana_ilaw", "#FFC56E", ilawan("#FFB65A", 2.4, bahagi=.30)); K("bombilya", "#FFE9BE", ilawan("#FFDDA0", 26.0, "#D8D4C8"))
    for n, h in (("pula", "#FF3B30"), ("dilaw", "#FFC21A"), ("berde", "#33D17A"), ("asul", "#3D8BFF"), ("rosas", "#FF6FB5"), ("puti", "#FFE2A6")): K("bumbilya_" + n, h, ilawan(h, 9.0, h)); K("papel_" + n, h, lambda g, h=h: g.out(g.mix(g.noise(g.uv(), 6.0, 3.0) * .25, h, L.halo(h, "#FFFFFF", .4)), .8, spec=.15, sheen=.2))
    K("kable", "#17171A", lambda g: g.out("#17171A", .55, spec=.3)); K("bakal", "#5F666C", lambda g: g.out(g.mix(g.noise(g.pos(), 14.0, 5.0), "#6C7379", "#8A5A3C"), .5, g.bump(g.noise(g.pos(), 60.0, 3.0), .3, .003), metal=.55)); K("bakal_pula", "#C93226", lambda g: g.out(g.mix(g.noise(g.pos(), 20.0, 4.0) * .4, "#D2372B", "#8E2A20"), .4, metal=.2, coat=.2)); K("plastik_puti", "#F2F2EE", lambda g: g.out("#F2F2EE", .38, spec=.45, coat=.15)); K("plastik_pula", "#D8362C", lambda g: g.out("#D8362C", .38, spec=.45, coat=.15)); K("plastik_berde", "#2E9E5B", lambda g: g.out("#2E9E5B", .38, spec=.45, coat=.15))


# --- houses -------------------------------------------------------------------------------------------------------------------------------

def _pinto(g, x, z0, kulay, h=1.92):
    for s in (-1, 1): g.box(x + s * .46 - .05, -.07, z0, x + s * .46 + .05, .04, z0 + h + .06, "tabla_puti", .014, 2)
    g.box(x - .54, -.07, z0 + h, x + .54, .04, z0 + h + .11, "tabla_puti", .014, 2); g.box(x - .42, -.025, z0, x + .42, .04, z0 + h, kulay, .008, 2)
    for a, b in ((.16, .84), (.98, 1.72)): g.box(x - .30, -.045, z0 + a, x + .30, -.01, z0 + b, kulay, .016, 2)
    g.ball(x + .32, -.06, z0 + .92, .05, .05, .05, "bakal", 2)


def _bintana(g, x, w, z0, z1, uri=0, halaman=0):
    """uri 0: panes behind bars; 1: glass slats; 2: sliding capiz squares."""
    g.box(x - w / 2, -.012, z0, x + w / 2, .03, z1, "bintana_ilaw")
    for s in (-1, 1): g.box(x + s * w / 2 - .05, -.075, z0 - .06, x + s * w / 2 + .05, .04, z1 + .06, "tabla_puti", .014, 2)
    for z in (z0 - .05, z1 + .05): g.box(x - w / 2 - .09, -.095, z - .05, x + w / 2 + .09, .04, z + .05, "tabla_puti", .014, 2)
    if uri == 0:
        g.box(x - .022, -.04, z0, x + .022, .0, z1, "tabla_puti", .006, 2)
        for i in range(1, 6): q = x - w / 2 + w * i / 6; g.pole((q, -.055, z0), (q, -.055, z1), .009, "bakal", 6)
    elif uri == 1:
        n = max(4, int((z1 - z0) / .13))
        for i in range(n): g.cbox(x, -.035, z0 + (i + .5) * (z1 - z0) / n, w - .08, .012, (z1 - z0) / n * .86, "bintana_ilaw", .003, 1, rx=32)
        g.box(x - .02, -.07, z0, x + .02, -.0, z1, "tabla_puti", .006, 2)
    else:
        n, m = max(3, round(w / .20)), max(3, round((z1 - z0) / .20))
        for i in range(1, n): q = x - w / 2 + w * i / n; g.box(q - .010, -.030, z0, q + .010, .0, z1, "tabla_dilim", .004, 1)
        for j in range(1, m): q = z0 + (z1 - z0) * j / m; g.box(x - w / 2, -.030, q - .010, x + w / 2, .0, q + .010, "tabla_dilim", .004, 1)
    for i in range(halaman): B.lata(g, x - w / 2 + .18 + i * (w - .36) / max(1, halaman - 1), -.22, z0 + .0, 7 * i + int(abs(x) * 10) + 3, i % 2)
    if halaman: g.box(x - w / 2 - .05, -.36, z0 - .05, x + w / 2 + .05, -.06, z0 - .005, "tabla_puti", .01, 2)


def _bubong(g, x0, x1, d, h, taas, mat, seed, labis=.74):
    ym = d / 2; B.alon_yero(g, x0 - .34, x1 + .34, (-labis, h - .06), (ym, h + taas), mat, seed); B.alon_yero(g, x0 - .34, x1 + .34, (d + .5, h - .04), (ym, h + taas), mat, seed + 1); g.pole((x0 - .36, ym, h + taas + .03), (x1 + .36, ym, h + taas + .03), .085, mat, 12)
    for x in (x0 + .02, x1 - .02):                                              # the gables
        V = A3(*[(x + q, y, z) for q in (-.03, .03) for y, z in ((0.02, h - .02), (d, h - .02), (ym, h + taas - .06))]).reshape(-1, 3); F = [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]; g.add((V, F, [V[list(f)][:, [1, 2]] for f in F]), "tabla_krema")
    n = max(3, round((x1 - x0) / .62))
    for i in range(n + 1): x = x0 + (x1 - x0) * i / n; g.box(x - .03, -labis + .06, h - .17, x + .03, .0, h - .09, "tabla_dilim", .006, 1)


def bahay_k(coll, name, gilid, y, w, pader="pinta_krema", tabla="tabla_krema", yero="yero_pula", pinto="tabla_asul", px=-.9, bintana=((.9, 1.1),), uri=0, taas2=False, seed=1, atras=0.0, kanal=True, d=3.6):
    """One house: its front is drawn towards -y at y = 0 and then turned to the street. gilid: -1 left, 1 right. taas2: two storeys."""
    r = np.random.default_rng(seed); g = X.Geo(seed); x0, x1 = -w / 2, w / 2; h1 = 2.34 if taas2 else 1.10; h = 4.62 if taas2 else 2.62; k = .0
    g.box(x0 - .05, -.16, -.25, x1 + .05, d, .13, "semento", .02, 2); g.box(x0, 0, .10, x1, d, h1, pader, .02, 2); g.box(px - .62, -.52, -.2, px + .62, -.14, .07, "semento", .02, 2)
    if taas2:                                                                   # the upper floor leans out over the lower one
        k = -.26; g.box(x0 - .06, k, h1, x1 + .06, d, h1 + .10, "tabla_dilim", .012, 2)
        for i in range(6): q = x0 + .12 + i * (w - .24) / 5; g.box(q - .05, k - .02, h1 - .12, q + .05, .02, h1, "tabla_dilim", .01, 1)
    else: g.box(x0 - .03, -.05, h1 - .03, x1 + .03, .06, h1 + .05, "tabla_puti", .012, 2)
    n = round(w / .23); q = w / n; g.box(x0 + .02, k + .05, h1 + .05, x1 - .02, d, h, tabla)
    for i in range(n): g.box(x0 + i * q + .004, k + .005 + r.uniform(-.004, .004), h1 + (.10 if taas2 else .05), x0 + (i + 1) * q - .004, k + .06, h, tabla, .008, 2)
    _pinto(g, px, .13, pinto)
    if taas2:
        for x, wd in bintana: _bintana(g, x, wd, .95, 1.92, 0)
        m = X.Geo(seed + 50); _bintana(m, 0, w - .70, h1 + .82, h - .42, uri, 0); V = np.vstack(m.V) + [0, k, 0]; m.V = [V]; g.V.append(V); g.F.extend([tuple(i + g.n for i in f) for f in m.F]); g.UV.extend(m.UV)
        for i, a in enumerate(m.mats):
            if a not in g.mats: g.mats.append(a)
        g.mi.extend([g.mats.index(m.mats[i]) for i in m.mi]); g.rn.extend(m.rn); g.n += len(V)
    else:
        for i, (x, wd) in enumerate(bintana): _bintana(g, x, wd, 1.22, 2.20, uri, 3 if i == 0 else 0)
    _bubong(g, x0, x1, d, h, 1.02, yero, seed, .74 - k)
    if kanal:
        e = -.80 + k; g.tube([(x0 - .38, e, h - .12), (0, e, h - .15), (x1 + .38, e, h - .19)], .055, "yero_abo", 10); s = 1 if px < 0 else -1; g.tube([(s * (w / 2 + .20), e, h - .19), (s * (w / 2 + .18), e * .4, h - .42), (s * (w / 2 + .10), -.08, h - .60), (s * (w / 2 + .10), -.08, .12)], .042, "yero_abo", 9)
    g.box(-px * .15 - .11, -.09, 1.52, -px * .15 + .11, .02, 1.86, "bakal", .012, 2); g.ball(-px * .15, -.10, 1.72, .16, .10, .16, "salamin_bintana", 2)         # the electric meter
    for i in range(int(r.integers(2, 5))): B.lata(g, px + (.85 + .34 * i) * (1 if px < 0 else -1), -.26 - .05 * (i % 2), .02, seed * 3 + i, i % 2)
    o = g.done(name, coll, sharp=38); o.location, o.rotation_euler = (gilid * (HARAP + atras), y, 0), (0, 0, -gilid * math.pi / 2); o["ilaw"] = 1.0; return o


def tindahan(coll, y, seed=70):
    """The sari-sari store: a counter behind bars, shelves full of small things, sachets on strings, an awning."""
    r = np.random.default_rng(seed); g = X.Geo(seed); w, d, h = 3.7, 3.2, 2.62; x0, x1 = -w / 2, w / 2; ku = ("papel_pula", "papel_dilaw", "papel_berde", "papel_asul", "papel_rosas", "papel_puti")
    g.box(x0 - .05, -.16, -.25, x1 + .05, d, .13, "semento", .02, 2)
    for a, b, c, e in ((x0, x1, .1, .92), (x0, x1, 2.10, h), (x0, -1.30, .92, 2.10), (1.30, x1, .92, 2.10)): g.box(a, 0, c, b, .14, e, "pinta_dilaw", .015, 2)
    for x in (x0, x1 - .14): g.box(x, 0, .1, x + .14, d, h, "pinta_dilaw", .015, 2)
    g.box(x0, d - .1, .1, x1, d, h, "pinta_dilaw"); g.box(x0, .02, h - .06, x1, d, h, "tabla_krema"); g.box(x0 + .1, 1.15, .1, x1 - .1, 1.2, h, "tabla_krema"); g.box(-1.42, -.34, .90, 1.42, .16, .98, "tabla", .014, 2)
    for j in range(4):
        z = 1.02 + j * .30; g.box(-1.6, .86, z - .03, 1.6, 1.15, z, "tabla_puti", .006, 1); x = -1.5
        while x < 1.45: a, b, c = r.uniform(.07, .16), r.uniform(.12, .24), r.uniform(.06, .12); m = ku[int(r.integers(0, 6))]; (g.box(x, .90, z, x + a, .90 + c, z + b, m, .008, 1) if r.random() < .6 else g.cyl(x + a / 2, .95, z, z + b, a / 2, m, 14, ch=.006)); x += a + r.uniform(.008, .03)
    for i in range(9):                                                          # sachets
        x, m = -1.16 + i * .29, ku[(i * 5 + 1) % 6]
        for j in range(int(r.integers(4, 8))): g.cbox(x + r.uniform(-.004, .004), .10, 2.02 - j * .088, .075, .010, .078, m, .004, 1, ry=r.uniform(-4, 4))
    for i in range(11): q = -1.25 + i * .25; g.pole((q, .04, .98), (q, .04, 2.10), .008, "bakal", 6)
    for z in (1.35, 1.72): g.pole((-1.3, .04, z), (1.3, .04, z), .008, "bakal", 6)
    g.box(-1.36, -.05, .94, -1.28, .10, 2.16, "tabla_puti", .012, 2); g.box(1.28, -.05, .94, 1.36, .10, 2.16, "tabla_puti", .012, 2); g.box(-1.40, -.06, 2.10, 1.40, .10, 2.20, "tabla_puti", .012, 2); g.ball(0, .52, 2.28, .09, .09, .11, "bombilya", 3); g.pole((0, .52, 2.34), (0, .52, 2.6), .008, "kable", 6)
    B.alon_yero(g, x0 - .1, x1 + .1, (-1.02, 2.20), (.05, 2.56), "yero_berde", seed); [g.pole((x, -.95, 0), (x, -.95, 2.20), .032, "tabla", 10) for x in (x0 + .05, x1 - .05)]; _bubong(g, x0, x1, d, h, .80, "yero_abo", seed + 4, .30)
    g.box(-1.42, -.60, 2.60, 1.42, -.54, 3.02, "tabla_puti", .02, 2); g.box(x0 + .08, -.72, .40, x0 + 1.15, -.42, .46, "tabla", .012, 2); [g.box(x - .025, y_ - .025, 0, x + .025, y_ + .025, .41, "tabla", .006, 1) for x in (x0 + .16, x0 + 1.06) for y_ in (-.68, -.46)]
    g.lathe([(0, 0), (.13, 0), (.15, .30), (.155, .31), (.13, .32), (0, .30)], "plastik_asul", X.at(1.55, -.45, 0), 24); [B.lata(g, 1.30 - .3 * i, -.30, .02, 90 + i, i % 2) for i in range(2)]
    o = g.done("Tindahan", coll, sharp=38); o.location, o.rotation_euler = (HARAP, y, 0), (0, 0, -math.pi / 2); o["ilaw"] = 1.0
    cu = D.curves.new("Karatula", "FONT"); cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude, cu.bevel_depth = "SARI-SARI STORE", .285, "CENTER", "CENTER", .010, .002; cu.font = D.fonts.load(FONT, check_existing=True); cu.materials.append(D.materials[X.M["plastik_pula"]]); q = X.obj("Karatula", cu, coll, (0, -.615, 2.81), (math.pi / 2, 0, 0), o); del q; return o


# --- posts, wires, gate -------------------------------------------------------------------------------------------------------------------

def poste(coll, i, x, y):
    g = X.Geo(200 + i); s = -math.copysign(1, x); g.cyl(x, y, -.3, 5.7, .115, "poste", 14, r1=.085, ch=.01); g.box(x - .55, y - .05, 5.22, x + .55, y + .05, 5.32, "tabla_dilim", .01, 1); [g.lathe([(0, 0), (.035, 0), (.05, .03), (.03, .05), (.045, .08), (0, .10)], "plastik_puti", X.at(x + q, y, 5.32), 12) for q in (-.46, -.18, .18, .46)]
    g.tube([(x, y, 4.05), (x + s * .5, y, 4.32), (x + s * 1.1, y, 4.36), (x + s * 1.35, y, 4.24)], .024, "bakal", 9); g.lathe([(.02, .22), (.05, .20), (.06, .12), (.21, .0), (.215, .012), (.07, .135), (.055, .23)], "yero_berde", X.at(x + s * 1.35, y, 4.04), 26); g.ball(x + s * 1.35, y, 4.03, .13, .13, .16, "bombilya", 3)
    if i in (2, 5): g.cyl(x + s * -.30, y, 4.40, 5.05, .17, "bakal", 18, ch=.02)
    o = g.done(f"Poste_{i}", coll, sharp=40); o["ilaw"] = 1.0; return o


def kawad(coll):
    """Wires: from post to post on each side, across, and to the houses; more of them than anybody needs."""
    r = np.random.default_rng(77); g = X.Geo(77); K_ = [x for x in POSTE if x[0] < 0]; R_ = [x for x in POSTE if x[0] > 0]

    def isa(a, b, lundo, rr=.009): t = np.linspace(0, 1, 15); a, b = A3(*a), A3(*b); P = a + (b - a) * t[:, None]; P[:, 2] -= 4 * lundo * t * (1 - t); g.tube([tuple(p) for p in P], rr, "kable", 5)
    for S_ in (sorted(K_, key=lambda p: p[1]), sorted(R_, key=lambda p: p[1])):
        for (ax, ay), (bx, by) in zip(S_, S_[1:]):
            for q in (-.46, -.18, .18, .46): isa((ax + q, ay, 5.40), (bx + q, by, 5.40), r.uniform(.25, .50))
            for _ in range(4): z = r.uniform(4.45, 5.0); isa((ax, ay, z), (bx, by, z + r.uniform(-.1, .1)), r.uniform(.3, .8), r.uniform(.007, .014))
    for (ax, ay), (bx, by) in zip(sorted(POSTE, key=lambda p: p[1]), sorted(POSTE, key=lambda p: p[1])[1:]): isa((ax, ay, 4.9), (bx, by, 4.95), r.uniform(.4, .8), .010)
    for x, y in POSTE:
        for _ in range(3): s = math.copysign(1, x) if r.random() < .6 else -math.copysign(1, x); isa((x, y, r.uniform(4.6, 5.1)), (s * 3.3, y + r.uniform(-3.5, 3.5), r.uniform(2.7, 3.3)), r.uniform(.1, .4), .008)
        a = np.linspace(0, 6 * math.pi, 60); g.tube([(x + (.17 + .02 * math.sin(q * 3)) * math.cos(q), y + .18, 4.72 + (.17 + .02 * math.cos(q * 2)) * math.sin(q)) for q in a], .008, "kable", 5)
    return g.done("Kawad", coll, sharp=None)


def pingga(coll):
    """The big switch on the post at y = 8.3: a grey box, two copper jaws, a red lever. The lever is an object of its own: turn it about x."""
    x, y, z = KAHON; g = X.Geo(300); g.box(x - .19, y - .02, z - .30, x + .19, y + .10, z + .30, "bakal", .016, 2); g.box(x - .155, y - .035, z - .265, x + .155, y - .01, z + .265, "plastik_puti", .010, 2)
    for s in (-1, 1): g.box(x + s * .075 - .016, y - .10, z + .15, x + s * .075 + .016, y - .02, z + .21, "aluminyo", .004, 1); g.box(x + s * .075 - .020, y - .075, z - .13, x + s * .075 + .020, y - .02, z - .07, "aluminyo", .004, 1)
    g.tube([(x, y + .05, z + .30), (x - .01, y + .10, z + .9), (x, y + .12, 3.2), (x, y + .14, 4.7)], .017, "kable", 8); g.done("Kahon_ng_kuryente", coll, sharp=40); g = X.Geo(301)
    for s in (-1, 1): g.box(s * .075 - .010, -.022, -.02, s * .075 + .010, .008, .30, "aluminyo", .003, 1)
    g.box(-.10, -.03, .27, .10, .016, .31, "bakal_pula", .008, 2); g.pole((0, -.01, .30), (0, -.03, .47), .022, "bakal_pula", 12); g.ball(0, -.035, .50, .075, .075, .085, "bakal_pula", 3); return g.done("Pingga", coll, (x, y - .055, z - .10), sharp=40)


def kanal_na_sira(coll):
    """The broken gutter: one length has come loose and leads the rain of the whole roof out over the road."""
    g = X.Geo(310); P = [(-2.32, 5.30, 2.46), (-2.05, 5.02, 2.40), (-1.72, 4.80, 2.28), tuple(TUBO + [0, 0, .03])]; q = np.linspace(-1.75, 1.75, 11); C = np.array(P); t = np.linspace(0, 1, 14); C = np.stack([np.interp(t, np.linspace(0, 1, 4), C[:, i]) for i in range(3)], 1); T_ = np.gradient(C, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; s = np.cross(T_, [0, 0, 1.0]); s /= np.linalg.norm(s, axis=1)[:, None]; u = np.cross(s, T_)
    for rr in (.082, .074): S_ = C[:, None] + s[:, None] * (np.sin(q) * rr)[None, :, None] - u[:, None] * (np.cos(q) * rr)[None, :, None]; g.add(X.s_grid(S_, None, rr < .08), "yero_abo")
    g.tube([(-2.30, 5.32, 2.60), (-2.10, 5.05, 2.44)], .010, "bakal", 6); return g.done("Kanal_sira", coll, sharp=40)


def tarangkahan(coll):
    """A low wall of blocks, two posts, a wooden gate that stands open; plants look over it."""
    x = TARANGKAHAN[0]; g = X.Geo(320)
    for k, (a, b) in enumerate(((-5.55, -.72), (.72, 2.75))):
        q = X.Geo(321 + k); q.box(0, -.10, -.3, b - a, .10, 1.16, "hollow", .012, 2); q.box(-.03, -.14, 1.16, b - a + .03, .14, 1.23, "semento", .014, 2); o = q.done(f"Bakod_bloke_{k}", coll, (x, a, 0), (0, 0, 90), sharp=40)
    for y in (-.66, .66): g.box(x - .13, y - .13, -.2, x + .13, y + .13, 1.56, "pinta_krema", .02, 2); g.box(x - .17, y - .17, 1.56, x + .17, y + .17, 1.63, "semento", .02, 2); g.ball(x, y, 1.72, .19, .19, .19, "semento", 3)
    m = X.at(x - .06, -.54, 0, rz=68)                                          # the leaf of the gate, open inwards
    for i in range(6): g.add(X.s_box(.028, .135, 1.10 + .10 * math.sin(i / 5 * math.pi), .01, 2), "tabla_pula", m @ X.at(0, .09 + i * .165, .70 + .05 * math.sin(i / 5 * math.pi)))
    for z in (.36, 1.02): g.add(X.s_box(.045, 1.02, .085, .01, 2), "tabla_pula", m @ X.at(.03, .50, z))
    return g.done("Tarangkahan", coll, sharp=40)


# --- the ground, the trees, the fiesta ----------------------------------------------------------------------------------------------------

def sanaw(x, y):
    """Where puddles stand (0 to 1): a long one under the broken gutter down to the torn cable, others at random."""
    r = np.random.default_rng(5); q = np.zeros_like(x); P = [(-1.35, 4.9, 1.05, 1.5, 1.0), (-1.25, 6.7, .80, 1.5, 1.0), (.95, 1.2, .9, 1.3, .9), (.2, 9.6, 1.2, .9, .9)] + [(r.uniform(-1.9, 1.9), float(q_), r.uniform(.4, 1.1), r.uniform(.6, 1.5), r.uniform(.7, 1)) for q_ in np.arange(-16, 41, 2.7)]
    for a, b, c, d, k in P: q = np.maximum(q, k * np.exp(-(((x - a) / c) ** 2 + ((y - b) / d) ** 2) ** 1.4))
    return q


def lupa(coll):
    xs, ys = np.linspace(-2.62, 2.62, 54), np.linspace(-20, 46, 420); gx, gy = np.meshgrid(xs, ys, indexing="ij"); w = sanaw(gx, gy); o = X.terrain("Kalsada", coll, xs, ys, .012 - .010 * (gx / 2.6) ** 2 + X.fbm(gx * 1.3, gy * 1.3, 3, 3) * .010 * (1 - w) - .004 * w, "kalsada", {"tubig": w}); o["no_bevel"] = True; o["basa"], o["patak"] = 0.0, 0.0
    xs = np.unique(np.concatenate([-np.geomspace(140, 2.5, 34), np.linspace(-2.5, 2.5, 6), np.geomspace(2.5, 140, 34)])); ys = np.unique(np.concatenate([np.linspace(-22, 48, 170), -np.geomspace(22, 160, 14), np.geomspace(48, 260, 16)])); gx, gy = np.meshgrid(xs, ys, indexing="ij"); n = X.fbm(gx * .7, gy * .7, 9, 3); d = X.smooth(3.4, 7.0, np.abs(gx) + n * 2) * .95; d = np.where((np.abs(gx) < 6) & ((gy < -20) | (gy > 44)), 1, d); lup = X.terrain("Lupa", coll, xs, ys, np.where(np.abs(gx) < 2.6, -.05, -.010) + 0 * gx, "lupa", {"damo": d}); lup["no_bevel"] = True
    T_ = look.prototypes("Mga_tukal", [B.tukal(f"Tukal_{i}", i + 3) for i in range(5)]); xs, ys = np.r_[-3.02, -2.80, -2.60, 2.60, 2.80, 3.02], np.linspace(-18, 42, 300)
    for s in (-1, 1): x_ = np.linspace(2.58, 3.02, 5) * s; x_ = np.sort(x_); gx, gy = np.meshgrid(x_, ys, indexing="ij"); m = X.smooth(.02, .30, X.fbm(gx * .9 + s, gy * .55, 13, 3)); q = X.terrain(f"Gilid_{s}", coll, x_, ys, 0 * gx - .008, "lupa", {"damo": m}); B.lagay(f"gilid_{s}", q, T_, 34.0, 5 + s, (.45, 1.05), (0, .3), "damo", keep=False, patayo=True)
    return o


def malayo(coll):
    """Trees over the roofs and at both ends of the street, and hills all round."""
    r = np.random.default_rng(31); P, g = [], X.Geo(15); S_ = [(s * r.uniform(8.5, 15), float(y) + r.uniform(-1.5, 1.5)) for y in np.arange(-18, 46, 4.4) for s in (-1, 1)] + [(x + r.uniform(-1, 1), r.uniform(49, 60)) for x in np.arange(-14, 15, 3.6)] + [(x + r.uniform(-1, 1), r.uniform(-34, -25)) for x in np.arange(-14, 15, 3.6)]
    for x, y in S_:
        if -10.5 < x < -4 and -4 < y < 5: continue
        h = r.uniform(4.6, 7.6); g.pole((x, y, -.3), (x, y, h * .55), .22, "balat_puno", 8)
        for j in range(5): t = j * 1.257 + r.random(); P.append((x + math.cos(t) * h * .24, y + math.sin(t) * h * .24, h * (.60 + .11 * (j % 3)), h * .27, h * .27, h * .20))
    P += [(float(x) + r.uniform(-.4, .4), y + r.uniform(-.5, .5), .9 + r.uniform(0, .5), 1.7, 1.2, r.uniform(1.3, 2.0)) for y in (46.6, -22.6) for x in np.arange(-10, 10.1, 1.7)]                    # hedges close both ends of the street
    g.done("Puno_malayo_puno", coll, sharp=None); o = B.yungib("Puno_malayo", coll, P, seed=9, sub=3, gaspang=.2); B.lagay("malayo", o, look.prototypes("Dahon_malaki", [B.dahon_mesh("Dahon_m", .34, .55, "dahon", .2, .3, 3)]), 7.0, 3, (.7, 1.3), (.15, .9)); n, m_ = 180, 12; a = np.linspace(0, 2 * math.pi, n)
    for q, h, s in ((230, 34, 1), (350, 66, 2)):
        t = np.linspace(0, 1, m_); H_ = X.fbm(3.1 + 2.6 * np.cos(a), s * 3.3 + 2.6 * np.sin(a), s, 4); H_ = h * (.35 + .9 * H_.clip(-.3, 1) + .35); P_ = np.stack([np.stack([(q + 60 * v) * np.cos(a), (q + 60 * v) * np.sin(a), H_ * math.sin(v * math.pi / 2) - 3], -1) for v in t], 1); g = X.Geo(s); g.add(X.s_grid(P_, np.stack(np.meshgrid(np.linspace(0, 1, n), t, indexing="ij"), -1)), "bundok"); g.done(f"Bundok_{s}", coll, sharp=None)


def pista(coll):
    """Paper flags and bulbs across the street, hidden until the fiesta."""
    ku = ("pula", "dilaw", "berde", "asul", "rosas", "puti"); out = []
    for k, y in enumerate(np.arange(-12.6, 19.0, 1.55)):
        z, lundo = 3.62 + .10 * math.sin(k * 1.9), .42; t = np.linspace(-1, 1, 31); C = np.stack([2.75 * t, .10 * t * math.sin(k * 2.7), -lundo * (1 - t ** 2)], 1); g = X.Geo(400 + k); g.tube([tuple(c) for c in C], .006, "tali" if k % 2 else "kable", 5)
        if k % 2:                                                               # flags
            for i in range(17): q = -.94 + i * .1175; c = A3(2.75 * q, .10 * q * math.sin(k * 2.7), -lundo * (1 - q * q)); a = math.atan(2 * lundo * q / 2.75); w, h = .118, .27; w_ = A3(math.cos(a), 0, math.sin(a)) * w; V = np.stack([c - w_, c + w_, c + w_ * .5 + [0, .012, -h * .5], c - w_ * .5 + [0, .012, -h * .5], c + [0, .02, -h]]); g.add((V, [(0, 3, 2, 1), (3, 4, 2)], [A3(0, 0, 0, 1, 1, 1, 1, 0).reshape(4, 2), A3(0, 0, .5, 1, 1, 0).reshape(3, 2)]), "papel_" + ku[(i + k) % 6])
        else:
            for i in range(13): q = -.92 + i * .1533; c = A3(2.75 * q, .10 * q * math.sin(k * 2.7), -lundo * (1 - q * q)); g.cyl(*c[:2], c[2] - .045, c[2] + .004, .016, "kable", 8); g.ball(c[0], c[1], c[2] - .085, .078, .078, .098, "bumbilya_" + ku[(i * 5 + k) % 6], 2)
        o = g.done(f"Pista_{'papel' if k % 2 else 'ilaw'}_{k:02d}", coll, (0, y, z), sharp=30); o["ilaw"] = 1.0; X.drive(o, "rotation_euler", f"{.06 + .02 * (k % 3):.3f}*sin(frame*{.070 + .009 * (k % 4):.3f}+{k * 1.3:.2f})", 0); o.hide_render = o.hide_viewport = True; out.append(o)
    return out


def build(coll, sc, seed=1):
    lupa(coll); malayo(coll); q = D.collections.new("Bahay_ni_Nanay"); B.bahay(q); o = q.objects[0]; q.objects.unlink(o); coll.objects.link(o); D.collections.remove(q); o.location, o.rotation_euler = (-5.4, 2.9, 0), (0, 0, math.pi / 2)
    for k, (x, y, h, b) in enumerate(((-6.6, 4.6, 6.6, .8), (-10.8, -3.6, 7.6, -1.0))): B.niyog(coll, x, y, h, b, 60 + k)
    for k, (x, y, h) in enumerate(((-4.4, -4.4, 2.1), (-4.9, -3.2, 1.8), (-4.2, 2.3, 1.9))): B.saging(coll, x, y, h, 80 + k)
    D_ = look.prototypes("Mga_dahon", [B.dahon_mesh(f"Dahon_{i}", w, h, "dahon", k, q_) for i, (w, h, k, q_) in enumerate(((.075, .150, .25, .20), (.085, .135, .15, .30), (.065, .165, .30, .25)))]); F_ = look.prototypes("Mga_bulaklak", [B.bulaklak_mesh()]); B.halaman(coll, D_, F_, ((-3.45, -1.35, .95), (-3.50, -2.6, .85), (-3.40, 1.45, .90), (-3.55, 2.2, .8)), 6)
    KS = ((-1, -15.4, 4.6, dict(pader="pinta_langit", tabla="tabla_puti", yero="yero_abo", px=1.2, bintana=((-.8, 1.4),), uri=1)), (-1, -9.2, 5.2, dict(pader="pinta_rosas", tabla="tabla_krema", yero="yero_berde", px=-1.5, bintana=((.6, 1.3), (1.9, .7)), uri=2, taas2=True)),
          (-1, 5.35, 4.3, dict(pader="pinta_berde", tabla="tabla_krema", yero="yero_pula", px=1.25, bintana=((-.75, 1.5),), uri=0, pinto="tabla_dilim", kanal=False)), (-1, 11.55, 4.9, dict(pader="pinta_krema", tabla="tabla_langit", yero="yero_abo", px=-1.45, bintana=((.9, 1.5),), uri=2, taas2=True, pinto="tabla_pula")),
          (-1, 16.7, 4.2, dict(pader="pinta_melon", tabla="tabla_puti", yero="yero_berde", px=1.1, bintana=((-.8, 1.3),), uri=1)), (-1, 22.2, 5.0, dict(pader="pinta_dilaw", tabla="tabla_berde", yero="yero_pula", px=-1.4, bintana=((1.0, 1.4),), uri=2, taas2=True)), (-1, 27.4, 4.2, dict(pader="pinta_lila", tabla="tabla_krema", yero="yero_abo", px=1.1, bintana=((-.8, 1.3),), uri=0)), (-1, 32.6, 4.8, dict(pader="pinta_langit", tabla="tabla_rosas", yero="yero_pula", px=-1.3, bintana=((.9, 1.3),), uri=1, taas2=True)), (-1, 38.2, 4.8, dict(pader="pinta_krema", yero="yero_berde", px=1.2, bintana=((-.8, 1.3),))),
          (1, -14.6, 5.0, dict(pader="pinta_dilaw", tabla="tabla_rosas", yero="yero_pula", px=1.3, bintana=((-.9, 1.4),), uri=2, taas2=True)), (1, -8.3, 4.6, dict(pader="pinta_berde", tabla="tabla_puti", yero="yero_abo", px=-1.2, bintana=((.8, 1.4),), uri=1, pinto="tabla_pula")), (1, -3.0, 4.6, dict(pader="pinta_melon", tabla="tabla_langit", yero="yero_berde", px=1.2, bintana=((-.8, 1.4),), uri=0)),
          (1, 6.95, 4.7, dict(pader="pinta_langit", tabla="tabla_krema", yero="yero_pula", px=-1.4, bintana=((.9, 1.4),), uri=2, taas2=True)), (1, 11.0 + .95, 3.9, dict(pader="pinta_rosas", tabla="tabla_puti", yero="yero_abo", px=1.0, bintana=((-.7, 1.2),), uri=0)), (1, 17.1, 4.6, dict(pader="pinta_krema", tabla="tabla_berde", yero="yero_berde", px=-1.2, bintana=((.8, 1.3),), uri=1, pinto="tabla_dilim")), (1, 22.4, 4.9, dict(pader="pinta_melon", tabla="tabla_krema", yero="yero_pula", px=1.4, bintana=((-.9, 1.4),), uri=2, taas2=True)), (1, 27.9, 4.4, dict(pader="pinta_berde", tabla="tabla_puti", yero="yero_abo", px=-1.1, bintana=((.8, 1.3),), uri=0)), (1, 33.2, 4.8, dict(pader="pinta_rosas", tabla="tabla_langit", yero="yero_berde", px=1.3, bintana=((-.8, 1.3),), uri=1)), (1, 38.6, 4.6, dict(pader="pinta_dilaw", yero="yero_pula", px=-1.2, bintana=((.8, 1.3),))))
    r = np.random.default_rng(3)
    for k, (s, y, w, a) in enumerate(KS): bahay_k(coll, f"Bahay_{k:02d}", s, y, w, seed=30 + 7 * k, atras=float(r.uniform(0, .18)) if k != 2 else 0.0, **a)
    tindahan(coll, 1.85); tarangkahan(coll); [poste(coll, i, x, y) for i, (x, y) in enumerate(POSTE)]; kawad(coll); pingga(coll); kanal_na_sira(coll); pista(coll)


KULAY = lambda *a: dict(itaas=a)  # noqa: E731
TAO = [("buboy", None, {}), ("nanay", None, {}), ("totoy", None, {}), ("nene", None, {}), ("buboy_laki", None, {}), ("nanay_tanda", None, {}),
       ("nanay", "nanay_gitna", dict(ayos=("pusod",), buhok="#3A3133", uban="#8E8683", kunot=("noo", "gilid"), itaas=("bulaklak", "#2E8F94", "#F8EEDD", "#F2BF48"))),
       ("buboy_laki", "kap_1", dict(itaas=("guhit", "#EDE7DA", "#C23B34", "#C23B34"), ibaba=("pantalon", "#4A4440", "#6B635C"), balat="#8E5836", ayos=("bunot",), taas=1.62, taba=1.08)), ("nanay", "kap_2", dict(itaas=("tuldok", "#7A4FA8", "#F6ECD8", "#F2BF48"), ayos=("pusod",), balat="#C98F62", taas=1.50)),
       ("buboy_laki", "kap_3", dict(itaas=("plain", "#3F9A62", None, "#2F7A4C"), ibaba=("pantalon", "#8A6E4C", "#B08F66"), taas=1.70, balat="#A8714D", ayos=("tusok",))), ("nanay_tanda", "kap_4", dict(itaas=("bulaklak", "#C2566E", "#FBE9DD", "#F2BF48"), taas=1.44, salamin=False)),
       ("totoy", "bata_1", dict(itaas=("plain", "#E4572E", None, "#B83F1E"), ibaba=("shorts", "#3A3A46"), ayos=("tusok",), balat="#B27E5C", taas=1.12)), ("nene", "bata_2", dict(itaas=("guhit", "#F7E3A1", "#3E8ED0", "#3E8ED0"), ibaba=("shorts", "#D9483B"), balat="#A8714D", taas=1.0))]
