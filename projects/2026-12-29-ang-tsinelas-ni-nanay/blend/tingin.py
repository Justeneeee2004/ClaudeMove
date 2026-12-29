"""tingin.py: pictures of the new people before anything is filmed.
  Blender -b --factory-startup --python-exit-code 1 -P tingin.py -- mukha buboy OUT_DIR [percent] [only,these,faces]
  Blender -b --factory-startup --python-exit-code 1 -P tingin.py -- hanay OUT_DIR [percent]
"""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ilaw
import kit as X
import laruan
import look
from kilos import H, Kamera, Kilos, S, W  # noqa: F401

D = bpy.data
GRADE = dict(saturation=1.04, contrast=3.0, soft=1.8, grain=0.0, bloom=.12, vignette=.10, lift=(1, 1, 1), gain=(1.01, 1.0, .985))
MUKHA = {                                                                       # name: (expression, where the eyes look (right, up) in metres at 1 m, tilt of the head)
    "payapa": (dict(smile=.25), (0, 0), 0),
    "pilyo": (dict(mouthSmileLeft=.95, mouthSmileRight=.35, browOuterUpLeft=.9, browInnerUp=.1, browDownRight=.55, squint=.35, cheeks=.2), (.32, .02), 7),
    "tawa": (dict(smile=1, jaw=.62, squint=1.0, cheeks=.9, brow=.55, inner=.2, upper=.35), (0, .05), -6),
    "gulat": (dict(wide=1, brow=1, inner=.9, jaw=.62, funnel=.45, iris=-.38), (0, 0), 0),
    "takot": (dict(wide=1, inner=1, stretch=1.0, lower=.75, upper=.55, iris=-.45), (-.25, .10), -4),
    "galit": (dict(knit=1, sneer=.7, jaw=.42, lower=.5, upper=.6, stretch=.35, frown=.35, squint=.15), (0, 0), 0),
    "lungkot": (dict(inner=1, frown=.85, mouthShrugLower=.8, lids=.18, luha=.55), (0, -.10), 5),
    "iyak": (dict(inner=1, frown=.85, jaw=.40, stretch=.45, squint=.55, cheeks=.6, luha=1, patakLeft=.72, patakRight=.45, pula=.35), (0, 0), -5),
    "antok": (dict(lids=.55, brow=.55, jaw=.10, funnel=.35), (.1, -.12), 9),
    "nguso": (dict(knit=.55, pucker=.75, mouthShrugLower=.6, mouthLeft=.5), (-.35, .0), 4),
    "ngiti": (dict(smile=.95, squint=.55, cheeks=.6, brow=.25, inner=.3), (0, 0), 6),
    "luha": (dict(smile=.80, inner=.95, squint=.45, cheeks=.4, luha=1, patakLeft=.55), (0, .03), 6),
    "kaba": (dict(inner=.95, wide=.55, press=.8, mouthStretchLeft=.5, frown=.2, iris=-.15), (.38, .05), -3),
    "sigaw": (dict(jaw=1, wide=.8, inner=.95, upper=.7, lower=.3, stretch=.15, iris=-.25), (0, 0), 0),
}


def entablado(sc, res, samples=32, pct=50):
    """A quiet stage: warm ground that rises into the background, sky light, a sun, a lamp from behind."""
    sc.render.fps = 30; ilaw.engine(sc, *res, samples); sc.render.resolution_percentage = pct
    look.quality(sc); e = sc.eevee; e.use_shadows = True; e.shadow_pool_size = "1024"; e.shadow_ray_count, e.shadow_step_count = 2, 8
    sc.render.use_motion_blur = False
    c = sc.collection
    X.shader("sahig", "#D9C6A5", lambda g: g.out(g.mix(g.noise(g.coord(), 1.6, 4.0) * .5, "#CDB48E", "#E2D2B4"), .85, g.bump(g.noise(g.coord(), 26.0, 5.0), .25, .01), spec=.2))
    q = np.concatenate([np.linspace(-6, 2.2, 6), 2.2 + 2.4 * np.sin(np.linspace(.1, math.pi / 2, 12)), [4.6] * 2]); z = np.concatenate([np.zeros(6), 2.4 - 2.4 * np.cos(np.linspace(.1, math.pi / 2, 12)), [3.5, 8]])
    P_ = np.stack([np.stack([np.full(len(q), x), q, z], 1) for x in np.linspace(-9, 9, 6)]); g = X.Geo(1); g.add(X.s_grid(P_), "sahig"); g.done("Sahig", c, sharp=None)
    w = D.worlds.new("Langit"); sc.world = w; g = X.G(w.node_tree)
    for n in list(w.node_tree.nodes): w.node_tree.nodes.remove(n)
    z = g.coord("Generated").xyz[2]; b = g.node("ShaderNodeBackground"); g.put(b.inputs[0], g.mix(g.step(z, -.1, .7), "#E9DCC8", "#9FC3EA")); b.inputs[1].default_value = .85; o = g.node("ShaderNodeOutputWorld"); w.node_tree.links.new(b.outputs[0], o.inputs[0])
    s = D.lights.new("Araw", "SUN"); s.energy, s.color, s.angle = 3.4, (1, .90, .76), math.radians(3.0); so = D.objects.new("Araw", s); c.objects.link(so); so.rotation_euler = Vector((-.62, -.95, .95)).to_track_quat("Z", "Y").to_euler()
    ilaw.lamp(sc, "Likod", "AREA", (2.2, 2.6, 2.6), (0, 0, 1.0), 110, (1, .82, .60), 1.4, 1.4)
    ilaw.lamp(sc, "Mata", "AREA", (.6, -3.2, 1.6), (0, 0, 1.0), 14, (.95, .97, 1), 1.6, 1.2)
    look.grade(sc, **GRADE)
    return so


