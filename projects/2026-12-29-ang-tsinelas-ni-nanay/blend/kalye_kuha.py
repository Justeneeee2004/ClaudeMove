"""kalye_kuha.py: the shots that play in the street: the evening of the rain, the fiesta, the morning he leaves. story.py says what each has to
show; kalye.py is the street (it runs along y; Nanay's gate at y = 0 on the left, the big switch at y = 8.3), gamit_kalye.py its loose things."""
import json
import math

import numpy as np

import bakuran
import gamit
import gamit_kalye as Q
import kalye
import kit as X
import look
from bakuran_kuha import G_, HAWAK, HAWAK2, M, araw_sa_tao
from eksena import D, H, S, T, W, Z, harap, kuha, mj, mv, pulso, rotm, spring, tr, tungo, unit, wob  # noqa: F401
from gamit_bakuran import A3

GABI = dict(ulan=("#22304A", "#4A6384", "#6E87A4", 1.05), dilim=("#04070F", "#0A1424", "#14233A", .40), pista=("#070D26", "#14245A", "#3A4C86", .55))      # overhead, middle, at the roofs, how strong
BASA = [(-1.48, 4.70), (-1.15, 7.45)]                                           # where he stands under the gutter, where the cable lies


# --- light --------------------------------------------------------------------------------------------------------------------------------

def gabi(e, kind, buwan=None, layo=60.0, **g):
    """A night: a sky in three colours with stars, and a moon at buwan (azimuth, height, radius in degrees). The street lamps come from poste_ilaw()."""
    kalye.materials(); e.tago("Bundok"); w = D.worlds.new("Gabi"); e.sc.world = w; q = X.G(w.node_tree)
    for n in list(w.node_tree.nodes): w.node_tree.nodes.remove(n)
    a, b, c, s = GABI[kind]; v = q.vmath("NORMALIZE", q.coord("Generated")); z = v.xyz[2]; k = q.mix(q.step(z, .0, .34), c, q.mix(q.step(z, .22, .85), b, a)); k = q.mix(q.step(z, -.02, -.12), k, "#17151A")
    if kind != "ulan": st = q.voronoi(v, 95.0); k = q.mix(q.step(st, .050, .018) * q.step(q.noise(v, 9.0, 2.0), .42, .62) * q.step(z, .05, .3) * .9, k, "#EAF1FF")
    if buwan:
        az, el, r = (math.radians(x) for x in buwan); d = A3(math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)); c_ = q.vmath("DOT_PRODUCT", v, tuple(d)); m = q.step(c_, math.cos(r * 1.02), math.cos(r * .97)); f = q.noise(v, 34.0, 4.0, .55); k = q.mix(q.step(c_, math.cos(r * 5.5), 1.0) * .30, k, "#8FA4DA"); k = q.mix(m, k, q.mix(q.step(f, .40, .62) * .85, "#FFF3D2", "#A79F92"))
    bg = q.node("ShaderNodeBackground"); q.put(bg.inputs[0], k); o = q.node("ShaderNodeOutputWorld"); w.node_tree.links.new(bg.outputs[0], o.inputs[0]); q.put(bg.inputs[1], q.lerp(m, s, .92) if buwan else s)
    look.volume_range(e.sc, layo, .1, .75); e.tono(**{**dict(saturation=1.10, contrast=4.0, vignette=.20, bloom=.22, lift=(.985, .995, 1.02), gain=(1.02, 1.0, .985)), **g})


def poste_ilaw(e, alin=(0, 1, 2, 3, 4, 7, 8), W_=2600.0, kulay=(1, .74, .44), patay=None, bahay=.60, anino=(0, 1, 2, 7)):
    """The street lamps. patay: {lamp: when it goes out}; the houses beside it go out with it. bahay: how bright windows are."""
    t = e.t; L_ = {}; off = {}
    for i in alin:
        p = kalye.LAMPARA[i]; o = e.ilaw(f"Poste_{i}", p, (p[0], p[1], 0), W_, kulay, kind="SPOT", spec=.9, shadow=i in anino); o.data.spot_size, o.data.spot_blend, o.data.shadow_soft_size = math.radians(148), .85, .11; L_[i] = o
        if patay and i in patay: k = off[i] = 1 - mj((t - patay[i]) / .07) + .55 * ((t > patay[i] + .10) & (t < patay[i] + .15)); e.isulat(o.data, "energy", W_ * k); e.isulat(D.objects[f"Poste_{i}"], '["ilaw"]', k)
    for o in e.sc.objects:
        if not o.name.startswith(("Bahay_", "Tindahan")) or "ilaw" not in o: continue
        if off: j = min(off, key=lambda i: abs(kalye.POSTE[i][1] - o.location.y)); e.isulat(o, '["ilaw"]', off[j] * bahay)
        else: o["ilaw"] = bahay
    return L_


def mukha(e, who, loc, aim, W_, color=(1, .90, .76), size=.9, spec=.25, name="Mukha", shadow=False):
    """A lamp for somebody's face; the wet or dusty air does not see it."""
    o = e.ilaw(name, loc, aim, W_, color, size, only=(who,) if isinstance(who, str) else who, spec=spec, shadow=shadow); o.data.volume_factor = 0.0; return o


def basang_daan(e, basa=1.0): o = D.objects["Kalsada"]; o["basa"] = basa; e.isulat(o, '["patak"]', e.t); e.sc.eevee.use_raytracing = True


def buhos(e, y0, y1, n=3200, ulap=.022, x=3.2, **k):
    """The rain of the evening between y0 and y1: threads, splashes, wet air in which the lamps make cones. After e.kamera()."""
    Q.ulan(e, -x, y0, x, y1, n=n, **k); Q.talsik(e, -2.6, y0, 2.6, y1, n=int(n * .45)); look.air("Ulan", e.C, -7, y0 - 6, -.2, 7, y1 + 24, 6.5, ulap, "#B9CCE4", .35)


def sayaw(e, k, x, y, hd, hz=2.3, taas=.095, gewang=.060, wide=.085, z0=0.0):
    """Dances on the spot: he treads from one foot to the other, hips and shoulders go against each other."""
    t = e.t; p = np.pi * hz * (t - e.t0); s = np.sin(p); k.stand(x, y, hd, sway=.2, wide=wide, bend=.030 + .020 * np.cos(2 * p)); up = lambda q: taas * np.clip(q, 0, 1) ** .8 + z0  # noqa: E731
    k.home = (x, y, hd, wide, 12.0, (up(s), up(-s))); f, l = harap(hd); k.T = np.broadcast_to(k.T, (e.N, 3)) - (gewang * s)[:, None] * l; k._c = {}; k.turn("root", y=9 * s, z=9 * np.cos(p), add=True); k.turn("spine03", y=-13 * s, z=-8 * np.cos(p), add=True); k.turn("spine01", y=-7 * s, z=-8 * np.cos(p), add=True); return s


def kaway(e, una, hz=2.3):
    """The arms of the dance: one goes up when the other comes down. una: 0 or 1, which half of the beat."""
    d = 1 / hz; up, dn = dict(hand=(.25, -.05, .95), palm=(-.5, .8, 0), elbow=(.95, .1, -.2), f="open", d=d * .9), dict(hand=(-.55, .75, .2), palm=(-.4, .2, -.9), elbow=(.95, -.2, -.3), f="fist", d=d * .9); return [(e.t0 - d + d * i, S(.135, .035, .205) if (i + una) % 2 else S(.115, .175, -.085), up if (i + una) % 2 else dn) for i in range(int((e.t1 - e.t0) * hz) + 4)]


# --- the third time: in the rain ----------------------------------------------------------------------------------------------------------

@kuha("kalye")
def s10(e):
    """A shower under the broken gutter, shampoo on his head; behind him hangs a cable that nobody looks at."""
    gabi(e, "ulan"); poste_ilaw(e); basang_daan(e); e.kasama("buboy"); x, y = BASA[0]; t = e.t; t0 = e.t0; p = np.pi * 2.3 * (t - t0)
    k = e.tao("buboy", lambda k: sayaw(e, k, x, y, 14), look=[(t0, W(-.4, 1.2, .9)), (e.w(1), W(-.1, 1.6, .5)), (e.w(4) + .1, W(-.3, 1.4, .8))], head=.7, tilt=8 * np.sin(p + .5), R=kaway(e, 0), L=kaway(e, 1), face=[(t0, dict(M["tawa"], jaw=.45, squint=.85, lids=.15)), (e.w(1), dict(M["ngiti"], jaw=.30, smile=1, funnel=.25)), (e.w(4), dict(M["tawa"], jaw=.55, squint=.9))], quiet=((0, 999),))
    Q.bula(e, "buboy"); c, R, h, _ = k.ulo(); tuktok = c + mv(R, A3(0, .02, h[2] + .16)); Q.agos(e, kalye.TUBO, tuktok); Q.wisik(e, tuktok + A3(0, 0, .02), 260, (.45, 1.6), (.2, 1.7)); Q.kable(e, kalye.KABLE)
    e.kamera([(t0, (-.05, .95, .30)), (e.t1, (-.42, 1.95, .42), e.t1 - t0)], [(t0, (-1.12, 4.7, .66)), (e.t1, (-1.20, 4.7, .66), e.t1 - t0)], [(t0, 30.0), (e.t1, 31.0, 2.4)], focus=(x, y - .1, .9), fstop=3.5, hand=.7)
    mukha(e, "buboy", (-.30, 2.9, 1.55), (x, y, .95), 38); mukha(e, "buboy", (-2.6, 6.3, 2.3), (x, y, .9), 60, (.62, .80, 1), .8, .6, "Gilid"); buhos(e, .6, 13.5); e.salita("3", 800, 420, 1.9, 300, "yellow", t0 + .22, dikit=True, glow=1.0)


@kuha("kalye")
def s11(e):
    """The same push as in shot 6: Nanay in the rain, blue light in her face."""
    gabi(e, "ulan"); poste_ilaw(e, alin=(0, 7, 8, 9)); basang_daan(e); e.kasama("nanay"); x, y, hd = .90, -2.0, 166; t, t0 = e.t, e.t0; f, l = harap(hd); z = e.suot("nanay", "L"); s = gamit.tsinelas("Hawak_R", e.C, False); u = e.w(0)
    k = e.tao("nanay", lambda k: k.stand(x, y, hd, sway=.4, wide=.15, z=z), look=[(t0, W(*BASA[0], .8))], head=.7, talk=True, lean=[(t0, 4, 0, 0), (u, 13, -3, 8, .3)], shift=[(t0, *(-f * .16), 0), (u + .05, 0, 0, 0, .35)], shz=3,
              R=[(t0, S(.16, -.02, .10), dict(hand=(.1, .3, .9), palm=(-.3, .9, .1), elbow=(.9, -.2, -.3), f="hold")), (u + .02, S(.17, -.04, .27), dict(hand=(.05, -.15, .95), palm=(-.2, .9, .3), elbow=(.95, -.1, .1), f="hold", d=.28))], L=[(t0, S(.12, .02, -.28), dict(hand=(.1, .3, -.9), palm=(-.9, 0, 0), elbow=(.8, -.4, 0), f="soft")), (u + .1, S(.20, .20, -.12), dict(hand=(.2, .9, .3), palm=(-.4, .2, -.8), elbow=(.8, -.2, -.3), f="open", d=.3))],
              face=[(t0, dict(G_, wide=.8)), (e.w(2, 1) + .1, dict(M["galit"], jaw=.3))], quiet=((0, 999),)); k.hold("R", s, HAWAK); D.collections["Tao_nanay"].objects.link(s); m = e.mata("nanay").mean(0); p0, p1 = A3(x, y, 0) + f * 3.1 + l * .55 + A3(0, 0, .95), m + f * .95 + l * .20 + A3(0, 0, -.06)
    e.kamera([(t0, p0), (t0 + .08, p0, .06), (t0 + .85, p1, .78), (e.t1, p1 + f * -.05, .8)], [(t0, (x, y, .90)), (t0 + .08, (x, y, .90), .06), (t0 + .85, m + f * .1 + A3(0, 0, -.03), .78)], 34, focus=[(t0, (x, y, 1.2)), (t0 + .85, m + f * .14, .78)], fstop=4.5, hand=1.4)
    fl = .36 + .05 * np.sin(t * 13) * np.sin(t * 7.3 + 1) + .28 * sum(np.exp(-((t - q) / .10) ** 2) for q in (e.w(0, 1) + .20, e.w(2, 1) + .22)); b = mukha(e, "nanay", m + f * 2.4 - l * .7 + A3(0, 0, -.9), m, 1, (.42, .70, 1), .5, .5, "Koryente"); e.isulat(b.data, "energy", 95 * fl); mukha(e, "nanay", m + f * 1.9 + l * .8 + A3(0, 0, .5), m, 26, (1, .86, .70), .8, .3); mukha(e, "nanay", (x - 1.0, y - 1.8, 2.5), (x, y, 1.2), 60, (.60, .78, 1), .7, .6, "Gilid")
    buhos(e, -8.0, 2.6, n=2600)


