"""Shared kit of the explainer worlds: a small shader-graph helper, geometry gathered into single meshes, rocks, trees,
tubes and terrain, the sky and sun with their sliders, keys, cameras and people.

Lengths are metres, angles degrees unless a name says otherwise, colours sRGB hex. Every material uses its mesh's UV map
in metres (u runs along the grain of wood, bamboo and rope) or the object's own coordinates, so nothing depends on an image
file. Each primitive also carries a random number (face attribute "rnd"), which the materials use to vary stones, planks
and leaves.
"""
import math
import random
import zlib

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

import toykit as K

D = bpy.data
FPS = 30
TAU = 2 * math.pi
M = {}                                   # material key: name in D.materials
rad = math.radians


# --- shader graphs --------------------------------------------------------------------------------------------------

class V:
    """A node socket that can be used in arithmetic: every operation adds a Math node to its graph."""
    __slots__ = ("g", "s")

    def __init__(self, g, s):
        self.g, self.s = g, s

    def _op(self, op, o, rev=False):
        return self.g.math(op, o, self) if rev else self.g.math(op, self, o)

    def __add__(self, o): return self._op("ADD", o)
    def __radd__(self, o): return self._op("ADD", o)
    def __sub__(self, o): return self._op("SUBTRACT", o)
    def __rsub__(self, o): return self._op("SUBTRACT", o, True)
    def __mul__(self, o): return self._op("MULTIPLY", o)
    def __rmul__(self, o): return self._op("MULTIPLY", o)
    def __truediv__(self, o): return self._op("DIVIDE", o)
    def __rtruediv__(self, o): return self._op("DIVIDE", o, True)
    def __pow__(self, o): return self._op("POWER", o)

    @property
    def xyz(self):
        n = self.g.node("ShaderNodeSeparateXYZ")
        self.g.put(n.inputs[0], self)
        return tuple(V(self.g, o) for o in n.outputs)


class G:
    """Builds a node tree (shader, world or geometry) from Python expressions."""

    def __init__(self, nt):
        self.nt, self.k = nt, 0

    def node(self, kind, **props):
        n = self.nt.nodes.new(kind)
        n.location = (190 * (self.k % 14), -260 * (self.k // 14))
        self.k += 1
        for a, v in props.items():
            setattr(n, a, v)
        return n

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, V):
            v = v.s
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, str) and sock.type == "RGBA":
            sock.default_value = K.rgb(v)
        else:
            sock.default_value = v

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for s, v in zip(n.inputs, (a, b, c)):
            self.put(s, v)
        return V(self, n.outputs[0])

    def sin(self, a): return self.math("SINE", a)
    def cos(self, a): return self.math("COSINE", a)
    def fract(self, a): return self.math("FRACT", a)
    def floor(self, a): return self.math("FLOOR", a)
    def abs(self, a): return self.math("ABSOLUTE", a)
    def sqrt(self, a): return self.math("SQRT", a)
    def min(self, a, b): return self.math("MINIMUM", a, b)
    def max(self, a, b): return self.math("MAXIMUM", a, b)
    def clamp(self, a): return self.math("ADD", a, 0.0, clamp=True)
    def gt(self, a, b): return self.math("GREATER_THAN", a, b)

    def step(self, a, lo, hi):
        """0 below lo, 1 above hi, smooth between (hi may be less than lo: then it falls)."""
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        self.put(n.inputs[0], a)
        flip = isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and hi < lo
        if flip:
            lo, hi = hi, lo
        for s, v in zip(n.inputs[1:5], (lo, hi, 1.0 if flip else 0.0, 0.0 if flip else 1.0)):
            self.put(s, v)
        return V(self, n.outputs[0])

    def vec(self, x=0.0, y=0.0, z=0.0):
        n = self.node("ShaderNodeCombineXYZ")
        for s, v in zip(n.inputs, (x, y, z)):
            self.put(s, v)
        return V(self, n.outputs[0])

    def vmath(self, op, a, b=None, scale=None):
        n = self.node("ShaderNodeVectorMath", operation=op)
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if scale is not None:
            self.put(n.inputs[3], scale)
        return V(self, n.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else "Vector"])

    def stretch(self, v, x=1.0, y=1.0, z=1.0):
        return self.vmath("MULTIPLY", v, (x, y, z))

    def value(self, expr=None, start=0.0, **kw):
        """A number node, driven when expr is given (see drive)."""
        n = self.node("ShaderNodeValue")
        n.outputs[0].default_value = start
        if expr:
            drive(n.outputs[0], "default_value", expr, **kw)
        return V(self, n.outputs[0])

    def coord(self, which="Object"):
        return V(self, self.node("ShaderNodeTexCoord").outputs[which])

    def uv(self):
        return self.coord("UV")

    def pos(self):
        return V(self, self.node("ShaderNodeNewGeometry").outputs["Position"])

    def normal(self):
        return V(self, self.node("ShaderNodeNewGeometry").outputs["Normal"])

    def attr(self, name, out="Fac"):
        return V(self, self.node("ShaderNodeAttribute", attribute_name=name).outputs[out])

    def rnd(self):
        """A random number per piece: the primitive's own, shifted per object (linked copies differ too)."""
        return self.fract(self.attr("rnd") + V(self, self.node("ShaderNodeObjectInfo").outputs["Random"]))

    def noise(self, v, scale=1.0, detail=3.0, rough=0.5, dist=0.0, w=None):
        n = self.node("ShaderNodeTexNoise", noise_dimensions="4D" if w is not None else "3D")
        self.put(n.inputs["Vector"], v)
        if w is not None:
            self.put(n.inputs["W"], w)
        self.put(n.inputs["Scale"], scale)
        n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = detail, rough
        n.inputs["Distortion"].default_value = dist
        return V(self, n.outputs[0])

    def voronoi(self, v, scale=1.0, feature="F1", rand=1.0, out="Distance"):
        n = self.node("ShaderNodeTexVoronoi", feature=feature)
        self.put(n.inputs["Vector"], v)
        n.inputs["Scale"].default_value = scale
        n.inputs["Randomness"].default_value = rand
        return V(self, n.outputs[out])

    def ramp(self, fac, stops, interp="LINEAR"):
        n = self.node("ShaderNodeValToRGB")
        cr = n.color_ramp
        cr.interpolation = interp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
        for e, (p, c) in zip(cr.elements, stops):
            e.color = K.rgb(c) if isinstance(c, str) else (c, c, c, 1.0)
        self.put(n.inputs[0], fac)
        return V(self, n.outputs[0])

    def mix(self, fac, a, b, blend="MIX"):
        """Mixes two colours."""
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend, clamp_factor=True)
        self.put(n.inputs[0], fac)
        for ident, v in (("A_Color", a), ("B_Color", b)):
            self.put(next(s for s in n.inputs if s.identifier == ident), v)
        return V(self, next(s for s in n.outputs if s.identifier == "Result_Color"))

    def lerp(self, fac, a, b):
        n = self.node("ShaderNodeMix", data_type="FLOAT")
        self.put(n.inputs[0], fac)
        for ident, v in (("A_Float", a), ("B_Float", b)):
            self.put(next(s for s in n.inputs if s.identifier == ident), v)
        return V(self, next(s for s in n.outputs if s.identifier == "Result_Float"))

    def bump(self, h, strength=0.4, dist=0.02, normal=None):
        n = self.node("ShaderNodeBump")
        n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = strength, dist
        self.put(n.inputs["Height"], h)
        self.put(n.inputs["Normal"], normal)
        return V(self, n.outputs[0])

    def out(self, color, rough=0.6, normal=None, metal=0.0, emit=None, glow=0.0, alpha=None, spec=0.4, coat=0.0,
            sheen=0.0):
        b = self.node("ShaderNodeBsdfPrincipled")
        for name, v in (("Base Color", color), ("Roughness", rough), ("Metallic", metal), ("Normal", normal),
                        ("Alpha", alpha), ("Specular IOR Level", spec), ("Coat Weight", coat), ("Sheen Weight", sheen)):
            self.put(b.inputs[name], v)
        if emit is not None:
            self.put(b.inputs["Emission Color"], emit)
            self.put(b.inputs["Emission Strength"], glow)
        o = self.node("ShaderNodeOutputMaterial")
        self.nt.links.new(b.outputs[0], o.inputs["Surface"])
        return b

    def out_glow(self, color, strength, alpha=None):
        """Emission only, optionally mixed with transparency."""
        em = self.node("ShaderNodeEmission")
        em.name = "Emission"
        self.put(em.inputs["Color"], color)
        self.put(em.inputs["Strength"], strength)
        o = self.node("ShaderNodeOutputMaterial")
        if alpha is None:
            self.nt.links.new(em.outputs[0], o.inputs["Surface"])
            return
        tr = self.node("ShaderNodeBsdfTransparent")
        mx = self.node("ShaderNodeMixShader")
        self.put(mx.inputs[0], alpha)
        self.nt.links.new(tr.outputs[0], mx.inputs[1])
        self.nt.links.new(em.outputs[0], mx.inputs[2])
        self.nt.links.new(mx.outputs[0], o.inputs["Surface"])


