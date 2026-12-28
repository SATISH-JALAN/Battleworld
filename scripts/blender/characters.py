"""Turns sculpts into game models: fewer triangles, detail copied into pictures, a skeleton, and a portrait to check.

First: python scripts/sculpt/make.py [names]
Then:  blender -b --factory-startup -P scripts/blender/characters.py -- [names]
"""
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import bwlib as B
import numpy as np
from mathutils import Vector

RAW = B.ROOT / "scripts/bake/raw/cast"


def mesh(name, v, q):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel())
    me.loops.add(len(q) * 4)
    me.loops.foreach_set("vertex_index", np.asarray(q, np.int32).ravel())
    me.polygons.add(len(q))
    me.polygons.foreach_set("loop_start", np.arange(0, len(q) * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(q), bool))
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def weights(o, J, bones, v=None, part=None, firm=None):
    """Each point follows the bones it is close to, compared with how thick the body is there."""
    n = len(o.data.vertices)
    P = np.empty(n * 3, np.float32)
    o.data.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    D = []
    for _, a, b, _ in bones:
        a, b = np.array(J[a]), np.array(J[b])
        d = b - a
        t = np.clip((P - a) @ d / (d @ d), 0, 1)
        D.append(np.linalg.norm(P - a - t[:, None] * d, axis=1))
    D = np.stack(D, 1)
    # the wrong side's limbs never pull
    for i, (k, *_) in enumerate(bones):
        if k[-1] in "LR":
            D[(P[:, 0] < 0) if k[-1] == "L" else (P[:, 0] > 0), i] *= 3
    W = 1 / (D + 0.012) ** 5
    W /= W.sum(1, keepdims=True)
    hard, hold = W.copy(), np.zeros(n)
    if part is not None and part.any():
        from mathutils import kdtree
        tree = kdtree.KDTree(len(v))
        for i, p in enumerate(v):
            tree.insert(p, i)
        tree.balance()
        near = np.array([tree.find(p)[1] for p in P])
        names = [k for k, *_ in bones]
        for k, bone in ((1, "head"), (2, "jaw")):
            hit = part[near] == k
            hard[hit] = 0
            hard[hit, names.index(bone)] = 1
            hold[hit] = firm[near[hit]]
        W = np.where(hold[:, None] > 0, hard, W)
    E = np.empty(len(o.data.edges) * 2, np.int32)
    o.data.edges.foreach_get("vertices", E)
    E = E.reshape(-1, 2)
    deg = np.bincount(E.ravel(), minlength=n)[:, None]
    for _ in range(10):
        S = np.zeros_like(W)
        np.add.at(S, E[:, 0], W[E[:, 1]])
        np.add.at(S, E[:, 1], W[E[:, 0]])
        W = W * 0.4 + S / np.maximum(deg, 1) * 0.6
    W = W * (1 - hold[:, None]) + hard * hold[:, None]
    keep = np.argsort(-W, 1)[:, :4]
    for i, (k, *_) in enumerate(bones):
        g = o.vertex_groups.new(name=k)
        for v in np.nonzero((keep == i).any(1) & (W[:, i] > 0.02))[0]:
            g.add([int(v)], float(W[v, i]), "REPLACE")
    B.select_only(o)
    bpy.ops.object.vertex_group_normalize_all(lock_active=False)


def grow(P, head, back=False, by=2.1):
    """Swells the head while triangles and picture space are shared out, so faces get more of both."""
    c, R = np.array(head[:3]), head[3] * 1.35
    d = np.linalg.norm(P - c, axis=1)
    x = np.linspace(0, R, 2000)
    t = 1 - x / R
    f = x * (1 + (by - 1) * t * t * (3 - 2 * t))
    n = np.interp(d, f, x) if back else np.interp(d, x, f)
    n = np.where(d >= R, d, n)
    return c + (P - c) * (n / np.maximum(d, 1e-9))[:, None]


def move(o, head, back):
    P = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get("co", P)
    o.data.vertices.foreach_set("co", grow(P.reshape(-1, 3), head, back).astype(np.float32).ravel())
    o.data.update()


def rig(J, bones):
    bpy.ops.object.armature_add(enter_editmode=True)
    arm = bpy.context.object
    arm.name = "rig"
    eb = arm.data.edit_bones
    eb.remove(eb[0])
    for n, a, b, p in bones:
        e = eb.new(n)
        e.head, e.tail = J[a], J[b]
        if p:
            e.parent = eb[p]
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm


