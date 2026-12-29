"""gamit.py: the things in the story. The slipper lies with its sole on z = 0, the toes to -Y, like a foot."""
import json
import math

import bpy
import numpy as np

import kit as X
import laruan as L
from laruan import bezier, bloke, halo, pbr, gawa, tubo

D = bpy.data


def sapin(h):
    """The top of the sole: small raised diamonds, darker where a foot has stood for years."""
    def b(g):
        u, v, _ = g.uv().xyz; p = g.coord(); a, c = (u + v) / .0075, (u - v) / .0075
        d = g.max(g.abs(g.fract(a) - .5), g.abs(g.fract(c) - .5)); foot = g.math("EXPONENT", (u * u / (.034 * .034) + (v + .055) * (v + .055) / (.045 * .045)) * -1.0) + g.math("EXPONENT", (u * u / (.026 * .026) + (v - .078) * (v - .078) / (.034 * .034)) * -1.0)
        pbr(g, g.mix(g.clamp(foot) * .30, g.mix(g.noise(p, 30.0, 3.0) * .25, h, halo(h, "#FFFFFF", .3)), halo(h, "#3A1810", .6)), .62, g.bump(g.step(d, .44, .34), .30, .0012), spec=.35)
    return gawa("sapin_" + h, h, b)


def suwelas(h):
    """The underside: a zigzag tread with a smooth, worn place under the heel and the ball of the foot."""
    def b(g):
        u, v, _ = g.uv().xyz; r = g.abs(g.fract((v + g.abs(g.fract(u / .030) - .5) * .016) / .0125) - .5) * 2.0; k = g.step(r, .30, .52); foot = g.math("EXPONENT", (u * u / (.030 * .030) + (v - .078) * (v - .078) / (.026 * .026)) * -1.0); n = g.noise(g.coord(), 40.0, 4.0)
        pbr(g, g.mix(n * .35 + foot * .35, g.mix(k, halo(h, "#2A0608", .62), h), halo(h, "#C9A58A", .35)), .72, g.bump(k * (1.0 - foot * .7), .8, .0025), spec=.25)
    return gawa("suwelas_" + h, h, b)


def tsinelas(name, coll, kaliwa=True, sukat=1.0, kulay="#E0242B", gitna="#F7EFE2", luma=0.0, suot=None):
    """A rubber slipper: a red sole with a pale layer, straps from the toes to both sides. luma: 1 = worn thin and tied with wire. suot: the rig
    of the person who wears it: the straps lie over that foot, it bends with the toes, and the foot must stand o["kapal"] higher."""
    if suot: A = json.loads(suot["anyo"]); pw, pl = A["paa"]; za = A.get("bukung", .055); sukat = pl / .215
    H = L.Buo(); g = 1 if kaliwa else -1; n = 41
    pula, puti, tuktok = L.goma(kulay), L.goma(gitna), sapin(kulay)
    y = .118 * np.cos(np.linspace(0, math.pi, n)); q = (y + .118) / .236                                                # heel +, toes -
    w = .0555 * (1 - np.abs(y / .118) ** 4.2) ** (1 / 2.6) * np.interp(q, [0, .30, .55, 1], [1.08, 1.12, .90, .92]); mid = g * .0035 * np.cos(q * math.pi)
    z0 = 0.0
    for t, m in ((.0085, suwelas(kulay)), (.0060, puti), (.0085 - .004 * luma, tuktok)):
        out = np.concatenate([np.stack([mid + w, y], 1), np.stack([mid - w, y], 1)[::-1][1:-1]]); k = len(out); V, F, UV = [], [], []
        c = out.mean(0); rings = [(z0 + .0012, .975), (z0 + .0022, 1.0), (z0 + t - .0010, 1.0), (z0 + t, .985)]
        for z, s_ in rings: V += np.column_stack([(out - c) * s_ + c, np.full(k, z)]).tolist()
        F += [tuple(range(k))[::-1], tuple(range(3 * k, 4 * k))] + [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(3) for j in range(k)]
        V = np.array(V); H.add((V * sukat, F, [tuple((V[i, 0], V[i, 1]) for i in f) for f in F]), m); z0 += t - .0002
    toe = np.array([g * -.008, -.070, z0 - .002]); up = toe + [0, .004, .016]
    if suot: toe = np.array([g * -.40 * pw, -.60 * pl + .057 * sukat, 0]) / sukat + [0, 0, z0 - .002]; up = toe + [0, 0, .56 * za / sukat + .006]
    H.add(tubo(np.array([toe, up]) * sukat, .0045 * sukat, 12), pula)
    for sg in (1, -1):                                                          # flat straps that rise over the foot
        e = np.array([sg * .041 + g * .0035 * math.cos(.627 * math.pi), .030, z0 - .004]); C = bezier([up + [0, -.004, .002], up + [sg * .020, .020, .030], e + [sg * .004, -.030, .046], e + [sg * .003, .0, .012], e], 22)
        out_ = np.stack([np.linspace(.15, 1, 22) * sg, np.zeros(22), np.linspace(1, .12, 22)], 1)
        if suot:                                                                # over the instep: along a box round the foot with soft edges
            t = np.linspace(0, 1, 22); yf = -.60 * pl + .50 * pl * (1 - (1 - t) ** 1.5); q_ = (.26 * pl - yf) / (.86 * pl); wf = pw * np.interp(q_, [0, .25, .7, 1], [.74, .84, 1, .98]) + .004; hf = za * np.interp(q_, [0, .30, .60, 1], [.92, 1.10, .84, .56]) + .005
            x0 = g * -.40 * pw * sg; a = t * (pw - x0 + .055); X = np.minimum(x0 + a, wf); Z = hf * np.clip(1 - (x0 + a - wf) / hf, -.10, 1); k_ = ((np.abs(X) / wf) ** 4 + np.abs(Z / hf) ** 4) ** -.25
            C = np.stack([sg * X * k_, yf + .057 * sukat, Z * k_], 1) / sukat + [0, 0, z0]; out_ = np.stack([sg * (X / wf) ** 3, np.zeros(22), np.maximum(Z / hf, 0) ** 3 + .02], 1)
        T = L.unit(np.gradient(C, axis=0)); side = L.unit(np.cross(T, out_)); th = np.cross(side, T)
        H.add(bloke(C * sukat, side, th, np.interp(np.linspace(0, 1, 22), [0, .5, 1], [.0065, .0085, .0100]) * sukat, .0032 * sukat, .0028 * sukat, seg=3, cap=3), pula)
        if luma > .5 and sg == g:                                               # wire round the torn strap
            a = np.linspace(0, 7 * math.pi, 90); i = 13; c0 = C[i]
            H.add(tubo((c0 + T[i] * np.linspace(-.008, .008, 90)[:, None] + side[i] * (np.cos(a) * .0105)[:, None] + th[i] * (np.sin(a) * .0055)[:, None]) * sukat, .0011 * sukat, 6), gawa("alambre", "#B9BEC4", lambda q_: pbr(q_, "#B9BEC4", .28, metal=.9)))
    if not suot: return H.done(name, coll, None)
    xf = suot.data.bones["foot." + "RL"[kaliwa]].head_local.x
    for i, V in enumerate(H.V): V = V + [xf, -.057 * sukat, -z0 * sukat]; b = L.lambot(-.44 * pl, -.60 * pl, V[:, 1]); H.V[i] = V; H.W[i] = {"foot." + "RL"[kaliwa]: 1 - b, "toe1-1." + "RL"[kaliwa]: b}
    o = H.done(name, coll, suot); o["kapal"] = z0 * sukat; return o