def drive(owner, path, expr, index=-1, **vars):
    """A driver from a simple expression (frame, numbers, sin, cos, min, max, fmod...), so it runs with Python drivers off.
    vars: name=(datablock, data path)."""
    fc = owner.driver_add(path, index) if index >= 0 else owner.driver_add(path)
    d = fc.driver
    d.type = "SCRIPTED"
    for name, (idb, dp) in vars.items():
        v = d.variables.new()
        v.name, v.type = name, "SINGLE_PROP"
        t = v.targets[0]
        if not isinstance(idb, bpy.types.Object):
            t.id_type = {"Scene": "SCENE", "Material": "MATERIAL", "World": "WORLD"}[type(idb).__name__]
        t.id, t.data_path = idb, dp
    d.expression = expr
    return fc


def prop(ob, name):
    return (ob, f'["{name}"]')


def shader(key, view, build, blended=False, cull=False, shadow=True):
    """Makes the material EW_<key> once; build(g) adds its nodes. view: the colour Solid view shows."""
    name = f"EW_{key}"
    M[key] = name
    if name in D.materials:
        return D.materials[name]
    m = D.materials.new(name)
    m.use_fake_user = False
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    build(G(nt))
    m.diffuse_color = K.rgb(view)
    if blended:
        m.surface_render_method = "BLENDED"
        m.use_transparency_overlap = False
    m.use_backface_culling = cull
    if not shadow:
        m.use_transparent_shadow = False
    return m


# --- noise and shapes -----------------------------------------------------------------------------------------------

def perlin(x, y, seed=0):
    x, y = np.asarray(x, float), np.asarray(y, float)
    x0, y0 = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - x0, y - y0

    def grad(ix, iy, dx, dy):
        h = (ix * 374761393 + iy * 668265263 + seed * 982451653) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        h ^= h >> 16
        a = (h & 4095) / 4096.0 * TAU
        return np.cos(a) * dx + np.sin(a) * dy
    u = fx ** 3 * (fx * (fx * 6 - 15) + 10)
    v = fy ** 3 * (fy * (fy * 6 - 15) + 10)
    a = grad(x0, y0, fx, fy) * (1 - u) + grad(x0 + 1, y0, fx - 1, fy) * u
    b = grad(x0, y0 + 1, fx, fy - 1) * (1 - u) + grad(x0 + 1, y0 + 1, fx - 1, fy - 1) * u
    return 1.5 * (a * (1 - v) + b * v)


def fbm(x, y, seed=0, octaves=4, gain=0.5, lac=2.03):
    out, amp, f, tot = 0.0, 1.0, 1.0, 0.0
    for k in range(octaves):
        out = out + amp * perlin(np.asarray(x) * f, np.asarray(y) * f, seed + 17 * k)
        tot, amp, f = tot + amp, amp * gain, f * lac
    return out / tot


def ridged(x, y, seed=0, octaves=5):
    out, amp, f, tot = 0.0, 1.0, 1.0, 0.0
    for k in range(octaves):
        out = out + amp * (1.0 - np.abs(perlin(np.asarray(x) * f, np.asarray(y) * f, seed + 31 * k))) ** 2
        tot, amp, f = tot + amp, amp * 0.5, f * 2.1
    return out / tot


