"""render_shot.py: renders shots, one after the other, each on a freshly opened base file. Frames carry their number on the film's clock.
Blender -b --factory-startup --python-exit-code 1 -P render_shot.py -- S08,S09 --base DIR --out DIR [--pct 100] [--samples 16] [--step 1]
        [--from f --to f | --frames 1,20,40 | --at 0,.5,1 (parts of the shot)] [--redo]      frames go to DIR/S08/film_0859.png; finished frames are kept
        [--save DIR]                    renders nothing: writes each shot as a Blender file of its own, DIR/S08.blend, and prints its lenses"""
import argparse, os, sys, time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eksena, kit
for m in ("bakuran_kuha", "kalye_kuha"):
    if os.path.exists(f"{HERE}/{m}.py"): __import__(m)

a = argparse.ArgumentParser(); a.add_argument("shots"); a.add_argument("--base", required=True); a.add_argument("--out", required=True); a.add_argument("--pct", type=int, default=100); a.add_argument("--samples", type=int, default=0); a.add_argument("--step", type=int, default=1)
a.add_argument("--from", dest="a", type=int); a.add_argument("--to", dest="b", type=int); a.add_argument("--redo", action="store_true"); a.add_argument("--save"); a.add_argument("--frames"); a.add_argument("--at"); a.add_argument("--noblur", action="store_true"); a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])


def ready(p): return os.path.exists(p) and os.path.getsize(p) > 2000


for name in a.shots.split(","):
    base, f = eksena.KUHA[name.upper()]; t = time.time(); bpy.ops.wm.open_mainfile(filepath=f"{a.base}/{base}.blend", load_ui=False); sc = bpy.context.scene
    kit.M.clear(); kit.M.update({m.name[3:]: m.name for m in bpy.data.materials if m.name.startswith("EW_")}); e = eksena.Eksena(name); f(e)
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, a.pct; r.use_motion_blur, r.motion_blur_shutter = not a.noblur, .5; r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.compression = "PNG", "RGB", 40; sc.eevee.taa_render_samples = a.samples or e.samples
    if a.pct < 60 and sc.eevee.volumetric_tile_size == "4": sc.eevee.volumetric_tile_size = "2"
    out = f"{a.out}/{name}"; os.makedirs(out, exist_ok=True); lo, hi = a.a or e.f0, a.b or e.f1; todo = [int(x) for x in a.frames.split(",")] if a.frames else [round(e.f0 + float(x) * (e.f1 - e.f0)) for x in a.at.split(",")] if a.at else range(lo, hi + 1, a.step)
    todo = [n for n in todo if a.redo or not ready(f"{out}/film_{n:04d}.png")]; print("BUILT", name, round(time.time() - t, 1), "s", len(todo), "frames", flush=True)
    if a.save:
        os.makedirs(a.save, exist_ok=True); sc.frame_start, sc.frame_end = e.f0, e.f1; mm = []
        for n in range(e.f0, e.f1 + 1, 3): sc.frame_set(n); mm.append(round(sc.camera.data.lens))
        print("LENS", name, mm[0], mm[-1], min(mm), max(mm)); sc.frame_set(e.f0); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f"{a.save}/{name}.blend", copy=True, compress=True); continue
    t = time.time(); last = None
    for n in todo:
        if last is None or n != last + 1 and a.step == 1 and not (a.at or a.frames):           # a run's first frame has nothing to blur from: give it the frame before
            sc.frame_set(n - 1); r.filepath = f"{out}/unang_{n:04d}.png"; bpy.ops.render.render(write_still=True); os.remove(r.filepath)
        sc.frame_set(n); p = f"{out}/film_{n:04d}.png"; r.filepath = f"{out}/tmp_{n:04d}.png"; bpy.ops.render.render(write_still=True); os.replace(r.filepath, p); last = n
    print("RENDERED", name, len(todo), "frames", round(time.time() - t, 1), "s", flush=True)
