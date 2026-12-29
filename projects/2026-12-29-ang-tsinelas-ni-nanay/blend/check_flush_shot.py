"""Runs check_flush.py on clips that are built at render time: builds each clip as render_shot.py does, gives it a marker and looks at a few of its frames.

  Blender -b --factory-startup -P check_flush_shot.py -- S26,S27 --base DIR --out DIR [--per 4] [--sheets]        (OUT/S26.json, and the pairs on the screen)
"""
import os, sys
import bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eksena, kit
for m in ("bakuran_kuha", "kalye_kuha"): __import__(m)
arg = sys.argv[sys.argv.index("--") + 1:]; opt = lambda k, d=None: arg[arg.index(k) + 1] if k in arg else d
os.makedirs(opt("--out"), exist_ok=True); code = compile(open(f"{HERE}/check_flush.py", encoding="utf-8").read(), "check_flush.py", "exec")
for name in arg[0].split(","):
    base, f = eksena.KUHA[name]; bpy.ops.wm.open_mainfile(filepath=f"{opt('--base')}/{base}.blend", load_ui=False); sc = bpy.context.scene
    kit.M.clear(); kit.M.update({m.name[3:]: m.name for m in bpy.data.materials if m.name.startswith("EW_")}); e = eksena.Eksena(name); f(e)
    sc.timeline_markers.clear(); k = sc.timeline_markers.new(name, frame=e.f0); k.camera = sc.camera; sc.frame_end = e.f1
    sys.argv = ["x", "--", sc.name, f"{opt('--out')}/{name}.json", opt("--per", "4")] + (["--sheets"] if "--sheets" in arg else [])
    exec(code, {"__name__": "__main__", "__file__": f"{HERE}/check_flush.py"})