@kuha("kalye")
def s12(e):
    """Past his hip and out of the picture; a hard clack; then the lamps die one after another, the last one above him."""
    t, t0 = e.t, e.t0; daan = e.w(0) + .34; klak = daan + .24; un = e.w(2) - .06; pt = {5: un, 4: un + .20, 3: un + .42, 2: un + .66, 1: un + .92, 8: un + 1.16, 7: un + 1.16, 0: un + 1.22}; gabi(e, "ulan"); poste_ilaw(e, alin=(0, 1, 2, 3, 4, 5, 7, 8), patay=pt); basang_daan(e); e.kasama("buboy"); x, y = BASA[0]
    dil = mj((t - pt[0]) / .12); bg = next(n for n in e.sc.world.node_tree.nodes if n.type == "BACKGROUND"); e.isulat(e.sc.world.node_tree, f'nodes["{bg.name}"].inputs[1].default_value', GABI["ulan"][3] * (1 - .80 * dil))
    j0, j1 = daan - .20, daan + .26; u = np.clip((t - j0) / (j1 - j0), 0, 1); talon = .26 * 4 * u * (1 - u); lipat = -.30 * mj((t - j0) / (j1 - j0)); hd = 14

    def pose(k): b = .012 + .075 * (mj((t - j0 + .18) / .15) - mj((t - j0) / .06)) + .085 * (mj((t - j1 + .02) / .08) - mj((t - j1 - .10) / .25)); k.stand(x + lipat, y, hd, sway=.3, bend=b, wide=.075, z=talon); k.home = (x + lipat, y, hd, .075, 10, (talon + .05 * np.sin(u * math.pi), talon))
    up = dict(hand=(.3, .2, .9), palm=(-.3, .8, 0), elbow=(.9, 0, -.3), f="open", d=.16); lo = dict(hand=(-.5, .5, .6), palm=(-.6, .2, 0), elbow=(.9, -.1, -.5), f="soft", d=.4)
    k = e.tao("buboy", pose, look=[(t0, W(.7, -1.5, 1.2)), (daan + .02, W(-.6, 4.3, .2)), (klak + .16, W(-2.2, 7.6, 1.3), .8), (un + .30, W(-1.0, 3.0, 3.4), .7), (un + .95, W(1.0, 2.6, 3.7), .8), (pt[0] + .12, W(-.35, .5, .9))], head=.75, lookd=.22, R=[(t0, S(.16, .12, .02), up), (daan, S(.24, .02, .16), up), (klak + .5, S(.10, .16, -.16), lo)], L=[(t0, S(.16, .12, .02), up), (daan, S(.24, .02, .20), up), (klak + .5, S(.10, .16, -.16), lo)], lean=[(t0, -5, 0, 0), (daan, -4, 14, 0, .2), (klak + .3, 0, 0, 0, .3)],
              face=[(t0, dict(M["takot"], jaw=.35)), (daan - .02, dict(M["gulat"], jaw=.8), .1), (klak + .05, dict(M["gulat"], jaw=.25, pucker=.4), .12), (un + .35, dict(M["kaba"], jaw=.15), .2), (pt[0] + .05, dict(M["kaba"], press=1, wide=.9), .15)], quiet=((t0, un), (pt[0], 999)))
    Q.bula(e, "buboy"); c, R, h, _ = k.ulo(); dulo = np.where((np.abs(lipat) > .10)[:, None], np.stack([np.full(e.N, x), np.full(e.N, y), np.full(e.N, .02)], 1), c + mv(R, A3(0, .02, h[2] + .10))); Q.agos(e, kalye.TUBO, dulo); Q.wisik(e, dulo + A3(0, 0, .02), 190, (.45, 1.5), (.2, 1.5)); Q.kable(e, kalye.KABLE)
    tsinelas_sa_tubig(e, daan, klak); mukha(e, "Tsinelas", (-.1, .2, 1.7), (-1.0, 4.2, .3), 150, size=1.2, name="Pula"); e.kamera([(t0, (-.62, 1.75, .46)), (e.t1, (-.30, -.55, .74), e.t1 - t0)], [(t0, (-1.12, 4.7, .62)), (un, (-.98, 4.7, .84), 1.0), (e.t1, (-.55, 4.7, 1.16), 1.8)], [(t0, 28.0), (e.t1, 27.0, 2)], focus=[(t0, (x, y - .1, .8)), (e.t1, (x - .3, y - .1, .8))], fstop=5.6, hand=.9)
    fi = mukha(e, "buboy", (-.30, 2.7, 1.55), (x, y, .95), 34); e.isulat(fi.data, "energy", 34 * (1 - .90 * dil)); mukha(e, "buboy", (-2.6, 6.3, 2.3), (x, y, .9), 46, (.55, .75, 1), .8, .6, "Gilid"); buhos(e, -1.2, 14, n=3400)


LAKTAW = A3(-1.50, 5.62, .03)                                                   # where the slipper skips on the puddle, just behind his heels


def tsinelas_sa_tubig(e, daan, klak, kamay=(.62, -1.35, 1.12), name="Tsinelas"):
    """Low over the water, one skip on the puddle, up to the lever of the switch: it passes him at the time daan and hits at klak."""
    t = e.t; a = np.array(kamay); pa = LAKTAW; b = kalye.KAHON + A3(.03, -.16, .30); y0 = BASA[0][1]; v = (pa[1] - a[1]) / .62; t1 = daan + (pa[1] - y0) / v; ta = t1 - .62; s = gamit.tsinelas(name, e.C, False, 1.12); u = np.clip((t - ta) / .62, 0, 1); w = np.clip((t - t1) / (klak - t1), 0, 1)
    P = np.where((t < t1)[:, None], a + (pa - a) * u[:, None] + A3(0, 0, 1) * (4 * .10 * u * (1 - u))[:, None], pa + (b - pa) * w[:, None] + A3(0, 0, 1) * (4 * .07 * w * (1 - w))[:, None]); f = np.maximum(t - klak, 0); P = P + np.stack([.55 * f, -1.3 * f, 1.2 * f - 4.9 * f * f], 1); P[:, 2] = np.maximum(P[:, 2], .02)
    e.bakas(s, P, rotm((0, 0, 1), 200.0) @ rotm((1, 0, 0), 9.0) @ rotm((.10, .06, 1), 1500 * (np.minimum(t, klak) - daan) + 500 * np.minimum(f, .45))); e.nakikita(s, [(e.t0 - .1, bool(ta <= e.t0)), (max(ta, e.t0), True)]); saboy(e, pa, t1); return s, P, t1


def saboy(e, p, t1, n=46, laki=1.0, seed=3):
    """A splash where something meets the puddle at t1."""
    r = np.random.default_rng(seed); Q._ulan_mat(); X.shader("saboy", "#DCEAF6", lambda g: g.out("#DCEAF6", .06, spec=.8, emit="#BFD9EE", glow=.14), shadow=False); g = X.Geo(5); g.ball(0, 0, 0, 1, 1, 1, "saboy", 2); me = g.mesh("Saboy_patak", None); u = np.maximum(e.t - t1, 0)
    for i in range(n):
        a = r.random() * 6.283; v = A3(math.cos(a) * r.uniform(.3, 1.3) - .15, math.sin(a) * r.uniform(.3, 1.3) + .9, r.uniform(1.1, 3.0)) * laki ** .5; P = np.asarray(p) + v * u[:, None] + np.stack([0 * u, 0 * u, -4.9 * u * u], 1); end = 2 * v[2] / 9.8; o = X.obj(f"Saboy_{i}", me, e.C); o.visible_shadow = False; s = r.uniform(.010, .032) * laki; e.bakas(o, P, K=np.stack([np.full(e.N, s * .8), np.full(e.N, s * .8), np.full(e.N, s * 1.5)], 1))
        e.nakikita(o, [(e.t0 - .1, False), (max(t1, e.t0), True), (min(t1 + end, e.t1 + .05), False)])


def mata_sa_dilim(e, who, mata=1.5, ngipin=1.1):
    """In the dark only eyes and teeth shine: the white of the eyes gives light by itself."""
    m = D.materials[X.M["L_ulo_" + who]]; g = X.G(m.node_tree); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); ss = b.inputs["Subsurface Weight"].links[0].from_socket; k = b.inputs["Base Color"].links[0].from_socket
    for q in list(b.inputs["Emission Strength"].links) + list(b.inputs["Emission Color"].links): m.node_tree.links.remove(q)
    m.node_tree.links.new(k, b.inputs["Emission Color"]); g.put(b.inputs["Emission Strength"], (1.0 - X.V(g, ss) * (1 / .15)) * mata); n = next(n for n in D.materials[X.M["L_ngipin"]].node_tree.nodes if n.type == "BSDF_PRINCIPLED"); n.inputs["Emission Strength"].default_value = ngipin


@kuha("kalye")
def s13(e):
    """Black. Two white eyes, a grin with a gap; then two more pairs of eyes."""
    gabi(e, "dilim", vignette=.05, bloom=.30); basang_daan(e); poste_ilaw(e, alin=(), bahay=0.0); [o.__setitem__("ilaw", 0.0) for o in e.sc.objects if o.name.startswith("Poste_")]; e.kasama("buboy", "totoy", "nene"); t, t0 = e.t, e.t0; x, y = -.05, 3.0; a = e.w(0) + .02; b = e.w(3) - .10
    e.tao("buboy", lambda k: k.stand(x, y, 0, sway=.4), look=[(t0, W(x - 2.2, y - 2.4, .95), .3), (t0 + .62, W(x + 2.2, y - 2.4, .95), .3), (e.w(2), W(x, y - 3, .95), .8), (b + .30, W(x + .8, y - 2.4, 1.0), .3), (e.w(4), W(x, y - 3, .95), .8)], lookd=.16, face=[(t0, dict(wide=1, inner=.7, press=.5, iris=-.1)), (t0 + .30, dict(wide=1, inner=.6, smile=.35, upper=.35, jaw=.10)), (e.w(1), dict(M["kaba"], smile=.7, upper=.6, jaw=.16, stretch=.5, press=0)), (e.w(4), dict(smile=1, upper=.75, stretch=.6, jaw=.14, wide=.9, inner=.8), .18)], blink=(t0 + .50, e.w(2) + .12, e.w(4) - .08), rate=99, quiet=())
    for n, dx, dz, w in (("totoy", -.41, .34, b), ("nene", .41, .30, b + .24)):
        e.tao(n, lambda k: k.stand(x + dx, y + dz, 0, sway=.4), look=[(t0, W(x + dx, y - 3, .95)), (w + .35, W(x, y - .3, .95), .4), (e.w(4) + .05, W(x + dx * .4, y - 3, .95), .8)], face=[(t0, dict(lids=1)), (w, dict(lids=1)), (w + .10, dict(wide=1, inner=.8, iris=-.2), .10)], quiet=((0, 999),))
    [mata_sa_dilim(e, n) for n in ("buboy", "totoy", "nene")]
    e.kamera((x, y - 2.05, .93), (x, y, .90), 38, focus=(x, y - .18, .93), fstop=6.3, hand=.35); mukha(e, ("buboy", "totoy", "nene"), (1.9, 5.4, 1.5), (x, y, .8), 2.6, (.42, .60, 1), 1.6, .0, "Gilid"); buhos(e, .5, 8, n=1300, ulap=.010); e.salita("SABLAY!", 540, 370, 1.25, 168, "red", a, tilt=-4, glow=2.2)


# --- the fiesta ---------------------------------------------------------------------------------------------------------------------------
LUMA = dict(luma=1, kulay="#CC4640")                                            # the old pair, tied with wire
MAKULAY = ("#2F7FD0", "#35A35C", "#F2A62B", "#8A4FC2", "#E9E4DA", "#E2589B", "#26374E", "#E0702C")
TSN = dict(kulay="#26374E", gitna="#D8DCE2")                                    # what grown Buboy wears himself


def pista(e, W_=150.0, y=(-13.6, -10.5, -7.4, -4.3, -1.2, 1.9, 5.0, 8.1, 11.2, 15.5), anino=(), hangin=.010, **g):
    """The fiesta: flags, bulbs, and the light that the bulbs give; the street lamps stay on, softer."""
    gabi(e, "pista", **{**dict(saturation=1.0), **g}); e.labas("Pista"); poste_ilaw(e, W_=1500, bahay=.9, anino=()); ku = ((1, .78, .50), (1, .66, .52), (1, .84, .60), (.90, .84, 1))
    for i, q in enumerate(y): o = e.ilaw(f"Pista_{i}", (.5 * (-1) ** i, q, 3.0), (0, q, 0), W_, ku[i % 4], kind="POINT", spec=.5, shadow=i in anino); o.data.shadow_soft_size = .30; o.data.volume_factor = .5
    look.air("Pista", e.C, -6, -17, -.2, 6, 26, 5.4, hangin, "#FFD9A8", .35); return None


def bisig(e, uri, i=0):
    """What the arms of somebody in the crowd do. Returns the keys of both."""
    t0, t1 = e.t0, e.t1
    if uri == "palakpak": T_ = np.arange(t0 - .2 + .07 * i, t1 + .5, .21); f = lambda sg: [(float(a), S(-.045 + .085 * (j % 2), .235, -.075), dict(hand=(-.45, .75, .5), palm=(-.95, .1, 0), elbow=(.9, -.1, -.5), f="flat", d=.19)) for j, a in enumerate(T_)]; return f(1), f(-1)  # noqa: E731
    if uri == "bewang": q = [(t0, S(.035, -.015, -.335), dict(hand=(-.55, .45, -.55), palm=(-.7, .2, .4), elbow=(1, -.35, .1), f="soft"))]; return q, q
    if uri == "krus": return [(t0, S(-.13, .175, -.165), dict(hand=(-.95, .10, .15), palm=(0, -.9, -.3), elbow=(.9, .1, -.4), f="soft"))], [(t0, S(-.11, .205, -.215), dict(hand=(-.95, .05, .1), palm=(0, -.9, -.3), elbow=(.9, .1, -.4), f="soft"))]
    if uri == "taas": q = [(t0, S(.10, .06, .27), dict(hand=(.1, .05, .95), palm=(-.2, .9, 0), elbow=(.95, 0, -.1), f="open")), (t0 + .30 + .1 * i, S(.13, .02, .24), dict(hand=(.2, .05, .95), palm=(-.2, .9, 0), elbow=(.95, 0, -.1), f="open", d=.28))]; return q, q
    if uri == "bibig": return [(t0, H(.04, .16, -.15), dict(hand=(-.6, -.2, .75), palm=(-.2, -.95, 0), elbow=(.8, .1, -.6), f="flat"))], [(t0, S(.0, .20, -.22), dict(hand=(-.7, .5, .2), palm=(-.3, -.8, -.2), elbow=(.9, -.1, -.4), f="soft"))]
    return None, None


