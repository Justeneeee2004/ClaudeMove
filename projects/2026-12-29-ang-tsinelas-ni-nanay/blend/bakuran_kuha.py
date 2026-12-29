"""bakuran_kuha.py: the shots that play in the yard. story.py says what each one has to show. Buboy (eight) wears yellow; the yard stands as in
bakuran.py: house on the left, aratiles tree and washing tub right of the middle, the chalk wall behind them, the hammock in front on the right."""
import math

import numpy as np
from mathutils import Matrix

import bakuran
import gamit
import gamit_bakuran as G
import hook
import iskor
import kilos
import kit as X
import laruan
from eksena import D, H, S, T, W, Z, Kamera, harap, kuha, mj, mv, pulso, rotm, spring, tr, tungo, unit, wob  # noqa: F401
from tingin import MUKHA

M = {k: v[0] for k, v in MUKHA.items()}
A3 = lambda *v: np.array(v, float)  # noqa: E731


KANLURAN = ((172, 2600, 620, 1.0), (198, 3000, 760, 1.0), (152, 2800, 560, .97))        # clouds for shots that look towards -x


def bundok_kanluran(e):
    """The hills end where the yard shots do not look; the shots towards -x see a mirrored second half of them."""
    q = 2 * math.radians(175); M_ = np.array([[math.cos(q), math.sin(q), 0, 0], [math.sin(q), -math.cos(q), 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])
    for n in (1, 2): o = D.objects[f"Bundok_{n}"].copy(); e.C.objects.link(o); o.matrix_world = Matrix(M_.tolist())


def langit(e, kind="umaga", ulap=False, **g):
    """The light of the hour. ulap: the clouds, only for shots that see the sky (they are volumes and cost time)."""
    q = dict(umaga=dict(), tanghali=dict(az=-60, el=62, sun=4.3, sky=.105, color=(1, .97, .90)), hapon=dict(az=-46, el=27, sun=3.9, sky=.15, color=(1, .82, .60)), dapit=dict(az=-30, el=13, sun=3.5, sky=.20, color=(1, .68, .40)), sikat=dict(az=-34, el=12, sun=3.4, sky=.22, color=(1, .76, .50)), bago=dict(az=62, el=3.0, sun=.7, sky=.42, color=(1, .70, .52)))[kind]
    bakuran.materials(); so, u = bakuran.langit(e.sc, heaps=(hook.HEAPS if ulap is True else ulap) or (), **q); e.tono(**g); return so, u


def araw_sa_tao(e, so, who, lakas=.45, hamog=1.0):
    """Palm leaves let hard little squares of sun through: this person (or these) gets a softer sun of their own, without any shadows in it. hamog 0: the haze does not see that sun."""
    a = so.copy(); a.data = so.data.copy(); a.data.energy *= lakas; a.data.use_shadow = False; a.data.volume_factor = hamog; a.name = "Araw_tao"; e.C.objects.link(a)
    for o, st in ((so, "EXCLUDE"), (a, "INCLUDE")):
        c = D.collections.new(o.name + "_kanino"); [c.objects.link(q) for n in ((who,) if isinstance(who, str) else who) for q in D.collections["Tao_" + n].objects]; o.light_linking.receiver_collection = c
        for q in c.collection_objects: q.light_linking.link_state = st


def bibig(name):
    """Where the closed mouth is, in the head's rest place (m)."""
    me = D.objects[name + ".body"].data; j = [i for i, m in enumerate(me.materials) if m.name == "EW_L_bibig"][0]; q = np.array([me.vertices[v].co for p in me.polygons if p.material_index == j for v in p.vertices]); return q[q[:, 1] < q[:, 1].min() + .012].mean(0)


def dila(e, name, keys, haba=.115, lapad=.050):
    """A tongue that is put out: keys (time, how far 0..1). It lies over the lower lip and wags."""
    k = e.k[name]; g = X.Geo(61); t = np.linspace(0, 1, 9); L_ = [(0, -.010 - haba * .55 * q ** .8, .004 - haba * .85 * q ** 2.0) for q in t]; mt = laruan.gawa("dila", "#D9605E", lambda g_: g_.out("#D65A58", .36)); a = np.linspace(0, 2 * math.pi, 20, endpoint=False); w = lapad * np.array([.80, .92, 1, 1.03, 1.0, .94, .82, .60, .24]); h = .017 * np.array([.8, 1, 1, 1, 1, .95, .85, .65, .3]); T_ = unit(np.gradient(np.array(L_), axis=0)); up = np.cross(A3(1, 0, 0), T_)
    P = np.array(L_)[:, None] + np.cos(a)[None, :, None] * w[:, None, None] * A3(1, 0, 0) + (np.sin(a) * (1 - .55 * np.exp(-(np.cos(a) / .28) ** 2) * (np.sin(a) > 0)))[None, :, None] * h[:, None, None] * up[:, None]
    n, m = P.shape[:2]; F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n - 1) for j in range(m)] + [tuple((n - 1) * m + j for j in range(m))]; g.add((P.reshape(-1, 3), F, [np.zeros((len(f), 2)) for f in F]), "L_dila"); o = g.done("Dila_" + name, e.C, sharp=None); del mt
    c = bibig(name); R_, P_ = k.gp("head"); v = tr(e.t, [(q[0], np.array([q[1]]), *(q[2:3])) for q in keys], .16)[:, 0]; v = spring(v, 6, .7); wag = 7 * np.sin(e.t * 9) * v; j = np.clip(np.broadcast_to(k.s.get("jawOpen", 0.0), (e.N,)), 0, 1)
    at = np.broadcast_to(P_, (e.N, 3)) + mv(np.broadcast_to(R_, (e.N, 3, 3)), c - k.H0["head"] + np.stack([0 * j, .012 - .018 * v, -.012 - .040 * j], 1)); e.bakas(o, at, np.broadcast_to(R_, (e.N, 3, 3)) @ rotm((0, 1, 0), wag), np.stack([np.maximum(.55 + .45 * v, .001), np.maximum(v, .001), np.maximum(v, .001)], 1)); e.nakikita(o, [(e.t0 - .1, bool(v[0] > .02))] + [(float(e.t[i + 1]), bool(v[i + 1] > .02)) for i in np.flatnonzero(np.diff((v > .02).astype(int)))]); return o


def tala_kulay(e, **k):
    """The wall as the children left it."""
    A = iskor.iskor(e.C, **k); A["laro"] = iskor.laro(e.C, k.get("kupas", 0)); return A


@kuha("bakuran")
def s01(e):
    langit(e, ulap=True); hook.HABA = e.f1; b = laruan.bring; laruan.bring = lambda *a, **k: None
    try: hook.pagkilos(e.sc)
    finally: laruan.bring = b
    e.kasama("buboy", "nanay")


@kuha("bakuran")
def s02(e):
    """The race along a hundred marks, and the champion at its end."""
    langit(e); e.kasama("buboy"); tala_kulay(e); a, z = e.t0 + .42, e.w(5) - .28; hip = e.w(5) - .02
    R = [(e.t0, H(.02, .30, -.13), dict(hand=(-.45, .25, .85), palm=(-.2, -.95, .1), elbow=(.8, .2, -.6), f="soft")), (hip + .62, H(.02, .31, -.12), dict(hand=(-.45, .25, .85), palm=(-.2, -.95, .1), elbow=(.8, .2, -.6), f="open")), (e.w(8) + .1, S(.24, .20, -.26), dict(hand=(-.7, .5, .3), palm=(0, -.9, .2), elbow=(.9, -.2, -.2), f="fist", d=.4))]
    L = [(e.t0, S(.10, -.02, -.34), dict(hand=(-.6, .3, -.6), palm=(-.5, -.5, 0), elbow=(.9, -.3, 0), f="fist"))]
    k = e.tao("buboy", lambda k: k.stand(6.80, 5.77, -34, sway=.5, weight=.8, wide=.06), look=[(e.t0, W(6.45, 4.7, .72)), (e.w(7) - .1, W(6.10, 4.45, 1.0))], head=.8, tilt=np.interp(np.arange(e.f0 - 1, e.f1 + 2) / 30, [e.w(7) - .1, e.w(7) + .3], [2, 9]), R=R, L=L, lean=[(e.t0, -4, 6, 0)],
          face=[(e.t0, dict(M["payapa"], pucker=.2)), (hip, dict(cheekPuff=.9, pucker=.9, brow=.5, squint=.3)), (hip + .28, dict(pucker=1, funnel=.5, brow=.4, squint=.5, cheekPuff=.25), .12), (e.w(7), dict(M["pilyo"]), .3), (e.w(9) + .2, dict(M["pilyo"], jaw=.30, upper=.4, smile=.9), .3)], blink=(e.w(7) - .02,), quiet=((hip - .3, hip + .7),))
    g = (np.broadcast_to(k.at("finger3-1.R", True), (e.N, 3)))[int(np.argmin(np.abs(e.t - hip - .05)))]; f = harap(-34)[0]
    for i in range(3): e.alikabok([(*(g + f * (.02 + .07 * i) + A3(0, 0, .01 * i)), hip + .03 + .05 * i, .040 + .026 * i)], taas=.05, haba=.85 + .1 * i, kulay="#FBF8F0", tulak=tuple(f[:2] * (.10 + .10 * i)))
    e.kamera([(e.t0, (4.46, 5.40, 1.00)), (a, (4.50, 5.42, 1.00), .42), (z, (6.02, 5.30, .96), z - a), (z + .16, (6.16, 4.90, .93), .24), (e.t1, (6.22, 4.98, .92), 2.6)], [(e.t0, (4.42, 6.0, .99)), (a, (4.52, 6.0, .98), .42), (z, (6.34, 6.0, .90), z - a), (z + .16, (6.80, 5.68, .88), .24)], [(e.t0, 24.0), (z, 24.0), (z + .3, 27.0, .4)], focus=[(e.t0, (4.42, 6.0, .99)), (a, (4.52, 6.0, .98), .42), (z, (6.34, 6.0, .90), z - a), (z + .2, (6.74, 5.62, .92), .24)], fstop=5.6, hand=.6)


@kuha("bakuran")
def s03(e):
    """Upside down from the branch; the camera rolls until he is the right way up and the world hangs from the sky."""
    langit(e, ulap=True); e.kasama("buboy"); sw = 5 * np.sin((e.t - e.t0) * 2.1 + .4); x, y = 2.30, 3.245; hz = 1.485
    def pose(k):
        k.reset(); k.place(x, y, 0, 192); k.turn("root", x=180 + sw)
        for s, g in (("L", 1), ("R", -1)): k.turn("upperleg01." + s, x=6, z=g * 4); k.turn("lowerleg01." + s, x=-118); k.turn("foot." + s, x=-12)
        kn = (k.at("lowerleg01.L") + k.at("lowerleg01.R")) / 2; k.T = k.T + A3(x, y, hz) - kn; k._c = {}; k.leg_done = True
    R = [(e.t0, S(.05, .13, .19), dict(hand=(-.2, .1, .9), palm=(-.7, -.4, 0), elbow=(.9, .2, 0), f="soft")), (e.w(2) + .1, S(.20, .10, .26), dict(hand=(.2, .2, .9), palm=(-.6, .6, 0), elbow=(.9, .1, 0), f="open"))]
    L = [(e.t0, S(.06, .06, .29), dict(hand=(0, .1, 1), palm=(-.8, .2, 0), elbow=(.9, 0, 0), f="relax"))]
    k = e.tao("buboy", pose, look=[(e.t0, W(2.18, 1.6, .80))], head=.5, tilt=0, R=R, L=L, face=[(e.t0, dict(M["ngiti"], cheekPuff=.75, jaw=.0)), (e.w(1), dict(M["ngiti"], cheekPuff=.35, jaw=.25, smile=1)), (e.w(3), dict(M["pilyo"], cheekPuff=.55, smile=.8)), (e.w(5), dict(M["pilyo"], smile=1, jaw=.35, upper=.5, cheekPuff=.2))], breathe=.5, quiet=((0, 9),))
    e.ilaw("Harap", (2.0, .7, 1.2), (2.3, 3.2, .85), 46, (1, .97, .92), 1.4, only=("buboy",), spec=.1, shadow=False); F = k.ulo()[0]; c = F.mean(0); r = 180 * mj((e.t - e.w(0) - .55) / 1.35); d = [(e.t0, (c[0] - .02, c[1] - .80, c[2] + .02)), (e.t1, (c[0] - .24, c[1] - 1.44, c[2] + .10), 2.4)]
    e.kamera(d, [(e.t0, c), (e.t1, c + A3(.02, 0, .24), 2.4)], [(e.t0, 40.0), (e.t1, 30.0, 2.4)], focus=c - A3(0, .15, 0), fstop=4.0, roll=r, hand=.6)


# --- the law ------------------------------------------------------------------------------------------------------------------------------

