"""kilos.py: movement of the toy people (laruan.py; their bones have the names of MakeHuman's default skeleton), worked out for all frames of a shot at once with numpy and
written as one key per frame. No motion capture: poses and targets given in the shots, the way between them from minimum-jerk curves and
springs, and on top of that what a living body does by itself: breath, sway, blinks, small jumps of the eyes, and lips and head that
follow the recorded voice.

  k = Kilos("berting", f0, f1)                       the pose in the file is the starting pose
  k.stand(x, y, heading) / k.sit(...) / k.walk(...)   where the body is
  k.lean([(t, x, y, z), ...])                         the back (degrees)
  k.look([(t, target), ...])                          eyes first, then the head
  k.hand("R", [(t, S(.2, .3, .1), dict(palm=..., f="open")), ...])
  k.face([(t, {"mouthSmileLeft": .5}), ...]); k.talk(); k.blink(); k.laugh(t0, t1)
  k.bake()

Times are film seconds. Turns are given in the body's own axes: x through both hips (+ bows forward), y from back to front, z up; the body
faces -Y. S(out, forward, up) is a place measured from the shoulder in the body's directions, W(x, y, z) a place in the room,
H(out, forward, up) a place measured from the middle between the eyes.
"""
import math

import bpy
import numpy as np

import timing as T
from galaw import pikit

FPS = T.FPS
FINGERS = ("thumb", "index", "middle", "ring", "pinky")
HANDS = {                                              # curl of the three joints of each finger, and how far the fingers spread
    "relax": ((10, 12, 8), (18, 24, 14), (24, 28, 18), (28, 32, 20), (30, 34, 20), 0),
    "soft": ((4, 8, 6), (10, 14, 8), (13, 17, 10), (16, 20, 12), (18, 22, 12), 3),
    "open": ((-8, 0, 0), (2, 5, 3), (4, 6, 4), (6, 8, 5), (8, 10, 5), 9),
    "flat": ((4, 4, 2), (3, 4, 2), (3, 4, 2), (4, 5, 2), (5, 6, 3), 1),
    "fist": ((26, 38, 30), (72, 92, 55), (76, 95, 58), (78, 95, 58), (78, 92, 55), 0),
    "point": ((26, 38, 30), (4, 7, 4), (70, 92, 55), (76, 95, 58), (78, 92, 55), 0),
    "hold": ((20, 26, 18), (42, 52, 32), (46, 55, 34), (48, 56, 34), (50, 54, 32), 0),
    "gunting": ((10, 22, 20), (24, 34, 20), (32, 44, 30), (52, 50, 26), (30, 32, 18), 0),       # round the rings of the scissors
    "suklay": ((16, 26, 16), (30, 34, 18), (30, 40, 28), (30, 40, 28), (30, 40, 28), 0),        # a comb between thumb and fingers
    "pinch": ((22, 30, 22), (40, 46, 22), (52, 60, 34), (58, 66, 38), (60, 66, 38), 0),
    "kaunti": ((14, 26, 20), (46, 40, 18), (58, 66, 38), (64, 72, 42), (66, 72, 42), 0),         # thumb and forefinger: so little
    "dangkal": ((-14, 4, 4), (8, 12, 6), (58, 66, 38), (66, 74, 42), (68, 74, 42), 0),           # the same two, a span apart
    "tuhod": ((6, 10, 6), (16, 20, 12), (18, 22, 12), (18, 24, 12), (18, 24, 12), 4),           # resting on a knee
}
VOWELS = "aeiou"
# what each sound asks of the lips: shapes, how strongly it insists, how far it reaches into its neighbours (seconds)
LIPS = {
    "a": ({"viseme_aa": .95, "jawOpen": .16}, 1.0, .095), "e": ({"viseme_E": .95}, 1.0, .090), "i": ({"viseme_I": .90}, 1.0, .090),
    "o": ({"viseme_O": .95, "jawOpen": .08}, 1.15, .100), "u": ({"viseme_U": 1.0}, 1.15, .100),
    "p": ({"viseme_PP": 1.0}, 3.2, .052), "b": ({"viseme_PP": 1.0}, 3.2, .052), "m": ({"viseme_PP": 1.0}, 3.0, .056),
    "t": ({"viseme_DD": .75}, .75, .050), "d": ({"viseme_DD": .80}, .75, .050), "n": ({"viseme_nn": .80}, .70, .050), "l": ({"viseme_nn": .85, "jawOpen": .05}, .70, .055),
    "s": ({"viseme_SS": .85}, 1.05, .060), "j": ({"viseme_CH": .85}, 1.1, .060), "r": ({"viseme_RR": .70}, .70, .055),
    "k": ({"viseme_kk": .60}, .45, .050), "g": ({"viseme_kk": .60}, .45, .050), "N": ({"viseme_kk": .55}, .45, .055),
    "h": ({"viseme_aa": .30}, .20, .050), "?": ({}, .10, .040), "y": ({"viseme_I": .65}, .65, .060), "w": ({"viseme_U": .85}, 1.0, .065),
}
MOUTH_SHAPES = ("jawOpen", "mouthFunnel", "mouthPucker", "mouthUpperUpLeft", "mouthUpperUpRight", "mouthLowerDownLeft", "mouthLowerDownRight", "mouthShrugUpper", "mouthShrugLower", "mouthRollLower",
                "mouthRollUpper", "mouthPressLeft", "mouthPressRight", "mouthClose")


# --- numbers over time ------------------------------------------------------------------------------------------------------------

def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def dot(a, b):
    return (np.asarray(a) * np.asarray(b)).sum(-1)


def mv(M, v):
    """Matrices times vectors, over time."""
    return np.einsum("...ij,...j->...i", M, np.asarray(v, float))


def tp(M):
    return np.swapaxes(M, -1, -2)


def rotm(axis, deg):
    """Turn about an axis by degrees; either may change over time."""
    a, th = unit(axis), np.radians(np.asarray(deg, float))
    a, th = np.broadcast_arrays(a, np.asarray(th)[..., None] if np.ndim(th) else np.full(1, th))
    x, y, z = a[..., 0], a[..., 1], a[..., 2]
    c, s = np.cos(th[..., 0]), np.sin(th[..., 0])
    C = 1 - c
    return np.stack([np.stack([c + x * x * C, x * y * C - z * s, x * z * C + y * s], -1), np.stack([y * x * C + z * s, c + y * y * C, y * z * C - x * s], -1),
                     np.stack([z * x * C - y * s, z * y * C + x * s, c + z * z * C], -1)], -2)


def between(a, b):
    """The shortest turn that takes direction a to direction b."""
    a, b = np.broadcast_arrays(unit(a), unit(b))
    v = np.cross(a, b)
    s, c = np.linalg.norm(v, axis=-1), dot(a, b)
    ax = np.where(s[..., None] > 1e-7, v / (s[..., None] + 1e-15), np.array([0, 0, 1.0]))
    return rotm(ax, np.degrees(np.arctan2(s, c)))


def quat(M):
    """Rotation matrices (N, 3, 3) to quaternions (w, x, y, z) without jumps of sign over time."""
    m = np.asarray(M, float).reshape(-1, 3, 3)
    t = np.stack([m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2], m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], m[:, 1, 1] - m[:, 0, 0] - m[:, 2, 2], m[:, 2, 2] - m[:, 0, 0] - m[:, 1, 1]], 1)
    k = t.argmax(1)
    q = np.empty((len(m), 4))
    r = np.sqrt(np.maximum(1 + t[np.arange(len(m)), k], 1e-12))
    a, b, c = m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1]
    d, e, f = m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1]
    for i, row in enumerate(((r, a / r, b / r, c / r), (a / r, r, d / r, e / r), (b / r, d / r, r, f / r), (c / r, e / r, f / r, r))):
        w = k == i
        q[w] = np.stack(row, 1)[w] / 2
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    s = np.cumprod(np.concatenate([[1.0], np.where((q[1:] * q[:-1]).sum(1) < 0, -1.0, 1.0)]))
    return q * s[:, None]


def mj(s):
    """Minimum jerk: how a hand goes from rest to rest."""
    s = np.clip(s, 0, 1)
    return s * s * s * (10 - 15 * s + 6 * s * s)


def tr(t, keys, d=.4):
    """keys: (when it has arrived, value[, how long the way takes]). Between the moves the value holds; moves may overlap."""
    v = np.asarray(keys[0][1], float)
    out = np.broadcast_to(v, (len(t),) + v.shape).astype(float).copy()
    for p, q in zip(keys, keys[1:]):
        w = q[2] if len(q) > 2 and q[2] else d
        s = mj((t - (q[0] - w)) / w)
        out += s.reshape((-1,) + (1,) * v.ndim) * (np.asarray(q[1], float) - np.asarray(p[1], float))
    return out


