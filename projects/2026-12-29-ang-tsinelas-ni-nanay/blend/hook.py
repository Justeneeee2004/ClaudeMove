"""hook.py: the first picture of the film as a still (and later a short silent test).
  Blender -b --factory-startup --python-exit-code 1 -P hook.py -- OUT.png [percent] [samples] [bakuran: only the yard | galaw 1,40,80 or 1-105: the moving test]"""
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bakuran
import ilaw
import look
from gamit import alikabok
from kilos import Kamera

D = bpy.data
HEAPS = ((78, 2300, 560, 1.0), (104, 2900, 760, 1.0), (58, 2700, 520, .97), (128, 2500, 520, .97), (90, 3700, 760, .95))
GRADE = dict(saturation=1.06, contrast=3.0, soft=1.8, grain=0.0, bloom=.12, vignette=.12, lift=(1, 1, 1), gain=(1.01, 1.0, .985))


def itayo(res=(1080, 1920), pct=50, samples=32):
    bpy.ops.wm.read_homefile(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30; ilaw.engine(sc, *res, samples); sc.render.resolution_percentage = pct; bakuran.materials(); B = bakuran.build(sc.collection, sc); so, u = bakuran.langit(sc, heaps=HEAPS); look.quality(sc); e = sc.eevee
    e.use_volumetric_shadows = False; e.volumetric_tile_size = "4" if pct > 60 else "2"; e.volumetric_samples = 96; e.shadow_pool_size, e.shadow_ray_count, e.shadow_step_count = "1024", 2, 6; look.grade(sc, **GRADE); return sc, B


def tagpo(sc):
    """Buboy runs at the lens, the slipper has just missed his ear, Nanay is still bent from the throw."""
    import gamit, laruan
    from kilos import Kilos, S, W
    from tingin import MUKHA
    c = sc.collection; f = 14
    laruan.bring("buboy"); k = Kilos("buboy", 1, 30); k.takbo([(.62, -3.2), (.30, -5.9)], 0, .9, taas=1.1); k.look([(0, W(-.25, -6.55, 1.12))], head=.30, tilt=-9, alive=.2)
    k.hand("R", [(0, S(.20, .16, .22), dict(hand=(.25, .2, 1), palm=(-.2, .9, 0), elbow=(.8, .1, -.4), f="open"))], life=0); k.hand("L", [(0, S(.22, .12, .13), dict(hand=(.35, .25, 1), palm=(-.2, .9, 0), elbow=(.8, .1, -.5), f="open"))], life=0)
    k.face([(0, dict(jaw=.62, wide=1, inner=1, stretch=.75, upper=.8, lower=.6, iris=-.30))]); k.blink(rate=99); k.bake()
    laruan.bring("nanay"); n = Kilos("nanay", 1, 30); x, y, hd = -.60, -2.15, 12; n.stand(x, y, hd, sway=0, wide=.10); n.shift([(0, .02, -.22, -.075)], d=.01); n.lean([(0, 27, -8, 40)], d=.01); n._plant()
    q = math.radians(hd); fw, sd = np.array([math.sin(q), -math.cos(q), 0]), np.array([math.cos(q), math.sin(q), 0]); an = n.H0["foot.L"][2]; P = np.array([x, y, 0]); t2 = gamit.tsinelas("Tsinelas_2", D.collections["Tao_nanay"], True, suot=D.objects["nanay"]); n.foot("L", P + fw * .34 + sd * .10 + [0, 0, an + t2["kapal"]], fw + sd * .1, 0); n.foot("R", P - fw * .42 - sd * .06 + [0, 0, an + .20], fw * .9 - sd * .2 + [0, 0, -.5], -62)
    n.look([(0, W(.45, -6.0, .95))], head=.9, alive=.1); n.hand("R", [(0, S(.10, .40, .16), dict(hand=(.05, .8, .55), palm=(-.2, .5, -.8), elbow=(.8, .1, -.1), f="open"))], life=0); n.hand("L", [(0, S(.26, -.24, .04), dict(hand=(.5, -.7, .3), palm=(0, 0, -1), elbow=(.5, -.6, .2), f="open"))], life=0)
    n.face([(0, dict(MUKHA["galit"][0], jaw=.80, wide=.45))]); n.blink(rate=99); n.bake()
    t = gamit.tsinelas("Tsinelas", c, False, 1.12); t.location = (-.085, -6.13, .965); t.rotation_euler = (math.radians(50), math.radians(-20), math.radians(38))
    alikabok(c, [(.52, -4.42, .12, .34), (.40, -4.20, .30, .36), (.62, -3.95, .50, .40), (.46, -3.55, .72, .42)])
    return f


def bakas(ob, f, P=None, R=None, K=None, A=None):
    """Writes a track into ob for the frames f: places (N, 3), turns (N, 3, 3), sizes (N,), how solid it is (N,)."""
    from kilos import quat
    ob.rotation_mode = "QUATERNION"; act = D.actions.new(ob.name + "_bakas"); (ob.animation_data or ob.animation_data_create()).action = act
    T = [("location", i, P[:, i]) for i in range(3)] if P is not None else []
    if R is not None: q = quat(R); T += [("rotation_quaternion", i, q[:, i]) for i in range(4)]
    if K is not None: T += [("scale", i, K) for i in range(3)]
    if A is not None: T += [("color", 3, A)]
    for path, i, v in T:
        fc = act.fcurve_ensure_for_datablock(ob, path, index=i); fc.keyframe_points.clear(); fc.keyframe_points.add(len(f)); co = np.empty(2 * len(f)); co[0::2], co[1::2] = f, v; fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", np.ones(len(f), int)); fc.update()


HABA = 105                                                                      # frames of the moving test


def pagkilos(sc):
    """The opening shot as it moves: time almost stands still, the slipper turns in the air past his ear while the camera slides, then everything lets go."""
    import gamit, laruan
    from kilos import Kilos, S, W, mj, rotm, spring
    from tingin import MUKHA
    c = sc.collection; cam = Kamera(1, HABA, hand=.5, near=.02, far=6000); f = cam.f; u = cam.t; rate = .018 + .982 * mj((u - 2.45) / .16); tau = .433 + np.concatenate([[0], np.cumsum((rate[1:] + rate[:-1]) / 2 / 30)]); k_ = lambda x: float(np.interp(x, u, tau))  # noqa: E731
    laruan.bring("buboy"); k = Kilos("buboy", 1, HABA); k.t = tau; k.takbo([(.62, -3.2), (.30, -5.9), (.62, -11)], 0, 2.62, taas=1.1); k.t = u
    k.look([(0, W(-.10, -6.3, 1.15)), (1.25, W(.0, -7.0, .75)), (2.5, W(1.2, -10, .9))], head=.30, tilt=-9, alive=.35); k.hand("R", [(0, S(.20, .16, .22), dict(hand=(.25, .2, 1), palm=(-.2, .9, 0), elbow=(.8, .1, -.4), f="open"))], life=.6); k.hand("L", [(0, S(.22, .12, .13), dict(hand=(.35, .25, 1), palm=(-.2, .9, 0), elbow=(.8, .1, -.5), f="open"))], life=.6)
    k.face([(0, dict(jaw=.55, wide=1, inner=1, stretch=.75, upper=.8, lower=.6, iris=-.30)), (1.35, dict(jaw=.30, wide=1, inner=1, stretch=1, upper=.6, lower=.75, iris=-.42), .5), (2.6, dict(jaw=1, wide=.9, inner=.9, upper=.8, lower=.4, stretch=.2, iris=-.25), .25)]); k.blink(rate=99, quiet=((0, 9),)); k.bake()
    laruan.bring("nanay"); n = Kilos("nanay", 1, HABA); x, y, hd = -.60, -2.15, 12; g = k_(2.45); n.t = tau; n.stand(x, y, hd, sway=0, wide=.10); n.shift([(0, .02, -.22, -.075), (g + .45, 0, 0, 0, .4)], d=.01, hz=5); n.lean([(0, 27, -8, 40), (g + .5, -4, 0, 0, .45)], d=.01); n._plant()
    q = math.radians(hd); fw, sd = np.array([math.sin(q), -math.cos(q), 0]), np.array([math.cos(q), math.sin(q), 0]); an = n.H0["foot.L"][2]; P = np.array([x, y, 0]); w = mj((tau - g - .02) / .30)[:, None]; w2 = mj((tau - g - .10) / .34)[:, None]
    t2 = gamit.tsinelas("Tsinelas_2", D.collections["Tao_nanay"], True, suot=D.objects["nanay"]); n.foot("L", P + (fw * .34) * (1 - w2) + sd * .10 + np.array([0, 0, .03]) * (4 * w2 * (1 - w2)) + [0, 0, an + t2["kapal"]], fw + sd * .1, 0); n.foot("R", P - fw * .42 * (1 - w) - sd * (.06 + .04 * w) + [0, 0, an] + np.array([0, 0, .20]) * (1 - w), (fw * .9 - sd * .2 + [0, 0, -.5]) * (1 - w) + (fw - sd * .1) * w, -62 * (1 - w[:, 0]))
    n.t = u; n.look([(0, W(.45, -6.0, .95))], head=.9, alive=.3); H_ = dict(hand=(-.75, .35, -.55), palm=(-.6, -.2, .5), elbow=(.9, -.2, 0), f="fist", d=.42)
    n.hand("R", [(0, S(.10, .40, .16), dict(hand=(.05, .8, .55), palm=(-.2, .5, -.8), elbow=(.8, .1, -.1), f="open")), (3.15, S(.10, .10, -.40), H_)], life=.5); n.hand("L", [(0, S(.26, -.24, .04), dict(hand=(.5, -.7, .3), palm=(0, 0, -1), elbow=(.5, -.6, .2), f="open")), (3.2, S(.10, .10, -.40), H_)], life=.5)
    n.face([(0, dict(MUKHA["galit"][0], jaw=.80, wide=.45)), (3.05, dict(knit=.9, frown=.8, squint=.35, press=.5, sneer=.3), .35)]); n.blink(rate=99, quiet=((0, 9),)); n.bake()
    t = gamit.tsinelas("Tsinelas", c, False, 1.12); h = tau - .433; R0 = rotm((0, 0, 1), 38.0) @ rotm((0, 1, 0), -20.0) @ rotm((1, 0, 0), 50.0); bakas(t, f, np.array([-.085, -6.02, .965]) + h[:, None] * [-.6, -6.2, .9] + (h ** 2)[:, None] * [0, 0, -4.9], np.broadcast_to(R0, (len(f), 3, 3)) @ rotm((.12, .1, 1), 1050 * h))
    for i, (px, py, b0, s_) in enumerate(((.62, -3.45, .08, .42), (.44, -3.98, .24, .40), (.52, -4.42, .40, .34), (.30, -5.0, .56, .40), (.42, -5.65, .74, .40), (.30, -6.2, .92, .40), (-.56, -2.2, g + .30, .40))):
        a = np.clip((tau - b0) / .75, 0, 1); ob = alikabok(c, [(0, 0, .35, s_)], seed=i + 3); bakas(ob, f, np.broadcast_to([px, py, 0], (len(f), 3)) + a[:, None] * [0, .15, .06], K=.12 + 1.35 * a ** .6, A=np.where(tau < b0, 0, np.minimum(a * 12, 1) * (1 - a) ** 1.1))
    cam.go([(0, (.03, -6.74, .60)), (2.6, (-.20, -6.96, .74), 2.6), (3.45, (-.24, -6.98, .80), .8)], [(0, (.10, -3.2, 1.10)), (2.6, (-.08, -3.2, 1.13), 2.6), (3.45, (-.30, -3.2, 1.10), .8)], 27, focus=[(0, (.42, -4.6, .95)), (2.75, (-.5, -2.4, 1.0), .5)], fstop=8)
    return cam


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; t = time.time(); sc, B = itayo(pct=int(a[1]) if len(a) > 1 else 50, samples=int(a[2]) if len(a) > 2 else 32); print("BUILT", round(time.time() - t, 1), "s", flush=True); sc.render.use_motion_blur = False

    def kuha(i, f):
        sc.frame_set(f); sc.render.filepath = a[0].replace(".png", f"_{i}.png"); t = time.time(); bpy.ops.render.render(write_still=True); print("RENDERED", i, round(time.time() - t, 1), "s", flush=True)
    if len(a) > 3 and a[3] == "bakuran":
        for i, (p, q, lens) in enumerate((((.2, -7.2, 1.15), (-.2, 2.0, 1.55), 30), ((5.2, -3.6, 1.5), (-2.0, 4.0, 1.5), 32), ((-3.6, -3.0, 1.3), (4.0, 5.0, 1.7), 32))): Kamera(1, 30, name=f"K{i}", hand=0, far=6000).go(p, q, lens); kuha(i, 3)
    elif len(a) > 3 and a[3].startswith("galaw"):                               # galaw: frames 1,20,... | galaw:1-105 all of them, with motion blur, as OUT_0001.png
        pagkilos(sc); w = a[4]
        if "-" in w:
            b0, b1 = map(int, w.split("-")); sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .5
            for x in range(b0, b1 + 1): kuha(f"{x:04d}", x)
        else:
            for x in w.split(","): kuha(f"{int(x):04d}", int(x))
    else:
        f = tagpo(sc); cam = Kamera(1, 30, hand=0, near=.02, far=6000); cam.go((-.08, -6.78, .66), (.10, -3.2, 1.12), 27, focus=(.42, -4.75, .95), fstop=8); kuha("tagpo", f)
    if os.environ.get("BLEND"): bpy.ops.wm.save_as_mainfile(filepath=os.environ["BLEND"])