@kuha("bakuran")
def s04(e):
    """Court behind the washing tub: a shadow passes, everybody is gone, a finger comes back."""
    so, u = langit(e, ulap=True); e.kasama("buboy", "totoy", "nene"); e.tago("Labahan"); x, y = 1.9, -1.0; G.hukuman(e.C, x, y); t0 = e.t0; an = e.w(4) - .52; wala = e.w(4) - .12; balik = e.w(6) - .10; t = e.t
    # the slipper itself flies outside the picture; only its shadow comes in
    s = gamit.tsinelas("Tsinelas_anino", e.C, False, 3.4); s.visible_camera = False; q = (t - an) / .62; ln = np.array(u) * (2.6 / u.z); P = A3(x, y + .30, .55) + ln + np.clip(q - .5, -1.6, 1.6)[:, None] * A3(3.6, .5, 0); e.bakas(s, P, rotm((0, 0, 1), 60 + 260 * (t - an)) @ rotm((1, 0, 0), 12)); e.nakikita(s, [(t0 - .1, False), (an - .30, True), (an + .92, False)])
    dash = lambda a, b=.17: mj((t - a) / b)  # noqa: E731
    hit = [t0 + .16 + .36 * i for i in range(3)]                                # the judge's ladle
    up, dn = dict(hand=(-.15, .75, .65), palm=(-.9, 0, .1), elbow=(.8, -.2, -.3), f="hold", d=.15), dict(hand=(-.25, .95, -.15), palm=(-.9, 0, .1), elbow=(.8, -.2, -.3), f="hold", d=.10)
    R = [(t0 - .2, S(.02, .24, .10), up)] + [k for h in hit for k in ((h, S(.00, .27, -.13), dn), (h + .19, S(.02, .24, .10), up))] + [(an + .12, S(.06, .22, .02), dict(up, d=.25))]
    L = [(t0, S(.02, .26, -.115), dict(hand=(-.5, .8, 0), palm=(0, 0, -1), elbow=(.8, -.2, -.2), f="flat"))]
    z = -1.15 * dash(wala, .14) + (1.15 + .05) * mj((t - balik) / .15) - .05 * mj((t - balik - .14) / .16); F2 = dict(hand=(0, .15, 1), palm=(-.2, .95, 0), elbow=(.8, .2, -.6), f="point", d=.12); R += [(balik + .10, S(.17, .13, .27), F2)] + [q for i in range(3) for q in ((balik + .32 + .36 * i, S(.17, .19, .21), dict(F2, d=.12)), (balik + .50 + .36 * i, S(.17, .13, .27), dict(F2, d=.14)))]; L += [(balik + .1, S(.08, .08, -.30), dict(hand=(-.2, .5, -.8), palm=(-.8, 0, .2), elbow=(.9, -.3, 0), f="fist", d=.2))]
    k = e.tao("buboy", lambda k: (k.stand(x, y + .43, 0, sway=.2), k.shift([(t0, 0, 0, 0)])), look=[(t0, W(x, -5, .78)), (an + .02, W(x + 1.0, -2.4, 2.4)), (wala + .2, W(x, -5, .8))], head=.45, R=R, L=L, talk=(), face=[(t0, dict(M["pilyo"], jaw=.15)), (e.w(0), dict(knit=.5, smile=.25, brow=.3, jaw=.25)), (e.w(2), dict(knit=.4, smile=.5, brow=.4, jaw=.12)), (an + .10, dict(M["takot"]), .12), (balik - .05, dict(lids=1, knit=.95, press=.8, sneer=.5, stretch=.5, cheeks=.7), .1)], quiet=((an - .1, e.t1 + 1),), bake=False)
    k.T = np.broadcast_to(k.T, (e.N, 3)) + np.stack([0 * z, 0 * z, z], 1); k.bake(); sd = G.sandok(e.C); m = np.eye(4); m[:3, :3] = rotm((0, 0, 1), -78); k.hold("R", sd, m); e.nakikita(sd, [(t0 - .1, True), (balik - .1, False)])
    B_ = lambda k, dx, a: setattr(k, "T", np.broadcast_to(k.T, (e.N, 3)) + (dash(a, .20) * 3.2)[:, None] * A3(dx, .35, 0))  # noqa: E731
    H1 = dict(hand=(-.55, .45, .75), palm=(-.7, -.5, 0), elbow=(.7, .1, -.7), f="hold")
    q1 = e.tao("totoy", lambda k: k.stand(x - .50, y + .50, 6, sway=.6, weight=.5), look=[(t0, W(x - .1, -5, .9)), (an, W(x + .6, -2.4, 2.4))], head=.5, tilt=-4, R=[(t0, S(-.005, .245, -.015), H1)], L=[(t0, S(-.005, .245, -.015), H1)], lean=[(t0, 0, 0, 0), (wala, 0, -24, 0, .12)], face=[(t0, dict(M["ngiti"], jaw=.15)), (an + .12, M["takot"], .12)], quiet=((an - .1, e.t1),), bake=False); B_(q1, -1, wala + .02); q1.bake()
    pp = G.papel(e.C); c = (np.broadcast_to(q1.at("wrist.L"), (e.N, 3)) + np.broadcast_to(q1.at("wrist.R"), (e.N, 3))) / 2; f, l = harap(6); e.bakas(pp, c + f * .055 + A3(0, 0, .085), rotm((0, 0, 1), 6 + 2.5 * np.sin(t * 5)) @ rotm((0, 1, 0), 3 * np.sin(t * 7 + 1)) @ rotm((1, 0, 0), -6))
    nd = 13 * np.maximum(0, np.sin((t - t0) * 7.0)) * (1 - mj((t - an) / .2))
    q2 = e.tao("nene", lambda k: k.stand(x + .50, y + .50, -6, sway=.6, weight=-.5), look=[(t0, W(x + .2, -5, .85)), (an + .03, W(x + 1.4, -2.4, 2.3))], head=.5, tilt=5, turn={"head": [(t0, 0, 0, 0)]}, R=[(t0, S(.02, .20, -.20), dict(hand=(-.8, .5, 0), palm=(0, -.4, -.9), elbow=(.8, -.2, -.4), f="soft"))], L=[(t0, S(.02, .22, -.18), dict(hand=(-.8, .5, 0), palm=(0, -.4, -.9), elbow=(.8, -.2, -.4), f="soft"))], lean=[(t0, 0, 0, 0), (wala, 0, 24, 0, .12)], face=[(t0, dict(M["ngiti"])), (an + .13, M["gulat"], .12)], quiet=((an - .1, e.t1),), after=lambda k: k.turn("head", x=nd, add=True), bake=False); B_(q2, 1, wala); q2.bake()
    e.alikabok([(x - .56, y + .52, .22, wala + .05, 1.05), (x + .56, y + .52, .22, wala + .03, 1.05), (x, y + .62, .50, wala + .03, .95)], haba=1.45, taas=.16)
    e.kamera((x, y - 2.80, 1.02), (x, y + .4, .92), 35, focus=(x, y + .30, .9), fstop=8, hand=0)


# --- the tree -----------------------------------------------------------------------------------------------------------------------------
UPO = (2.60, 3.345, 1.375)                                                      # where he sits on the low branch


def sinag(e, a=(1.2, -1.6, 4.6), b=(2.62, 3.30, 1.75), w=1150, laki=30):
    """A patch of sun that finds its way through the crown onto the boy."""
    o = e.ilaw("Sinag", a, b, w, (1, .92, .78), kind="SPOT", spec=.4); o.data.spot_size, o.data.spot_blend, o.data.shadow_soft_size = math.radians(laki), .75, .10; f = e.ilaw("Lilim", (3.0, .2, 1.3), b, 26, (.93, .97, 1), 1.6, spec=.05, shadow=False); return o, f


def sa_sanga(k, hd=14, duyan_paa=1.0):
    k.sit(*UPO, hd, spread=11, thigh=80, shin=70, lean=6); t = k.t
    for s, g in (("L", 1), ("R", -1)): k.turn("lowerleg01." + s, x=-66 + duyan_paa * 17 * np.sin(t * 4.4 + g * 1.25)); k.turn("foot." + s, x=-14 + duyan_paa * 8 * np.sin(t * 4.4 + g * 1.25 - .6))


def gapang(P, t, u0, bilis, haba=.95, K=46, r=.070, dy=.03):
    """The snake along a branch: its line over time; u0: where its neck is at the start (m from the trunk), bilis: m/s."""
    P = np.concatenate([[[3.86, 3.70, 1.05], [3.86, 3.68, 1.40]], P]); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s = u0 + d[2] + bilis * (t - t[0]); q = s[:, None] - haba * np.linspace(1, 0, K); C = np.stack([np.interp(q, d, P[:, i]) for i in range(3)], -1); C[..., 1] -= r * np.cos(q * 11) + dy; C[..., 2] += r * np.abs(np.sin(q * 11)) * .7 + .040 + .012 * np.sin(q * 26 - t[:, None] * 3); return C


def ulo_sunod(C, haba=.06):
    """The head looks where the neck goes."""
    f = unit(C[:, -1] - C[:, -4]); z = np.tile(A3(0, 0, 1.0), (len(f), 1)); x = unit(np.cross(-f, z)); return np.stack([x, -f, np.cross(x, -f)], -1)


NANAY_BATO = A3(1.30, -1.95, 0)                                                 # where she throws from in shots 7 and 21
BITIN = A3(2.995, 3.40, 1.80)                                                   # where the snake's neck ends, its nose a hand's width from his


def ahas_bitin(e, P, tama, r, ulo=BITIN, leeg=(2.60, 3.34, 1.84), gilid=1, ikid=2.0, lapit=.10):
    """The snake waits: wound round the high branch P, the neck hangs down in a hook and the head looks at his neck, until the slipper meets it
    at the time tama. gilid: the side of the branch where it comes down (1 the wall's, -1 the yard's). Returns its parts and its line over time."""
    t, t0, N, K = e.t, e.t0, e.N, 84; hd = tungo(ulo, leeg); f = harap(hd)[0]; rb = .075 - .049 * np.linspace(0, 1, len(P)) ** .8; d = unit(P[-1] - P[0]); n1 = unit(np.cross(d, A3(0, 0, 1))); n2 = np.cross(n1, d); q = np.linspace(0, 1, 64); xs = ulo[0] + lapit + .15 * ikid * (1 - q)
    ax = np.stack([np.interp(-xs, -P[:, 0], P[:, i]) for i in range(3)], -1); rr = np.interp(-xs, -P[:, 0], rb); an = 2 * math.pi * ikid * (1 - q); of = np.cos(an)[:, None] * n1 * gilid + np.sin(an)[:, None] * n2; h = np.linspace(0, 1, 40)[1:]; C = np.empty((N, K, 3)); g = np.maximum(t - tama, 0); kick = mj(g / .10); fl = np.maximum(t - tama - .26, 0)
    for n in range(N):
        s_ = t[n] - t0; en = ulo + A3(0, 0, .016 * math.sin(s_ * 2.1)) + f * (.030 * math.sin(s_ * 1.6) - .01); co = ax + of * ((rr + r * .95) * (1 + 2.2 * fl[n]))[:, None]; b0 = co[-1]; b1, b2 = b0 + A3(.01, 0, -.24), en - f * .15 + A3(0, 0, -.19); hg = ((1 - h) ** 3)[:, None] * b0 + (3 * h * (1 - h) ** 2)[:, None] * b1 + (3 * h * h * (1 - h))[:, None] * b2 + (h ** 3)[:, None] * en
        hg = hg + (kick[n] * h ** 1.7)[:, None] * (A3(0, .15, .13) - f * .07); L_ = np.concatenate([co, hg]); D_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L_, axis=0), axis=1))]); C[n] = np.stack([np.interp(np.linspace(0, D_[-1], K), D_, L_[:, i]) for i in range(3)], -1)
    C = C + np.stack([.05 * fl, .12 * fl, -4.9 * fl ** 2], -1)[:, None]; R = np.broadcast_to(rotm((0, 0, 1), hd + 4 * np.sin(t * 3)), (N, 3, 3)) @ rotm((1, 0, 0), -4 + 62 * kick) @ rotm((0, 1, 0), 26 * kick); A = G.ahas(e, C, R, r=r); A["kick"] = kick; return A, C


@kuha("bakuran")
def s05(e):
    """The first time, up in the aratiles tree. Something green moves in the leaves behind him."""
    langit(e, ulap=True); sinag(e); e.kasama("buboy"); P = G.sangang_mataas(e.C); C = gapang(P, e.t, 1.28, .24); a = G.ahas(e, C, ulo_sunod(C), r=.025); a["bituin"].hide_render = True; kain = e.w(2) + .10; t0 = e.t0; f = W(2.24, 2.98, 2.19)
    R = [(t0, f, dict(hand=(.1, .3, .9), palm=(-.3, .8, 0), elbow=(.9, .1, -.3), f="pinch")), (t0 + .30, W(2.25, 2.99, 2.16), dict(hand=(.1, .3, .9), palm=(-.3, .8, 0), elbow=(.9, .1, -.3), f="pinch", d=.25)), (kain, H(.065, .165, -.155), dict(hand=(-.75, -.45, .45), palm=(-.3, -.9, 0), elbow=(.9, .1, -.4), f="pinch", d=.55)), (kain + .55, S(.20, .16, -.12), dict(hand=(-.2, .6, .5), palm=(-.6, .1, .5), elbow=(.8, -.1, -.5), f="soft", d=.5))]
    L = [(t0, S(.13, .03, -.275), dict(hand=(.5, .3, -.5), palm=(0, -.2, -1), elbow=(.8, -.5, 0), f="hold"))]; ch = np.sin((e.t - kain) * 15) * (e.t > kain + .12)
    k = e.tao("buboy", sa_sanga, look=[(t0, W(2.25, 2.7, 2.3)), (kain - .2, W(3.1, .6, 1.4)), (e.w(4) + .25, W(3.6, .4, 1.9))], head=.65, tilt=3, R=R, L=L, face=[(t0, dict(brow=.6, smile=.35, jaw=.12, dila=0)), (kain - .16, dict(jaw=.75, brow=.6, wide=.3, upper=.3), .22), (kain + .10, dict(cheekPuff=.9, smile=.55, squint=.45, press=.4), .16), (e.t1 + .2, dict(cheekPuff=.75, smile=.9, squint=.7, cheeks=.5), .5)], after=lambda k: k.add("jawOpen", np.maximum(ch, 0) * .22))
    b = G.aratiles(e.C); g = k.grip("R")[1]; e.bakas(b, g + (np.broadcast_to(k.at("finger2-1.R"), (e.N, 3)) - np.broadcast_to(k.at("wrist.R"), (e.N, 3))) * 1.25, K=np.full(e.N, 1.0)); e.nakikita(b, [(t0 - .1, True), (kain + .03, False)])
    r = np.random.default_rng(8)
    for i, (x, y, z) in enumerate(((2.12, 2.94, 2.27), (2.31, 3.02, 2.29), (2.02, 3.08, 2.22), (3.02, 3.05, 2.42), (3.12, 3.12, 2.36))): o = G.aratiles(e.C, f"Bunga_{i}"); o.location = (x, y, z); o.rotation_euler = (r.normal(0, .2), r.normal(0, .2), 0)
    g = X.Geo(62); [g.tube([(2.45, 3.45, 2.52), (2.28, 3.10, 2.44), (2.05, 2.98, 2.36)], [.016, .011, .007], "balat_puno", 8), g.tube([(3.35, 3.5, 2.55), (3.12, 3.15, 2.50), (2.98, 3.02, 2.50)], [.016, .011, .007], "balat_puno", 8)]; g.done("Sanga_bunga", e.C, sharp=None); o = bakuran.yungib("Dahon_bunga", e.C, [(2.12, 3.02, 2.42, .16, .15, .09), (3.06, 3.08, 2.54, .15, .14, .09)], seed=17); bakuran.lagay("bunga", o, D.collections["Mga_dahon"], 170.0, 19, (.7, 1.1), (.15, .9))
    e.kamera([(t0, (3.16, .98, 1.26)), (e.t1, (3.10, 1.24, 1.30), 2.4)], (2.58, 3.30, 1.86), 38, focus=(2.60, 3.18, 1.92), fstop=4.0, hand=.8); e.salita("1", 225, 420, 1.3, 200, "yellow", e.w(0) + .05, tilt=6)