def bake(name, low, px):
    """Hands the light model to transfer.py, which copies the sculpt's detail into three pictures."""
    me = low.data
    me.calc_tangents()
    n = len(me.loops)
    get = lambda src, key, k: (lambda a: (src.foreach_get(key, a), a.reshape(-1, k))[1])(np.empty(len(src) * k, np.float32))
    vi = np.empty(n, np.int32)
    me.loops.foreach_get("vertex_index", vi)
    T = np.concatenate([get(me.loops, "tangent", 3), get(me.loops, "bitangent_sign", 1)], 1)
    tmp = RAW / name
    tmp.mkdir(exist_ok=True)
    np.savez(tmp / "low.npz", px=px, P=get(me.vertices, "co", 3)[vi].reshape(-1, 3, 3), N=get(me.loops, "normal", 3).reshape(-1, 3, 3), T=T.reshape(-1, 3, 4), UV=get(me.uv_layers.active.data, "uv", 2).reshape(-1, 3, 2))
    me.free_tangents()
    r = subprocess.run(["python", str(B.ROOT / "scripts/sculpt/transfer.py"), str(tmp / "low.npz"), str(RAW / f"{name}.npz"), str(tmp)], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if not k.startswith("PYTHON")})
    B.log(" ", (r.stdout + r.stderr[-1500:]).strip())
    r.check_returncode()
    m = bpy.data.materials.new("cast")
    m.use_nodes = True
    me.materials.append(m)
    lt = m.node_tree
    bs = lt.nodes["Principled BSDF"]
    pic = {}
    for k in ("col", "orm", "nrm"):
        im = bpy.data.images.load(str(tmp / f"{k}.png"))
        im.name = f"body_{k}"
        im.colorspace_settings.name = "sRGB" if k == "col" else "Non-Color"
        pic[k] = lt.nodes.new("ShaderNodeTexImage")
        pic[k].image = im
    sep, nm = lt.nodes.new("ShaderNodeSeparateColor"), lt.nodes.new("ShaderNodeNormalMap")
    lt.links.new(pic["col"].outputs[0], bs.inputs["Base Color"])
    lt.links.new(pic["orm"].outputs[0], sep.inputs[0])
    lt.links.new(sep.outputs[1], bs.inputs["Roughness"])
    lt.links.new(sep.outputs[2], bs.inputs["Metallic"])
    lt.links.new(pic["nrm"].outputs[0], nm.inputs["Color"])
    lt.links.new(nm.outputs[0], bs.inputs["Normal"])
    return m, sep, bs


def portrait(name, low, m, sep, bs, J):
    """Renders the light model, as the app will use it, in desert light."""
    lt = m.node_tree
    step = lt.nodes.new("ShaderNodeMath")
    step.operation, step.inputs[1].default_value = "GREATER_THAN", 0.75
    lt.links.new(sep.outputs[2], step.inputs[0])
    lt.links.new(step.outputs[0], bs.inputs["Metallic"])
    v = np.empty(len(low.data.vertices) * 3, np.float32)
    low.data.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    lo, hi = v.min(0), v.max(0)
    size, mid = float((hi - lo).max()), (lo + hi) / 2
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, max(0.0, float(lo[2])) if name not in ("sea_giant",) else 0))
    bpy.context.object.data.materials.append(B.rock_material("g", "#5a3020", "#8f5232", "#b0693f", "#9d5a38", 0.5))
    B.sun_and_sky(elev=34, azim=-52, strength=4.2)
    bpy.context.scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.20
    sc = bpy.context.scene
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    d = Vector((0.72, -1.0, 0.16)).normalized()
    c = Vector(mid)
    B.camera(c + d * size * 2.35, c, 62)
    B.render(B.IMAGES / f"cast_{name}.png", 560, 640)
    h = Vector(J.get("head", J.get("neck")))
    n = Vector(J.get("crown", J.get("nose", J.get("tip", J["head"]))))
    c, r = (h + n) / 2, max(0.34, (h - n).length * 1.15) if name not in ("worm",) else 1.0
    B.camera(c + Vector((0.55, -1.0, 0.10)).normalized() * r * 5.2, c, 70)
    B.render(B.IMAGES / f"cast_{name}_face.png", 560, 640)


def tick(what):
    global last
    now = time.time()
    B.log(f"  {what} {now - last:.1f} s")
    last = now


for name in B.script_args():
    t = last = time.time()
    f = np.load(RAW / f"{name}.npz")
    info = json.loads(str(f["info"]))
    J, bones = info["joints"], info["bones"]
    B.reset()
    B.use_gpu(32)
    low = mesh(name, f["v"], f["q"])
    tick("load")
    move(low, info["head"], False)
    B.apply_mod(low, "TRIANGULATE")
    B.apply_mod(low, "DECIMATE", ratio=min(1.0, info["tris"] / len(low.data.polygons)))
    low.data.polygons.foreach_set("use_smooth", np.ones(len(low.data.polygons), bool))
    tick("fewer triangles")
    B.select_only(low)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(74), island_margin=0.0, area_weight=0.6)
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=0.0022, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    move(low, info["head"], True)
    tick("unwrap")
    m, sep, bs = bake(name, low, info["px"])
    tick("copy detail")
    weights(low, J, bones, f["v"], f["part"] if "part" in f else None, f["firm"] if "firm" in f else None)
    arm = rig(J, bones)
    low.parent = arm
    tick("skeleton")
    low.modifiers.new("rig", "ARMATURE").object = arm
    low.name = low.data.name = "body"
    # scripts/bake/pack_people.mjs makes the laptop and phone versions from this
    B.export_glb(RAW / name / f"{name}.glb", [low, arm], export_apply=False, export_skins=True, export_animations=False, export_image_format="WEBP", export_image_quality=84)
    B.log(name, len(low.data.polygons), "triangles", round(time.time() - t, 1), "s")
    portrait(name, low, m, sep, bs, J)
    tick("portrait")
    B.log(name, "done", round(time.time() - t, 1), "s")
