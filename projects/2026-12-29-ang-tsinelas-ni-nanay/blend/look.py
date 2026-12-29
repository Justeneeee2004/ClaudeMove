"""The new look of an earlier film, built into every set: finer light (ray tracing and global illumination), haze and beams of
light in the air, rounded edges, a rim light on the people, and a fuller colour grade (bloom, colour balance, contrast, vignette,
fine grain). First tried as a filter over six frames of an earlier film, where it helped only a little;
here the sets are lit for it from the start: one strong light per place, little flat fill.

Every function takes a scene of the film. Lengths are metres.
"""
import math

import bpy
from mathutils import Vector

import kit as X

D = bpy.data

GRADE = dict(exposure=0.0, bloom=0.22, threshold=0.85, contrast=6.0, saturation=1.10, vignette=0.18, grain=0.03,
             lift=(0.992, 1.0, 1.015), gain=(1.03, 1.0, 0.96))


def quality(sc, tile="4", vol_end=150.0, vol_samples=64):
    """Finer ray tracing and global illumination, and volumes that catch the light (beams through windows, haze)."""
    e = sc.eevee
    e.use_raytracing = True
    e.ray_tracing_options.resolution_scale = "1"
    e.ray_tracing_options.screen_trace_quality = 0.6
    e.fast_gi_resolution = "1"
    e.fast_gi_step_count = 12
    e.use_volumetric_shadows = True
    e.volumetric_tile_size = tile
    e.volumetric_samples = vol_samples
    e.volumetric_shadow_samples = 16
    if not e.use_volume_custom_range:          # volume_range() has set it for the clouds
        e.volumetric_start, e.volumetric_end = 0.1, vol_end
        e.volumetric_sample_distribution = 0.85


def _group(sc):
    """The scene's compositor group, made once: haze() puts the mist in it before grade() adds the rest."""
    name = f"{sc.name}_Look_Grade"
    nt = D.node_groups.get(name)
    if nt is None:
        nt = D.node_groups.new(name, "CompositorNodeTree")
        nt.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = nt.nodes.new("CompositorNodeRLayers")
        rl.name, rl.scene = "Look_Render", sc
        sc.compositing_node_group = nt
    return nt


def haze(sc, amount=0.4, color="#DCE6F0", start=15.0, depth=650.0):
    """A thin mist that thickens with distance: far fields and mountains fade into its colour, the near set stays clear. Made in the
    compositor from the mist pass. (Blender 5 takes a world volume as endless: it swallowed the sky and the sun, and every test
    frame, even in an empty file, came out black.) Returns (amount, colour) sockets: fog() keys them per shot."""
    from toykit import rgb
    sc.view_layers[0].use_pass_mist = True
    ms = sc.world.mist_settings
    ms.start, ms.depth, ms.falloff = start, depth, "LINEAR"
    nt = _group(sc)
    rl = nt.nodes["Look_Render"]
    amt = nt.nodes.new("ShaderNodeMath")
    amt.name, amt.operation, amt.use_clamp = "Look_Fog_Amount", "MULTIPLY", True
    nt.links.new(rl.outputs["Mist"], amt.inputs[0])
    amt.inputs[1].default_value = amount
    mix = nt.nodes.new("ShaderNodeMix")
    mix.name, mix.data_type = "Look_Fog", "RGBA"
    nt.links.new(amt.outputs[0], mix.inputs[0])
    nt.links.new(rl.outputs["Image"], mix.inputs[6])
    mix.inputs[7].default_value = rgb(color)[:4]
    return amt.inputs[1], mix.inputs[7]


def fog(h, frame, amount, color=None):
    """Keys the haze from haze() for the shot that starts at frame: how thick, and (if given) its colour."""
    from toykit import rgb
    X.key(h[0], "default_value", frame, amount, "CONSTANT")
    if color:
        X.key(h[1], "default_value", frame, tuple(rgb(color)[:4]), "CONSTANT")


def air(name, coll, x0, y0, z0, x1, y1, z1, density=0.06, color="#FFF4E4", aniso=0.55):
    """A box of dusty air (a volume, no surface): the sun's beams show in it wherever the windows let them through."""
    key_ = f"Air_{name}"

    def b(g):
        pv = g.node("ShaderNodeVolumePrincipled", name="Air")
        g.put(pv.inputs["Color"], color)
        pv.inputs["Density"].default_value = density
        pv.inputs["Anisotropy"].default_value = aniso
        o = g.node("ShaderNodeOutputMaterial")
        g.nt.links.new(pv.outputs[0], o.inputs["Volume"])
    X.shader(key_, color, b)
    g = X.Geo(1)
    g.box(x0, y0, z0, x1, y1, z1, key_)
    ob = g.done(f"{name}_Hangin", coll)
    ob.visible_shadow = False
    return ob