# --- her shout ----------------------------------------------------------------------------------------------------------------------------
NAN = (-5.35, -1.35, 101)                                                       # where Nanay stands at the washing, and where she looks


G_ = dict(knit=1, wide=.55, sneer=.8, upper=.7, lower=.45, iris=-.24)            # her shouting face


def sigaw(e, t, hulog, tuloy=False):
    """Nanay lets the wet sheet fall and shouts. t: when the shout begins. tuloy: we see what comes after the push (shot 27)."""
    x, y, hd = NAN; f, l = harap(hd); ahas_ = W(2.75, 3.75, 2.05); t0 = e.t0; h = dict(hand=(-.2, .9, .2), palm=(-.4, -.2, -.9), elbow=(.8, -.2, -.5), f="hold")
    kz = e.suot("nanay", "LR"); q = mj((e.t - t - .5) / .4) if tuloy else np.zeros(e.N); alis = t0 + .80              # alis: her feet are below the picture, there the right slipper comes off
    if tuloy: e.nakikita(D.objects["Suot_nanay_R"], [(t0 - .1, True), (alis, False)])
    def pose(k):
        k.stand(x, y, hd, sway=.25, wide=.105, weight=-.3, z=(kz, 0.0) if tuloy else kz, bend=.012 + q * (.032 + .011 * np.sin(e.t * 41)))
        if tuloy: k.home = (*k.home[:5], (kz, kz * (np.round(e.t * T.FPS) < round(alis * T.FPS))))
    R = [(t0 - .1, S(.03, .36, .02), h), (hulog + .30, S(.17, .20, .06), dict(hand=(.1, .4, .9), palm=(-.4, .8, 0), elbow=(.9, -.1, -.4), f="open", d=.26)), (t + 1.02, S(.07, .22, -.40), dict(hand=(-.1, .3, -.95), palm=(-.8, 0, .1), elbow=(.8, -.5, 0), f="hold", d=.42))]
    L = [(t0 - .1, S(.03, .36, .02), h), (hulog + .30, S(.16, .22, .02), dict(hand=(.1, .5, .8), palm=(-.4, .8, 0), elbow=(.9, -.1, -.4), f="open", d=.26)), (t + .95, H(.215, .175, -.250), dict(hand=(-.10, .30, .95), palm=(-.95, .10, .1), elbow=(.8, .1, -.6), f="flat", d=.34))] if not tuloy else [(t0 - .1, S(.03, .36, .02), h), (hulog + .30, S(-.10, .125, -.10), dict(hand=(-.85, .1, .45), palm=(0, -1, .1), elbow=(.8, -.1, -.6), f="flat", d=.30))]
    k = e.tao("nanay", pose, look=[(t0, W(*(A3(x, y, 0) + f * 1.6 + l * .2 + A3(0, 0, .85)))), (t0 + .06, ahas_)], lookd=.22, head=.7, talk=() if tuloy else [(t - .1, t + 1.6)], R=R, L=L, lean=[(t0, 5, 0, 0), (hulog + .3, -3, 0, 0, .25), (t + 1.0, 9, -7, 0, .4)], shift=[(t0, 0, 0, 0), (t + 1.0, *(f * .05), -.03, .4)], shz=3.0,
              face=[(t0 - .1, dict(brow=.15)), (t0 + .22, dict(wide=1, brow=.8, inner=.7, jaw=.25, iris=-.25), .16)] + ([(t + .06, dict(G_, jaw=.80), .10), (t + .34, dict(G_, jaw=.30), .10), (t + .50, dict(G_, jaw=.92), .12), (t + .95, dict(inner=1, brow=.5, wide=.7, stretch=.6, lower=.4, jaw=.30, iris=-.34, luha=.7), .35), (e.w(4), dict(inner=1, wide=.35, lids=.25, stretch=.35, lower=.35, jaw=.14, iris=-.2, luha=1), .5)] if tuloy else []) + [(t + .12, dict(knit=1, wide=.55, sneer=.8, upper=.7, lower=.45, jaw=.25, iris=-.24), .16), (t + 1.45, dict(knit=.85, wide=.75, sneer=.4, inner=.25, stretch=.55, lower=.5, jaw=.22, iris=-.30), .3)] * (not tuloy), quiet=((t0 - 1, e.t1 + 1),), laughs=(), after=(lambda k: k.turn("spine02", x=1.6 * np.sin(e.t * 7.5) * q, add=True)) if tuloy else None)
    if tuloy: o = gamit.tsinelas("Tsinelas", e.C, False, 1.12); k.hold("R", o, HAWAK); e.nakikita(o, [(t0 - .1, False), (t0 + 1.0, True)])
    a, b = (np.broadcast_to(k.grip(s)[1], (e.N, 3)) for s in "RL"); G.kumot(e, a + A3(0, 0, .02), b + A3(0, 0, .02), hulog, w=.8, h=.66); return k, f, l


@kuha("bakuran")
def s06(e):
    langit(e, ulap=KANLURAN); bundok_kanluran(e); e.kasama("nanay"); k, f, l = sigaw(e, e.w(0), e.t0 + .16); x, y, _ = NAN; m = e.mata("nanay").mean(0); p0, p1 = A3(x, y, 0) + f * 3.1 - l * .55 + A3(0, 0, 1.02), m + f * .93 - l * .20 + A3(0, 0, -.05)
    e.kamera([(e.t0, p0), (e.t0 + .16, p0, .1), (e.t0 + .95, p1, .80), (e.t1, p1 + f * -.06, .8)], [(e.t0, (x, y, .88)), (e.t0 + .16, (x, y, .88), .1), (e.t0 + .95, m + f * .1 + A3(0, 0, -.05), .80)], 34, focus=[(e.t0, (x, y, 1.2)), (e.t0 + .9, m + f * .14, .8)], fstop=4.5, hand=1.4)


@kuha("bakuran")
def s07(e):
    """He plugs his ears, sings and ducks; the slipper goes into the leaves behind him."""
    langit(e, ulap=True); sinag(e); e.kasama("buboy"); P = G.sangang_mataas(e.C); t = e.t; t0 = e.t0; tama = e.w(3, 1) + .34; tx = e.w(4); hagis = tama - .52
    a, C = ahas_bitin(e, P, tama, .025, A3(2.96, 3.74, 1.90), gilid=-1, ikid=2.4); a["bituin"].hide_render = True; e.isulat(a["panga"], "rotation_euler", np.full(e.N, math.radians(4)), 0); [e.nakikita(o, [(t0 - .1, True), (tama + .62, False)]) for o in (a["katawan"], a["itaas"], a["panga"], a["mata"])]
    ear = lambda d=.42: dict(hand=(-1, .10, .12), palm=(0, .8, -.6), elbow=(.9, .2, -.1), f="point", d=d)  # noqa: E731
    R = [(t0, S(.13, .10, -.10), dict(hand=(-.1, .6, .5), palm=(-.6, .1, .5), elbow=(.8, -.1, -.5), f="soft")), (t0 + .42, H(.262, -.075, -.035), ear())]; L = [(t0, S(.13, .10, -.10), dict(hand=(-.1, .6, .5), palm=(-.6, .1, .5), elbow=(.8, -.1, -.5), f="soft")), (t0 + .46, H(.262, -.075, -.035), ear())]
    la = np.maximum(0, np.sin((t - t0 - .45) * 10.5)) * mj((t - t0 - .4) / .2) * (1 - mj((t - hagis - .1) / .15)); sway = 8 * np.sin((t - t0) * 5.2) * mj((t - t0 - .3) / .3) * (1 - mj((t - hagis) / .2))
    e.tao("buboy", lambda k: sa_sanga(k, 12), look=[(t0, W(2.6, 1.0, 1.7)), (t0 + .7, W(2.5, .6, 2.6)), (tama + .28, W(-2, 0, 1.5)), (tx - .15, W(2.95, .4, 1.55))], head=.6, tilt=sway * .8, R=R, L=L, lean=[(t0, 0, 0, 0), (hagis + .28, 27, 7, 0, .22), (tama + .55, 0, 0, 0, .4)],
          face=[(t0, dict(brow=.6, jaw=.1, smile=.3)), (t0 + .5, dict(brow=.75, inner=.3, smile=.55, lids=.35), .25), (hagis + .26, dict(lids=1, knit=.6, press=.7, stretch=.6, cheeks=.7), .14), (tama + .42, dict(M["pilyo"], brow=.5), .25), (tx + .02, dict(jaw=.36, smile=.75, squint=.6, cheeks=.6, brow=.5, lower=.2), .16)], quiet=((hagis, tama + .5),), after=lambda k: (k.add("jawOpen", la * .55), k.add("mouthFunnel", la * .45), k.turn("spine02", y=sway * .5, add=True), k.turn("spine04", y=-sway * .3, add=True)))
    dila(e, "buboy", [(t0, 0), (tx + .10, 1, .12), (e.t1 + 1, 1)], .130, .056); s = gamit.tsinelas("Tsinelas", e.C, False, 1.12); b = BITIN + A3(.0, .06, .02); e.lipad(s, b + (NANAY_BATO + A3(0, 0, 1.45) - b) * .62, b, hagis, tama + .01, taas=.26, ikot=1150, R0=rotm((1, 0, 0), 28.0))
    G.ulan_ng_dahon(e, 58, (2.90, 3.66, 2.36), (.42, .14, .16), tama, seed=6, lapad=1.1, pataas=1.8); G.ulan_ng_dahon(e, 16, (2.4, 3.1, 2.60), (.45, .14, .10), tama + .04, seed=9)
    e.kamera((3.02, .72, 1.34), (2.64, 3.30, 1.92), 39, focus=(2.60, 3.18, 1.92), fstop=4.5, hand=.7); e.salita("SABLAY!", 540, 335, 1.2, 172, "red", tx, tilt=-4)


