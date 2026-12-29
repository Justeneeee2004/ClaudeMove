"""laruan.py: the blocky toy people, second version. Our own design: soft blocks with rounded edges, elbows, knees and fingers that bend, and a
face that is part of the head. The mouth is a real opening with teeth and a tongue, the brows are blocks, the eyes are glass beads whose lids are
painted by the shader, so that they can take any shape.

  A = bring("buboy")          builds him (collection Tao_buboy) and returns the Actor; kilos.py moves him

One person is a skeleton (name) with the bone names kilos.py knows, the head (name.body) with the shapes of mouth and brows, and everything else
(name.patpat). Numbers on name.body move the eyes: mx, mz (where they look, -1 to 1); pkL, pkR (lids shut); skL, skR (lower lid pushed up by a
smile); lkL, lkR (wide open); tlL, tlR (slant of the upper lid: + angry, - sad); bl (size of iris and pupil, 1 = normal); lh (tears standing in
the eyes), ltL, ltR (a tear runs down the cheek, 0 to 1); pm (red cheeks); kn, kg (folds on the forehead, between the brows).
Lengths are metres, but everything on the head is measured in R, half the width of the head. The body faces -Y, its left is +X."""
import json
import math
import os

import bpy
import numpy as np

import kit as X
from galaw import Actor

D, pi = bpy.data, math.pi
HERE = os.path.dirname(os.path.abspath(__file__))


# --- numbers ------------------------------------------------------------------------------------------------------------------------------