def dust(name, coll, x0, y0, z0, x1, y1, z1, n=260, seed=5, size=0.006, drift=(0.0, 0.0, 0.06), f0=1, f1=4000):
    """Specks of dust floating in a box: lit only where a beam crosses them, so they sparkle in the light and vanish in the shade.
    Now particles (motes()): each speck drifts by drift (m/s) with its own wobble. f0 and f1 are no longer needed."""
    return motes(f"{name}_Alikabok", coll, x0, y0, z0, x1, y1, z1, n, size, "Dust_Speck", drift, 0.04, 0.3, "ball", seed)


def round_edges(sc, width=0.012, prefixes=("_1_Lugar", "_2_Gamit")):
    """A small bevel on the hard edges of the set and its things, so they catch the light like real wood and plaster."""
    n = 0
    for suffix in prefixes:
        c = next((c for c in sc.collection.children_recursive if c.name.endswith(suffix)), None)
        if not c:
            continue
        for ob in c.all_objects:
            if ob.type != "MESH" or any(m.type in ("NODES", "BEVEL") for m in ob.modifiers) or ob.get("no_bevel"):
                continue
            if len(ob.data.vertices) > 150000 or max(ob.dimensions) < 4 * width:
                continue
            md = ob.modifiers.new("Look_Bevel", "BEVEL")
            md.width = width
            md.segments = 2
            md.limit_method = "ANGLE"
            md.angle_limit = math.radians(40)
            md.use_clamp_overlap = True
            n += 1
    return n


