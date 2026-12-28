"""Checks that Blender works on this computer: builds a rock from code, renders it and exports it.

  blender --background --factory-startup --python scripts/blender/test_rock.py

Writes docs/research/images/test_rock.png and test_rock.glb next to it.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import bwlib as B

t = time.time()
B.reset()
B.use_gpu(160)
mat = B.rock_material()

main = B.rock_mesh("rock", 7, subdiv=7, squash=(1.25, 1.0, 0.85))
main.data.materials.append(mat)
main.location = (0, 0, 0.45)
for i, (x, y, s) in enumerate([(-1.9, 0.5, 0.42), (1.8, -0.55, 0.3), (1.35, 1.1, 0.5), (-1.2, -1.0, 0.16), (0.5, -1.35, 0.11), (2.3, 0.4, 0.14)]):
    o = B.rock_mesh(f"small{i}", 20 + i, subdiv=5)
    o.data.materials.append(mat)
    o.scale = (s, s, s)
    o.location = (x, y, s * 0.35)
    o.rotation_euler = (0, 0, i * 1.7)

# ground: a displaced sheet of the same dust
import numpy as np
from mathutils import Vector, noise

n, w = 260, 14.0
g = np.linspace(-w / 2, w / 2, n)
V = [(x, y, 0.10 * noise.fractal(Vector((x * 0.5, y * 0.5, 3)), 1, 2, 5) + 0.012 * noise.fractal(Vector((x * 6, y * 6, 9)), 0.8, 2, 4)) for y in g for x in g]
F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]
ground = B.mesh_from("ground", V, F)
ground.data.materials.append(B.rock_material("ground", dark="#7a4128", mid="#a65a36", light="#c07a4c", dust="#b1623b", bump=0.6))

B.sun_and_sky()
cam = B.camera((3.6, -4.6, 1.7), (0.05, 0, 0.45), 52)
cam.data.dof.use_dof = True
cam.data.dof.focus_object = main
cam.data.dof.aperture_fstop = 4.0
B.render(B.IMAGES / "test_rock.png", 1280, 720)
B.apply_mod(main, "DECIMATE", ratio=0.02)
B.export_glb(B.IMAGES / "test_rock.glb", [main])
B.log("done in", round(time.time() - t, 1), "s with Blender", bpy.app.version_string)