@kuha("bakuran")
def s21(e):
    """The same throw from behind: a snake hangs a hand's width from his neck, and the slipper meets it on the nose."""
    langit(e); sinag(e, a=(5.0, 6.6, 4.6), b=(2.8, 3.5, 1.9), w=1000); e.kasama("buboy", "nanay"); P = G.sangang_mataas(e.C, True); t = e.t; t0 = e.t0; tama = e.w(3) + .06; hagis = tama - .42
    a, C = ahas_bitin(e, P, tama, .036); op = 10 + 42 * mj((t - t0 - .25) / .35) - 26 * a["kick"]; e.isulat(a["panga"], "rotation_euler", np.radians(op), 0); e.nakikita(a["mata"], [(t0 - .1, True), (tama + .03, False)]); e.nakikita(a["bituin"], [(t0 - .1, False), (tama + .03, True)])
    ear = dict(hand=(-1, .10, .12), palm=(0, .8, -.6), elbow=(.9, .2, -.1), f="point"); w = 7 * np.sin((t - t0) * 5.2)
    e.tao("buboy", lambda k: sa_sanga(k, 12), look=[(t0, W(2.9, .5, 1.6))], head=.6, tilt=w, R=[(t0, H(.262, -.075, -.035), ear)], L=[(t0, H(.262, -.075, -.035), ear)], lean=[(t0, 0, 0, 0), (tama + .10, 24, 7, 0, .3), (tama + .6, 0, 0, 0, .4)])
    n0 = A3(3.22, -1.75, 0); hn = tungo(n0, BITIN); f, l = harap(hn); z = e.suot("nanay", "L"); e.tao("nanay", lambda k: k.stand(n0[0], n0[1], hn, sway=.3, wide=.13, z=z), look=[(t0, W(*BITIN))], lean=[(t0, -8, 0, -30), (hagis + .10, 24, -6, 34, .22)], shift=[(t0, 0, 0, 0), (hagis + .1, *(f * .14), -.05, .25)], shz=3, R=[(t0, S(.10, -.20, .30), dict(hand=(0, -.4, .9), palm=(0, .6, .5), elbow=(.8, -.3, .2), f="hold")), (hagis + .10, S(.06, .40, .06), dict(hand=(0, .9, .2), palm=(-.2, .2, -.9), elbow=(.8, 0, 0), f="open", d=.20))], face=[(t0, M["galit"])])
    s = gamit.tsinelas("Tsinelas", e.C, False, 1.12); fs = harap(tungo(BITIN, (2.60, 3.34)))[0]; nose = BITIN + fs * .10 + A3(0, -.10, .02); A0 = n0 + f * .5 + A3(0, 0, 1.35); u = np.clip((t - hagis) / (tama - hagis), 0, 1); PP = A0 + (nose - A0) * u[:, None] + A3(0, 0, 1) * (4 * .34 * u * (1 - u))[:, None]; aft = np.maximum(t - tama, 0); PP = PP + aft[:, None] * (f * -.9 + l * -.35) + np.stack([0 * aft, 0 * aft, 1.7 * aft - 4.9 * aft ** 2], -1); ang = 1150 * (np.minimum(t, tama) - tama) + 420 * aft; e.bakas(s, PP, rotm((0, 0, 1), hn) @ rotm((1, 0, 0), 24.0) @ rotm((.12, .1, 1), ang)); e.nakikita(s, [(t0 - .1, False), (hagis, True)])
    e.ilaw("Likod", (3.9, 5.4, 2.7), BITIN, 55, (1, .95, .86), 1.2, spec=.2, shadow=False); c = A3(2.92, 4.75, 1.86)
    e.kamera([(t0, c), (e.t1, c + A3(0, -.12, 0), 2.2)], (2.80, 3.30, 1.86), 32, focus=BITIN + A3(-.1, 0, 0), fstop=7.1, hand=.7); e.salita("SAPUL!", 540, 330, .62, 170, "yellow", tama + .16, tilt=4)


# --- the hammock --------------------------------------------------------------------------------------------------------------------------
HIGA = -3.62                                                                    # where his hips lie, along the hammock


def sa_duyan(e, phi, taas_ulo=20):
    """How he lies in the swinging hammock: the pose for e.tao and the hammock's own two functions."""
    saan, taas = G.sa_tela(e, phi); return (lambda k: G.higa(k, saan, taas, phi, HIGA, tuhod=(6, 22), ulo=taas_ulo)), saan, taas


def duyan(e, phi, saan, k):
    """The hammock round him: the cloth gives way under his head."""
    C, _, h, _ = k.ulo(); C = saan(C, True); G.duyan(e, phi, lubog=((*C[:, :2].mean(0), C[:, 2].min() - h[1] - .035, h[0] * 1.05),))


def hilik(e, a, k):
    """Snores like a grown man: the chest rises, the mouth opens on the way in and flutters on the way out."""
    t = e.t; on = mj((t - a) / .3); ph = ((t - a) / 1.25) % 1.0; ins = np.sin(np.clip(ph / .5, 0, 1) * math.pi) ** 2; out = np.sin(np.clip((ph - .5) / .5, 0, 1) * math.pi); k.add("jawOpen", on * (.12 + .50 * ins)); k.add("mouthFunnel", on * out * (.55 + .25 * np.sin(t * 60))); k.add("cheekPuff", on * out * .5); k.turn("spine02", x=-5 * ins * on, add=True); k.turn("spine03", x=-3 * ins * on, add=True); return ins * on


@kuha("bakuran")
def s08(e):
    """The second time, in the hammock. A shadow grows on his belly."""
    so, _ = langit(e, "tanghali", ulap=True); e.kasama("buboy", "nanay"); araw_sa_tao(e, so, "buboy"); t, t0 = e.t, e.t0; phi = 5.0 * np.sin((t - t0) * 2.05 + .6); pose, saan, taas = sa_duyan(e, phi, 38); tulog = e.w(5) - .22; dinig = e.w(3) + .10
    unan = dict(hand=(-.75, -.45, .35), palm=(-.1, .8, .3), elbow=(.95, .1, .25), f="flat")
    k = e.tao("buboy", pose, look=[(t0, W(4.75, -5.6, 2.2)), (dinig, W(3.4, -1.6, 4.2)), (tulog - .05, W(4.7, -5.8, 1.9))], head=.55, tilt=0, limit=(60, 34), R=[(t0, H(.20, -.19, -.02), unan), (e.t1 + 9, H(.20, -.19, -.02), unan)], L=[(t0, H(.20, -.19, -.02), unan), (tulog, H(.20, -.19, -.02), unan), (tulog + .45, S(-.035, .125, -.235), dict(hand=(-.9, .1, -.2), palm=(0, -1, 0), elbow=(.9, .1, -.3), f="soft", d=.45))],
              face=[(t0, dict(M["pilyo"], lids=.25)), (dinig + .16, dict(M["gulat"], jaw=.35, funnel=.2), .15), (tulog - .30, dict(M["gulat"], jaw=.2), .2), (tulog, dict(lids=1, knit=.5, squint=.9, cheeks=.55, smile=.25), .12), (tulog + .5, dict(lids=1, brow=.25), .3)], after=lambda k: hilik(e, tulog + .15, k), quiet=((dinig, e.t1 + 1),)); duyan(e, phi, saan, k)
    n = A3(2.75, .30, 0); hd = tungo(n, (4.6, -3.0)); f, l = harap(hd); z = e.suot("nanay", "L"); taas_ = dinig - .05
    e.tao("nanay", lambda q: q.stand(n[0], n[1], hd, sway=.4, wide=.12, z=z), look=[(t0, W(4.6, -2.6, 4.0))], head=.7, talk=[(e.w(3) - .1, e.w(4, 1) + .1)], R=[(t0, S(.10, .02, -.33), dict(hand=(0, .1, -1), palm=(-1, 0, 0), elbow=(.8, -.4, 0), f="hold")), (taas_, S(.15, -.14, .32), dict(hand=(0, -.3, .95), palm=(-.2, .9, .2), elbow=(.8, -.2, .2), f="hold", d=.45))], L=[(t0, S(.08, .05, -.36), dict(hand=(0, .1, -1), palm=(-1, 0, 0), elbow=(.8, -.4, 0), f="relax")), (taas_ + .1, S(.10, .34, .10), dict(hand=(0, .9, .3), palm=(-.4, .1, -.9), elbow=(.8, -.1, -.3), f="open", d=.4))], lean=[(t0, 4, 0, 0), (taas_ + .1, -9, 5, -22, .45)], shift=[(t0, 0, 0, 0), (taas_ + .1, *(f * -.05), 0, .45)],
          face=[(t0, dict(wide=.7, brow=.5)), (e.w(3), dict(knit=.9, wide=.6, sneer=.6, upper=.6, jaw=.3), .2), (e.w(4, 1) + .3, dict(knit=.8, wide=.8, stretch=.5, inner=.3), .3)])
    s = gamit.tsinelas("Tsinelas", e.C, False, 1.12); e.k["nanay"].hold("R", s, HAWAK)
    so = D.objects["Araw"]; u = np.array(so.rotation_euler.to_matrix().col[2]); g = X.Geo(71); g.ball(0, 0, 0, 2, 2, 2.2, "buko", 3); b = g.done("Anino_niyog", e.C, sharp=None); b.visible_camera = False; a = tulog - .15; c = saan((4.6 - .015, HIGA + .17, taas(HIGA) + .24)); e.bakas(b, c + u * .75, K=np.maximum(.022 + .070 * np.clip((t - a) / (e.t1 - a), 0, 1) ** 1.6, .001)); e.nakikita(b, [(t0 - .1, False), (a, True)])
    e.ilaw("Mukha", (5.3, -5.6, 2.3), (4.6, -3.0, .95), 24, (1, .96, .90), .9, only=("buboy",), spec=.1, shadow=False)
    e.kamera([(t0, (5.62, -6.05, 1.56)), (e.t1, (5.00, -4.95, 1.52), 4.7)], [(t0, (4.42, -2.6, .98)), (e.t1, (4.50, -2.95, 1.00), 4.7)], 35, focus=(4.6, -3.1, 1.05), fstop=7.1, hand=.8); e.salita("2", 235, 330, 6.0, 210, "yellow", e.w(0) + .05, tilt=6, dikit=True)


HAWAK = np.eye(4); HAWAK[:3, :3] = rotm((0, 0, 1), 180) @ rotm((1, 0, 0), 90); HAWAK[:3, 3] = (0, .07, .01)                       # a slipper held by its heel, ready to throw
PATONG = dict(hand=(-.9, .1, -.2), palm=(0, -1, 0), elbow=(.9, .1, -.3), f="soft")                                                 # a hand on the belly


@kuha("bakuran")
def s09(e):
    """The slipper passes over his nose, so slowly that one can read its sole."""
    so, _ = langit(e, "tanghali", ulap=KANLURAN); bundok_kanluran(e); e.kasama("buboy"); araw_sa_tao(e, so, "buboy"); t, t0 = e.t, e.t0; phi = 1.3 * np.sin((t - t0) * 1.4 + .6); pose, saan, taas = sa_duyan(e, phi, 14); tok = e.w(5, 1) + .24; kib = e.w(7) + .28; k0 = kilos.Kilos("buboy", e.f0, e.f1); pose(k0); C0 = np.broadcast_to(k0.ulo()[0], (e.N, 3)); m = C0.mean(0)
    unan = dict(hand=(-.75, -.45, .35), palm=(-.1, .8, .3), elbow=(.95, .1, .25), f="flat"); a, z = e.w(0) - .02, e.w(5) + .10; v = 2 * np.clip((t - a) / (z - a), -.3, 1.3) - 1; P = C0 + A3(0, -.04, .345) + (.50 * v + .50 * v ** 3)[:, None] * A3(0, -.70, 0) + (1 - v ** 2)[:, None] * A3(0, 0, .03)
    s = gamit.tsinelas("Tsinelas", e.C, False, 1.20); e.bakas(s, P, rotm((0, 1, 0), -62 + 13 * np.sin(v * 2)) @ rotm((0, 0, 1), 16 * v)); e.nakikita(s, [(t0 - .1, True), (z + .5, False)])
    mt = mj((t - e.w(2)) / .12) * (1 - mj((t - tok - .35) / .15)); sund = np.where((t < tok)[:, None], P[np.maximum(np.arange(e.N), np.searchsorted(t, t0 + .23))], A3(4.7, -5.4, 2.0))      # asleep: his head waits until the slipper is in the picture
    def higa(k): pose(k); k.nod = k.nod + np.stack([0 * t, 0 * t, 42 - 27 * mj((t - tok) / .4)], 1)                    # his face lies towards us: straight up one sees only his ear
    def mukha(k):
        gis = mj((t - kib) / .12) * (1 - mj((t - kib - .62) / .12)); k.add("eyeBlinkLeft", np.clip(1 - mt - gis, 0, 1)); k.add("eyeBlinkRight", np.clip(1 - gis, 0, 1)); hilik(e, kib + .80, k); k.add("browInnerUp", np.exp(-((v + .1) / .4) ** 2) * .4)
    kb = {f"clavicle.{s_}": [(t0, 0, 0, 0), (kib + .30, 0, -g * 15, 0, .18), (kib + .62, 0, 0, 0, .22)] for s_, g in (("L", 1), ("R", -1))}
    k = e.tao("buboy", higa, look=[(t0, W(sund)), (tok + .05, W(5.2, -3.4, 2.4)), (kib - .05, W(7.0, -3.35, 1.7), .75), (kib + .72, W(4.7, -4.4, 2.4))], head=.30, tilt=0, alive=.3, turn=kb, R=[(t0, H(.20, -.19, -.02), unan)], L=[(t0, S(-.035, .125, -.235), PATONG)], face=[(t0, dict(smile=.15)), (tok + .02, dict(brow=.6, wide=.4, funnel=.3), .12), (kib + .1, dict(M["pilyo"], smile=.5, brow=.7), .2), (kib + .85, dict(brow=.2), .2)], after=mukha, quiet=((0, 999),), lid=0.0); duyan(e, phi, saan, k)
    n = G.niyog_bunga(e.C); r0, x0, x1 = tok + .10, A3(2.5, -2.75, .15), A3(.1, -4.5, .15); rq = np.clip((t - r0) / 1.8, 0, 1); d = (x1 - x0); roll = np.degrees(np.linalg.norm(d) * rq / .15); hop = np.abs(np.sin(rq * 13)) * np.exp(-rq * 5) * .30; e.bakas(n, x0 + d * rq[:, None] + A3(0, 0, 1) * hop[:, None], rotm(np.cross((0, 0, 1), unit(d)), roll) @ rotm((1, 0, 0), 70.0)); e.nakikita(n, [(t0 - .1, False), (r0, True)]); e.alikabok([(2.5, -2.75, .0, r0, .6)])
    e.ilaw("Mukha", (6.6, -4.0, 2.2), (4.6, -3.0, 1.0), 30, (1, .96, .90), .9, only=("buboy",), spec=.1, shadow=False); c = A3(6.55, m[1] - .05, 1.10)
    e.kamera([(t0, c), (z + .1, c + A3(0, -.05, .0), z - t0), (e.w(6) + .10, (6.70, -3.45, 1.66), 1.05), (e.t1, (6.66, -3.42, 1.66), 1.0)], [(t0, m + A3(0, -.02, .07)), (z + .1, m + A3(0, -.04, .07), z - t0), (tok + .6, m + A3(0, -.22, .16), .6)], [(t0, 60.0), (tok, 60.0), (tok + .6, 42.0, .6)], focus=m + A3(.1, 0, .1), fstop=[(t0, 5.6), (tok, 5.6), (tok + .5, 9.0, .4)], hand=.7); e.salita("SABLAY!", 540, 290, 1.0, 172, "red", e.w(6), tilt=4, sa=e.w(6) + .12)