def nanonood(e, sino, tingin, landas=None):
    """The crowd: (who, x, y, where they look, their arms, their mood). landas: {who: a movement of its own}."""
    for i, (n, x, y, hd, uri, mood) in enumerate(sino):
        R, L = bisig(e, uri, i); z = e.suot(n, "LR", kulay=MAKULAY[(i * 3 + 1) % 8]); w = (-1) ** i * .6
        e.tao(n, landas[n](z) if landas and n in landas else lambda k: k.stand(x, y, hd, sway=.7, weight=w, z=z), look=[(e.t0, W(tingin))], head=.6, tilt=4 * (-1) ** i, face=[(e.t0, M[mood] if isinstance(mood, str) else mood)], R=R, L=L, rate=3.0)


def nakakalat(e, spots, sukat=1.1):
    """Slippers that lie about: (x, y, z, turned, tipped, rolled, colour)."""
    for i, (x, y, z, rz, rx, ry, c) in enumerate(spots): o = gamit.tsinelas(f"Kalat_{i}", e.C, i % 2 == 0, sukat, kulay=MAKULAY[c % 8] if isinstance(c, int) else c); o.location, o.rotation_euler = (x, y, z), (math.radians(rx), math.radians(ry), math.radians(rz))


KALAT = ((.62, 6.9, .018, 40, 0, 0, 0), (-.55, 6.85, .018, -70, 0, 0, 1), (.80, 6.15, .018, 110, 0, 0, 2), (-.85, 5.9, .018, 15, 0, 180, 3), (.35, 5.55, .018, -20, 0, 0, 5), (-.38, 5.2, .018, 160, 0, 0, 7), (1.25, 5.3, .018, 75, 0, 0, 4), (-1.30, 6.6, .018, -120, 0, 180, 0), (.95, 7.7, .018, 200, 0, 0, 1), (-.95, 7.6, .018, 20, 0, 0, 2))      # round the can
ASO = (.86, 4.35)                                                               # where the dog sits


def hagis(e, ob, gR, gP, T_, b, dur, taas=.5, ikot=900.0, dulo=np.eye(3), dulas=(0, 0), axis=(.12, .1, 1), kuha_=None):
    """A slipper that is in the hand (gR, gP: its track there), leaves at T_, lands on b after dur seconds and slides on by dulas. Seen from kuha_ on."""
    t = e.t; i = int(np.argmin(np.abs(t - T_))); a = gP[i]; b = np.asarray(b, float); u = np.clip((t - T_) / dur, 0, 1); w = np.clip((t - T_ - dur) / .38, 0, 1); P = a + (b - a) * u[:, None] + A3(0, 0, 1) * (4 * taas * u * (1 - u))[:, None] + A3(*dulas, 0) * (1 - (1 - w) ** 2)[:, None] + A3(0, 0, 1) * (.05 * np.abs(np.sin(math.pi * np.minimum(w * 1.6, 1))) * np.hypot(*dulas) / .4)[:, None]
    R = np.asarray(dulo) @ rotm(axis, ikot * dur * (u - 1) + 140 * np.hypot(*dulas) * (1 - (1 - w) ** 2)); h = t < T_; e.bakas(ob, np.where(h[:, None], gP, P), np.where(h[:, None, None], gR, R)); e.nakikita(ob, [(e.t0 - .1, bool(kuha_ is None or kuha_ <= e.t0))] + ([(kuha_, True)] if kuha_ and kuha_ > e.t0 else [])); return P


@kuha("kalye")
def s16(e):
    """Ten slippers, ten misses. The can has not moved."""
    pista(e, anino=(6,), vignette=.16); e.kasama("buboy_laki", "kap_1", "kap_2", "kap_3", "kap_4", "bata_1", "bata_2"); t, t0 = e.t, e.t0; o = Q.lata_preso(e.C); o.location = kalye.LATA + A3(0, 0, .016); o.rotation_euler.z = math.radians(200); Q.bilog(e.C, 0, 6.5); Q.aso(e.C, *ASO, 180); nakakalat(e, KALAT[2:8] + ((.10, -1.75, 3.24, 90, 76, 0, 5), (-.72, 1.35, 3.33, 20, 80, 0, 0), (.95, -1.75, 3.36, -30, 82, 0, 2)))
    x, y = .52, 1.05; T_ = [t0 + .36 + .53 * i for i in range(7)]; z = e.suot("buboy_laki", "LR", **TSN); up, th, ku = dict(hand=(.05, -.45, .85), palm=(-.1, .75, .6), elbow=(.9, -.3, .1), f="hold", d=.17), dict(hand=(-.05, .92, .25), palm=(-.2, .3, -.9), elbow=(.8, 0, -.1), f="open", d=.13), dict(hand=(-.75, .55, 0), palm=(-.2, -.6, -.7), elbow=(.9, -.1, -.4), f="hold", d=.17)
    R = [(t0 - .3, S(-.12, .24, -.17), ku)] + [q for T0 in T_ for q in ((T0 - .16, S(.13, -.15, .25), up), (T0, S(.03, .42, .07), th), (T0 + .21, S(-.12, .24, -.17), ku))]; L = [(t0, S(-.02, .20, -.23), dict(hand=(-.8, .55, .1), palm=(-.1, -.3, .9), elbow=(.85, -.2, -.5), f="flat"))]
    le = [(t0, 0, 0, 0)] + [q for T0 in T_ for q in ((T0 - .16, -7, 3, -12, .17), (T0 + .02, 13, -3, 14, .13), (T0 + .24, 3, 0, 0, .18))]; land = [((.46, 6.62, .018), .52, .55, (.10, .32), 30), ((-.42, 6.05, .018), .50, .50, (.27, .16), -60), ((.60, 7.55, .46), .54, .62, (.4, 2.6), 0), ((-.36, 6.9, .018), .56, .60, (-.12, .5), 80), ((-.50, 7.5, .74), .52, .48, (-.6, 2.6), 0), ((.30, 6.1, .018), .50, .45, (-.16, .18), 150), ((-.03, 7.6, .85), .50, .30, (0, 3.0), 0)]
    k = e.tao("buboy_laki", lambda k: k.stand(x, y, 180, sway=.3, wide=.17, z=z), look=[(t0, W(*kalye.LATA))], head=.7, R=R, L=L, lean=le, shift=[(t0, 0, 0, 0)] + [q for T0 in T_ for q in ((T0 - .16, 0, -.06, -.02, .17), (T0 + .02, 0, .10, -.05, .13), (T0 + .24, 0, 0, 0, .18))], shz=5, face=[(t0, dict(press=.8, knit=.6, squint=.4)), (T_[2] + .3, dict(M["galit"], jaw=.2)), (T_[4] + .3, dict(M["kaba"], jaw=.35, dila=0)), (T_[6] + .3, dict(M["lungkot"], jaw=.5, inner=1))]); gR, gP = k.grip("R", HAWAK); tr_ = np.tile(A3(0, 5.0, .8), (e.N, 1))
    for i, T0 in enumerate(T_):
        b, dur, taas, dul, rz = land[i]; s = gamit.tsinelas(f"Hagis_{i}", e.C, i % 2 == 0, 1.12, kulay=MAKULAY[(i * 3 + 2) % 8]); P = hagis(e, s, gR, gP, T0, b, dur, taas, 800 + 90 * i, rotm((0, 0, 1), rz), dul, kuha_=T0 - .34 if i else None); q = (t > T0) & (t < T0 + dur); tr_[q] = P[q]
        if b[2] > .1: e.nakikita(s, [(e.t0 - .1, i == 0), (max(e.t0, T0 - .34), True), (T0 + dur + .10, False)])
    b_ = [gamit.tsinelas(f"Bitbit_{j}", e.C, j % 2 == 0, 1.1, kulay=MAKULAY[(j * 5 + 4) % 8]) for j in range(4)]; LR, LP = k.grip("L")
    for j, q in enumerate(b_): e.bakas(q, LP + A3(0, .03, .025 + .030 * j), rotm((0, 0, 1), 90 + 14 * (-1) ** j)); e.nakikita(q, [(e.t0 - .1, True), (T_[2 * j if 2 * j < 7 else 6] + .2, False)] if j else [(e.t0 - .1, True)])
    nanonood(e, (("kap_1", 1.92, 2.6, 205, "palakpak", "tawa"), ("kap_2", -1.75, 1.7, 150, "bibig", "gulat"), ("kap_3", -1.95, 3.3, 148, "krus", "ngiti"), ("kap_4", 1.65, .2, 200, "bewang", "pilyo"), ("bata_1", -1.18, 4.3, 160, "taas", "tawa"), ("bata_2", 1.36, 3.15, 200, "palakpak", "tawa")), spring(tr_, 2.5, .9))
    e.kamera([(t0, (.17, 7.36, .135)), (e.t1, (.12, 7.24, .13), e.t1 - t0)], [(t0, (.10, 2.0, .24)), (e.t1, (.10, 2.0, .26), 4)], 28, focus=[(t0, (0, 6.5, .1)), (t0 + .9, (0, 4.8, .5), .6)], fstop=16, hand=.5); mukha(e, "Lata", (.7, 7.9, .9), kalye.LATA + A3(0, 0, .07), 5, (1, .90, .78), .5, .5, "Lata"); mukha(e, "buboy_laki", (-.4, 3.9, 1.9), (x, y, 1.2), 55, (1, .88, .70), 1.0)


@kuha("kalye")
def s16b(e):
    """The very patient dog."""
    pista(e, anino=(6,)); e.kasama("buboy_laki", "kap_3", "bata_1"); t, t0 = e.t, e.t0; x, y = ASO; A = Q.aso(e.C, x, y, 180); s = gamit.tsinelas("Sa_ulo", e.C, True, 1.12, kulay=MAKULAY[2]); tahol = e.t1 - .42; tap = t0 + .10; nakakalat(e, KALAT[2:6])
    hop = np.exp(-((t - tahol) / .050) ** 2); lapag = np.exp(-np.maximum(t - tap, 0) * 9) * np.sin(np.maximum(t - tap, 0) * 30) * (t > tap); hx = -6 + 7 * hop - 5 * lapag + 5 * mj((t - t0 - .45) / .35) * (1 - mj((t - tahol + .25) / .2)); hz_ = 3 * np.sin(t * 1.1); Ru = rotm((0, 0, 1), hz_) @ rotm((1, 0, 0), hx); u = A["ulo"]; p0 = A3(*u.location); e.bakas(u, p0 + np.stack([0 * t, -.012 * hop, .010 * hop - .012 * np.abs(lapag)], 1), Ru)
    H_ = rotm((0, 0, 1), 180.0); D_ = rotm((0, 0, 1), 64.0) @ rotm((0, 1, 0), 5.0); base = A3(x, y, 0); Pu = base + mv(H_, p0 + np.stack([0 * t, -.012 * hop, .010 * hop - .012 * np.abs(lapag)], 1) + mv(Ru, A3(.005, .0, .187))); d = np.maximum(tap - t, 0); fly = A3(-.5, -3.2, 2.2) * d[:, None]; e.bakas(s, Pu + fly + A3(0, 0, 1) * (.055 * hop)[:, None], H_ @ Ru @ D_ @ rotm((.1, .1, 1), -900 * d)); e.nakikita(s, [(t0 - .1, True)])
    ta = mj((t - tap - .12) / .10) * (1 - mj((t - t0 - .85) / .10))              # the eyes go up to the thing, then to us
    for sg, m in zip((-1, 1), A["mata"]): q = A3(*m.location); e.bakas(m, q + np.stack([.004 * np.sin(t * .9) * (1 - ta), 0 * t, .015 * ta - .002], 1))
    pik = np.exp(-((t - t0 - .88) / .075) ** 2) + np.exp(-((t - tahol) / .09) ** 2) * .8; antok = .42 * mj((t - t0 - .95) / .3)
    for L in A["talukap"]: e.bakas(L, A3(*L.location) + np.stack([0 * t, 0 * t, .030 - .058 * np.clip(np.maximum(pik, antok) + .12, 0, 1)], 1))
    k_ = 1 + .020 * np.sin((t - t0) * 4.2); e.bakas(A["katawan"], base + A3(0, 0, .001), H_, np.stack([k_, k_, 1 + .010 * np.sin((t - t0) * 4.2)], 1)); z = e.suot("buboy_laki", "LR", **TSN); e.tao("buboy_laki", lambda k: k.stand(.30, 1.05, 178, sway=.4, wide=.15, z=z), look=[(t0, W(*kalye.LATA))], lean=[(t0, 6, 0, 0), (t0 + .9, 20, 0, 0, .5)], face=[(t0, M["lungkot"])])
    nanonood(e, (("kap_3", -1.45, 2.4, 150, "bibig", "tawa"), ("bata_1", 1.62, 2.6, 190, "bibig", "tawa")), A3(x, y, .5)); e.kamera([(t0, (x - .20, y + 1.50, .47)), (e.t1, (x - .17, y + 1.32, .48), 1.6)], (x + .01, y, .425), 47, focus=(x, y + .1, .47), fstop=3.2, hand=.5); mukha(e, ("Aso", "Aso_ulo", "Aso_mata_-1", "Aso_mata_1", "Aso_talukap_-1", "Aso_talukap_1", "Aso_buntot", "Sa_ulo"), (x - .9, y + 1.5, 1.2), (x, y, .4), 15, (1, .90, .76), .7, .4)


GITNA = A3(-.12, -7.10, 0)                                                      # where Nanay stands and throws at the fiesta


def liwanag_sa_lata(e, p=kalye.LATA, W_=900): o = e.ilaw("Sa_lata", A3(*p) + A3(.3, -.7, 4.2), p, W_, (1, .84, .58), kind="SPOT", spec=.4); o.data.spot_size, o.data.spot_blend, o.data.shadow_soft_size = math.radians(26), .55, .06; return o


