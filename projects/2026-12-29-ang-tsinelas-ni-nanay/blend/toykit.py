"""Shared pieces for Jamy Boy episode 01: toy block people with a simple rig, their faces, materials and keyframe
helpers. Copied from the luck-number reel's luckkit.py; the faces are redrawn in the look of the user's Jamy Boy portrait
and the "jamy" hair style is new.

The body, hair and face art are the blocky town's toy look (projects/2026-12-19-blocky-town/blend/toy_look.py), copied
here so this project stands on its own. The rig (shoulder, hip and neck pivots) comes from the luck-number reel. The
16 faces: 0 smile, 1 grin, 2 worried, 3 angry, 4 surprised, 5 wink, 6 laugh, 7 determined, 8 pout, 9 ashamed,
10 talk_smile (pairs with smile for lip flaps), 11 talk_worried (pairs with worried), 12 sad, 13 gentle, 14 teary, 15 blink.

A person faces +X with the left side at +Y. Pose rotations, in degrees, for every bone (hips, torso, head, arm.L,
arm.R, leg.L, leg.R):  x tilts sideways (arm.L +x and arm.R -x raise the arms out to the sides),  z swings
forward (arms and legs +z swing forward and up; head and torso -z bow forward),  y turns about the bone (head +y looks
to its left).
"""
import math
import zlib

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

D = bpy.data
FPS = 30
HIP, SHOULDER = 0.76, 1.30
HEAD = (0.38, 0.44, 0.42, 1.63)          # depth, width, height, centre height
FACE_Z0 = HEAD[3] - HEAD[2] / 2
TORSO_X = 0.14
FACE_NAMES = ["smile", "grin", "worried", "angry", "surprised", "snore", "laugh", "determined",
              "pout", "ashamed", "talk_smile", "talk_worried", "sad", "gentle", "teary", "blink"]
FACE = {n: i for i, n in enumerate(FACE_NAMES)}


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(hexstr, alpha=1.0):
    h = hexstr.lstrip("#")
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (alpha,)


def pick(name, salt, table):
    h = zlib.crc32(f"{name}/{salt}".encode()) / 2 ** 32
    total = sum(w for _, w in table)
    for value, w in table:
        h -= w / total
        if h < 0:
            return value
    return table[-1][0]


# --- shapes (from toy_look.py)

_SHAPES = {}


def rounded_box(dims, r, seg, cuts=(), taper=None):
    key = (tuple(round(d, 4) for d in dims), round(r, 4), seg, tuple(round(c, 4) for c in cuts), taper)
    if key in _SHAPES:
        return _SHAPES[key]
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        x, y, z = v.co.x * dims[0], v.co.y * dims[1], v.co.z * dims[2]
        if taper and z > 0:
            x, y = x * taper[0], y * taper[1]
        v.co = Vector((x, y, z))
    bm.normal_update()
    sides = [f.normal.copy() for f in bm.faces]
    small = min(dims[2], dims[0] * (taper[0] if taper else 1.0), dims[1] * (taper[1] if taper else 1.0))
    r = min(r, 0.49 * small)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, offset_type="OFFSET", segments=seg, profile=0.5,
                    affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    flat = [f for f in bm.faces if len(f.verts) == 4 and any(f.normal.dot(n) > 0.99999 for n in sides)]
    inset = min(0.012, 0.3 * r)
    # a face narrower than twice the inset turns inside out and lies over the surface: rendered, it flickers as a dark
    # line (found on every hair shell, side panel and thin lock). Such a narrow strip needs no inset
    flat = [f for f in flat if min(e.calc_length() for e in f.edges) > 2.5 * inset]
    bmesh.ops.inset_individual(bm, faces=flat, thickness=inset, use_even_offset=True)
    for c in cuts:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0.0, 0.0, c),
                               plane_no=(0.0, 0.0, 1.0))
    bm.verts.index_update()
    bm.normal_update()
    shape = (np.array([v.co[:] for v in bm.verts]), [tuple(v.index for v in f.verts) for f in bm.faces],
             np.array([f.calc_center_median()[:] for f in bm.faces]), np.array([f.normal[:] for f in bm.faces]))
    bm.free()
    _SHAPES[key] = shape
    return shape


def cone(radius, height, segments=16):
    key = ("cone", radius, height, segments)
    if key not in _SHAPES:
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=0.0, depth=height)
        bm.verts.index_update()
        bm.normal_update()
        _SHAPES[key] = (np.array([v.co[:] for v in bm.verts]), [tuple(v.index for v in f.verts) for f in bm.faces],
                        np.array([f.calc_center_median()[:] for f in bm.faces]), np.array([f.normal[:] for f in bm.faces]))
        bm.free()
    return _SHAPES[key]


def place(x, y, z, rot=None):
    M = Matrix.Translation((x, y, z)) @ (rot.to_4x4() if rot is not None else Matrix())
    return np.array(M)


class Assembly:
    """Shapes gathered into one mesh: per face a material name and a UV mode, per vertex a tag."""

    def __init__(self):
        self.V, self.F, self.mats, self.uv, self.flat, self.tags, self.n = [], [], [], [], [], [], 0

    def add(self, shape, M, mat, tag=None, uv=0, flat_below=None):
        V, F, C, N = shape
        R, t = M[:3, :3], M[:3, 3]
        Vw, Cw, Nw = V @ R.T + t, C @ R.T + t, N @ R.T
        self.V.append(Vw)
        self.F.extend(tuple(i + self.n for i in f) for f in F)
        self.mats.extend(mat(c, n) if callable(mat) else mat for c, n in zip(Cw, Nw))
        self.uv.extend([0 if uv == 1 and n[0] <= 0.2 else uv for n in Nw])
        self.flat.extend([flat_below is not None and n[2] < flat_below for n in Nw])
        self.tags.extend([tag] * len(V))
        self.n += len(V)

    def mesh(self, name, smooth=True):
        V = np.vstack(self.V)
        me = D.meshes.new(name)
        me.from_pydata(V.tolist(), [], self.F)
        slots = list(dict.fromkeys(self.mats))
        for k in slots:
            me.materials.append(D.materials[k])
        index = {k: i for i, k in enumerate(slots)}
        me.polygons.foreach_set("material_index", [index[k] for k in self.mats])
        me.polygons.foreach_set("use_smooth", [smooth and not f for f in self.flat])
        sizes = np.array([len(f) for f in self.F])
        loop_v = np.fromiter((i for f in self.F for i in f), dtype=np.int64, count=int(sizes.sum()))
        mode = np.repeat(np.array(self.uv), sizes)
        P = V[loop_v]
        uv = np.zeros((len(loop_v), 2))
        face = mode == 1
        uv[face, 0] = (P[face, 1] + HEAD[1] / 2) / HEAD[1]
        uv[face, 1] = (P[face, 2] - FACE_Z0) / HEAD[2]
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
        me.update()
        return me, V, np.array([t or "" for t in self.tags])