def smooth(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


_SHAPE = {}


def _from_bm(bm):
    bm.verts.index_update()
    return np.array([v.co[:] for v in bm.verts], float), [tuple(v.index for v in f.verts) for f in bm.faces]


def _box_uv(Vx, F, grain):
    """UVs in metres by box projection; u runs along the grain axis where the face holds it."""
    out = []
    for f in F:
        P = Vx[list(f)]
        n = np.cross(P[1] - P[0], P[2] - P[0])
        if len(f) > 3 and np.linalg.norm(n) < 1e-9:
            n = np.cross(P[2] - P[0], P[3] - P[0])
        a = int(np.argmax(np.abs(n)))
        b, c = [i for i in range(3) if i != a]
        if c == grain:
            b, c = c, b
        out.append(P[:, (b, c)])
    return out


def s_box(dx, dy, dz, r=0.0, seg=1):
    key = ("b", round(dx, 3), round(dy, 3), round(dz, 3), round(r, 3), seg)
    if key not in _SHAPE:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * dx, v.co.y * dy, v.co.z * dz))
        if r > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(r, 0.45 * min(dx, dy, dz)), offset_type="OFFSET",
                            segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)
        Vx, F = _from_bm(bm)
        bm.free()
        _SHAPE[key] = (Vx, F, _box_uv(Vx, F, int(np.argmax((dx, dy, dz)))))
    return _SHAPE[key]


def s_lathe(profile, seg=20, cap0=True, cap1=True, sweep=360.0):
    """Turns (radius, z) points about z. u: distance along the profile; v: distance round it (at the widest radius)."""
    key = ("l", tuple((round(a, 4), round(b, 4)) for a, b in profile), seg, cap0, cap1, sweep)
    if key in _SHAPE:
        return _SHAPE[key]
    full = sweep >= 359.9
    n = seg if full else seg + 1
    ang = [rad(sweep) * k / seg for k in range(n)]
    rmax = max(p[0] for p in profile)
    s = [0.0]
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        s.append(s[-1] + math.hypot(r1 - r0, z1 - z0))
    Vx = np.array([(r * math.cos(a), r * math.sin(a), z) for r, z in profile for a in ang], float)
    F, UV = [], []
    cols = seg
    for i in range(len(profile) - 1):
        for k in range(cols):
            k1 = (k + 1) % n if full else k + 1
            v0, v1 = TAU * rmax * k / seg * sweep / 360, TAU * rmax * (k + 1) / seg * sweep / 360
            F.append((i * n + k, i * n + k1, (i + 1) * n + k1, (i + 1) * n + k))
            UV.append(np.array([(s[i], v0), (s[i], v1), (s[i + 1], v1), (s[i + 1], v0)]))
    if full:
        if cap0 and profile[0][0] > 1e-5:
            F.append(tuple(reversed(range(n))))
            UV.append(Vx[list(F[-1])][:, :2])
        if cap1 and profile[-1][0] > 1e-5:
            b = (len(profile) - 1) * n
            F.append(tuple(b + k for k in range(n)))
            UV.append(Vx[list(F[-1])][:, :2])
    _SHAPE[key] = (Vx, F, UV)
    return _SHAPE[key]


def s_cyl(r0, r1, h, seg=16, ch=0.0):
    """A cylinder or cone frustum along z, centred; ch chamfers its ends."""
    a, b = -h / 2, h / 2
    if ch > 0:
        prof = [(r0 - ch, a), (r0, a + ch), (r1, b - ch), (r1 - ch, b)]
    else:
        prof = [(r0, a), (r1, b)]
    return s_lathe(prof, seg)


def s_ball(sub=2):
    key = ("ico", sub)
    if key not in _SHAPE:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        Vx, F = _from_bm(bm)
        bm.free()
        _SHAPE[key] = (Vx, F, [Vx[list(f)][:, :2] for f in F])
    return _SHAPE[key]


def s_rock(seed, sub=3, chips=16, rough=0.07):
    """A boulder about 2 m across: a ball with flat chips cut off, then roughened a little."""
    key = ("rock", seed, sub, chips, rough)
    if key not in _SHAPE:
        Vx, F, _ = s_ball(sub)
        rng = np.random.default_rng(seed)
        P = Vx.copy()
        N = rng.normal(size=(chips, 3))
        N /= np.linalg.norm(N, axis=1)[:, None]
        for nrm, d in zip(N, rng.uniform(0.62, 0.93, chips)):
            over = P @ nrm - d
            P[over > 0] -= 0.92 * over[over > 0][:, None] * nrm
        k = 1.0 + rough * (perlin(P[:, 0] * 2.1 + 9.1 * P[:, 2], P[:, 1] * 2.1 - 5.3 * P[:, 2], seed)
                           + 0.5 * perlin(P[:, 0] * 5 + 4 * P[:, 2], P[:, 1] * 5 + 7 * P[:, 2], seed + 1))
        P = P * k[:, None]
        _SHAPE[key] = (P, F, _box_uv(P, F, 0))
    return _SHAPE[key]


def frames(pts, closed=False):
    """Two vectors square to a path at each of its points, turned as little as possible along it."""
    P = [Vector(p) for p in pts]
    n = len(P)
    T = []
    for i in range(n):
        a = P[i - 1] if (i > 0 or closed) else P[i]
        b = P[(i + 1) % n] if (i < n - 1 or closed) else P[i]
        t = b - a
        T.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
    up = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    A = [(up - T[0] * up.dot(T[0])).normalized()]
    for i in range(1, n):
        a = A[-1] - T[i] * A[-1].dot(T[i])
        A.append(a.normalized() if a.length > 1e-6 else A[-1])
    if closed:  # spread the leftover twist
        q = T[0].cross(A[0])
        d = math.atan2(A[-1].dot(q), A[-1].dot(A[0]))
        for i in range(n):
            A[i] = Quaternion(T[i], -d * i / n) @ A[i]
    return P, T, A, [t.cross(a) for t, a in zip(T, A)]


def s_tube(pts, r, seg=8, closed=False, cap=True):
    """A round tube along a path; r may be a list. u: metres along it; v: 0 to 1 round it."""
    P, T, A, B = frames(pts, closed)
    n = len(P)
    R = r if isinstance(r, (list, tuple, np.ndarray)) else [r] * n
    Vx = np.array([tuple(P[i] + (A[i] * math.cos(TAU * k / seg) + B[i] * math.sin(TAU * k / seg)) * R[i])
                   for i in range(n) for k in range(seg)], float)
    s = [0.0]
    for i in range(1, n + (1 if closed else 0)):
        s.append(s[-1] + (P[i % n] - P[i - 1]).length)
    F, UV = [], []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(seg):
            k1 = (k + 1) % seg
            F.append((i * seg + k, i * seg + k1, j * seg + k1, j * seg + k))
            UV.append(np.array([(s[i], k / seg), (s[i], (k + 1) / seg), (s[i + 1], (k + 1) / seg), (s[i + 1], k / seg)]))
    if cap and not closed:
        F.append(tuple(reversed(range(seg))))
        F.append(tuple((n - 1) * seg + k for k in range(seg)))
        UV += [np.array([(0.5 + 0.5 * math.cos(TAU * k / seg), 0.5 + 0.5 * math.sin(TAU * k / seg)) for k in range(seg)])] * 2
    return Vx, F, UV