@kuha("kalye")
def s17(e):
    """A duel, seen from the ground: she steps into the picture, the crowd parts, far behind stands the can."""
    pista(e, anino=(2, 3), vignette=.22); e.kasama("nanay_gitna", "buboy_laki", "kap_1", "kap_2", "kap_3", "kap_4", "bata_1", "bata_2"); t, t0 = e.t, e.t0; x, y = GITNA[:2]; c = A3(.02, 2.5, 0); o = Q.lata_preso(e.C); o.location = c + A3(0, 0, .016); o.scale = (1.75,) * 3; Q.bilog(e.C, *c[:2], r=.60); liwanag_sa_lata(e, c, 1100); nakakalat(e, [(a + .02, b - 4.0, z, *q) for a, b, z, *q in KALAT]); kisl = t0 + 1.02; hub = e.w(4) - .02; ab = hub + .30; bab = ab + .34
    zl = e.suot("nanay_gitna", "LR", **LUMA); e.nakikita(D.objects["Suot_nanay_gitna_R"], [(t0 - .1, True), (ab + .02, False)]); f, _ = harap(180); lift = mj((t - hub) / .30) * (1 - mj((t - bab) / .32)); bare = mj((t - ab) / .05); paa = {}

    def pose(k):
        k.walk([(x, y - .70), (x, y)], t0 - .35, t0 + .62, step=.35, first="L", swing=.5, z=zl); k.turn("spine03", x=4 * lift, y=-11 * lift, add=True); B = [b for b in k.order if b.startswith(("upperleg", "lowerleg", "foot.", "toe")) and b.endswith(".R")]; D0 = {b: np.broadcast_to(k.D[b], (e.N, 3, 3)).copy() for b in B}
        a = np.broadcast_to(k.at("foot.R"), (e.N, 3)) + A3(0, 0, 1) * (.40 * lift - zl * bare * (1 - lift))[:, None] - f * (.255 * lift)[:, None]; paa["R"] = a; k.foot("R", a, np.broadcast_to(A3(math.sin(math.radians(172)), -math.cos(math.radians(172)), 0), (e.N, 3)), -104 * lift); on = (t > hub - .04)[:, None, None]; k.D.update({b: np.where(on, k.D[b], D0[b]) for b in B}); k._c = {}
    dn = dict(hand=(.05, .10, -.99), palm=(-.95, -.1, 0), elbow=(.9, -.4, 0), f="relax"); q = S(.040, .020, -.375); hw = dict(hand=(0, .15, -.99), palm=(.15, .95, .15), elbow=(.6, -.8, .1))  # noqa: E731
    R = lambda k: [(t0, q, dn), (kisl, q, dict(dn, f="open", d=.10)), (kisl + .16, q, dict(dn, f="hold", d=.12)), (kisl + .36, q, dict(dn, f="soft", d=.18)), (ab, W(pulso(paa["R"] + A3(.01, -.060, .075), hw["hand"], hw["palm"])), dict(hw, f="open", d=.32)), (ab + .07, W(pulso(paa["R"] + A3(.01, -.060, .075), hw["hand"], hw["palm"])), dict(hw, f="hold", d=.07)), (bab + .26, S(.060, .050, -.345), dict(hand=(.05, .15, -.98), palm=(-.9, 0, 0), elbow=(.9, -.4, 0), f="hold", d=.34))]  # noqa: E731
    k = e.tao("nanay_gitna", pose, look=[(t0, W(*c))], head=.8, R=R, L=[(t0, q, dn)], face=[(t0, M["payapa"])]); s = gamit.tsinelas("Hubad", e.C, False, 1.0, **LUMA); k.hold("R", s, HAWAK); e.nakikita(s, [(t0 - .1, False), (ab + .02, True)]); D.collections["Tao_nanay_gitna"].objects.link(s)
    P_ = dict(kap_1=((.55, -1.2), (1.28, -1.0), .10), kap_2=((-.30, -1.6), (-1.15, -1.5), .16), kap_3=((-.15, .9), (-1.55, 1.0), .05), kap_4=((.35, .2), (1.55, .5), .20), bata_1=((-.10, -2.6), (-.92, -2.8), .02), bata_2=((.62, -2.5), (1.18, -2.6), .08)); tn = A3(x, y, 1.3)
    for i, n in enumerate(P_): a, b, d = P_[n]; z = e.suot(n, "LR", kulay=MAKULAY[(i * 3 + 1) % 8]); w = lambda k: k.walk([a, b], t0 + d - .15, t0 + d + .90, step=.36, z=z); e.tao(n, w, look=[(t0, W(tn))], head=.75, limit=(88, 38), face=[(t0, M[("gulat", "ngiti", "payapa", "gulat", "gulat", "tawa")[i]])])
    z = e.suot("buboy_laki", "LR", **TSN); e.tao("buboy_laki", lambda k: k.walk([(.10, -.35), (.98, -.10)], t0 + .12, t0 + 1.2, step=.45, z=z), look=[(t0, W(tn))], head=.8, limit=(88, 38), face=[(t0, M["gulat"]), (t0 + 1.0, M["pilyo"])])
    e.kamera([(t0, (.156, -8.95, .16)), (e.t1, (.156, -8.72, .15), e.t1 - t0)], [(t0, (.156, 2.5, .46)), (e.t1, (.156, 2.5, .40), 3.5)], 40, focus=(x, y, .6), fstop=16, hand=.4); mukha(e, "nanay_gitna", (1.25, -8.7, 1.9), (x, y, .6), 34, (1, .84, .62), .9, .3)


@kuha("kalye")
def s18(e):
    """One flight behind the slipper; it meets the can; then up after it, past the bulbs and across the moon."""
    t, t0 = e.t, e.t0; ta, tama = t0 - .06, e.w(2) - .10; a, b = A3(-.10, -6.3, 1.10), A3(0, 6.42, .13); v = (b[1] - a[1]) / (tama - ta); u = np.clip((t - ta) / (tama - ta), 0, 1); T_ = np.maximum(t - tama, 0); B_ = np.where(T_ < 1.15, T_, 1.15 + (T_ - 1.15) * .30); P = a + (b - a) * u[:, None] + A3(0, 0, 1) * (u * (1 - u))[:, None] + np.stack([-.35 * T_, -1.3 * T_, 1.9 * T_ - 4.9 * T_ ** 2], 1); P[:, 2] = np.maximum(P[:, 2], .02)
    K = np.stack([.05 * B_, 6.5 + .8 * B_, .016 + 7.03 * B_ - 2.5 * B_ ** 2], 1); y1 = 4.62; s = np.maximum(t - (ta + (y1 + .80 - a[1]) / v), 0); h = 1.9 / v; yc = np.where(s > 0, y1 + v * np.minimum(s, h) - v * v / 3.8 * np.minimum(s, h) ** 2, P[:, 1] - .80); w = mj(s / .55); C = np.stack([(P[:, 0] + .03) * (1 - w) + .10 * w, yc, (a[2] + (b[2] - a[2]) * u + u * (1 - u) + .10) * (1 - w) + .52 * w], 1)
    tm = tama + 1.25; i = int(np.argmin(np.abs(t - tm))); d = unit(K[i] + A3(0, 0, .09) - C[i]); pista(e, buwan=(math.degrees(math.atan2(d[1], d[0])), math.degrees(math.asin(d[2])), 5.4), anino=(3, 5), vignette=.20)
    w2 = mj((t - tama - .02) / .36)[:, None]; dr = unit(A3(-.012, 1, -.055) * (1 - w2) + unit(spring(K, 9, 1.0) + A3(0, 0, .09) - C) * w2); e.kasama("buboy_laki", "kap_1", "kap_2", "kap_3", "kap_4", "bata_1", "bata_2")
    e.kamera(C, C + dr * 3.0, [(t0, 24.0), (tama + .30, 24.0, .1), (tama + 1.25, 50.0, .95)], focus=np.where((t < tama)[:, None], P, K), fstop=11, hand=.25); o = gamit.tsinelas("Tsinelas", e.C, False, 1.12, **LUMA); e.bakas(o, P, rotm((0, 0, 1), 188.0) @ rotm((1, 0, 0), -6 + 5 * np.sin(t * 9)) @ rotm((.08, .05, 1), 780 * (np.minimum(t, tama) - tama) + 500 * np.minimum(T_, .5)))
    q = Q.lata_preso(e.C); e.bakas(q, K, rotm((1, .22, 0), -640 * B_) @ rotm((0, 0, 1), 200.0), np.full(e.N, 1.25)); Q.bilog(e.C, 0, 6.5); liwanag_sa_lata(e); nakakalat(e, KALAT); mukha(e, ("Tsinelas", "Lata"), (1.6, 5.0, 2.6), (0, 6.4, .3), 60, (1, .88, .70), 1.0, .5, "Bagay")
    ta_ = np.where((t < tama)[:, None], P, K); A = Q.aso(e.C, .12, 2.65, 0); y = np.clip((P[:, 1] - 1.4) / 1.2, -1, 1); [e.bakas(m, A3(*m.location) + np.stack([.006 * sg * 0 * t, 0 * t, .012 + .010 * y], 1)) for sg, m in zip((-1, 1), A["mata"])]; e.bakas(A["ulo"], A3(*A["ulo"].location), rotm((1, 0, 0), -9 * (1 + y)))
    up = lambda i: [(t0, S(.06, .10, -.25), dict(hand=(-.2, .7, .5), palm=(-.7, .3, -.4), elbow=(.8, -.3, -.5), f="soft")), (tama + .16 + .04 * i, S(.12, .04, .26), dict(hand=(.15, .05, .95), palm=(-.2, .9, 0), elbow=(.95, 0, -.1), f="open", d=.2))]  # noqa: E731
    for i, (n, x, y_, hd, m0, m1) in enumerate((("bata_1", -.60, -1.60, 78, "gulat", "tawa"), ("bata_2", .60, -1.42, -76, "gulat", "tawa"), ("kap_1", -1.42, .35, 70, "gulat", "tawa"), ("kap_2", 1.50, -.35, -72, "ngiti", "tawa"), ("kap_3", -1.38, 4.35, 60, "payapa", "gulat"), ("kap_4", 1.36, 4.75, -58, "ngiti", "tawa"))): z = e.suot(n, "LR", kulay=MAKULAY[(i * 3 + 1) % 8]); e.tao(n, lambda k: k.stand(x, y_, hd, sway=.5, z=z), look=[(t0, W(spring(ta_, 4, .9)))], head=.85, limit=(88, 44), face=[(t0, M[m0]), (tama + .15, M[m1])], R=up(i), L=up(i + 1), quiet=((0, 999),))
    z = e.suot("buboy_laki", "LR", **TSN); ul = dict(hand=(-.75, -.15, .55), palm=(-.5, -.3, -.75), elbow=(.95, .15, .3), f="flat"); U_ = [(t0, S(.06, .16, -.30), dict(hand=(-.2, .8, .1), palm=(-.6, .1, -.7), elbow=(.85, -.4, -.4), f="soft")), (t0 + 1.28, H(.225, .02, .10), dict(ul, d=.35))]; e.tao("buboy_laki", lambda k: k.stand(.98, 1.25, -62, sway=.4, z=z), look=[(t0, W(spring(ta_, 4, .9)))], head=.85, limit=(88, 44), face=[(t0, dict(M["pilyo"])), (t0 + .85, dict(M["gulat"], jaw=.8), .2)], R=U_, L=U_, quiet=((0, 999),))
    e.alikabok([(0, 6.35, .03, tama - .02, .26)], tulak=(0, .15)); e.salita("SAPUL!", 540, 350, 1.25, 172, "yellow", e.w(4), tilt=4, dikit=True, glow=1.1)


