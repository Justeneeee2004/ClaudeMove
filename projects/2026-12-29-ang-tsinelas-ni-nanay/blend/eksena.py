"""eksena.py: what every shot needs. A shot is one function (bakuran_kuha.py, kalye_kuha.py) that runs inside the render process on a freshly
opened base file: it decides who is there, moves them (kilos.py), sets the light and the camera, and nothing of it reaches another shot.

    @kuha("bakuran")              the base file it plays in
    def s05(e):
        e.kasama("buboy")         everybody else is hidden
        e.tao("buboy", lambda k: k.stand(1, 1.15, 200), look=[(e.t0, W(...))], face=..., R=..., L=...)
        e.kamera((x, y, z), (x, y, z), 60, focus=..., fstop=2.8)
Times are film seconds; e.w(n) is the start of the n-th word of the shot's line, e.w(n, 1) its end."""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

import gamit
import ilaw
import kit as X
import look
import timing as T
from kilos import H, HANDS, Kamera, Kilos, S, W, Z, mj, mv, quat, rotm, spring, tr, unit, wob  # noqa: F401

D, V = bpy.data, Vector
KUHA = {}
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts", "Inter-ExtraBold.ttf")
GRADE = dict(saturation=1.06, contrast=3.0, soft=1.8, grain=0.0, bloom=.12, vignette=.12, lift=(1, 1, 1), gain=(1.01, 1.0, .985))


def kuha(base):
    def deco(f): KUHA[f.__name__.upper()] = (base, f); return f
    return deco


def pulso(g, hand, palm, palad=(.055, .018)):
    """Where the wrist has to be so that the grip of the hand is at g (hand: where the fingers point, palm: where the palm looks)."""
    return np.asarray(g, float) - palad[0] * unit(hand) - palad[1] * unit(palm)


def harap(hd):
    """The way somebody faces (heading in degrees) and their left side, as directions in the room."""
    q = math.radians(hd); return np.array([math.sin(q), -math.cos(q), 0.0]), np.array([math.cos(q), math.sin(q), 0.0])


def tungo(a, b):
    """The heading that looks from a to b."""
    return math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))


def malinis(cu, sc):
    """Text as a curve without the notch under the bar of Inter's G: it turns back on itself, and any offset or bevel throws a long spike from it."""
    o = D.objects.new("Salita_tmp", cu); sc.collection.objects.link(o); bpy.context.view_layer.update(); c = o.to_curve(bpy.context.evaluated_depsgraph_get()).copy(); o.to_curve_clear(); D.objects.remove(o)
    for q in list(c.splines):
        P = q.bezier_points; n = len(P); u = lambda a, b: (b.co - a.co).normalized(); ok = [i for i in range(n) if u(P[i - 1], P[i]).dot(u(P[i], P[(i + 1) % n])) > -.98]  # noqa: E731
        if len(ok) == n: continue
        z = c.splines.new("BEZIER"); z.bezier_points.add(len(ok) - 1); z.use_cyclic_u, z.resolution_u = True, q.resolution_u
        for i, b in zip(ok, z.bezier_points):
            b.handle_left_type = b.handle_right_type = "FREE"; b.co, b.handle_left, b.handle_right = P[i].co, P[i].handle_left, P[i].handle_right
        c.splines.remove(q)
    for k in ("extrude", "bevel_depth", "bevel_resolution", "offset"): setattr(c, k, getattr(cu, k))
    c.dimensions, c.fill_mode = "2D", "BOTH"; return c


