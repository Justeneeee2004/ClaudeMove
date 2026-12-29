"""ilaw.py: the light of the shop and the render settings. Afternoon sun comes in from the street through door and window; the tubes
over the mirrors fill the faces from the front."""
import math

import bpy
from mathutils import Vector

import kit as X

D = bpy.data


def lamp(sc, name, kind, loc, aim, energy, color, size=.5, size_y=None, spread=None):
    l = D.lights.new(name, kind); l.energy, l.color = energy, color
    if kind == "AREA":
        l.shape = "RECTANGLE" if size_y else "DISK"; l.size = size
        if size_y: l.size_y = size_y
        if spread: l.spread = math.radians(spread)
    o = D.objects.new(name, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o


def light(sc, sun=6.5, el=16.0, az=-66.0, key=1.7, sky=.20):
    """Late afternoon: a low golden sun through door and window (rim light), the tube over the left mirror as the key light. No haze: the
    air of the first version cost more than everything else in the picture together."""
    w = D.worlds.new("Langit"); sc.world = w; g = X.G(w.node_tree)
    for n in list(w.node_tree.nodes): w.node_tree.nodes.remove(n)
    n = g.node("ShaderNodeTexSky", sky_type="MULTIPLE_SCATTERING"); n.sun_elevation, n.sun_rotation, n.sun_disc = math.radians(el), math.radians(90 - az), False
    n.aerosol_density = 1.8; b = g.node("ShaderNodeBackground"); w.node_tree.links.new(n.outputs[0], b.inputs[0]); b.inputs[1].default_value = sky
    o = g.node("ShaderNodeOutputWorld"); w.node_tree.links.new(b.outputs[0], o.inputs[0])
    d = Vector((math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    s = D.lights.new("Araw", "SUN"); s.energy, s.color, s.angle = sun, (1, .70, .42), math.radians(1.0); so = D.objects.new("Araw", s); sc.collection.objects.link(so); so.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    lamp(sc, "Salamin_ilaw", "AREA", (-1.15, 4.02, 2.24), (.05, 2.35, 1.22), 45 * key, (1, .965, .92), 1.35, .30)       # key: the tube over the left mirror
    lamp(sc, "Salamin_ilaw_2", "AREA", (1.05, 4.02, 2.24), (.05, 2.35, 1.22), 8 * key, (.86, .93, 1), 1.35, .30)     # the other tube is weak and cool
    lamp(sc, "Bintana_ilaw", "AREA", (-1.0, .10, 1.55), (-.4, 2.5, 1.0), 2, (.98, .84, .66), 1.8, 1.0)                  # sky light from window and door
    lamp(sc, "Pinto_ilaw", "AREA", (1.14, .10, 1.2), (.4, 2.5, 1.0), 2, (1, .84, .64), 1.0, 1.9)
    f = lamp(sc, "Salamin_talbog", "AREA", (0, 4.06, 1.30), (.05, 2.4, 1.30), 8 * key, (1, .95, .90), 2.2, .9); f.data.specular_factor = .0                 # what the mirrors throw back at the faces


ROOM, STREET = (-2.38, .02, .02, 2.38, 4.18, 2.78), (-2.38, -3.3, .02, 2.38, -.10, 2.78)


def bounce(sc, hide=(), boxes=((ROOM, (14, 12, 8)), (STREET, (10, 8, 7))), eye=(0, 2.2, 1.55), samples=1024):
    """Light that bounces through the room (baked once: the set and its lamps stand still) and a mirror image of the room for shiny
    things. Without them everything indoors reflects the open sky: milky eyes, grey skin. hide: objects that move (people, props).
    One box for the room and one for the street before the door: a single box over both leaks sunlight through the wall."""
    for o in hide: o.hide_probe_volume = o.hide_probe_sphere = True
    for i, (box, res) in enumerate(boxes):                                                   # the outer samples stand 5 cm off the walls: outside the outer samples EEVEE falls back to the open sky (blue feet, a flat pale floor)
        lo, hi = [box[k] + .03 for k in range(3)], [box[k + 3] - .03 for k in range(3)]; cell = [(hi[k] - lo[k]) / (res[k] - 1) for k in range(3)]
        c = Vector([(lo[k] + hi[k]) / 2 for k in range(3)]); h = [(hi[k] - lo[k] + cell[k]) / 2 for k in range(3)]
        p = D.lightprobes.new(f"Talbog_{i}", "VOLUME"); p.normal_bias = .32; p.resolution_x, p.resolution_y, p.resolution_z = res; p.bake_samples, p.surfel_density, p.capture_world, p.capture_indirect, p.capture_emission = samples, 18, True, True, True
        v = D.objects.new(f"Talbog_{i}", p); sc.collection.objects.link(v); v.location, v.scale = c, h
    box = boxes[0][0]; q = D.lightprobes.new("Salamin_ng_silid", "SPHERE"); q.influence_type, q.influence_distance, q.falloff, q.clip_start, q.clip_end = "BOX", 1.0, .02, .05, 60; q.use_custom_parallax, q.parallax_type, q.parallax_distance = True, "BOX", 1.0
    s = D.objects.new("Salamin_ng_silid", q); sc.collection.objects.link(s); s.location = eye; s.scale = [max(eye[i] - box[i], box[i + 3] - eye[i]) for i in range(3)]; sc.eevee.gi_cubemap_resolution = "256"
    bpy.context.view_layer.update(); print("bounce", bpy.ops.object.lightprobe_cache_bake(subset="ALL"), flush=True)


def engine(sc, w, h, samples=48, cycles=False):
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.engine = "CYCLES" if cycles else "BLENDER_EEVEE"
    if cycles:
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
        for d in p.devices: d.use = d.type == "METAL"
        sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "GPU", samples, True
    e = sc.eevee; e.taa_render_samples = samples; e.use_raytracing = False; e.ray_tracing_options.resolution_scale = "2"; e.ray_tracing_options.screen_trace_quality = .5; e.use_fast_gi = False; e.use_volumetric_shadows = False; e.volumetric_tile_size = "8"; e.volumetric_samples = 64; e.shadow_pool_size = "1024"; e.shadow_ray_count = 1; e.shadow_step_count = 6
    e.use_volume_custom_range = True; e.volumetric_start, e.volumetric_end, e.volumetric_sample_distribution = .1, 26, .6; sc.render.image_settings.file_format = "PNG"
    v = sc.view_settings; v.view_transform, v.look, v.exposure = "Khronos PBR Neutral", "None", -.10
