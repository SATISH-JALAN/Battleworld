"""Photographs a finished game model in desert light, straight from the file the app loads.

blender -b --factory-startup -P scripts/human/portrait.py -- hulk out.jpg [face turn side body back]
"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "blender"))
import bpy
import bwlib as B
import numpy as np
from mathutils import Vector

name, out, *views = B.script_args()
B.reset()
B.use_gpu(28)
bpy.context.scene.cycles.transparent_max_bounces = 48  # hair is many see-through layers; with too few its ends go black
src = name if name.endswith(".glb") else str(Path(__file__).resolve().parent.parent / "bake" / "raw" / "people" / name / f"{name}.glb")
bpy.ops.import_scene.gltf(filepath=src)
obs = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.vertices) > 100]
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for o in list(bpy.data.objects):
    if o.type == "MESH" and o not in obs:
        bpy.data.objects.remove(o)
for m in bpy.data.materials:
    if m.use_nodes and m.name.startswith("skin"):
        p = m.node_tree.nodes.get("Principled BSDF") or next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Metallic"].default_value = 0
        for l in list(m.node_tree.links):
            if l.to_socket == p.inputs["Metallic"]:
                m.node_tree.links.remove(l)
        p.inputs["Subsurface Weight"].default_value = 0.10
        p.inputs["Subsurface Radius"].default_value = (0.012, 0.005, 0.003)
        p.inputs["Subsurface Scale"].default_value = 1.0
P = np.vstack([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in obs])
lo, hi = P.min(0), P.max(0)
tall = float(hi[2])
bpy.ops.mesh.primitive_plane_add(size=400)
bpy.context.object.data.materials.append(B.rock_material("g", "#5a3020", "#8f5232", "#b0693f", "#9d5a38", 0.5))
B.sun_and_sky(elev=34, azim=-50, strength=4.2)
bpy.context.scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.22
bone = lambda n: arm.matrix_world @ arm.data.bones[n].head_local
eye = (bone("eyeL") + bone("eyeR")) / 2
r = (eye - bone("head")).length
c = Vector((0, eye.y + r * 0.35, eye.z - r * 0.10))
tmp = []
for v in views or ["face", "turn", "side", "body"]:
    d = {"face": (0.10, -1, 0.0), "turn": (0.75, -1, 0.06), "side": (1, -0.05, 0.0), "body": (0.45, -1, 0.05), "back": (-0.5, 1, 0.12), "low": (0.3, -1, -0.28), "wide": (0, -1, 0.05), "eyes": (0.18, -1, 0.02), "chest": (0.5, -1, 0.0)}[v]
    if v in ("body", "back", "wide"):
        B.camera(Vector((0, 0, tall * 0.5)) + Vector(d).normalized() * tall * 3.3, Vector((0, 0, tall * 0.5)), 88)
    elif v == "chest":
        B.camera(Vector((0, 0, tall * 0.72)) + Vector(d).normalized() * tall * 1.7, Vector((0, 0, tall * 0.72)), 88)
    elif v == "eyes":
        B.camera(eye + Vector(d).normalized() * r * 6.0, eye, 95)
    else:
        B.camera(c + Vector(d).normalized() * r * 9.5, c, 90)
    p = Path(out).with_name(f"_{Path(out).stem}_{v}.png")
    B.render(p, 640, 760)
    tmp.append(p)
subprocess.run(["python", "-c", "import sys,cv2,numpy as np; cv2.imwrite(sys.argv[1], np.hstack([cv2.imread(p) for p in sys.argv[2:]]), [1, 90])", str(out), *map(str, tmp)], env={k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}, check=True)
for p in tmp:
    p.unlink()