def alikabok(coll, spots, seed=3, kulay="#D9B282"):
    """Dust from running feet: small soft lumps that melt at their edge. spots: (x, y, age 0..1, size)."""
    def b(g):
        w = g.node("ShaderNodeLayerWeight"); w.inputs[0].default_value = .5; e = X.V(g, w.outputs["Facing"]); n = g.noise(g.coord(), 26.0, 3.0)
        g.out(g.mix(n, kulay, halo(kulay, "#FFFFFF", .35)), 1.0, g.bump(n, .4, .01), alpha=g.step(e + (n - .5) * .5, .88, .22) * g.attr("lakas") * X.V(g, g.node("ShaderNodeObjectInfo").outputs["Alpha"]), spec=.0, sheen=.3)
    X.shader("alikabok", kulay, b, shadow=False); r = np.random.default_rng(seed); V, F, lakas = [], [], []; B = X.Geo(seed); B.ball(0, 0, 0, 1, 1, 1, "alikabok", 3); ob = B.done("Lumps", coll, sharp=None); v0 = np.array([v.co for v in ob.data.vertices]); f0 = [tuple(p.vertices) for p in ob.data.polygons]; D.objects.remove(ob)
    for x, y, u, s in spots:
        for k in range(26):
            a = r.random() * 6.283; d = s * (.06 + .75 * u) * math.sqrt(r.random()); q = s * r.uniform(.14, .34) * (.6 + .6 * u); z = q * .5 + s * (.05 + .55 * u) * r.random() ** 1.6; n = len(V) * len(v0)
            V.append(v0 * [q, q, q * .85] + [x + d * math.cos(a), y + d * math.sin(a) * .8, z]); F += [tuple(i + n for i in f) for f in f0]; lakas += [(1 - u) ** .7 * r.uniform(.5, 1.0)] * len(v0)
    me = D.meshes.new("Alikabok_paa"); me.from_pydata(np.concatenate(V).tolist(), [], F); me.attributes.new("lakas", "FLOAT", "POINT").data.foreach_set("value", np.array(lakas, np.float32)); me.shade_smooth(); me.materials.append(D.materials[X.M["alikabok"]]); ob = D.objects.new("Alikabok_paa", me); coll.objects.link(ob); ob.visible_shadow = False
    return ob