@kuha("bakuran")
def s22(e):
    """We fall with a coconut towards a snoring face, until the slipper comes in from the side."""
    so, _ = langit(e, "tanghali"); e.kasama("buboy"); araw_sa_tao(e, so, "buboy"); t, t0 = e.t, e.t0; phi = 1.3 * np.sin((t - t0) * 1.4 + .6); pose, saan, taas = sa_duyan(e, phi, 14); tok = e.w(5) + .04; unan = dict(hand=(-.75, -.45, .35), palm=(-.1, .8, .3), elbow=(.95, .1, .25), f="flat")
    def mukha(k): k.add("eyeBlinkLeft", 1.0); k.add("eyeBlinkRight", 1.0); hilik(e, t0 - 1.2, k)
    kb = {f"clavicle.{s_}": [(t0, 0, 0, 0), (tok + .34, 0, -g * 17, 0, .16), (tok + .66, 0, 0, 0, .22)] for s_, g in (("L", 1), ("R", -1))}
    k = e.tao("buboy", pose, look=[(t0, W(4.6, -4.0, 6.0))], head=.25, tilt=[0, 0][0], alive=.2, turn=kb, R=[(t0, H(.20, -.19, -.02), unan)], L=[(t0, S(-.035, .125, -.235), PATONG)], face=[(t0, dict(smile=.15)), (tok + .08, dict(brow=.9, inner=.5), .08), (tok + .55, dict(brow=.2, smile=.3), .25)], after=mukha, quiet=((0, 999),), lid=0.0); duyan(e, phi, saan, k)
    m = np.broadcast_to(k.ulo()[0], (e.N, 3)); i = int(np.argmin(np.abs(t - tok))); zE = m[i, 2] + .167 + .135 + .13; u = (t - t0 + .30) / (tok - t0 + .30); z = zE + 3.9 * (1 - np.clip(u, 0, 1) ** 2); a = np.maximum(t - tok, 0); C = np.stack([np.full(e.N, m[i, 0]) - 2.3 * a, np.full(e.N, m[i, 1] + .01) - 2.0 * a, z + 1.3 * a - 4.9 * a ** 2], 1)
    n = G.niyog_bunga(e.C); e.bakas(n, C, rotm((.4, 1, .2), 30 * (t - t0) + 620 * a) @ rotm((1, 0, 0), 38.0)); s = gamit.tsinelas("Tsinelas", e.C, False, 1.15); w = np.clip((t - tok + .30) / .30, 0, 1); Q0, Q1 = C[i] + A3(.45, 2.7, 1.1), C[i] + A3(.06, .20, .03); Q = Q0 + (Q1 - Q0) * w[:, None] + np.stack([1.5 * a, .8 * a, 1.9 * a - 4.9 * a ** 2], 1); e.bakas(s, Q, rotm((0, 0, 1), 10) @ rotm((1, 0, 0), 20.0) @ rotm((.12, .1, 1), 1150 * (np.minimum(t, tok) - tok) + 520 * a)); e.nakikita(s, [(t0 - .1, False), (tok - .30, True)])
    e.ilaw("Itaas", (4.3, -4.4, 3.6), m[i], 62, (1, .97, .90), 1.2, spec=.2, shadow=False)
    p = np.stack([m[:, 0] * 0 + m[i, 0] + .02, m[:, 0] * 0 + m[i, 1] - .46, np.maximum(z, zE) + .84 - .10 * mj(a / .8)], 1); e.kamera(p, np.stack([m[:, 0] * 0 + m[i, 0], m[:, 0] * 0 + m[i, 1] - .02, m[:, 0] * 0 + m[i, 2]], 1), 24, focus=m, fstop=16, hand=.5); e.salita("SAPUL!", 540, 330, .50, 170, "yellow", tok + .16, tilt=4)


# --- the score ----------------------------------------------------------------------------------------------------------------------------

@kuha("bakuran")
def s14(e):
    """The whole wall: zero against a hundred. Behind the children's backs she fetches her slipper."""
    langit(e, "hapon", ulap=True); e.kasama("buboy", "totoy", "nene", "nanay"); tala_kulay(e); t0 = e.t0; bukas = e.w(2) - .10; B_, T__, N_ = A3(5.50, 4.62, 0), A3(6.04, 4.74, 0), A3(4.92, 4.54, 0); kamay = B_ + A3(.255, -.03, 1.205); s = gamit.tsinelas("Tsinelas", e.C, False, 1.12); lap = A3(3.86, 5.26, .004); pulot = 46.12
    e.tao("buboy", lambda k: k.stand(*B_[:2], -4, sway=.5, wide=.075), look=[(t0, W(5.1, 1.9, 1.5))], head=.6, tilt=5, laughs=((45.2, 47.6),), L=[(t0, W(kamay), dict(hand=(.05, 0, 1), palm=(-.2, 1, 0), elbow=(1, -.2, 0), f="fist"))], R=[(t0, S(.15, .02, -.17), dict(hand=(-.75, .2, -.3), palm=(-.6, -.4, 0), elbow=(1, -.35, 0), f="fist"))], face=[(t0, dict(M["ngiti"], jaw=.25)), (45.0, dict(M["tawa"], jaw=.5))])
    e.tao("totoy", lambda k: k.stand(*T__[:2], -14, sway=.5, weight=-.4), look=[(t0, W(5.1, 1.9, 1.5)), (45.6, W(5.6, 4.6, 1.0)), (46.4, W(5.0, 1.9, 1.5))], head=.6, tilt=-5, R=[(t0, W(kamay + A3(.035, -.01, -.075)), dict(hand=(-.35, .15, .9), palm=(-.7, .2, .2), elbow=(.9, -.2, -.4), f="hold"))], L=[(t0, S(.13, .10, .22), dict(hand=(.2, .1, 1), palm=(0, 1, 0), elbow=(1, 0, 0), f="open")), (45.7, S(.12, .10, .24), dict(hand=(.1, .1, 1), palm=(0, 1, 0), elbow=(1, 0, 0), f="fist"))], face=[(t0, dict(M["sigaw"], smile=.9, inner=0, jaw=.7))], laughs=((45.6, 47.8),))
    ta = [45.10, 45.85, 46.55]; hg = [q for a in ta for q in ((a - .16, S(.06, .20, -.10), dict(hand=(-.1, .7, .5), palm=(0, .1, 1), elbow=(.8, -.3, -.4), f="soft", d=.26)), (a + .06, S(.13, .14, .27), dict(hand=(.1, .1, 1), palm=(0, .7, .6), elbow=(1, 0, 0), f="open", d=.18)))]
    e.tao("nene", lambda k: (k.stand(*N_[:2], 12, sway=.5), k.shift([(t0, 0, 0, 0)] + [q for a in ta for q in ((a - .10, 0, 0, -.02, .12), (a + .10, 0, 0, .05, .14), (a + .30, 0, 0, 0, .16))], hz=5)), look=[(t0, W(5.4, 4.6, 1.5)), (46.2, W(5.0, 1.9, 1.4))], head=.6, tilt=-6, R=[(t0, S(.06, .20, -.10))] + hg, L=[(t0, S(.06, .20, -.10))] + hg, face=[(t0, dict(M["tawa"], jaw=.45))], laughs=((44.9, 47.8),))
    for i, a in enumerate(ta): G.ulan_ng_dahon(e, 26, N_ + A3(0, -.10, 1.15), (.10, .06, .06), a, seed=21 + i, lapad=1.0, pataas=3.6, laki=(.55, .95))
    z = e.suot("nanay", "L"); f, l = harap(172); h = dict(hand=(0, .3, -.95), palm=(-.6, 0, .4), elbow=(.8, -.5, 0), f="hold")
    k = e.tao("nanay", lambda k: k.walk([(2.75, 4.86), (3.55, 5.02), (3.76, 5.00)], 44.55, 45.75, z=z, face=0), look=[(t0, W(*lap)), (pulot + .45, W(4.6, 4.5, .9)), (pulot + 1.0, W(4.4, 3.6, 1.7))], head=.6, lean=[(t0, 6, 0, 0), (pulot, 52, 0, 0, .42), (pulot + .52, 2, 0, 0, .45), (pulot + 1.1, -4, 0, 0, .5)], shift=[(t0, 0, 0, 0), (pulot, 0, -.03, -.17, .40), (pulot + .5, 0, 0, 0, .45)],
              R=[(t0, Z(0, 0, 0)), (pulot, W(lap + A3(-.02, -.05, .13)), dict(hand=(0, .5, -.9), palm=(-.3, -.8, -.3), elbow=(.9, -.3, 0), f="hold", d=.42)), (pulot + .60, S(.06, .16, -.30), dict(h, d=.45))], L=[(t0, Z(0, 0, 0)), (pulot + .75, S(-.10, .125, -.10), dict(hand=(-.85, .1, .45), palm=(0, -1, .1), elbow=(.8, -.1, -.6), f="flat", d=.45))], face=[(t0, dict(M["kaba"])), (pulot + .8, dict(inner=.9, lids=.55, funnel=.45, jaw=.12), .4), (pulot + 1.2, dict(inner=.6, smile=.35, lids=.3), .4)])
    R_, P_ = k.grip("R", HAWAK); w = mj((t0 * 0 + e.t - pulot + .02) / .06)[:, None]; dn = lap + 0 * P_; e.bakas(s, dn * (1 - w) + P_ * w, np.where((e.t < pulot)[:, None, None], np.broadcast_to(rotm((0, 0, 1), 35), (e.N, 3, 3)), R_))
    e.kamera([(t0, (4.37, 4.50, 1.12)), (bukas, (4.38, 4.46, 1.12), bukas - t0), (bukas + 1.05, (4.96, 1.66, 1.66), 1.10), (e.t1, (4.96, 1.58, 1.68), 1.2)], [(t0, (4.37, 6.0, 1.12)), (bukas, (4.37, 6.0, 1.12), .1), (bukas + 1.05, (4.98, 6.0, .92), 1.10)], [(t0, 35.0), (bukas, 35.0), (bukas + 1.05, 24.0, 1.1)], fstop=8, hand=.8)


@kuha("bakuran")
def s24(e):
    """One mark after the other lights up, faster and faster."""
    langit(e, "hapon"); e.kasama(); A = tala_kulay(e); D.objects.remove(A["tala"]); S_ = iskor.tala(); o = np.argsort(np.argsort([-np.mean([p[0] for p in s_]) + .22 * np.mean([p[1] for p in s_]) for s_ in S_])) + 1; b = iskor.guhit("Tisa_tala_b", S_, e.C, .015, 7, bilang=[int(x) for x in o]); u = np.clip((e.t - e.t0 - .06) / (e.t1 - e.t0 - .10), 0, 1); e.isulat(b, '["ilaw"]', 2 + 98 * u ** 1.9)
    e.kamera([(e.t0, (6.12, 4.86, .98)), (e.t1, (5.42, 4.82, 1.02), e.t1 - e.t0)], [(e.t0, (6.05, 6.0, .96)), (e.t1, (5.40, 6.0, .98), e.t1 - e.t0)], 25, fstop=8, hand=.6)


@kuha("bakuran")
def s24b(e):
    """A goose with its beak full."""
    langit(e, "umaga"); e.kasama("buboy"); t, t0 = e.t, e.t0; tama = t0 + .20; a = np.maximum(t - tama, 0); kick = np.exp(-a * 7) * (a > 0); x, y = .05, -1.0
    e.tao("buboy", lambda k: k.walk([(x + .22, y), (x - .45, y)], t0 - .3, t0 + 1.0, ease=(0, 0)), look=[(t0, W(x - 5, y, 1.7))], head=.5, tilt=np.sin(t * 9) * 5, face=[(t0, dict(pucker=.9, brow=.6, lids=.25))])
    q = np.clip((t - t0) / .16, 0, 1); hx = -.30 - .10 * q + .10 * mj(a / .08) - .03 * np.sin(a * 40) * kick; hz = .50 + .0 * q + .05 * mj(a / .10); g = G.gansa(e.C, e, (hx, hz)); g["lahat"].location = (x + .84, y, 0); e.isulat(g["ibaba"], "rotation_euler", np.radians(-34 + 18 * mj(a / .05)), 1); e.isulat(g["ulo"], "rotation_euler", np.radians(4 * np.sin(a * 45) * kick), 0)
    for w, sg in zip(g["pakpak"], (-1, 1)): e.isulat(w, "rotation_euler", np.radians(sg * -(10 + 26 * np.sin(t * 16))), 0)
    s = gamit.tsinelas("Tsinelas", e.C, False, 1.05); B_ = np.stack([x + .84 + hx - .125, y + 0 * hx, hz - .004], 1); u = np.clip((t - tama + .22) / .22, 0, 1); P = B_ + (1 - u)[:, None] * A3(.9, -2.0, 1.0); e.bakas(s, P, rotm((0, 1, 0), -24.0) @ rotm((1, 0, 0), 84.0) @ rotm((.1, .1, 1), 900 * (np.minimum(t, tama) - tama))); e.nakikita(s, [(t0 - .1, True)])
    e.kamera((x + .22, y - 2.05, .62), (x + .20, y, .58), 30, focus=(x + .3, y - .1, .55), fstop=9, hand=.6)