def spring(x, hz, damp=.85, start=None):
    """Follows x as a body part of some weight does: a little late, soft at the start, and with a small overshoot if damp is low."""
    x = np.asarray(x, float)
    y, v = np.array(x[0] if start is None else start, float), np.zeros_like(x[0], dtype=float)
    w, h, n = 2 * math.pi * hz, 1.0 / FPS / 6, 6
    out = np.empty_like(x)
    for i in range(len(x)):
        for _ in range(n if i else 0):
            v = v + h * (w * w * (x[i] - y) - 2 * damp * w * v)
            y = y + h * v
        out[i] = y
    return out


def wob(t, seed, hz=.3, amp=1.0):
    """A slow irregular wandering, about -amp to amp."""
    r = np.random.default_rng(int(seed) * 7919 + 13)
    f, p, a = hz * np.array([1.0, 1.73, 2.61, .47]), r.random(4) * 6.283, np.array([1, .55, .3, .7])
    f = f * r.uniform(.85, 1.15, 4)
    return amp * (a[None] * np.sin(6.283 * f[None] * np.asarray(t)[:, None] + p[None])).sum(1) / 1.7


def _gauss(x, s):
    k = np.exp(-.5 * (np.arange(-int(3 * s + 1), int(3 * s + 1) + 1) / s) ** 2); k /= k.sum(); n = len(k) // 2
    y = np.pad(np.asarray(x, float).reshape(len(x), -1), ((n, n), (0, 0)), mode="edge"); return np.stack([np.convolve(c, k, "valid") for c in y.T], 1).reshape(np.shape(x))


def lambot(x, step, lim):
    """Spreads the spots where a track runs faster than lim from one frame to the next over more frames; everything else stays as it is.
    step(x): the size of each step."""
    for s in (1.5, 2.5, 4.0, 6.0):
        bad = step(x) > lim
        if not bad.any():
            break
        m = np.zeros(len(x)); m[:-1] = bad; m[1:] = np.maximum(m[1:], bad); r = int(2.5 * s)
        m = np.clip(_gauss(np.convolve(m, np.ones(2 * r + 1), "same") > 0, s), 0, 1)
        x = x + m[:, None] * (_gauss(x, s) - x)
    return x


def siko(u, pole, lim=13.0):
    """The elbow turns round the line u from shoulder to wrist. Where its hint would throw it round within a frame or two, it takes its time."""
    r = np.array(pole, float)
    for i in range(1, len(u)):                                                  # the first frame's elbow, carried along without turning round u
        q = between(u[i - 1], u[i]) @ r[i - 1]; r[i] = unit(q - u[i] * (q @ u[i]))
    x = np.degrees(np.unwrap(np.arctan2(dot(np.cross(r, pole), u), dot(r, pole))))[:, None]
    x = np.radians(lambot(x, lambda v: np.abs(np.diff(v[:, 0])), lim)); return r * np.cos(x) + np.cross(u, r) * np.sin(x)


def kamay(A, C, lim=19.0):
    """Fingers along A, palm along C, over time, without a wrist that flips over in one frame."""
    A = unit(A); C = unit(C - A * dot(A, C)[:, None]); q = quat(np.stack([A, C, np.cross(A, C)], -1)); un = lambda v: v / np.linalg.norm(v, axis=1, keepdims=True)  # noqa: E731
    q = un(lambot(q, lambda v: 2 * np.degrees(np.arccos(np.clip(np.abs((un(v)[1:] * un(v)[:-1]).sum(1)), 0, 1))), lim)); w, x, y, z = q.T
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)], 1), np.stack([2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)], 1)


class S:
    """A place seen from the shoulder: out (away from the body), forward, up, in metres."""
    def __init__(self, o, f, u): self.v = np.array([o, f, u], float)


class H:
    """A place seen from the middle between the eyes, in the head's directions: out (to the side of the hand), forward, up."""
    def __init__(self, o, f, u): self.v = np.array([o, f, u], float)


class Z:
    """The arm as it hangs or lies in the file, moved by (x, y, z) in the room."""
    def __init__(self, *v): self.v = np.array(v, float)


class W:
    """A place in the room; or an array of places over time."""
    def __init__(self, *v): self.v = np.asarray(v[0] if len(v) == 1 else v, float)


def _gitna(z):
    """The height of the ground under the body. z may be (left, right): one foot wears a slipper, the other is bare."""
    return min(z) + .3 * (max(z) - min(z)) if isinstance(z, tuple) else z


def seeded(name):
    return sum(ord(c) * (i + 3) for i, c in enumerate(name)) % 9973