# --- face art (cells 0 to 7 as in toy_look.py, 8 to 15 new)

INK, WHITE = (0.11, 0.105, 0.13), (1.0, 1.0, 1.0)
IRIS = (0.34, 0.19, 0.11)
MOUTH, TONGUE, BLUSH, TEETH = (0.42, 0.11, 0.16), (0.93, 0.47, 0.52), (1.0, 0.55, 0.62), (1.0, 1.0, 0.98)
TEAR = (0.50, 0.80, 1.0)


class Canvas:
    def __init__(self, atlas, col, row, size, x0, x1, y0, y1):
        h = atlas.shape[0]
        self.px = atlas[h - (row + 1) * size:h - row * size, col * size:(col + 1) * size]
        self.size, self.x0, self.y0 = size, x0, y0
        self.dx, self.dy = (x1 - x0) / size, (y1 - y0) / size
        self.aa = (self.dx + self.dy) / 2

    def paint(self, sdf, box, color, alpha=1.0):
        bx0, by0, bx1, by1 = box
        i0 = max(0, int((bx0 - self.x0) / self.dx) - 2)
        i1 = min(self.size, int((bx1 - self.x0) / self.dx) + 3)
        j0 = max(0, int((by0 - self.y0) / self.dy) - 2)
        j1 = min(self.size, int((by1 - self.y0) / self.dy) + 3)
        if i0 >= i1 or j0 >= j1:
            return
        X, Y = np.meshgrid(self.x0 + (np.arange(i0, i1) + 0.5) * self.dx, self.y0 + (np.arange(j0, j1) + 0.5) * self.dy)
        cov = (np.clip(0.5 - sdf(X, Y) / self.aa, 0.0, 1.0) * alpha)[..., None]
        dst = self.px[j0:j1, i0:i1]
        a = dst[..., 3:4]
        out_a = cov + a * (1 - cov)
        dst[..., :3] = np.where(out_a > 0, (np.array(color) * cov + dst[..., :3] * a * (1 - cov)) / np.maximum(out_a, 1e-6), 0)
        dst[..., 3:4] = out_a


def ell(cx, cy, rx, ry, ang=0.0):
    c, s = math.cos(ang), math.sin(ang)

    def f(X, Y):
        u, v = (X - cx) * c + (Y - cy) * s, -(X - cx) * s + (Y - cy) * c
        return (np.sqrt((u / rx) ** 2 + (v / ry) ** 2) - 1.0) * min(rx, ry)
    return f


def polyline(pts):
    pts = np.asarray(pts, float)

    def f(X, Y):
        d = np.full(X.shape, 1e9)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            px, py, ex, ey = X - ax, Y - ay, bx - ax, by - ay
            h = np.clip((px * ex + py * ey) / max(ex * ex + ey * ey, 1e-12), 0.0, 1.0)
            d = np.minimum(d, np.hypot(px - ex * h, py - ey * h))
        return d
    return f


def stroke(pts, w):
    f = polyline(pts)
    return lambda X, Y: f(X, Y) - w / 2


def bez(p0, p1, p2, n=40):
    t = np.linspace(0.0, 1.0, n)[:, None]
    p0, p1, p2 = (np.array(p, float) for p in (p0, p1, p2))
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2


def filled(pts):
    pts = np.asarray(pts, float)
    edge = polyline(np.vstack([pts, pts[:1]]))

    def f(X, Y):
        inside = np.zeros(X.shape, bool)
        for (ax, ay), (bx, by) in zip(pts, np.roll(pts, -1, 0)):
            cross = (ay > Y) != (by > Y)
            xi = (bx - ax) * (Y - ay) / np.where(by == ay, 1e-12, by - ay) + ax
            inside ^= cross & (X < xi)
        d = edge(X, Y)
        return np.where(inside, -d, d)
    return f


def ring(sdf, w):
    return lambda X, Y: np.abs(sdf(X, Y)) - w / 2


def bbox(pts, m=0.02):
    pts = np.asarray(pts, float)
    return (pts[:, 0].min() - m, pts[:, 1].min() - m, pts[:, 0].max() + m, pts[:, 1].max() + m)


EYE_X, EYE_Y = 0.068, 0.012


def eye(cv, cx, rx=0.033, ry=0.045, look=(0.0, 0.0), pupil=0.015, welled=False):
    e = ell(cx, EYE_Y, rx, ry)
    box = (cx - rx - 0.012, EYE_Y - ry - 0.012, cx + rx + 0.012, EYE_Y + ry + 0.012)
    cv.paint(e, box, WHITE)
    px, py = cx + look[0], EYE_Y - 0.004 + look[1]
    cv.paint(lambda X, Y: np.maximum(ell(px, py, pupil, pupil * 1.15)(X, Y), e(X, Y)), box, INK)
    cv.paint(ell(px + 0.0045, py + 0.0055, pupil * 0.34, pupil * 0.34), box, WHITE)
    if welled:  # tears filling the lower part of the eye
        cv.paint(lambda X, Y: np.maximum(e(X, Y), Y - (EYE_Y - ry * 0.35)), box, TEAR, 0.85)
        cv.paint(ell(cx - rx * 0.35, EYE_Y - ry * 0.55, rx * 0.16, ry * 0.10), box, WHITE, 0.9)
    cv.paint(ring(e, 0.0056), box, INK)


def shut(cv, cx, lift=0.046, w=0.011):
    pts = bez((cx - 0.032, EYE_Y - 0.012), (cx, EYE_Y + lift), (cx + 0.032, EYE_Y - 0.012))
    cv.paint(stroke(pts, w), bbox(pts), INK)