@kuha("bakuran")
def s24c(e):
    """A flower pot off the window sill."""
    langit(e, "umaga"); e.kasama("buboy"); t, t0 = e.t, e.t0; tama = t0 + .24; x, y = -3.74, 2.28; a = np.maximum(t - tama, 0)
    k = e.tao("buboy", lambda k: k.sit(x, y, .40, 6, spread=16, thigh=78, shin=74, lean=10), look=[(t0, W(x + .30, y - 1.0, .3))], head=.7, tilt=4, R=[(t0, S(-.02, .22, -.10), dict(hand=(-.6, .6, .3), palm=(-.2, -.5, .8), elbow=(.8, -.2, -.5), f="soft"))], L=[(t0, S(.04, .20, -.25), dict(hand=(-.2, .8, -.4), palm=(0, 0, -1), elbow=(.8, -.2, -.5), f="tuhod"))], face=[(t0, dict(M["ngiti"], smile=.8))]); g = X.Geo(81); g.cyl(x, y, .16, .385, .15, "tabla", 24, r1=.17, ch=.008); g.done("Bangkito", e.C, sharp=40)
    c = np.broadcast_to(k.ulo()[0], (e.N, 3)).mean(0); p = G.paso(e.C); u = np.clip((t - t0 + .10) / (tama - t0 + .10), 0, 1); Q0, Q1 = A3(x + .02, 2.80, 1.335), A3(x, c[1] + .04, c[2] + .30); P = Q0 + (Q1 - Q0) * np.stack([u, u ** .7, u ** 2], 1) + np.stack([2.6 * a, -.7 * a, 1.5 * a - 4.9 * a ** 2], 1); e.bakas(p, P, rotm((1, 0, 0), 62 * u) @ rotm((0, 1, 0), 520 * a))
    s = gamit.tsinelas("Tsinelas", e.C, False, 1.15); v = np.clip((t - tama + .24) / .24, 0, 1); K0, K1 = Q1 + A3(-1.7, -1.5, .25), Q1 + A3(-.15, -.04, .07); e.bakas(s, K0 + (K1 - K0) * v[:, None] + np.stack([-.5 * a, -.6 * a, 2.0 * a - 4.9 * a ** 2], 1), rotm((0, 0, 1), 120) @ rotm((1, 0, 0), 20.0) @ rotm((.12, .1, 1), 1150 * (np.minimum(t, tama) - tama) + 500 * a)); e.nakikita(s, [(t0 - .1, True)]); e.alikabok([(Q1[0] + .02, Q1[1], Q1[2] + .05, tama, .20)], kulay="#7A5236", haba=.5)
    e.kamera((x + .40, .12, 1.14), (x + .02, 2.3, 1.06), 30, focus=(x, 2.1, 1.0), fstop=9, hand=.6)


@kuha("bakuran")
def s24d(e):
    """A bicycle without brakes."""
    langit(e, "umaga"); e.kasama("buboy"); t, t0 = e.t, e.t0; tama = t0 + .26; a = np.maximum(t - tama, 0); B_ = G.bisikleta(e.C); k_ = B_["kuwadro"]; y = np.where(t < tama, -.95 + 4.6 * (tama - t), -.95 - .10 * mj(a / .12)); an = 24 * np.sin(np.clip(a / .42, 0, 1) * math.pi) ** .8; hd = 24.0; f, l = harap(hd); O = A3(.10, 0, 0) - f * 0 + (-(y + .95))[:, None] * f; px = .215
    piv = O + f * .36 + A3(0, 0, px); R = rotm((0, 0, 1), hd) @ rotm((1, 0, 0), an); P = piv + mv(np.broadcast_to(R, (e.N, 3, 3)), A3(0, .36, -px)); e.bakas(k_, P, np.broadcast_to(R, (e.N, 3, 3)))
    for w in (B_["harap"], B_["likod"]): e.isulat(w, "rotation_euler", np.where(t < tama, (t - tama) * 4.6 / .215, 0) + (0 if w is B_["harap"] else a * 9 * np.exp(-a * 3)), 0)
    def pose(k):
        k.sit(0, 0, .545, 0, spread=30, thigh=62, shin=16, lean=6); hip = (k.at("upperleg01.L") + k.at("upperleg01.R")) / 2; loc = A3(0, .13, .545 + .06) - hip; k.T = np.asarray(k.T, float) + loc; k.turn("root", x=0); Rk = np.broadcast_to(R, (e.N, 3, 3)); T0 = np.broadcast_to(k.T, (e.N, 3)); k.hd = 0
        k.T = P + mv(Rk, T0); k.turn("root", x=an, add=True); k.hd = hd; k._c = {}; hip = (np.broadcast_to(k.at("upperleg01.L"), (e.N, 3)) + np.broadcast_to(k.at("upperleg01.R"), (e.N, 3))) / 2; k.T = np.broadcast_to(k.T, (e.N, 3)) + P + mv(Rk, A3(0, .13, .605)) - hip; k._c = {}; k.leg_done = True
    gr = lambda s_: P + mv(np.broadcast_to(R, (e.N, 3, 3)), A3(s_ * .19, -.205, .70))  # noqa: E731
    e.tao("buboy", pose, look=[(t0, W(1.2, -5, .5))], head=.6, R=[(t0, W(gr(-1)), dict(hand=(-.1, .9, .1), palm=(0, .1, -1), elbow=(.9, -.3, 0), f="hold"))], L=[(t0, W(gr(1)), dict(hand=(-.1, .9, .1), palm=(0, .1, -1), elbow=(.9, -.3, 0), f="hold"))], face=[(t0, dict(M["sigaw"], stretch=.6)), (tama + .10, dict(M["gulat"], jaw=.35), .10)], quiet=((0, 999),), shz=4)
    w = O + f * .36; s = gamit.tsinelas("Tsinelas", e.C, False, 1.15); u = np.clip((t - tama + .22) / .22, 0, 1); K1 = w[int(np.argmin(np.abs(t - tama)))] + f * .245 + A3(0, 0, .085); K0 = K1 + A3(1.6, -1.6, .9); e.bakas(s, K0 + (K1 - K0) * u[:, None], rotm((0, 0, 1), hd + 90) @ rotm((0, 1, 0), 40.0) @ rotm((.1, .1, 1), 1000 * (np.minimum(t, tama) - tama))); e.nakikita(s, [(t0 - .1, True)]); q = w[int(np.argmin(np.abs(t - tama)))]; e.alikabok([(q[0], q[1], 0, tama, .34), (q[0] + .1, q[1] + .1, 0, tama + .05, .28)], haba=.6)
    e.kamera((1.16, -2.55, .60), (.18, -.10, .70), 27, focus=(.2, -.3, .7), fstop=9, hand=.8)


@kuha("bakuran")
def s24e(e):
    """The light leaves his column and pours into hers."""
    langit(e, "hapon"); e.kasama(); A = tala_kulay(e); t, t0 = e.t, e.t0; D.objects.remove(A["tala"]); S_ = iskor.tala(); n = len(S_); o = np.argsort(np.argsort([np.mean([p[0] for p in s_]) for s_ in S_])); ta = t0 + .06 + .46 * (o / n) ** .8; b = iskor.guhit("Tisa_tala_b", S_, e.C, .015, 7, bilang=[int(n - x) for x in o]); e.isulat(b, '["ilaw"]', n - (ta[None] < t[:, None]).sum(1)); pop = e.w(3) - .04
    r = np.random.default_rng(5); B0, F0, _ = X.s_box(.017, .010, .17, .004, 1); V_ = np.empty((e.N, n, len(B0), 3)); c = np.array([[np.mean([p[0] for p in s_]), iskor.Y - .012, np.mean([p[1] for p in s_])] for s_ in S_]); en = np.stack([iskor.SERO[0] + r.uniform(-.30, .30, n), np.full(n, 5.86), iskor.SERO[1] + r.uniform(-.13, .13, n)], 1); sp = r.uniform(-260, 260, n); mid = np.stack([r.uniform(-.2, .2, n), r.uniform(-.75, -.30, n), r.uniform(.15, .65, n)], 1)
    for i in range(n):
        u = np.clip((t - ta[i]) / .44, 0, 1); w = u * u * (3 - 2 * u); p = c[i] + (en[i] - c[i]) * w[:, None] + mid[i] * (4 * w * (1 - w))[:, None]; k = np.where(t < ta[i], 0, np.where(u >= 1, 0, 1 - .45 * w)); V_[:, i] = p[:, None] + np.einsum("nij,vj->nvi", rotm((0, 1, .2), sp[i] * w), B0) * k[:, None, None]
    X.shader("guhit_ilaw", "#FFC414", lambda g: g.out("#FFC414", .4, emit="#FFB400", glow=1.6)); g = X.Geo(82); g.add((V_[0].reshape(-1, 3), [tuple(v + i * len(B0) for v in f) for i in range(n) for f in F0], [np.zeros((len(f), 2)) for i in range(n) for f in F0]), "guhit_ilaw"); q = g.done("Mga_guhit", e.C, sharp=None); e.hugis(q, V_.reshape(e.N, -1, 3)); q.visible_shadow = False; e.nakikita(A["sero"], [(t0 - .1, True), (pop - .02, False)])
    e.sulat("100", .50, "yellow", (iskor.SERO[0] + .02, 5.90, iskor.SERO[1] - .01), (math.radians(90), 0, 0), pop, extrude=.035, glow=.7); e.kamera([(t0, (5.28, 3.36, 1.16)), (pop, (4.96, 3.44, 1.14), pop - t0), (e.t1, (4.62, 4.10, 1.10), 1.2)], [(t0, (5.22, 6.0, 1.0)), (pop, (4.92, 6.0, 1.02), pop - t0), (e.t1, (4.52, 6.0, 1.06), 1.2)], 24, fstop=8, hand=.7)


# --- the doorstep -------------------------------------------------------------------------------------------------------------------------

@kuha("bakuran")
def s15(e):
    """Years on the doorstep: the light runs round it, the shoes grow, the red slippers wear thin."""
    so, _ = langit(e, "umaga"); e.kasama("buboy"); t, t0 = e.t, e.t0; z = .08; x, y = -1.20, 1.06; lipat = [t0 + .82, e.w(2) + .10, e.w(4) + .22]; T1 = e.t1 - t0; araw = (t - t0) / T1 * 2.5 + .10                      # days: noon at every half
    e.tao("buboy", lambda k: k.stand(x, y + .02, 0, sway=.3, wide=.058, z=z), look=[(t0, W(x, -4, .8))]); d = np.maximum(t - lipat[0] + .10, 0); k = e.k["buboy"]; k.D = k.D
    for o in D.collections["Tao_buboy"].objects:
        if o.type != "ARMATURE": e.nakikita(o, [(t0 - .1, True), (lipat[0], False)])
    for i, u in enumerate(("iskwela", "bola", "lalaki")):
        o = G.sapatos(e.C, u, x, y, z, 0, (.105, .130, .135)[i], seed=11 + i); a, b = lipat[i], lipat[i + 1] if i < 2 else 1e9; e.nakikita(o, [(t0 - .1, False), (a, True)] + ([(b, False)] if b < 1e8 else [])); e.bakas(o, A3(x, y, z) + A3(0, 0, 1) * (.055 * np.exp(-np.maximum(t - a, 0) * 26) * np.cos(np.maximum(t - a, 0) * 30))[:, None], K=1 + .10 * np.exp(-np.maximum(t - a, 0) * 14))
    pal = ("#E0242B", "#D43A38", "#C5504A", "#B8665C")
    for i in range(4):                                                          # the same pair, older each time
        a, b = ([t0 - .1] + lipat)[i], (lipat + [1e9])[i]
        for kal, dx, hd in ((True, .070, -5), (False, -.070, 6)):
            o = gamit.tsinelas(f"Luma_{i}_{kal}", e.C, kal, 1.10, kulay=pal[i], luma=(0, .3, .45, 1)[i]); o.location = (-1.68 + dx, y - .01, z); o.rotation_euler = (0, 0, math.radians(hd)); e.nakikita(o, [(t0 - .1, i == 0)] + ([(a, True)] if i else []) + ([(b, False)] if b < 1e8 else []))
    ph = araw % 1.0; el = np.sin((ph - .0) * 2 * math.pi - math.pi / 2 + math.pi / 2 * 0); el = 62 * np.sin(np.clip((ph - .08) / .60, 0, 1) * math.pi); az = np.interp(ph, [0, .08, .68, 1], [-160, -160, -20, -20]); gabi = 1 - mj((ph - .04) / .10) * (1 - mj((ph - .60) / .10)); q = np.radians(az), np.radians(np.maximum(el, 4)); U = np.stack([np.cos(q[0]) * np.cos(q[1]), np.sin(q[0]) * np.cos(q[1]), np.sin(q[1])], 1)
    zz = U; xx = unit(np.cross(A3(0, 0, 1), zz)); e.bakas(so, R=np.stack([xx, np.cross(zz, xx), zz], -1)); e.isulat(so.data, "energy", 4.2 * (1 - gabi)); lo = np.clip(1 - el / 34, 0, 1) * (1 - gabi)
    for i, (a, b) in enumerate(((1, 1), (.93, .62), (.80, .34))): e.isulat(so.data, "color", a + (b - a) * lo, i)
    for n in e.sc.world.node_tree.nodes:
        if n.type == "BACKGROUND": n.inputs[1].default_value = 1.0; e.isulat(e.sc.world.node_tree, f'nodes["{n.name}"].inputs[1].default_value', .95 * (1 - gabi) + .16 * gabi)
    b_ = e.ilaw("Bombilya", (-1.45, 1.75, 1.95), (-1.45, 1.0, .1), 1, (1, .74, .42), .10, kind="POINT", spec=.6); e.isulat(b_.data, "energy", 26 * gabi); e.kamera((-1.44, -.62, .40), (-1.45, 1.10, .255), 38.5, focus=(-1.43, .98, .12), fstop=5.6, hand=.25)