def s_grid(P, uv=None, flip=False):
    """A sheet from an (n, m, 3) array of points."""
    n, m = P.shape[:2]
    Vx = P.reshape(-1, 3)
    F, UV = [], []
    for i in range(n - 1):
        for j in range(m - 1):
            f = (i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1)
            F.append(tuple(reversed(f)) if flip else f)
            if uv is not None:
                UV.append(uv.reshape(-1, 2)[list(F[-1])])
    return Vx, F, UV if uv is not None else _box_uv(Vx, F, 0)


def at(x=0.0, y=0.0, z=0.0, rx=0.0, ry=0.0, rz=0.0, s=1.0):
    """A placement matrix: scale, then turns about x, y and z (degrees), then a move."""
    sc = s if isinstance(s, (tuple, list)) else (s, s, s)
    m = Matrix.Translation((x, y, z)) @ Euler((rad(rx), rad(ry), rad(rz))).to_matrix().to_4x4()
    return m @ Matrix.Diagonal((*sc, 1.0))


def along(a, b):
    """The placement that takes a shape centred along +z to run from a to b."""
    a, b = Vector(a), Vector(b)
    return Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()


class Geo:
    """Primitives gathered into one mesh, with UVs in metres, a material and a random number each."""

    def __init__(self, seed=1):
        self.V, self.F, self.UV, self.mi, self.rn, self.mats, self.n = [], [], [], [], [], [], 0
        self.rng = random.Random(seed)

    def add(self, shape, mat, m=None, rnd=None):
        Vx, F, UV = shape
        if m is not None:
            A = np.array(m)
            Vx = Vx @ A[:3, :3].T + A[:3, 3]
        self.V.append(Vx)
        n = self.n
        self.F.extend([tuple(i + n for i in f) for f in F])
        self.UV.extend(UV)
        if mat not in self.mats:
            self.mats.append(mat)
        self.mi.extend([self.mats.index(mat)] * len(F))
        self.rn.extend([self.rng.random() if rnd is None else rnd] * len(F))
        self.n += len(Vx)
        return self

    def box(self, x0, y0, z0, x1, y1, z1, mat, r=0.0, seg=1, **rot):
        return self.add(s_box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), r, seg), mat,
                        at((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, **rot))

    def cbox(self, x, y, z, dx, dy, dz, mat, r=0.0, seg=1, **rot):
        return self.add(s_box(dx, dy, dz, r, seg), mat, at(x, y, z, **rot))

    def cyl(self, x, y, z0, z1, r, mat, seg=16, r1=None, ch=0.0, **rot):
        return self.add(s_cyl(r, r if r1 is None else r1, z1 - z0, seg, ch), mat, at(x, y, (z0 + z1) / 2, **rot))

    def pole(self, a, b, r, mat, seg=10, r1=None, ch=0.0):
        L = (Vector(b) - Vector(a)).length
        return self.add(s_cyl(r, r if r1 is None else r1, L, seg, ch), mat, along(a, b))

    def ball(self, x, y, z, dx, dy, dz, mat, sub=2, **rot):
        return self.add(s_ball(sub), mat, at(x, y, z, s=(dx / 2, dy / 2, dz / 2), **rot))

    def rock(self, x, y, z, dx, dy, dz, mat, seed=None, sub=2, rz=0.0, rx=0.0):
        seed = self.rng.randrange(1000) if seed is None else seed
        return self.add(s_rock(seed, sub), mat, at(x, y, z, rx=rx, rz=rz, s=(dx / 2, dy / 2, dz / 2)))

    def tube(self, pts, r, mat, seg=8, closed=False, cap=True):
        return self.add(s_tube(pts, r, seg, closed, cap), mat)

    def lathe(self, profile, mat, m=None, seg=20, **kw):
        return self.add(s_lathe(profile, seg, **kw), mat, m)

    def mesh(self, name, sharp=32.0):
        me = D.meshes.new(name)
        me.from_pydata(np.vstack(self.V).tolist(), [], self.F)
        for k in self.mats:
            me.materials.append(D.materials[M[k]])
        me.polygons.foreach_set("material_index", self.mi)
        me.polygons.foreach_set("use_smooth", [True] * len(self.F))
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.vstack(self.UV).ravel())
        a = me.attributes.new("rnd", "FLOAT", "FACE")
        a.data.foreach_set("value", self.rn)
        me.update()
        if sharp is not None:
            me.set_sharp_from_angle(angle=rad(sharp))
        return me

    def done(self, name, coll, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, sharp=32.0, scale=1.0):
        return obj(name, self.mesh(name, sharp), coll, loc, rot, parent, scale)


def obj(name, data, coll, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, scale=1.0):
    ob = D.objects.new(name, data)
    ob.location = loc
    ob.rotation_euler = tuple(rad(a) for a in rot)
    ob.scale = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
    coll.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def copy_of(ob, name, coll, loc, rot=(0, 0, 0), scale=1.0, parent=None):
    """Another object sharing ob's mesh."""
    return obj(name, ob.data, coll, loc, rot, parent, scale)


def empty(name, coll, loc=(0, 0, 0), size=0.5, kind="PLAIN_AXES", parent=None):
    ob = obj(name, None, coll, loc, parent=parent)
    ob.empty_display_type, ob.empty_display_size = kind, size
    return ob


def terrain(name, coll, xs, ys, Z, mat, attrs=None, hole=None):
    """A height field over the grid xs, ys (Z has shape (len(xs), len(ys))); attrs: extra numbers per point; hole(x, y): True
    where the ground is left open."""
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    P = np.stack([X, Y, Z], axis=-1)
    n, m = X.shape
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    a = (i * m + j).ravel()
    F = np.stack([a, a + m, a + m + 1, a + 1], axis=1)
    if hole is not None:
        open_ = hole(X, Y).ravel()
        F = F[~open_[F].all(axis=1)]
    me = D.meshes.new(name)
    me.vertices.add(n * m)
    me.vertices.foreach_set("co", P.reshape(-1).astype(np.float32))
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32))
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.update(calc_edges=True)
    me.validate()
    me.materials.append(D.materials[M[mat]])
    for k, A in (attrs or {}).items():
        at_ = me.attributes.new(k, "FLOAT", "POINT")
        at_.data.foreach_set("value", np.asarray(A, np.float32).ravel())
    return obj(name, me, coll)