def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def lambot(a, b, x):
    """Smooth from 0 at a to 1 at b (b may be smaller than a)."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def halo(a, b, t):
    """A colour between two (hex)."""
    q = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)  # noqa: E731
    return "#" + "".join(f"{int(round(c)):02X}" for c in np.clip(q(a) * (1 - t) + q(b) * t, 0, 255))


def bezier(p, n=12):
    """A smooth line through a few guiding points (3 or 4)."""
    p, t = np.asarray(p, float), np.linspace(0, 1, n)[:, None]
    if len(p) == 3:
        return (1 - t) ** 2 * p[0] + 2 * t * (1 - t) * p[1] + t * t * p[2]
    return (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3]


# --- shapes: each gives (places, faces, map per corner) -----------------------------------------------------------------------------------

def putol(hx, hy, r, seg=4, nx=0, ny=0):
    """The outline of a block cut across: a rectangle with round corners, for many cuts at once (hx, hy, r: arrays of n). Beside every corner
    stands one more point on the flat side, so that the flat side stays flat in the light. Gives (n, m, 2)."""
    hx, hy = np.atleast_1d(np.asarray(hx, float)), np.atleast_1d(np.asarray(hy, float))
    n = max(len(hx), len(hy), np.size(r))
    hx, hy, r = np.broadcast_to(hx, (n,)), np.broadcast_to(hy, (n,)), np.broadcast_to(np.asarray(r, float), (n,))
    r = np.minimum(r, .97 * np.minimum(hx, hy))
    lx, ly = hx - r, hy - r
    ex, ey = np.minimum(.35 * r + .001, .3 * lx), np.minimum(.35 * r + .001, .3 * ly)
    P = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        side = k % 2 == 0                                                       # this corner begins on an upright side (x = +-hx)
        before = (sx * hx, sy * (ly - ey)) if side else (sx * (lx - ex), sy * hy)
        after = (sx * (lx - ex), sy * hy) if side else (sx * hx, sy * (ly - ey))
        P.append(np.stack(before, -1))
        for q in np.linspace(0, pi / 2, seg + 1):
            a = k * pi / 2 + q
            P.append(np.stack([sx * lx + r * math.cos(a), sy * ly + r * math.sin(a)], -1))
        P.append(np.stack(after, -1))
        m = nx if side else ny                                                  # the flat side after this corner
        end = np.stack((-sx * (lx - ex), sy * hy), -1) if side else np.stack((sx * hx, -sy * (ly - ey)), -1)
        for j in range(1, m + 1):
            P.append(P[-1] * 0 + np.stack(after, -1) * (1 - j / (m + 1)) + end * (j / (m + 1)))
    return np.stack(P, 1)


def bloke(C, A, B, hx, hy, r, end=(None, None), bukas=(False, False), seg=4, nx=0, ny=0, kapal=.006, cap=4, alon=None):
    """A block along the line C (n, 3): A and B point across it (each (3,) or (n, 3)), hx and hy are half its size along them, r the radius of its
    long edges. end: the radius of the edges at both ends (None: like r); bukas: that end is open like a sleeve, with a rim of kapal.
    alon(P, t): moves the outline (n, m, 2) before it is placed. The map is in metres: round it (u) and along it (v)."""
    C = np.asarray(C, float)
    n = len(C)
    A, B = np.broadcast_to(unit(A), (n, 3)), np.broadcast_to(unit(B), (n, 3))
    hx, hy, r = (np.broadcast_to(np.asarray(q, float), (n,)).astype(float) for q in (hx, hy, r))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    L = s[-1]
    e0, e1 = (min(.9 * min(hx[i], hy[i]), r[i] if q is None else q, .48 * L) for i, q in ((0, end[0]), (-1, end[1])))
    q = np.linspace(0, pi / 2, cap + 1)
    pos, ins = list(s[(s > (0 if bukas[0] else e0 * 1.02)) & (s < L - (0 if bukas[1] else e1 * 1.02))]), None
    ins = [0.0] * len(pos)
    if not bukas[0]:
        pos, ins = [e0 * (1 - math.sin(a)) for a in q[::-1]] + pos, [e0 * (1 - math.cos(a)) for a in q[::-1]] + ins
    else:
        pos, ins = [0.0] + pos, [0.0] + ins
    if not bukas[1]:
        pos, ins = pos + [L - e1 * (1 - math.sin(a)) for a in q], ins + [e1 * (1 - math.cos(a)) for a in q]
    else:
        pos, ins = pos + [L], ins + [0.0]
    pos, ins = np.array(pos), np.array(ins)
    at = lambda v: np.stack([np.interp(pos, s, v[:, i]) for i in range(v.shape[1])], 1)  # noqa: E731
    Cp, Ap, Bp = at(C), unit(at(A)), unit(at(B))
    HX, HY, RR = np.interp(pos, s, hx), np.interp(pos, s, hy), np.interp(pos, s, r)
    P = putol(HX - ins, HY - ins, np.maximum(RR - ins, RR * .3), seg, nx, ny)
    if alon is not None:
        P = alon(P, pos / L)
    rings = [Cp[:, None] + P[..., :1] * Ap[:, None] + P[..., 1:] * Bp[:, None]]
    V0, m = rings[0], P.shape[1]
    v_ = list(pos)
    if bukas[0]:                                                                # the rim, and a little of the inside
        T = unit(Cp[1] - Cp[0]); inn = Cp[0] + (V0[0] - Cp[0]) * (1 - kapal / max(HX[0], HY[0]))
        V0 = np.concatenate([(inn + T * .05)[None], (inn + T * .003)[None], (inn - T * .0008)[None], V0]); v_ = [-.05, -.004, -.001] + v_
    if bukas[1]:
        T = unit(Cp[-1] - Cp[-2]); inn = Cp[-1] + (rings[0][-1] - Cp[-1]) * (1 - kapal / max(HX[-1], HY[-1]))
        V0 = np.concatenate([V0, (inn + T * .0008)[None], (inn - T * .003)[None], (inn - T * .05)[None]]); v_ = v_ + [L + .001, L + .004, L + .05]
    n = len(V0)
    V = np.concatenate([V0.reshape(-1, 3), V0[0].mean(0)[None], V0[-1].mean(0)[None]])
    d = np.linalg.norm(np.diff(np.concatenate([V0, V0[:, :1]], 1), axis=1), axis=2)
    u = np.concatenate([[0], np.cumsum(d[n // 2])])
    F, UV = [], []
    for i in range(n - 1):
        for j in range(m):
            k = (j + 1) % m
            F.append((i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j))
            UV.append(((u[j], v_[i]), (u[j + 1], v_[i]), (u[j + 1], v_[i + 1]), (u[j], v_[i + 1])))
    for c, i, rev in ((n * m, 0, True), (n * m + 1, n - 1, False)):
        for j in range(m):
            k = (j + 1) % m
            f = (c, i * m + k, i * m + j) if rev else (c, i * m + j, i * m + k)
            F.append(f)
            UV.append(tuple((float(P[min(max(i, 0), len(P) - 1)][j, 0]), v_[i]) for _ in range(3)))
    return V, F, UV


def kahon(c, dx, dy, dz, r=.01, seg=3, M=None):
    """A block with round edges round the place c; M turns it (3 x 3)."""
    V, F, UV = bloke([(0, 0, -dz / 2), (0, 0, dz / 2)], (1, 0, 0), (0, 1, 0), dx / 2, dy / 2, r, seg=seg)
    return (V if M is None else V @ np.asarray(M).T) + np.asarray(c, float), F, UV


def bola(c, r, seg=28, n=16, p=2.0):
    """A ball, an egg, or (p above 2) a soft cube."""
    r = np.broadcast_to(np.asarray(r, float), (3,))
    a, V = np.arange(seg) * 2 * pi / seg, [[0, 0, 1.0]]
    for i in range(1, n):
        e = pi / 2 - pi * i / n
        V += np.stack([math.cos(e) * np.sin(a), -math.cos(e) * np.cos(a), np.full(seg, math.sin(e))], 1).tolist()
    V.append([0, 0, -1.0])
    V = np.array(V)
    if p != 2:
        V = V / (np.abs(V) ** p).sum(1, keepdims=True) ** (1 / p)
    F = balot(n - 1, seg)
    return V * r + np.asarray(c, float), F, [tuple((V[i, 0] * r[0], V[i, 2] * r[2]) for i in f) for f in F]


def balot(rings, seg):
    """The faces of a closed skin: a pole, rings of seg points, a pole."""
    k = lambda i, j: 1 + i * seg + j % seg  # noqa: E731
    e = 1 + rings * seg
    return ([(0, k(0, j), k(0, j + 1)) for j in range(seg)] + [(k(i, j), k(i + 1, j), k(i + 1, j + 1), k(i, j + 1)) for i in range(rings - 1) for j in range(seg)]
            + [(e, k(rings - 1, j + 1), k(rings - 1, j)) for j in range(seg)])


def tubo(P, r, seg=10, cap=3):
    """A round stick through the points P."""
    P = np.asarray(P, float)
    T = unit(np.gradient(P, axis=0))
    a = np.eye(3)[int(np.argmin(np.abs(T[0])))]
    N = [unit(a - T[0] * (a @ T[0]))]
    for i in range(1, len(P)):
        N.append(unit(N[-1] - T[i] * (N[-1] @ T[i])))
    N = np.array(N)
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    return bloke(P, N, np.cross(T, N), r, r, r * .96, seg=max(2, seg // 4), cap=cap)


# --- one mesh out of many parts -----------------------------------------------------------------------------------------------------------

class Buo:
    """Collects parts: places, faces, a map, a material, the bones they hang on (a name, or {bone: weight for each point}), the place for the
    paint (dako), one free number (lal) and shape keys ({name: how far each point moves})."""

    def __init__(s):
        s.V, s.F, s.UV, s.mi, s.W, s.P, s.A, s.K, s.mats, s.n = [], [], [], [], [], [], [], {}, [], 0

    def add(s, part, mat, w="head", dako=None, lal=0.0, keys=None):
        V, F, UV = part
        V = np.asarray(V, float)
        n = len(V)
        if mat not in s.mats:
            s.mats.append(mat)
        s.F += [tuple(int(i) + s.n for i in f) for f in F]
        s.UV += UV if UV is not None else [((0.0, 0.0),) * len(f) for f in F]
        s.mi += [s.mats.index(mat)] * len(F)
        s.V.append(V); s.W.append({w: 1.0} if isinstance(w, str) else w)
        s.P.append(np.zeros((n, 3)) if dako is None else np.broadcast_to(np.asarray(dako, float), (n, 3)))
        s.A.append(np.broadcast_to(np.asarray(lal, float), (n,)))
        for k, d in (keys or {}).items():
            s.K.setdefault(k, []).append((s.n, np.broadcast_to(np.asarray(d, float), (n, 3))))
        s.n += n
        return s

    def done(s, name, coll, rig, names=()):
        """names: the shape keys to make, also those that no part uses."""
        import bmesh
        V = np.vstack(s.V)
        me = D.meshes.new(name)
        me.from_pydata(V.tolist(), [], s.F)
        for m in s.mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", s.mi)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([c for f in s.UV for c in f], float).ravel())
        me.attributes.new("dako", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.vstack(s.P).ravel())
        me.attributes.new("lal", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(s.A))
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
        me.shade_smooth()
        o = D.objects.new(name, me)
        coll.objects.link(o)
        if rig is None:                                                         # a thing, not a part of somebody
            o.hide_probe_volume = o.hide_probe_sphere = True
            return o
        o.parent = rig
        i = 0
        for v, w in zip(s.V, s.W):
            for bone, k in w.items():
                g = o.vertex_groups.get(bone) or o.vertex_groups.new(name=bone)
                k = np.broadcast_to(np.asarray(k, float), (len(v),))
                full = np.flatnonzero(k > .9999)
                g.add((full + i).tolist(), 1.0, "REPLACE")
                for j in np.flatnonzero((k > 1e-4) & (k <= .9999)):
                    g.add([int(j) + i], float(k[j]), "REPLACE")
            i += len(v)
        a = o.modifiers.new("Kalansay", "ARMATURE")
        a.object, a.use_deform_preserve_volume = rig, True
        if names:
            o.shape_key_add(name="Basis")
            for k in names:
                kb = o.shape_key_add(name=k)
                q = V.copy()
                for a0, d in s.K.get(k, ()):
                    q[a0:a0 + len(d)] += d
                kb.data.foreach_set("co", q.ravel())
                kb.value = 0.0
        o.hide_probe_volume = o.hide_probe_sphere = True
        return o


# --- materials ----------------------------------------------------------------------------------------------------------------------------

def bagay(g, n):
    """A number that belongs to the object."""
    return X.V(g, g.node("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=n).outputs["Fac"])


def pbr(g, color, rough=.5, normal=None, sss=0.0, radius=(1.0, .35, .2), scale=.02, coat=0.0, sheen=0.0, spec=.5, emit=None, glow=0.0, metal=0.0):
    b = g.out(color, rough, normal, metal, emit, glow, None, spec, coat, sheen)
    g.put(b.inputs["Subsurface Weight"], sss)
    b.inputs["Subsurface Radius"].default_value, b.inputs["Subsurface Scale"].default_value = radius, scale
    if coat:
        b.inputs["Coat Roughness"].default_value = .18
    return b


def gawa(key, view, build):
    X.shader("L_" + key, view, build)
    return D.materials[X.M["L_" + key]]


def balat(h):
    """Skin: soft vinyl that lets a little light in."""
    def b(g):
        p = g.coord()
        k = g.mix(g.noise(p, 9.0, 2.0) * .35, h, halo(h, "#B5452F", .22))
        pbr(g, k, .50 + g.noise(p, 60.0, 2.0) * .10, g.bump(g.noise(p, 520.0, 2.0), .05, .0006), sss=.16, spec=.42)
    return gawa("balat_" + h, h, b)


def hibla_ng_tela(g, lakas=.35, laki=900.0):
    """The threads of cloth and its soft folds, as a height."""
    u, v, _ = g.uv().xyz
    w = g.sin(u * laki * 2) * g.sin(v * laki * 2)
    fold = g.noise(g.vec(u * 9.0, v * 4.0, 0.0), 1.0, 3.0, .5)
    return g.bump(w, lakas * .5, .0005, g.bump(fold, .55, .010))


def tela(h, h2=None, uri="plain", laylayan=True):
    """Cloth. uri: plain, guhit (stripes round it), bulaklak (a duster's flowers), maong (denim), tuldok (dots). The map runs along the part in
    metres; laylayan: a line of stitches near both ends is painted where lal is 1."""
    h2 = h2 or halo(h, "#FFFFFF", .5)

    def b(g):
        u, v, _ = g.uv().xyz
        k = g.mix(g.noise(g.coord(), 5.0, 3.0) * .45, h, halo(h, "#000000", .16))
        if uri == "guhit":
            k = g.mix(g.step(g.abs(g.fract(v / .046) - .5), .20, .22), k, h2)
        if uri == "tuldok":
            r = g.floor(v / .026); a, c = g.fract(u / .030 + g.math("MODULO", r, 2.0) * .5) - .5, g.fract(v / .026) - .5
            k = g.mix(g.step(g.sqrt(a * a + c * c), .26, .22), k, h2)
        if uri == "maong":
            k = g.mix(g.noise(g.vec(u * 420.0, v * 60.0, 0.0), 1.0, 2.0) * .55, k, h2)
        if uri == "bulaklak":
            for cell, r0, kul, gitna, sd in ((.062, .30, h2, "#FFC93C", 0.0), (.047, .17, "#FF9EB5", "#FFF3D0", 7.3)):
                row = g.floor(v / cell); uu = u / cell + g.math("MODULO", row, 2.0) * .5; col = g.floor(uu)
                n = g.node("ShaderNodeTexWhiteNoise", noise_dimensions="2D"); g.put(n.inputs["Vector"], g.vec(col + sd, row + sd * 1.7, 0.0))
                rx, ry, rz = X.V(g, n.outputs["Color"]).xyz
                a, c = g.fract(uu) - .5 - (rx - .5) * .34, g.fract(v / cell) - .5 - (ry - .5) * .34
                d, t = g.sqrt(a * a + c * c), g.math("ARCTAN2", c, a)
                petal = g.math("POWER", g.abs(g.cos((t + rz * 6.28) * 2.5)), .7) * .42 + .58
                on = g.gt(rz, .10 if sd == 0 else .55)
                k = g.mix(g.step(d - petal * r0, .015, -.015) * on, k, g.mix(g.step(d, 0.0, r0), halo(kul, gitna, .25), kul))
                k = g.mix(g.step(d - r0 * .30, .015, -.015) * on, k, gitna)
        lal = g.attr("lal")
        if laylayan:                                                            # hem: a seam and its stitches
            q = g.step(g.abs(lal - .5), .10, .02) * g.step(g.abs(g.fract(u / .0095) - .5), .36, .30)
            k = g.mix(q, k, halo(h, "#FFFFFF" if uri == "maong" else "#000000", .45))
            k = g.mix(g.step(g.abs(lal - .82), .10, .0) * .35, k, halo(h, "#000000", .55))
        pbr(g, k, .86, hibla_ng_tela(g), sheen=.25, spec=.25)
    return gawa(f"tela_{uri}_{h}_{h2}_{int(laylayan)}", h, b)


def buhok_mat(h, uban=None):
    """Hair as thick combed locks: grooves along each lock (the map's v), darker at the root, a soft shine."""
    def b(g):
        u, v, _ = g.uv().xyz
        r = g.attr("lal")
        s = g.noise(g.vec(u * 210.0, v * 7.0, r * 9.0), 1.0, 2.0, .6)
        k = g.mix(s, halo(h, "#000000", .35), halo(h, "#8A6A55", .26))
        if uban:
            k = g.mix(g.step(g.noise(g.vec(u * 95.0, v * 3.0, r * 5.0), 1.0, 1.0), .50, .62), k, uban)
        pbr(g, k, .34 + s * .16, g.bump(s, .60, .0045), spec=.55, coat=.12)
    return gawa(f"buhok_{h}_{uban}", h, b)


def plastik(h, rough=.32, coat=.25):
    return gawa(f"plastik_{h}_{rough}", h, lambda g: pbr(g, h, rough, g.bump(g.noise(g.coord(), 240.0, 2.0), .04, .0006), coat=coat, sss=.05))


def goma(h):
    """Rubber of a slipper: dull, with fine scratches and worn places."""
    def b(g):
        p = g.coord(); n = g.noise(p, 38.0, 4.0, .6)
        pbr(g, g.mix(g.step(n, .52, .72) * .45, h, halo(h, "#FFF2E4", .42)), .58 + n * .18, g.bump(g.noise(p, 300.0, 3.0), .10, .0008), spec=.4)
    return gawa("goma_" + h, h, b)


# --- the head -----------------------------------------------------------------------------------------------------------------------------

class Ulo:
    """The head: a block with very round edges (a cube of the power n) round the middle c, R half its width. Everything here is in R."""

    def __init__(s, S, c):
        q = S["ulo"]
        s.c, s.R, s.a, s.b, s.h, s.n, s.jaw = np.asarray(c, float), S["R"], q.get("a", 1.0), q["b"], q["h"], q.get("n", 4.4), q.get("jaw", 0.0)
        s.M, s.L, s.I, s.K = S["mata"], S["bibig"], S["ilong"], S["kilay"]

    def liit(s, z):
        """How much narrower the head is at the height z (towards the chin)."""
        return 1 - s.jaw * np.clip(-np.asarray(z, float) / s.h, 0, 1) ** 1.6

    def sa(s, u):
        """The place on the head in the direction u."""
        u = np.asarray(u, float)
        P = u / (np.abs(u) ** s.n).sum(-1, keepdims=True) ** (1 / s.n) * [s.a, s.b, s.h]
        return P * np.stack([s.liit(P[..., 2]), np.ones(P.shape[:-1]), np.ones(P.shape[:-1])], -1)

    def dir(s, az, el):
        """az 0 in front, 90 on his left; el up (degrees)."""
        a, e = np.broadcast_arrays(np.radians(np.asarray(az, float)), np.radians(np.asarray(el, float)))
        return np.stack([np.cos(e) * np.sin(a), -np.cos(e) * np.cos(a), np.sin(e)], -1)

    def y(s, x, z):
        """The depth of the bare face at x, z."""
        x, z = np.asarray(x, float) / s.liit(z), np.asarray(z, float)
        return -s.b * np.maximum(1 - np.abs(np.clip(x / s.a, -1, 1)) ** s.n - np.abs(np.clip(z / s.h, -1, 1)) ** s.n, 1e-6) ** (1 / s.n)

    def ilong(s, x, z):
        """How far the small nose stands out."""
        h, w, zi = s.I
        q = np.asarray(z, float) - zi
        return h * np.exp(-np.abs(np.asarray(x) / w) ** 2.3 - np.abs(q / np.where(q > 0, w * 1.35, w * .80)) ** 2.3)

    def umbok(s, x, z):
        """The soft swelling of the eyeball under the lids."""
        M = s.M; q = ((np.abs(np.asarray(x, float)) - M["x"]) / (M["a"] * 1.34)) ** 2 + ((np.asarray(z, float) - M["z"]) / (M["h"] * 1.24)) ** 2
        return M["bukol"] * np.maximum(1 - q, 0) ** 2

    def tayo(s, P):
        """The direction straight out of the head at the place P on it."""
        a = np.array([s.a, s.b, s.h]); return unit(np.sign(P) * np.abs(P / a) ** (s.n - 1) / a)

    def harap(s, x, z, off=0.0):
        """The place on the face at x, z (with the nose), off in front of it, in the room (metres)."""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        return s.sa_m(np.stack([x, s.y(x, z) - s.ilong(x, z) - off, z], -1))

    def sa_m(s, P):
        return s.c + s.R * np.asarray(P, float)


def bibig_():
    """The shapes of the mouth: what the middle of the upper and lower lip do (up, lo), the width (w, 1 = at rest), the corners (sm: up), lips pushed
    out (fw), the chin (ch), and how much of lo the lower teeth and the tongue go with (k)."""
    q = lambda **o: dict(dict(up=0, lo=0, w=1.0, sm=0, fw=0, ch=0, k=.86, dx=0, dz=0, pl=1.0, pu=1.0, dila=0), **o)  # noqa: E731
    T = dict(jawOpen=q(up=.03, lo=.45, w=.92, sm=-.05, ch=.27, pl=.85), viseme_aa=q(up=.04, lo=.27, sm=-.01, ch=.14), viseme_E=q(up=.035, lo=.15, w=1.12, ch=.07), viseme_I=q(up=.035, lo=.075, w=1.22, ch=.02),
             viseme_O=q(up=.075, lo=.21, w=.60, fw=.05, ch=.11), viseme_U=q(up=.05, lo=.075, w=.42, fw=.08, ch=.02), viseme_PP=q(w=.96, fw=-.012), viseme_FF=q(up=.05, lo=-.005, w=1.0, fw=.0), viseme_TH=q(up=.03, lo=.08, ch=.03, dila=.05),
             viseme_DD=q(up=.03, lo=.085, w=1.04, ch=.03, dila=.045), viseme_nn=q(up=.03, lo=.085, w=1.02, ch=.03, dila=.05), viseme_kk=q(up=.03, lo=.10, ch=.04), viseme_CH=q(up=.065, lo=.085, w=.70, fw=.05, ch=.02),
             viseme_SS=q(up=.035, lo=.05, w=1.10), viseme_RR=q(up=.04, lo=.09, w=.80, fw=.03, ch=.03), viseme_sil=q(), mouthPucker=q(w=.40, fw=.09), mouthFunnel=q(up=.07, lo=.13, w=.60, fw=.06, ch=.04),
             mouthShrugLower=q(sm=-.05, dz=.03, fw=.05), mouthShrugUpper=q(up=.02), mouthRollLower=q(fw=-.02), mouthRollUpper=q(fw=-.02), mouthClose=q(), jawForward=q(), mouthLeft=q(dx=.11), mouthRight=q(dx=-.11))
    for n, o in dict(mouthSmile=q(w=1.34, sm=.150, dz=-.018), mouthFrown=q(w=1.0, sm=-.135, dz=.035), mouthStretch=q(up=.035, lo=.055, w=1.30, sm=-.045, k=0), mouthDimple=q(w=1.12, sm=.03), mouthUpperUp=q(up=.095), mouthLowerDown=q(lo=.095, k=0),
                     mouthPress=q(w=1.03, fw=-.018)).items():
        for sd in ("Left", "Right"):
            T[n + sd] = o
    return T


BIBIG = bibig_()
KILAY = ("browInnerUp", "browOuterUpLeft", "browOuterUpRight", "browDownLeft", "browDownRight")
PISNGI = ("cheekSquintLeft", "cheekSquintRight", "cheekPuff", "noseSneerLeft", "noseSneerRight")
MATA = dict(mx=0, mz=0, pkL=.06, pkR=.06, skL=0, skR=0, lkL=0, lkR=0, tlL=0, tlR=0, bl=1, lh=0, ltL=0, ltR=0, pm=0, kn=0, kg=0)


def labi(U, k, x, c, s, d):
    """How far points of the face move for the mouth shape k: x their place across, c and s the cosine and sine of their place round the
    mouth, d their distance from the closed lips. Gives (n, 3)."""
    o, w0 = BIBIG[k], U.L["w"]
    g = lambda r: 1 - lambot(0, r, d)  # noqa: E731
    half = lambot(-.16, .16, x if k.endswith("Left") else -x) if k.startswith("mouth") and k.endswith(("Left", "Right")) and k not in ("mouthLeft", "mouthRight") else 1.0
    dx = ((o["w"] - 1) * w0 * c + o["dx"]) * g(.46)
    dz = (o["sm"] * np.abs(c) ** 2.0 + o["dz"]) * g(.42) + o["up"] * np.maximum(s, 0) ** o["pu"] * g(.30) - o["lo"] * np.maximum(-s, 0) ** o["pl"] * g(.44)
    dy = -o["fw"] * g(.26)
    return np.stack(np.broadcast_arrays(dx * half, dy * half, dz * half), -1).astype(float)


def lalim(U, o, x, z):
    """The depth of the face at x, z when the chin has gone down for the mouth shape o."""
    return U.y(x, np.clip(z + o["ch"] * lambot(-.26, -.84 - o["ch"], z), -U.h * .985, None))


def panga(o, P):
    """The chin follows an open mouth down."""
    return -o["ch"] * lambot(-.26, -.84, P[:, 2]) * lambot(.70, -.30, P[:, 1])


def mukha(H, U, S, m):
    """The skin of the head, with the mouth as a slit that opens into a hollow; the net of points runs round the mouth."""
    L, seg = U.L, 168
    zm, w0 = L["z"], L["w"]
    y0 = -(1 - abs(zm / U.h) ** U.n) ** (1 / U.n)
    u0 = unit([0, y0, zm / U.h]); e1 = np.array([1.0, 0, 0]); e2 = unit(np.array([0, 0, 1.0]) - u0 * u0[2])
    P_of = lambda p, q: U.sa(np.cos(np.hypot(p, q))[..., None] * u0 + (np.sinc(np.hypot(p, q) / pi))[..., None] * (p[..., None] * e1 + q[..., None] * e2))  # noqa: E731
    lo, hi = 0.0, 1.2                                                           # the angle at which the closed mouth ends
    for _ in range(40):
        f = (lo + hi) / 2
        lo, hi = (f, hi) if P_of(np.array([f]), np.array([0.0]))[0, 0] < w0 else (lo, f)
    s_ = np.array([0, .005, .011, .018, .026, .036, .048, .062, .078, .096, .116, .14] + list(np.arange(.166, 1.5, .029)) + list(np.arange(1.52, 3.0, .07)) + [3.04, 3.10])
    et = np.linspace(0, 2 * pi, seg, endpoint=False)
    mu = np.arcsinh(s_ / f)[:, None]
    wd = f * np.cosh(mu); wd = wd + (s_[:, None] - wd) * lambot(1.2, 2.6, s_)[:, None]
    P = P_of(wd * np.cos(et), s_[:, None] * np.sin(et))
    d = np.broadcast_to(s_[:, None], P.shape[:2]).copy(); c, s = np.broadcast_to(np.cos(et), d.shape), np.broadcast_to(np.sin(et), d.shape)
    P[..., 1] -= np.where(P[..., 1] < -.2, U.ilong(P[..., 0], P[..., 2]) + U.umbok(P[..., 0], P[..., 2]), 0)
    ro = .034                                                                   # the lips roll inwards
    P[..., 1] += ro * (1 - np.sqrt(np.maximum(1 - np.clip(1 - d / ro, 0, 1) ** 2, 0)))
    P[..., 1] -= L.get("labi", .012) * np.exp(-((d - .052) / .036) ** 2) * (1 - .6 * np.abs(c) ** 4) * (P[..., 1] < 0)
    # the hollow behind the lips
    dep, wid = np.array([.03, .08, .16, .26, .36, .43]), np.array([.018, .045, .07, .07, .05, .02])
    In = P[0][None] + np.stack([np.zeros((6, seg)), np.broadcast_to(dep[:, None], (6, seg)), wid[:, None] * np.sin(et)], -1); In[..., 0] *= (1 - dep * .25)[:, None]
    A = np.concatenate([In[::-1].reshape(-1, 3), P.reshape(-1, 3)])
    n_in, rows = 6, 6 + len(s_)
    q = lambda v: np.concatenate([np.broadcast_to(v[0], (6, seg)).ravel(), v.ravel()])  # noqa: E731
    dd, cc, ss = q(d), q(c), q(s)
    A = np.concatenate([[In[-1].mean(0)], A, [U.sa(-u0)]])
    ext = lambda v, a, b: np.concatenate([[a], v, [b]])  # noqa: E731
    dd, cc, ss = ext(dd, 0, 3.14), ext(cc, 0, 0), ext(ss, 0, 0)
    base = np.zeros_like(A); base[:, 2] = (L.get("sm", .03) * np.abs(cc) ** 2) * (1 - lambot(0, .4, dd))              # the mouth at rest
    inside = np.zeros(len(A)); inside[:1 + n_in * seg] = np.concatenate([[1.0], np.repeat(dep[::-1] / .43, seg)])
    F = balot(rows, seg)
    skin = [f for f in F if min(f) >= 1 + (n_in - 1) * seg and max(f) >= 1 + n_in * seg]
    hollow = [f for f in F if f not in set(skin)]
    keys = {}
    for k, o in BIBIG.items():
        dv = labi(U, k, A[:, 0], cc, ss, dd); dv[:, 2] += panga(o, A) * lambot(.02, .42, dd)               # the lips go their own way, the chin follows below them
        X_, Z_ = A[:, 0] + dv[:, 0], A[:, 2] + dv[:, 2]
        on = lambot(1.05, .65, dd) * lambot(-.20, -.50, A[:, 1])                # what moves over the face stays on its round surface
        dv[:, 1] += (lalim(U, o, X_, Z_) - U.y(A[:, 0], np.clip(A[:, 2], -U.h * .985, None))) * on
        if k.startswith("mouthSmile"):
            dv += pisngi_galaw(A, k.endswith("Left"), .7, inside)
        keys[k] = dv
    for sd, lf in (("Left", True), ("Right", False)):
        keys["cheekSquint" + sd] = pisngi_galaw(A, lf, 1.0, inside)
        g = np.exp(-((A[:, 0] - (.13 if lf else -.13)) / .10) ** 2 - ((A[:, 2] - U.I[2] - .02) / .12) ** 2) * (A[:, 1] < 0) * (inside == 0); keys["noseSneer" + sd] = np.stack([0 * g, -.02 * g, .05 * g], 1)
    g = np.exp(-((np.abs(A[:, 0]) - .62) / .22) ** 2 - ((A[:, 2] - zm) / .24) ** 2) * (A[:, 1] < 0) * (inside == 0); keys["cheekPuff"] = np.stack([.10 * g * np.sign(A[:, 0]), -.10 * g, 0 * g], 1)
    V = U.sa_m(A + base)
    keys = {k: v * U.R for k, v in keys.items()}
    H.add((V, skin, None), m, "head", A, np.exp(-(dd / .050) ** 2) * (A[:, 1] < 0), keys)
    H.add((V, hollow, None), bibig_mat(), "head", A, inside, keys)
    return keys


def pisngi_galaw(A, left, k, inside):
    """A smile lifts the cheek."""
    g = np.exp(-((A[:, 0] * (1 if left else -1) - .56) / .20) ** 2 - ((A[:, 2] + .22) / .17) ** 2) * (A[:, 1] < 0) * (inside == 0)
    return np.stack([.02 * g * (1 if left else -1), -.050 * g, .055 * g], 1) * k


def bibig_mat():
    def b(g):
        l = g.attr("lal")
        pbr(g, g.mix(l, "#B2443B", "#4A0E10"), .42, spec=.4, sss=.1, emit="#6A1414", glow=.05)
    return gawa("bibig", "#7A2420", b)


def loob_ng_bibig(H, U, S):
    """Teeth as single blocks, and the tongue."""
    zm, w0, R = U.L["z"], U.L["w"], U.R
    ivory = gawa("ngipin", "#F7F1E4", lambda g: pbr(g, "#F9F3E6", .22, sss=.10, coat=.4, emit="#F9F3E6", glow=.10))
    pink = gawa("dila", "#D9605E", lambda g: pbr(g, "#D65A58", .36, g.bump(g.noise(g.coord(), 260.0, 2.0), .25, .001), sss=.25, coat=.3, emit="#D65A58", glow=.05))
    baba = {}
    for k, o in BIBIG.items():                                                  # they go down with the jaw, and back with the round chin
        dz = -o["lo"] * o["k"] * .90; baba[k] = np.array([0, float(lalim(U, o, 0, zm + dz) - U.y(0, zm)) - o["fw"] * .4, dz]) * R
    t = S.get("ngipin", .098)
    for i in range(-3, 4):                                                      # upper row, a gap where a milk tooth fell out
        if i in S.get("bungi", ()):
            continue
        x = i * t; w = t * (.94 if abs(i) < 2 else .86); lg = .20 if abs(i) < 2 else .18
        y = float(U.y(x, zm)) + .062 + .30 * x * x
        H.add(kahon(U.sa_m([x, y + .03, zm - .078 + lg / 2 + .012 * abs(i)]), w * R, .06 * R, lg * R, .018 * R, 3), ivory, "head")
    for i in range(-3, 4):                                                      # lower row: goes down with the jaw
        x = i * t * .86; y = float(U.y(x, zm)) + .075 + .30 * x * x
        H.add(kahon(U.sa_m([x, y + .045, zm - .030 - .055]), t * .80 * R, .055 * R, .11 * R, .016 * R, 3), ivory, "head", keys=baba)
    V, F, UV = bola((0, 0, 0), (.20, .22, .085), 28, 16, 2.4)
    V = V + np.stack([0 * V[:, 0], 0 * V[:, 0], -.022 * np.exp(-(V[:, 0] / .035) ** 2) * (V[:, 2] > 0)], 1)               # the groove in its middle
    dl = {k: v + np.array([0, -o["dila"] * .8, o["dila"] * 1.6]) * R for (k, v), o in zip(baba.items(), BIBIG.values())}
    H.add((U.sa_m(V + [0, float(U.y(0, zm)) + .43, zm - .085]), F, UV), pink, "head", keys=dl)


def kilay(H, U, S, m):
    """The brows: two soft blocks that slide over the forehead."""
    K = U.K; n = 15
    t = np.linspace(0, 1, n)
    for sg, sd in ((1, "Left"), (-1, "Right")):
        x = K["x0"] + (K["x1"] - K["x0"]) * t; z = K["z"] + K["arko"] * np.sin(pi * t ** .85) - K["dulo"] * t ** 2
        hz = K["kapal"] / 2 * np.interp(t, [0, .15, .55, 1], [.86, 1, .92, .50])
        C = np.stack([sg * x, U.y(sg * x, z) - .012, z], 1)
        T = unit(np.gradient(C, axis=0)); up = np.cross(T, [0, -1.0, 0]) * (1 if sg > 0 else -1); up = unit(up * np.sign(up[:, 2:3]))
        V, F, UV = bloke(C * U.R, up, np.broadcast_to([0, -1.0, 0], C.shape), hz * U.R, .042 * U.R, .030 * U.R, seg=4)
        q = np.clip((np.abs(V[:, 0]) / U.R - K["x0"]) / (K["x1"] - K["x0"]), 0, 1)
        inn, out = (1 - q) ** 1.3, q ** 1.2
        z3 = lambda a, b=0.0, c=0.0: np.stack([sg * b * np.ones(len(V)), c * np.ones(len(V)), a * np.ones(len(V))], 1) * U.R  # noqa: E731
        ky = {"browInnerUp": z3(.155 * inn + .02 * out, .0 * inn), "browOuterUp" + sd: z3(.135 * out + .055 * inn + .03 * np.sin(pi * q)), "browDown" + sd: z3(-.150 * inn - .030 * out, -.040 * inn, -.012 * inn)}
        H.add((V + U.c, F, UV), m, "head", lal=.3 + .2 * (sg > 0), keys=ky)


def tenga(H, U, m):
    """Small round ears."""
    for sg in (1, -1):
        V, F, UV = bola((0, 0, 0), (.075, .125, .175), 24, 14, 2.5)
        V = V + np.stack([-sg * .045 * np.exp(-((V[:, 1] + .02) / .055) ** 2 - (V[:, 2] / .085) ** 2) * (V[:, 0] * sg > 0), 0 * V[:, 0], 0 * V[:, 0]], 1)
        c = np.array([sg * (U.a * float(U.liit(-.06)) + .012), .06, -.06])
        H.add((U.sa_m(V * [1, 1, 1] + c), F, UV), m, "head", np.array([5.0, 5, 5]))


def balat_ulo(who, S):
    """The skin of the head with everything that is painted on it. Its map is the place on the head at rest (dako, in R)."""
    M, sk, K = S["mata"], S["balat"], S.get("kunot", ())
    dark = halo(sk, "#4A1A10", .55)

    def b(g):
        x, y, z = g.attr("dako", "Vector").xyz
        ax, front, V = g.abs(x), g.step(y, -.20, -.30), X.V
        L = lambda a, c: g.math("LESS_THAN", a, c)  # noqa: E731
        kal = g.gt(x, 0.0)
        pick = lambda n: g.lerp(kal, bagay(g, n + "R"), bagay(g, n + "L"))  # noqa: E731
        shut, sq, wide, tl, lt = g.clamp(pick("pk")), g.clamp(pick("sk")), g.clamp(pick("lk")), pick("tl"), g.clamp(pick("lt"))
        lh, kn, kg, bl = g.clamp(bagay(g, "lh")), g.clamp(bagay(g, "kn")), g.clamp(bagay(g, "kg")), bagay(g, "bl")
        obj = g.coord()
        # the skin
        k = g.mix(g.noise(obj, 11.0, 2.0) * .30, sk, halo(sk, "#B5452F", .20))
        ch = (ax - .60) * (ax - .60) * 8.0 + (z + .30) * (z + .30) * 13.0
        k = g.mix(g.clamp(g.step(ch, 1.0, 0.0) * (bagay(g, "pm") * .50 + S.get("pisngi", .30) * .62)) * front, k, "#C85A46")
        nose = (x * x + (z - S["ilong"][2]) * (z - S["ilong"][2])) * 46.0
        k = g.mix(g.step(nose, 1.0, 0.0) * (.07 + lh * .28) * front, k, "#D9493A")
        lip = g.attr("lal")
        k = g.mix(g.step(lip, .25, .85) * S["bibig"].get("kulay_lakas", .30), k, S["bibig"].get("kulay", "#B4483F"))
        k = g.mix(g.step(lip, .955, .992), k, halo(sk, "#2A0A08", .78))
        # folds: how deep each one is
        gu = lambda q, w: g.math("EXPONENT", q * q * (-1.0 / (w * w)))  # noqa: E731
        ark = lambda cx, cz, r, w, a0, a1: gu(g.sqrt((ax - cx) * (ax - cx) + (z - cz) * (z - cz)) - r, w) * g.step(g.math("ARCTAN2", z - cz, ax - cx) * 57.3, a0 - 9, a0 + 9) * g.step(g.math("ARCTAN2", z - cz, ax - cx) * 57.3, a1 + 9, a1 - 9)  # noqa: E731
        zb = S["kilay"]["z"]
        fold = (gu(z - zb - .17 + x * x * .10, .012) + gu(z - zb - .25 + x * x * .12, .012) * .8) * g.step(ax, .62, .35) * g.max(kn, .55 if "noo" in K else 0.0)
        fold = fold + gu(ax - .055 - (z - zb) * .10, .012) * g.step(g.abs(z - zb - .01), .15, .05) * kg
        smile = g.max(sq, .0)
        fold = fold + ark(.10, -.46, .40, .020, -14, 52) * g.max(smile * (.20 if S["taas"] < 1.3 else .45), .75 if "pisngi" in K else 0.0)                                # from the nose to the corner of the mouth
        if "bag" in K:
            fold = fold + ark(M["x"], M["z"] + .03, M["a"] * 1.32, .013, -140, -40) * .7
        for i in (-1, 0, 1):                                                    # beside the eye
            a0 = z - M["z"] - i * .055 - (ax - M["x"] - M["a"]) * i * .45
            fold = fold + gu(a0, .009) * g.step(ax, M["x"] + M["a"] + .03, M["x"] + M["a"] + .07) * g.step(ax, M["x"] + M["a"] + .20, M["x"] + M["a"] + .13) * g.max(g.max(sq - .35, 0.0) * 1.1, .65 if "gilid" in K else 0.0)
        fold = g.clamp(fold) * front
        k = g.mix(fold * .42, k, dark)
        # the eyes: p across (outer side +), q up
        a, up, lo = M["a"], M["up"], M["lo"]
        p = ax - M["x"]; q = z - M["z"] - p * M["hilig"]; ur = g.abs(p) / a; u = g.math("MINIMUM", ur, 1.0); us = g.math("MAXIMUM", g.math("MINIMUM", p / a, 1.0), -1.0)
        cu, cl = 1 - g.math("POWER", u, 2.3), 1 - g.math("POWER", u, 2.6)
        ang, sad = g.max(tl, 0.0), g.max(tl * -1.0, 0.0)
        U0 = cu * up * (1 + wide * .34) - (ang * (.5 - us * .5) + sad * (.5 + us * .5)) * cu * up * .95
        L0 = cl * lo * (1 + wide * .10) * -1.0
        Lw = g.lerp(sq * .80, L0, cu * up * .42)
        Up = g.max(U0, Lw + .002)
        shutline = g.lerp(g.clamp(sq * 1.6), cl * lo * -.42, Lw)
        T = g.lerp(shut, Up, g.max(shutline, Lw))
        B = g.lerp(shut, Lw, g.max(shutline, Lw) - .001)
        rim = g.step(ur, 1.0, .985)
        inside = g.step(q - T, .006, -.006) * g.step(q - B, -.006, .006) * rim * front
        gx, gz = bagay(g, "mx") * (a * .46), bagay(g, "mz") * (up * .52)
        sx = g.math("SIGN", x)
        px, pz = sx * p - gx + sx * .018, z - M["z"] - gz - M.get("taas", 0.0)
        r = M["iris"] * g.max(bl, .3); dd = g.sqrt(px * px + pz * pz); t = dd / r
        an = g.math("ARCTAN2", pz, px)
        ray = g.noise(g.vec(g.cos(an) * 5.0, g.sin(an) * 5.0, t * .7), 1.6, 3.0, .7)
        white = g.mix(g.step(u, .55, 1.0) * .55, "#F8F4EC", "#EBC9BC"); white = g.mix(lh * .30, white, "#F2A79C")
        ir = g.mix(g.step(pz / r, .25, -.75), M.get("k1", "#5A2E14"), M.get("k2", "#B06A30")); ir = g.mix(ray * .55, ir, halo(M.get("k1", "#5A2E14"), "#000000", .35))
        ir = g.mix(g.step(t, .74, .98), ir, "#1C0C07")
        ir = g.mix(g.step(t, M["pupil"] + .035, M["pupil"] - .035), ir, "#0A0607")
        eye = g.mix(g.step(t, 1.03, .97), white, ir)
        eye = g.mix(g.step(T - q, .115, .0) * .55, eye, "#4A2A22")              # the shadow of the lid
        eye = g.mix(g.step(q - B, .05, .0) * .16, eye, "#7A4A3A")
        hx, hz = px + r * .34, pz - r * .40
        c1 = g.step(g.sqrt(hx * hx + hz * hz * .8), r * .30, r * .24)
        hx, hz = px - r * .36, pz + r * .36
        c2 = g.step(g.sqrt(hx * hx + hz * hz), r * .15, r * .10) * .75
        pool = g.step(q - B, .058, .030) * lh
        c3 = g.step(g.abs(q - B - .034), .013, .004) * lh * g.step(g.abs(px + .055), .085, .050)
        eye = g.mix(pool * .38, eye, "#DDEBF2")
        shine = g.clamp(c1 + c2 + c3) * inside
        lash_w = M.get("pilik_kapal", .020) + cu * M.get("pilik_kapal", .020) * .7
        lash = g.step(g.abs(q - T - lash_w * .4), lash_w, lash_w * .72) * g.step(ur, 1.05, .99) * front
        low = g.step(g.abs(q - B + .004), .013, .004) * rim * front * .55
        lid = g.step(ur, 1.10, .80) * g.step(q - T, -.01, .02) * g.step(q - T, .13, .05) * front
        k = g.mix(lid * .22, k, dark)
        crease = gu(q - T - .062, .010) * g.step(ur, 1.0, .75) * front * (1 - shut * .8)
        k = g.mix(crease * .45, k, dark)
        k = g.mix(low, k, dark)
        k = g.mix(inside, k, eye)
        k = g.mix(lash, k, "#1A0F0D")
        if M.get("pilik"):                                                      # two lashes at the outer corner, bound to the lid
            for x0, dz, dx, w in ((.74, .115, .085, .017), (.93, .075, .115, .016)):
                x1 = p - a * x0; z1 = q - T - .01; s_ = g.clamp((x1 * dx + z1 * dz) / (dx * dx + dz * dz)); e0, e1 = x1 - s_ * dx, z1 - s_ * dz
                k = g.mix(L(g.sqrt(e0 * e0 + e1 * e1), (1 - s_ * .75) * w) * front, k, "#1A0F0D")
        # a tear on its way down
        zt = g.lerp(lt, M["z"] - lo * .86, -.86); xt = M["x"] + .035 + g.sin(z * 9.0) * .010; go = g.step(lt, .0, .03)
        e0, e1 = ax - xt, z - zt - .020; rb = .058
        dr = g.sqrt(e0 * e0 + e1 * e1 * g.lerp(g.step(e1, -.01, .02), 1.0, .42)) / rb                                     # a drop, longer above
        bola_ = g.sqrt(g.max(1 - dr * dr, 0.0)) * go
        w0 = g.abs(e0) / .021; guhit_ = g.sqrt(g.max(1 - w0 * w0, 0.0)) * g.step(z, M["z"] - lo * .78, M["z"] - lo * .88) * g.step(e1, .0, .05) * go
        tub = g.max(bola_, guhit_ * .34) * front * (1 - inside); tear = g.step(tub, .02, .22)
        k = g.mix(tear * .16, k, "#FFF4EA")
        k = g.mix(g.step(bola_, .05, .45) * g.step(bola_, .80, .45) * g.step(e1 * -1.0, -.03, .04) * front * .40, k, "#FFFFFF")          # light gathers at the lower edge
        h0, h1 = e0 + .018, e1 - .022; shine = g.max(shine, g.step(g.sqrt(h0 * h0 + h1 * h1), .017, .010) * go * front * (1 - inside))
        k = g.mix(shine, k, "#FFFFFF")
        wet = g.max(inside, tear)
        hgt = (1 - inside) * .9 + lash * .5 - fold * .8 + tub * 2.2
        n = g.bump(hgt, .75, .0032, g.bump(g.noise(obj, 520.0, 2.0), .05, .0006))
        ro = g.lerp(wet, .50 + g.noise(obj, 60.0, 2.0) * .08, .05)
        pbr(g, k, ro, n, sss=.15 * (1 - inside), spec=.5, emit="#FFFFFF", glow=shine * .85)
    X.shader("L_ulo_" + who, sk, b)
    return D.materials[X.M["L_ulo_" + who]]


# --- hair ---------------------------------------------------------------------------------------------------------------------------------

def takip(H, U, lo, m, puff=.07, seg=132, n=26, kapal=.55, alon=0.0, gulo=0.0):
    """Hair as one skin over the head: lo(az) its lower edge (el in degrees), puff how thick; alon: the depth of combed waves."""
    az = np.linspace(-180, 180, seg, endpoint=False)
    E = np.asarray(lo(az), float)
    t = np.linspace(0, 1, n)[1:, None]
    el = 90 - t * (90 - E)
    d = U.dir(np.broadcast_to(az, el.shape), el)
    th = puff * (1 - (1 - kapal) * t ** 6) + alon * np.sin(np.radians(az) * 34 + el * .05) * (.3 + .7 * t)
    P = U.sa(d) + d * th[..., None]
    lip = U.sa(U.dir(az, E - 1.5)) + U.dir(az, E - 1.5) * (puff * kapal * .45)
    inn = U.sa(U.dir(az, E + 2.0)) * .995
    V = np.concatenate([[U.sa(U.dir(0, 90)) + [0, 0, puff]], P.reshape(-1, 3), lip, inn, [[0, 0, 0]]])
    F = balot(n - 1 + 2, seg)
    u = np.concatenate([[0], np.tile(np.radians(az) * U.R * .9, n + 1), [0]]); v = np.concatenate([[0], np.repeat(np.linspace(0, .3, n + 1), seg), [.3]])
    H.add((U.sa_m(V), F, [tuple((u[i], v[i]) for i in f) for f in F]), m, "head", lal=.5)


def hibla(H, U, m, az, el, tip, w=.30, t=.15, haba=.42, tulis=.22, kurba=.35, lubog=.05, lal=0.0, k=10, paikot=0.0):
    """One thick lock: it leaves the head at (az, el), bends towards tip (a direction) and is haba long. w wide, t thick (in R)."""
    d = U.dir(az, el); p0 = U.sa(d); n = unit(d * [1, 1, 1]); tip = unit(tip)
    p0 = p0 - n * lubog
    p1 = p0 + unit(n * (1 - kurba) + tip * kurba) * haba * .5
    p2 = p1 + unit(tip) * haba * .55
    C = bezier([p0, p1, p2], k); T = unit(np.gradient(C, axis=0))
    side = unit(np.cross(T, np.broadcast_to(n + tip * .001, T.shape))); s0 = side[0]
    side = unit(np.where((np.abs(side @ s0) < .2)[:, None], s0, side)); th = np.cross(side, T)
    if paikot:
        a = np.radians(paikot); side, th = side * math.cos(a) + th * math.sin(a), th * math.cos(a) - side * math.sin(a)
    s = np.linspace(0, 1, k)
    hw, ht = w / 2 * (1 - (1 - tulis) * s ** 1.7), t / 2 * (1 - .62 * s ** 1.6)
    H.add(bloke(U.sa_m(C), side, th, hw * U.R, ht * U.R, np.minimum(hw, ht) * .72 * U.R, seg=3, cap=3), m, "head", lal=lal)


def suklay(H, U, m, pts, w=.42, t=.17, tulis=.16, lal=.5, k=15, ikot=0.0):
    """A combed lock: it follows the head through pts, places as (az, el, how far above the head), like wet clay pulled with a finger."""
    c = bezier([np.array(p, float) for p in pts], k); P = U.sa(U.dir(c[:, 0], c[:, 1])); N = U.tayo(P)
    for _ in range(3):                                                          # the edges of the block head are softened under the hair
        N[1:-1] = unit(N[:-2] + 2 * N[1:-1] + N[2:])
    Q = P + N * c[:, 2:3]; T = unit(np.gradient(Q, axis=0)); side = unit(np.cross(T, N)); th = np.cross(side, T); s = np.linspace(0, 1, k)
    if ikot:
        a = np.radians(ikot) * s[:, None]; side, th = side * np.cos(a) + th * np.sin(a), th * np.cos(a) - side * np.sin(a)
    hw = w / 2 * np.interp(s, [0, .22, .55, .80, 1], [.62, .96, 1.0, .72, tulis]); ht = t / 2 * np.interp(s, [0, .25, .65, 1], [.70, 1.0, .92, .34])
    H.add(bloke(U.sa_m(Q), side, th, hw * U.R, ht * U.R, np.minimum(hw, ht) * .80 * U.R, seg=4, cap=4), m, "head", lal=lal)


def buhok(H, U, S, uri):
    R = U.R; rng = np.random.default_rng(sum(map(ord, uri)) + 3); h = S["buhok"]; m = buhok_mat(h, S.get("uban"))
    r = lambda a, b: float(rng.uniform(a, b))  # noqa: E731
    if uri == "tusok":                                                          # Buboy: a mop that nobody has combed today
        takip(H, U, lambda a: np.interp(np.abs(a), [0, 44, 58, 70, 80, 92, 104, 140, 180], [56, 52, 32, 10, 5, 17, 13, -18, -24]), m, .085)
        for a in (92, 116, 140, 164, -172, -148, -124, -100):                  # sides and back
            e = 14 if abs(a) < 108 else -22; suklay(H, U, m, [(a, 80, .03), (a, 58, .17), (a + 2, 26 if e < 0 else 38, .17), (a + r(-5, 5), e + r(-4, 4), .05)], .50, .19, .22, r(0, 1))
        for a, e in ((66, 14), (-66, 14)): suklay(H, U, m, [(a, 78, .04), (a, 58, .18), (a, 40, .17), (a + 3 * np.sign(a), e, .035)], .46, .17, .20, r(0, 1))
        for a, da, e, w in ((-54, 4, 27, .40), (-40, 8, 37, .40), (-24, 8, 33, .42), (-8, 9, 40, .42), (9, 9, 34, .44), (25, 9, 40, .40), (40, 7, 31, .42), (54, 3, 25, .38)):      # the fringe leans to his left
            suklay(H, U, m, [(a - 6, 80, .05), (a, 64, .19), (a + da * .5, 47, .20), (a + da, 42, .14), (a + da * 1.6, e, .055)], w, .18, .14, r(0, 1), ikot=6)
        for a, e, up, dx in ((-62, 60, .34, -8), (-34, 63, .42, 10), (-4, 62, .46, 14), (26, 63, .40, 14), (58, 60, .38, 10), (92, 62, .36, 8), (130, 62, .38, 6), (168, 62, .36, 6), (-150, 62, .38, -6), (-108, 62, .36, -8),
                             (-50, 74, .50, 14), (10, 75, .58, 24), (70, 74, .50, 16), (130, 74, .46, 10), (-170, 74, .48, 10), (-110, 74, .46, 6), (30, 87, .56, 30)):       # what stands up, each lock its own way
            suklay(H, U, m, [(a, min(e + 9, 89), .02), (a, e + 6, up * .55), (a + dx * .5, e + 1, up * .85), (a + dx, e - 7, up + r(-.04, .05))], .40, .22, .10, r(0, 1), ikot=r(-16, 16))
    elif uri == "ayos":                                                         # Buboy grown: the same hair, cut and combed up to one side
        takip(H, U, lambda a: np.interp(np.abs(a), [0, 46, 60, 76, 88, 102, 140, 180], [44, 43, 30, 2, -4, 10, -18, -24]), buhok_mat(halo(h, "#5C4C44", .22)), .032)
        for a in (100, 128, 156, -176, -148, -120, -96): suklay(H, U, m, [(a, 82, .03), (a, 64, .16), (a, 48, .14), (a, 38 + r(-3, 3), .03)], .52, .17, .26, r(0, 1))
        for a in (70, -70): suklay(H, U, m, [(a, 80, .03), (a, 62, .15), (a, 48, .12), (a, 40, .03)], .50, .15, .26, r(0, 1))
        for a in (-55, -41, -28, -14, 0, 14, 28, 41, 55):                       # from the hairline up and back, a little to his left
            q = 1 - abs(a) / 90; suklay(H, U, m, [(a - 1, 41 + 2 * (abs(a) > 45), .015), (a, 49, .10 + .16 * q), (a + 3, 60, .16 + .22 * q), (a + 12, 74, .20 + .12 * q), (a + 26, 86, .10)], .42, .18, .34, r(0, 1), ikot=-8)
        for a, da in ((70, 14), (105, 14), (140, 10), (175, 10), (-150, -10), (-112, -14), (-76, -14)): suklay(H, U, m, [(a, 88, .10), (a, 74, .20), (a + da * .5, 62, .20), (a + da, 50, .08)], .48, .18, .24, r(0, 1))
    elif uri in ("rolyo", "pusod"):                                             # Nanay: combed back; young with pink rollers, old with a bun
        takip(H, U, lambda a: np.interp(np.abs(a), [0, 10, 36, 56, 74, 90, 110, 140, 180], [43, 43, 40, 30, 4, -12, 0, -26, -32]), m, .085, alon=.010)
        if uri == "rolyo":
            pink, net = plastik("#FF6FAE", .30), plastik("#FF9CC8", .35)

            def rolyo(c, ax_, rr=.150, L=.52):
                c, ax_ = np.asarray(c, float), unit(ax_); a = unit(np.cross(ax_, [0.13, .2, 1.0])); b_ = np.cross(ax_, a); q = np.linspace(-.5, .5, 25)
                H.add(tubo(U.sa_m(c + ax_ * (q * L)[:, None]), rr * .80 * R, 24), net, "head")
                for i in range(7):                                              # ribs round it
                    th = np.linspace(0, 2 * pi, 25); H.add(tubo(U.sa_m(c + ax_ * ((i - 3) / 6.6 * L) + rr * .84 * (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b_)), .020 * R, 6), pink, "head")
                for j in range(10):                                             # bars along it
                    th = j * 2 * pi / 10; o = rr * .86 * (math.cos(th) * a + math.sin(th) * b_); H.add(tubo(U.sa_m([c + o - ax_ * L * .49, c + o + ax_ * L * .49]), .017 * R, 6), pink, "head")
                th = np.linspace(-.35, 2 * pi - 1.1, 40)                        # the hair wound round its middle
                C = U.sa_m(c + (rr * 1.02 + .012 * np.linspace(0, 1, 40))[:, None] * (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b_)); T = unit(np.gradient(C, axis=0))
                H.add(bloke(C, np.broadcast_to(ax_, C.shape), np.cross(T, ax_), L * .27 * R, .045 * R, .030 * R, seg=3), m, "head", lal=r(0, 1))
            for z_, y_, L in ((1.20, -.46, .62), (1.27, -.04, .66), (1.20, .40, .62)):
                rolyo((0, y_, z_ - (1 - U.h)), (1, .02, 0), L=L)
            for sg in (1, -1):
                rolyo((sg * .72, -.28, 1.03 - (1 - U.h)), (sg * .16, 1, -.05), .135, .50); rolyo((sg * .72, .34, 1.02 - (1 - U.h)), (-sg * .10, 1, .02), .135, .50)
                rolyo((sg * 1.10, .30, .62), (0, .12, 1), .125, .46)
        else:
            c = np.array([0, .62, 1.02]); V, F, UV = bola((0, 0, 0), (.38, .34, .34), 30, 18, 2.4); H.add((U.sa_m(V + c), F, [tuple((V[i, 0] * R * 1.2, V[i, 2] * R * 1.2) for i in f) for f in F]), m, "head", lal=.8)
            th = np.linspace(0, 2 * pi, 33); H.add(tubo(U.sa_m(c * [1, .93, .93] + np.stack([.27 * np.sin(th), .22 * np.cos(th) * .7, .16 * np.cos(th)], 1)), .035 * R, 8), plastik("#B8437A"), "head")
        for sg, hb in ((1, .30), (-1, .36)):                                    # loose strands
            q = U.sa(U.dir(sg * 58, 30)) + np.array([0, -.02, 0]); H.add(tubo(U.sa_m(bezier([q, q + [sg * .12, -.12, .02], q + [sg * .10, -.10, -hb]], 12)), np.linspace(.014, .005, 12) * R, 6), m, "head", lal=.2)
    elif uri == "bunot":                                                        # a friend: a round cap of short hair
        takip(H, U, lambda a: np.interp(np.abs(a), [0, 40, 58, 74, 90, 104, 140, 180], [44, 41, 22, 0, -8, 8, -22, -28]), m, .080, alon=.016)
    elif uri == "tirintas":                                                     # a friend: two braids and a full fringe
        takip(H, U, lambda a: np.interp(np.abs(a), [0, 4, 40, 60, 78, 92, 104, 140, 180], [50, 48, 38, 20, -8, -14, 2, -24, -30]), m, .070, alon=.008)
        for i, a in enumerate((-46, -28, -10, 8, 26, 44)): suklay(H, U, m, [(a, 80, .03), (a, 62, .15), (a, 47, .16), (a + 1, 41, .12), (a + 2, 32 + 2 * (i % 2), .05)], .40, .15, .34, r(0, 1))
        for sg in (1, -1):
            for i in range(6):                                                  # a braid: two rows of beads that lean on each other
                c = np.array([sg * (1.10 + .03 * i), .12 + .01 * i, -.02 - .175 * i]); q = .165 - .010 * i
                for d_ in (1, -1):
                    V, F, UV = bola((0, 0, 0), (q * .78, q * .92, q * .82), 18, 12, 2.2); V = V @ np.array([[math.cos(.5), 0, d_ * math.sin(.5)], [0, 1, 0], [-d_ * math.sin(.5), 0, math.cos(.5)]])
                    H.add((U.sa_m(V + c + [d_ * q * .48, 0, d_ * .040]), F, UV), m, "head", lal=.15 * i)
            H.add(bola(U.sa_m([sg * 1.28, .19, -1.10]), .095 * R, 18, 12), plastik("#FFC414"), "head"); H.add(bola(U.sa_m([sg * 1.29, .19, -1.26]), (.085 * R, .085 * R, .13 * R), 16, 10), m, "head", lal=.9)


# --- the body -----------------------------------------------------------------------------------------------------------------------------

SPINE = ("root", "spine05", "spine04", "spine03", "spine02", "spine01")


def kalansay(S):
    """The bones, from a few measures: taas (height), R, balakang (height of the hips), dibdib (half width, half depth), braso (half thickness, upper
    arm, forearm), kamay (length), hita (half thickness), paa (half width, length)."""
    top, R = S["taas"], S["R"]
    chin = top - 2 * S["ulo"]["h"] * R; zt = chin - S.get("leeg", .012); zh = S["balakang"]
    bx, by = S["dibdib"]; k, la, lf = S["braso"]; kh = S["hita"]; pw, pl = S["paa"]; lk = S["kamay"]
    xs, zs = bx + k * .98, zt - k * 1.04; xh = S.get("agwat", kh * 1.06); za = S.get("bukung", .055); zk = za + (zh - za) * .49
    b = {}

    def put(n, p, h, t):
        b[n] = [p, [float(q) for q in h], [float(q) for q in t]]
    put("root", None, (0, 0, zh), (0, 0, zh + .012))
    zz = np.interp([0, .13, .27, .42, .68, 1.0], [0, 1], [zh + .012, zt])
    for i, n in enumerate(SPINE[1:]):
        put(n, SPINE[i], (0, 0, zz[i]), (0, 0, zz[i + 1]))
    zz = np.linspace(zt, chin, 4)
    for i in range(3):
        put(f"neck0{i + 1}", "spine01" if i == 0 else f"neck0{i}", (0, 0, zz[i]), (0, 0, zz[i + 1]))
    put("head", "neck03", (0, 0, chin), (0, 0, top))
    for s, g in (("L", 1), ("R", -1)):
        put("pelvis." + s, "root", (0, 0, zh), (g * xh, 0, zh))
        put("upperleg01." + s, "pelvis." + s, (g * xh, 0, zh), (g * xh, 0, zh - .06)); put("upperleg02." + s, "upperleg01." + s, (g * xh, 0, zh - .06), (g * xh, 0, zk))
        zm = (zk + za) / 2; put("lowerleg01." + s, "upperleg02." + s, (g * xh, 0, zk), (g * xh, 0, zm)); put("lowerleg02." + s, "lowerleg01." + s, (g * xh, 0, zm), (g * xh, 0, za))
        put("foot." + s, "lowerleg02." + s, (g * xh, 0, za), (g * xh, -.52 * pl, .022)); put("toe1-1." + s, "foot." + s, (g * xh, -.52 * pl, .020), (g * xh, -.76 * pl, .018))
        put("clavicle." + s, "spine01", (g * bx * .2, 0, zs), (g * bx * .75, 0, zs)); put("shoulder01." + s, "clavicle." + s, (g * bx * .75, 0, zs), (g * xs, 0, zs))
        ze, zw = zs - la, zs - la - lf
        put("upperarm01." + s, "shoulder01." + s, (g * xs, 0, zs), (g * xs, 0, zs - la * .4)); put("upperarm02." + s, "upperarm01." + s, (g * xs, 0, zs - la * .4), (g * xs, 0, ze))
        put("lowerarm01." + s, "upperarm02." + s, (g * xs, 0, ze), (g * xs, 0, ze - lf / 2)); put("lowerarm02." + s, "lowerarm01." + s, (g * xs, 0, ze - lf / 2), (g * xs, 0, zw))
        put("wrist." + s, "lowerarm02." + s, (g * xs, 0, zw), (g * xs, 0, zw - lk * .22))
        hw, lp, xp = S["palad"][0], lk * .54, g * xs
        for i, (yy, ln) in enumerate(((-.75, .92), (-.25, 1.0), (.25, .95), (.75, .80))):
            y0 = yy * hw; put(f"metacarpal{i + 1}." + s, "wrist." + s, (xp, y0 * .7, zw - lk * .22), (xp, y0, zw - lp)); z0 = zw - lp
            for j, (p, q) in enumerate(((0, .42), (.42, .74), (.74, 1.0))):
                L = lk * .46 * ln; put(f"finger{i + 2}-{j + 1}." + s, f"metacarpal{i + 1}." + s if j == 0 else f"finger{i + 2}-{j}." + s, (xp, y0, z0 - L * p), (xp, y0, z0 - L * q))
        a = np.array([xp - g * .010, -hw * .72, zw - lk * .20]); d = unit(np.array([-g * .20, -.70, -.68])); L = lk * .44
        for j, (p, q) in enumerate(((0, .40), (.40, .72), (.72, 1.0))):
            put(f"finger1-{j + 1}." + s, "wrist." + s if j == 0 else f"finger1-{j}." + s, a + d * L * p, a + d * L * q)
    return b, dict(chin=chin, top=top, zt=zt, zh=zh, zk=zk, za=za, xs=xs, zs=zs, xh=xh, ze=zs - la, zw=zs - la - lf)


def gulugod(b, z):
    """Weights along the back for points at the height z."""
    z = np.atleast_1d(np.asarray(z, float)); m = np.array([b["spine05"][1][2] - .015] + [(b[n][1][2] + b[n][2][2]) / 2 for n in SPINE[1:]])
    return {n: np.interp(z, m, np.eye(len(m))[i]) for i, n in enumerate(SPINE)}


def dugtong(z, zj, zona, a, b):
    """Two bones share the skin round a joint at the height zj."""
    t = lambot(zj + zona, zj - zona, z)
    return {a: 1 - t, b: t}


def linya(*pts, n=.018, siksik=()):
    """Heights from the first to the last, about n apart, closer round the heights in siksik."""
    z = list(np.linspace(pts[0], pts[-1], max(3, int(abs(pts[-1] - pts[0]) / n) + 1)))
    for c, w in siksik:
        z += list(np.linspace(c - w, c + w, 11))
    lo, hi = min(pts), max(pts); z = sorted({round(q, 5) for q in z if lo <= q <= hi}, reverse=pts[0] > pts[-1])
    out = [z[0]]
    for q in z[1:]:
        if abs(q - out[-1]) > .0025:
            out.append(q)
    return np.array(out)


def poste(x, y, z):
    return np.stack([np.full(len(z), float(x)), np.full(len(z), float(y)), z], 1)


def katawan(H, S, b, J):
    """Trunk, neck, arms, legs, hands and feet, and the clothes over them."""
    sk = balat(S["balat"]); bx, by = S["dibdib"]; k, la, lf = S["braso"]; kh = S["hita"]; ex, ey = (1, 0, 0), (0, 1, 0)
    zt, zh, xs, xh = J["zt"], J["zh"], J["xs"], J["xh"]
    ib, ibaba = S["itaas"], S["ibaba"]
    wx = S.get("baywang", .94); ty = S.get("tiyan", 0.0)
    # the neck
    z = linya(zt - .03, J["chin"] + .05, n=.012); H.add(bloke(poste(0, .01, z), ex, ey, .30 * S["R"], .30 * S["R"], .16 * S["R"]), sk, "neck02")
    # the trunk, in the cloth of the shirt
    z = linya(zh - .035, zt, n=.016); t = (z - z[0]) / (z[-1] - z[0])
    hx = bx * np.interp(t, [0, .10, .40, .75, 1], [1.02 * wx + .02, wx + .02, wx, .985, 1.0]); hy = by * np.interp(t, [0, .35, .75, 1], [1.0, .97, 1.0, .96])
    belly = lambda P, q: P + np.stack([0 * P[..., 0], -np.maximum(-P[..., 1], 0) / by * ty * np.exp(-((np.asarray(q)[:, None] - .32) / .26) ** 2)], -1)  # noqa: E731
    V, F, UV = bloke(poste(0, 0, z), ex, ey, hx, hy, min(.052, by * .52), end=(.006, by * .42), nx=7, ny=3, alon=belly)
    mt = tela(ib[1], ib[2] if len(ib) > 2 else None, ib[0] if ib[0] in ("guhit", "bulaklak", "tuldok") else "plain") if ib[0] != "sando" else sando_mat(ib[1], S["balat"], S)
    hem = np.clip(1 - (V[:, 2] - z[0]) / .020, 0, 1) if ibaba[0] != "palda" else 0.0
    H.add((V, F, UV), mt, gulugod(b, V[:, 2]), (V - [0, 0, zt]) / [bx, by, 1.0], hem)
    if ibaba[0] != "palda":                                                     # the shirt's lower edge hangs over the shorts
        zz = linya(zh + .030, zh - .040, n=.012); V, F, UV = bloke(poste(0, 0, zz), ex, ey, bx * (1.02 * wx + .02) + .007 + .004 * np.linspace(0, 1, len(zz)), by * 1.0 + .009 + .004 * np.linspace(0, 1, len(zz)), min(.056, by * .55), end=(.006, None), bukas=(False, True), nx=7, ny=3,
                         alon=lambda P, q: P * (1 + .010 * np.asarray(q)[:, None] * np.sin(np.arctan2(P[..., 1], P[..., 0]) * 9))[..., None])
        H.add((V, F, UV), mt, {"root": .6, "spine05": .4}, (V - [0, 0, zt]) / [bx, by, 1.0], np.clip((zz[0] - V[:, 2]) / (zz[0] - zz[-1]) * 1.12, 0, 1))
    if ib[0] != "sando":                                                        # a collar ring round the neck
        a = np.linspace(0, 2 * pi, 49); r0 = .40 * S["R"]; sq = lambda v: np.sign(v) * np.abs(v) ** .62  # noqa: E731
        H.add(tubo(np.stack([r0 * 1.10 * sq(np.cos(a)), r0 * .98 * sq(np.sin(a)) - .004, np.full(49, zt + .001) - .010 * np.maximum(-np.sin(a), 0) ** 2], 1), .0085, 8), tela(ib[3] if len(ib) > 3 else halo(ib[1], "#000000", .18), None, "plain", False), "spine01")
    for sd, g in (("L", 1), ("R", -1)):
        up, lo, x = "upperarm01." + sd, "lowerarm01." + sd, g * xs
        # the arm: one block that bends at the elbow
        z = linya(J["zs"] + k * .98, J["zw"] - .004, n=.02, siksik=((J["ze"], k * 1.2),)); th = np.interp(z, [J["zw"], J["ze"], J["zs"]], [.86, .97, .97]) * k
        V, F, UV = bloke(poste(x, 0, z), ex, ey, th, th, th * .50, end=(k * .62, k * .30)); H.add((V, F, UV), sk, dugtong(V[:, 2], J["ze"], k * .95, up, lo))
        if ib[0] != "sando":                                                    # the sleeve
            zz = linya(J["zs"] + k * 1.06, J["zs"] - la * S.get("manggas", .52), n=.014); q = np.linspace(0, 1, len(zz)); pf = S.get("puff", 0.0) * np.sin(pi * q ** .8)
            V, F, UV = bloke(poste(x, 0, zz), ex, ey, k * 1.10 + .003 + pf + .003 * q, k * 1.10 + .003 + pf + .003 * q, k * .58, end=(k * .66, None), bukas=(False, True)); H.add((V, F, UV), mt, up, (V - [0, 0, zt]) / [bx, by, 1.0], np.clip((zz[0] - V[:, 2]) / (zz[0] - zz[-1]) * 1.10 - .06, 0, 1) ** 3)
        kamay(H, S, b, sd, g, sk)
        # the leg
        th, sh = "upperleg01." + sd, "lowerleg01." + sd; x = g * xh
        z = linya(zh + .01, J["za"] - .018, n=.022, siksik=((J["zk"], kh * 1.15),)); w = np.interp(z, [J["za"], J["zk"], zh], [.84, .94, 1.0]) * kh
        V, F, UV = bloke(poste(x, 0, z), ex, ey, w, w, w * .48, end=(kh * .5, .012)); H.add((V, F, UV), sk, dugtong(V[:, 2], J["zk"], kh * .95, th, sh))
        paa(H, S, b, sd, g, sk, J)
        if ibaba[0] in ("shorts", "pantalon"):
            m2 = tela(ibaba[1], ibaba[2] if len(ibaba) > 2 else None, "maong" if len(ibaba) > 2 else "plain"); dulo = zh - (zh - J["zk"]) * S.get("haba", .80) if ibaba[0] == "shorts" else J["za"] + .012
            zz = linya(zh + .02, dulo, n=.016, siksik=((J["zk"], kh * 1.2),) if ibaba[0] == "pantalon" else ()); q = np.linspace(0, 1, len(zz)); w = kh + .010 + .010 * q * (ibaba[0] == "shorts")
            V, F, UV = bloke(poste(x, 0, zz), ex, ey, w, w + .004, kh * .52, end=(.02, None), bukas=(False, True)); t0 = np.clip((zz[0] - V[:, 2]) / (zz[0] - zz[-1]) * 1.05 - .03, 0, 1) ** 6
            if ibaba[0] == "shorts":
                e = lambot(zh + .02, zh - .06, V[:, 2]); H.add((V, F, UV), m2, {"root": .5 * (1 - e), th: 1 - .5 * (1 - e)}, None, t0)
            else:
                H.add((V, F, UV), m2, dugtong(V[:, 2], J["zk"], kh * .95, th, sh), None, t0)
    if ibaba[0] in ("shorts", "pantalon"):
        zz = linya(zh + .012, zh - kh * .95, n=.014); V, F, UV = bloke(poste(0, 0, zz), ex, ey, bx * (1.02 * wx) + .004, by + .003, min(.05, by * .5), end=(.01, .035), nx=5, ny=2); H.add((V, F, UV), m2, "root")
    if ibaba[0] == "palda":
        palda(H, S, b, J, mt)


def sando_mat(h, sk, S):
    """An undershirt painted on the trunk: skin shows at neck and shoulders; the edge has a sewn rim and stands up a little."""
    def b(g):
        x, y, z = g.attr("dako", "Vector").xyz; ax = g.abs(x); fr = g.step(y, .1, -.1)
        deep = g.lerp(fr, .075, S.get("leeg_lalim", .105))
        a, c = ax / .44, g.max(.020 - z, 0.0) / deep; dn = (g.sqrt(a * a + c * c) - 1) * .044
        a, c = g.max(1.12 - ax, 0.0) / .36, g.max(.03 - z, 0.0) / .165; da = (g.sqrt(a * a + c * c) - 1) * .046
        d = g.min(dn, da); on = g.step(d, -.0012, .0012)
        obj = g.coord(); kb = g.mix(g.noise(obj, 9.0, 2.0) * .35, sk, halo(sk, "#B5452F", .22))
        kt = g.mix(g.noise(obj, 5.0, 3.0) * .45, h, halo(h, "#000000", .14))
        kt = g.mix(g.step(d, .0105, .0095), kt, halo(h, "#FFFFFF", .55)); kt = g.mix(g.step(g.abs(d - .0100), .0016, .0006), kt, halo(h, "#000000", .30))
        lal = g.attr("lal"); u, v, _ = g.uv().xyz
        kt = g.mix(g.step(g.abs(lal - .5), .10, .02) * g.step(g.abs(g.fract(u / .0095) - .5), .36, .30), kt, halo(h, "#000000", .35))
        rib = g.sin(u * 2 * pi / .0075) * .12 * on
        n = g.bump(on + rib, .60, .0030, hibla_ng_tela(g, .25))
        pbr(g, g.mix(on, kb, kt), g.lerp(on, .52, .84), n, sheen=on * .25, spec=.35, sss=.12 * (1 - on))
    return gawa(f"sando_{h}_{sk}", h, b)


def palda(H, S, b, J, mt):
    """The lower part of a duster: wide, with soft folds; it goes with the legs."""
    bx, by = S["dibdib"]; zh, zt = J["zh"], J["zt"]; dulo = S.get("laylay", J["zk"] - .06); L = zh + .12 - dulo
    zz = linya(zh + .12, dulo, n=.016); q = (zz[0] - zz) / L; wx = S.get("baywang", .94)
    hx = bx * (wx + .03) + .004 + S.get("lapad", .055) * lambot(0, 1, q) ** .9; hy = by + .004 + S.get("lapad", .055) * .95 * lambot(0, 1, q) ** .9 + S.get("tiyan", 0) * .7

    def fold(P, t):
        a = np.arctan2(P[..., 1], P[..., 0]); t = np.asarray(t)[:, None]
        w = np.sin(a * 13 + 1.1 * np.sin(a * 3 + .7)) * .60 + .40 * np.sin(a * 7 + 2.1)
        return P * (1 + .060 * t ** 1.3 * w)[..., None]
    V, F, UV = bloke(poste(0, 0, zz), (1, 0, 0), (0, 1, 0), hx, hy, .055 + .03 * q, end=(.01, None), bukas=(False, True), nx=26, ny=14, seg=6, alon=fold, kapal=.005)
    t = np.clip((zz[0] - V[:, 2]) / L, 0, 1); leg = .90 * lambot(.24, .72, t); lf = lambot(-.75, .75, V[:, 0] / bx)
    loob = [bool((np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[:2] @ V[list(f)].mean(0)[:2]) > 1e-9 or V[list(f)][:, 2].max() < zz[0] - .02 and np.ptp(V[list(f)][:, 2]) < .004) for f in F]      # what one sees from below is plain and dark
    for m, q_ in ((mt, False), (tela(halo(S["itaas"][1], "#000000", .55), None, "plain", False), True)): H.add((V, [f for f, i in zip(F, loob) if i == q_], [u for u, i in zip(UV, loob) if i == q_]), m, {"root": 1 - leg, "upperleg01.L": leg * lf, "upperleg01.R": leg * (1 - lf)}, None, np.clip(t * 1.03 - .02, 0, 1) ** 14)
    if S.get("bulsa", True):                                                    # two pockets
        m = tela(halo(S["itaas"][1], "#000000", .10), S["itaas"][2], "bulaklak")
        for g in (1, -1):
            c = np.array([g * bx * .52, -(by + .012 + S.get("tiyan", 0) * .8), zh - .02]); V, F, UV = kahon(c, bx * .58, .012, .085, .010); t = np.clip((zz[0] - V[:, 2]) / L, 0, 1); leg = .90 * lambot(.24, .72, t); lf = lambot(-.75, .75, V[:, 0] / bx)
            V[:, 1] -= S.get("lapad", .055) * .9 * lambot(0, 1, t) ** .9; H.add((V, F, UV), m, {"root": 1 - leg, "upperleg01.L": leg * lf, "upperleg01.R": leg * (1 - lf)}, None, np.where(V[:, 2] > c[2] + .030, .82, 0))


def kamay(H, S, b, sd, g, sk):
    """A hand of blocks: palm, four fingers, a thumb. It hangs with the palm to the thigh."""
    P = lambda n, tail=False: np.array(b[f"{n}.{sd}"][2 if tail else 1])  # noqa: E731
    hw, ht = S["palad"]; w = P("wrist"); lk = S["kamay"]; lp = lk * .54
    z = linya(w[2] + .012, w[2] - lp - .006, n=.012); q = (z[0] - z) / (z[0] - z[-1])
    V, F, UV = bloke(poste(w[0], 0, z), (1, 0, 0), (0, 1, 0), ht * np.interp(q, [0, .3, 1], [.86, 1.05, .95]), hw * np.interp(q, [0, .35, 1], [.80, 1.0, 1.0]), ht * .62, end=(ht * .6, ht * .5)); H.add((V, F, UV), sk, "wrist." + sd)
    fw = hw / 4
    for i in range(2, 6):
        a, e = P(f"finger{i}-1"), P(f"finger{i}-3", True); L = a[2] - e[2]; z = linya(a[2] + fw * 1.1, e[2], n=.006); tp = np.interp((a[2] - z) / L, [0, 1], [1.0, .88])
        V, F, UV = bloke(poste(a[0], a[1], z), (1, 0, 0), (0, 1, 0), ht * .84 * tp, fw * .985 * tp, fw * .62, end=(fw * .5, fw * .85))
        z2, z3 = P(f"finger{i}-2")[2], P(f"finger{i}-3")[2]; t1, t2, t3 = (lambot(q_ + fw * .8, q_ - fw * .8, V[:, 2]) for q_ in (a[2], z2, z3))
        H.add((V, F, UV), sk, {"wrist." + sd: 1 - t1, f"finger{i}-1.{sd}": t1 * (1 - t2), f"finger{i}-2.{sd}": t2 * (1 - t3), f"finger{i}-3.{sd}": t3})
    a, e = P("finger1-1"), P("finger1-3", True); d = unit(e - a); s = np.linspace(-.35, 1.0, 16); C = a + (e - a) * s[:, None]; n_ = np.array([1.0, 0, 0]); n_ = unit(n_ - d * (n_ @ d)); c = np.cross(d, n_)
    tp = np.interp(s, [-.35, 0, .6, 1], [.9, 1.12, 1.10, .95]); V, F, UV = bloke(C, n_, c, ht * .78 * tp, fw * 1.12 * tp, fw * .66, end=(fw * .6, fw * .95)); s = (V - a) @ d / np.linalg.norm(e - a)
    t1, t2, t3 = lambot(-.25, .10, s), lambot(.28, .52, s), lambot(.60, .84, s); H.add((V, F, UV), sk, {"wrist." + sd: 1 - t1, f"finger1-1.{sd}": t1 * (1 - t2), f"finger1-2.{sd}": t2 * (1 - t3), f"finger1-3.{sd}": t3})


def paa(H, S, b, sd, g, sk, J):
    """A bare foot: a block with five toes."""
    pw, pl = S["paa"]; x = g * J["xh"]; za = J["za"]; y = np.linspace(.26 * pl, -.60 * pl, 16); q = (y[0] - y) / (y[0] - y[-1])
    top = np.interp(q, [0, .30, .60, 1], [za * .92, za * 1.10, za * .84, za * .56]); hz = top / 2; w = pw * np.interp(q, [0, .25, .7, 1], [.74, .84, 1.0, .98])
    C = np.stack([np.full(16, x), y, hz + .001], 1); V, F, UV = bloke(C, (1, 0, 0), (0, 0, 1), w, hz, np.minimum(w, hz) * .62, end=(.018, .008)); bl = lambot(-.44 * pl, -.60 * pl, V[:, 1])
    H.add((V, F, UV), sk, {"foot." + sd: 1 - bl, "toe1-1." + sd: bl})
    ws = np.array([.30, .20, .185, .17, .145]) * 2 * pw                         # the big toe is on the inner side
    pos = np.cumsum(np.concatenate([[0], ws])); ln = np.array([.17, .165, .150, .128, .100]) * pl
    for i in range(5):
        cx = x + (-g) * (pw - (pos[i] + ws[i] / 2)); h = za * (.52 - .035 * i) * (1.10 if i == 0 else 1.0); c = np.array([cx, -.585 * pl - ln[i] / 2 + .012 * (i > 2) * i * .5, h / 2 + .001])
        H.add(kahon(c, ws[i] * .97, ln[i] + .016, h, min(ws[i], h) * .36), sk, "toe1-1." + sd)


# --- things people wear -------------------------------------------------------------------------------------------------------------------

def salamin(H, U):
    """Round glasses of thin brown horn."""
    M, R = U.M, U.R; m = plastik("#4A2E22", .28); a = np.linspace(0, 2 * pi, 49); rx, rz = M["a"] * 1.34, M["h"] * 1.10
    y = float(U.y(M["x"], M["z"])) - M["bukol"] - .055
    for sg in (1, -1):
        x = sg * (M["x"] + .01) + rx * np.cos(a); H.add(tubo(U.sa_m(np.stack([x, np.full(49, y) + .10 * np.maximum(np.abs(x) - .52, 0), M["z"] - .02 + rz * np.sin(a)], 1)), .020 * R, 8), m, "head")
        e = np.array([sg * (M["x"] + .01 + rx), y + .04, M["z"] + .04]); H.add(tubo(U.sa_m(bezier([e, [sg * (U.a + .10), y + .05, M["z"] + .05], [sg * (U.a + .06), .0, M["z"] + .02]], 10)), .017 * R, 8), m, "head")
    w = M["x"] + .01 - rx; H.add(tubo(U.sa_m(bezier([[-w, y, M["z"] + .05], [0, y - .02, M["z"] + .10], [w, y, M["z"] + .05]], 9)), .019 * R, 8), m, "head")


def plaster(H, U, S, J, saan):
    """A band-aid: on the knee, or on the forehead."""
    m = gawa("plaster", "#E8B48A", lambda g: pbr(g, g.mix(g.step(g.sqrt(g.fract(g.uv().xyz[0] / .0075) * 0 + (g.fract(g.uv().xyz[0] / .0070) - .5) ** 2 + (g.fract(g.uv().xyz[1] / .0070) - .5) ** 2), .20, .14) * .4, "#E9B78E", "#A8744E"), .6))
    pad = gawa("plaster_gitna", "#F3D2B2", lambda g: pbr(g, "#F6DABD", .7))
    if saan == "tuhod":
        c = np.array([J["xh"], -S["hita"] * .945, J["zk"] - .030]); T = np.array([[math.cos(.45), 0, math.sin(.45)], [0, 1, 0], [-math.sin(.45), 0, math.cos(.45)]])
        w = {"lowerleg01.L": 1.0}
        for dx, dz, dy, mm in ((.066, .022, .004, m), (.024, .021, .007, pad)): H.add(kahon(c, dx, dy, dz, .0018, 2, T), mm, w)
    else:
        x, z = .50, U.K["z"] + .15; c = U.sa_m([x, float(U.y(x, z)) - .004, z]); T = np.array([[math.cos(.4), 0, math.sin(.4)], [0, 1, 0], [-math.sin(.4), 0, math.cos(.4)]])
        for dx, dz, dy, mm in ((.30, .10, .024, m), (.11, .098, .040, pad)): H.add(kahon(c, dx * U.R, dy * U.R, dz * U.R, .008 * U.R, 2, T), mm, "head")


# --- the people ---------------------------------------------------------------------------------------------------------------------------

def tao(uri, **k):
    """A person from a kind and what is special about them; dicts are merged."""
    o = dict(uri)
    for n, v in k.items():
        o[n] = dict(o[n], **v) if isinstance(v, dict) and isinstance(o.get(n), dict) else v
    return o


BATA = dict(taas=1.10, R=.186, ulo=dict(b=.90, h=.935, n=5.2, jaw=.03), balakang=.415, dibdib=(.122, .078), braso=(.040, .128, .125), kamay=.108, palad=(.040, .0215), hita=.050, paa=(.044, .165), bukung=.050,
            mata=dict(x=.415, z=.075, a=.235, h=.315, up=.235, lo=.225, iris=.158, pupil=.50, hilig=.03, bukol=.060, k1="#4A2410", k2="#A9622C"), kilay=dict(x0=.19, x1=.66, z=.485, arko=.055, dulo=.045, kapal=.115), ilong=(.075, .095, -.215),
            bibig=dict(z=-.50, w=.265, sm=.035, labi=.010, kulay_lakas=.22), pisngi=.34)
MATANDA = dict(taas=1.52, R=.205, ulo=dict(b=.88, h=.955, n=5.0, jaw=.06), balakang=.625, dibdib=(.165, .098), braso=(.050, .195, .185), kamay=.140, palad=(.050, .0265), hita=.066, paa=(.054, .215), bukung=.062,
               mata=dict(x=.405, z=.085, a=.215, h=.270, up=.190, lo=.185, iris=.132, pupil=.50, hilig=.04, bukol=.052, k1="#43210F", k2="#9A5828"), kilay=dict(x0=.17, x1=.64, z=.455, arko=.075, dulo=.075, kapal=.075), ilong=(.090, .100, -.210),
               bibig=dict(z=-.52, w=.275, sm=.022, labi=.012, kulay_lakas=.25), pisngi=.22)
NANAY = tao(MATANDA, balat="#BC8763", buhok="#221A1B", itaas=("bulaklak", "#1F9C98", "#FFF6E6", "#FFC93C"), ibaba=("palda",), ayos=("rolyo",), puff=.010, manggas=.62, tiyan=.018, baywang=.98, mata=dict(pilik=True, pilik_kapal=.024), bibig=dict(labi=.026, kulay="#B23B3E", kulay_lakas=.62), pisngi=.30)

SINO = dict(
    buboy=tao(BATA, balat="#B27E5C", buhok="#1E1719", itaas=("sando", "#F6BE2C"), ibaba=("shorts", "#2F62B5", "#7FA8E6"), ayos=("tusok",), plaster=("tuhod", "noo"), bungi=(1,)),
    nanay=NANAY,
    buboy_laki=tao(MATANDA, taas=1.68, balakang=.700, dibdib=(.185, .105), braso=(.056, .215, .205), kamay=.155, palad=(.056, .029), hita=.070, balat="#B27E5C", buhok="#1E1719", itaas=("plain", "#F6BE2C", None, "#E0A41C"), ibaba=("pantalon", "#2C4A7C", "#6E90C4"), ayos=("ayos",),
                   mata=dict(h=.280, up=.200, lo=.190, a=.215), kilay=dict(kapal=.120, arko=.045), bibig=dict(w=.285), ulo=dict(jaw=.0, h=.97)),
    nanay_tanda=tao(NANAY, taas=1.46, balakang=.600, balat="#B68662", buhok="#C9C4C2", uban="#F2EFEC", itaas=("bulaklak", "#5FA9A4", "#F3EBDD", "#E5C169"), ayos=("pusod",), salamin=True, kunot=("noo", "pisngi", "bag", "gilid"), mata=dict(up=.165, lo=.165, pilik=False, pilik_kapal=.018), kilay=dict(kapal=.060), bibig=dict(kulay_lakas=.30), pisngi=.22),
    totoy=tao(BATA, taas=1.06, R=.184, balat="#8E5836", buhok="#1A1415", itaas=("guhit", "#E8E4DA", "#2E9E58", "#2E9E58"), ibaba=("shorts", "#6B4A32"), ayos=("bunot",), mata=dict(a=.225, h=.290, up=.215), kilay=dict(kapal=.095), taba=1.1, dibdib=(.136, .092), tiyan=.022),
    nene=tao(BATA, taas=1.04, R=.182, balat="#C98F62", buhok="#2A1C18", itaas=("tuldok", "#EF5B8D", "#FFF1F4", "#FFFFFF"), ibaba=("shorts", "#7A5BC8"), ayos=("tirintas",), mata=dict(pilik=True, pilik_kapal=.022, up=.245), kilay=dict(kapal=.075, arko=.075), bibig=dict(kulay_lakas=.35), pisngi=.42))


def bring(name, sc=None, kopya=None, **bago):
    """Builds a person; bago changes what SINO says. kopya: another name for a second one like him."""
    sc = sc or bpy.context.scene
    S = tao(SINO[name], **bago); name = kopya or name
    c = D.collections.new("Tao_" + name); sc.collection.children.link(c)
    b, J = kalansay(S)
    U = Ulo(S, (0, 0, (J["chin"] + J["top"]) / 2))
    for s, g in (("L", 1), ("R", -1)):
        e = U.harap(g * U.M["x"], U.M["z"]); b["eye." + s] = ["head", e.tolist(), (e + [0, -.036, 0]).tolist()]
    ar = D.armatures.new(name); rig = D.objects.new(name, ar); c.objects.link(rig)
    vl = bpy.context.view_layer; vl.update(); old = vl.objects.active; vl.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (p, h, t) in b.items():
        e = ar.edit_bones.new(n); e.head, e.tail, e.roll = h, t, 0.0; e.parent = ar.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode="OBJECT"); vl.objects.active = old
    rig["ulo"], rig["sino"], rig["anyo"] = [*U.c.tolist(), U.R], name, json.dumps({k: v for k, v in S.items() if k not in ("mata",)}, default=str)
    rig["upo"], rig["hita"], rig["laki"] = S["hita"] * 1.02, S["hita"], (J["zh"] - J["za"]) / .77
    rig["hakbang"], rig["palad"], rig["bloke"] = J["xh"], [S["kamay"] * .36, S["palad"][1]], [U.a, U.b, U.h, U.n]
    rig.hide_render = True
    m = balat_ulo(name, S)
    H = Buo(); mukha(H, U, S, m); loob_ng_bibig(H, U, S); kilay(H, U, S, buhok_mat(S.get("uban") or halo(S["buhok"], "#000000", .1))); tenga(H, U, balat(S["balat"]))
    o = H.done(name + ".body", c, rig, list(BIBIG) + list(KILAY) + list(PISNGI))
    for k, v in MATA.items():
        o[k] = float(v)
    H = Buo(); katawan(H, S, b, J)
    for u in S["ayos"]:
        buhok(H, U, S, u)
    if S.get("salamin"):
        salamin(H, U)
    for s in S.get("plaster", ()):
        plaster(H, U, S, J, s)
    H.done(name + ".patpat", c, rig)
    vl.update()
    return Actor(name)