def line(cv, pts, w=0.0095, color=INK):
    cv.paint(stroke(pts, w), bbox(pts), color)


def brows(cv, y=0.068, arch=0.012, tilt=0.0, w=0.0095):
    """tilt > 0 lifts the inner ends (worried), tilt < 0 lowers them (angry)."""
    for s in (-1, 1):
        cx = s * EYE_X
        outer, inner = (cx + s * 0.031, y - tilt / 2), (cx - s * 0.031, y + tilt / 2)
        line(cv, bez(outer, (cx, y + arch), inner), w)


def open_mouth(cv, half, depth, top=-0.046, tongue=True, teeth=True):
    pts = np.vstack([[(-half, top), (half, top)], bez((half, top), (0.0, top - depth), (-half, top))[1:-1]])
    m = filled(pts)
    box = bbox(pts)
    cv.paint(m, box, MOUTH)
    if teeth:
        cv.paint(lambda X, Y: np.maximum(m(X, Y), (top - 0.011) - Y), box, TEETH)
    if tongue:
        cv.paint(lambda X, Y: np.maximum(m(X, Y), ell(0.0, top - depth * 0.62, half * 0.5, depth * 0.24)(X, Y)), box, TONGUE)
    cv.paint(ring(m, 0.0075), box, INK)


def shape_mouth(cv, pts, tongue=None, teeth_top=None):
    """A filled mouth from an outline; tongue (cx, cy, rx, ry) and a band of top teeth below y teeth_top."""
    m = filled(pts)
    box = bbox(pts)
    cv.paint(m, box, MOUTH)
    if teeth_top is not None:
        cv.paint(lambda X, Y: np.maximum(m(X, Y), (teeth_top - 0.012) - Y), box, TEETH)
    if tongue is not None:
        cv.paint(lambda X, Y: np.maximum(m(X, Y), ell(*tongue)(X, Y)), box, TONGUE)
    cv.paint(ring(m, 0.0075), box, INK)


def drop(cv, cx, cy, r=0.013, color=TEAR):
    """A drop of sweat or a tear: round below, pointed on top, with an ink edge."""
    body = ell(cx, cy, r, r)
    tip = filled(((cx - r * 0.92, cy + r * 0.35), (cx, cy + r * 2.5), (cx + r * 0.92, cy + r * 0.35)))
    sdf = lambda X, Y: np.minimum(body(X, Y), tip(X, Y))  # noqa: E731
    box = (cx - 2 * r, cy - 2 * r, cx + 2 * r, cy + 3.4 * r)
    cv.paint(lambda X, Y: sdf(X, Y) - 0.0035, box, INK)
    cv.paint(sdf, box, color)
    cv.paint(ell(cx - r * 0.35, cy + r * 0.1, r * 0.25, r * 0.32), box, WHITE, 0.8)