class Kilos:
    def __init__(self, name, f0, f1):
        self.name, self.rig = name, bpy.data.objects[name]
        self.f = np.arange(f0 - 1, f1 + 2)
        self.t, self.N, self.seed = (self.f - 1) / FPS, len(self.f), seeded(name)
        rb = self.rig.data.bones
        self.order = [b.name for b in rb]                                       # parents come before their children
        self.par = {b.name: b.parent.name if b.parent else None for b in rb}
        self.R0 = {b.name: np.array(b.matrix_local.to_3x3()) for b in rb}
        self.H0 = {b.name: np.array(b.head_local) for b in rb}
        self.E0 = {b.name: np.array(b.tail_local) for b in rb}
        self.D = {}
        for p in self.rig.pose.bones:
            p.rotation_mode = "QUATERNION"
            q = p.rotation_quaternion
            self.D[p.name] = np.eye(3) if abs(q.w) > 1 - 1e-9 else self.R0[p.name] @ np.array(q.to_matrix()) @ self.R0[p.name].T
        self.T, self.hd = np.array(self.rig.location, float), math.degrees(self.rig.rotation_euler.z)
        self.laki, self.hakbang = self.rig["laki"], self.rig["hakbang"]              # how long the legs are (1 = a grown cartoon person), how far apart the feet stand
        self.meshes = [o for o in self.rig.children if o.type == "MESH" and o.data.shape_keys]
        body = bpy.data.objects[name + ".body"].data.shape_keys.key_blocks
        self.shapes = [k.name for k in body][1:]
        self.base = {k.name: k.value for k in body if k.value > 1e-4 and k.name != "Basis"}
        self.s, self.say = {}, None
        self.feet, self.leg_done = None, True
        self.hands, self.nod = {}, np.zeros((self.N, 3))
        self._c = {}

    # ------------------------------------------------------------------ the skeleton
    def gp(self, b):
        """The turn (away from the rest pose) and the place of a bone's head in the room, over time."""
        if b in self._c:
            return self._c[b]
        p = self.par[b]
        if p is None:
            Wm = rotm((0, 0, 1), self.hd)
            Wm = Wm[0] if Wm.shape[0] == 1 and np.ndim(self.hd) == 0 else Wm
            g, x = Wm @ self.D[b], self.T + mv(Wm, self.H0[b])
        else:
            G, P = self.gp(p)
            g, x = G @ self.D[b], P + mv(G, self.H0[b] - self.H0[p])
        self._c[b] = (g, x)
        return g, x

    def at(self, b, tail=False):
        G, P = self.gp(b)
        return P + mv(G, self.E0[b] - self.H0[b]) if tail else P

    def set(self, b, M):
        self.D[b] = M
        self._c = {}

    def mat(self, b, x=0.0, y=0.0, z=0.0):
        """+x swings the lower end of arms and legs forward and bows the back and the head forward."""
        sx = 1.0 if (self.E0[b] - self.H0[b])[2] > 0 or b == "root" else -1.0
        M = rotm((0, 0, 1), z) @ rotm((0, 1, 0), y) @ rotm((1, 0, 0), np.asarray(x) * sx)
        return M[0] if M.shape[0] == 1 else M

    def turn(self, b, x=0.0, y=0.0, z=0.0, add=False):
        M = self.mat(b, x, y, z)
        self.set(b, self.D[b] @ M if add else M)
        return self

    def aim(self, b, direction, end=None, spin=None):
        """Turns a bone so that the line from its head to the head of end points along direction (room)."""
        G, P = self.gp(b)
        now = (self.at(end) if end else self.at(b, True)) - P
        R = between(now, direction)
        if spin is not None:
            R = rotm(direction, spin) @ R
        self.set(b, tp(self.gp(self.par[b])[0]) @ R @ G)

    # ------------------------------------------------------------------ where the body is
    def place(self, x, y, z=0.0, heading=0.0):
        """heading 0 faces -Y (the street), 180 faces the mirror. Every value may change over time."""
        if any(np.ndim(v) for v in (x, y, z)):
            x, y, z = (np.broadcast_to(np.asarray(v, float), (self.N,)) for v in (x, y, z))
        self.T, self.hd = np.stack([x, y, z], -1).astype(float) if np.ndim(x) else np.array([x, y, z], float), heading
        self._c = {}
        return self

    def reset(self, legs=True, arms=True, back=True):
        for b in self.order:
            leg = b.startswith(("pelvis", "upperleg", "lowerleg", "foot", "toe"))
            arm = b.startswith(("clavicle", "shoulder", "upperarm", "lowerarm", "wrist", "finger", "metacarpal"))
            if leg and legs or arm and arms or not leg and not arm and back:
                self.D[b] = np.eye(3)
        self._c = {}
        return self

    def sit(self, x, y, seat, heading=0.0, spread=9.0, thigh=84.0, shin=80.0, lean=-8.0, under=None, feet=0.0):
        self.reset(); under = self.rig["upo"] if under is None else under
        self.place(x, y, seat + under - self.H0["upperleg01.L"][2], heading)
        for s, sg in (("L", 1), ("R", -1)):
            self.turn("upperleg01." + s, x=thigh, z=sg * spread); self.turn("lowerleg01." + s, x=-shin); self.turn("foot." + s, x=4 + feet)
        self.turn("spine04", x=lean * .5); self.turn("spine02", x=lean * .5)
        self.hang(20)
        return self

    def arm(self, s, upper, fore, hand, palm):
        """An arm given by directions seen from the chest (out, forward, up): upper arm, forearm, fingers, and where the palm looks."""
        sg = 1 if s == "L" else -1
        F = self._frame()
        d = lambda v: mv(F, np.stack(np.broadcast_arrays(sg * np.asarray(v[0], float), -np.asarray(v[1], float), np.asarray(v[2], float)), -1))  # noqa: E731
        up, lo, wr = "upperarm01." + s, "lowerarm01." + s, "wrist." + s
        for b in (up, "upperarm02." + s, lo, "lowerarm02." + s, wr):
            self.D[b] = np.eye(3)
        self._c = {}
        F = self._frame()
        self.aim(up, d(upper), end=lo); self.aim(lo, d(fore), end=wr); self.aim(wr, d(hand), end="finger3-1." + s)
        for b, w in (("lowerarm02." + s, .6), (wr, 1.0)):
            f = unit(self.at("finger3-1." + s) - self.at(wr)); n = self.palm(s); q = d(palm); q = unit(q - f * np.asarray(dot(q, f))[..., None])
            x = np.degrees(np.arctan2(dot(f, np.cross(n, q)), dot(n, q))) * w
            self.spin(b, unit(self.at(wr) - self.at("lowerarm02." + s)) if w < 1 else f, x)
            if w < 1:
                self.aim(wr, d(hand), end="finger3-1." + s)
        return self

    def hang(self, elbow=16.0, away=9.0, swing=(0.0, 0.0)):
        """Arms down by the side, elbows a little bent, the palms towards the thighs: the starting pose of both arms. swing: how far each
        arm (left, right) goes forward, in degrees, also over time."""
        for s, sw in zip("LR", swing):
            sw = np.asarray(sw, float)
            a, r = math.radians(away), np.radians(sw - 3)
            e = np.radians(sw - 3 + elbow + np.maximum(sw, 0) * .55)
            h = e + math.radians(4)
            self.arm(s, (math.sin(a), np.sin(r), -np.cos(r) * math.cos(a)), (math.sin(a) * .35, np.sin(e), -np.cos(e)), (-.03, np.sin(h), -np.cos(h)), (-1.0, -.22, 0.0))
            self.fingers(s, "relax")
        return self

    def stand(self, x, y, heading, sway=1.0, wide=None, toes=9.0, weight=0.0, bend=.012, z=0.0):
        """Stands with both feet on the ground; the body wanders a little over them and rests more on one leg (weight -1 right, 1 left)."""
        self.reset(); wide = self.hakbang * 1.12 if wide is None else wide
        t, s = self.t, self.seed
        dx, dy = sway * wob(t, s + 1, .16, .011) + .022 * weight, sway * wob(t, s + 2, .13, .008)
        c, n = math.cos(math.radians(np.mean(heading))), math.sin(math.radians(np.mean(heading)))
        self.home = (x, y, heading, wide, toes, z)
        self.place(x + dx * c - dy * n, y + dx * n + dy * c, _gitna(z) - bend - .004 * abs(weight), heading)
        self.turn("root", y=-2.2 * weight, z=sway * wob(t, s + 3, .1, 1.2)); self.turn("spine03", y=1.6 * weight); self.turn("spine01", y=1.0 * weight)
        self.hang()
        self.leg_done = False
        return self

    def _plant(self):
        """The legs of a standing person reach for the place where the feet stand."""
        if self.leg_done:
            return
        x, y, h, wide, toes, z = self.home
        for s, sg in (("L", 1), ("R", -1)):
            a = np.radians(h)
            px, py = x + np.cos(a) * sg * wide, y + np.sin(a) * sg * wide
            q = np.radians(np.asarray(h) + sg * toes)
            self.foot(s, np.stack(np.broadcast_arrays(px, py, (z[s == "R"] if isinstance(z, tuple) else z) + self.H0["foot." + s][2]), -1), np.stack(np.broadcast_arrays(np.sin(q), -np.cos(q), 0.0), -1))
        self.leg_done = True

    def foot(self, s, ankle, toe, pitch=0.0):
        """The ankle goes to a place in the room, the knee bends towards the toes, the sole is flat (pitch + lifts the toes)."""
        up, lo, ft = "upperleg01." + s, "lowerleg01." + s, "foot." + s
        for b in (up, "upperleg02." + s, lo, "lowerleg02." + s, ft):
            self.D[b] = np.eye(3)
        self._c = {}
        P, K, F = self.at(up), self.at(lo), self.at(ft)
        a, c = np.linalg.norm(K - P, axis=-1), np.linalg.norm(F - K, axis=-1)
        u, d = unit(ankle - P), np.linalg.norm(ankle - P, axis=-1)
        L = np.minimum(d, (a + c) * .9985)
        pole = unit(np.broadcast_to(toe, u.shape) + 0.0)
        pole = unit(pole - u * dot(pole, u)[..., None])
        k = np.clip((a * a + L * L - c * c) / (2 * a * L), -1, 1)
        e = P + u * (a * k)[..., None] + pole * (a * np.sqrt(1 - k * k))[..., None]
        self.aim(up, e - P, end=lo)
        self.aim(lo, P + u * L[..., None] - self.at(lo), end=ft)
        # the foot itself: its rest direction lies flat, so turn the rest axes by the toes' heading and the pitch
        h = np.degrees(np.arctan2(toe[..., 0], -toe[..., 1]))
        self.set(ft, tp(self.gp(self.par[ft])[0]) @ (rotm((0, 0, 1), h) @ rotm((1, 0, 0), -np.asarray(pitch) if np.ndim(pitch) else -pitch)))

    def walk(self, pts, t0, t1, step=None, first="R", swing=1.0, toes=8.0, wide=None, bend=.014, ease=(.25, .35), z=0.0, stop=True, face=None, daan=None):
        """Walks along pts from t0 to t1 with planted feet. ease: how long (seconds) the start and the stop take; 0 means it is already
        walking there. daan: the way gone at every frame (m), for somebody who carries a thing that has its own movement."""
        self.reset(); q_ = self.laki; step = .60 * q_ if step is None else step; wide = self.hakbang * .98 if wide is None else wide
        P = np.asarray(pts, float)
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        cum = np.concatenate([[0], np.cumsum(seg)])
        D_ = cum[-1]
        n = max(1, round(D_ / step))
        L = D_ / n
        t = self.t
        # distance over time: constant speed with soft ends
        a, b = ease
        dur = t1 - t0
        v = D_ / (dur - a / 2 - b / 2)
        u = np.clip(t - t0, 0, dur)
        s = np.where(u < a, v * u * u / (2 * a + 1e-9), v * (u - a / 2))
        s = np.where(u > dur - b, D_ - v * (dur - u) ** 2 / (2 * b + 1e-9), s)
        if not a:
            s = np.where(t < t0, v * (t - t0), s)
        if not b:
            s = np.where(t > t1, D_ + v * (t - t1), s)
        if daan is not None:
            s = np.asarray(daan, float)

        def along(q):
            q = np.asarray(q, float)
            i = np.clip(np.searchsorted(cum, q, side="right") - 1, 0, len(seg) - 1)
            f = (q - cum[i]) / seg[i]
            return P[i] + (P[i + 1] - P[i]) * f[..., None], np.degrees(np.arctan2((P[i + 1] - P[i])[..., 0], -(P[i + 1] - P[i])[..., 1]))
        pos, hd = along(s)
        hd = spring(np.unwrap(np.radians(hd)), 1.4, 1.0) * 180 / np.pi if len(seg) > 1 else hd
        ph = s / L                                                              # one step for every whole number; foot k stands at ph = k
        lead = 1 if first == "L" else -1                                        # +1: the odd steps are the left foot's
        go = np.clip(np.gradient(s, t) / (v + 1e-9), 0, 1)                       # 0 standing, 1 full speed
        bob = (.017 * np.cos(2 * np.pi * ph) * go - .006 * go) * q_
        side = lead * .020 * np.cos(np.pi * (ph - 1)) * go                      # over the foot that stands (step 1 = lead's side)
        hr = np.radians(hd)
        ox, oy = np.cos(hr), np.sin(hr)
        self.place(pos[:, 0] + ox * side, pos[:, 1] + oy * side, _gitna(z) - bend + bob, hd if face is None else hd + face)
        yaw = -lead * 6.0 * np.sin(np.pi * (ph - .5) + np.pi / 2 - np.pi / 2) * go
        yaw = lead * 6.0 * np.cos(np.pi * (ph - .5)) * go
        self.turn("root", x=2.0 * go, y=lead * 2.6 * np.cos(np.pi * (ph - 1)) * go, z=yaw)
        self.turn("spine03", y=-lead * 2.0 * np.cos(np.pi * (ph - 1)) * go, z=-yaw * .8); self.turn("spine01", z=-yaw * .9, x=1.0 * go)
        arms = [-sg * lead * np.cos(np.pi * (ph - .5)) * go * swing * 17 + 2 * go for sg in (1, -1)]                # they swing against the legs
        self.hang(15 + 3 * swing, 8, arms)
        for sd, sg in (("L", 1), ("R", -1)):
            mine = [k for k in range(0, n + 2) if (k % 2 == 1) == (sg == lead)]
            place = [(-1e9, 0.0)] if 0 not in mine else []
            stand = sorted({0 if k == 0 else min(k, n) for k in mine} | {0})
            if stand[-1] != n:
                stand.append(n)
            if not a:                                                           # already walking: the steps before the shot go on backwards
                pre = [k - 2 * j for k in stand[:1] for j in range(4, 0, -1)] if 0 in mine else [1 - 2 * j for j in range(4, 0, -1)]
                stand = pre + [k for k in stand if not (k == 0 and 0 not in mine)]
            if not b:
                stand = [k for k in stand if (k % 2 == 1) == (sg == lead)]
                stand += [stand[-1] + 2 * j for j in range(1, 5)]
            del place
            q = np.full(self.N, float(stand[0]))
            lift, pit = np.zeros(self.N), np.zeros(self.N)
            for i, (p, c) in enumerate(zip(stand, stand[1:])):
                on = c - .52
                off = min(p + .62, on - .30)
                if a and p == 0:
                    off = max(off, .02) if c - p > 1 else 0.0
                    on = max(on, off + .30)
                if b and c == n and c - p < 2:
                    off, on = max(p + .45, n - .62), n - .02
                w = np.clip((ph - off) / (on - off), 0, 1)
                m = (ph > off) & (ph <= on)
                e = w * w * (3 - 2 * w)
                q = np.where(ph > off, p + (c - p) * e, q)
                span = min(1.0, (c - p) / 2)
                lift = np.where(m, (.115 * np.exp(-((w - .18) / .22) ** 2) + .045 * np.sin(np.pi * w)) * span, lift)
                pit = np.where(m, np.interp(w, [0, .25, .62, .85, 1], [-52, -34, 0, 17, 17]) * span, pit)
                # before the foot leaves: the heel comes up; after it lands: the toes come down
                r = np.clip((ph - (off - .34)) / .34, 0, 1) * (ph <= off) * (ph > off - .34)
                pit = np.where(r > 0, -52 * r ** 1.6 * span, pit)
                lift = np.where(r > 0, .108 * r ** 1.7 * span, lift)
                r2 = np.clip(1 - (ph - on) / .16, 0, 1) * (ph > on) * (ph < on + .16)
                pit = np.where(r2 > 0, 17 * r2 * span, pit)
            fp, fh = along(np.clip(q * L, 0 if a else -1e9, D_ if b else 1e9))
            fr = np.radians(fh)
            back = .10 * np.clip(-pit / 52, 0, 1) * (lift > 0) * 0
            ank = np.stack([fp[:, 0] + np.cos(fr) * sg * wide + np.sin(fr) * back, fp[:, 1] + np.sin(fr) * sg * wide - np.cos(fr) * back, (z[sd == "R"] if isinstance(z, tuple) else z) + self.H0["foot." + sd][2] + lift * q_], -1)
            tr_ = np.radians(fh + sg * toes)
            self.foot(sd, ank, np.stack([np.sin(tr_), -np.cos(tr_), 0 * tr_], -1), pit)
            self.turn("toe1-1." + sd, x=0)
            bendt = np.clip(-pit - 8, 0, 40)                                    # the toes stay on the ground while the heel rises
            self.turn("toe1-1." + sd, x=bendt * (lift < .108) * .8)
        self.leg_done, self.speed = True, go
        return self

    def takbo(self, pts, t0, t1, step=None, first="R", lean=13.0, taas=1.0, z=0.0, ease=(0, 0), kamay=1.0):
        """Runs along pts from t0 to t1. The legs swing by themselves and the lower foot carries the body, with a short flight between two
        steps. step: how long one is (m); taas: how high the knees come; kamay: how far the arms pump."""
        self.reset(); q_ = self.laki; step = .95 * q_ if step is None else step; t = self.t
        P = np.asarray(pts, float); seg = np.linalg.norm(np.diff(P, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)]); D_ = cum[-1]
        a, b = ease; v = D_ / (t1 - t0 - a / 2 - b / 2); u = t - t0
        s = np.where(u < 0, v * u * (a == 0), np.where(u < a, v * u * u / (2 * a + 1e-9), v * (u - a / 2)))
        s = np.where(u > t1 - t0 - b, D_ - v * np.maximum(t1 - t, 0) ** 2 / (2 * b + 1e-9), s) if b else s
        i = np.clip(np.searchsorted(cum, s, side="right") - 1, 0, len(seg) - 1); f = (s - cum[i]) / seg[i]; pos = P[i] + (P[i + 1] - P[i]) * f[:, None]
        d = (P[i + 1] - P[i]); hd = np.degrees(np.unwrap(np.arctan2(d[:, 0], -d[:, 1]))); hd = spring(np.radians(hd), 1.8, 1.0) * 180 / np.pi if len(seg) > 1 else hd
        go = np.clip(np.gradient(s, t) / v, 0, 1); ph = np.pi * s / step + (0 if first == "R" else np.pi)          # half a turn for one step
        self.place(pos[:, 0], pos[:, 1], z, hd)
        self.turn("root", x=lean * go * .6, y=2.6 * np.sin(ph) * go, z=9 * np.cos(ph) * go); self.turn("spine03", x=lean * go * .4, z=-9 * np.cos(ph) * go); self.turn("spine01", z=-7 * np.cos(ph) * go)
        sw = {}
        for sd, o in (("R", 0.0), ("L", np.pi)):
            c, n = np.cos(ph + o), np.sin(ph + o)                               # c: forward and back; n > 0: this foot swings forward through the air
            sw[sd] = c; air = np.clip(-n, 0, 1)
            th = (13 + 47 * taas * c) * go; kn = (16 + 88 * air ** 1.25 + 10 * np.clip(n, 0, 1)) * go
            self.turn("upperleg01." + sd, x=th + lean * .5 * go); self.turn("lowerleg01." + sd, x=-kn); self.turn("foot." + sd, x=(-18 * np.clip(-c, 0, 1) + 10 * np.clip(c, 0, 1) - 20 * air) * go)
        self._c = {}
        foot = np.minimum(*(np.minimum(self.at("foot." + sd)[:, 2] - self.H0["foot." + sd][2], self.at("toe1-1." + sd)[:, 2] - self.H0["toe1-1." + sd][2]) for sd in "LR"))
        T_ = np.array(np.broadcast_to(self.T, (self.N, 3)), float); T_[:, 2] += z - foot + .045 * q_ * np.abs(np.cos(ph)) ** 2 * go; self.T = T_; self._c = {}
        self.hang(16 + 68 * kamay * np.mean(go), 12, [-46 * kamay * sw["L"] * go + 6 * go, -46 * kamay * sw["R"] * go + 6 * go])
        for sd in "LR":
            self.fingers(sd, "fist" if kamay else "open")
        self.leg_done, self.speed, self.yugto = True, go, ph
        return self

    def luhod(self, x, y, heading, s, phi=14.0, wide=None, laylo=0.0):
        """From standing (s = 0) down to both knees (s = 1), over time; the toes stay where they are. phi: how far the hips are behind the knees
        (degrees; 60 sits on the heels). laylo: extra height of the ground."""
        self.reset(); wide = self.hakbang if wide is None else wide; s = np.broadcast_to(np.asarray(s, float), (self.N,)); phi = np.broadcast_to(np.asarray(phi, float), (self.N,)); self.place(x, y, 0.0, heading)
        for sd, sg in (("L", 1), ("R", -1)): self.turn("upperleg01." + sd, x=phi * s + 34 * s * (1 - s), z=sg * 5 * s); self.turn("lowerleg01." + sd, x=-(90 + phi) * s - 40 * s * (1 - s)); self.turn("foot." + sd, x=-66 * np.clip(s * 1.6 - .6, 0, 1) + 18 * s * (1 - s))
        m = lambda b: (np.broadcast_to(self.at(b + ".L"), (self.N, 3)) + np.broadcast_to(self.at(b + ".R"), (self.N, 3))) / 2  # noqa: E731
        low = np.minimum.reduce([m("foot")[:, 2] - self.H0["foot.L"][2] * np.where(s > .8, .75, 1), m("lowerleg01")[:, 2] - self.rig["hita"] * 1.05, m("toe1-1")[:, 2] - self.H0["toe1-1.L"][2]]); a = math.radians(np.mean(heading)); t0 = -self.H0["toe1-1.L"][1] * .8; q = m("toe1-1")
        self.T = np.stack([x + math.sin(a) * t0 - (q[:, 0] - x) , y - math.cos(a) * t0 - (q[:, 1] - y), laylo - low], 1); self._c = {}; self.hang(); self.leg_done = True; return self

    # ------------------------------------------------------------------ the back, the breath
    def lean(self, keys, d=.6):
        """The back: (time, x, y, z[, duration]): bow, tilt to the side, twist, spread over the spine."""
        v = tr(self.t, [(k[0], k[1:4], *(k[4:5])) for k in keys], d)
        v = spring(v, 2.2, .9)
        for b, w in (("spine04", .30), ("spine03", .25), ("spine02", .25), ("spine01", .20)):
            self.turn(b, v[:, 0] * w, v[:, 1] * w, v[:, 2] * w, add=True)
        return self

    def shift(self, keys, d=.6, hz=2.0):
        """Moves the whole body over its feet: (time, dx, dy, dz) in the room."""
        v = spring(tr(self.t, [(k[0], k[1:4], *(k[4:5])) for k in keys], d), hz, .95)
        self.T = np.asarray(self.T, float) + v
        self._c = {}
        return self

    def breathe(self, depth=1.0, hz=.27):
        a = .5 - .5 * np.cos(2 * np.pi * (hz * self.t + (self.seed % 97) / 97) + .35 * np.sin(2 * np.pi * hz * self.t))
        a = depth * (a - .4)
        self.turn("spine03", x=-.5 * a, add=True); self.turn("spine02", x=-1.0 * a, add=True); self.turn("neck01", x=1.1 * a, add=True)
        for s, sg in (("L", 1), ("R", -1)):
            self.turn("clavicle." + s, y=-sg * 1.3 * a, add=True)
        return self

    # ------------------------------------------------------------------ the head and the eyes
    def look(self, keys, head=.62, d=.42, tilt=0.0, limit=(68, 38), alive=1.0, hz=3.2):
        """keys: (when the look begins, target in the room (a place, or places over time)[, how much of the way the head goes]). The eyes jump
        there first, the head follows. The targets are kept for the lids and the blinks."""
        self._plant()
        t = self.t
        tg = [np.broadcast_to(np.asarray(k[1].v if isinstance(k[1], W) else k[1], float), (self.N, 3)) for k in keys]
        share = [k[2] if len(k) > 2 else head for k in keys]
        E = tg[0].copy()
        for i in range(1, len(keys)):
            E += mj((t - keys[i][0]) / .075)[:, None] * (tg[i] - tg[i - 1])
        for b in ("neck01", "neck02", "neck03", "head"):
            self.D[b] = np.eye(3)
        self._c = {}
        nod = self.nod
        yaw = pit = np.zeros(self.N)
        for _ in range(2):                                                      # the eyes' place depends on the head: twice is enough
            C = self.gp("spine01")[0]
            mid = (self.at("eye.L") + self.at("eye.R")) / 2
            ang = []
            for g in tg:
                u = unit(mv(tp(C), g - mid))
                ang.append(np.stack([np.degrees(np.unwrap(np.arctan2(u[:, 0], -u[:, 1]))), np.degrees(np.arcsin(np.clip(u[:, 2], -1, 1)))], 1))
            a = ang[0] * share[0]
            for i in range(1, len(keys)):
                a = a + mj((t - keys[i][0] - .05) / d)[:, None] * (ang[i] * share[i] - ang[i - 1] * share[i - 1])
            a = spring(a, hz, .82)
            yaw, pit = limit[0] * np.tanh(a[:, 0] / limit[0]), limit[1] * np.tanh(a[:, 1] / limit[1])
            y = yaw + alive * wob(t, self.seed + 11, .33, 1.3) + nod[:, 2]
            p = pit + alive * wob(t, self.seed + 12, .41, 1.0) - nod[:, 0]
            r = np.asarray(tilt) + alive * wob(t, self.seed + 13, .27, 1.3) + nod[:, 1]
            for b, w in (("neck01", .16), ("neck02", .17), ("neck03", .19), ("head", .48)):
                self.D[b] = rotm((0, 0, 1), y * w) @ rotm((1, 0, 0), -p * w) @ rotm((0, 1, 0), r * w)
            self._c = {}
        # the eyes: on the target, with the small jumps a resting eye makes
        rng = np.random.default_rng(self.seed + int(self.f[0]))
        q, jump = t[0], np.zeros((self.N, 2))
        while q < t[-1]:
            q += rng.uniform(.35, 1.3)
            jump += mj((t - q) / .05)[:, None] * (rng.normal(0, [1.3, .8]) - jump[np.searchsorted(t, min(q, t[-1]))])
        down = np.zeros(self.N)
        for s in "LR":
            b = "eye." + s
            G, P = self.gp(self.par[b])
            u = unit(mv(tp(G), E - self.at(b)))
            ya = np.degrees(np.arctan2(u[:, 0], -u[:, 1])) + alive * jump[:, 0]
            pa = np.degrees(np.arcsin(np.clip(u[:, 2], -1, 1))) + alive * jump[:, 1]
            ya, pa = 34 * np.tanh(ya / 34), np.clip(24 * np.tanh(pa / 24), -30, 20)
            v = np.stack([np.sin(np.radians(ya)) * np.cos(np.radians(pa)), -np.cos(np.radians(ya)) * np.cos(np.radians(pa)), np.sin(np.radians(pa))], 1)
            self.D[b] = between(self.E0[b] - self.H0[b], v)
            down = -pa
        self._c = {}
        for s in ("Left", "Right"):
            self.add("eyeLookDown" + s, np.clip((down - 6) / 24, 0, 1)); self.add("eyeLookUp" + s, np.clip((-down - 2) / 24, 0, 1))
        self.shifts = [k[0] for k in keys[1:]]
        return self

    # ------------------------------------------------------------------ the arms and the hands
    def _frame(self):
        return self.gp("spine01")[0]

    def _dir(self, v, s, world):
        v = np.asarray(v, float)
        if world:
            return np.broadcast_to(v, (self.N, 3))
        sg = 1 if s == "L" else -1
        return mv(np.broadcast_to(self._frame(), (self.N, 3, 3)), np.stack(np.broadcast_arrays(sg * v[..., 0], -v[..., 1], v[..., 2]), -1))

    def _point(self, p, s):
        if isinstance(p, W):
            return np.broadcast_to(p.v, (self.N, 3))
        sg = 1 if s == "L" else -1
        q = np.array([sg * p.v[0], -p.v[1], p.v[2]])
        if isinstance(p, H):
            return (self.at("eye.L") + self.at("eye.R")) / 2 + mv(np.broadcast_to(self.gp("head")[0], (self.N, 3, 3)), q)
        base = self.gp("shoulder01." + s)[1] + mv(self._frame(), self.H0["upperarm01." + s] - self.H0["shoulder01." + s])
        return base + mv(np.broadcast_to(self._frame(), (self.N, 3, 3)), q)

    def hand(self, s, keys, d=.42, beat=0.0, hz=4.6, damp=.80, life=1.0, shrug=1.0):
        """keys: (when the wrist has arrived, place (S, H, W, or None for the arm as it hangs or lies now), {options}). Options: hand (where
        the fingers point), palm (where the palm looks), elbow (where the elbow goes), all in the body's directions (out, forward, up), or
        in the room's with W; f: a name from HANDS; d: how long the way takes; arc: how far the way bends (out, forward, up)."""
        self._plant()
        t, N = self.t, self.N
        up, lo, wr, mid = "upperarm01." + s, "lowerarm01." + s, "wrist." + s, "finger3-1." + s
        full = lambda v: np.broadcast_to(np.asarray(v, float), (N, 3))  # noqa: E731
        Sh, El, Wr = full(self.at(up)), full(self.at(lo)), full(self.at(wr))
        ax = unit(Wr - Sh)
        p0 = El - Sh
        rest = (Wr, unit(full(self.at(mid)) - Wr), full(self.palm(s)), unit(p0 - ax * dot(p0, ax)[:, None] + 1e-6))
        now_f = self.hands.get(s, HANDS["relax"])
        pos, hd, pm, el, fg, arcs, times = [], [], [], [], [], [], []
        for k in keys:
            o = k[2] if len(k) > 2 else {}
            w = isinstance(k[1], W)
            if k[1] is None or isinstance(k[1], Z):
                a, b, c, e = rest; a = a if k[1] is None else a + k[1].v
            else:
                a = self._point(k[1], s)
                b = self._dir(o.get("hand", (0, 1, .1)), s, w and "hand" in o); c = self._dir(o.get("palm", (-.6, .1, -.8)), s, w and "palm" in o); e = self._dir(o.get("elbow", (.55, -.35, -.75)), s, w and "elbow" in o)
            pos.append(a); hd.append(unit(b)); pm.append(unit(c)); el.append(unit(e))
            fg.append(HANDS[o["f"]] if "f" in o else (fg[-1] if fg else now_f)); arcs.append(self._dir(o.get("arc", (0, 0, 0)), s, False)); times.append((k[0], o.get("d", d)))
        P, A, C, E = pos[0].copy(), hd[0].copy(), pm[0].copy(), el[0].copy()
        F = np.broadcast_to(np.array([list(x) for x in fg[0][:5]], float), (N, 5, 3)).copy(); spread = np.full(N, float(fg[0][5]))
        for i in range(1, len(keys)):
            T_, w = times[i]
            q = mj((t - (T_ - w)) / w)[:, None]
            P += q * (pos[i] - pos[i - 1]) + 4 * q * (1 - q) * arcs[i]
            A += q * (hd[i] - hd[i - 1]); C += q * (pm[i] - pm[i - 1]); E += q * (el[i] - el[i - 1])
            qf = mj((t - (T_ - w * .8)) / (w * .9))
            F += qf[:, None, None] * (np.array([list(x) for x in fg[i][:5]], float) - np.array([list(x) for x in fg[i - 1][:5]], float)); spread += qf * (fg[i][5] - fg[i - 1][5])
        rel = P - Sh                                                            # the spring works on the way seen from the shoulder, so that a moving body does not drag it
        rel = spring(rel, hz, damp)
        if beat:                                                                # small strokes with the voice
            lv = np.array([self.loud(x) for x in t])
            acc = spring(np.clip(lv - .25, 0, 1.2), 3.0, .7)
            rel = rel + self._dir((.10, .35, -.65), s, False) * (acc * beat)[:, None]
        if life:
            rel = rel + np.stack([wob(t, self.seed + 31 + (s == "L") * 5 + j, .5, .0035 * life) for j in range(3)], 1)
        P = Sh + rel; P = P + self.labas_sa_ulo(P, unit(A), unit(C))
        self.reach(s, P, unit(E), unit(A), unit(C), shrug)
        self.fingers(s, F, spread + (wob(t, self.seed + 41 + (s == "L"), .4, 2.0) if life else 0))
        return self

    def ulo(self):
        """The middle of the head over time, its turn, and its half size as a block (m)."""
        q, b = np.array(self.rig["ulo"]), np.array(self.rig["bloke"]); G, P = self.gp("head")
        return np.broadcast_to(P + mv(G, q[:3] - self.H0["head"]), (self.N, 3)), np.broadcast_to(G, (self.N, 3, 3)), b[:3] * q[3], b[3]

    def labas_sa_ulo(self, P, A, C, gap=.004):
        """How far a wrist at P (fingers along A, palm along C) has to move so that the hand lies on the head and not in it."""
        c, G, h, n = self.ulo(); out = np.zeros_like(P); lk = self.rig["palad"][0] / .36; ht = self.rig["palad"][1]
        for _ in range(4):
            for along, r in ((.0, ht * 1.7), (.35, ht), (.70, ht), (1.0, ht * .9)):
                q = mv(tp(G), P + out + along * lk * A - c); e = h + r + gap; f = (np.abs(q / e) ** n).sum(1) ** (1 / n)
                g = np.sign(q) * np.abs(q / e) ** (n - 1) / e; g = unit(g); need = np.maximum(1 - f, 0) * np.linalg.norm(q, axis=1)
                out = out + mv(G, g) * need[:, None]
        return out

    def reach(self, s, target, elbow, hand=None, palm=None, shrug=1.0):
        up, lo, wr = "upperarm01." + s, "lowerarm01." + s, "wrist." + s
        for b in (up, "upperarm02." + s, lo, "lowerarm02." + s, wr):
            self.D[b] = np.eye(3)
        self._c = {}
        N = self.N
        P = np.broadcast_to(self.at(up), (N, 3))
        a = np.linalg.norm(self.H0[lo] - self.H0[up]); c = np.linalg.norm(self.H0[wr] - self.H0[lo])
        if shrug:                                                               # a raised or far reaching arm takes the shoulder with it
            d = target - P
            hi, far = np.clip(d[:, 2] / (a + c), -.1, 1), np.clip(np.linalg.norm(d, axis=1) / (a + c) - .9, 0, .25)
            q = spring(np.maximum(hi, 0) * 20 + far * 40, 5, 1.0) * shrug
            sg = 1 if s == "L" else -1
            self.turn("clavicle." + s, y=-sg * q, add=True)
            f = mv(tp(np.broadcast_to(self._frame(), (N, 3, 3))), d)
            self.turn("clavicle." + s, z=-sg * np.clip(-f[:, 1] / (a + c) - .55, 0, .5) * 24 * shrug, add=True)
            P = np.broadcast_to(self.at(up), (N, 3))
        u, d = unit(target - P), np.linalg.norm(target - P, axis=1)
        L = np.minimum(d, (a + c) * .997)
        pole = siko(u, unit(elbow - u * dot(elbow, u)[:, None]))
        k = np.clip((a * a + L * L - c * c) / (2 * a * L), -1, 1)
        e = P + u * (a * k)[:, None] + pole * (a * np.sqrt(1 - k * k))[:, None]
        self.aim(up, e - P, end=lo)
        self.aim(lo, P + u * L[:, None] - self.at(lo), end=wr)
        if hand is not None and palm is not None:
            hand, palm = kamay(np.broadcast_to(hand, (N, 3)), np.broadcast_to(palm, (N, 3)))
        if hand is not None:
            f0 = unit(np.broadcast_to(self.at("finger3-1." + s), (N, 3)) - np.broadcast_to(self.at(wr), (N, 3)))
            bendw = np.degrees(np.arccos(np.clip(dot(f0, hand), -1, 1)))       # a wrist bends some 70 degrees at most
            w = np.where(bendw > 68, 68 / np.maximum(bendw, 1e-6), 1.0)
            hand = mv(rotm(np.cross(f0, hand) + 1e-9, bendw * w), f0)
            self.aim(wr, hand, end="finger3-1." + s)
        if palm is not None:                                                    # the turn of the palm is shared by the forearm and the wrist
            def ang():
                f = unit(self.at("finger3-1." + s) - self.at(wr)); n = self.palm(s)
                q = unit(palm - f * dot(palm, f)[:, None])
                return f, np.degrees(np.arctan2(dot(f, np.cross(n, q)), dot(n, q)))
            f, x = ang()
            x = np.degrees(np.unwrap(np.radians(x)))
            x = x - 360 * np.round(np.median(x) / 360)
            fore = unit(self.at(wr) - self.at("lowerarm02." + s))
            self.spin("lowerarm02." + s, fore, x * .62)
            if hand is not None:
                self.aim(wr, hand, end="finger3-1." + s)
            f, x = ang()
            self.spin(wr, f, x)
        return self

    def spin(self, b, axis, deg):
        G = self.gp(b)[0]
        self.set(b, tp(self.gp(self.par[b])[0]) @ rotm(axis, deg) @ G)

    def palm(self, s):
        w, i, p = self.at("wrist." + s), self.at("finger2-1." + s), self.at("finger5-1." + s)
        n = unit(np.cross(i - w, p - w))
        return -n if s == "L" else n

    def fingers(self, s, shape, spread=None):
        """shape: a name from HANDS or curls (5, 3), also over time."""
        if isinstance(shape, str):
            self.hands[s] = HANDS[shape]
            spread = HANDS[shape][5] if spread is None else spread
            shape = np.array([list(x) for x in HANDS[shape][:5]], float)
        w, i, p = (self.H0[n + s] for n in ("wrist.", "finger2-1.", "finger5-1."))
        n = unit(np.cross(i - w, p - w)) * (-1 if s == "L" else 1)
        sg = 1 if s == "L" else -1
        for k in range(5):
            for j in range(3):
                b = f"finger{k + 1}-{j + 1}.{s}"
                ax = unit(np.cross(unit(self.E0[b] - self.H0[b]), n))
                M = rotm(ax, shape[..., k, j])
                M = M[0] if M.shape[0] == 1 else M
                if j == 0 and spread is not None and k:
                    q = rotm(n, sg * np.asarray(spread) * (2.4 - k) * -.55)
                    M = (q[0] if q.shape[0] == 1 else q) @ M
                self.D[b] = M
        self._c = {}
        return self

    def grip0(self, s):
        """The frame of a hand in the rest pose (4 x 4, in the skeleton's own space): origin in the palm, y along the fingers, z out of the palm."""
        w, m, i, p = (self.H0[n + s] for n in ("wrist.", "finger3-1.", "finger2-1.", "finger5-1."))
        y = unit(m - w)
        z = unit(np.cross(i - w, p - w)) * (-1 if s == "L" else 1)
        z = unit(z - y * (z @ y))
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = np.cross(y, z), y, z, w + y * self.rig["palad"][0] + z * self.rig["palad"][1]
        return M

    def hold(self, s, ob, m=None):
        """Puts ob into the hand for the whole shot. m: its place in the hand's frame (4 x 4)."""
        b = "wrist." + s
        B = np.array(self.rig.data.bones[b].matrix_local)
        B = B @ np.array([[1, 0, 0, 0], [0, 1, 0, self.rig.data.bones[b].length], [0, 0, 1, 0], [0, 0, 0, 1.0]])
        M = np.linalg.inv(B) @ self.grip0(s) @ (np.eye(4) if m is None else np.array(m))
        from mathutils import Matrix
        ob.parent, ob.parent_type, ob.parent_bone = self.rig, "BONE", b
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = Matrix(M.tolist())
        return ob

    def grip(self, s, m=None):
        """Where a thing held with place m is in the room, over time: (turn (N, 3, 3), place (N, 3))."""
        b = "wrist." + s
        G, P = self.gp(b)
        M = self.grip0(s) @ (np.eye(4) if m is None else np.array(m))
        return np.broadcast_to(G @ M[:3, :3], (self.N, 3, 3)), np.broadcast_to(P + mv(G, M[:3, 3] - self.H0[b]), (self.N, 3))

    # ------------------------------------------------------------------ the face
    def loud(self, t):
        L = T.loud() if not hasattr(Kilos, "_loud") else Kilos._loud
        Kilos._loud = L
        x = t * FPS
        i = int(np.clip(math.floor(x), 0, len(L) - 2))
        return L[i] + (L[i + 1] - L[i]) * float(np.clip(x - i, 0, 1))

    def add(self, name, v):
        self.s[name] = self.s.get(name, 0.0) + np.asarray(v, float)

    def face(self, keys, d=.32, uneven=.07):
        """Expressions: (when it has arrived, {shape: value}[, duration]). "smile", "eyes", "brow" are short for the pairs."""
        short = dict(smile=("mouthSmileLeft", "mouthSmileRight"), cheeks=("cheekSquintLeft", "cheekSquintRight"), squint=("eyeSquintLeft", "eyeSquintRight"), wide=("eyeWideLeft", "eyeWideRight"),
                     brow=("browOuterUpLeft", "browOuterUpRight"), inner=("browInnerUp",), frown=("mouthFrownLeft", "mouthFrownRight"), knit=("browDownLeft", "browDownRight"), jaw=("jawOpen",),
                     lids=("eyeBlinkLeft", "eyeBlinkRight"), press=("mouthPressLeft", "mouthPressRight"), upper=("mouthUpperUpLeft", "mouthUpperUpRight"), stretch=("mouthStretchLeft", "mouthStretchRight"),
                     dimple=("mouthDimpleLeft", "mouthDimpleRight"), sneer=("noseSneerLeft", "noseSneerRight"), lower=("mouthLowerDownLeft", "mouthLowerDownRight"), pucker=("mouthPucker",), funnel=("mouthFunnel",))
        flat = []
        for k in keys:
            q = {}
            for n, v in k[1].items():
                for m in short.get(n, (n,)):
                    q[m] = v
            flat.append(q)
        r = np.random.default_rng(self.seed + 5)
        for n in sorted({n for q in flat for n in q}):
            v = tr(self.t, [(k[0], q.get(n, 0.0), *(k[2:3])) for k, q in zip(keys, flat)], d)
            side = 1 + uneven * (r.uniform(-1, 1) if n.endswith(("Left", "Right")) else 0)
            self.add(n, spring(v, 6.0, .9) * side)
        return self

    def blink(self, rate=3.4, lid=.08, at=(), quiet=()):
        """Blinks by itself about every rate seconds, with the big shifts of the eyes, and at the given times; not inside quiet (a, b)."""
        t, rng = self.t, np.random.default_rng(self.seed * 3 + int(self.f[0]))
        ts, q = list(at), t[0] + rng.uniform(.3, rate)
        while q < t[-1]:
            ts.append(q)
            q += rng.uniform(.55, 1.5) * rate
        ts += [x + .02 for x in getattr(self, "shifts", []) if rng.random() < .55]
        ts = sorted(ts)
        ts = [x for i, x in enumerate(ts) if (i == 0 or x - ts[i - 1] > .5) and not any(a <= x <= b for a, b in quiet)]
        v = np.zeros(self.N)
        for x in ts:
            v = np.maximum(v, np.interp(t - x, [-.075, 0, .035, .11, .19], [0, .97, .97, .35, 0]))
        for s in ("Left", "Right"):
            self.add("eyeBlink" + s, np.maximum(v, 0))
        self.lid = lid
        return self

    def talk(self, a=None, b=None, gain=1.0, head=1.0):
        """Lips, jaw, brows and head follow the recording between the film times a and b (the whole shot if not given)."""
        t = self.t
        a, b = t[0] - .2 if a is None else a, t[-1] + .2 if b is None else b
        snd = [s for s in T.sounds() if s[1] >= a - .02 and s[2] <= b + .02]
        if not snd:
            return self
        num, den = {}, np.full(self.N, 1e-6)
        quiet = np.ones(self.N)
        for c, p, q, w, _ in snd:
            shapes, insist, reach = LIPS.get(c, ({}, .1, .05))
            mid, half = (p + q) / 2 - .018, (q - p) / 2                        # the lips are a little ahead of the sound
            x = np.maximum(np.abs(t - mid) - half * .55, 0) / reach
            g = insist * np.exp(-x ** 1.5)
            den += g
            for n, v in shapes.items():
                num[n] = num.get(n, 0) + g * v
            quiet = np.minimum(quiet, np.clip(np.maximum(np.abs(t - (p + q) / 2) - (q - p) / 2, 0) / .13, 0, 1))
        on = 1 - quiet * quiet * (3 - 2 * quiet)                                # 0 where nothing is said
        lv = np.array([self.loud(x) for x in t])
        amp = spring(np.clip(.62 + .48 * lv, .55, 1.15), 7, 1.0)
        for n, v in num.items():
            g = on * v / den * gain
            self.add(n, np.clip(g * (1.0 if n in ("viseme_PP", "viseme_SS", "viseme_CH") else amp), 0, 1.1))
        self.say = np.maximum(self.say, on) if self.say is not None else on
        # the head nods with the stress, the brows go up with it
        acc = spring(np.clip(lv - .45, 0, 1) * on, 2.6, .75)
        slow = spring(np.clip(lv, 0, 1) * on, .8, 1.0)
        n = self.nod
        self.nod = n + np.stack([head * (acc * 7.5 - slow * 2.6), head * wob(t, self.seed + 21, .55, 2.0) * on, head * wob(t, self.seed + 22, .60, 3.2) * on], 1)
        self.add("browInnerUp", .22 * acc * head); self.add("browOuterUpLeft", .20 * acc * head); self.add("browOuterUpRight", .20 * acc * head)
        return self

    def laugh(self, a, b, power=1.0, hz=4.6, back=9.0):
        """Laughs between a and b: the mouth opens, chest, shoulders and head shake, the head goes back a little."""
        t = self.t
        env = mj((t - a) / .28) * (1 - mj((t - b + .45) / .55)) * power
        ph = np.cumsum(np.full(self.N, hz / FPS) * (1 - .25 * np.clip((t - a) / max(b - a, .1), 0, 1))) + (self.seed % 13) / 13
        pulse = np.maximum(np.sin(2 * np.pi * ph), -.35)
        for x in (.5, 1.6):                                                     # a new breath in between
            c = a + x * (b - a)
            env = env * (1 - .5 * np.exp(-((t - c) / .16) ** 2)) if x < 1 and b - a > 1.5 else env
        sh = env * pulse
        self.turn("spine03", x=1.1 * sh, add=True); self.turn("spine01", x=1.7 * sh, add=True)
        for s, sg in (("L", 1), ("R", -1)):
            self.turn("clavicle." + s, y=-sg * 2.2 * sh, add=True)
        self.nod = self.nod + np.stack([-back * env + 2.0 * sh, 2.5 * env * np.sin(2 * np.pi * .7 * t + self.seed), 0 * env], 1)
        for n, v in dict(mouthSmileLeft=.80, mouthSmileRight=.80, cheekSquintLeft=.75, cheekSquintRight=.75, eyeSquintLeft=.55, eyeSquintRight=.55, jawOpen=.30, mouthUpperUpLeft=.35, mouthUpperUpRight=.35, browInnerUp=.15, eyeBlinkLeft=.28, eyeBlinkRight=.28).items():
            self.add(n, env * v)
        self.add("jawOpen", .10 * sh)
        return self

    # ------------------------------------------------------------------ writing it down
    def bake(self):
        self._plant()
        # the face
        s = {n: np.broadcast_to(np.asarray(v, float), (self.N,)).copy() for n, v in self.s.items()}
        if self.say is not None:                                                # while the lips speak, the expression leaves the mouth to them
            for n in MOUTH_SHAPES:
                if n in s:
                    extra = s[n] if n != "jawOpen" else np.zeros(self.N)
                    s[n] = s[n] - extra * .75 * self.say
            for n in ("mouthSmileLeft", "mouthSmileRight"):
                if n in s:
                    s[n] = s[n] * (1 - .38 * self.say)
            close = s.get("viseme_PP", 0) * self.say
            for n in ("jawOpen", "mouthSmileLeft", "mouthSmileRight", "mouthUpperUpLeft", "mouthUpperUpRight"):
                if n in s:
                    s[n] = s[n] * (1 - .55 * np.clip(close, 0, 1))
        for n, v in self.base.items():
            s[n] = s.get(n, np.zeros(self.N)) + v
        lid = getattr(self, "lid", .08)
        for e in ("Left", "Right"):
            v = s.get("eyeBlink" + e, np.zeros(self.N))
            w = np.clip(s.get("eyeWide" + e, np.zeros(self.N)), 0, 1)
            s["eyeBlink" + e] = np.maximum(v, lid * (1 - w)) * 1.0
            s["eyeWide" + e] = w * (1 - np.clip(v, 0, 1))
            s["eyeLookDown" + e] = s.get("eyeLookDown" + e, np.zeros(self.N)) * (1 - np.clip(v, 0, 1))
            if "eyeSquint" + e in s:
                s["eyeSquint" + e] = s["eyeSquint" + e] * (1 - .8 * np.clip(v, 0, 1))
        rig, f = self.rig, self.f
        act = bpy.data.actions.new(f"{self.name}_kilos")
        ad = rig.animation_data or rig.animation_data_create()
        ad.action = act

        def put(idb, action, path, i, v):
            fc = action.fcurve_ensure_for_datablock(idb, path, index=i)
            kp = fc.keyframe_points
            kp.clear(); kp.add(len(f))
            co = np.empty(2 * len(f)); co[0::2], co[1::2] = f, v
            kp.foreach_set("co", co); kp.foreach_set("interpolation", np.ones(len(f), int)); fc.update()
        from mathutils import Matrix
        for b in self.order:
            M = self.R0[b].T @ self.D[b] @ self.R0[b]
            if M.ndim == 2:
                rig.pose.bones[b].rotation_quaternion = Matrix(M.tolist()).to_quaternion()
                continue
            q = quat(M)
            for i in range(4):
                put(rig, act, f'pose.bones["{b}"].rotation_quaternion', i, q[:, i])
        if np.ndim(self.T) == 2:
            for i in range(3):
                put(rig, act, "location", i, self.T[:, i])
        else:
            rig.location = self.T
        if np.ndim(self.hd):
            put(rig, act, "rotation_euler", 2, np.radians(self.hd))
        else:
            rig.rotation_euler = (0, 0, math.radians(self.hd))
        # the eyes are painted: these numbers on the head move them
        o, a3 = bpy.data.objects[self.name + ".body"], bpy.data.actions.new(f"{self.name}_mata"); (o.animation_data or o.animation_data_create()).action = a3
        g = lambda n: np.clip(np.broadcast_to(s.get(n, 0.0), (self.N,)), 0, 1)  # noqa: E731
        raw = lambda n: np.broadcast_to(np.asarray(s.get(n, 0.0), float), (self.N,))  # noqa: E731
        fw = -np.broadcast_to(self.D["eye.L"], (self.N, 3, 3))[:, :, 1]
        v = dict(mx=np.degrees(np.arctan2(fw[:, 0], -fw[:, 1])) / 34, mz=np.degrees(np.arcsin(np.clip(fw[:, 2], -1, 1))) / 24, bl=1 + raw("iris"), lh=g("luha"), pm=raw("pula"),
                 kn=np.clip(.9 * g("browInnerUp") + .5 * (g("browOuterUpLeft") + g("browOuterUpRight")) / 2 - .6 * g("browDownLeft"), 0, 1), kg=np.clip((g("browDownLeft") + g("browDownRight")) / 2 + .35 * g("browInnerUp") - .15, 0, 1))
        for e, q in (("Left", "L"), ("Right", "R")):
            v.update({"pk" + q: pikit(g("eyeBlink" + e), g("eyeLookDown" + e)), "sk" + q: np.clip(.85 * g("eyeSquint" + e) + .45 * g("cheekSquint" + e), 0, 1), "lk" + q: g("eyeWide" + e), "lt" + q: g("patak" + e),
                      "tl" + q: np.clip(raw("slant") + .85 * g("browDown" + e) - .80 * g("browInnerUp") * (1 - g("browDown" + e)), -1, 1)})
        for n, y in v.items(): put(o, a3, f'["{n}"]', 0, y)
        for o in self.meshes:
            sk = o.data.shape_keys
            a2 = None
            for kb in sk.key_blocks:
                if kb.name == "Basis":
                    continue
                v = s.get(kb.name)
                if v is None or np.ptp(v) < 1e-4:
                    kb.value = 0.0 if v is None else float(np.clip(v[0], 0, 1))
                    continue
                if a2 is None:
                    a2 = bpy.data.actions.new(o.name + "_mukha")
                    (sk.animation_data or sk.animation_data_create()).action = a2
                put(sk, a2, f'key_blocks["{kb.name}"].value', 0, np.clip(v, 0, 1))
        return self