@kuha("kalye")
def s19(e):
    """His mouth hangs open; the can comes down behind him; he laughs, points at it, points at himself, and hears his own question."""
    pista(e, anino=(1, 2), vignette=.18); e.kasama("nanay_gitna", "buboy_laki", "kap_1", "kap_2", "kap_3", "bata_1", "bata_2"); t, t0 = e.t, e.t0; n_, b_ = A3(-.35, -7.05, 0), A3(.39, -6.50, 0); zn = e.suot("nanay_gitna", "L", **LUMA); zb = e.suot("buboy_laki", "LR", **TSN); bag = t0 + .34
    f = t - bag; u1, u2, u3 = .56, .30, 1.1; z = np.where(f < 0, 4.0 * -f + 4.0 * f * f, 0) + np.where((f >= 0) & (f < u1), 4 * .36 * (f / u1) * (1 - f / u1), 0) + np.where((f >= u1) & (f < u1 + u2), 4 * .09 * ((f - u1) / u2) * (1 - (f - u1) / u2), 0); g = np.clip(f, 0, None); d = .42 * np.minimum(g, u1 + u2) + .30 * (1 - np.exp(-np.maximum(g - u1 - u2, 0) * 2.2)); o = Q.lata_preso(e.C, .018); lay = mj((f - u1) / .28); K = np.stack([-.10 + .20 * d, -3.55 - .55 * d, z + .016 + .058 * lay], 1)
    e.bakas(o, K, rotm((0, 0, 1), 25.0) @ rotm((0, 1, 0), 90 * lay + 0 * t) @ rotm((0, 0, 1), -500 * (d - .3) * lay) @ rotm((1, .3, 0), 620 * np.minimum(f - u1, 0)), np.full(e.N, 1.35)); e.alikabok([(-.10, -3.6, .03, bag, .22)])
    pg = lambda sg: [(t0 - .1 + .19 * j, S(-.178, .215, -.120 + .045 * sg * (-1) ** j), dict(hand=(-.12, .93, .35), palm=(-.98, 0, 0), elbow=(.9, -.2, -.5), f="flat", d=.18)) for j in range(8)] + [(t0 + 1.72, S(.030, -.012, -.300), dict(hand=(-.55, .45, -.55), palm=(-.7, .2, .4), elbow=(1, -.35, .1), f="soft", d=.45))]  # noqa: E731
    bm, nm = W(*(b_ + A3(0, -.1, 1.50))), W(*(n_ + A3(.05, 0, 1.38)))
    e.tao("nanay_gitna", lambda k: k.stand(*n_[:2], 6, sway=.4, z=zn), look=[(t0, W(*(n_ + A3(0, -.60, .98)))), (t0 + 1.35, W(-1.5, -9.2, 1.25), .7), (e.w(8) - .05, bm, .50)], lookd=.5, head=.6, R=pg(1), L=pg(-1), lean=[(t0, 5, 0, 0), (t0 + 1.5, -2, 0, 0, .5)], tilt=-5 * mj((t - e.w(8)) / .5), blink=(t0 + .9, e.w(5), e.w(8) - .12), quiet=((e.w(8), 999),), face=[(t0, dict(smile=.35, lids=.15)), (t0 + 1.4, dict(smile=.45, lids=.30, brow=.35), .4), (e.w(8) + .05, dict(mouthSmileLeft=.75, mouthSmileRight=.30, browOuterUpLeft=.9, squint=.2), .35)], rate=99)
    tu = dict(hand=(.86, -.42, -.28), palm=(-.2, -.3, -.9), elbow=(.5, -.6, .3), f="point"); ba = dict(hand=(-.55, .45, -.55), palm=(-.7, .2, .4), elbow=(1, -.35, .1), f="soft"); da = dict(hand=(-.92, .02, .28), palm=(0, -1, 0), elbow=(.85, .1, -.5), f="open")
    e.tao("buboy_laki", lambda k: k.stand(*b_[:2], -10, sway=.6, z=zb), look=[(t0, nm), (e.w(5), W(*(b_ + A3(-.2, -1.6, 1.05))), .4), (e.w(7), nm, .75)], head=.7, talk=True, L=[(t0, S(.035, -.015, -.335), ba)], R=[(t0, S(.05, .20, -.26), dict(ba, hand=(-.4, .8, .1), palm=(-.3, .1, -.9))), (e.w(1) + .06, S(.315, -.095, -.10), dict(tu, d=.34)), (e.w(2) - .05, S(.285, -.075, -.08), dict(tu, d=.2)), (e.w(3), S(.325, -.10, -.11), dict(tu, d=.2)), (e.w(5) + .1, S(.07, .16, -.30), dict(ba, hand=(-.4, .8, .1), palm=(-.3, .1, -.9), d=.45)), (e.w(6) - .02, S(-.15, .150, -.13), dict(da, d=.40)), (e.w(7), S(-.15, .165, -.14), dict(da, d=.15)), (e.w(7) + .16, S(-.15, .148, -.13), dict(da, d=.12)), (e.t1 + .1, S(-.10, .17, -.22), dict(da, d=.5))], lean=[(t0, 3, 0, 0), (e.w(1), -4, 0, -8, .35), (e.w(4), 2, 0, 0, .5), (e.w(9), 5, 0, 0, .5)],
          face=[(t0, dict(M["gulat"], smile=.3)), (e.w(1), dict(M["tawa"], jaw=.3, squint=.5, wide=.2, brow=.9), .25), (e.w(4) + .05, dict(smile=.75, squint=.25, brow=.8, inner=.4), .3), (e.w(8), dict(smile=.40, inner=.75, brow=.45), .4), (e.w(9, 1) + .04, dict(inner=1, frown=.35, press=.25, wide=.15), .32)], tilt=5 * mj((t - e.w(4)) / .4))
    nanonood(e, (("kap_1", -1.15, -2.9, 8, "palakpak", "tawa"), ("kap_2", 1.35, -3.3, -14, "taas", "tawa"), ("kap_3", -.70, -1.4, 4, "taas", "ngiti"), ("bata_1", -1.05, -4.3, 10, "taas", "tawa"), ("bata_2", 1.15, -4.6, -14, "palakpak", "tawa")), A3(-.3, -6.9, 1.3)); e.kamera([(t0, (-.02, -9.10, 1.32)), (e.t1, (-.02, -8.92, 1.33), e.t1 - t0)], (-.03, -6.6, 1.11), 33.5, focus=[(t0, (.2, -6.7, 1.4)), (bag + .1, (.2, -6.7, 1.4), .1)], fstop=8, hand=.7)
    mukha(e, "nanay_gitna", (.55, -8.7, 2.0), n_ + A3(0, 0, 1.2), 30, (1, .94, .85), .9); mukha(e, "buboy_laki", (-.35, -8.5, 2.1), b_ + A3(0, 0, 1.35), 34, (1, .94, .85), .9, name="Mukha_B")


@kuha("kalye")
def s20(e):
    """One eyebrow, half a smile, as if it had never been a secret."""
    pista(e, anino=(1,), vignette=.20); e.kasama("nanay_gitna"); t, t0 = e.t, e.t0; x, y = -.40, -7.05; z = e.suot("nanay_gitna", "L", **LUMA); bm = W(.20, -5.95, 1.53); gb = dict(hand=(-.55, .45, -.55), palm=(-.7, .2, .4), elbow=(1, -.35, .1), f="soft"); ki = dict(mouthSmileRight=.95, mouthSmileLeft=.20, browOuterUpRight=1.0, browInnerUp=.15, browDownLeft=.95, eyeSquintLeft=.55, cheeks=.2)
    e.tao("nanay_gitna", lambda k: k.stand(x, y, 158, sway=.5, z=z), look=[(t0, bm)], head=.75, talk=True, R=[(t0, S(.030, -.012, -.300), gb)], L=[(t0, S(.030, -.012, -.300), gb)], face=[(t0, dict(smile=.40, squint=.15)), (e.w(1) - .02, ki, .38), (e.w(7, 1) + .08, dict(ki, smile=.35, mouthSmileRight=.8, squint=.35), .4)], tilt=tr(t, [(t0, 0.0), (e.w(1), -6.0, .5)]), blink=(e.w(1) - .18, e.w(7, 1) + .12), rate=99)
    e.kamera([(t0, (-.16, -5.84, 1.40)), (e.t1, (-.19, -5.98, 1.40), e.t1 - t0)], [(t0, (x + .01, y, 1.265)), (e.t1, (x + .01, y, 1.28), e.t1 - t0)], 41, focus=(x, y + .19, 1.36), fstop=3.2, hand=.6)
    mukha(e, "nanay_gitna", (.55, -5.9, 1.95), (x, y, 1.33), 22, (1, .95, .87), .7); mukha(e, "nanay_gitna", (-1.4, -8.0, 2.3), (x, y, 1.3), 30, (1, .72, .55), .6, .5, "Gilid")


@kuha("kalye")
def s20b(e):
    """His smile goes out; into his eye, where something red and small begins to turn."""
    pista(e, anino=(1,), vignette=.24); e.kasama("buboy_laki"); t, t0 = e.t, e.t0; x, y, hd = .36, -6.50, -8; f, l = harap(hd); z = e.suot("buboy_laki", "LR", **TSN); lt = mj((t - t0 - .15) / 1.2)
    for o in list(e.sc.objects):
        if o.type == "LIGHT" and o.data.animation_data is None: e.isulat(o.data, "energy", o.data.energy * (1 - .72 * lt))
    k = e.tao("buboy_laki", lambda k: k.stand(x, y, hd, sway=.0, z=z), look=[(t0, W(*(A3(x, y, 1.533) + f * 30)))], head=1.0, alive=0.0, breathe=0.0, face=[(t0, dict(inner=1, frown=.30, press=.2, wide=.2, smile=.1)), (t0 + .75, dict(inner=1, wide=1, brow=.3, iris=-.10, luha=.5, jaw=.10), .6)], quiet=((0, 999),), lid=.0); R, _ = k.gp("head"); R = np.broadcast_to(R, (e.N, 3, 3)); h = mv(R, A3(0, -1, 0)); E_ = np.broadcast_to(k.at("eye.L"), (e.N, 3)); m = e.mata("buboy_laki"); u = mj((t - t0 - .05) / 1.75); q = u ** .55
    d = np.exp(np.log(1.02) * (1 - u) + np.log(.088) * u); A = m * (1 - q[:, None]) + (E_ + h * .010) * q[:, None]; e.kamera(A + h * d[:, None] + l * (.10 * (1 - u))[:, None] + A3(0, 0, .02) * (1 - u)[:, None], A + A3(0, 0, -.05) * (1 - q)[:, None], 36, focus=A + h * .012, fstop=[(t0, 3.2), (t0 + 1.6, 18.0, 1.0)], hand=.25, near=.02)
    s = gamit.tsinelas("Tsinelas", e.C, False, .080); g = mj((t - t0 - .62) / .55); e.bakas(s, E_ + h * .0165 + A3(0, 0, .0004), np.broadcast_to(R @ rotm((1, 0, 0), 62.0), (e.N, 3, 3)) @ rotm((.1, .2, 1), 60 + 420 * np.maximum(t - t0 - .7, 0) ** 1.4), np.maximum(g, .001)); e.nakikita(s, [(t0 - .1, False), (t0 + .62, True)]); s.visible_shadow = False
    c = A3(x, y, 1.5) + f * .2; mukha(e, "buboy_laki", c + f * 1.3 + l * .9 + A3(0, 0, .5), c, 24, (1, .94, .86), .8, spec=0); mukha(e, "Tsinelas", E_.mean(0) + f * .30 + l * .22 + A3(0, 0, .24), E_.mean(0), 1.1, (1, .92, .85), .15, .4, "Munti"); lw = 1 - mj((t - t0 - .15) / .55)
    for o in e.sc.objects:                                                      # their reflections would lie as grey patches on the eye
        if o.type == "LIGHT": e.isulat(o.data, "specular_factor", o.data.specular_factor * lw)


# --- the third time again, seen from the other side ----------------------------------------------------------------------------------------

@kuha("kalye")
def s23(e):
    """Low over the water behind him: the end of the cable jumps, sparks run towards his bare heels, and a slipper goes past his hip."""
    gabi(e, "ulan"); poste_ilaw(e, alin=(0, 1, 7, 8, 9)); basang_daan(e); e.kasama("buboy", "nanay"); x, y = BASA[0]; t, t0 = e.t, e.t0; p = np.pi * 2.3 * (t - t0); daan = e.t1 - .13
    e.tao("buboy", lambda k: sayaw(e, k, x, y, 14), look=[(t0, W(-.4, 1.2, .9))], head=.7, tilt=8 * np.sin(p + .5), R=kaway(e, 0), L=kaway(e, 1), face=[(t0, M["tawa"])]); Q.bula(e, "buboy"); c, R, h, _ = e.k["buboy"].ulo(); tuktok = c + mv(R, A3(0, .02, h[2] + .16)); Q.agos(e, kalye.TUBO, tuktok); Q.wisik(e, tuktok + A3(0, 0, .02), 260, (.45, 1.6), (.2, 1.7))
    g = np.random.default_rng(4); T_ = np.sort(g.uniform(t0 - .2, e.t1, 11)); lk = sum(np.exp(-np.maximum(t - q, 0) * 11) * (t >= q) for q in T_); d = A3(*kalye.KABLE) + np.stack([.05 * np.sin(t * 31) * lk, .04 * np.cos(t * 27) * lk, .085 * lk], 1); Q.kable(e, d, talon=.5 * lk); L_ = [(-1.15, 7.30, .02), (-1.02, 6.75, .02), (-1.22, 6.15, .02), (-1.46, 5.55, .02), (-1.52, 5.05, .02), (-1.49, 4.86, .02)]; Q.kuryente(e, d, L_, t0 + .30, e.t1 + .2, (-.90, 8.5, .25), bilis=1.80, lakas=1.3).data.specular_factor = .05      # or the wet road in front of the lens burns out
    nx, ny = .36, -1.35; hg = daan - .52; z = e.suot("nanay", "L"); e.tao("nanay", lambda k: k.stand(nx, ny, tungo((nx, ny), (x, y)), sway=.3, wide=.17, z=z), look=[(t0, W(x, y, .7))], head=.7, R=[(t0, S(.17, -.06, .24), dict(hand=(.05, -.2, .95), palm=(-.2, .9, .3), elbow=(.95, -.1, .1), f="hold")), (hg - .12, S(.15, -.20, .22), dict(hand=(.05, -.5, .85), palm=(-.2, .8, .5), elbow=(.95, -.2, .1), f="hold", d=.3)), (hg + .04, S(-.05, .34, -.02), dict(hand=(-.2, .9, -.2), palm=(-.2, -.2, -.9), elbow=(.8, 0, .1), f="open", d=.14))], lean=[(t0, 6, -3, -8), (hg - .10, -4, 0, -20, .3), (hg + .06, 22, 0, 22, .16)], face=[(t0, dict(G_, jaw=.5))], quiet=((0, 999),))
    tsinelas_sa_tubig(e, daan, daan + .24, (nx - .25, ny + .35, 1.05)); mukha(e, "Tsinelas", (-.6, 6.4, 1.5), (-1.2, 4.2, .4), 90, size=1.0, name="Pula"); mukha(e, "nanay", (.2, 1.6, 2.2), (nx, ny, 1.1), 90, (.95, .92, .90), .9, .3); mukha(e, "buboy", (-.55, 7.3, 1.6), (x, y, .8), 34, (.62, .80, 1), .9, .5, "Gilid")
    e.kamera([(t0, (-.80, 8.85, .30)), (e.t1, (-.90, 8.22, .27), e.t1 - t0)], [(t0, (-1.06, 5.4, .44)), (e.t1, (-1.10, 4.8, .50), e.t1 - t0)], [(t0, 31.0), (e.t1, 37.0, 2.2)], focus=[(t0, (-1.15, 7.3, .05)), (e.t1 - .2, (-1.45, 5.0, .4), 1.8)], fstop=6.3, hand=.8); buhos(e, -3.5, 9.5, n=3200)