def tear_stream(cv, cx, top, length, w=0.017):
    pts = bez((cx, top), (cx + 0.006, top - length * 0.5), (cx - 0.003, top - length))
    cv.paint(stroke(pts, w + 0.008), bbox(pts, 0.03), INK)
    cv.paint(stroke(pts, w), bbox(pts, 0.03), TEAR)
    cv.paint(stroke(pts[: len(pts) // 2], w * 0.3), bbox(pts, 0.03), WHITE, 0.7)


def star(cx, cy, r_out, r_in, n=4, rot=math.pi / 4):
    pts = [(cx + (r_out if k % 2 == 0 else r_in) * math.cos(rot + k * math.pi / n),
            cy + (r_out if k % 2 == 0 else r_in) * math.sin(rot + k * math.pi / n)) for k in range(2 * n)]
    return filled(pts)


def deye(cv, cx, rx=0.021, ry=0.029, look=(0.0, 0.0), welled=False):
    """The reference look's eye: a solid dark oval with a white catchlight (welled adds tears in the lower part)."""
    x, y = cx + look[0], EYE_Y + look[1]
    e = ell(x, y, rx, ry)
    box = (x - rx - 0.01, y - ry - 0.01, x + rx + 0.01, y + ry + 0.01)
    cv.paint(e, box, INK)
    if welled:
        cv.paint(lambda X, Y: np.maximum(e(X, Y), Y - (y - ry * 0.30)), box, TEAR, 0.92)
        cv.paint(ell(x - rx * 0.30, y - ry * 0.52, rx * 0.22, ry * 0.12), box, WHITE, 0.85)
    if not welled:      # an earlier film: depth in the eye, a warm brown glow low in it, as light passes through the iris
        inner = ell(x, y - ry * 0.10, rx * 0.74, ry * 0.76)
        cv.paint(lambda X, Y: np.maximum(inner(X, Y), Y - (y - ry * 0.12)), box, IRIS, 0.9)
    cv.paint(ell(x + rx * 0.31, y + ry * 0.35, rx * 0.40, ry * 0.32), box, WHITE)
    cv.paint(ell(x - rx * 0.36, y - ry * 0.44, rx * 0.15, ry * 0.11), box, WHITE, 0.85)     # a second, small shine
    if welled:
        cv.paint(ell(x - rx * 0.28, y + ry * 0.05, rx * 0.16, ry * 0.13), box, WHITE, 0.9)


def happy_eye(cv, cx, lift=0.030, w=0.0105):
    """Closed, smiling eye: an arch."""
    pts = bez((cx - 0.026, EYE_Y - 0.010), (cx, EYE_Y + lift), (cx + 0.026, EYE_Y - 0.010))
    cv.paint(stroke(pts, w), bbox(pts), INK)


def closed_eye(cv, cx, w=0.0095):
    """Closed, relaxed eye: a shallow curve down."""
    pts = bez((cx - 0.025, EYE_Y + 0.004), (cx, EYE_Y - 0.012), (cx + 0.025, EYE_Y + 0.004))
    cv.paint(stroke(pts, w), bbox(pts), INK)


def blush(cv, alpha=0.6, lines=False):
    for s in (-1, 1):
        cx = s * 0.108
        cv.paint(ell(cx, -0.034, 0.028, 0.015), (cx - 0.04, -0.06, cx + 0.04, -0.01), BLUSH, alpha)
        if lines:
            for k in (-1, 0, 1):
                x = cx + k * 0.012
                line(cv, ((x + 0.004, -0.026), (x - 0.004, -0.042)), 0.0042, (0.80, 0.30, 0.38))


def frown(cv, y=-0.080, half=0.031, depth=0.016, w=0.0098):
    line(cv, bez((-half, y), (0.0, y + depth), (half, y)), w)


def smile_line(cv, y=-0.062, half=0.040, depth=0.032, w=0.0105):
    line(cv, bez((-half, y), (0.0, y - depth), (half, y)), w)


def o_mouth(cv, cy=-0.076, rx=0.018, ry=0.024):
    o = ell(0.0, cy, rx, ry)
    box = (-rx - 0.02, cy - ry - 0.02, rx + 0.02, cy + ry + 0.02)
    cv.paint(o, box, MOUTH)
    cv.paint(ring(o, 0.0075), box, INK)


def draw_face(cv, kind):
    """16 expressions in the look of the user's Jamy Boy portrait: dark oval eyes with a catchlight, bold brows, small
    mouths. Cells 0 to 7 keep the toy town's expression names (the walkers use them). an earlier film adds light rosy
    cheeks to the faces that have none of their own."""
    if kind in (0, 1, 2, 4, 7, 8, 10, 11, 12, 14, 15):
        blush(cv, 0.30)
    if kind == 0:    # smile
        deye(cv, -EYE_X), deye(cv, EYE_X)
        brows(cv, y=0.066, arch=0.010, w=0.0115)
        smile_line(cv)
    elif kind == 1:  # grin, eyes closed
        happy_eye(cv, -EYE_X, 0.034), happy_eye(cv, EYE_X, 0.034)
        brows(cv, y=0.082, arch=0.012, w=0.011)
        open_mouth(cv, 0.048, 0.068, top=-0.050)
    elif kind == 2:  # worried
        deye(cv, -EYE_X, look=(0.0, 0.004)), deye(cv, EYE_X, look=(0.0, 0.004))
        brows(cv, y=0.070, arch=0.002, tilt=0.026, w=0.0115)
        frown(cv, y=-0.080, half=0.028, depth=0.013)
    elif kind == 3:  # angry
        deye(cv, -EYE_X, ry=0.021), deye(cv, EYE_X, ry=0.021)
        brows(cv, y=0.060, arch=0.0, tilt=-0.026, w=0.0135)
        frown(cv, y=-0.084, half=0.034, depth=0.020)
    elif kind == 4:  # surprised
        deye(cv, -EYE_X, rx=0.022, ry=0.031), deye(cv, EYE_X, rx=0.022, ry=0.031)
        brows(cv, y=0.090, arch=0.014, w=0.011)
        o_mouth(cv)
    elif kind == 5:  # snore (Ang Huling Bus: a passenger asleep with his mouth open; the wink was not needed)
        closed_eye(cv, -EYE_X), closed_eye(cv, EYE_X)
        brows(cv, y=0.064, arch=0.004, w=0.011)
        o_mouth(cv, cy=-0.080, rx=0.016, ry=0.022)
    elif kind == 6:  # laugh
        happy_eye(cv, -EYE_X, 0.036, 0.0115), happy_eye(cv, EYE_X, 0.036, 0.0115)
        brows(cv, y=0.086, arch=0.012, w=0.011)
        blush(cv, 0.6)
        open_mouth(cv, 0.058, 0.090, top=-0.046)
    elif kind == 7:  # determined
        deye(cv, -EYE_X, look=(0.004, 0.0)), deye(cv, EYE_X, look=(0.004, 0.0))
        brows(cv, y=0.066, arch=0.0, tilt=-0.012, w=0.0125)
        line(cv, ((-0.028, -0.074), (0.028, -0.074)), 0.0100)
    elif kind == 8:  # pout ("napasimangot")
        deye(cv, -EYE_X, ry=0.023, look=(-0.007, -0.003)), deye(cv, EYE_X, ry=0.023, look=(-0.007, -0.003))
        brows(cv, y=0.062, arch=-0.002, tilt=-0.020, w=0.0125)
        frown(cv, y=-0.082, half=0.030, depth=0.017, w=0.0105)
        line(cv, bez((-0.014, -0.093), (0.0, -0.100), (0.014, -0.093)), 0.0085)
    elif kind == 9:  # ashamed ("nahihiya"): eyes down, blush with lines, a small wavy mouth
        deye(cv, -EYE_X, rx=0.017, ry=0.023, look=(0.003, -0.010)), deye(cv, EYE_X, rx=0.017, ry=0.023, look=(0.003, -0.010))
        brows(cv, y=0.072, arch=0.004, tilt=0.024, w=0.011)
        blush(cv, 0.8, lines=True)
        xs = np.linspace(-0.026, 0.026, 40)
        line(cv, np.column_stack([xs, -0.082 + 0.0048 * np.sin(xs * 200)]), 0.0090)
    elif kind == 10:  # talking, smiling (pairs with 0)
        deye(cv, -EYE_X), deye(cv, EYE_X)
        brows(cv, y=0.066, arch=0.010, w=0.0115)
        open_mouth(cv, 0.040, 0.052, top=-0.056)
    elif kind == 11:  # talking, worried (pairs with 2)
        deye(cv, -EYE_X, look=(0.0, 0.004)), deye(cv, EYE_X, look=(0.0, 0.004))
        brows(cv, y=0.070, arch=0.002, tilt=0.026, w=0.0115)
        open_mouth(cv, 0.026, 0.040, top=-0.064, teeth=False)
    elif kind == 12:  # sad, a tear on the cheek (the portrait)
        deye(cv, -EYE_X, look=(0.0, -0.002)), deye(cv, EYE_X, look=(0.0, -0.002))
        brows(cv, y=0.072, arch=0.0, tilt=0.034, w=0.0125)
        frown(cv, y=-0.084, half=0.032, depth=0.018)
        drop(cv, EYE_X + 0.012, EYE_Y - 0.060, 0.0135)
    elif kind == 13:  # gentle (Nanay's warm smile, eyes closed)
        happy_eye(cv, -EYE_X, 0.024, 0.0095), happy_eye(cv, EYE_X, 0.024, 0.0095)
        brows(cv, y=0.072, arch=0.008, tilt=0.006, w=0.0105)
        blush(cv, 0.42)
        smile_line(cv, y=-0.066, half=0.030, depth=0.022, w=0.0098)
    elif kind == 14:  # teary
        deye(cv, -EYE_X, rx=0.021, ry=0.029, look=(0.0, -0.003), welled=True)
        deye(cv, EYE_X, rx=0.021, ry=0.029, look=(0.0, -0.003), welled=True)
        tear_stream(cv, EYE_X + 0.014, EYE_Y - 0.032, 0.090, 0.012)
        brows(cv, y=0.080, arch=0.002, tilt=0.034, w=0.011)
        xs = np.linspace(-0.032, 0.032, 50)
        line(cv, np.column_stack([xs, -0.084 + 18.0 * xs ** 2 + 0.0030 * np.sin(xs * 240)]), 0.0092)
    else:            # 15 blink: eyes closed, mouth neutral
        closed_eye(cv, -EYE_X), closed_eye(cv, EYE_X)
        brows(cv, y=0.066, arch=0.008, w=0.011)
        line(cv, ((-0.024, -0.074), (0.024, -0.074)), 0.0095)


def rebuild_faces(size=1024):
    """Redraws the packed Toy_Faces sheet as 4 x 4 cells in the Jamy Boy look and points Toy_Skin at the new layout.
    Cells 0 to 7 keep the toy town's expression names, so every walker keeps a fitting face."""
    px = np.zeros((4 * size, 4 * size, 4), np.float32)
    for k in range(16):
        draw_face(Canvas(px, k % 4, k // 4, size, -0.20, 0.20, -0.19, 0.19), k)
    img = D.images["Toy_Faces"]
    img.scale(4 * size, 4 * size)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    m = D.materials["Toy_Skin"]
    nt = m.node_tree
    tex = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeTexImage" and n.image == img)
    for n in nt.nodes:  # the old 4 x 2 lookup: rows (2) appears as a constant in two math nodes
        if n.bl_idname == "ShaderNodeMath":
            if n.operation == "SUBTRACT" and not n.inputs[0].is_linked and abs(n.inputs[0].default_value - 1.0) < 1e-6:
                n.inputs[0].default_value = 3.0
            if n.operation == "DIVIDE" and not n.inputs[1].is_linked and abs(n.inputs[1].default_value - 2.0) < 1e-6:
                n.inputs[1].default_value = 4.0
    return tex


LIP = (0.80, 0.27, 0.30)
FACE["calm"] = FACE["pout"]


def lashes(cv, kind):
    """Three short lashes at the outer corner of each eye; they hang down when the eyes are shut."""
    shut_ = {1: (1, 1), 6: (1, 1), 13: (1, 1), 15: (1, 1), 5: (1, 1)}.get(kind, (0, 0))
    for s, down in zip((-1, 1), shut_):
        cx, cy = s * EYE_X, EYE_Y
        if down:
            y0 = {15: 0.004}.get(kind, -0.008)
            for x, dx, dy in ((0.021, 0.013, -0.010), (0.026, 0.017, -0.003)):
                line(cv, ((cx + s * x, cy + y0), (cx + s * (x + dx), cy + y0 + dy)), 0.0062)
        else:
            for a, r0, L in ((22, 0.021, 0.017), (44, 0.023, 0.019), (66, 0.026, 0.015)):
                c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
                line(cv, ((cx + s * r0 * c, cy + r0 * 1.22 * d), (cx + s * (r0 + L) * c, cy + (r0 * 1.22 + L) * d)), 0.0062)


def lady_faces(size=1024):
    """The same 16 faces for a woman: finer brows, lashes and red lips. Returns the skin material that shows them."""
    global line, brows
    if "Toy_Skin_Babae" in D.materials:
        return D.materials["Toy_Skin_Babae"]
    line0, brows0 = line, brows

    def line1(cv, pts, w=0.0095, color=INK):
        P = np.asarray(pts, float)
        if color is INK and P[:, 1].max() < -0.050:        # a mouth: lips behind the line
            c = P.mean(0)
            line0(cv, c + (P - c) * np.array([1.0, 1.0]), w + 0.0125, LIP)
            line0(cv, pts, w * 0.62, (0.42, 0.10, 0.13))
        else:
            line0(cv, pts, w, color)
    line = line1
    brows = lambda cv, y=0.068, arch=0.012, tilt=0.0, w=0.0095: brows0(cv, y + 0.004, arch + 0.006, tilt, w * 0.70)  # noqa: E731
    try:
        px = np.zeros((4 * size, 4 * size, 4), np.float32)
        for k in range(16):
            cv = Canvas(px, k % 4, k // 4, size, -0.20, 0.20, -0.19, 0.19)
            if k == FACE["calm"]:            # she never pouts: that cell holds her calm, still face
                deye(cv, -EYE_X), deye(cv, EYE_X)
                brows(cv, y=0.069, arch=0.009, w=0.0115)
                smile_line(cv, y=-0.070, half=0.026, depth=0.007, w=0.0100)
            else:
                draw_face(cv, k)
            lashes(cv, k)
    finally:
        line, brows = line0, brows0
    old = D.images["Toy_Faces"]
    img = old.copy()
    img.name = "Toy_Faces_Babae"
    img.scale(4 * size, 4 * size)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    m = D.materials["Toy_Skin"].copy()
    m.name = "Toy_Skin_Babae"
    for n in m.node_tree.nodes:
        if n.bl_idname == "ShaderNodeTexImage" and n.image == old:
            n.image = img
    return m


# --- materials

def grain_of(m):
    return next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeGroup" and n.node_tree.name == "VoxelGrain")


def bsdf_of(m):
    return next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")


def cloth(name, hexcol, rough=0.55, base="Toy_Shirt_1", grain=None, emit=None):
    """A toy material in a new colour, copied from one of the toy look's; kept out of the look switch."""
    if name in D.materials:
        return D.materials[name]
    m = D.materials[base].copy()
    m.name = name
    if "toy_classic" in m:
        del m["toy_classic"]
    g, b = grain_of(m), bsdf_of(m)
    g.inputs["Color"].default_value = rgb(hexcol)
    if grain is not None:
        g.inputs["Strength"].default_value = grain
    b.inputs["Roughness"].default_value = rough
    if emit is not None:
        b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color, m.roughness = rgb(hexcol), rough
    return m


def glow(name, hexcol, strength):
    """Pure emission, for the luck numbers and lit signs. Strength can be keyframed on node 'Emission'."""
    if name in D.materials:
        return D.materials[name]
    m = D.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "Emission"
    em.inputs["Color"].default_value = rgb(hexcol)
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    m.diffuse_color = rgb(hexcol)
    return m


# --- people

def body(a, look):
    skin, top, trim, stripe = "Toy_Skin", look["shirt"], look["trim"], look["stripe"]
    legs = "Toy_Skin" if look["dress"] else look["pants"] or "Toy_Skin"
    lower = "Toy_Skin" if look["shorts"] or look["dress"] else legs
    shoes = look["shoes"]
    # 0.23 wide, so the outer side sits 2.5 mm inside the torso's: flush (0.235), the two shared a plane and a seated
    # thigh flickered through the shirt
    leg = rounded_box((0.24, 0.23, 0.80), 0.035, 2, cuts=(0.12 - 0.40, 0.15 - 0.40, 0.44 - 0.40))
    for s, tag in ((1, "LL"), (-1, "RL")):
        a.add(leg, place(0.0, s * 0.1225, 0.40), lambda c, n: shoes if c[2] < 0.12 else stripe if c[2] < 0.15 else
              lower if c[2] < 0.44 else legs, tag)
    if look["dress"]:
        a.add(rounded_box((0.32, 0.51, 0.96), 0.045, 2, cuts=(0.50 - 0.92,)), place(0.0, 0.0, 0.92),
              lambda c, n: trim if c[2] < 0.50 else top, "TO")
    else:
        a.add(rounded_box((0.28, 0.48, 0.65), 0.04, 2, cuts=(0.81 - 1.075,)), place(0.0, 0.0, 1.075),
              lambda c, n: trim if c[2] < 0.81 else top, "TO")
    lo, hi = (0.84, 0.88) if look["long_sleeves"] else (1.08, 1.13)
    arm = rounded_box((0.22, 0.22, 0.63), 0.035, 2, cuts=(lo - 1.085, hi - 1.085))
    for s, tag in ((1, "LA"), (-1, "RA")):
        a.add(arm, place(0.0, s * 0.361, 1.085), lambda c, n: skin if c[2] < lo else trim if c[2] < hi else top, tag)
    a.add(rounded_box((0.16, 0.16, 0.06), 0.02, 1), place(0.0, 0.0, 1.405), skin, "HD")
    a.add(rounded_box(HEAD[:3], 0.085, 3), place(0.0, 0.0, HEAD[3]), skin, "HD", uv=1)


def lock(length, width, thick, taper=(0.3, 0.45)):
    V, F, C, N = rounded_box((width, thick, length), 0.022, 2, taper=taper)
    lift = np.array([0.0, 0.0, length / 2])
    return (V + lift, F, C + lift, N)


def rot(pitch=0.0, roll=0.0, yaw=0.0, spin=0.0):
    return (Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(-roll), 3, "X")
            @ Matrix.Rotation(math.radians(pitch), 3, "Y") @ Matrix.Rotation(math.radians(spin), 3, "Z"))


def hair_parts(style):
    hx0, hx1, hz1 = -0.18, 0.18, 1.80
    parts = []

    def box(x0, y0, z0, x1, y1, z1, r, seg, mat="hair"):
        parts.append((rounded_box((x1 - x0, y1 - y0, z1 - z0), r, seg), place((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), mat))

    def tuft(x, y, z, length, width, thick, taper=(0.3, 0.45), **angles):
        parts.append((lock(length, width, thick, taper), place(x, y, z, rot(**angles)), "hair"))

    shell = dict(crop=(1.715, 1.835), cap=(1.72, 1.86)).get(style, (1.705, 1.865))
    if style != "cap":
        box(hx0 - 0.025, -0.218, shell[0], hx1 + 0.015, 0.218, shell[1], 0.075, 3)
    back_low = {"crop": 1.56, "spiky": 1.50, "jamy": 1.50, "swept": 1.50, "cap": 1.50, "salakot": 1.54}.get(style, 1.46)
    if style == "long":
        back_low = 1.13
    box(hx0 - 0.03, -0.218 - (0.01 if style == "long" else 0), back_low, -0.04, 0.218 + (0.01 if style == "long" else 0),
        hz1 + (0.0 if style != "crop" else -0.01), 0.055, 2)
    side_low = {"bob": 1.50, "bun": 1.50, "long": 1.38, "pusod": 1.56, "pusod_belo": 1.56}.get(style, 1.60)
    side_front = 0.13 if style in ("bob", "bun", "long") else 0.06
    for s in (1, -1):
        y0, y1 = (0.194, 0.224) if s > 0 else (-0.224, -0.194)
        box(-0.17, y0, side_low, side_front, y1, 1.79, 0.013, 2)
    if style == "spiky":
        for x, y, z, L, W, p, r_ in ((0.15, -0.12, 1.80, 0.13, 0.11, 28, -12), (0.165, 0.0, 1.81, 0.15, 0.12, 33, 0),
                                     (0.15, 0.12, 1.80, 0.13, 0.11, 28, 12), (0.04, -0.15, 1.84, 0.16, 0.12, -28, -26),
                                     (0.05, -0.03, 1.86, 0.18, 0.13, -22, -6), (0.05, 0.09, 1.86, 0.17, 0.13, -26, 9),
                                     (0.03, 0.17, 1.83, 0.14, 0.11, -30, 30), (-0.10, -0.10, 1.82, 0.16, 0.13, -55, -16),
                                     (-0.10, 0.06, 1.83, 0.17, 0.14, -58, 12), (-0.16, -0.02, 1.76, 0.14, 0.12, -82, 0)):
            tuft(x, y, z, L, W, 0.09, pitch=p, roll=r_)
    elif style == "swept":
        tuft(0.175, 0.15, 1.79, 0.27, 0.12, 0.055, pitch=8, roll=-74, spin=90)
        for x, y, L, p, r_ in ((0.10, 0.10, 0.24, -76, -18), (0.10, -0.04, 0.25, -78, -8), (0.08, -0.16, 0.20, -74, -30)):
            tuft(x, y, 1.84, L, 0.15, 0.06, pitch=p, roll=r_, spin=90)
        tuft(-0.02, 0.19, 1.80, 0.13, 0.10, 0.05, pitch=-30, roll=60, spin=0)
    elif style in ("bob", "bun", "long"):
        for y in (-0.12, 0.0, 0.12):
            tuft(0.19, y, 1.86, 0.13, 0.13, 0.05, pitch=172, spin=90)
        if style == "bun":
            box(-0.29, -0.075, 1.70, -0.15, 0.075, 1.85, 0.065, 3)
    elif style in ("crop", "salakot"):
        for x0, x1, z in ((-0.15, 0.16, 1.835), (-0.10, 0.12, 1.855)):
            box(x0, -0.17, z - 0.03, x1, 0.17, z, 0.014, 2)
    elif style == "cap":
        box(hx0 - 0.025, -0.215, 1.72, hx1 + 0.01, 0.215, 1.90, 0.08, 3, "cap")
        box(0.12, -0.17, 1.735, 0.37, 0.17, 1.765, 0.014, 2, "cap")
        box(-0.025, -0.025, 1.895, 0.025, 0.025, 1.92, 0.01, 1, "cap")
    if style == "jamy":  # the Jamy Boy portrait: a big messy mop, a fringe swept over the brow, locks over the temples
        broad = (0.40, 0.55)
        box(-0.215, -0.245, 1.77, 0.185, 0.245, 1.965, 0.12, 3)                     # the mop's mass
        for y, L, W, p, r_ in ((-0.15, 0.21, 0.15, 166, 18), (-0.05, 0.23, 0.16, 168, 14), (0.06, 0.22, 0.16, 167, 8),
                               (0.16, 0.19, 0.14, 165, -6)):
            tuft(0.195, y, 1.925, L, W, 0.06, taper=broad, pitch=p, roll=r_, spin=90)  # fringe
        for s in (1, -1):
            for x, L in ((0.12, 0.26), (0.0, 0.27), (-0.13, 0.25)):
                tuft(x, s * 0.236, 1.92, L, 0.13, 0.06, taper=broad, pitch=180, roll=s * 10)  # locks over the temples
            tuft(0.06, s * 0.19, 1.90, 0.16, 0.20, 0.10, taper=broad, pitch=10, roll=s * 62)    # the mop's sides
            tuft(-0.10, s * 0.18, 1.90, 0.17, 0.20, 0.10, taper=broad, pitch=-40, roll=s * 52)
        tuft(-0.16, 0.0, 1.90, 0.17, 0.22, 0.10, taper=broad, pitch=-80)
        for x, y, L, W, p, r_ in ((0.04, -0.10, 0.16, 0.17, 10, -30), (0.02, 0.03, 0.18, 0.18, -8, 6),
                                  (0.0, 0.14, 0.15, 0.17, -2, 34)):
            tuft(x, y, 1.95, L, W, 0.10, taper=(0.35, 0.5), pitch=p, roll=r_)         # three spikes curling up
        for y, r_ in ((-0.11, -8), (0.0, 0), (0.11, 8)):
            tuft(-0.21, y, 1.88, 0.28, 0.13, 0.06, taper=broad, pitch=-176, roll=r_, spin=90)  # the back
    if style in ("pusod", "pusod_belo"):     # the widow: parted in the middle, combed to the sides, a bun at the back of the crown (none under the veil)
        for s in (1, -1):
            tuft(0.186, s * 0.004, 1.862, 0.228, 0.115, 0.046, taper=(0.62, 0.45), roll=s * 110, spin=90)
            tuft(0.150, s * 0.205, 1.800, 0.250, 0.115, 0.040, taper=(0.45, 0.40), pitch=180, roll=s * -3)
        if style == "pusod":
            box(-0.235, -0.105, 1.835, -0.045, 0.105, 2.005, 0.080, 3)
            box(-0.215, -0.112, 1.848, -0.065, 0.112, 1.876, 0.013, 1, "cap")      # the ribbon round it
    if style == "pigtails":  # bob front with two bunches at the sides
        pass
    fit = np.array(Matrix.Translation((0.0, 0.0, HEAD[3])) @ Matrix.Diagonal((HEAD[0] / 0.36, HEAD[1] / 0.40, HEAD[2] / 0.38, 1.0))
                   @ Matrix.Translation((0.0, 0.0, -1.61)))
    return [(shape, fit @ M, key) for shape, M, key in parts]


BONES = [("hips", None, (0.0, 0.0, HIP), (0.0, 0.0, HIP + 0.12)),
         ("torso", "hips", (0.0, 0.0, HIP), (0.0, 0.0, 1.40)),
         ("head", "torso", (0.0, 0.0, 1.40), (0.0, 0.0, 1.88)),
         ("arm.L", "torso", (0.0, 0.361, SHOULDER), (0.0, 0.361, SHOULDER + 0.2)),
         ("arm.R", "torso", (0.0, -0.361, SHOULDER), (0.0, -0.361, SHOULDER + 0.2)),
         ("leg.L", "hips", (0.0, 0.1225, HIP), (0.0, 0.1225, HIP + 0.2)),
         ("leg.R", "hips", (0.0, -0.1225, HIP), (0.0, -0.1225, HIP + 0.2))]
GROUP = {"TO": "torso", "HD": "head", "LA": "arm.L", "RA": "arm.R", "LL": "leg.L", "RL": "leg.R"}


class Person:
    """A rigged toy person: rig (the armature object, moved and keyed), body (the mesh, which carries toy_face and
    toy_skin), numbers (text objects on the chest) and lights."""

    def __init__(self, name, look, coll, scale=1.0):
        self.name, self.look, self.scale = name, look, scale
        a = Assembly()
        body(a, look)
        for shape, M, key in hair_parts(look["style"]):
            mat = {"hair": look["hair"], "cap": look.get("cap") or look["hair"], "salakot": "Toy_Salakot"}[key]
            a.add(shape, M, mat, "HD", flat_below=-0.9 if key == "salakot" else None)
        me, V, tags = a.mesh(f"Luck_{name}")
        self.front = 0.16 if look["dress"] else TORSO_X
        arm_data = D.armatures.new(f"{name}_Rig")
        arm_data.display_type = "STICK"
        self.rig = D.objects.new(f"{name}_Rig", arm_data)
        coll.objects.link(self.rig)
        self.body = D.objects.new(name, me)
        coll.objects.link(self.body)
        vl = bpy.context.view_layer
        vl.objects.active = self.rig
        bpy.ops.object.mode_set(mode="EDIT")
        for bname, parent, head, tail in BONES:
            eb = arm_data.edit_bones.new(bname)
            eb.head, eb.tail, eb.roll = head, tail, 0.0
            if parent:
                eb.parent = arm_data.edit_bones[parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        for pb in self.rig.pose.bones:
            pb.rotation_mode = "XYZ"
        for tag, group in GROUP.items():
            vg = self.body.vertex_groups.new(name=group)
            idx = np.nonzero(tags == tag)[0].tolist()
            if idx:
                vg.add(idx, 1.0, "REPLACE")
        mod = self.body.modifiers.new("Rig", "ARMATURE")
        mod.object = self.rig
        self.body.parent = self.rig
        self.rig.scale = (scale,) * 3
        self.body["toy_skin"] = tuple(rgb(look["skin"])[:3])
        self.body["toy_face"] = 0
        self.body.id_properties_ui("toy_skin").update(subtype="COLOR", min=0.0, max=1.0)
        self.body.id_properties_ui("toy_face").update(min=0, max=15, description=", ".join(f"{i} {n}" for i, n in enumerate(FACE_NAMES)))
        self.rig["luck_person"] = name
        self.numbers, self.lights, self.coll = {}, {}, coll

    def to_bone(self, ob, bone, local):
        """Parents ob to a bone so that, with the rig at rest and unmoved, ob sits at local (a matrix in rig space)."""
        ob.parent = self.rig
        ob.parent_type = "BONE"
        ob.parent_bone = bone
        b = self.rig.data.bones[bone]
        tail = Matrix(b.matrix_local) @ Matrix.Translation((0.0, b.length, 0.0))
        ob.matrix_parent_inverse = tail.inverted()
        ob.matrix_basis = local

    def number(self, key, text, mat, width=0.40, height=0.16, z=1.10, font=None):
        """A glowing number on the chest: text no wider than width and no taller than height (rig units)."""
        cu = D.curves.new(f"Num_{self.name}_{key}", "FONT")
        cu.body = text
        if font:
            cu.font = font
        cu.align_x, cu.align_y = "CENTER", "CENTER"
        cu.size = 1.0
        cu.resolution_u = 4
        ob = D.objects.new(f"Num_{self.name}_{key}", cu)
        self.coll.objects.link(ob)
        bpy.context.view_layer.update()
        w, h = ob.dimensions.x, ob.dimensions.y
        size = min(width / max(w, 1e-6), height / max(h, 1e-6))
        cu.size = size
        cu.offset_y = 0.0
        ob.data.materials.append(mat)
        R = Matrix(((0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)))  # text +X to rig +Y, text up to +Z, face +X
        self.to_bone(ob, "torso", Matrix.Translation((self.front + 0.012, 0.0, z)) @ R.to_4x4())
        ob.hide_render = True
        self.numbers[key] = ob
        return ob

    def light(self, key, hexcol, energy=0.0, dist=0.35, z=1.12, radius=0.12):
        ld = D.lights.new(f"Glow_{self.name}_{key}", "POINT")
        ld.color = rgb(hexcol)[:3]
        ld.energy = energy
        ld.shadow_soft_size = radius
        ld.use_shadow = False
        ob = D.objects.new(f"Glow_{self.name}_{key}", ld)
        self.coll.objects.link(ob)
        self.to_bone(ob, "torso", Matrix.Translation((self.front + dist, 0.0, z)))
        self.lights[key] = ob
        return ob

    def renderables(self):
        return [self.body] + list(self.numbers.values()) + list(self.lights.values())


# --- keys

BASE, BLOCK, LEAD_IN = 2000, 300, 20


def block_start(index):
    """First frame of shot block index (1-based); a shot's own time 0 sits LEAD_IN frames later."""
    return BASE + (index - 1) * BLOCK


def key_value(owner, path, frame, value, index=-1, interp=None):
    if path.startswith('["'):
        owner[path[2:-2]] = value
    else:
        attr = getattr(owner, path)
        if index >= 0:
            attr[index] = value
        else:
            setattr(owner, path, value)
    owner.keyframe_insert(path, frame=frame, index=index)
    if interp:
        ad = owner.animation_data if hasattr(owner, "animation_data") else None
        if ad and ad.action:
            for fc in _fcurves(ad.action):
                if fc.data_path == path and (index < 0 or fc.array_index == index):
                    for kp in fc.keyframe_points:
                        if abs(kp.co.x - frame) < 0.5:
                            kp.interpolation = interp


def _fcurves(action):
    """F-curves of an action, for slotted actions (Blender 4.4 and later) and the old layout."""
    if hasattr(action, "layers") and len(action.layers):
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out.extend(bag.fcurves)
        return out
    return list(action.fcurves)


def all_fcurves(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action:
        return []
    return _fcurves(ad.action)


def isolate_blocks(ids):
    """Every key that is the last of its shot block holds (CONSTANT) until the next block's first key, so nothing
    drifts between shots; discrete channels (faces, visibility) are CONSTANT throughout."""
    for idb in ids:
        for fc in all_fcurves(idb):
            kps = sorted(fc.keyframe_points, key=lambda k: k.co.x)
            discrete = fc.data_path.endswith(('["toy_face"]', "hide_render", "hide_viewport"))
            for k, kp in enumerate(kps):
                nxt = kps[k + 1] if k + 1 < len(kps) else None
                if discrete or nxt is None or (int(nxt.co.x) - BASE) // BLOCK != (int(kp.co.x) - BASE) // BLOCK:
                    kp.interpolation = "CONSTANT"
