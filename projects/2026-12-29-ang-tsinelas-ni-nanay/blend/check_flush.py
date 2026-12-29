"""Finds faces that lie in one plane and overlap where a shot's camera can see them: they flicker in a render, because the
picture shows now one and now the other. Only pairs with different materials count, both turned to the camera.

  Blender -b FILE.blend -P check_flush.py -- Scene out.json [frames per shot, 3 when left out] [--sheets]

Each shot is a timeline marker with a camera. The list gives the two parts, the area in full-size pixels, the gap between them, the
frame and the place in the picture. It also prints the nearest surface to the camera per shot, for choosing the camera's near clip:
the larger that is, the better far layers keep apart. About half a minute a scene.
"""
import bpy, json, math, sys, time
import numpy as np
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:]
world, out = args[:2]
per = int(args[2]) if len(args) > 2 else 3
sc = bpy.data.scenes[world]
bpy.context.window.scene = sc
W, H = 1080, 1920
t0 = time.time()
marks = sorted((m.frame, m.name, m.camera) for m in sc.timeline_markers)
# --sheets also counts see-through surfaces and faces wound away from the camera: open sheets, such as a water cut in the plane of the
# ground's cut, or two lids of one lamp shade, are seen from both sides and fight too. Here only a real tie counts (closer than the depth
# buffer can tell), and any part in front of it, even one half a millimetre thick, covers it.
sheets = "--sheets" in args


def volume_only(m):
    """A material with a volume and no surface (the look's dusty air): rays and pictures pass straight through its box."""
    out = m.node_tree and next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    return bool(out) and not out.inputs["Surface"].is_linked and out.inputs["Volume"].is_linked


# a material the eye sees through. Before 28 Dec 2026 the air boxes counted as walls, so every pair behind one was taken as hidden
# (S27's sill lay in one plane with the wall under the window, all shot, and flickered in the render)
clear = lambda m: m is None or (m.surface_render_method == "BLENDED" and not sheets) or volume_only(m)
cache = {}


def arrays(me):
    n = len(me.polygons)
    if n == 0: return None
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
    ls = np.empty(n, np.int32); me.polygons.foreach_get("loop_start", ls)
    lt = np.empty(n, np.int32); me.polygons.foreach_get("loop_total", lt)
    mi = np.empty(n, np.int32); me.polygons.foreach_get("material_index", mi)
    return co.reshape(-1, 3).astype(float), lv, ls, lt, mi, [m for m in me.materials]


def clip(P, Q):
    """Intersection of two convex polygons (counter-clockwise), and its area."""
    R = P
    for i in range(len(Q)):
        a, b = Q[i], Q[(i + 1) % len(Q)]
        if not len(R): return R, 0.0
        e = b - a
        s = [e[0] * (p[1] - a[1]) - e[1] * (p[0] - a[0]) for p in R]
        N = []
        for k in range(len(R)):
            p, q, u, v = R[k], R[(k + 1) % len(R)], s[k], s[(k + 1) % len(R)]
            if u >= 0: N.append(p)
            if (u > 0 > v) or (u < 0 < v): N.append(p + (q - p) * (u / (u - v)))
        R = N
    if len(R) < 3: return R, 0.0
    R = np.array(R)
    x, y = R[:, 0], R[:, 1]
    return R, 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


found, near = {}, {}
# a scene filmed in pieces (Kalye's four shots between other sets' shots) holds each marker's camera until the next marker: test only
# the shot's own frames, from the film's timing
try:
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import timing as _T
    SHOT_END = {s[0]: s[3] for s in _T.shots()}
except Exception:
    SHOT_END = {}
