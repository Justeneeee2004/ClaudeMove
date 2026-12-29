"""saligan.py: builds the base files the shots open: the yard and the street with everybody who plays there.
  Blender -b --factory-startup --python-exit-code 1 -P saligan.py -- OUT_DIR bakuran|kalye"""
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ilaw
import laruan

out, uri = sys.argv[sys.argv.index("--") + 1:][:2]; t = time.time(); bpy.ops.wm.read_homefile(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30; ilaw.engine(sc, 1080, 1920, 16)
if uri == "bakuran":
    import bakuran
    bakuran.materials(); bakuran.build(sc.collection, sc); tao = [("buboy", None, {}), ("nanay", None, {}), ("totoy", None, {}), ("nene", None, {}), ("buboy_laki", None, {}), ("nanay_tanda", None, {})]
else:
    import kalye
    kalye.materials(); kalye.build(sc.collection, sc); tao = kalye.TAO
for n, kopya, bago in tao: laruan.bring(n, sc, kopya, **bago)
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{uri}.blend", compress=True); print("BASE", uri, round(time.time() - t, 1), "s", flush=True)