def carve(ob, cutters):
    """Cuts boxes and cylinders (each a Geo) out of ob for good."""
    tmp = D.collections.new("tmp_cut")
    bpy.context.scene.collection.children.link(tmp)
    cut = []
    for k, g in enumerate(cutters):
        c = g.done(f"tmp_cut_{k}", tmp)
        cut.append(c)
        md = ob.modifiers.new(f"cut{k}", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", c
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = D.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    me.name = old.name
    D.meshes.remove(old)
    for c in cut:
        md = c.data
        D.objects.remove(c)
        D.meshes.remove(md)
    D.collections.remove(tmp)
    return ob


# --- keys -----------------------------------------------------------------------------------------------------------

def curve(owner, path, index=-1):
    """The F-curve of a property of a datablock or of something inside one (a bone, a node socket)."""
    idb = owner.id_data
    full = path if (owner == idb or path.startswith('["') and idb == owner) else owner.path_from_id(path)
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is None:
        ad.action = D.actions.new(f"{idb.name}_Action")
    return ad.action.fcurve_ensure_for_datablock(idb, full, index=max(index, 0))


LIMIT = None         # (first, last) frame of the shot being written: a key past its end is cut off there, so it cannot reach into the next shot


def key(owner, path, frame, value, interp="BEZIER", ease="AUTO", index=None):
    """Sets and keys a number, or every channel of a sequence. interp and ease shape the way to the next key."""
    if LIMIT and frame > LIMIT[1] + 0.9:
        if path.startswith("hide_"):
            frame = LIMIT[1] + 1
        else:
            end = LIMIT[1] + 0.9
            seq = not isinstance(value, (int, float, bool))
            got = []
            for i, v in (enumerate(value) if seq else [(-1 if index is None else index, value)]):
                before = [k.co for k in curve(owner, path, i).keyframe_points if k.co.x <= end + 0.01]
                last = max(before, key=lambda c: c.x) if before else None
                if last is None:
                    got.append(float(v))
                elif last.x > end - 0.01:
                    return []
                else:
                    got.append(last.y + (float(v) - last.y) * (end - last.x) / (frame - last.x))
            frame, value = end, (got if seq else got[0])
    if isinstance(value, (int, float, bool)) and index is None:
        chans = [(-1, value)]
    elif index is not None:
        chans = [(index, value)]
    else:
        chans = list(enumerate(value))
    out = []
    for i, v in chans:
        kp = curve(owner, path, i).keyframe_points.insert(frame, float(v), options={"FAST"})
        kp.interpolation, kp.easing = interp, ease
        kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
        out.append(kp)
    if path.startswith('["'):
        name = path[2:-2]
        owner[name] = type(owner[name])(value) if name in owner else value     # an int would turn a float slider into steps
    elif index is not None:
        getattr(owner, path)[index] = value
    else:
        setattr(owner, path, value)
    return out


def settle():
    """Recomputes every curve's handles (keys go in with FAST, which leaves them undone)."""
    for a in D.actions:
        for fc in K._fcurves(a):
            fc.keyframe_points.sort()
            fc.update()


def slide(ob, name, *keys, interp="BEZIER"):
    """Keys a slider: (frame, value) pairs."""
    for f, v in keys:
        key(ob, f'["{name}"]', f, v, interp)


def show(ob, frame, on=True, kids=False):
    for o in ([ob] + list(ob.children_recursive) if kids else [ob]):
        for p in ("hide_render", "hide_viewport"):
            key(o, p, frame, not on, "CONSTANT")


def appear(ob, f, how="drop", dist=2.5, dur=14, spin=0.0, vec=None, first=1):
    """ob is hidden, then arrives at frame f: 'drop' falls and settles, 'grow' swells, 'slide' comes along vec."""
    show(ob, first, False)
    show(ob, f, True)
    loc, sc, ro = ob.location.copy(), ob.scale.copy(), ob.rotation_euler.copy()
    if how == "drop":
        key(ob, "location", f, loc + Vector((0, 0, dist)), "BOUNCE", "EASE_OUT")
        key(ob, "location", f + dur, loc)
        key(ob, "scale", f, sc * 0.6, "BACK", "EASE_OUT")
        key(ob, "scale", f + max(4, dur // 2), sc)
    elif how == "grow":
        key(ob, "scale", f, sc * 0.02, "BACK", "EASE_OUT")
        key(ob, "scale", f + dur, sc)
    elif how == "slide":
        key(ob, "location", f, loc + Vector(vec), "BACK", "EASE_OUT")
        key(ob, "location", f + dur, loc)
        key(ob, "scale", f, sc * 0.5, "CUBIC", "EASE_OUT")
        key(ob, "scale", f + max(4, dur // 2), sc)
    if spin:
        key(ob, "rotation_euler", f, (ro.x, ro.y, ro.z + rad(spin)), "CUBIC", "EASE_OUT")
        key(ob, "rotation_euler", f + dur, ro)
    ob.location, ob.scale, ob.rotation_euler = loc, sc, ro


# --- cameras --------------------------------------------------------------------------------------------------------

def _spline(P, u):
    """A smooth curve through points P (n, k) spaced evenly over u in 0..1 (Catmull-Rom)."""
    P = np.asarray(P, float)
    n = len(P) - 1
    if n == 1:
        return P[0] + (P[1] - P[0]) * u
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    x = min(max(u, 0.0), 1.0) * n
    i = min(int(x), n - 1)
    t = x - i
    a, b, c, d = Q[i:i + 4]
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)


class Film:
    """The cameras of one scene: each shot adds a camera, its aim and a marker that switches to it."""

    def __init__(self, scene, coll, near=0.25):
        self.scene, self.coll, self.near, self.shots = scene, coll, near, []     # near: nothing closer than this is drawn; larger keeps far layers apart

    def shot(self, name, f0, f1, path, lens=35.0, ease=0.0, fstop=None, times=None, parent=None):
        """path: [(camera position, point it looks at)] or with a lens per key; ease 0 keeps a steady pace, 1 starts and
        ends at rest; times: when each key falls, 0 to 1 (evenly spaced when left out); parent: the path rides on it."""
        cd = D.cameras.new(name)
        cd.clip_start, cd.clip_end, cd.sensor_fit, cd.lens = self.near, 3000.0, "AUTO", lens
        cam = obj(name, cd, self.coll, parent=parent)
        aim = empty(f"{name}_Aim", self.coll, size=0.25, kind="SPHERE", parent=parent)
        c = cam.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"
        P = [tuple(k[0]) + tuple(k[1]) + (k[2] if len(k) > 2 else lens,) for k in path]
        if len(P) == 1:
            P = P * 2
        step = 3
        for f in list(range(f0, f1 + 2, step)) + [f1 + 2]:
            u = (f - f0) / max(1, f1 - f0)
            u = u * (1 - ease) + ease * (u * u * (3 - 2 * u)) if 0 <= u <= 1 else u
            if times:
                u = float(np.interp(u, times, np.linspace(0, 1, len(times))))
            q = _spline(P, u)
            key(cam, "location", f, tuple(q[:3]), "LINEAR")
            key(aim, "location", f, tuple(q[3:6]), "LINEAR")
            if any(abs(p[6] - P[0][6]) > 1e-6 for p in P):
                key(cd, "lens", f, float(q[6]), "LINEAR")
        if fstop:
            cd.dof.use_dof = True
            cd.dof.focus_object, cd.dof.aperture_fstop = aim, fstop
        m = self.scene.timeline_markers.new(name, frame=f0)
        m.camera = cam
        self.shots.append((name, f0, f1, cam))
        return cam


def around(c, r, az, el):
    """A camera place r metres from c: az degrees from +x round z, el degrees up."""
    a, e = rad(az), rad(el)
    return (c[0] + r * math.cos(a) * math.cos(e), c[1] + r * math.sin(a) * math.cos(e), c[2] + r * math.sin(e))


# --- scene, sky and sun ---------------------------------------------------------------------------------------------

SLIDERS = {
    "night": (0.0, 0.0, 1.0, "0 day, 1 night: sky, sun and stars"),
    "dusk": (0.0, 0.0, 1.0, "0 day, 1 sunset: warm low sun and orange sky"),
    "storm": (0.0, 0.0, 1.0, "0 clear, 1 heavy grey sky and dim sun"),
}


def controls(name, coll, loc, sliders):
    """An arrow with the scene's sliders as custom properties (Object Properties > Custom Properties)."""
    ob = empty(name, coll, loc, 1.2, "SINGLE_ARROW")
    for k, (v, lo, hi, text) in sliders.items():
        ob[k] = float(v)
        ob.id_properties_ui(k).update(min=lo, max=hi, soft_min=lo, soft_max=hi, description=text)
    return ob


def new_scene(name, town, seconds):
    s = D.scenes.new(name)
    for a in ("engine", "resolution_percentage", "use_motion_blur", "motion_blur_shutter"):
        setattr(s.render, a, getattr(town.render, a))
    s.render.resolution_x, s.render.resolution_y, s.render.fps, s.render.fps_base = 1080, 1920, FPS, 1.0
    s.render.motion_blur_position = "START"  # the blur reaches forward only, so a pose that jumps at a cut does not smear
    te, se = town.eevee, s.eevee
    for a in dir(te):
        if a.startswith("_") or a in ("bl_rna", "rna_type"):
            continue
        try:
            setattr(se, a, getattr(te, a))
        except (AttributeError, TypeError, ValueError):
            pass
    s.view_settings.view_transform = town.view_settings.view_transform
    s.view_settings.look = town.view_settings.look
    s.view_settings.exposure = 0.3
    grade = town.compositing_node_group.copy()
    grade.name = f"{name}_Grade"
    for n in grade.nodes:
        if n.bl_idname == "CompositorNodeRLayers":
            n.scene = s
    s.compositing_node_group = grade
    s.frame_start, s.frame_end = 1, int(seconds * FPS)
    return s


def sky(scene, ctrl, coll, az=-60.0, el=48.0, dusk_el=9.0, sun=3.4, haze="#D6ECF7", low="#A9DAF5", high="#3F95DE",
        clouds=0.55, ambient=0.95, dusk_az=None, moon=0.45, dim=None, night_ev=0.92):
    """The world and the sun, both driven by the sliders night, dusk and storm on ctrl; the slider dim, if named, takes light away
    (deep water)."""
    w = D.worlds.new(f"{scene.name}_Sky")
    scene.world = w
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    g = G(nt)
    v = {k: prop(ctrl, k) for k in SLIDERS}
    night, dusk, storm = (g.value(f"{k}", **{k: v[k]}) for k in ("night", "dusk", "storm"))
    d = g.coord("Generated")
    x, y, z = d.xyz
    day = g.ramp(z, [(0.0, haze), (0.03, haze), (0.12, low), (0.55, high)])
    sun_set = g.ramp(z, [(0.0, "#FFC07A"), (0.05, "#FFA85E"), (0.16, "#F58A6B"), (0.34, "#A76FA0"), (0.8, "#3E4A86")])
    dark = g.ramp(z, [(0.0, "#2B3F6C"), (0.1, "#1D2C55"), (0.6, "#0B1230")])
    grey = g.ramp(z, [(0.0, "#A7B2BA"), (0.15, "#7E8A95"), (0.7, "#56616D")])
    grey = g.mix(night, grey, g.ramp(z, [(0.0, "#2E3640"), (0.15, "#20262E"), (0.7, "#141920")]))     # a storm at night is dark
    # clouds: noise on a flat layer overhead, thin near the horizon
    t = g.max(z, 0.0) + 0.16
    drift = g.value("frame * 0.0006")
    p = g.vec(x / t + drift, y / t, 0.0)
    n = g.noise(p, 0.9, 5.0, 0.56)
    puff = g.step(n, 0.52, 0.66) * g.step(z, 0.02, 0.16) * clouds
    lit = g.mix(dusk, "#FFFFFF", "#FFC9A0")
    lit = g.mix(night, lit, "#26345E")
    lit = g.mix(storm, lit, g.mix(night, "#8C97A1", "#2B323B"))
    c = g.mix(dusk, day, sun_set)
    c = g.mix(night, c, dark)
    c = g.mix(storm, c, grey)
    c = g.mix(g.max(puff, storm * g.step(n, 0.3, 0.7) * 0.5), c, lit)
    star = g.step(g.voronoi(d, 95.0), 0.045, 0.02) * g.gt(g.noise(d, 21.0, 0.0), 0.56) * night * g.step(z, 0.03, 0.2)
    c = g.mix(star, c, "#FFFFFF")
    seen = g.node("ShaderNodeBackground")
    g.put(seen.inputs[0], c)
    g.put(seen.inputs[1], 1.0 - 0.15 * storm)
    lightc = g.mix(0.35, c, "#FFFFFF", "MULTIPLY")
    amb = g.node("ShaderNodeBackground")
    g.put(amb.inputs[0], lightc)
    less = 1.0 - 0.55 * g.value("d", d=prop(ctrl, dim)) if dim else 1.0
    g.put(amb.inputs[1], (1.0 - 0.52 * night) * (1.0 - 0.28 * dusk) * ambient * less)
    lp = g.node("ShaderNodeLightPath")
    mx = g.node("ShaderNodeMixShader")
    g.put(mx.inputs[0], lp.outputs["Is Camera Ray"])
    nt.links.new(amb.outputs[0], mx.inputs[1])
    nt.links.new(seen.outputs[0], mx.inputs[2])
    o = g.node("ShaderNodeOutputWorld")
    nt.links.new(mx.outputs[0], o.inputs["Surface"])
    ld = D.lights.new(f"{scene.name}_Sun", "SUN")
    ld.angle = rad(2.0)
    ob = obj(f"{scene.name}_Sun", ld, coll, (0, 0, 12))
    if dim:
        drive(ld, "energy", f"({sun} * (1 - night) * (1 - 0.82 * storm) * (1 - 0.3 * dusk) + {moon} * night) * (1 - 0.80 * dim)", dim=prop(ctrl, dim), **v)
    else:
        drive(ld, "energy", f"{sun} * (1 - night) * (1 - 0.82 * storm) * (1 - 0.3 * dusk) + {moon} * night", **v)
    for i, (dc, sc, nc) in enumerate(((1.0, 1.0, 0.50), (0.95, 0.60, 0.66), (0.86, 0.33, 1.0))):
        drive(ld, "color", f"({dc} * (1 - dusk) + {sc} * dusk) * (1 - night) + {nc} * night", i, night=v["night"], dusk=v["dusk"])
    # the sun shines along its -z: turned by 90 - elevation about x, then about z so that it stands at azimuth az
    ob.rotation_euler = (rad(90 - el), 0.0, rad(az + 90))
    drive(ob, "rotation_euler", f"{rad(90 - el):.5f} + {rad(el - dusk_el):.5f} * dusk * (1 - night)", 0, night=v["night"], dusk=v["dusk"])
    if dusk_az is not None:
        drive(ob, "rotation_euler", f"{rad(az + 90):.5f} + {rad(dusk_az - az):.5f} * dusk * (1 - night)", 2, night=v["night"], dusk=v["dusk"])
    drive(scene, "view_settings.exposure", f"0.28 + {night_ev} * night + 0.1 * storm", night=v["night"], storm=v["storm"])
    return ob


def geometry_nodes(ob, name, build):
    """Gives ob a Geometry Nodes modifier; build(g, geometry socket) returns the socket to put out."""
    ng = D.node_groups.get(name)
    if ng is None:
        ng = D.node_groups.new(name, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        g = G(ng)
        i, o = g.node("NodeGroupInput"), None
        res = build(g, V(g, i.outputs[0]))
        o = g.node("NodeGroupOutput")
        g.put(o.inputs[0], res)
    md = ob.modifiers.new(name, "NODES")
    md.node_group = ng
    return md


def lamp(name, coll, loc, color, energy, radius=0.08, kind="POINT", parent=None, shadow=True, size=(1, 1), rot=(0, 0, 0)):
    ld = D.lights.new(name, kind)
    ld.color, ld.energy, ld.use_shadow = K.rgb(color)[:3], energy, shadow
    if kind == "AREA":
        ld.shape = "RECTANGLE"
        ld.size, ld.size_y = size
    else:
        ld.shadow_soft_size = radius
    return obj(name, ld, coll, loc, rot, parent)


def link_light(light, coll, include=True):
    """The light reaches only coll (include), or everything except coll."""
    rc = D.collections.new(f"{light.name}_Receivers")
    light.light_linking.receiver_collection = rc
    rc.children.link(coll)
    rc.collection_children[0].light_linking.link_state = "INCLUDE" if include else "EXCLUDE"


# --- people ---------------------------------------------------------------------------------------------------------

def person(name, coll, shirt, pants, skin="#D9A27A", hair="#2A1E18", style="crop", cap=None, shorts=False,
           shoes="#3A3A40", scale=1.0, long_sleeves=False, dress=False, trim=None):
    def c(part, hexcol, base="Toy_Shirt_1", rough=0.55):
        return K.cloth(f"EW_{name}_{part}", hexcol, rough, base).name
    top = c("Shirt", shirt)
    legs = c("Pants", pants)
    spec = dict(skin=skin, hair=c("Hair", hair, "Toy_Hair_1", 0.62), cap=c("Cap", cap) if cap else None, style=style, shirt=top,
                pants=legs, shoes=c("Shoes", shoes, "Toy_Shoes_1"), trim=c("Trim", trim) if trim else top,
                stripe="Toy_Skin" if shorts else legs, dress=dress, shorts=shorts, long_sleeves=long_sleeves)
    p = K.Person(name, spec, coll, scale)
    p.legs = {}
    return p


REST = {b[0]: (0.0, 0.0, 0.0) for b in K.BONES}


def pose(p, f, interp="BEZIER", **bones):
    """Keys every bone at frame f: the ones named (arm_L=(x, y, z) degrees; x out to the side, z forward), the rest at rest."""
    q = dict(REST)
    q.update({b.replace("_", "."): v for b, v in bones.items()})
    for b, v in q.items():
        key(p.rig.pose.bones[b], "rotation_euler", f, tuple(rad(a) for a in v), interp)


def stand(p, f, loc, heading=0.0, pitch=0.0, roll=0.0, interp="BEZIER"):
    key(p.rig, "location", f, tuple(loc), interp)
    key(p.rig, "rotation_euler", f, (rad(roll), rad(pitch), rad(heading)), interp)


def hold(p, f):
    """Keys the person's present pose and place again at frame f, so nothing drifts towards a later key (before a cut)."""
    for path in ("location", "rotation_euler"):
        key(p.rig, path, f, tuple(getattr(p.rig, path)), "CONSTANT")
    for b in REST:
        key(p.rig.pose.bones[b], "rotation_euler", f, tuple(p.rig.pose.bones[b].rotation_euler), "CONSTANT")


def face(p, f, kind):
    key(p.body, '["toy_face"]', f, K.FACE[kind], "CONSTANT")


def blink(p, frames_, back):
    for f in frames_:
        face(p, f, "blink")
        face(p, f + 4, back)


def walk(p, f0, f1, a, b, ground=None, stride=0.75, swing=26.0, arm=20.0, extra=None):
    """Walks from a to b between two frames; ground(x, y) gives the height under the feet."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    n = max(2, int(round(L / (stride * p.scale))))
    h = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
    for k in range(2 * n + 1):
        u = k / (2 * n)
        q = a.lerp(b, u)
        if ground:
            q.z = ground(q.x, q.y)
        q.z += 0.03 * p.scale * (k % 2)
        f = f0 + (f1 - f0) * u
        stand(p, f, q, h, interp="LINEAR")
        s = 0.0 if k % 2 else (1.0 if (k // 2) % 2 == 0 else -1.0)
        e = 0.35 if k in (0, 2 * n) else 1.0
        bones = dict(leg_L=(0, 0, s * swing * e), leg_R=(0, 0, -s * swing * e), arm_L=(0, 0, -s * arm * e), arm_R=(0, 0, s * arm * e))
        bones.update(extra or {})
        pose(p, f, **bones)
    return h


def show_person(p, f, on=True):
    """Shows or hides a person and what hangs on the rig, except held things with shots of their own ("own_vis", see stuff.own)."""
    show(p.body, f, on)
    for o in p.rig.children_recursive:
        if o is not p.body and o.type != "EMPTY" and not o.get("own_vis"):
            show(o, f, on)


def font():
    return D.fonts.get("Inter ExtraBold") or next(iter(D.fonts))


def label(name, coll, body, loc, size=0.4, color="#FFD42A", rot=(90, 0, 0), f0=None, f1=None):
    """A callout: bright letters with a dark outline just behind. It lives in the scene's Labels collection."""
    if "Label_Dark" not in M:
        shader("Label_Dark", "#1A1C22", lambda g: g.out_glow("#14161B", 1.0))
    key_ = f"Label_{color[1:]}"
    if key_ not in M:
        shader(key_, color, lambda g: g.out_glow(color, 1.35))
    out = []
    for k, (mat, off, z) in enumerate(((key_, 0.0, 0.0), ("Label_Dark", 0.075 * size, -0.02 * size))):
        cu = D.curves.new(f"{name}{'_Edge' if k else ''}", "FONT")
        cu.body, cu.font, cu.size, cu.offset, cu.extrude = body, font(), size, off, 0.006
        cu.align_x, cu.align_y, cu.resolution_u = "CENTER", "CENTER", 3
        cu.materials.append(D.materials[M[mat]])
        ob = obj(cu.name, cu, coll, loc, rot)
        ob.visible_shadow = False
        if k:
            ob.parent = out[0]
            ob.location, ob.rotation_euler = (0, 0, z), (0, 0, 0)
        out.append(ob)
    if f0 is not None:
        for ob in out:
            show(ob, 1, False)
            show(ob, f0, True)
            show(ob, f1, False)
        sc = out[0].scale.copy()
        key(out[0], "scale", f0, sc * 0.05, "BACK", "EASE_OUT")
        key(out[0], "scale", f0 + 10, sc)
        key(out[0], "scale", f1 - 6, sc, "BACK", "EASE_IN")
        key(out[0], "scale", f1, sc * 0.05)
    return out[0]


def splash(name, coll, loc, f, power=1.0, n=26, mat="Droplet", parent=None, seed=3, spread=1.0, ring=1.0):
    """Drops thrown up at frame f that fall back, and a ring that spreads on the water (ring: its size, None for no ring)."""
    rng = random.Random(seed)
    base = D.meshes.get(f"EW_Drop_{mat}")
    if base is None:
        base = Geo().ball(0, 0, 0, 1, 1, 1, mat, 1).mesh(f"EW_Drop_{mat}", 180)
    for k in range(n):
        a, up, out = rng.random() * TAU, rng.uniform(2.2, 5.2) * power, rng.uniform(0.35, 1.7) * power * spread
        size = rng.uniform(0.05, 0.15) * (0.6 + 0.4 * power)
        ob = obj(f"{name}_Drop_{k:02d}", base, coll, loc, scale=size, parent=parent)
        air = 2 * up / 9.8
        r0 = rng.uniform(0.0, 0.45) * power * spread
        show(ob, 1, False)
        show(ob, f, True)
        nk = 7
        for j in range(nk + 1):
            t = air * j / nk
            p = (loc[0] + math.cos(a) * (r0 + out * t), loc[1] + math.sin(a) * (r0 + out * t), loc[2] + up * t - 4.9 * t * t)
            key(ob, "location", f + t * FPS, p, "LINEAR")
        key(ob, "scale", f, (size, size, size * 1.5))
        key(ob, "scale", f + air * FPS, (size * 0.6,) * 3)
        show(ob, int(f + air * FPS) + 1, False)
    if ring:           # a flat band of foam that widens and fades (its alpha is the object colour's)
        me = D.meshes.get("EW_Ring")
        if me is None:
            A = np.array([[(r * math.cos(TAU * k / 48), r * math.sin(TAU * k / 48), 0.0) for r in (1.0, 0.88, 0.74)] for k in range(49)], float)
            U = np.array([[(k / 6.0, r) for r in (1.0, 0.5, 0.0)] for k in range(49)], float)
            me = Geo().add(s_grid(A, U), "Ring").mesh("EW_Ring", 180)
        ob = obj(f"{name}_Ring", me, coll, (loc[0], loc[1], loc[2] + 0.11), parent=parent)
        ob.visible_shadow = False
        show(ob, 1, False)
        show(ob, f, True)
        for g_, s_, a_ in ((f, 0.25, 1.0), (f + 9, 1.15, 0.75), (f + 28, 1.9, 0.0)):
            key(ob, "scale", g_, (s_ * power * spread * ring, s_ * power * spread * ring, 1.0), "CUBIC", "EASE_OUT")
            key(ob, "color", g_, (1.0, 1.0, 1.0, a_), "LINEAR")
        show(ob, f + 29, False)