for i, (f0, name, cam) in enumerate(marks):
    f1 = marks[i + 1][0] - 1 if i + 1 < len(marks) else sc.frame_end
    f1 = min(f1, SHOT_END.get(name, f1))
    nearest = 1e9
    for f in sorted({int(round(f0 + 2 + (f1 - f0 - 4) * k / max(1, per - 1))) for k in range(per)}):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        M = cam.matrix_world.copy()
        eye = np.array(M.translation); R = np.array(M.to_3x3().normalized())
        fl = cam.data.lens / cam.data.sensor_width * H        # sensor_fit AUTO: the longer side
        FP, FN, FD, FM, FO, FA = [], [], [], [], [], []
        for ob in sc.objects:
            if ob.type != "MESH" or ob.hide_render or not ob.visible_get(): continue
            ev = ob.evaluated_get(dg)
            key = ob.data.name if not ob.modifiers and not ob.data.shape_keys else None
            if key and key in cache: A = cache[key]
            else:
                me = ev.to_mesh(); A = arrays(me); ev.to_mesh_clear()
                if key: cache[key] = A
            if A is None: continue
            co, lv, ls, lt, mi, mats = A
            mw = np.array(ev.matrix_world); X = co @ mw[:3, :3].T + mw[:3, 3]
            V = (X - eye) @ R; z = -V[:, 2]
            ok = z > 0.05
            if not ok.any(): continue
            with np.errstate(all="ignore"):
                px, py = V[:, 0] / z * fl, V[:, 1] / z * fl
            for n in np.unique(lt):
                sel = np.nonzero(lt == n)[0]
                L = lv[ls[sel][:, None] + np.arange(n)]
                whole = ok[L].all(1)                                                  # a jamb in a close-up has all its corners outside the picture
                keep = np.where(whole, (px[L].max(1) > -W / 2) & (px[L].min(1) < W / 2) & (py[L].max(1) > -H / 2) & (py[L].min(1) < H / 2), ok[L].any(1))
                sel, L = sel[keep], L[keep]
                if not len(sel): continue
                Pw = X[L]
                a = np.zeros((len(sel), 3))
                for k in range(1, n - 1): a += np.cross(Pw[:, k] - Pw[:, 0], Pw[:, k + 1] - Pw[:, 0])
                ar = np.linalg.norm(a, axis=1); good = ar > 1e-9
                sel, L, Pw, a, ar = sel[good], L[good], Pw[good], a[good], ar[good]
                nn = a / ar[:, None]; c = Pw.mean(1)
                view = c - eye; dist = np.linalg.norm(view, axis=1)
                facing = -np.einsum("ij,ij->i", nn, view) / dist
                pxa = 0.5 * ar * np.abs(facing) * fl * fl / dist ** 2
                keep = (pxa > 6) & (np.abs(facing) > 0.03)
                keep &= np.array([not clear(mats[m] if m < len(mats) else None) for m in mi[sel]], bool) if len(sel) else keep
                for q in np.nonzero(keep)[0]:
                    nq = nn[q] if facing[q] > 0 else -nn[q]
                    FP.append(Pw[q]); FN.append(nq); FD.append(float(nq @ c[q])); FM.append(mats[mi[sel[q]]].name if mats else ""); FO.append(ob.name); FA.append((dist[q], bool(facing[q] > 0)))
        # nearest surface on a grid of rays
        for gx in np.linspace(-0.98, 0.98, 9):
            for gy in np.linspace(-0.98, 0.98, 15):
                d = R @ np.array([gx * W / 2 / fl, gy * H / 2 / fl, -1.0]); l = np.linalg.norm(d)
                hit, loc, *_ = sc.ray_cast(dg, Vector(eye), Vector(d / l))
                if hit: nearest = min(nearest, (loc - Vector(eye)).length / l)
        if not FP: continue
        FN_, FD_ = np.array(FN), np.array(FD); D_ = np.array([a[0] for a in FA])
        q = np.round(FN_ * 60).astype(int)
        order = np.lexsort((FD_, q[:, 2], q[:, 1], q[:, 0]))
        qs, ds = q[order], FD_[order]
        lo = 0
        N = len(order)
        while lo < N:
            hi = lo + 1
            while hi < N and (qs[hi] == qs[lo]).all(): hi += 1
            idx = order[lo:hi]; dd = ds[lo:hi]
            if hi - lo > 1:
                n = FN_[idx[0]]; u = np.cross(n, [0, 0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0, 0]); u /= np.linalg.norm(u); v = np.cross(n, u)
                U = np.stack([u, v], 1)
                P2 = [FP[k] @ U for k in idx]
                bb = np.array([[*p.min(0), *p.max(0)] for p in P2])
                for a in range(len(idx)):
                    tol = max(0.00005 if sheets else 0.0006, 2.5 * D_[idx[a]] ** 2 / (cam.data.clip_start * 1.67e7))
                    b = a + 1
                    e = np.searchsorted(dd, dd[a] + tol, "right")
                    if e <= b: continue
                    J = np.arange(b, e)
                    m = (bb[J, 0] < bb[a, 2] - 1e-3) & (bb[J, 2] > bb[a, 0] + 1e-3) & (bb[J, 1] < bb[a, 3] - 1e-3) & (bb[J, 3] > bb[a, 1] + 1e-3)
                    for b in J[m]:
                        i1, i2 = idx[a], idx[b]
                        if FM[i1] == FM[i2]: continue
                        if not sheets and not (FA[i1][1] and FA[i2][1]): continue        # a face turned away is covered by its own front
                        if abs(float(FN_[i1] @ FN_[i2])) < 0.99995: continue
                        A_, B_ = P2[a], P2[b]
                        sg = lambda Z: Z if float(np.dot(Z[:, 0], np.roll(Z[:, 1], -1)) - np.dot(Z[:, 1], np.roll(Z[:, 0], -1))) > 0 else Z[::-1]
                        I, area = clip(sg(A_), sg(B_))
                        if area <= 0: continue
                        view = float(-(n @ (FP[i1].mean(0) - eye))) / D_[i1]
                        pix = area * abs(view) * fl * fl / D_[i1] ** 2
                        if pix < 25: continue
                        mid, seen = np.mean(I, 0), False
                        for ctr in [mid] + [mid + (c_ - mid) * k_ for k_ in (0.5, 0.92, 0.25, 0.75) for c_ in [*I, *((I + np.roll(I, -1, 0)) / 2)]]:        # a long jamb can be hidden in its middle and seen above
                            p3 = u * ctr[0] + v * ctr[1] + n * dd[a]
                            p3 = p3 + n * ((dd[a] - float(FN_[i1] @ p3)) / float(FN_[i1] @ n))        # onto the pair's own plane: the group's normal is only nearly the same
                            V = (p3 - eye) @ R
                            if -V[2] < 0.05 or abs(V[0] / -V[2] * fl) > W / 2 or abs(V[1] / -V[2] * fl) > H / 2: continue
                            dv = p3 - eye; dl = np.linalg.norm(dv); dv /= dl
                            o, left = eye.copy(), dl
                            for _ in range(8):
                                hit, loc, nor, fi, hob, _m = sc.ray_cast(dg, Vector(o), Vector(dv), distance=left + 0.05)
                                if not hit: break
                                tr = np.linalg.norm(np.array(loc) - eye)
                                if tr > dl - max(0.0002 if sheets else 0.01, 2 * tol): seen = True; break
                                hm = hob.data.materials
                                if len(hm) and all(clear(x) for x in hm): o = np.array(loc) + dv * 1e-3; left = dl - np.linalg.norm(o - eye); continue
                                break
                            if seen: break
                        if not seen: continue
                        k = (name, *sorted([(FO[i1], FM[i1]), (FO[i2], FM[i2])]))
                        V = (p3 - eye) @ R
                        rec = dict(shot=name, a=k[1], b=k[2], px=round(pix), gap=round(abs(dd[b] - dd[a]) * 1000, 2), frame=f, dist=round(float(dl), 1),
                                   at=[int(W / 2 + V[0] / -V[2] * fl), int(H / 2 - V[1] / -V[2] * fl)], n=1, total=round(pix))
                        if k in found:
                            r = found[k]; r["n"] += 1; r["total"] += round(pix)
                            if pix > r["px"]: rec["n"], rec["total"] = r["n"], r["total"]; found[k] = rec
                        else: found[k] = rec
            lo = hi
    near[name] = round(float(nearest), 2)
R = sorted(found.values(), key=lambda r: -r["total"])
json.dump(dict(found=R, near=near), open(out, "w"), indent=0)
print(f"FLUSH {world}: {len(R)} pairs in {time.time() - t0:.0f} s; nearest surface per shot {near}")
for r in R[:45]:
    print("F", r["shot"], "|", "/".join(r["a"]), "|", "/".join(r["b"]), "| px", r["px"], "total", r["total"], "x", r["n"], "| gap mm", r["gap"], "| frame", r["frame"], "at", r["at"], "dist", r["dist"])
