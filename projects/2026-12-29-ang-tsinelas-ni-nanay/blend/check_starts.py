"""Shots that begin with a jerk. First frames of every shot: is the picture's movement strongest right at the cut and gone a few frames later (a pose that still settles)?"""
import os, re, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
D = sys.argv[1]                     # the folder with one folder of frames per shot: check_starts.py renders/drafts/<id>/frames; look at every ratio above 1
def one(shot):
    fs = sorted(f for f in os.listdir(f"{D}/{shot}") if re.fullmatch(r"film_\d{4}\.png", f)); fs = fs[:13]
    im = [np.asarray(Image.open(f"{D}/{shot}/{f}").convert("RGB").resize((270, 480), Image.BOX), dtype=float) for f in fs]
    st = [np.abs(b - a).mean(2) for a, b in zip(im, im[1:])]
    # strongest 3 percent of the picture, so that a head that jerks in a quiet picture shows
    v = [float(np.sort(x.ravel())[-3888:].mean()) for x in st]
    return shot, fs[0][5:9], v
if __name__ == "__main__":
    shots = sorted(x for x in os.listdir(D) if os.path.isdir(f"{D}/{x}"))
    with ProcessPoolExecutor(8) as ex: r = list(ex.map(one, shots))
    r.sort(key=lambda q: -(np.mean(q[2][:3]) / (np.mean(q[2][7:12]) + 4)))
    for shot, f, v in r: print(f"{shot:5s} {f}  ratio {np.mean(v[:3]) / (np.mean(v[7:12]) + 4):5.2f}   " + " ".join(f"{x:5.0f}" for x in v))