class Eksena:
    samples = 16

    def __init__(s, name):
        s.name, s.sc = name, bpy.context.scene; _, s.set, s.f0, s.f1 = T.shot(name); s.t0, s.t1 = (s.f0 - 1) / T.FPS, (s.f1 - 1) / T.FPS
        s.words = T.words_of(int(name[1:3]) - 1); s.k = {}; s.f = np.arange(s.f0 - 1, s.f1 + 2); s.t = (s.f - 1) / T.FPS; s.N = len(s.t); s.C = s.sc.collection

    # time
    def w(s, n, end=0): return s.words[n][3 + end]

    # who and what is there
    def ob(s, n): return D.objects[n]

    def tago(s, *names):
        """Hides objects by the start of their name."""
        for o in s.sc.objects:
            if o.name.startswith(names): o.hide_render = o.hide_viewport = True

    def labas(s, *names):
        for o in s.sc.objects:
            if o.name.startswith(names): o.hide_render = o.hide_viewport = False

    def kasama(s, *who):
        """Only these people are in the shot."""
        for c in list(D.collections):
            if not c.name.startswith("Tao_"): continue
            n = c.name[4:]
            for o in c.objects: o.hide_viewport = n not in who; o.hide_render = n not in who or o.type == "ARMATURE"
        s.who = who

    def suot(s, name, paa="LR", luma=0.0, kulay="#E0242B", gitna="#F7EFE2"):
        """Puts slippers on somebody's feet; returns how much higher the ankles stand."""
        z = 0.0
        for p in paa: o = gamit.tsinelas(f"Suot_{name}_{p}", D.collections["Tao_" + name], p == "L", luma=luma, kulay=kulay, gitna=gitna, suot=D.objects[name]); z = o["kapal"]
        return z if len(paa) == 2 else (z, 0.0) if paa == "L" else (0.0, z)

    # people
    def tao(s, name, pose=None, look=None, head=.62, tilt=0.0, lean=None, shift=None, talk=False, laugh=None, face=None, R=None, L=None, beat=0.0, beatL=None, blink=(), quiet=(), rate=3.4, lid=.08, breathe=1.0, alive=1.0, after=None, lookd=.42, turn=None, bake=True, shz=2.0, limit=(68, 38), life=1.0, laughs=()):
        k = s.k[name] = Kilos(name, s.f0, s.f1)
        if pose: pose(k)
        if shift: k.shift(shift, hz=shz)
        if lean: k.lean(lean)
        if turn:                                                                            # extra turns of single bones over time: {"root": [(t, x, y, z[, d])]}
            for b, keys in turn.items(): v = spring(tr(k.t, [(q[0], q[1:4], *q[4:5]) for q in keys], .5), 3.0, .9); k.turn(b, v[:, 0], v[:, 1], v[:, 2], add=True)
        if breathe: k.breathe(breathe)
        if laugh: k.laugh(*laugh)
        for q in laughs: k.laugh(*q)
        for q in (talk if isinstance(talk, list) else [talk] if talk else []): k.talk(*(q if isinstance(q, tuple) else ()))
        if look is not None: k.look(look if isinstance(look, list) else [(s.t0, look)], head=head, tilt=tilt, alive=alive, d=lookd, limit=limit)
        if R: k.hand("R", R(k) if callable(R) else R, beat=beat, life=life)
        if L: k.hand("L", L(k) if callable(L) else L, beat=beat if beatL is None else beatL, life=life)
        if face: k.face(face if isinstance(face, list) else [(s.t0, face)])
        k.blink(rate=rate, lid=lid, at=blink, quiet=quiet)
        if after: after(k)
        if bake: k.bake()
        return k

    def mata(s, name):
        """Where somebody's eyes are, over time (after tao())."""
        k = s.k[name]; return np.broadcast_to((k.at("eye.L") + k.at("eye.R")) / 2, (s.N, 3))

    # camera, light, things
    def kamera(s, pos, aim, lens=35.0, hand=1.0, near=.05, far=6000.0, **k):
        s.cam = Kamera(s.f0, s.f1, hand=hand, near=near, far=far).go(pos, aim, lens, **k); return s.cam

    def tono(s, pct=100, **g):
        """Render quality and colour, after the sky is there."""
        look.quality(s.sc); e = s.sc.eevee; e.use_volumetric_shadows = False; e.volumetric_tile_size, e.volumetric_samples = "4", 96; e.shadow_pool_size, e.shadow_ray_count, e.shadow_step_count = "1024", 2, 6; look.grade(s.sc, **{**GRADE, **g})

    def ilaw(s, name, loc, aim, energy, color=(1, .93, .85), size=.6, size_y=None, only=None, spec=.15, kind="AREA", shadow=True):
        """An extra lamp for this shot; only: the names of the people (or objects) it lights."""
        o = ilaw.lamp(s.sc, "Kuha_" + name, kind, loc, aim, energy, color, size, size_y); o.data.specular_factor = spec; o.data.use_shadow = shadow
        if only:
            c = D.collections.new("Ilaw_" + name)
            for n in only:
                for q in (D.collections["Tao_" + n].objects if "Tao_" + n in D.collections else [D.objects[n]]): c.objects.link(q)
            o.light_linking.receiver_collection = c
        return o

    def susi(s, idb, path, keys, index=-1):
        """Plain keys on a property: [(time, value), ...]."""
        for t, v in keys:
            if index >= 0: getattr(idb, path)[index] = v
            else: setattr(idb, path, v)
            idb.keyframe_insert(path, index=index, frame=t * T.FPS + 1)
        return idb

    def isulat(s, idb, path, v, index=0, act=None):
        """One value for every frame of the shot on any property of a data block."""
        ad = idb.animation_data or idb.animation_data_create(); ad.action = ad.action or D.actions.new(idb.name + "_susi"); fc = ad.action.fcurve_ensure_for_datablock(idb, path, index=index); kp = fc.keyframe_points; kp.clear(); kp.add(s.N); co = np.empty(2 * s.N); co[0::2], co[1::2] = s.f, np.broadcast_to(v, (s.N,)); kp.foreach_set("co", co); kp.foreach_set("interpolation", np.ones(s.N, int)); fc.update()

    def bakas(s, ob, P=None, R=None, K=None, A=None):
        """Writes a track into ob for every frame: places (N, 3), turns (N, 3, 3), sizes (N,) or (N, 3), how solid it is (N,)."""
        ob.rotation_mode = "QUATERNION"
        if P is not None: P = np.broadcast_to(np.asarray(P, float), (s.N, 3)); [s.isulat(ob, "location", P[:, i], i) for i in range(3)]
        if R is not None: q = quat(np.broadcast_to(R, (s.N, 3, 3))); [s.isulat(ob, "rotation_quaternion", q[:, i], i) for i in range(4)]
        if K is not None: K = np.broadcast_to(np.asarray(K, float).reshape(len(K), -1), (s.N, 3)); [s.isulat(ob, "scale", K[:, i], i) for i in range(3)]
        if A is not None: s.isulat(ob, "color", A, 3)
        return ob

    def kislap(s, ob, name, values):
        """Bakes a shape key's value for every frame."""
        s.isulat(ob.data.shape_keys, f'key_blocks["{name}"].value', values)

    def hugis(s, ob, A):
        """Gives ob a shape for every frame: A (N, verts, 3) in the object's own space (a cloth that was worked out before)."""
        if not ob.data.shape_keys: ob.shape_key_add(name="Basis")
        for i in range(len(A)):
            ob.shape_key_add(name=f"h{i:03d}", from_mix=False).data.foreach_set("co", np.asarray(A[i], np.float32).ravel()); v = np.zeros(s.N); v[i] = 1.0; s.kislap(ob, f"h{i:03d}", v)

    def nakikita(s, ob, on):
        """on: a list of (time, seen or not): switches an object on and off at whole frames."""
        if on[0][0] > s.t0: on = [(s.t0 - .1, not on[0][1])] + list(on)
        for t, v in on:
            for p in ("hide_render", "hide_viewport"): setattr(ob, p, not v); ob.keyframe_insert(p, frame=round(t * T.FPS) + 1)

    def lipad(s, ob, a, b, ta, tb, taas=.35, ikot=1000.0, R0=np.eye(3), axis=(.12, .1, 1), tau=None):
        """Something thrown from a to b between ta and tb: a flat arc, turning ikot degrees a second round its own axis; unseen before and after.
        tau: another clock for slow motion. Returns its places and turns."""
        t = s.t if tau is None else tau; u = (t - ta) / (tb - ta); a, b = np.asarray(a, float), np.asarray(b, float); P = a + (b - a) * u[:, None] + np.array([0, 0, 1]) * (4 * taas * u * (1 - u))[:, None]; R = np.broadcast_to(R0, (s.N, 3, 3)) @ rotm(axis, ikot * (t - ta)); s.bakas(ob, P, R)
        on = (u >= 0) & (u <= 1); d = np.flatnonzero(np.diff(on.astype(int)) != 0); keys = [(s.t0 - .1, bool(on[0]))] + [(float(s.t[i + 1]), bool(on[i + 1])) for i in d]; s.nakikita(ob, keys); return P, R

    def alikabok(s, spots, taas=.06, haba=.75, kulay="#D9B282", tulak=(0, 0)):
        """Puffs of dust: (x, y, z, when, size) each. tulak: the way they drift (m)."""
        for i, (x, y, z, t0, sz) in enumerate(spots):
            a = np.clip((s.t - t0) / haba, 0, 1); o = gamit.alikabok(s.C, [(0, 0, .35, sz)], seed=i + 3, kulay=kulay); s.bakas(o, np.array([x, y, z]) + (a ** .5)[:, None] * [*tulak, 0] + a[:, None] * [0, 0, taas], K=.12 + 1.35 * a ** .6, A=np.where(s.t < t0, 0, np.minimum(a * 12, 1) * (1 - a) ** 1.1)); s.nakikita(o, [(s.t0 - .1, t0 <= s.t0), (max(t0, s.t0), True), (t0 + haba + .04, False)])

    def pixel(s, px, py, d, t):
        """The place in the room that stands at pixel (px, py) of the picture (1080 x 1920) at time t, d metres before the lens; and the size of a pixel there."""
        i = int(np.clip(round((t - s.t[0]) * T.FPS), 0, s.N - 1)); f = s.cam.L[i] / 36 * 1920; return s.cam.P[i] + s.cam.M[i] @ np.array([(px - 540) / f * d, (960 - py) / f * d, -d]), s.cam.M[i], d / f

    def salita(s, body, px, py, d, laki, color, t_in, tilt=0.0, sa=None, dikit=False, **k):
        """A word that stands in the scene where the picture has room for it: its middle at pixel (px, py), its letters laki pixels high, d metres before the lens.
        sa: the time whose picture counts for the place, when the camera still moves at t_in. dikit: it keeps its place in the picture while the camera moves."""
        P, M, q = s.pixel(px, py, d, t_in if sa is None else sa); M = M @ rotm((0, 0, 1), tilt); o = s.sulat(body, laki * q / .73, color, P, Matrix(M.tolist()).to_euler(), t_in, extrude=laki * q * .10, **k)
        if dikit: f = s.cam.L / 36 * 1920; s.bakas(o, s.cam.P + np.einsum("nij,nj->ni", s.cam.M, np.stack([(px - 540) / f * d, (960 - py) / f * d, -d + 0 * f], 1)), s.cam.M @ rotm((0, 0, 1), tilt))
        return o

    def sulat(s, body, size, color, loc, rot, t_in, d=.28, t_out=None, extrude=.012, glow=.55, gilid=0.0, puwang=1.0, base=None):
        """Words that stand in the picture as 3D letters; they grow in at t_in. color: yellow, cyan, red. base: a darker body colour for strong sun, which bleaches the plain one."""
        hexs = dict(yellow="#FFC414", cyan="#8FF3FF", red="#FF5A3A", puti="#FFFFFF"); key = f"sulat_{color}_{glow}"; X.shader(key, hexs[color], lambda g: g.out(base or hexs[color], .34, spec=.4, emit=hexs[color], glow=glow)); cu = D.curves.new("Salita", "FONT"); cu.body, cu.size, cu.align_x, cu.align_y, cu.extrude, cu.bevel_depth, cu.bevel_resolution = body, size, "CENTER", "CENTER", extrude, size * .004, 1; cu.offset, cu.space_character = -size * .004, puwang; cu.font = D.fonts.load(FONT, check_existing=True); cu = malinis(cu, s.sc); cu.materials.clear(); cu.materials.append(D.materials[X.M[key]])
        o = X.obj("Salita_" + body[:6], cu, s.C, loc, (0, 0, 0)); o.rotation_euler = rot; o.visible_shadow = False
        if gilid:                                                                            # a dark edge behind the letters, for pale walls
            X.shader("sulat_gilid", "#120B06", lambda g: g.out("#120B06", .6, spec=.1)); cv = cu.copy(); cv.offset, cv.extrude, cv.bevel_depth = size * gilid, extrude * .5, 0.0; cv.materials.clear(); cv.materials.append(D.materials[X.M["sulat_gilid"]]); X.obj("Salita_gilid", cv, s.C, (0, 0, -extrude * 1.8), (0, 0, 0), o).visible_shadow = False
        n = s.t; g = mj((n - t_in + d * .4) / d) * (1 + .16 * np.exp(-((n - t_in - d * .55) / (d * .35)) ** 2)); g = g if t_out is None else g * (1 - mj((n - t_out) / .2)); s.bakas(o, K=np.maximum(g, .0005)); o.rotation_mode = "XYZ"
        s.nakikita(o, [(s.t0 - .1, False), (t_in - d * .4, True)] if t_in - d * .4 > s.t0 else [(s.t0 - .1, True)]); return o
