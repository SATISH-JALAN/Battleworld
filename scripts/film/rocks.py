"""Eight broken stones in full detail, made once and kept. blender -b --factory-startup -P scripts/film/rocks.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

from stage import B, RAW

B.reset()
out = {}
for i, (seed, sq, planes, sub) in enumerate([(7, (1.2, 1.0, 0.8), 12, 6), (12, (1.0, 0.8, 1.15), 13, 6), (31, (1.45, 0.95, 0.5), 14, 6), (44, (0.95, 1.0, 0.72), 15, 6), (71, (1.3, 0.9, 0.62), 8, 5), (83, (1.0, 0.95, 0.8), 7, 5), (97, (1.5, 0.8, 0.45), 9, 5), (59, (0.9, 1.05, 0.7), 8, 5)]):
    o = B.rock_mesh(f"r{i}", seed, subdiv=sub, squash=sq, planes=planes)
    me = o.data
    P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", P)
    F = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", F)
    out[f"P{i}"], out[f"F{i}"] = P.reshape(-1, 3), F.reshape(-1, 3)
    B.log(i, len(me.vertices), np.ptp(out[f"P{i}"], axis=0).round(2))
np.savez(RAW / "rocks.npz", **out)