@kuha("kalye")
def s23b(e):
    """The slipper meets the switch: sparks die one step behind him, the lamps go out, he dances on and knows nothing."""
    t, t0 = e.t, e.t0; klak = e.w(7) + .02; daan = klak - .24; un = klak + .26; pt = {1: un, 3: un + .08, 5: un + .12, 2: un + .20, 4: un + .26, 0: un + .36, 7: un + .44, 8: un + .44}; gabi(e, "ulan"); poste_ilaw(e, alin=(0, 1, 2, 3, 4, 5, 7, 8), patay=pt); basang_daan(e); e.kasama("buboy"); x, y = BASA[0]; p = np.pi * 2.3 * (t - t0); dil = mj((t - pt[0]) / .16)
    bg = next(n for n in e.sc.world.node_tree.nodes if n.type == "BACKGROUND"); e.isulat(e.sc.world.node_tree, f'nodes["{bg.name}"].inputs[1].default_value', GABI["ulan"][3] * (1 - .48 * dil)); e.tao("buboy", lambda k: sayaw(e, k, x, y, 22), look=[(t0, W(-.2, 1.5, .9))], head=.7, tilt=8 * np.sin(p + .5), R=kaway(e, 0), L=kaway(e, 1), face=[(t0, dict(M["tawa"], jaw=.5, squint=.85)), (pt[0] + .25, dict(M["ngiti"], squint=.9, cheeks=1))], quiet=((0, 999),))
    Q.bula(e, "buboy"); c, R, h, _ = e.k["buboy"].ulo(); tuktok = c + mv(R, A3(0, .02, h[2] + .16)); Q.agos(e, kalye.TUBO, tuktok); Q.wisik(e, tuktok + A3(0, 0, .02), 260, (.45, 1.6), (.2, 1.7)); lk = np.abs(np.sin(t * 29)) * (t < klak); d = A3(*kalye.KABLE) + np.stack([0 * t, 0 * t, .06 * lk], 1); Q.kable(e, d); Q.kuryente(e, d, [(-1.15, 7.30, .02), (-1.02, 6.75, .02), (-1.20, 6.15, .02), (-1.42, 5.55, .02), (-1.50, 5.02, .02)], t0 - .2, klak + .04, (.12, 2.8, .45), bilis=.10, n=5, lakas=1.3)
    tsinelas_sa_tubig(e, daan, klak); mukha(e, "Tsinelas", (-.6, 4.4, 1.5), (-1.8, 6.6, .6), 80, size=1.0, name="Pula"); mukha(e, "Tsinelas", (-.15, 3.1, 1.1), (-1.3, 4.9, .4), 46, size=.8, name="Pula_2"); q = D.objects["Pingga"]; a = np.clip((t - klak) / .10, 0, 1) ** 2; w = np.maximum(t - klak - .10, 0); e.isulat(q, "rotation_euler", np.radians(142 * a - 16 * np.exp(-w * 9) * np.sin(w * 34) * (w > 0)), 0); Q.kidlat_mat(); Q.wisik(e, kalye.KAHON + A3(0, -.12, .05), 46, (.3, 1.9), (-.4, 1.8), buhay=.32, laki=.022, seed=31, mat="siklab", K=((t >= klak) & (t < klak + .30)).astype(float))
    fl = e.ilaw("Klak", kalye.KAHON + A3(.10, -.45, .1), kalye.KAHON, 1, (.75, .88, 1), .2, kind="POINT", spec=.6, shadow=False); e.isulat(fl.data, "energy", 130 * np.exp(-np.maximum(t - klak, 0) * 13) * (t >= klak)); fi = mukha(e, "buboy", (-.10, 2.9, 1.5), (x, y, .95), 36); e.isulat(fi.data, "energy", 36 * (1 - .55 * dil)); mukha(e, "buboy", (-2.6, 6.3, 2.3), (x, y, .9), 50, (.55, .75, 1), .8, .6, "Gilid")
    e.kamera([(t0, (.16, 2.72, .44)), (e.t1, (.02, 3.00, .46), e.t1 - t0)], [(t0, (-1.94, 6.5, .92)), (e.t1, (-1.98, 6.5, .90), e.t1 - t0)], 30, focus=[(t0, (x, y, .8)), (klak - .12, (-2.2, 7.6, 1.0), .16), (klak + .55, (x, y - .1, .9), .4)], fstop=6.3, hand=.8); buhos(e, 1.4, 13, n=3200); e.salita("SAPUL!", 540, 330, 1.25, 172, "yellow", klak + .14, tilt=4, dikit=True, glow=1.5)


# --- the fiesta again ---------------------------------------------------------------------------------------------------------------------

@kuha("kalye")
def s25(e):
    """He holds the dented can in both hands and looks eight years old again."""
    pista(e, anino=(1,), vignette=.24, bloom=.26); e.kasama("buboy_laki"); t, t0 = e.t, e.t0; x, y = .30, -5.80; z = e.suot("buboy_laki", "LR", **TSN); hd = -18; ha = lambda d=0: S(-.105, .245, -.015 + d); hw = dict(hand=(-.35, .93, .10), palm=(-.94, -.30, 0), elbow=(.75, -.35, -.6), f="hold")  # noqa: E731
    k = e.tao("buboy_laki", lambda k: k.stand(x, y, hd, sway=.5, z=z), look=[(t0, W(*(A3(x, y, 1.18) + harap(hd)[0] * .30)), .34), (e.w(2), W(-.02, -6.45, 1.33), .55)], head=.6, talk=True, R=[(t0, ha(), hw), (e.w(3) + .1, ha(-.03), dict(hw, d=.6))], L=[(t0, ha(), hw), (e.w(3) + .1, ha(-.03), dict(hw, d=.6))], lean=[(t0, 3, 0, 0), (e.w(3), 2, 0, 0, .6)], shift=[(t0, 0, 0, 0), (e.w(3), 0, 0, -.012, .6)], tilt=6, face=[(t0, dict(inner=1, frown=.35, lids=.22, luha=.7)), (e.w(2), dict(inner=1, frown=.45, wide=.25, mouthShrugLower=.4, luha=1), .35), (e.w(4, 1) + .05, dict(inner=1, frown=.55, press=.35, mouthShrugLower=.7, luha=1, patakLeft=.12), .3)], blink=(e.w(1) + .1,), rate=99)
    (Ra, Pa), (Rb, Pb) = k.grip("R"), k.grip("L"); g = (Pa + Pb) / 2; u = unit(Pb - Pa); up = unit(np.cross(u, harap(hd)[0])); up = np.where((up[:, 2] < 0)[:, None], -up, up); fw = np.cross(u, up); o = Q.lata_preso(e.C, .026); Rm = np.stack([u, fw, up], -1) @ rotm((0, 0, 1), 150.0); s_ = 1.25; e.bakas(o, g - mv(Rm, A3(0, 0, .071 * s_)), Rm, np.full(e.N, s_)); D.collections["Tao_buboy_laki"].objects.link(o)
    f, l = harap(hd); m = A3(x, y, 1.50); e.kamera([(t0, m + f * 1.66 - l * .18 + A3(0, 0, .0)), (e.t1, m + f * 1.46 - l * .18 + A3(0, 0, .0), e.t1 - t0)], [(t0, m + A3(0, 0, -.27)), (e.t1, m + A3(0, 0, -.265), e.t1 - t0)], 41, focus=m + f * .2, fstop=2.4, hand=.6); mukha(e, "buboy_laki", m + f * 1.2 + l * .9 + A3(0, 0, .55), m, 20, (1, .94, .86), .8, spec=.1); mukha(e, "buboy_laki", m - f * .9 - l * 1.0 + A3(0, 0, .8), m, 26, (1, .74, .55), .6, .5, "Gilid")


@kuha("kalye")
def s26(e):
    """She puts the neck of his shirt straight and says it as softly as she can."""
    pista(e, anino=(1,), vignette=.22, bloom=.26); e.kasama("buboy_laki", "nanay_gitna"); t, t0 = e.t, e.t0; b_, n_ = A3(.40, -6.02, 0), A3(-.17, -6.0, 0); hb, hn = 218, 150; zb = e.suot("buboy_laki", "LR", **TSN); zn = e.suot("nanay_gitna", "L", **LUMA); fb, lb = harap(hb); ma, mn = A3(-.17, -5.98, 1.35), A3(.40, -6.0, 1.50)
    ka = dict(hand=(0, .15, -.98), palm=(-.95, -.2, 0), elbow=(.6, -.8, 0), f="relax"); e.tao("buboy_laki", lambda k: k.stand(*b_[:2], hb, sway=.3, z=zb), look=[(t0, W(*(ma + A3(0, .16, 0))))], head=.42, tilt=-5, lean=[(t0, 5, -5, 0)], R=[(t0, S(.03, .02, -.40), ka)], L=[(t0, S(.02, -.02, -.40), ka)], face=[(t0, dict(inner=1, frown=.35, luha=1, press=.2)), (e.w(4) - .1, dict(inner=1, smile=.25, luha=1, lids=.1, patakLeft=.35), .6)], blink=(e.w(3) + .1,), rate=99)
    kw = b_ + fb * .128 + A3(0, 0, 1.205); hw = dict(hand=(.60, .47, .64), palm=(.616, -.788, .0), elbow=(.10, -.60, -.75), f="soft"); a = lambda dx=0, dz=0, **k: (W(*(pulso(kw + lb * dx + A3(0, 0, dz), hw["hand"], hw["palm"], (.075, .020)))), dict(hw, **k))  # noqa: E731
    R = [(t0, *a(.045)), (e.w(0) + .22, *a(.045, .020, d=.22)), (e.w(1) + .05, *a(.045, -.006, d=.22)), (e.w(2) - .10, *a(-.045, .0, d=.38)), (e.w(2) + .16, *a(-.045, .020, d=.22)), (e.w(2) + .40, *a(-.045, -.006, d=.22)), (e.w(4) - .22, *a(.0, -.085, f="flat", d=.42)), (e.w(4) + .02, *a(.0, -.070, f="flat", d=.2)), (e.w(4) + .22, *a(.0, -.088, f="flat", d=.18))]
    e.tao("nanay_gitna", lambda k: k.stand(*n_[:2], hn, sway=.3, z=zn), look=[(t0, W(*(kw + A3(0, 0, .02))), .16), (e.w(2) - .15, W(*(mn + A3(0, .18, -.02))), .26)], head=.5, lookd=.55, talk=True, lean=[(t0, 5, 7, -6)], R=R, L=[(t0, S(.04, .05, -.35), dict(hand=(-.05, .25, -.96), palm=(-.95, -.2, 0), elbow=(.6, -.8, 0), f="relax"))], tilt=tr(t, [(t0, 2.0), (e.w(3), 7.0, .7)]), face=[(t0, dict(smile=.25, lids=.20, inner=.3)), (e.w(2), dict(smile=.45, inner=.65, luha=.8, lids=.10), .5), (e.w(5, 1) + .1, dict(smile=.70, inner=.75, squint=.35, luha=1), .4)], blink=(e.w(2) - .12, e.w(4) - .1), rate=99, limit=(60, 40))
    e.kamera([(t0, (.06, -4.02, 1.48)), (e.t1, (.035, -4.20, 1.47), e.t1 - t0)], [(t0, (.035, -6.0, 1.125)), (e.t1, (.0, -6.0, 1.135), e.t1 - t0)], 41, focus=(-.15, -5.80, 1.35), fstop=3.5, hand=.6); mukha(e, "nanay_gitna", (-.75, -4.4, 2.0), ma, 24, (1, .95, .87), .8, spec=.1); mukha(e, "nanay_gitna", (-1.1, -7.1, 2.2), ma, 26, (1, .72, .55), .6, .5, "Gilid"); mukha(e, "buboy_laki", (.9, -4.3, 2.0), mn, 20, (1, .93, .85), .8, .1, "Mukha_B")


# --- the morning he leaves ----------------------------------------------------------------------------------------------------------------

LUMANG = dict(luma=1, kulay="#B8665C")                                          # the same old pair, years later
TARANG = A3(-2.35, .25, 0)                                                      # where she stands at the gate
HINTO = A3(.10, 6.30, 0)                                                        # where the slipper finds him
GITNA_KALYE = A3(-.40, 2.20, 0)                                                 # where they meet


def umaga(e, hangin=.010, basa=.40, **g):
    """The hour before the day: a low sun at the lower end of the street, behind her and in his face; a damp road, a few windows still lit."""
    bakuran.materials(); kalye.materials(); so, u = bakuran.langit(e.sc, az=-96.0, el=7.0, sun=3.6, color=(1, .70, .44), sky=.24); look.volume_range(e.sc, 60.0, .1, .75); e.tono(**{**dict(saturation=1.04, gain=(1.05, 1.0, .95), bloom=.16, vignette=.14), **g}); D.objects["Kalsada"]["basa"] = basa; e.sc.eevee.use_raytracing = True
    for o in e.sc.objects:
        if o.name.startswith("Puno_malayo"): o.visible_shadow = False           # the trees at the end of the street would hide the sun
        if "ilaw" in o: o["ilaw"] = .30 if o.name.startswith(("Bahay_", "Tindahan")) else 0.0
    look.air("Hamog", e.C, -6, -17, -.2, 6, 26, 4.6, hangin, "#FFE2C2", .55); return so, u


def dala(e, k, m, R=None):
    """The suitcase rolls beside his right hand. Returns the keys of that hand."""
    h = np.radians(np.broadcast_to(np.asarray(k.hd, float), (e.N,))); f, l = np.stack([np.sin(h), -np.cos(h), 0 * h], 1), np.stack([np.cos(h), np.sin(h), 0 * h], 1); T_ = np.broadcast_to(np.asarray(k.T, float), (e.N, 3)) * [1, 1, 0]; P = T_ - l * .335 - f * .06; z = np.stack([l, -f, np.tile(A3(0, 0, 1), (e.N, 1))], -1); e.bakas(m, P, z); hw = dict(hand=(-.08, .46, -.88), palm=(-.25, -.84, -.42), elbow=(.75, -.60, -.1), f="hold")
    fr = np.stack([-l, f, np.tile(A3(0, 0, 1), (e.N, 1))], -1); w = lambda v: mv(fr, unit(A3(*v))); return [(e.t0, W(P + A3(0, 0, .885) - .055 * w(hw["hand"]) - .024 * w(hw["palm"])), hw)]  # noqa: E731


def mata_ko(e, pos, aim, **k): return e.kamera(pos, aim, **k)


