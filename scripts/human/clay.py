"""Quick look at a shape in plain clay: blender -b --factory-startup -P scripts/human/clay.py -- meshes.npz out.jpg [views]

meshes.npz holds V0,F0,C0 (points, quads, one colour), V1,F1,C1 ... and `head` (centre x,y,z and size).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "blender"))
import bpy
import bwlib as B
import numpy as np
from mathutils import Vector

src, out, *views = B.script_args()
z = np.load(src)
B.reset()
B.use_gpu(20)
i = 0
while f"V{i}" in z:
    V, F = z[f"V{i}"], z[f"F{i}"]
    me = bpy.data.meshes.new("m")
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, F.shape[1], dtype=np.int32))
    me.update(calc_edges=True)
    me.validate()
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    o = bpy.data.objects.new("m", me)
    bpy.context.collection.objects.link(o)
    m = bpy.data.materials.new("c")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*z[f"C{i}"][:3], 1)
    b.inputs["Roughness"].default_value = 0.08 if len(z[f"C{i}"]) > 3 else 0.48
    me.materials.append(m)
    i += 1
sc = bpy.context.scene
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.36, 0.42, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
for loc, e, c, s in (((-2.6, -3.0, 3.4), 420, (1, 0.93, 0.85), 1.2), ((3.4, -1.2, 1.6), 90, (0.7, 0.82, 1), 2.5), ((1.0, 3.2, 3.6), 260, (0.85, 0.92, 1), 1.0)):
    h = Vector(z["head"][:3])
    L = bpy.data.lights.new("l", "AREA")
    L.energy, L.color, L.size = e, c, s
    o = bpy.data.objects.new("l", L)
    o.location = h + Vector(loc) - Vector((0, 0, 1.2))
    o.rotation_euler = (h - o.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
sc.view_settings.view_transform = "AgX"
h, r = Vector(z["head"][:3]), float(z["head"][3])
tmp = []
for v in views or ["front", "turn", "side", "body"]:
    d = {"front": (0, -1, 0.02), "turn": (0.72, -1, 0.06), "side": (1, -0.06, 0.02), "body": (0.35, -1, 0.05), "back": (-0.5, 1, 0.1), "low": (0.4, -1, -0.35), "high": (0.2, -1, 0.55), "bodyfront": (0, -1, 0.05)}[v]
    c, s = (Vector((0, 0, float(z["tall"]) / 2)), float(z["tall"]) * 0.62) if v in ("body", "back", "bodyfront") else (h, r)
    B.camera(c + Vector(d).normalized() * s * 5.4, c, 85)
    p = Path(out).with_name(f"_{v}.png")
    B.render(p, 640, 760)
    tmp.append(p)
import subprocess
subprocess.run(["python", "-c", "import sys,cv2,numpy as np; cv2.imwrite(sys.argv[1], np.hstack([cv2.imread(p) for p in sys.argv[2:]]), [1, 88])", str(out), *map(str, tmp)], env={k: v for k, v in __import__("os").environ.items() if not k.startswith("PYTHON")}, check=True)
for p in tmp:
    p.unlink()