def render(sc, f, path):
    sc.frame_set(f); sc.render.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); print("RENDERED", path, round(time.time() - t, 1), "s", flush=True)


def mukha(who, out, pct, only=None):
    sc = bpy.context.scene; entablado(sc, (1080, 1080), pct=pct); laruan.bring(who); names = only or list(MUKHA)
    k = Kilos(who, 1, 30 * len(names)); k.stand(0, 0, 0, sway=.3); eye = float(k.H0["head"][2] + (k.E0["head"][2] - k.H0["head"][2]) * .5)
    at = [(i + .5, n) for i, n in enumerate(names)]
    k.look([(i, W(MUKHA[n][1][0], -1.4, eye + MUKHA[n][1][1])) for i, n in enumerate(names)], tilt=np.interp(k.t, [a for a, _ in at], [MUKHA[n][2] for _, n in at]), alive=.4, head=.35)
    k.face([(t - .1, MUKHA[n][0]) for t, n in at], d=.25, uneven=.03); k.blink(rate=999); k.bake()
    top = float(k.E0["head"][2]); R = k.rig["ulo"][3]; Kamera(1, 30 * len(names), hand=0).go((.42, -2.6, eye + .10), (0, 0, eye + R * .10), 36 * .36 / (R * 1.55) * 2.75, focus=(0, -R, eye), fstop=5.6)
    for t, n in at: render(sc, int(t * 30) + 1, f"{out}/{who}_{n}.png")
    del top


def hanay(out, pct, who=("nene", "buboy", "nanay", "nanay_tanda", "buboy_laki", "totoy")):
    sc = bpy.context.scene; entablado(sc, (1920, 1280), pct=pct); x = -1.75
    for i, n in enumerate(who):
        laruan.bring(n); k = Kilos(n, 1, 30); k.stand(x + .72 * i, 0, 0, sway=.4, weight=.4 * (-1) ** i); k.look([(0, W(0, -5, 1.2))], alive=.5); k.face([(0, dict(smile=.55, squint=.2))]); k.blink(rate=99); k.bake()
    Kamera(1, 30, hand=0).go((0, -7.2, 1.25), (.05, 0, .82), 78, focus=(0, -.2, 1), fstop=8); render(sc, 12, f"{out}/hanay.png")


def galaw(out, pct):
    """Action: somebody runs, somebody has just thrown, two hug, a slipper from near."""
    import gamit
    sc = bpy.context.scene; so = entablado(sc, (1080, 1080), pct=pct); c = sc.collection
    laruan.bring("buboy"); k = Kilos("buboy", 1, 60); k.takbo([(0, 3.0), (0, -3.0)], 0, 2.0); k.look([(0, W(.3, -9, .9))], head=.8, alive=.4); k.face([(0, dict(MUKHA["takot"][0]))]); k.blink(rate=99); k.bake()
    cam = Kamera(1, 60, hand=0); print("PALM", k.at("wrist.L")[20], flush=True)
    for i, f in enumerate((8, 12, 16, 20)):
        y = 3.0 - 6.0 * (f - 1) / 60; cam.go((1.5, y - 2.3, .75), (0, y, .55), 45, focus=(0, y, .6), fstop=8); render(sc, f, f"{out}/takbo_{i}.png")
    for o in list(D.collections["Tao_buboy"].objects): o.hide_render = True
    laruan.bring("nanay"); n = Kilos("nanay", 1, 60); n.stand(0, 0, 20, sway=0, wide=.16)
    n.shift([(0, 0, 0, 0), (.6, .10, -.16, -.10, .3)]); n.lean([(0, 0, 0, 0), (.6, 26, -6, 34, .3)]); n._plant()
    n.look([(0, W(.4, -6, .9))], head=.8, alive=.2); n.hand("R", [(0, None), (.6, S(-.16, .40, .02), dict(hand=(-.2, .8, -.5), palm=(-.3, -.3, -.9), elbow=(.6, .1, .3), f="open", d=.3))], life=0)
    n.hand("L", [(0, None), (.6, S(.22, -.26, .02), dict(hand=(.3, -.6, .3), palm=(0, 0, -1), elbow=(.5, -.6, .2), f="open", d=.3))], life=0); n.face([(0, MUKHA["galit"][0])]); n.blink(rate=99); n.bake()
    cam.go((1.3, -3.6, .75), (0, -.1, .82), 42, focus=(0, -.3, 1), fstop=8); render(sc, 40, f"{out}/bato.png")
    for o in list(D.collections["Tao_nanay"].objects): o.hide_render = True
    for i, (kl, lm) in enumerate(((True, 0), (False, 1))): o = gamit.tsinelas(f"Tsinelas_{i}", c, kl, 1.0, luma=lm); o.location = (-.08 + .17 * i, 0, 0); o.rotation_euler = (0, 0, .25 - .5 * i)
    cam.go((.22, -.62, .42), (0, 0, .01), 50, focus=(0, 0, .02), fstop=11); render(sc, 41, f"{out}/tsinelas.png")
    del so


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_homefile(use_empty=True)
    if a[0] == "mukha": mukha(a[1], a[2], int(a[3]) if len(a) > 3 else 50, a[4].split(",") if len(a) > 4 else None)
    elif a[0] == "galaw": galaw(a[1], int(a[2]) if len(a) > 2 else 50)
    else: hanay(a[1], int(a[2]) if len(a) > 2 else 50)
    if os.environ.get("BLEND"): bpy.ops.wm.save_as_mainfile(filepath=os.environ["BLEND"])