@kuha("kalye")
def s29(e):
    """Through her eyes: a yellow spot, beside it something big and dark."""
    umaga(e, hangin=.012); e.samples = 48; e.kasama("buboy_laki"); t, t0 = e.t, e.t0; z = e.suot("buboy_laki", "LR", **TSN); m = Q.maleta(e.C)
    k = e.tao("buboy_laki", lambda k: k.walk([(-.95, 2.15), (-.58, 3.35)], t0 - .4, e.t1 + .6, step=.40, ease=(0, 0), z=z), look=[(t0, W(-.2, 9, 1.4)), (t0 + .9, W(-2.35, .25, 1.3), .95)], limit=(80, 38), R=lambda k: dala(e, k, m), face=[(t0, M["ngiti"])]); Q.bakpak(e, "buboy_laki"); del k
    u = mj((t - t0 - .5) / .7) * (1 - mj((t - t0 - 1.35) / .6)); d = .30 + .32 * u; P = A3(-2.30, .30, 1.285); a = A3(-.72, 3.1, .92); f = unit(a - P); e.kamera(np.tile(P, (e.N, 1)) + np.stack([.012 * np.sin(t * 2.2), 0 * t, .008 * np.sin(t * 3.1)], 1), a, 35, focus=P + f * d[:, None], fstop=3.0, hand=2.2)


@kuha("kalye")
def s29b(e):
    """Her at the gate, grey, with glasses; he is on his way with everything he owns."""
    so, _ = umaga(e, gain=(1.20, 1.14, 1.07)); e.kasama("buboy_laki", "nanay_tanda"); araw_sa_tao(e, so, ("buboy_laki", "nanay_tanda"), .9, 0); t, t0 = e.t, e.t0; z = e.suot("buboy_laki", "LR", **TSN); zn = e.suot("nanay_tanda", "LR", **LUMANG); m = Q.maleta(e.C); x, y, _ = TARANG
    e.tao("buboy_laki", lambda k: k.walk([(-.98, 1.95), (-.50, 3.10)], t0 - .3, e.t1 + .5, step=.44, ease=(0, 0), z=z), look=[(t0, W(.6, 9, 1.35)), (e.w(8) - .1, W(.2, 6, .9), .6)], R=lambda k: dala(e, k, m), L=[(t0, S(-.06, .15, -.13), dict(hand=(-.35, -.10, .93), palm=(-.2, -.9, -.1), elbow=(.75, .1, -.65), f="hold"))], face=[(t0, dict(M["kaba"], smile=.3, press=.5)), (e.w(8), dict(inner=.9, frown=.35, press=.4, luha=.5), .5)]); Q.bakpak(e, "buboy_laki")
    po = W(-2.80, .575, 1.08); e.tao("nanay_tanda", lambda k: k.stand(x, y, 146, sway=.7, z=zn), look=[(t0, W(-.5, 3.2, 1.4))], head=.6, L=[(t0, po, dict(hand=(-.75, .55, .35), palm=(-.3, .75, -.5), elbow=(.2, -.7, -.7), f="soft"))], R=[(t0, S(-.05, .16, -.10), dict(hand=(-.75, .1, .6), palm=(-.2, -.9, -.1), elbow=(.8, -.1, -.6), f="soft"))], face=[(t0, dict(inner=1, squint=.55, press=.3, luha=.6))])
    e.kamera([(t0, (2.02, 3.95, 1.26)), (e.t1, (2.08, 4.20, 1.26), e.t1 - t0)], [(t0, (-1.27, 1.62, 1.02)), (e.t1, (-1.31, 1.98, 1.02), 1.8)], 36, focus=(-1.2, 1.7, 1.2), fstop=11, hand=.8); mukha(e, "buboy_laki", (.7, 4.9, 2.1), (-.7, 2.7, 1.4), 46, (.86, .92, 1), 1.0); mukha(e, "nanay_tanda", (-.7, 2.6, 2.2), (x, y, 1.2), 40, (.90, .94, 1), 1.0, name="Mukha_N")


@kuha("kalye")
def s30(e):
    """The same shout and the same stand on one leg, slower and smaller."""
    umaga(e, gain=(1.20, 1.14, 1.07)); e.kasama("nanay_tanda"); t, t0 = e.t, e.t0; x, y, _ = TARANG; hd = 148; f, l = harap(hd); z = e.suot("nanay_tanda", "L", **LUMANG); s = gamit.tsinelas("Hawak_R", e.C, False, **LUMANG); u = e.w(0); up = mj((t - t0 + .3) / .6); po = W(-2.80, .575, 1.06)

    def pose(k):
        k.stand(x, y, hd, sway=.6, wide=.085, z=z, weight=.5, bend=.030 + .006 * np.sin(t * 9)); k._plant(); a = np.broadcast_to(k.at("foot.R"), (e.N, 3)); k.foot("R", a + A3(0, 0, 1) * ((.085 + .010 * np.sin(t * 5.3)) * up)[:, None] - f * .045 * up[:, None], np.broadcast_to(f, (e.N, 3)), -26 * up)
    k = e.tao("nanay_tanda", pose, look=[(t0, W(-.1, 5.2, 1.45))], head=.75, talk=True, turn={"spine03": [(t0, 2, 2, 0), (u, 9, 3, -7, .4)]}, R=[(t0, S(.14, .02, .06), dict(hand=(.1, .3, .9), palm=(-.3, .9, .1), elbow=(.9, -.2, -.3), f="hold")), (u + .10, S(.15, -.03, .235), dict(hand=(.05, -.12, .95), palm=(-.2, .9, .3), elbow=(.95, -.1, .1), f="hold", d=.50))], L=[(t0, po, dict(hand=(-.75, .55, .35), palm=(-.3, .75, -.5), elbow=(.2, -.7, -.7), f="soft"))],
              face=[(t0, dict(knit=.35, inner=.5, squint=.35)), (u + .05, dict(knit=.55, inner=.6, wide=.25, upper=.35, sneer=.25), .25), (e.w(2, 1) + .10, dict(inner=1, squint=.45, jaw=.18, frown=.2, luha=.5), .4)], blink=(t0 + .02,), rate=99); k.hold("R", s, HAWAK); D.collections["Tao_nanay_tanda"].objects.link(s); m = e.mata("nanay_tanda").mean(0)
    p0, p1 = A3(x, y, 0) + f * 2.75 - l * .50 + A3(0, 0, 1.00), m + f * 1.32 - l * .24 + A3(0, 0, .0); e.kamera([(t0, p0), (t0 + 1.75, p1, 1.70)], [(t0, (x, y, .86)), (t0 + 1.75, m + f * .05 - l * .055 + A3(0, 0, -.06), 1.70)], 35, focus=[(t0, (x, y, 1.2)), (t0 + 1.7, m + f * .16, 1.6)], fstop=5.0, hand=1.1)
    mukha(e, "nanay_tanda", m + f * 2.0 - l * .9 + A3(0, 0, .6), m, 34, (.90, .94, 1), 1.0, .15)


def pantay(v, n=9):
    """Takes the corners out of a path without making it late."""
    for _ in range(2): p = np.concatenate([2 * v[:1] - v[n - 1:0:-1], v, 2 * v[-1:] - v[-2:-n - 1:-1]]); v = np.stack([np.convolve(c, np.ones(n) / n, "same") for c in p.T], 1)[n - 1:len(p) - n + 1]
    return v


def likod(k, e, t_, laki=1.0): return {"clavicle.L": [(e.t0, 0, 0, 0), (t_, 0, -15 * laki, 0, .12)], "clavicle.R": [(e.t0, 0, 0, 0), (t_, 0, 15 * laki, 0, .12)]}


@kuha("kalye")
def s31(e):
    """A high, tired arc; it drops and bumps softly against his backpack; he stops with one foot in the air."""
    so, _ = umaga(e, gain=(1.20, 1.14, 1.07)); e.kasama("buboy_laki", "nanay_tanda"); araw_sa_tao(e, so, ("buboy_laki", "nanay_tanda"), .7, 0); t, t0 = e.t, e.t0; ta, tama = t0 - .10, e.w(3) - .04; tila = tama + .06; z = e.suot("buboy_laki", "LR", **TSN); m = Q.maleta(e.C); hx, hy, _ = HINTO

    lakad = np.cumsum(1 - mj((t - tila + .06) / .12)) / 30; lakad = 1.86 + .93 * (lakad - lakad[-1])          # the way gone; 1.86 m is in the middle of a step

    def pose(k): k.walk([(-.16, hy - 1.85), (hx, hy + .22)], tila - 2.0, tila + .22, step=.46, ease=(0, 0), z=z, daan=lakad)
    k = e.tao("buboy_laki", pose, look=[(t0, W(.6, 14, 1.3)), (tama + .10, W(hx + .25, hy + 3, 1.75), .6), (tama + .45, W(hx + 1.4, hy + .9, 1.5), .65)], lookd=.2, turn=likod(None, e, tama + .12), R=lambda k: dala(e, k, m), L=[(t0, S(-.06, .15, -.13), dict(hand=(-.35, -.10, .93), palm=(-.2, -.9, -.1), elbow=(.75, .1, -.65), f="hold"))], face=[(t0, dict(M["kaba"], press=.4)), (tama + .06, dict(M["gulat"], jaw=.35, pucker=.3), .10), (tama + .55, dict(lids=.75, knit=.3, press=.6, inner=.8, stretch=.3), .2)], quiet=((tama - .3, tama + .5),)); b = Q.bakpak(e, "buboy_laki"); R_, P_ = k.gp("spine02"); i = int(np.argmin(np.abs(t - tama)))
    nx, ny, _ = TARANG; zn = e.suot("nanay_tanda", "L", **LUMANG); hb = dict(hand=(.05, .85, -.35), palm=(-.3, -.4, -.85), elbow=(.85, -.3, -.4), f="open")
    e.tao("nanay_tanda", lambda k: k.stand(nx, ny, 148, sway=.4, wide=.085, z=zn, bend=.03), look=[(t0 - 1, W(-.6, 4, 1.9), .8)], lean=[(t0 - .4, 0, 0, -6), (t0 + .10, 13, 0, 9, .28)], R=[(t0 - .20, S(.10, .08, .20), dict(hb, hand=(.05, .3, .95), palm=(-.2, .9, -.3))), (t0 + .10, S(-.02, .345, .02), dict(hb, d=.24)), (t0 + .8, S(-.02, .28, -.12), dict(hb, d=.6))], L=[(t0, W(-2.80, .575, 1.06), dict(hand=(-.75, .55, .35), palm=(-.3, .75, -.5), elbow=(.2, -.7, -.7), f="soft"))], face=[(t0, dict(M["kaba"], jaw=.3, squint=.4, inner=1))])
    g = np.broadcast_to(P_, (e.N, 3))[i] + np.broadcast_to(R_, (e.N, 3, 3))[i] @ A3(0, .335, .02); a = A3(-1.75, .95, 1.75); u = np.clip((t - ta) / (tama - ta), 0, 1); T_ = np.maximum(t - tama, 0); A_ = a + (g - a) * u[:, None] + A3(0, 0, 1) * (4 * .92 * u * (1 - u))[:, None]; h = np.minimum(T_, .46); B_ = g + np.stack([.05 * h, -.55 * h, .35 * h - 4.9 * h * h], 1); B_[:, 2] = np.maximum(B_[:, 2], .02) + .045 * np.abs(np.sin(np.clip((T_ - .46) / .22, 0, 1) * math.pi)); s = gamit.tsinelas("Tsinelas", e.C, False, 1.08, **LUMANG)
    wb = 16 * np.sin(t * 8.3) * (1 - .4 * u); e.bakas(s, np.where((t < tama)[:, None], A_, B_), rotm((0, 0, 1), 175.0 + 95 * np.minimum(T_ / .46, 1)) @ rotm((1, 0, 0), wb + 60 * np.sin(np.clip(T_ / .46, 0, 1) * math.pi)) @ rotm((0, 1, 0), 14 * np.sin(t * 6.1 + 1) * (T_ < .46)) @ rotm((.1, .1, 1), 330 * (np.minimum(t, tama) - tama)))
    w = mj((t - t0 - .15) / (tama - t0 - .15)); q = pantay(np.stack([np.minimum(A_[:, 0] + 1.62 + .55 * w, 2.25), np.minimum(A_[:, 1] - .45 + .62 * mj((t - t0) / .8), hy - .34), 1.44 - .14 * w], 1))
    aim = pantay(np.stack([0 * t - 2.4, 0 * t - .10, 1.12 + .74 * np.clip(A_[:, 2] - 1.15, 0, 3)], 1)); aim[:, :2] += q[:, :2]; e.kamera(q, aim, 27, focus=np.where((t < tama)[:, None], A_, np.broadcast_to(A3(hx, hy - .1, 1.3), (e.N, 3))), fstop=8, hand=.6); del b
    mukha(e, "buboy_laki", (1.9, hy + .9, 2.1), (hx, hy, 1.4), 40, (.88, .93, 1), 1.0); e.salita("SAPUL!", 540, 350, 1.25, 172, "yellow", tama + .16, tilt=4, dikit=True, glow=.75)


@kuha("kalye")
def s32(e):
    """He turns round, for the first time; we go round with his face until we stand where he looks."""
    so, _ = umaga(e); e.kasama("buboy_laki"); araw_sa_tao(e, so, "buboy_laki", .55); t, t0 = e.t, e.t0; z = e.suot("buboy_laki", "LR", **TSN); Q.traysikel(e.C, 1.15, 12.2, 0); a = e.w(1) - .12; h = 180 + 172 * mj((t - a) / 1.02); s = np.clip((t - a) / 1.02, 0, 1); hx, hy, _ = HINTO; li = np.sin(np.clip(s * 2, 0, 1) * math.pi) * .05, np.sin(np.clip(s * 2 - 1, 0, 1) * math.pi) * .05; T0 = W(-.45, 1.9, 1.30)

    def pose(k): k.stand(hx, hy, h, sway=.3, bend=.02 + .02 * np.sin(s * math.pi)); k.home = (hx, hy, h, k.hakbang * 1.12, 9.0, (z + li[0], z + li[1]))
    k = e.tao("buboy_laki", pose, look=[(t0, W(hx + 1.6, hy + 1.6, 1.4)), (a + .22, T0, .85)], lookd=.55, limit=(72, 38), L=[(t0, S(-.06, .15, -.13), dict(hand=(-.35, -.10, .93), palm=(-.2, -.9, -.1), elbow=(.75, .1, -.65), f="hold"))], face=[(t0, dict(lids=.6, knit=.35, press=.6, inner=.6)), (a + .15, dict(inner=.8, brow=.4, lids=.1, press=.3), .3), (a + .95, dict(inner=1, wide=.55, brow=.45, frown=.32, press=.1, luha=1, iris=-.12), .45)], quiet=((a + .2, 999),)); Q.bakpak(e, "buboy_laki")
    m = np.broadcast_to(e.mata("buboy_laki"), (e.N, 3)); hc = np.radians(180 + 118 + 40 * mj((t - t0 - .1) / 1.55)); c = A3(hx, hy, 1.50); r = 1.42 - .22 * mj((t - t0) / 1.8); P = c + np.stack([np.sin(hc) * r, -np.cos(hc) * r, 0 * t + .02], 1); A = c + (m - c) * .35 + A3(0, 0, -.10); e.kamera(P, A, 36, focus=c + (P - c) * .16, fstop=3.5, hand=.7); mukha(e, "buboy_laki", (-1.2, 4.6, 2.1), c, 20, (1, .92, .82), .9, .1)