# --- her shout, all of it -----------------------------------------------------------------------------------------------------------------

@kuha("bakuran")
def s27(e):
    """Shot 6 again, and then what it did not show."""
    langit(e, ulap=KANLURAN); bundok_kanluran(e); e.kasama("nanay"); so = e.t0 + .34; k, f, l = sigaw(e, so, e.t0 + .16, tuloy=True); x, y, _ = NAN; m = e.mata("nanay").mean(0); p0, p1 = A3(x, y, 0) + f * 3.1 - l * .55 + A3(0, 0, 1.02), m + f * .93 - l * .20 + A3(0, 0, -.05); a, b = e.w(3, 1) - .10, e.w(4) + .22; p2 = A3(x, y, 0) + f * 2.45 - l * 1.55 + A3(0, 0, .82)
    e.kamera([(e.t0, p0), (e.t0 + .16, p0, .1), (e.t0 + .95, p1, .80), (a, p1 + f * -.05, a - e.t0 - .95), (b, p2, b - a), (e.t1, p2 + f * .10, 1.2)], [(e.t0, (x, y, .88)), (e.t0 + .16, (x, y, .88), .1), (e.t0 + .95, m + f * .1 + A3(0, 0, -.05), .80), (b, (x, y, .78), b - a)], [(e.t0, 34.0), (a, 34.0), (b, 31.0, b - a)], focus=[(e.t0, (x, y, 1.2)), (e.t0 + .9, m + f * .14, .8), (b, (x + .05, y, .9), b - a)], fstop=5.6, hand=1.0)


@kuha("bakuran")
def s28(e):
    """He runs out of the picture laughing. The camera stays with her."""
    langit(e, "dapit", ulap=True); e.kasama("buboy", "nanay"); t, t0 = e.t, e.t0; x, y, hd = .10, .10, 4; f, l = harap(hd); luhod = e.w(2, 1) + .10; punas = luhod + 1.15
    b = e.tao("buboy", lambda k: k.takbo([(-.10, -1.3), (-.62, -6.6)], t0 - .1, t0 + 1.55, step=.62), look=[(t0, W(-.6, -7, 1.0))], head=.5, tilt=np.sin(t * 7) * 5, face=[(t0, dict(M["tawa"], jaw=.8))], laughs=((t0 - .6, t0 + 2),)); del b
    s_ = mj((t - luhod) / .34); z = e.suot("nanay", "L"); hing = np.sin((t - luhod - .2) * 5.2) * mj((t - luhod - .1) / .3)
    def pose(k): k.luhod(x, y, hd, s_, phi=14 + 38 * mj((t - luhod - .34) / .5), wide=.085)
    hita = dict(hand=(-.25, .85, -.5), palm=(-.1, -.3, -.95), elbow=(.9, -.4, 0), f="tuhod"); mt = lambda dz=0: H(.050, .150, -.045 + dz)  # noqa: E731
    pun = dict(hand=(-.85, .10, .45), palm=(-.1, -.95, .1), elbow=(.9, .2, -.5), f="soft")
    k = e.tao("nanay", pose, look=[(t0, W(-.5, -5, .8)), (luhod + .15, W(.05, -1.6, .15)), (punas - .2, W(.05, -1.7, .3)), (punas + .95, W(-.7, -6, .7))], head=.65, lean=[(t0, 12, 0, 0), (luhod + .30, 27, 0, 0, .4), (punas, 14, 0, 0, .6), (punas + .9, 5, 0, 0, .6)],
              R=[(t0, S(.02, .24, -.34), hita), (luhod + .30, S(-.01, .24, -.34), dict(hita, d=.35)), (punas, mt(), dict(pun, d=.55)), (punas + .30, mt(.012), dict(pun, d=.2)), (punas + .60, mt(-.010), dict(pun, d=.2)), (punas + 1.05, S(-.04, .19, -.26), dict(hita, d=.4))], L=[(t0, S(.02, .24, -.34), hita), (luhod + .30, S(-.01, .24, -.34), dict(hita, d=.35)), (punas, mt(), dict(pun, d=.55)), (punas + .30, mt(.012), dict(pun, d=.2)), (punas + .60, mt(-.010), dict(pun, d=.2)), (punas + 1.05, S(-.04, .19, -.26), dict(hita, d=.4))],
              face=[(t0, dict(M["kaba"], jaw=.2)), (luhod + .25, dict(inner=1, lids=.75, jaw=.42, funnel=.45), .3), (punas, dict(inner=1, lids=1, frown=.5, press=.3, luha=1), .4), (punas + 1.05, dict(inner=.8, smile=.55, lids=.18, luha=1, patakLeft=.4), .4)], after=lambda k: k.turn("spine02", x=3.2 * hing, add=True), quiet=((luhod, e.t1),))
    a, c = (np.broadcast_to(k.grip(q)[1], (e.N, 3)) for q in "RL"); on = mj((t - punas + .45) / .35) * (1 - mj((t - punas - .75) / .40)); lap = (np.broadcast_to(k.at("lowerleg01.L"), (e.N, 3)) + np.broadcast_to(k.at("lowerleg01.R"), (e.N, 3))) / 2 + f * .05 + A3(0, 0, .06); nu, nv = 15, 13; U, V_ = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij"); A_ = np.empty((e.N, nu * nv, 3))
    for n in range(e.N):                                                        # the hem of her dress, lifted to her eyes
        up = a[n] + (c[n] - a[n]) * (U[..., None] * 1.3 - .15) + f * .012 + A3(0, 0, .035); dn = lap[n] + l * ((U - .5) * .34)[..., None] * 1.0; w = V_[..., None]; P = up * (1 - w) + dn * w + f * (.10 * np.sin(V_ * math.pi) + .012 * np.sin(U * 22) * V_)[..., None]; A_[n] = P.reshape(-1, 3)
    mt_ = next(m for m in D.objects["nanay.patpat"].data.materials if "bulaklak" in m.name); g = X.Geo(91); g.add(X.s_grid(A_[0].reshape(nu, nv, 3), np.stack([U * .34, V_ * .42], -1)), "labada_puti"); o = g.done("Laylayan", e.C, sharp=None); o.data.materials[0] = mt_; m = o.modifiers.new("kapal", "SOLIDIFY"); m.thickness = .006; e.hugis(o, A_); e.nakikita(o, [(t0 - .1, False), (punas - .38, True), (punas + 1.02, False)]); del on
    e.kamera([(t0, (-.12, -4.35, .92)), (luhod, (-.12, -4.35, .92), .1), (e.t1, (.0, -3.25, .74), e.t1 - luhod)], [(t0, (-.05, 0, .84)), (luhod, (-.05, 0, .84), .1), (e.t1, (.08, .05, .62), e.t1 - luhod)], 38, focus=(x, y - .1, .7), fstop=6.3, hand=.8); e.ilaw("Mukha", (1.0, -3.4, 1.6), (x, y, .9), 26, (1, .88, .72), 1.2, only=("nanay",), spec=.1, shadow=False)


# --- today --------------------------------------------------------------------------------------------------------------------------------

@kuha("bakuran")
def s33(e):
    """No snake."""
    langit(e, "bago", gain=(1.16, 1.11, 1.04)); e.kasama(); G.sangang_mataas(e.C); e.ilaw("Lilim", (1.6, -.6, 2.4), (2.6, 3.4, 1.8), 70, (.80, .88, 1), 2.4, spec=.1, shadow=False); me = [o.data for o in D.collections["Mga_dahon"].objects][0]; o = D.objects.new("Isang_dahon", me); e.C.objects.link(o); t = e.t - e.t0; e.bakas(o, np.stack([2.42 + .16 * np.sin(t * 3.1), 2.9 + .06 * np.cos(t * 2.4), 2.62 - .62 * t], 1), rotm((.3, 1, .2), 60 * np.sin(t * 3.1 + 1.2)) @ rotm((0, 0, 1), 90 * t), np.full(e.N, 1.25)); e.kamera([(e.t0, (3.10, .80, 1.42)), (e.t1, (3.04, 1.04, 1.45), 1.5)], (2.56, 3.32, 1.74), 36, focus=(2.6, 3.3, 1.7), fstop=6.3, hand=.5)


@kuha("bakuran")
def s33b(e):
    """No coconut."""
    langit(e, "bago", gain=(1.10, 1.06, 1.0)); e.kasama(); G.duyan(e, 1.2 * np.sin((e.t - e.t0) * 1.6)); e.ilaw("Lilim", (6.6, -5.6, 3.0), (4.6, -3.3, 1.2), 90, (.80, .88, 1), 2.6, spec=.1, shadow=False); e.kamera([(e.t0, (5.70, -6.60, 1.30)), (e.t1, (5.62, -6.30, 1.31), 1.3)], (4.56, -3.0, 1.52), 33, focus=(4.6, -3.3, 1.2), fstop=8, hand=.5)


KUPAS = .52                                                                     # how far the years have washed the chalk out


def panulat(t, S_, T_):
    """A hand that writes strokes S_ (lists of (x, z)) in the times T_ (from, to). Returns how much is written (for hanggang), where the chalk is
    (N, 2), and how far it is off the wall (0..1)."""
    L_ = [float(np.linalg.norm(np.diff(np.array(q), axis=0), axis=1).sum()) for q in S_]; h = np.zeros(len(t)); P = np.tile(np.array(S_[0][0], float), (len(t), 1)); up = np.ones(len(t))
    for j, (q, (a, b)) in enumerate(zip(S_, T_)):
        q = np.array(q, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); u = mj((t - a) / (b - a)); h += u * L_[j] / sum(L_); at = np.stack([np.interp(u * d[-1], d, q[:, i]) for i in (0, 1)], 1); P = np.where((t >= a)[:, None], at, P); up = np.where(t >= a, 0.0, up)
        if j + 1 < len(S_): n = np.array(S_[j + 1][0], float); c = T_[j + 1][0]; w = mj((t - b) / (c - b)); P = np.where((t >= b)[:, None], q[-1] + (n - q[-1]) * w[:, None], P); up = np.where((t > b) & (t < c), np.sin(np.clip((t - b) / (c - b), 0, 1) * math.pi), up)
        else: up = np.where(t > b, mj((t - b) / .25), up)
    return h * 1.0 + .014 * (h > 0), P, up


SANDAAN = dict(x=4.15, z=.92, h=.33)


def numero(isa=False):
    """The strokes of the new score: 100, or 101 when its last zero has become a one."""
    q, _ = iskor.salita("100", SANDAAN["x"], SANDAAN["z"], SANDAAN["h"], .92, seed=12); return q[:2] + iskor.salita("1", np.array(q[2]).mean(0)[0] - .15, SANDAAN["z"], SANDAAN["h"], seed=5)[0] if isa else q


def lumang_iskor(e, sero=True):
    A = iskor.iskor(e.C, kupas=KUPAS, sero=sero); A["laro"] = iskor.laro(e.C, KUPAS); return A


SULAT = dict(hand=(-.25, .75, .55), palm=(-.55, .45, -.60), elbow=(.75, -.35, -.55))                                               # the hand that holds the chalk to the wall


TISA = np.eye(4); TISA[:3, :3] = rotm((1, 0, 0), 205); TISA[:3, 3] = (-.043, .066, .043)                                         # the stick of chalk between finger and thumb (left hand)


def susulat(k, s, keys, tip, kailan):
    """The hand goes so that the end of the chalk is at tip (N, 3). keys(d): the keys of hand(), with d = from the end of the chalk back to the
    wrist; kailan: the frames in which it writes."""
    D0 = {b: np.array(v) for b, v in k.D.items()}; d = np.tile(SAWRIST, (len(k.t), 1))
    for i in range(3):
        k.D = {b: v.copy() for b, v in D0.items()}; k._c = {}; k.hand(s, keys(d), hz=11, life=0); P = np.broadcast_to(k.grip(s, TISA)[1], (len(k.t), 3)); er = P - tip; d = d - er[kailan].mean(0)
    print("TISA", k.name if hasattr(k, "name") else "", "off by mm", np.round(np.linalg.norm(er[kailan], axis=1).max() * 1000, 1))


SAWRIST = A3(-.02, -.105, -.045)                                                # from the writing end of the chalk back to the wrist, a first guess


