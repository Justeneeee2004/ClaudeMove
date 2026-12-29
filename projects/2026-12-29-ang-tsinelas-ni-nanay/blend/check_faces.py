"""check_faces.py: finds faces that something covers or that the edge of the picture cuts, without rendering. Big cartoon heads hide each other
easily. It builds every shot, looks at five moments, and sends a ray from the camera to eyes, brows and mouth of everybody in the shot.
Blender -b --factory-startup --python-exit-code 1 -P check_faces.py -- S01,S02 --base DIR [--per 5] [--saan]
--saan also prints where every head stands in the picture: x and y from -100 to 100, half its width."""
import collections, os, sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eksena, kit
for m in ("bakuran_kuha", "kalye_kuha"): __import__(m)
A = sys.argv[sys.argv.index("--") + 1:]; base = A[A.index("--base") + 1]; per = int(A[A.index("--per") + 1]) if "--per" in A else 5
AIR = ("Ulop", "Usok", "Alikabok", "Alitaptap", "Gamugamo", "Ulap", "Gupit", "Hamog", "Silahis")        # a ray goes through these


def cover(sc, dg, cam, p, own):
    """What stands between the camera and point p of somebody's face, or None."""
    o = cam.matrix_world.translation.copy(); d = p - o; L = d.length - .045; d.normalize(); gone = 0.0
    for _ in range(12):
        ok, q, _, _, ob, _ = sc.ray_cast(dg, o, d, distance=L - gone)
        if not ok: return None
        if not (ob.name.startswith(own + ".") or ob.name.startswith(AIR) or ob.hide_render or not ob.visible_camera): return ob.name.split(".")[0]
        s = (q - o).length + .002; o = o + d * s; gone += s
        if gone >= L: return None
    return None


for name in A[0].split(","):
    b, fn = eksena.KUHA[name]; bpy.ops.wm.open_mainfile(filepath=f"{base}/{b}.blend", load_ui=False); kit.M.clear(); kit.M.update({m.name[3:]: m.name for m in bpy.data.materials if m.name.startswith("EW_")}); e = eksena.Eksena(name); fn(e)
    sc = bpy.context.scene; out = collections.defaultdict(list); sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    for i in range(per):
        f = round(e.f0 + (e.f1 - e.f0) * (i + .5) / per); sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cam = sc.camera
        for o in [o for o in sc.objects if o.name.endswith(".body") and not o.hide_render]:
            who, rig = o.name[:-5], o.parent; pb = rig.pose.bones["head"]; m = rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted(); c = cam.matrix_world.translation; h = rig.matrix_world @ pb.head; front = -(m.to_3x3().col[1]); turned = np.degrees(front.angle(c - h))
            ev = o.evaluated_get(dg).data; n = len(ev.vertices); P = [o.matrix_world @ ev.vertices[j].co for j in range(0, n, max(1, n // 22))] + [rig.matrix_world @ rig.pose.bones["eye." + s].head for s in "LR"] * 4
            S = np.array([world_to_camera_view(sc, cam, p) for p in P]); inn = (S[:, 0] > .01) & (S[:, 0] < .99) & (S[:, 1] > .01) & (S[:, 1] < .99) & (S[:, 2] > 0)
            if "--saan" in A: q = world_to_camera_view(sc, cam, h + (rig.matrix_world.to_3x3() @ pb.matrix.to_3x3()).col[1].normalized() * .12); print(f"SAAN {name} {f} {who:9s} x {q.x * 200 - 100:5.0f} y {q.y * 200 - 100:5.0f} half {.150 * cam.data.lens / 36 * 1920 / 540 * 100 / max((c - h).length, .05):4.0f}  turned {turned:3.0f}")
            if turned > 80 or inn.mean() < .08: continue                                     # we see his back, or he is not in the picture
            by = collections.Counter(cover(sc, dg, cam, p, who) for p, k in zip(P, inn) if k); hid = 1 - by.pop(None, 0) / max(inn.sum(), 1); size = .27 * cam.data.lens / 36 * 1920 / max((c - h).length, .05)
            if (hid > .30 or inn.mean() < .7) and size > 60: out[who].append(f"{f}:{'hidden %d%% by %s' % (hid * 100, by.most_common(1)[0][0]) if hid > .3 else ''}{' cut %d%%' % ((1 - inn.mean()) * 100) if inn.mean() < .7 else ''}")
    print("FACES", name, "|", " | ".join(f"{w} {', '.join(q)}" for w, q in out.items()) or "all free", flush=True)