@kuha("kalye")
def s33c(e):
    """In the middle of the street one small old woman with one bare foot; the sun comes up behind her."""
    umaga(e, hangin=.020, bloom=.24); e.kasama("nanay_tanda"); t, t0 = e.t, e.t0; x, y = -.45, 1.75; z = e.suot("nanay_tanda", "L", **LUMANG); g = dict(hand=(-.75, .35, .35), palm=(-.2, -.8, .2), elbow=(.8, -.1, -.55), f="soft")
    e.tao("nanay_tanda", lambda k: k.walk([(x, y - .62), (x, y)], t0 - 1.2, t0 + .55, step=.21, z=z, bend=.03, swing=.3), look=[(t0, W(.05, 6.1, 1.45))], head=.7, lean=[(t0, 6, 0, 0)], R=[(t0, S(-.08, .15, -.12), g)], L=[(t0, S(-.05, .16, -.15), g)], face=[(t0, dict(inner=1, squint=.6, smile=.15, press=.2, luha=.7)), (e.w(2), dict(inner=1, squint=.5, smile=.45, luha=1), .5)], after=lambda k: k.turn("spine02", x=2.0 * np.sin(t * 6.4), add=True))
    e.kamera([(t0, (.04, 5.80, 1.36)), (e.t1, (.0, 5.35, 1.34), e.t1 - t0)], [(t0, (-.34, 1.8, 1.02)), (e.t1, (-.36, 1.8, 1.00), 2)], 46, focus=(x, y, 1.1), fstop=5.6, hand=.8); mukha(e, "nanay_tanda", (.5, 4.2, 2.0), (x, y, 1.1), 34, (.90, .94, 1), 1.0)


@kuha("kalye")
def s34(e):
    """She screws up her eyes, finds him, smiles; both hands already look for his face."""
    umaga(e, hangin=.018, bloom=.22); e.kasama("nanay_tanda"); t, t0 = e.t, e.t0; x, y, _ = GITNA_KALYE; z = e.suot("nanay_tanda", "L", **LUMANG); ab = lambda f, u, d=.7, **k: (S(-.015, f, u - .075), dict(hand=(-.20, .25, .95), palm=(-.60, .78, -.10), f="open", elbow=(.75, -.15, -.62), d=d))  # noqa: E731
    K_ = lambda q: [(t0, *ab(.17, -.02)), (e.w(1) + .15 + q, *ab(.27, .150)), (e.w(2) + q, *ab(.285, .165, .3)), (e.w(4) + q, *ab(.272, .172, .4)), (e.w(5, 1) + q, *ab(.290, .160, .4))]  # noqa: E731
    e.tao("nanay_tanda", lambda k: k.stand(x, y, 178, sway=.5, z=z), look=[(t0, W(-.32, 3.6, 1.44))], head=.8, talk=True, R=K_(0), L=K_(.07), lean=[(t0, 4, 0, 0), (e.w(2), 7, 0, 0, .7)], face=[(t0, dict(squint=1, inner=.8, lids=.25, smile=.15, luha=.8)), (e.w(1) + .1, dict(squint=.75, inner=.9, smile=.22, luha=1), .4), (e.w(4) - .1, dict(M["luha"], smile=.28, squint=.4, patakLeft=.35, patakRight=.1), .5), (e.w(5, 1) + .12, dict(M["luha"], smile=.85, squint=.5, patakLeft=.8, patakRight=.45), .5)], blink=(e.w(3) + .05,), rate=99, tilt=tr(t, [(t0, -3.0), (e.w(4), 5.0, .8)]))
    e.kamera([(t0, (-.31, 3.86, 1.45)), (e.t1, (-.33, 3.62, 1.44), e.t1 - t0)], [(t0, (x + .01, y, 1.165)), (e.t1, (x + .01, y, 1.175), 2.2)], 42, focus=(x, y + .22, 1.30), fstop=3.5, hand=.8); m = A3(x, y, 1.3); mukha(e, "nanay_tanda", (.35, 3.6, 2.0), m, 22, (1, .95, .89), .9, .15)


@kuha("kalye")
def s34b(e):
    """Without a word he kneels in the road and puts the slipper on her foot."""
    umaga(e, hangin=.008); e.kasama("nanay_tanda", "buboy_laki"); t, t0 = e.t, e.t0; x, y, _ = GITNA_KALYE; z = e.suot("nanay_tanda", "LR", **LUMANG); e.suot("buboy_laki", "LR", **TSN); on = t0 + .98; ba = t0 + 1.30; f, _ = harap(180); up = 1 - mj((t - on) / (ba - on)); sR = D.objects["Suot_nanay_tanda_R"]; e.nakikita(sR, [(t0 - .1, False), (on, True)]); paa = {}

    def pose(k): k.stand(x, y, 180, sway=.25, wide=.085, z=(z, z), weight=.4, bend=.02); k._plant(); a = np.broadcast_to(k.at("foot.R"), (e.N, 3)) + A3(0, 0, 1) * (.078 * up + .006 * np.sin(t * 7) * up)[:, None] + f * (.045 + .040 * up)[:, None]; k.foot("R", a, np.broadcast_to(f, (e.N, 3)), 9 * up); paa["a"] = np.array(k.at("foot.R")); paa["R"] = np.broadcast_to(k.gp("foot.R")[0], (e.N, 3, 3)); paa["k"] = k
    e.tao("nanay_tanda", pose, look=[(t0, W(x + .1, y + .6, .5))], face=[(t0, dict(inner=1, smile=.5, luha=1))])
    H0 = paa["k"].H0["foot.R"]; pw = json.loads(D.objects["nanay_tanda"]["anyo"])["paa"]; sk = pw[1] / .215; s = gamit.tsinelas("Isusuot", e.C, False, sk, **LUMANG); u = mj((t - t0 - .22) / (on - t0 - .22)); G_0 = paa["a"] + mv(paa["R"], A3(H0[0], -.057 * sk, -z) - H0); P = G_0 + f * (.125 * (1 - u))[:, None] + A3(0, 0, -.022) * (np.sin(u * math.pi) + (1 - u))[:, None]; e.bakas(s, P, paa["R"] @ rotm((1, 0, 0), -7 * (1 - u))); e.nakikita(s, [(t0 - .1, True), (on, False)])
    bx, by = x + .075, y + 1.0; Pt = np.where((t < on)[:, None], P, G_0) + mv(paa["R"], A3(.012, -.112 * sk, .004)); hl = dict(hand=(-.10, -.82, -.56), palm=(-.05, -.56, .82), elbow=(.75, .50, .35), f="hold"); hr = dict(hand=(.35, -.90, -.25), palm=(.92, .30, .20), elbow=(-.75, .45, .35), f="soft"); pl = W(pulso(Pt, hl["hand"], hl["palm"], (.070, .012))); pr = W(pulso(paa["a"] + A3(-.045, -.030, -.030), hr["hand"], hr["palm"], (.075, .020)))
    hp = dict(hand=(-.12, -.93, -.34), palm=(-.05, -.34, -.94), elbow=(.75, .50, .35), f="soft"); ib = W(pulso(G_0 + mv(paa["R"], A3(.008, -.020, .092)), hp["hand"], hp["palm"], (.080, .012)))
    k = e.tao("buboy_laki", lambda k: k.luhod(bx, by, 0, mj((t - t0 + .34) / .46), phi=58), look=[(t0, W(x, y, 1.1))], head=.8, lean=[(t0, 38, 0, 0)], turn={"spine05": [(t0, 30, 0, 0)]}, L=[(t0, pl, hl), (on + .16, pl, dict(hl, d=.1)), (on + .46, ib, dict(hp, d=.28))], R=[(t0, pr, hr)], face=[(t0, dict(inner=1, press=.3, luha=1, smile=.15))])
    print("ABOT", np.round(np.linalg.norm(np.broadcast_to(k.at("wrist.L"), (e.N, 3)) - pl.v, axis=1)[::10], 3), "kaliwang balikat", np.round(np.broadcast_to(k.at("upperarm01.L"), (e.N, 3))[-1], 3), "tuhod", np.round(np.broadcast_to(k.at("lowerleg01.L"), (e.N, 3))[-1], 3))
    e.kamera([(t0, (x + .86, y + .110, .245)), (e.t1, (x + .78, y + .110, .235), e.t1 - t0)], [(t0, (x, y + .165, .150)), (e.t1, (x, y + .150, .146), 1.7)], 40, focus=(x + .09, y + .1, .07), fstop=5.6, hand=.5); mukha(e, ("nanay_tanda", "buboy_laki", "Isusuot"), (x + .9, y + .3, 1.2), (x, y + .1, .1), 13, (1, .95, .88), .7, .2, shadow=True)


def bisig_lang(name):
    """Through somebody's own eyes: only the arms are left of them."""
    D.objects[name + ".body"].hide_render = True; o = D.objects[name + ".patpat"]; ng = [g.name.startswith(("upperarm", "lowerarm", "wrist", "finger", "metacarpal", "hand")) for g in o.vertex_groups]; b = o.vertex_groups.new(name="bisig_lang")
    me = o.data; sk = {i for f in me.polygons if "balat" in me.materials[f.material_index].name for i in f.vertices}; b.add([i for i in sk if me.vertices[i].groups and ng[max(me.vertices[i].groups, key=lambda g: g.weight).group]], 1.0, "REPLACE"); m = o.modifiers.new("Bisig_lang", "MASK"); m.vertex_group = b.name; return o


@kuha("kalye")
def s34c(e):
    """Through her eyes again: she takes his face between her hands and brings it near, until it is sharp."""
    umaga(e, hangin=.012, bloom=.20); e.samples = 48; e.kasama("nanay_tanda", "buboy_laki"); t, t0 = e.t, e.t0; x, y = -.40, 2.18; P = A3(x, 1.66, 1.27); u = mj((t - t0 - .10) / 1.05); e.suot("buboy_laki", "LR", **TSN); bisig_lang("nanay_tanda")
    ka = dict(hand=(0, .3, -.95), palm=(-.95, -.2, 0), elbow=(.6, -.8, 0), f="relax"); by = 3.02
    b = e.tao("buboy_laki", lambda k: k.luhod(x, by, 0, 1.0, phi=12), shift=[(t0 - 1, 0, .34, 0), (t0 + .10, 0, .34, 0, .01), (t0 + 1.15, 0, 0, 0, 1.05)], look=[(t0, W(x, 1.95, 1.27))], head=.80, lookd=.2, lean=[(t0, 4, 0, 0), (t0 + 1.1, 10, 0, 0, .9)], tilt=tr(t, [(t0, 0), (t0 + 1.35, 7, .7)]), R=[(t0, S(.02, .10, -.36), ka)], L=[(t0, S(.02, .10, -.36), ka)], face=[(t0, dict(inner=1, frown=.30, press=.25, luha=1, patakLeft=.15)), (t0 + .95, dict(M["luha"], smile=.55, patakLeft=.55, patakRight=.25, squint=.15), .6), (e.t1, dict(M["luha"], smile=.80, patakLeft=.95, patakRight=.60, squint=.30), .7)], blink=(t0 + .62,), rate=99); Q.bakpak(e, "buboy_laki")
    c, R, h, _ = b.ulo(); c = np.broadcast_to(c, (e.N, 3)); R = np.broadcast_to(R, (e.N, 3, 3)); print("ULO", np.round(c[[0, e.N // 2, -1]], 3), "h", np.round(h, 3)); gap = .075 * (1 - mj((t - t0 - .30) / .40)); ab = {}
    for sd, sx in (("L", -1), ("R", 1)): g = c + mv(R, A3(sx * h[0], -.62 * h[1], -.42 * h[2])) + np.stack([sx * gap, 0 * t, 0 * t], 1); g[:, 1] = np.minimum(g[:, 1], 2.60); hd = dict(hand=(-sx * .10, .58, .80), palm=(-sx * .97, .20, -.12), elbow=(sx * .75, -.2, -.62), f="flat"); ab[sd] = [(t0 - .5, W(pulso(g, hd["hand"], hd["palm"], (.070, .018))), hd)]
    e.tao("nanay_tanda", lambda k: k.stand(x, y, 180, sway=.2), lean=[(t0, 6, 0, 0)], L=ab["L"], R=ab["R"], look=[(t0, W(x, 4, 1.2))])
    fd = c[:, 1] - h[1] - P[1]; d = .40 + (fd[-1] + .02 - .40) * mj((t - t0 - .30) / .80); a = A3(x, 2.6, 1.13); f = unit(a - P); e.kamera(np.tile(P, (e.N, 1)) + np.stack([.006 * np.sin(t * 2.2), 0 * t, .005 * np.sin(t * 3.1)], 1), a, 26, focus=P + f * d[:, None], fstop=1.3, hand=1.2); mukha(e, ("buboy_laki", "nanay_tanda"), (x + .5, 1.7, 2.1), (x, 2.6, 1.1), 15, (1, .90, .78), .8, .12)
