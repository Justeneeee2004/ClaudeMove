"""compare_frames.py MAC.png PC.png: how far the PC's render of a frame is from the Mac's (levels 0 to 255).
  uv run --with numpy --with pillow python compare_frames.py reference/scene3_mac/film_0300.png pc/film_0300.png
Rough reading: a mean under 2 with the same mean colour is the same picture; a mean over 6 or a colour shift
means the PC draws something differently (light, shadow, colour): look at both pictures side by side.
"""
import sys

import numpy as np
from PIL import Image

a = Image.open(sys.argv[1]).convert("RGB")
b = Image.open(sys.argv[2]).convert("RGB")
if b.size != a.size:
    b = b.resize(a.size, Image.LANCZOS)
a = np.asarray(a, dtype=np.float32)
b = np.asarray(b, dtype=np.float32)
d = np.abs(a - b)
print(f"size {a.shape[1]}x{a.shape[0]}: mean difference {d.mean():.2f}, 99th percentile {np.percentile(d, 99):.1f}, "
      f"max {d.max():.0f}; mean colour Mac {a.reshape(-1, 3).mean(0).round(1).tolist()}, "
      f"PC {b.reshape(-1, 3).mean(0).round(1).tolist()}")
