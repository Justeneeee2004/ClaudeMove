"""galaw.py: posing the cartoon people (they stand on MakeHuman's default skeleton).

Turns are given in the body's own axes, so nobody has to know how a bone is rolled:
  x  the axis through both hips (+ leans or lifts forward), y  from back to front, z  up. The body faces -Y at rest.
A = Actor("berting"); A.turn("neck01", x=10); A.reach("R", point, elbow=...); A.sit(seat_z); A.look(point); A.face(jawOpen=.3)
"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

FINGERS = {"thumb": 1, "index": 2, "middle": 3, "ring": 4, "pinky": 5}
rad = math.radians


class Actor:
    def __init__(self, name):
        self.name, self.rig = name, bpy.data.objects[name]
        self.body = bpy.data.objects[name + ".body"]
        self.b, self.rest = self.rig.pose.bones, {b.name: b.matrix_local.to_3x3() for b in self.rig.data.bones}
        self.dir = {b.name: (b.tail_local - b.head_local).normalized() for b in self.rig.data.bones}       # Bone.vector is in the parent's frame
        self.faces = [o for o in self.rig.children if o.type == "MESH" and o.data.shape_keys]
        self.base = {k.name: k.value for k in self.body.data.shape_keys.key_blocks}
        for p in self.b:
            p.rotation_mode = "QUATERNION"

    # placing
    def put(self, x, y, z=0.0, heading=0.0):
        """heading 0 faces -Y (the street), 180 faces the mirror."""
        self.rig.location, self.rig.rotation_euler = (x, y, z), (0, 0, rad(heading))
        bpy.context.view_layer.update()
        return self

    def sit(self, x, y, seat, heading=0.0, spread=9.0, thigh=84.0, shin=80.0, lean=-8.0, under=None):
        under = self.rig["upo"] if under is None else under; hip = self.rig.data.bones["upperleg01.L"].head_local.z
        self.put(x, y, seat + under - hip, heading)
        for s, sg in (("L", 1), ("R", -1)):
            self.turn("upperleg01." + s, x=thigh, z=sg * spread)
            self.turn("lowerleg01." + s, x=-shin)
            self.turn("foot." + s, x=4)
        self.turn("spine04", x=lean * .5); self.turn("spine02", x=lean * .5)
        return self

    # turning
    def q(self, bone, x=0.0, y=0.0, z=0.0):
        """+x swings the bone's lower end forward for legs and arms, and bows the spine and head forward."""
        up = self.dir[bone].z > 0 or bone in ("root",)
        sx = 1.0 if up else -1.0
        R = Matrix.Rotation(rad(z), 3, "Z") @ Matrix.Rotation(rad(y), 3, "Y") @ Matrix.Rotation(rad(x) * sx, 3, "X")
        r = self.rest[bone]
        return (r.inverted() @ R @ r).to_quaternion()

    def turn(self, bone, x=0.0, y=0.0, z=0.0, add=False):
        q = self.q(bone, x, y, z)
        self.b[bone].rotation_quaternion = (self.b[bone].rotation_quaternion @ q) if add else q
        return self

    def at(self, bone, tail=False):
        bpy.context.view_layer.update()
        p = self.b[bone]
        return self.rig.matrix_world @ (p.tail if tail else p.head)

    def aim(self, bone, direction, end=None, roll=None):
        """Turns a bone (and what hangs on it) so that the line from its head to end points along direction (world)."""
        bpy.context.view_layer.update()
        p = self.b[bone]; mw = self.rig.matrix_world.to_3x3()
        now = (mw @ ((self.b[end].head if end else p.tail) - p.head)).normalized()
        R = now.rotation_difference(Vector(direction).normalized()).to_matrix()
        if roll:
            R = Matrix.Rotation(rad(roll), 3, Vector(direction).normalized()) @ R
        m = mw.inverted() @ R @ mw @ p.matrix.to_3x3()
        par = p.parent.matrix.to_3x3() if p.parent else Matrix.Identity(3)
        base = par @ (self.rest[p.parent.name].inverted() if p.parent else Matrix.Identity(3)) @ self.rest[bone]
        p.rotation_quaternion = (base.inverted() @ m).to_quaternion()
        bpy.context.view_layer.update()

    def reach(self, side, target, elbow=(0, 0, -1), hand=None, palm=None, shrug=0.0):
        """The wrist goes to target (world); the elbow bends towards elbow (world direction). hand: where the fingers point;
        palm: where the palm faces."""
        up, lo, wr = "upperarm01." + side, "lowerarm01." + side, "wrist." + side
        if shrug:
            self.turn("clavicle." + side, y=(-1 if side == "L" else 1) * shrug)
        for b in (up, lo, "lowerarm02." + side, "upperarm02." + side, wr):
            self.b[b].rotation_quaternion = (1, 0, 0, 0)
        bpy.context.view_layer.update()
        S, E, W, T = self.at(up), self.at(lo), self.at(wr), Vector(target)
        a, c = (E - S).length, (W - E).length
        d = T - S; L = min(d.length, (a + c) * .998); u = d.normalized()
        pole = Vector(elbow) - u * Vector(elbow).dot(u); pole.normalize()
        k = (a * a + L * L - c * c) / (2 * a * L); k = max(-1, min(1, k))
        e = S + u * (a * k) + pole * (a * math.sqrt(1 - k * k))
        self.aim(up, e - S, end=lo)
        self.aim(lo, (S + u * L) - self.at(lo), end=wr)
        if hand is not None:
            self.aim(wr, hand, end="finger3-1." + side)
        if palm is not None:                                       # share the twist between the forearm and the wrist
            f = (self.at("finger3-1." + side) - self.at(wr)).normalized()
            n = self.palm(side); want = Vector(palm); want = (want - f * want.dot(f)).normalized()
            ang = math.degrees(math.atan2(f.dot(n.cross(want)), n.dot(want)))
            self._spin("lowerarm02." + side, ang * .55); self.aim(wr, f if hand is None else hand, end="finger3-1." + side)
            n = self.palm(side); ang = math.degrees(math.atan2(f.dot(n.cross(want)), n.dot(want)))
            self._spin(wr, ang, axis=f)
        return self

    def _spin(self, bone, deg, axis=None):
        bpy.context.view_layer.update()
        p = self.b[bone]; mw = self.rig.matrix_world.to_3x3()
        ax = Vector(axis) if axis is not None else (mw @ (p.tail - p.head)).normalized()
        R = Matrix.Rotation(rad(deg), 3, ax); m = mw.inverted() @ R @ mw @ p.matrix.to_3x3()
        par = p.parent; base = par.matrix.to_3x3() @ self.rest[par.name].inverted() @ self.rest[bone]
        p.rotation_quaternion = (base.inverted() @ m).to_quaternion(); bpy.context.view_layer.update()

    def palm(self, side):
        """The way the palm faces now (world)."""
        w, i, p = self.at("wrist." + side), self.at("finger2-1." + side), self.at("finger5-1." + side)
        n = (i - w).cross(p - w).normalized()
        return -n if side == "L" else n

    def fingers(self, side, curl=20.0, spread=0.0, **each):
        """curl in degrees for every finger, or by name: thumb, index, middle, ring, pinky (a number, or three for the joints)."""
        bpy.context.view_layer.update()
        rb = self.rig.data.bones
        w, i, p = (rb[n + side].head_local for n in ("wrist.", "finger2-1.", "finger5-1."))
        n = (i - w).cross(p - w).normalized() * (-1 if side == "L" else 1)            # palm normal at rest
        for f, k in FINGERS.items():
            c = each.get(f, curl * (.45 if f == "thumb" else 1.0)); c = c if hasattr(c, "__len__") else (c * .85, c * 1.15, c * .8)
            for j in range(3):
                nm = f"finger{k}-{j + 1}.{side}"; d = self.dir[nm]; ax = d.cross(n).normalized()
                R = Matrix.Rotation(rad(c[j]), 3, ax); r = self.rest[nm]
                self.b[nm].rotation_quaternion = (r.inverted() @ R @ r).to_quaternion()
        return self

    def grip(self, side):
        """The frame of a hand (world): origin in the palm, y along the fingers, z out of the palm, x = y cross z (towards the thumb
        of a right hand, away from the thumb of a left hand)."""
        w, m = self.at("wrist." + side), self.at("finger3-1." + side); y = (m - w).normalized(); z = self.palm(side); z = (z - y * z.dot(y)).normalized(); x = y.cross(z); o = w + y * .055 + z * .018
        return Matrix(((x.x, y.x, z.x, o.x), (x.y, y.y, z.y, o.y), (x.z, y.z, z.z, o.z), (0, 0, 0, 1)))

    def hold(self, side, ob, m=Matrix()):
        """Puts ob into the hand (m: its place in the hand's frame) and hangs it on the wrist."""
        G = self.grip(side) @ m; ob.parent, ob.parent_type, ob.parent_bone = self.rig, "BONE", "wrist." + side; bpy.context.view_layer.update(); ob.matrix_world = G
        return ob

    def point(self, side, ob, target, grip=(0, 0, -.066), lift=(0, .075, .020), face=(0, 1, 0)):
        """Holds a tool whose working end is its own +z so that it points at target (world): the tool's point grip lies in the
        fingers (lift: that place in the hand's frame), its flat side (own y) turns to face (world)."""
        p = self.grip(side) @ Vector(lift); z = (Vector(target) - p).normalized(); y = Vector(face); y = (y - z * y.dot(z)).normalized(); R = Matrix((y.cross(z), y, z)).transposed()
        ob.parent, ob.parent_type, ob.parent_bone = self.rig, "BONE", "wrist." + side; bpy.context.view_layer.update(); ob.matrix_world = Matrix.Translation(p - R @ Vector(grip)) @ R.to_4x4()
        return ob

    def stand(self, x, y, heading, arms=(10, 10), elbows=(14, 14), sway=0.0):
        """A relaxed stand: arms down (degrees away from the body), elbows a little bent, weight on one leg."""
        self.put(x, y, 0.0, heading); d = math.degrees(math.atan2(abs(self.dir["upperarm01.L"].z), abs(self.dir["upperarm01.L"].x)))
        for (s, sg), a, e in zip((("L", 1), ("R", -1)), arms, elbows):
            self.turn("upperarm01." + s, y=sg * (90 - d - a), x=4); self.turn("lowerarm01." + s, x=e); self.fingers(s, 24)
            self.turn("upperleg01." + s, y=sg * (4 + sg * sway)); self.turn("foot." + s, y=-sg * (4 + sg * sway), z=sg * 8)
        return self

    # face
    def face(self, **k):
        for o in self.faces:
            for kb in o.data.shape_keys.key_blocks:
                if kb.name in self.base:
                    kb.value = k.get(kb.name, self.base[kb.name])
        return self.tingin()

    def look(self, target, head=.6, limit=55.0):
        """Eyes on target (world); the head and neck take their share of the turn."""
        bpy.context.view_layer.update(); T = Vector(target)
        for bone, share in (("neck02", .35), ("head", .65)):
            p = self.b[bone]; mw = self.rig.matrix_world.to_3x3(); e = (self.at("eye.L") + self.at("eye.R")) / 2
            fwd = (mw @ (self.b["head"].matrix.to_3x3() @ (self.rest["head"].inverted() @ Vector((0, -1, 0))))).normalized()
            q = fwd.rotation_difference((T - e).normalized()); ax, an = q.to_axis_angle(); an = max(-rad(limit), min(rad(limit), an)) * head * share
            R = Matrix.Rotation(an, 3, ax); m = mw.inverted() @ R @ mw @ p.matrix.to_3x3(); par = p.parent
            base = par.matrix.to_3x3() @ self.rest[par.name].inverted() @ self.rest[bone]
            p.rotation_quaternion = (base.inverted() @ m).to_quaternion(); bpy.context.view_layer.update()
        self.eyes(T); return self

    def eyes(self, target):
        """Turns both eyes to target; the lids follow up and down."""
        bpy.context.view_layer.update(); down = 0.0
        for s in "LR":
            p = self.b["eye." + s]; hd = self.rig.matrix_world.to_3x3() @ self.b["head"].matrix.to_3x3() @ self.rest["head"].inverted(); d = hd.inverted() @ (Vector(target) - self.at("eye." + s))
            yaw, pit = math.atan2(d.x, -d.y), math.asin(max(-1, min(1, d.z / d.length))); yaw, pit = max(-rad(32), min(rad(32), yaw)), max(-rad(28), min(rad(22), pit)); down = -math.degrees(pit); r = self.rest["eye." + s]
            p.rotation_quaternion = (r.inverted() @ Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(-pit, 3, "X") @ r).to_quaternion()
        self.down = down
        for o in self.faces:
            for s in ("Left", "Right"):
                for k, v in (("eyeLookDown" + s, max(0, (down - 8) / 24)), ("eyeLookUp" + s, max(0, (-down - 2) / 24))):
                    if k in o.data.shape_keys.key_blocks:
                        o.data.shape_keys.key_blocks[k].value = min(1, v)
        return self.tingin()

    def tingin(self):
        """Hands the pose of the eyes to the numbers that move the drawn ones (kilos.py does the same for every frame)."""
        o = self.body; k = {q.name: q.value for q in self.body.data.shape_keys.key_blocks}
        if o:
            r = self.rest["eye.L"]; f = (r @ self.b["eye.L"].rotation_quaternion.to_matrix() @ r.inverted()) @ Vector((0, -1, 0)); o["mx"], o["mz"] = math.degrees(math.atan2(f.x, -f.y)) / 34, math.degrees(math.asin(max(-1, min(1, f.z)))) / 24
            for e, s in (("Left", "L"), ("Right", "R")): o["pk" + s], o["sk" + s], o["lk" + s] = pikit(k["eyeBlink" + e], k["eyeLookDown" + e]), min(1.0, .8 * k["eyeSquint" + e] + .35 * k["cheekSquint" + e]), k["eyeWide" + e]
        return self


def pikit(shut, down=0.0):
    """How far a drawn lid is closed: a resting lid hangs a little, lower when the eyes look down."""
    q = .06 + .16 * down; return q + (1 - q) * shut
