"""check_joints.py: looks for limbs that jump, without rendering. It builds every shot, takes the paths of elbows, wrists, fingers, knees, feet
and head from the movement code, and lists frames where a joint moves or turns far more than in the frames around it.
Blender -b --factory-startup --python-exit-code 1 -P check_joints.py -- S01,S02 --base DIR"""
import os, sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eksena, kit
for m in ("bakuran_kuha", "kalye_kuha"): __import__(m)
A = sys.argv[sys.argv.index("--") + 1:]; base = A[A.index("--base") + 1]
J = [f"{b}.{s}" for b in ("lowerarm01", "wrist", "finger3-1", "lowerleg01", "foot") for s in "LR"] + ["head"]


def jumps(P, G, f):
    """(size, frame, cm in this frame, degrees in this frame) where one step stands out from its neighbours."""
    d = np.linalg.norm(np.diff(P, axis=0), axis=1) * 100; R = np.einsum("nji,njk->nik", G[:-1], G[1:]); a = np.degrees(np.arccos(np.clip((np.trace(R, axis1=1, axis2=2) - 1) / 2, -1, 1))); out = []
    for i in range(len(d)):
        n = [j for j in range(max(0, i - 3), min(len(d), i + 4)) if j != i]; md, ma = max(np.median(d[n]), .6), max(np.median(a[n]), 3)
        if d[i] > 5 and d[i] > 2.6 * md or a[i] > 24 and a[i] > 2.6 * ma: out.append((max(d[i] / md / 2.6 if d[i] > 5 else 0, a[i] / ma / 2.6 if a[i] > 24 else 0), int(f[i + 1]), round(float(d[i]), 1), round(float(a[i]))))
    return out


if __name__ == "__main__":
    t = np.linspace(0, 1, 40); P = np.stack([t, 0 * t, 0 * t], 1); I = np.broadcast_to(np.eye(3), (40, 3, 3)); assert not jumps(P, I, np.arange(40)); P[20:] += .3; assert [j[1] for j in jumps(P, I, np.arange(40))] == [20]      # self-check
    for name in A[0].split(","):
        b, fn = eksena.KUHA[name.upper()]; bpy.ops.wm.open_mainfile(filepath=f"{base}/{b}.blend", load_ui=False); kit.M.clear(); kit.M.update({m.name[3:]: m.name for m in bpy.data.materials if m.name.startswith("EW_")}); e = eksena.Eksena(name); fn(e); L = []
        for who, k in e.k.items():
            for j in J:
                if j not in k.par: continue
                G, P = k.gp(j); G, P = np.broadcast_to(G, (k.N, 3, 3)), np.broadcast_to(P, (k.N, 3)); inn = (k.f[1:] > e.f0) & (k.f[1:] <= e.f1)
                L += [(s, who, j, f, d, a) for s, f, d, a in jumps(P, G, k.f) if e.f0 < f <= e.f1]
        for who, k in e.k.items():                                                          # a heading that goes the long way round spins the whole body
            h = np.broadcast_to(np.asarray(k.hd, float), (k.N,)); d = np.abs(np.diff(h)); r = float(np.ptp(h))
            if r > 190 or d.max() > 16: L.append((9, who, "BODY-TURN", int(k.f[d.argmax() + 1]), round(r), round(float(d.max()))))
        for who, k in e.k.items():                                                          # a foot that slides or sinks while it carries
            for sd in "LR":
                T_ = np.broadcast_to(k.at("toe1-1." + sd), (k.N, 3)); H_ = np.broadcast_to(k.at("foot." + sd), (k.N, 3)); low = (T_[1:, 2] - k.H0["toe1-1." + sd][2] < .022) & (H_[1:, 2] - k.H0["foot." + sd][2] < .030); v = np.linalg.norm(np.diff(T_[:, :2], axis=0), axis=1) * 100 * low; inn = (k.f[1:] > e.f0) & (k.f[1:] <= e.f1); v = v * inn
                if (v > 1.3).sum() > 2: L.append((3, who, f"SLIDE.{sd}", int(k.f[v.argmax() + 1]), round(float(v.max()), 1), int((v > 1.3).sum())))
                z = np.minimum(T_[:, 2] - k.H0["toe1-1." + sd][2], H_[:, 2] - k.H0["foot." + sd][2])
                if z[1:][inn].min() < -.03: L.append((3, who, f"SINKS.{sd}", int(k.f[z.argmin()]), round(float(z.min() * 100), 1), 0))
        cam = getattr(e, "cam", None); cP, cM = (np.asarray(cam.P), np.asarray(cam.M)) if cam else (np.zeros((9, 3)), np.broadcast_to(np.eye(3), (9, 3, 3))); d = np.linalg.norm(np.diff(cP, axis=0), axis=1) * 100; n_ = len(d); a = np.degrees(np.arccos(np.clip((cM[:-1, :, 2] * cM[1:, :, 2]).sum(1), -1, 1)))
        for q, un, lim in ((d, "cm", 3.0), (a, "deg", 1.6)):                                 # the camera must not jerk
            for i in range(2, n_ - 2):
                md = np.median(q[[j for j in range(max(0, i - 3), min(n_, i + 4)) if j != i]])
                if q[i] > lim and q[i] > 2.4 * max(md, lim / 6): L.append((4, "CAMERA", un, e.f0 + i, round(float(q[i]), 1), round(float(md), 1)))
        L.sort(reverse=True); print("JOINTS", name, len(L), "|", "; ".join(f"{w} {j} {f} {d}cm {a}deg" for s, w, j, f, d, a in L[:7]), flush=True)
