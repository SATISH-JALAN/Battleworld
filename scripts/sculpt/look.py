"""Quick look at a sculpt: a lit picture from numpy, no Blender needed. python look.py name [voxel_mm]"""
import os
import sys
import tempfile
import time

import cv2
import numpy as np
from numba import njit


@njit(cache=True)
def splat(px, py, z, c, w, h, m):
    D = np.full((h, w), 1e9, np.float32)
    I = np.zeros((h, w, 3), np.float32)
    for i in range(len(px)):
        x, y = int(px[i]), int(py[i])
        for a in range(-m, m + 1):
            for b in range(-m, m + 1):
                u, v = x + a, y + b
                if 0 <= u < w and 0 <= v < h and z[i] < D[v, u]:
                    D[v, u] = z[i]
                    I[v, u] = c[i]
    return I, D


def picture(V, N, A, C, turn, w=620, h=900, size=0.005, box=None):
    s, k = np.sin(turn), np.cos(turn)
    R = np.array([[k, s, 0], [-s, k, 0], [0, 0, 1]])
    P, M = V @ R.T, N @ R.T
    lo, hi = box or (V.min(0), V.max(0))
    mid, S = (lo + hi) / 2, min(w * 0.94 / max(hi[0] - lo[0], hi[1] - lo[1]), h * 0.95 / (hi[2] - lo[2]))
    mid = np.array([*(R @ [mid[0], mid[1], 0])[:2], mid[2]])
    px, py = w / 2 + (P[:, 0] - mid[0]) * S, h / 2 - (P[:, 2] - mid[2]) * S
    L, F = np.array([-0.62, -0.58, 0.53]), np.array([0.75, -0.5, 0.2])
    d, f = np.clip(M @ L, 0, 1), np.clip(M @ F, 0, 1)
    H = np.array([-0.62, -1.58, 0.53])
    H /= np.linalg.norm(H)
    sp = np.clip(M @ H, 0, 1) ** 28
    ao = (0.25 + 0.75 * A[:, :1]) * (0.2 + 0.8 * A[:, 1:])
    lit = C * (d[:, None] * [2.5, 2.2, 1.8] * ao ** 0.5 + f[:, None] * [0.25, 0.33, 0.45] * ao + (0.35 + 0.25 * M[:, 2:3]) * [0.5, 0.6, 0.75] * ao) + (sp * d)[:, None] * 0.22 * ao
    I, D = splat(px, py, P[:, 1].astype(np.float32), lit.astype(np.float32), w, h, max(1, int(np.ceil(S * size * 0.62))))
    I[D > 1e8] = (0.055, 0.06, 0.07)
    I = I / (I + 0.55) * 1.35
    return (np.clip(I, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[:, :, ::-1]


if __name__ == "__main__":
    import cast
    from sdf import sculpt

    name, mm = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 5
    t = time.time()
    m = cast.CAST[name]()
    zoom = m.get("zoom")
    head = "head" in sys.argv  # only the face, so it takes seconds
    z = np.array(zoom[:3]), zoom[3] * 1.05
    V, Q, W, N, A = sculpt(m["clay"], mm / 1000, m["relief"], (z[0] - z[1], z[0] + z[1]) if head else None)
    C = m["paint"](V, N, A, W)
    print(name, len(V), "points", round(time.time() - t, 1), "s", V.min(0).round(2), V.max(0).round(2))
    row = [] if head else [picture(V, N, A, C, a, size=mm / 1000) for a in (0.0, 0.7, 1.57, 3.14)]
    if zoom:
        c, r = np.array(zoom[:3]), zoom[3]
        k = np.linalg.norm(V - c, axis=1) < r * 1.6
        for a in (0.45, 1.45, 0.0) if head else (0.45,):
            row.append(picture(V[k], N[k], A[k], C[k], a, 900, 900, size=mm / 1000, box=(c - r, c + r)))
    cv2.imwrite(os.path.join(tempfile.gettempdir(), f"sculpt_{name}.jpg"), np.hstack(row), [1, 92])