# --- the camera -------------------------------------------------------------------------------------------------------------------

class Kamera:
    """A camera for one shot: places and targets with times, lens, sharpness on a point, and the small unrest of a hand."""
    def __init__(self, f0, f1, name="Kamera", hand=1.0, near=.05, far=300.0):
        sc = bpy.context.scene
        self.f = np.arange(f0 - 1, f1 + 2)
        self.t = (self.f - 1) / FPS
        cam = bpy.data.cameras.new(name)
        self.ob = bpy.data.objects.new(name, cam)
        sc.collection.objects.link(self.ob)
        sc.camera = self.ob
        cam.sensor_fit, cam.sensor_height, cam.clip_start, cam.clip_end = "VERTICAL", 36.0, near, far
        self.hand, self.f0, self.f1 = hand, f0, f1

    def go(self, pos, aim, lens=35.0, focus=None, fstop=None, roll=0.0, soft=None):
        """pos, aim: a place, an array over time, or (time, place[, duration]) keys. lens: a number or keys. focus: a place (sharp there) or keys."""
        t = self.t

        def path(v, d=9.0):
            if isinstance(v, np.ndarray) and v.ndim == 2:
                return v
            if isinstance(v, list):
                return tr(t, v, max(t[-1] - t[0], .1))
            return np.broadcast_to(np.asarray(v, float), (len(t), np.size(v)) if np.ndim(v) else (len(t),)).astype(float).copy()
        P, A = path(pos), path(aim)
        if soft:
            P, A = spring(P, soft, .95), spring(A, soft, .95)
        h = self.hand
        P = P + np.stack([wob(t, 501 + i + self.f0, .22, .006 * h) for i in range(3)], 1)
        z = unit(P - A)
        right = unit(np.cross([0, 0, 1.0], z))
        u = np.cross(z, right)
        M = np.stack([right, u, z], -1)
        M = M @ rotm((0, 0, 1), np.broadcast_to(np.asarray(roll, float), t.shape) + wob(t, 540 + self.f0, .19, .16 * h)) @ rotm((1, 0, 0), wob(t, 550 + self.f0, .27, .14 * h)) @ rotm((0, 1, 0), wob(t, 560 + self.f0, .24, .16 * h))
        q = quat(M)
        ob, cam, f = self.ob, self.ob.data, self.f
        ob.rotation_mode = "QUATERNION"
        act = bpy.data.actions.new("Kamera"); (ob.animation_data or ob.animation_data_create()).action = act

        def put(idb, action, p, i, v):
            fc = action.fcurve_ensure_for_datablock(idb, p, index=i)
            fc.keyframe_points.clear(); fc.keyframe_points.add(len(f))
            co = np.empty(2 * len(f)); co[0::2], co[1::2] = f, v
            fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", np.ones(len(f), int)); fc.update()
        for i in range(3):
            put(ob, act, "location", i, P[:, i])
        for i in range(4):
            put(ob, act, "rotation_quaternion", i, q[:, i])
        a2 = bpy.data.actions.new("Lente"); (cam.animation_data or cam.animation_data_create()).action = a2
        L = path(lens) if not isinstance(lens, list) else tr(t, lens)
        put(cam, a2, "lens", 0, L.reshape(len(t)))
        cam.dof.use_dof = fstop is not None
        if fstop is not None:
            F = path(focus if focus is not None else aim) if not isinstance(focus, list) else tr(t, focus)
            d = np.maximum(dot(P - F, z), .06)
            put(cam, a2, "dof.focus_distance", 0, d)
            fs = fstop if not isinstance(fstop, list) else tr(t, fstop)
            put(cam, a2, "dof.aperture_fstop", 0, np.broadcast_to(np.asarray(fs, float), t.shape))
            cam.dof.aperture_blades = 7
        self.P, self.M, self.L = P, M, L.reshape(len(t))
        return self