@kuha("bakuran")
def s35(e):
    """The zero goes, a hundred comes."""
    langit(e, "sikat", az=-62); e.kasama("buboy_laki"); t, t0 = e.t, e.t0; A = lumang_iskor(e); S_ = numero(); wip = (t0 + .06, t0 + .74); T_ = [(t0 + .96, t0 + 1.16), (t0 + 1.30, t0 + 1.68), (t0 + 1.82, t0 + 2.20)]; h, P, up = panulat(t, S_, T_); b = iskor.guhit("Tisa_bago", S_, e.C, .024, 12); e.isulat(b, '["hanggang"]', h); u = mj((t - wip[0]) / (wip[1] - wip[0])); e.isulat(A["sero"], '["hanggang"]', 1.02 * (1 - u)); an = math.radians(96) + (1 - u) * 2 * math.pi * 1.04
    zx, zz = iskor.SERO; Wp = np.stack([zx + .130 * np.cos(an) + .02, np.full(e.N, 5.915), zz + .195 * np.sin(an) - .06], 1); tip = np.stack([P[:, 0], 5.985 - .05 * up, P[:, 1]], 1); sus = (t > T_[0][0] + .06) & (t < T_[-1][1]); x = 4.76 - .08 * mj((t - wip[1] + .1) / .3) + .13 * mj((t - T_[0][1] - .02) / .3) + .13 * mj((t - T_[1][1] + .04) / .3) + .06 * mj((t - T_[2][1]) / .4)
    def sulat(k): susulat(k, "L", lambda d: [(t0 - 1, W(Wp), dict(hand=(-.10, .45, .85), palm=(-.1, .95, -.1), elbow=(.8, -.3, -.5), f="flat")), (T_[0][0] - .02, W(tip + d), dict(SULAT, f="pinch", d=.24)), (T_[2][1] + .42, S(.10, .22, -.24), dict(hand=(-.1, .7, .3), palm=(-.7, .2, -.5), elbow=(.8, -.3, -.6), f="pinch", d=.42))], tip, sus)
    k = e.tao("buboy_laki", lambda k: k.stand(x, 5.67, 206, sway=.2, wide=.10), look=[(t0, W(Wp)), (t0 + .84, W(tip)), (T_[2][1] + .2, W(4.45, 6, 1.08), .3)], head=.75, R=[(t0, S(.08, .02, -.42), dict(hand=(0, .1, -1), palm=(-1, 0, 0), elbow=(.8, -.5, 0), f="relax"))], lean=[(t0, 6, 0, 0), (T_[2][1] + .4, -3, 0, 0, .4)], shz=4, face=[(t0, dict(press=.5, inner=.35)), (t0 + 1.0, dict(smile=.35, inner=.4, squint=.25), .4), (T_[2][1] + .3, dict(smile=.7, inner=.45), .3)], after=sulat); o = G.tisa(e.C); k.hold("L", o, TISA); e.nakikita(o, [(t0 - .1, False), (T_[0][0] - .12, True)])
    e.kamera([(t0, (3.60, 4.72, 1.16)), (wip[1], (3.60, 4.72, 1.16), .1), (T_[2][1] + .2, (3.44, 4.50, 1.22), 1.5), (e.t1, (3.42, 4.48, 1.22), .4)], [(t0, (4.54, 5.86, 1.06)), (wip[1], (4.54, 5.86, 1.06), .1), (T_[2][1] + .2, (4.58, 5.88, 1.08), 1.5)], 29, focus=(4.5, 5.9, 1.05), fstop=8, hand=.7); e.ilaw("Mukha", (3.3, 4.5, 2.1), (4.7, 5.6, 1.45), 16, (1, .90, .76), .8, only=("buboy_laki",), spec=.1, shadow=False)


@kuha("bakuran")
def s35b(e):
    """He looks at her, and makes it a hundred and one."""
    langit(e, "sikat", az=-62); e.kasama("buboy_laki", "nanay_tanda"); t, t0 = e.t, e.t0; lumang_iskor(e, sero=False); S_ = numero(); iskor.guhit("Tisa_bago", S_[:2], e.C, .024, 12); hul = iskor.guhit("Tisa_huli", S_[2:], e.C, .024, 14); a = (e.w(5, 1) + .14, e.w(6, 1) + .02); u = mj((t - a[0]) / (a[1] - a[0])); e.isulat(hul, '["hanggang"]', 1.02 * (1 - u)); c = np.array(S_[2]).mean(0)
    s1 = numero(True)[2:]; T_ = [(e.w(7) - .02, e.w(7) + .30)]; h, P, up = panulat(t, s1, T_); b = iskor.guhit("Tisa_isa", s1, e.C, .027, 15); e.isulat(b, '["hanggang"]', h); an = 2 * math.pi * u * 1.3; Wp = np.stack([c[0] + .06 * np.cos(an) + .02, np.full(e.N, 5.915), c[1] + .10 * np.sin(an) - .06], 1); tip = np.stack([P[:, 0], 5.985 - .05 * up, P[:, 1]], 1); sus = (t > T_[0][0] + .03) & (t < T_[0][1]); lik = T_[0][1]
    pader_ = mj((t - a[0] + .34) / .34) * (1 - mj((t - lik - .02) / .36)); hd = 262 - 50 * pader_; x = 5.02 - .10 * pader_
    def sulat(k): susulat(k, "L", lambda d: [(t0 - 1, S(.10, .24, -.20), dict(hand=(-.1, .7, .4), palm=(-.7, .2, -.5), elbow=(.8, -.3, -.6), f="pinch")), (a[0] + .02, W(Wp), dict(hand=(-.10, .45, .85), palm=(-.1, .95, -.1), elbow=(.8, -.3, -.5), f="flat", d=.32)), (T_[0][0] + .02, W(tip + d), dict(SULAT, f="pinch", d=.16)), (lik + .46, S(.09, .20, -.26), dict(hand=(-.1, .7, .2), palm=(-.7, .2, -.5), elbow=(.8, -.3, -.6), f="pinch", d=.42))], tip, sus)
    n_ = (3.07, 4.71, 1.27); nay = W(*n_)
    k = e.tao("buboy_laki", lambda k: k.stand(x, 5.64, hd, sway=.4, wide=.10), look=[(t0 - .5, W(4.5, 6, 1.1)), (t0 + .10, nay, .5), (a[0] - .05, W(c[0], 6, c[1]), .42), (lik + .22, nay, .42)], limit=(74, 38), head=.8, R=[(t0, S(.08, .02, -.42), dict(hand=(0, .1, -1), palm=(-1, 0, 0), elbow=(.8, -.5, 0), f="relax"))], lean=[(t0, 0, 0, 0), (a[0], 5, 0, 0, .4), (lik + .3, -2, 0, 0, .5)], shz=4,
              face=[(t0, dict(inner=.55, smile=.2, mouthLeft=.2)), (t0 + .30, dict(M["pilyo"], smile=.6), .3), (a[0] + .1, dict(press=.4, squint=.3, smile=.25), .25), (lik + .25, dict(M["ngiti"], smile=1, jaw=.28, upper=.4, inner=.5, luha=.15), .3)], after=sulat); k.hold("L", G.tisa(e.C), TISA); tawa = np.exp(-np.maximum(t - lik - .2, 0) * .8) * (t > lik + .2)
    [setattr(n.inputs["Specular IOR Level"], "default_value", .10) for n in D.materials["EW_L_ulo_buboy_laki"].node_tree.nodes if n.type == "BSDF_PRINCIPLED"]         # or his eyes mirror the bright sky and turn grey
    kap = dict(hand=(-.8, .3, .1), palm=(-.1, -.8, -.3), elbow=(.9, -.1, -.4), f="soft"); e.tao("nanay_tanda", lambda k: k.stand(n_[0], n_[1], 118, sway=.5, wide=.08, z=e.suot("nanay_tanda", "LR", luma=1, kulay="#B8665C")), look=[(t0, W(4.9, 5.6, 1.45)), (a[0], W(4.7, 6, 1.1), .5), (lik + .3, W(4.9, 5.6, 1.45), .5)], head=.6, L=[(t0, S(-.02, .20, -.22), kap)], R=[(t0, S(-.02, .20, -.20), kap)], after=lambda k: k.turn("spine04", x=1.6 * np.abs(np.sin((t - lik) * 9)) * tawa, add=True), face=[(t0, M["ngiti"])])
    e.kamera([(t0, (2.72, 3.60, 1.38)), (e.t1, (2.80, 3.70, 1.37), 2.5)], [(t0, (4.54, 5.80, 1.13)), (e.t1, (4.56, 5.80, 1.14), 2.5)], 46, focus=(4.9, 5.6, 1.4), fstop=4.5, hand=.7); e.ilaw("Mukha", (3.5, 4.0, 2.2), (4.95, 5.6, 1.45), 26, (1, .90, .76), .8, only=("buboy_laki",), spec=.1, shadow=False)


@kuha("bakuran")
def s36(e):
    """The question, and the last look."""
    langit(e, "sikat", ulap=True); e.kasama("buboy_laki", "nanay_tanda"); t, t0, t1 = e.t, e.t0, e.t1; A = lumang_iskor(e, sero=False); del A; iskor.guhit("Tisa_bago", numero(True), e.C, .024, 12); kuha_ = t1 - 1.42; tingin_ = t1 - .72; x1, x2 = 5.02, 5.56
    e.tao("buboy_laki", lambda k: k.stand(x2, 5.62, -4, sway=.4, wide=.11, weight=.5), look=[(t0, W(5.2, 3.0, 1.32)), (e.w(4) - .1, W(x1, 5.4, 1.35), .5), (e.w(6) - .1, W(5.2, 3.0, 1.32)), (kuha_ + .35, W(x1 + .1, 5.2, 1.0), .5), (tingin_ + .1, W(x1 + .16, 5.30, 1.05), .7)], head=.6, tilt=-4, talk=[(t0, e.w(10, 1) + .1)], lean=[(t0, -7, -3, 0), (tingin_ + .25, -10, -9, 0, .3)], shift=[(t0, 0, .13, -.01)], R=[(t0, S(-.02, .20, -.20), dict(hand=(-.8, .3, .1), palm=(-.1, -.8, -.3), elbow=(.9, -.1, -.4), f="soft"))], L=[(t0, S(-.02, .22, -.17), dict(hand=(-.9, .2, 0), palm=(0, -.9, -.2), elbow=(.9, -.1, -.4), f="soft"))],
          face=[(t0, dict(M["ngiti"], squint=.3, smile=.7)), (e.w(10, 1) + .15, dict(M["ngiti"], smile=.9)), (kuha_ + .55, dict(smile=.5, brow=.4), .2), (tingin_ + .20, dict(M["gulat"], jaw=.30, stretch=.35, iris=-.42), .12)], quiet=((tingin_ - .1, t1 + 1),))
    z = e.suot("nanay_tanda", "LR", luma=1, kulay="#B8665C"); h0 = dict(hand=(-.75, .35, .1), palm=(-.1, -.8, -.4), elbow=(.9, -.1, -.4), f="soft"); hw = dict(hand=(.05, .75, .45), palm=(-.35, .2, .9), elbow=(.8, -.4, -.4), f="hold"); s = gamit.tsinelas("Tsinelas", e.C, False, 1.0, kulay="#B8665C", luma=1); tb = lambda i: tingin_ - .34 + .26 * i  # noqa: E731
    k = e.tao("nanay_tanda", lambda k: k.stand(x1, 5.64, 5, sway=.4, wide=.10, weight=-.4, z=z), look=[(t0, W(5.2, 3.0, 1.25)), (e.w(4) + .1, W(x2, 5.3, 1.5), .5), (e.w(8), W(5.2, 3.0, 1.25)), (kuha_, W(4.95, 4.9, .25), .8), (kuha_ + .55, W(4.80, 5.0, 1.0), .6), (tingin_, W(x2, 5.35, 1.47), .75)], head=.6, tilt=5, lean=[(t0, -7, 4, 0), (kuha_ + .25, 30, 0, 0, .34), (kuha_ + .62, -4, 3, 0, .34)], shift=[(t0, 0, .14, -.01), (kuha_ + .25, 0, .05, -.05, .3), (kuha_ + .62, 0, .14, -.01, .34)], shz=4,
              L=[(t0, S(-.03, .20, -.20), h0)], R=[(t0, S(-.03, .22, -.17), h0), (kuha_ + .26, S(.02, .30, -.40), dict(hand=(0, .4, -.9), palm=(-.8, .2, 0), elbow=(.8, -.4, 0), f="hold", d=.32)), (kuha_ + .64, S(.09, .26, -.13), dict(hw, d=.34)), (tb(1), S(.09, .26, -.17), dict(hw, d=.13)), (tb(1) + .15, S(.09, .26, -.09), dict(hw, d=.14)), (tb(2) + .06, S(.09, .26, -.15), dict(hw, d=.13)), (tb(2) + .22, S(.10, .25, -.08), dict(hw, d=.15))],
              face=[(t0, dict(M["ngiti"], smile=.8)), (kuha_ + .2, dict(press=.4, smile=.2), .2), (tingin_ + .05, dict(browOuterUpLeft=1, browInnerUp=.2, browDownRight=.75, mouthSmileLeft=.75, press=.3, squint=.25), .2)], quiet=((tingin_ - .1, t1 + 1),)); k.hold("R", s, HAWAK2); e.nakikita(s, [(t0 - .1, False), (kuha_ + .24, True)]); sp = D.objects.get("Suot_nanay_tanda_R"); e.nakikita(sp, [(t0 - .1, True), (kuha_ + .24, False)]) if sp else None
    e.kamera([(t0, (4.98, 2.90, 1.40)), (t1, (4.96, 3.02, 1.40), t1 - t0)], [(t0, (4.97, 5.7, 1.80)), (t1, (4.96, 5.7, 1.80), t1 - t0)], 33.5, focus=(5.3, 5.6, 1.4), fstop=8, hand=.7); e.ilaw("Mukha", (4.4, 2.6, 2.0), (5.28, 5.5, 1.35), 24, (1, .92, .80), 1.1, only=("buboy_laki", "nanay_tanda"), spec=.1, shadow=False)
    y_ = 361
    for body, w_, cap in (("IKAW,", 0, 96), ("ANONG SIGAW", 1, 106), ("NG NANAY MO", 3, 108), ("ANG NARIRINIG", 6, 100), ("MO PA RIN?", 8, 118)):
        e.salita(body, 540, y_, 1.55, cap, "yellow", e.w(w_) - .02, gilid=.030, sa=t0 + 1.5); y_ += 140


HAWAK2 = np.eye(4); HAWAK2[:3, :3] = rotm((0, 0, 1), 90); HAWAK2[:3, 3] = (0, .02, .012)                                          # a slipper that lies across the open hand
