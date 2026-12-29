"""Blender's part: cloth falls over the body, hard pieces get thickness, and soft shadows are worked out.

blender -b --factory-startup -P scripts/human/wear.py -- folder      reads folder/pieces.npz, writes folder/worn.npz and folder/ao.npy
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "blender"))
import bpy
import bwlib as B
import numpy as np

tmp = Path(B.script_args()[0])
z = np.load(tmp / "pieces.npz")
info = json.loads(str(z["info"]))
B.reset()
B.use_gpu(24)
t0 = last = time.time()


def tick(what):
    global last
    now = time.time()
    B.log(f"  {what} {now - last:.1f} s")
    last = now


def make(name, V, F):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", np.asarray(F, np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, F.shape[1], dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def read(o):
    me = o.data
    V = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    n = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_total", n)
    L = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", L)
    return V.reshape(-1, 3), n, L


body = make("body", z["BV"], z["BF"])
frames = max([p.get("frames", 0) for p in info] + [0])
sc = bpy.context.scene
obs = []
for i, p in enumerate(info):
    o = make(p["name"], z[f"V{i}"], z[f"F{i}"])
    obs.append(o)
    if p.get("frames"):
        c = o.modifiers.new("cloth", "CLOTH")
        s, k = c.settings, c.collision_settings
        s.quality = p.get("quality", 7)
        s.mass = p.get("mass", 0.35)
        s.tension_stiffness = s.compression_stiffness = p.get("stiff", 14)
        s.shear_stiffness = p.get("shear", 5)
        s.bending_stiffness = p.get("bend", 0.5)
        s.tension_damping = s.compression_damping = 6
        s.air_damping = 2.0
        s.shrink_min = -p.get("slack", 0.0)
        k.distance_min = p.get("gap", 0.008)
        k.collision_quality = 3
        k.use_self_collision = p.get("self", False)
        k.self_distance_min = 0.008
        if f"P{i}" in z:
            g = o.vertex_groups.new(name="pin")
            for v, w in enumerate(z[f"P{i}"]):
                if w > 0.01:
                    g.add([v], float(w), "REPLACE")
            s.vertex_group_mass = "pin"
        c.point_cache.frame_end = frames + 1
if frames:
    B.select_only(body)
    m = body.modifiers.new("hit", "COLLISION")
    body.collision.thickness_outer = 0.006
    body.collision.thickness_inner = 0.05
    body.collision.cloth_friction = 12
    sc.frame_end = frames + 1
    for f in range(1, frames + 2):
        sc.frame_set(f)
    tick(f"cloth fell for {frames} steps")
for o, p in zip(obs, info):
    if p.get("frames"):
        B.select_only(o)
        bpy.ops.object.modifier_apply(modifier="cloth")
        if p.get("frames"):
            B.apply_mod(o, "SMOOTH", factor=0.4, iterations=2)
    if p.get("fine"):
        B.apply_mod(o, "SUBSURF", levels=p["fine"], render_levels=p["fine"])
    if p.get("thick"):
        p["layer"] = len(o.data.polygons)
        B.apply_mod(o, "SOLIDIFY", thickness=p["thick"], offset=1.0, use_rim=True)
        if p.get("round"):
            B.apply_mod(o, "BEVEL", width=p["round"], segments=2, limit_method="ANGLE", angle_limit=math.radians(50))
    o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool))
if frames:
    body.modifiers.clear()
tick("finish pieces")

# soft shadows, for the skin and for everything worn
w = bpy.data.worlds.new("w")
sc.world = w
w.light_settings.distance = 0.6
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
mat = bpy.data.materials.new("m")
sc.render.bake.target = "VERTEX_COLORS"
out = {}
for o in [body, *obs]:
    o.data.materials.append(mat)
    o.data.color_attributes.new("ao", "FLOAT_COLOR", "POINT")
hangs = {o.name for o, p in zip(obs, info) if p["name"].split(".")[0] in ("cape", "cloak", "hood")}  # these move away from what they hang on: the shadow of an arm at rest must not stay printed on them
for o in [body, *obs]:
    for q in [body, *obs]:
        q.hide_render = o.name in hangs and q is not o
    B.select_only(o)
    bpy.ops.object.bake(type="AO")
    a = np.empty(len(o.data.vertices) * 4, np.float32)
    o.data.color_attributes["ao"].data.foreach_get("color", a)
    out[o.name] = a.reshape(-1, 4)[:, 0]
np.save(tmp / "ao.npy", out["body"])
tick("soft shadows")


def one_layer(o, n, rings=2):
    """Takes away the hidden inside of thick cloth, which would poke out when the figure moves. A little stays at the edges."""
    me = o.data
    c, N = (np.empty(len(me.polygons) * 3, np.float32) for _ in range(2))
    me.polygons.foreach_get("center", c), me.polygons.foreach_get("normal", N)
    c, N = c.reshape(-1, 3), N.reshape(-1, 3)
    pick = np.linspace(0, n - 1, min(n, 400)).astype(int)
    away = lambda at: np.mean([skin_tree.find(p)[2] for p in at])
    first = away(c[pick]) > away(c[n + pick])  # which of the two layers is the outer one: the one further from the skin
    inside = np.zeros(len(c), bool)
    inside[n:2 * n] = first
    inside[:n] = not first
    _, k, L = read(o)
    face = np.repeat(np.arange(len(k)), k)
    keep = np.zeros(len(me.vertices), bool)
    keep[L[face >= 2 * n]] = True
    for _ in range(rings):
        hit = np.zeros(len(k), bool)
        np.logical_or.at(hit, face, keep[L])
        keep[L[hit[face]]] = True
    whole = np.ones(len(k), bool)
    np.logical_and.at(whole, face, keep[L])
    import bmesh
    m = bmesh.new()
    m.from_mesh(me)
    m.faces.ensure_lookup_table()
    bmesh.ops.delete(m, geom=[m.faces[i] for i in np.flatnonzero(inside & ~whole)], context="FACES")
    m.to_mesh(me)
    m.free()


from mathutils import kdtree
skin_tree = kdtree.KDTree(len(z["BV"]))
for i, v in enumerate(z["BV"]):
    skin_tree.insert(v, i)
skin_tree.balance()
res = {}
for i, (o, p) in enumerate(zip(obs, info)):
    if p.get("layer") and not p.get("round") and not p.get("both"):
        one_layer(o, p["layer"])
    V, n, L = read(o)
    a = np.empty(len(V) * 4, np.float32)
    o.data.color_attributes["ao"].data.foreach_get("color", a)
    res[f"V{i}"], res[f"n{i}"], res[f"L{i}"], res[f"A{i}"] = V, n, L, a.reshape(-1, 4)[:, 0]
    o.data.color_attributes.remove(o.data.color_attributes["ao"])
    B.apply_mod(o, "TRIANGULATE")
    if len(o.data.polygons) > p["tris"]:
        B.apply_mod(o, "DECIMATE", ratio=p["tris"] / len(o.data.polygons))
    o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool))
    B.select_only(o)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=0.0, area_weight=0.6)
    bpy.ops.object.mode_set(mode="OBJECT")
# pieces that share a picture are packed together
for spot in dict.fromkeys(p["spot"] for p in info):
    group = [o for o, p in zip(obs, info) if p["spot"] == spot]
    B.select_only(*group)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=0.004, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
for i, o in enumerate(obs):
    me = o.data
    V, n, L = read(o)
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers.active.data.foreach_get("uv", uv)
    N = np.empty(len(me.loops) * 3, np.float32)
    me.loops.foreach_get("normal", N)
    res |= {f"lv{i}": V, f"lt{i}": L.reshape(-1, 3), f"lu{i}": uv.reshape(-1, 3, 2), f"ln{i}": N.reshape(-1, 3, 3)}
    B.log(" ", o.name, len(res[f"V{i}"]), "fine points,", len(me.polygons), "triangles")
np.savez(tmp / "worn.npz", **res)
tick("unwrap")
B.log("worn in", round(time.time() - t0, 1), "s")
