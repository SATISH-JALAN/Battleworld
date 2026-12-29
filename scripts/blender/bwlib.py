"""Shared helpers for every Blender script in this project. All shapes are generated here, from code.

Run scripts like this:
  blender --background --factory-startup --python scripts/blender/test_rock.py
"""
import os
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, noise

ROOT = Path(__file__).resolve().parent.parent.parent
MODELS = ROOT / "public" / "assets" / "models"
TEXTURES = ROOT / "public" / "assets" / "textures"
IMAGES = ROOT / "docs" / "research" / "images"
for p in (MODELS, TEXTURES, IMAGES):
    p.mkdir(parents=True, exist_ok=True)


def held():
    """Megabytes this program has asked the computer for."""
    try:
        import ctypes as C
        q = (C.c_size_t * 10)(); C.cast(q, C.POINTER(C.c_uint32))[0] = 72
        f = C.WinDLL("kernel32").K32GetProcessMemoryInfo; f.argtypes = [C.c_void_p, C.c_void_p, C.c_uint32]
        return int(q[7] / 2**20) if f(C.c_void_p(-1), q, 72) else 0
    except (OSError, AttributeError):  # not on Windows
        return 0


def log(*a):
    print("[bw]", *a, *([f"({held()} MB)"] if os.environ.get("BW_MEM") else []), flush=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def use_gpu(samples=64):
    """Cycles on the graphics card when there is one, otherwise on the processor."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            on = [d for d in prefs.devices if d.type == kind]
            if on:
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = "GPU"
                log("rendering with", kind, on[0].name)
                return kind
        except Exception:
            continue
    log("rendering with CPU")
    return "CPU"


def mesh_from(name, verts, faces, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def select_only(*obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[-1]


def apply_mod(ob, kind, **kw):
    m = ob.modifiers.new(kind.lower(), kind)
    for k, v in kw.items():
        setattr(m, k, v)
    select_only(ob)
    bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


def ridged(p, octaves=5):
    a, f, s = 0.55, 1.0, 0.0
    for _ in range(octaves):
        n = 1.0 - abs(noise.noise(p * f))
        s += a * n * n
        a *= 0.5
        f *= 2.07
    return s


def rock_mesh(name, seed, subdiv=6, squash=(1, 1, 0.75), planes=11, strata=0.25):
    """A broken boulder: a ball cut by flat fracture planes, then layered and weathered."""
    rng = np.random.default_rng(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=1)
    ob = bpy.context.object
    ob.name = name
    off = Vector(rng.uniform(-50, 50, 3))
    cuts = []
    for _ in range(planes):
        d = rng.normal(size=3)
        d /= np.linalg.norm(d)
        cuts.append((Vector(d), float(rng.uniform(0.52, 0.86))))
    for v in ob.data.vertices:
        d = v.co.normalized()
        r = 1.0
        for n, h in cuts:
            c = d.dot(n)
            if c > 1e-3:
                # soft minimum keeps worn edges instead of razor cuts
                q = h / c
                k = 0.05
                t = max(0.0, min(1.0, 0.5 + 0.5 * (r - q) / k))
                r = r * (1 - t) + q * t - k * t * (1 - t)
        p = d * r
        big = noise.fractal(p * 1.3 + off, 1.0, 2.0, 4) * 0.10
        crack = (ridged(p * 2.4 + off) - 0.6) * 0.07
        lay = math.sin((p.z + 0.25 * noise.noise(p * 1.7 + off)) * 26.0) * 0.012 * strata * 4
        fine = noise.fractal(p * 14 + off, 0.9, 2.1, 5) * 0.018
        v.co = d * (r + big + crack + lay * (1 - abs(d.z)) + fine)
        v.co.x *= squash[0]
        v.co.y *= squash[1]
        v.co.z *= squash[2]
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.update()
    return ob


def node(nt, kind, loc=(0, 0), **kw):
    n = nt.nodes.new(kind)
    n.location = loc
    for k, v in kw.items():
        if k in n.inputs:
            n.inputs[k].default_value = v
        else:
            setattr(n, k, v)
    return n


def ramp(nt, stops, loc=(0, 0)):
    n = nt.nodes.new("ShaderNodeValToRGB")
    n.location = loc
    e = n.color_ramp.elements
    while len(e) < len(stops):
        e.new(0.5)
    for i, (pos, col) in enumerate(stops):
        e[i].position = pos
        e[i].color = (*col, 1)
    return n


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def rock_material(name="rock", dark="#4a2f25", mid="#94573a", light="#c79a72", dust="#b5653c", bump=0.35):
    """Weathered red sandstone: colour by layer, crevice and dust lying on top faces."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = node(nt, "ShaderNodeOutputMaterial", (900, 0))
    b = node(nt, "ShaderNodeBsdfPrincipled", (600, 0), Roughness=0.9)
    nt.links.new(b.outputs[0], out.inputs[0])
    co = node(nt, "ShaderNodeTexCoord", (-1200, 0))
    n1 = node(nt, "ShaderNodeTexNoise", (-900, 200), Scale=2.2, Detail=12.0, Roughness=0.62)
    n2 = node(nt, "ShaderNodeTexNoise", (-900, -100), Scale=34.0, Detail=10.0, Roughness=0.7)
    for n in (n1, n2):
        nt.links.new(co.outputs["Object"], n.inputs["Vector"])
    r1 = ramp(nt, [(0.28, srgb(dark)), (0.5, srgb(mid)), (0.72, srgb(light))], (-650, 200))
    nt.links.new(n1.outputs[0], r1.inputs[0])
    r2 = ramp(nt, [(0.3, (0.45, 0.45, 0.45)), (0.7, (1.25, 1.2, 1.15))], (-650, -100))
    nt.links.new(n2.outputs[0], r2.inputs[0])
    mul = node(nt, "ShaderNodeMix", (-350, 100), data_type="RGBA", blend_type="MULTIPLY")
    mul.inputs["Factor"].default_value = 0.85
    nt.links.new(r1.outputs[0], mul.inputs["A"])
    nt.links.new(r2.outputs[0], mul.inputs["B"])
    geo = node(nt, "ShaderNodeNewGeometry", (-900, -400))
    cav = ramp(nt, [(0.42, (0.25, 0.22, 0.2)), (0.5, (1, 1, 1)), (0.6, (1.3, 1.25, 1.2))], (-650, -400))
    nt.links.new(geo.outputs["Pointiness"], cav.inputs[0])
    m2 = node(nt, "ShaderNodeMix", (-100, 50), data_type="RGBA", blend_type="MULTIPLY")
    m2.inputs["Factor"].default_value = 0.9
    nt.links.new(mul.outputs["Result"], m2.inputs["A"])
    nt.links.new(cav.outputs[0], m2.inputs["B"])
    sep = node(nt, "ShaderNodeSeparateXYZ", (-650, -650))
    nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    up = ramp(nt, [(0.62, (0, 0, 0)), (0.95, (0.75, 0.75, 0.75))], (-400, -650))
    nt.links.new(sep.outputs["Z"], up.inputs[0])
    m3 = node(nt, "ShaderNodeMix", (200, 50), data_type="RGBA")
    nt.links.new(up.outputs[0], m3.inputs["Factor"])
    nt.links.new(m2.outputs["Result"], m3.inputs["A"])
    m3.inputs["B"].default_value = (*srgb(dust), 1)
    nt.links.new(m3.outputs["Result"], b.inputs["Base Color"])
    bp = node(nt, "ShaderNodeBump", (300, -300), Strength=bump, Distance=0.03)
    nt.links.new(n2.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def sun_and_sky(elev=24, azim=-125, strength=3.6):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    try:
        sky.sun_elevation = math.radians(elev)
        sky.sun_rotation = math.radians(azim)
        sky.sun_disc = False
    except Exception as e:
        log("sky settings skipped:", e)
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.12
    li = bpy.data.lights.new("sun", "SUN")
    li.energy = strength
    li.angle = math.radians(0.6)
    li.color = (1.0, 0.86, 0.68)
    o = bpy.data.objects.new("sun", li)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (math.radians(90 - elev), 0, math.radians(azim + 180))
    return o


def camera(loc, target, lens=50):
    c = bpy.data.cameras.new("cam")
    c.lens = lens
    o = bpy.data.objects.new("cam", c)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o
    return o


def render(path, w=1280, h=720, look="AgX - Medium High Contrast", exposure=0.0, transparent=False):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = look
    except Exception:
        pass
    sc.view_settings.exposure = exposure
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    log("wrote", path)


def export_glb(path, obs, **kw):
    select_only(*obs)
    args = dict(filepath=str(path), export_format="GLB", use_selection=True, export_apply=True, export_yup=True)
    args.update(kw)
    bpy.ops.export_scene.gltf(**args)
    log("wrote", path, Path(path).stat().st_size // 1024, "KB")


def script_args():
    return sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