def rim(sc, strength=4.0, color=(1.0, 0.9, 0.76), only=None):
    """A sun that reaches only the people, turned for every shot so that it comes from behind them and above, seen from that shot's
    camera. only: {shot: strength} to set it per shot (0 turns it off)."""
    people = next((c for c in sc.collection.children_recursive if c.name.endswith("_3_Tao")), None)
    if not people:
        return None
    ld = D.lights.new(f"{sc.name}_Look_Rim", "SUN")
    ld.energy, ld.color, ld.angle = strength, color, math.radians(4.0)
    ob = D.objects.new(ld.name, ld)
    sc.collection.objects.link(ob)
    X.link_light(ob, people)
    marks = sorted([m for m in sc.timeline_markers if m.camera], key=lambda m: m.frame)
    ob.rotation_mode = "XYZ"
    for i, m in enumerate(marks):
        end = marks[i + 1].frame - 1 if i + 1 < len(marks) else sc.frame_end
        sc.frame_set((m.frame + end) // 2)
        mw = m.camera.matrix_world
        fwd = -(mw.to_3x3() @ Vector((0, 0, 1))).normalized()
        right = (mw.to_3x3() @ Vector((1, 0, 0))).normalized()
        d = (-fwd * 0.75 + right * 0.35 + Vector((0, 0, -0.75))).normalized()     # the way the light travels
        X.key(ob, "rotation_euler", m.frame, tuple(d.to_track_quat("-Z", "Y").to_euler()), "CONSTANT")
        if only is not None:
            X.key(ld, "energy", m.frame, float(only.get(m.name, strength)), "CONSTANT")
    return ob


def _node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def soft_highlights(nt, image, top, knee=.70):
    """Bends the brightest channel towards top above the knee and scales the other two with it, so that the colour stays the same colour."""
    def m(op, a, b=0.0):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if hasattr(v, "node"): nt.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    sep = nt.nodes.new("CompositorNodeSeparateColor"); nt.links.new(image, sep.inputs["Image"]); r, g, b = (sep.outputs[k] for k in ("Red", "Green", "Blue"))
    p = m("MAXIMUM", m("MAXIMUM", r, g), m("MAXIMUM", b, 1e-5)); x = m("MAXIMUM", m("SUBTRACT", p, knee), 0.0); w = top - knee
    f = m("ADD", m("MINIMUM", p, knee), m("MULTIPLY", m("SUBTRACT", 1.0, m("EXPONENT", m("DIVIDE", x, -w))), w)); k = m("DIVIDE", f, p)
    c = nt.nodes.new("CompositorNodeCombineColor")
    for n, v in (("Red", r), ("Green", g), ("Blue", b)): nt.links.new(m("MULTIPLY", v, k), c.inputs[n])
    return c.outputs["Image"]


def grade(sc, **over):
    """The colour grade: exposure, bloom, colour balance (cool shadows, warm highlights), contrast, saturation, vignette and grain."""
    L = dict(GRADE, **over)
    nt = _group(sc)
    rl = nt.nodes["Look_Render"]
    ex = _node(nt, "CompositorNodeExposure", Exposure=L["exposure"])
    ex.name = "Look_Exposure"
    src = nt.nodes["Look_Fog"].outputs[2] if "Look_Fog" in nt.nodes else rl.outputs["Image"]
    nt.links.new(src, ex.inputs["Image"])
    glare = _node(nt, "CompositorNodeGlare", Type="Bloom", Quality="High", Threshold=L["threshold"], Smoothness=0.35,
                  Strength=L["bloom"], Size=0.7)
    nt.links.new(ex.outputs["Image"], glare.inputs["Image"])
    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.inputs["Type"].default_value = "Lift/Gamma/Gain"
    [i for i in cb.inputs if i.name == "Lift"][-1].default_value = (*L["lift"], 1.0)
    [i for i in cb.inputs if i.name == "Gain"][-1].default_value = (*L["gain"], 1.0)
    nt.links.new(glare.outputs["Image"], cb.inputs["Image"])
    bc = _node(nt, "CompositorNodeBrightContrast", Contrast=L["contrast"])
    nt.links.new(cb.outputs["Image"], bc.inputs["Image"])
    lit = bc.outputs["Image"]
    if L.get("soft"):                                                           # strong light keeps its hue: PBR Neutral bleaches what is far brighter than white (red turns pink)
        lit = soft_highlights(nt, lit, L["soft"])
    hs = _node(nt, "CompositorNodeHueSat", Saturation=L["saturation"])
    nt.links.new(lit, hs.inputs["Image"])
    el = _node(nt, "CompositorNodeEllipseMask", Position=(0.5, 0.5), Size=(1.05, 0.95))
    bl = _node(nt, "CompositorNodeBlur", Size=(260.0, 260.0))
    bl.inputs["Type"].default_value = "Gaussian"
    nt.links.new(el.outputs["Mask"], bl.inputs["Image"])
    sep = nt.nodes.new("CompositorNodeSeparateColor")
    nt.links.new(bl.outputs["Image"], sep.inputs["Image"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 1.0 - L["vignette"]
    mr.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Red"], mr.inputs["Value"])
    comb = nt.nodes.new("CompositorNodeCombineColor")
    for k in ("Red", "Green", "Blue"):
        nt.links.new(mr.outputs["Result"], comb.inputs[k])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    nt.links.new(hs.outputs["Image"], mul.inputs[6])
    nt.links.new(comb.outputs["Image"], mul.inputs[7])
    last = mul.outputs[2]
    if L["grain"] > 0:
        co = nt.nodes.new("CompositorNodeImageCoordinates")
        nt.links.new(rl.outputs["Image"], co.inputs["Image"])
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.noise_dimensions = "4D"
        nz.inputs["Scale"].default_value = 0.9
        nz.inputs["Detail"].default_value = 0.0
        nt.links.new(co.outputs["Pixel"], nz.inputs["Vector"])
        fc = nz.inputs["W"].driver_add("default_value")
        fc.driver.expression = "frame * 7.31"
        m1 = nt.nodes.new("ShaderNodeMath")
        m1.operation = "MULTIPLY_ADD"
        m1.inputs[1].default_value = 2.0 * L["grain"]
        m1.inputs[2].default_value = 1.0 - L["grain"]
        nt.links.new(nz.outputs["Factor"], m1.inputs[0])
        comb2 = nt.nodes.new("CompositorNodeCombineColor")
        for k in ("Red", "Green", "Blue"):
            nt.links.new(m1.outputs[0], comb2.inputs[k])
        mul2 = nt.nodes.new("ShaderNodeMix")
        mul2.data_type, mul2.blend_type = "RGBA", "MULTIPLY"
        mul2.inputs[0].default_value = 1.0
        nt.links.new(last, mul2.inputs[6])
        nt.links.new(comb2.outputs["Image"], mul2.inputs[7])
        last = mul2.outputs[2]
    out = nt.nodes.new("NodeGroupOutput")
    nt.links.new(last, out.inputs[0])
    return nt


def finish(sc, bevel=0.012, rim_strength=4.0, rim_only=None, **grade_over):
    """What every set gets once its shots are made: rounded edges, the rim light, the grade and the finer settings."""
    n = round_edges(sc, bevel) if bevel else 0
    if rim_strength:
        rim(sc, rim_strength, only=rim_only)
    grade(sc, **grade_over)
    quality(sc)
    print(f"look: {sc.name}: {n} objects rounded", flush=True)


# --- the standard look of every story film (the user's rule of 28 Dec 2026): procedural sets and PBR materials (already made so),
# atmospheric scattering, volumetric clouds, particles drawn by the GPU, motion blur (set by kit.new_scene) ------------------------

def sun_rotation(az):
    """The sky texture's sun_rotation for a sun at azimuth az (degrees from +x towards +y, as kit.sky counts it). Measured in Blender
    5.3: rotation 0 puts the sky's sun towards +y, rotation 90 towards +x."""
    return math.radians(90.0 - az)


def sky(sc, ctrl, coll, az=-60.0, el=48.0, dusk_el=9.0, sun=3.4, dusk_az=None, moon=0.45, dim=None, night_ev=0.92,
        ambient=0.95, strength=0.12, air=1.0, aerosol=1.3, ozone=1.0, altitude=50.0, disc=False):
    """The world and the sun with real atmospheric scattering: Blender's multiple-scattering sky (air, dust and ozone scatter the
    sunlight: deep blue overhead, pale at the horizon, orange at a low sun), worked out for the sun at el and again at dusk_el and
    mixed by the slider dusk; night and storm mix in kit.sky's night sky with its stars and a storm's grey. The same sky lights the
    set, scaled by ambient. The sun lamp stands where the sky's sun is and keeps kit.sky's drivers. No clouds painted on the sky:
    clouds() makes real ones. Returns the sun."""
    w = D.worlds.new(f"{sc.name}_Sky")
    sc.world = w
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    g = X.G(nt)
    v = {k: X.prop(ctrl, k) for k in X.SLIDERS}
    night, dusk, storm = (g.value(k, **{k: v[k]}) for k in ("night", "dusk", "storm"))
    d = g.coord("Generated")
    x, y, z = d.xyz
    look = g.vmath("NORMALIZE", g.vec(x, y, g.max(z, 0.004)))      # below the horizon: the horizon's colour, not the sky's dark ground

    def physical(e, a):
        n = g.node("ShaderNodeTexSky", sky_type="MULTIPLE_SCATTERING")
        n.sun_elevation, n.sun_rotation, n.sun_disc = math.radians(e), sun_rotation(a), disc
        n.altitude, n.air_density, n.aerosol_density, n.ozone_density = altitude, air, aerosol, ozone
        g.put(n.inputs["Vector"], look)
        return g.vmath("SCALE", X.V(g, n.outputs[0]), scale=strength)

    c = g.mix(dusk, physical(el, az), physical(dusk_el, az if dusk_az is None else dusk_az))
    dark = g.ramp(z, [(0.0, "#2B3F6C"), (0.1, "#1D2C55"), (0.6, "#0B1230")])
    grey = g.ramp(z, [(0.0, "#A7B2BA"), (0.15, "#7E8A95"), (0.7, "#56616D")])
    grey = g.mix(night, grey, g.ramp(z, [(0.0, "#2E3640"), (0.15, "#20262E"), (0.7, "#141920")]))     # a storm at night is dark
    c = g.mix(night, c, dark)
    c = g.mix(storm, c, grey)
    star = g.step(g.voronoi(d, 95.0), 0.045, 0.02) * g.gt(g.noise(d, 21.0, 0.0), 0.56) * night * g.step(z, 0.03, 0.2)
    c = g.mix(star, c, "#FFFFFF")
    seen = g.node("ShaderNodeBackground")
    g.put(seen.inputs[0], c)
    g.put(seen.inputs[1], 1.0 - 0.15 * storm)
    amb = g.node("ShaderNodeBackground")
    g.put(amb.inputs[0], c)
    less = 1.0 - 0.55 * g.value("d", d=X.prop(ctrl, dim)) if dim else 1.0
    g.put(amb.inputs[1], (1.0 - 0.52 * night) * (1.0 - 0.28 * dusk) * ambient * less)
    lp = g.node("ShaderNodeLightPath")
    mx = g.node("ShaderNodeMixShader")
    g.put(mx.inputs[0], lp.outputs["Is Camera Ray"])
    nt.links.new(amb.outputs[0], mx.inputs[1])
    nt.links.new(seen.outputs[0], mx.inputs[2])
    o = g.node("ShaderNodeOutputWorld")
    nt.links.new(mx.outputs[0], o.inputs["Surface"])
    ld = D.lights.new(f"{sc.name}_Sun", "SUN")
    ld.angle = math.radians(2.0)
    ob = X.obj(f"{sc.name}_Sun", ld, coll, (0, 0, 12))
    if dim:
        X.drive(ld, "energy", f"({sun} * (1 - night) * (1 - 0.82 * storm) * (1 - 0.3 * dusk) + {moon} * night) * (1 - 0.80 * dim)",
                dim=X.prop(ctrl, dim), **v)
    else:
        X.drive(ld, "energy", f"{sun} * (1 - night) * (1 - 0.82 * storm) * (1 - 0.3 * dusk) + {moon} * night", **v)
    for i, (dc, sc_, nc) in enumerate(((1.0, 1.0, 0.50), (0.95, 0.60, 0.66), (0.86, 0.33, 1.0))):
        X.drive(ld, "color", f"({dc} * (1 - dusk) + {sc_} * dusk) * (1 - night) + {nc} * night", i, night=v["night"], dusk=v["dusk"])
    ob.rotation_euler = (math.radians(90 - el), 0.0, math.radians(az + 90))
    X.drive(ob, "rotation_euler", f"{math.radians(90 - el):.5f} + {math.radians(el - dusk_el):.5f} * dusk * (1 - night)", 0,
            night=v["night"], dusk=v["dusk"])
    if dusk_az is not None:
        X.drive(ob, "rotation_euler", f"{math.radians(az + 90):.5f} + {math.radians(dusk_az - az):.5f} * dusk * (1 - night)", 2,
                night=v["night"], dusk=v["dusk"])
    X.drive(sc, "view_settings.exposure", f"0.28 + {night_ev} * night + 0.1 * storm", night=v["night"], storm=v["storm"])
    return ob


def clouds(name, coll, ctrl, cx=0.0, cy=0.0, size=7000.0, base=650.0, thick=420.0, cover=0.45, density=0.03, cell=900.0,
           seed=0.0, wind=(3.0, 1.0), glow=1.0):
    """Volumetric clouds: a slab of air over the set whose density noise heaps up into cumulus clouds, flat underneath, rounded on
    top, thinning out towards the slab's edges. The sun lamp lights them through their own shadow (EEVEE scatters once), and a glow
    the colour of the sky stands in for the light they scatter many times, so their shaded sides turn grey-blue, not black. The
    slider storm makes them thicker, wider and darker; they drift with wind (m/s). EEVEE draws them only inside its volume range:
    volume_range() sets that for the scene, and render_film sets the size of the volume cells by the render size."""
    key_ = f"Ulap_{name}"
    v = {k: X.prop(ctrl, k) for k in ("night", "dusk", "storm")}

    def b(g):
        night, dusk, storm = (g.value(k, **{k: v[k]}) for k in ("night", "dusk", "storm"))
        x, y, z = g.coord("Object").xyz
        t = g.value("frame / 30.0")
        u = (x - cx) / cell + t * (wind[0] / cell) + seed
        w_ = (y - cy) / cell + t * (wind[1] / cell)
        h = (z - base) / thick
        n = g.noise(g.vec(u, w_, h * (thick / cell) * 1.6), 1.0, 6.0, 0.55)
        big = g.noise(g.vec(u * 0.27, w_ * 0.27, seed), 1.0, 2.0, 0.5)              # where the heaps gather
        thr = (0.72 - 0.24 * cover) - 0.12 * storm + 0.30 * h * h - 0.22 * (big - 0.5)
        r = g.vmath("LENGTH", g.vec((x - cx) / (size / 2), (y - cy) / (size / 2), 0.0))
        shape = g.step(n - thr, 0.0, 0.09) * g.step(h, 0.0, 0.05) * g.step(h, 1.0, 0.8) * g.step(r, 1.0, 0.7)
        dens = shape * density * (1.0 + 1.6 * storm)
        pv = g.node("ShaderNodeVolumePrincipled")
        g.put(pv.inputs["Color"], g.mix(storm, "#FFFFFF", "#9AA3AC"))
        g.put(pv.inputs["Density"], dens)
        pv.inputs["Anisotropy"].default_value = 0.45
        fill = g.mix(dusk, "#AFC8E6", "#D9A688")
        fill = g.mix(night, fill, "#3A4562")          # moonlit grey-blue: darker than this, night clouds vanish into the sky
        fill = g.mix(storm, fill, g.mix(night, "#7D8894", "#20262E"))
        g.put(pv.inputs["Emission Color"], fill)
        g.put(pv.inputs["Emission Strength"], dens * glow)
        o = g.node("ShaderNodeOutputMaterial")
        g.nt.links.new(pv.outputs[0], o.inputs["Volume"])
    X.shader(key_, "#F4F6F8", b)
    g = X.Geo(2)
    g.box(cx - size / 2, cy - size / 2, base, cx + size / 2, cy + size / 2, base + thick, key_)
    ob = g.done(f"{name}_Ulap", coll)
    ob["no_bevel"] = True
    return ob


def volume_range(sc, end=3000.0, start=0.1, spread=0.6):
    """How far EEVEE draws volumes, for the whole scene (Blender 5.3 cannot key it per shot): end (m) as far as the cameras see, so
    the clouds show; spread from 0 (slices even all the way) to 1 (slices crowded near the camera, for beams in a room)."""
    e = sc.eevee
    e.use_volume_custom_range = True
    e.volumetric_start, e.volumetric_end, e.volumetric_sample_distribution = start, end, spread


def _sock(n, name, kind, out=False):
    return next(s for s in (n.outputs if out else n.inputs) if s.name == name and s.type == kind)


def motes(name, coll, x0, y0, z0, x1, y1, z1, n=400, size=0.006, mat="Dust_Speck", vel=(0.0, 0.0, 0.04), wobble=0.05, swirl=0.35,
          shape="ball", seed=5, spin=1.5):
    """Particles the GPU draws as instances (Geometry Nodes): n points scattered through the box, each drifting with vel (m/s) and
    its own slow wobble (m), wrapping round inside the box so they never thin out. Their places come from the scene's time, not from
    a simulation, so every frame renders alone and in any order (split renders, --settle), with motion blur. shape: 'ball' (dust,
    sawdust, spray) or 'flake' (a tumbling square: paper, petals, shavings). mat: a material key in X.M."""
    if mat == "Dust_Speck" and "Dust_Speck" not in X.M:
        X.shader("Dust_Speck", "#FFF6E6", lambda g: g.out("#FFF8EC", 0.5, emit="#FFF3DE", glow=0.04, spec=0.2), shadow=False)
    me = D.meshes.new(f"{name}_Motes")
    ob = X.obj(f"{name}_Motes", me, coll)
    lo, hi = (x0, y0, z0), (x1, y1, z1)

    def build(g, geo):
        t = X.V(g, g.node("GeometryNodeInputSceneTime").outputs["Seconds"])
        pts = g.node("GeometryNodePoints")
        pts.inputs["Count"].default_value = n
        rv = g.node("FunctionNodeRandomValue", data_type="FLOAT_VECTOR")
        _sock(rv, "Min", "VECTOR").default_value, _sock(rv, "Max", "VECTOR").default_value = lo, hi
        rv.inputs["Seed"].default_value = seed
        base = X.V(g, _sock(rv, "Value", "VECTOR", True))
        nz = g.node("ShaderNodeTexNoise", noise_dimensions="4D")
        g.put(nz.inputs["Vector"], g.vmath("SCALE", base, scale=0.7))
        g.put(nz.inputs["W"], t * swirl + seed * 0.37)
        wob = g.vmath("SCALE", g.vmath("SUBTRACT", X.V(g, nz.outputs["Color"]), (0.5, 0.5, 0.5)), scale=2.0 * wobble)
        p = g.vmath("ADD", g.vmath("ADD", base, g.vmath("SCALE", g.vec(*vel), scale=t)), wob)
        wr = g.node("ShaderNodeVectorMath", operation="WRAP")
        g.put(wr.inputs[0], p)
        wr.inputs[1].default_value, wr.inputs[2].default_value = hi, lo
        g.put(pts.inputs["Position"], wr.outputs[0])
        if shape == "flake":
            inst = g.node("GeometryNodeMeshGrid")
            inst.inputs["Size X"].default_value = inst.inputs["Size Y"].default_value = size
            inst.inputs["Vertices X"].default_value = inst.inputs["Vertices Y"].default_value = 2
        else:
            inst = g.node("GeometryNodeMeshIcoSphere")
            inst.inputs["Radius"].default_value, inst.inputs["Subdivisions"].default_value = size / 2, 1
        iop = g.node("GeometryNodeInstanceOnPoints")
        g.put(iop.inputs["Points"], pts.outputs[0])
        g.put(iop.inputs["Instance"], inst.outputs["Mesh"])
        rs = g.node("FunctionNodeRandomValue", data_type="FLOAT")
        _sock(rs, "Min", "VALUE").default_value, _sock(rs, "Max", "VALUE").default_value = 0.6, 1.5
        rs.inputs["Seed"].default_value = seed + 1
        g.put(iop.inputs["Scale"], _sock(rs, "Value", "VALUE", True))
        rr = g.node("FunctionNodeRandomValue", data_type="FLOAT_VECTOR")
        _sock(rr, "Min", "VECTOR").default_value, _sock(rr, "Max", "VECTOR").default_value = (0, 0, 0), (6.283, 6.283, 6.283)
        rr.inputs["Seed"].default_value = seed + 2
        g.put(iop.inputs["Rotation"], g.vmath("ADD", X.V(g, _sock(rr, "Value", "VECTOR", True)), g.vec(t * spin, t * spin * 0.7, 0.0)))
        sm = g.node("GeometryNodeSetMaterial")
        g.put(sm.inputs["Geometry"], iop.outputs["Instances"])
        sm.inputs["Material"].default_value = D.materials[X.M[mat]]
        return X.V(g, sm.outputs["Geometry"])
    X.geometry_nodes(ob, f"Motes_{name}", build)
    ob.visible_shadow = False
    ob["no_bevel"] = True
    return ob


def prototypes(name, obs):
    """A collection kept out of the scene, holding the shapes that scatter() and stream() copy (each at the origin)."""
    c = D.collections.get(name) or D.collections.new(name)
    for o in obs:
        for u in list(o.users_collection):
            u.objects.unlink(o)
        c.objects.link(o)
        o.location = (0.0, 0.0, 0.0)
    return c


def _pick(g, iop, protos, seed):
    """Instance on Points picks one shape of protos at random for each point."""
    ci = g.node("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = protos
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    g.put(iop.inputs["Instance"], ci.outputs[0])
    iop.inputs["Pick Instance"].default_value = True
    ri = g.node("FunctionNodeRandomValue", data_type="INT")
    _sock(ri, "Min", "INT").default_value, _sock(ri, "Max", "INT").default_value = 0, len(protos.objects) - 1
    ri.inputs["Seed"].default_value = seed
    g.put(iop.inputs["Instance Index"], _sock(ri, "Value", "INT", True))


def scatter(name, surface, protos, density=40.0, seed=1, scale=(0.9, 1.1), keep=True):
    """Procedural heaps and strewn things: copies of the shapes in protos spread over the mesh object surface (Geometry Nodes on it,
    density per square metre), each turned and scaled at random; keep shows the surface under them."""
    def build(g, geo):
        d = g.node("GeometryNodeDistributePointsOnFaces")
        g.put(d.inputs["Mesh"], geo)
        d.inputs["Density"].default_value, d.inputs["Seed"].default_value = density, seed
        iop = g.node("GeometryNodeInstanceOnPoints")
        g.put(iop.inputs["Points"], d.outputs["Points"])
        _pick(g, iop, protos, seed + 1)
        rr = g.node("FunctionNodeRandomValue", data_type="FLOAT_VECTOR")
        _sock(rr, "Min", "VECTOR").default_value, _sock(rr, "Max", "VECTOR").default_value = (0, 0, 0), (6.283, 6.283, 6.283)
        rr.inputs["Seed"].default_value = seed + 2
        g.put(iop.inputs["Rotation"], _sock(rr, "Value", "VECTOR", True))
        rs = g.node("FunctionNodeRandomValue", data_type="FLOAT")
        _sock(rs, "Min", "VALUE").default_value, _sock(rs, "Max", "VALUE").default_value = scale
        rs.inputs["Seed"].default_value = seed + 3
        g.put(iop.inputs["Scale"], _sock(rs, "Value", "VALUE", True))
        if not keep:
            return X.V(g, iop.outputs["Instances"])
        j = g.node("GeometryNodeJoinGeometry")
        g.nt.links.new(iop.outputs["Instances"], j.inputs[0])
        g.put(j.inputs[0], geo)
        return X.V(g, j.outputs[0])
    X.geometry_nodes(surface, f"Scatter_{name}", build)
    surface["no_bevel"] = True
    return surface


def stream(name, coll, a, b, c, protos, n=30, speed=0.35, seed=3, split=0.78, spin=9.0, scale=1.0):
    """Things on their way one after another, drawn by the GPU as instances: each runs from a down to b (a chute, a belt), then falls
    from b to c (into a bin), and starts again at a; speed is runs of the whole way per second, so n * speed of them pass any point
    each second. The places come from the scene time (no simulation, any frame renders alone). They roll about their own x (yo-yos)."""
    me = D.meshes.new(f"{name}_Agos")
    ob = X.obj(f"{name}_Agos", me, coll)
    A_, B_, C_ = Vector(a), Vector(b), Vector(c)
    head = math.atan2(B_.y - A_.y, B_.x - A_.x) + math.pi / 2

    def build(g, geo):
        t = X.V(g, g.node("GeometryNodeInputSceneTime").outputs["Seconds"])
        idx = X.V(g, g.node("GeometryNodeInputIndex").outputs[0])
        pts = g.node("GeometryNodePoints")
        pts.inputs["Count"].default_value = n
        u = g.fract(t * speed + idx * (1.0 / n))
        u1 = g.math("DIVIDE", u, split, clamp=True)
        u2 = g.math("DIVIDE", u - split, 1.0 - split, clamp=True)
        p = g.vmath("ADD", g.vmath("ADD", tuple(A_), g.vmath("SCALE", tuple(B_ - A_), scale=u1)),
                    g.vmath("SCALE", tuple(C_ - B_), scale=u2 * u2))
        g.put(pts.inputs["Position"], p)
        iop = g.node("GeometryNodeInstanceOnPoints")
        g.put(iop.inputs["Points"], pts.outputs[0])
        _pick(g, iop, protos, seed)
        g.put(iop.inputs["Rotation"], g.vec(t * spin + idx * 1.3, 0.0, head))
        iop.inputs["Scale"].default_value = (scale, scale, scale)
        return X.V(g, iop.outputs["Instances"])
    X.geometry_nodes(ob, f"Agos_{name}", build)
    ob["no_bevel"] = True
    return ob


def smoke(name, coll, src, wind=(-4.0, 0.0, 1.5), n=36, life=7.0, size=(0.8, 4.0), churn=1.2, color="#4E525A", seed=11):
    """Smoke from a funnel or a chimney, drawn by the GPU as instances: n puffs, each born at src (a point in the object's own space,
    so a parent can carry the whole column on a moving ship), carried by wind (m/s), churned by a slow noise (up to churn metres),
    swelling from size[0] to size[1] across its life (seconds) and melting away at the end. Places come from the scene time (no
    simulation), so any frame renders alone and in any order. The puffs are opaque soft balls: a see-through material would make
    EEVEE redraw its shadow maps on every sample."""
    key_ = f"Smoke_{color[1:]}"
    if key_ not in X.M:
        X.shader(key_, color, lambda g: g.out(g.mix(g.noise(g.coord("Object"), 1.6, 3.0, 0.6), color, "#9A9EA6"), 1.0, spec=0.08,
                                              sheen=0.8))
    me = D.meshes.new(f"{name}_Usok")
    ob = X.obj(f"{name}_Usok", me, coll)

    def build(g, geo):
        t = X.V(g, g.node("GeometryNodeInputSceneTime").outputs["Seconds"])
        idx = X.V(g, g.node("GeometryNodeInputIndex").outputs[0])
        pts = g.node("GeometryNodePoints")
        pts.inputs["Count"].default_value = n
        u = g.fract(t * (1.0 / life) + idx * (1.0 / n))
        nz = g.node("ShaderNodeTexNoise", noise_dimensions="4D")
        g.put(nz.inputs["Vector"], g.vec(idx * 1.37, idx * 0.61, 0.0))
        g.put(nz.inputs["W"], t * 0.22 + seed * 0.31)
        mess = g.vmath("SCALE", g.vmath("SUBTRACT", X.V(g, nz.outputs["Color"]), (0.5, 0.5, 0.5)), scale=u * (2.0 * churn))
        wn = g.node("ShaderNodeTexWhiteNoise", noise_dimensions="4D")      # each puff its own way off the line and its own size:
        g.put(wn.inputs["Vector"], g.vec(idx, idx * 0.5, 0.0))             # with the smooth noise alone neighbours move together
        g.put(wn.inputs["W"], float(seed))                                 # and the column reads as a string of beads
        rnd = X.V(g, wn.outputs["Color"])
        rx, ry, rz = rnd.xyz
        scatter = g.vmath("SCALE", g.vmath("SUBTRACT", rnd, (0.5, 0.5, 0.5)), scale=u * (2.4 * churn))
        p = g.vmath("ADD", g.vmath("ADD", g.vmath("ADD", tuple(src), g.vmath("SCALE", tuple(wind), scale=u * life)), mess), scatter)
        g.put(pts.inputs["Position"], p)
        ball = g.node("GeometryNodeMeshIcoSphere")
        ball.inputs["Radius"].default_value, ball.inputs["Subdivisions"].default_value = 0.5, 2
        iop = g.node("GeometryNodeInstanceOnPoints")
        g.put(iop.inputs["Points"], pts.outputs[0])
        g.put(iop.inputs["Instance"], ball.outputs["Mesh"])
        grow = (g.sqrt(u) * (size[1] - size[0]) + size[0]) * g.step(u, 0.0, 0.07) * g.step(u, 1.0, 0.72)
        grow = grow * (0.55 + 0.8 * rx)
        g.put(iop.inputs["Scale"], g.vec(grow * (0.8 + 0.4 * ry), grow * (0.7 + 0.3 * rz), grow * 0.8))
        g.put(iop.inputs["Rotation"], g.vec(idx * 2.1, idx * 0.7 + t * 0.15, idx * 1.3))
        sm = g.node("GeometryNodeSetMaterial")
        g.put(sm.inputs["Geometry"], iop.outputs["Instances"])
        sm.inputs["Material"].default_value = D.materials[X.M[key_]]
        return X.V(g, sm.outputs["Geometry"])
    X.geometry_nodes(ob, f"Usok_{name}", build)
    ob["no_bevel"] = True
    return ob
