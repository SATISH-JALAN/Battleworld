"""Sculpts figures and saves them for Blender: a fine version to copy detail from and a coarse one to build on.

python scripts/sculpt/make.py [names], then blender -b -P scripts/blender/characters.py -- [names]
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

import cast
from sdf import BONE, CLOTH, EYE, LEATHER, METAL, SKIN, WOOD, sculpt

OUT = Path(__file__).resolve().parent.parent / "bake" / "raw" / "cast"
OUT.mkdir(parents=True, exist_ok=True)
ROUGH = {SKIN: 0.62, CLOTH: 0.95, LEATHER: 0.66, METAL: 0.42, EYE: 0.12, BONE: 0.48, WOOD: 0.80}

for name in sys.argv[1:] or cast.CAST:
    t = time.time()
    m, (fine, coarse, tris, px) = cast.CAST[name](), cast.SIZE[name]
    V, Q, W, N, A = sculpt(m["clay"], fine / 1000, m["relief"])
    C = np.clip(m["paint"](V, N, A, W), 0, 1)
    rough = np.array([ROUGH[g] for g in range(7)])[W]
    if "dry" in m:  # old hide is dull; only the mouth stays wet
        rough = rough + m["dry"](V, W)
    n = cast.noise_at(V, 26.0 / m.get("scale", 1), 91, 3)
    # packed the way glTF wants it: shade, roughness, then metal (1), living skin (a half) or neither (0)
    orm = np.stack([A[:, 0] ** 0.6 * (0.25 + 0.75 * A[:, 1]), np.clip(rough + (n - 0.5) * 0.35, 0.05, 1), np.where(W == METAL, 1.0, np.where(W == SKIN, 0.5, 0.0))], 1)
    if "coat" in m:  # a furry creature has no metal: that place holds how long the hair is instead
        orm[:, 2] = m["coat"](V, N, W)
    v2, q2, *_ = sculpt(m["clay"], coarse / 1000, [0, 60, 0, 0, m["relief"][4]])
    J = {k: list(map(float, v)) for k, v in cast.both_sides(m["joints"]).items()}
    part, firm = np.zeros(len(v2), np.uint8), np.zeros(len(v2), np.float32)
    if "mouth" in m:  # every tooth belongs to the jaw it grows from: spread outward from the points that are sure
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import dijkstra
        seed, firm = m["mouth"](v2)
        e = np.vstack([q2[:, [0, 1]], q2[:, [1, 2]], q2[:, [2, 3]], q2[:, [3, 0]]])
        g = coo_matrix((np.linalg.norm(v2[e[:, 0]] - v2[e[:, 1]], axis=1) + 1e-6, (e[:, 0], e[:, 1])), (len(v2), len(v2))).tocsr()
        _, _, src = dijkstra(g, directed=False, indices=np.flatnonzero(seed), min_only=True, return_predecessors=True)
        part = np.where(src >= 0, seed[np.maximum(src, 0)], 3).astype(np.uint8)
        print("  jaws:", *(int((part == k).sum()) for k in (1, 2, 3)), "points above, below, elsewhere")
    np.savez(OUT / f"{name}.npz", part=part, firm=firm.astype(np.float32), V=V, Q=Q, C=C.astype(np.float32), O=orm.astype(np.float32), v=v2, q=q2, info=json.dumps(dict(tris=tris, px=px, joints=J, bones=cast.RIG[name], fine=fine / 1000, head=list(map(float, m["zoom"])))))
    print(name, len(V), "fine points,", len(v2), "coarse,", round(time.time() - t, 1), "s")
