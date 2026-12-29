"""pabalat.py: the picture for the cover. The frozen moment of shot 1, seen a little higher, so that the title has the sky to itself and the slipper stays free.
Blender -b --factory-startup --python-exit-code 1 -P pabalat.py -- --base DIR --out FILE_%04d.png [--frames 45] [--taas .16] [--pct 100] [--samples 96]"""
import argparse, os, sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eksena, kit
import bakuran_kuha  # noqa: F401

a = argparse.ArgumentParser(); a.add_argument("--base", required=True); a.add_argument("--out", required=True); a.add_argument("--frames", default="45"); a.add_argument("--taas", type=float, default=.16); a.add_argument("--pct", type=int, default=100); a.add_argument("--samples", type=int, default=96); a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
base, f = eksena.KUHA["S01"]; bpy.ops.wm.open_mainfile(filepath=f"{a.base}/{base}.blend", load_ui=False); sc = bpy.context.scene
kit.M.clear(); kit.M.update({m.name[3:]: m.name for m in bpy.data.materials if m.name.startswith("EW_")}); f(eksena.Eksena("S01"))
r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, a.pct; r.use_motion_blur = False; r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"; sc.eevee.taa_render_samples = a.samples
sc.camera.data.shift_y += a.taas                                               # the whole picture moves down by this part of its height
for n in (int(x) for x in a.frames.split(",")): sc.frame_set(n); r.filepath = a.out % n; bpy.ops.render.render(write_still=True); print("PABALAT", r.filepath, flush=True)
