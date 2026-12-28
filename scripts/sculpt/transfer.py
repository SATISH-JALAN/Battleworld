"""Copies colour, roughness and fine shape from a sculpt onto its light model's pictures. Called by characters.py.

python scripts/sculpt/transfer.py low.npz sculpt.npz out_folder
"""
import sys
from pathlib import Path

import cv2
import numba as nb
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree


@nb.njit(cache=True)
def raster(UV, px, tri, bar):
    """Which triangle, and where in it, each picture point belongs to."""
    for t in range(len(UV)):
        x0, y0, x1, y1, x2, y2 = UV[t, 0, 0] * px, UV[t, 0, 1] * px, UV[t, 1, 0] * px, UV[t, 1, 1] * px, UV[t, 2, 0] * px, UV[t, 2, 1] * px
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-12:
            continue
        for j in range(max(0, int(min(y0, y1, y2) - 1)), min(px, int(max(y0, y1, y2) + 2))):
            for i in range(max(0, int(min(x0, x1, x2) - 1)), min(px, int(max(x0, x1, x2) + 2))):
                X, Y = i + 0.5, j + 0.5
                a = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / d
                b = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / d
                c = 1 - a - b
                if a >= -1e-4 and b >= -1e-4 and c >= -1e-4:
                    tri[j, i] = t
                    bar[j, i, 0], bar[j, i, 1], bar[j, i, 2] = a, b, c


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def normals(V, Q):
    n = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]])
    return unit(np.stack([sum(np.bincount(Q[:, k], n[:, a], len(V)) for k in range(4)) for a in range(3)], 1)).astype(np.float32)


def main(low, raw, out):
    L, H = np.load(low), np.load(raw)
    px, V, N = int(L["px"]), H["V"], normals(H["V"], H["Q"])
    tri, bar = np.full((px, px), -1, np.int32), np.zeros((px, px, 3), np.float32)
    raster(L["UV"].astype(np.float64), px, tri, bar)
    y, x = np.nonzero(tri >= 0)
    t, b = tri[y, x], bar[y, x][:, :, None]
    P, n, T = ((L[k][t] * b).sum(1) for k in ("P", "N", "T"))
    D, I = cKDTree(V).query(P, k=6, workers=6)
    # thin cloth has two sides: only points facing the same way count
    W = (1 / (D + 1e-4) ** 2) * (np.einsum("ijk,ik->ij", N[I], unit(n)) > 0.15).astype(float)
    W[W.sum(1) < 1e-9, 0] = 1
    W = (W / W.sum(1, keepdims=True))[:, :, None]
    m = unit((N[I] * W).sum(1))
    B = np.cross(n, T[:, :3]) * np.sign(T[:, 3:4])
    # solve for the three amounts that rebuild the fine direction, exactly as the shader will add them up
    A = np.linalg.solve(np.stack([T[:, :3], B, n], 2).astype(np.float64) + np.eye(3) * 1e-6, m[:, :, None].astype(np.float64))[:, :, 0]
    A[:, 2] = np.maximum(A[:, 2], 0.08)
    near = distance_transform_edt(tri < 0, return_distances=False, return_indices=True)
    for name, v in (("col", np.clip((H["C"][I] * W).sum(1), 0, 1)), ("orm", (H["O"][I] * W).sum(1)), ("nrm", unit(A) * 0.5 + 0.5)):
        im = np.zeros((px, px, 3), np.float32)
        im[y, x] = v
        im = im[near[0], near[1]]
        if name == "col":
            im = np.where(im <= 0.0031308, im * 12.92, 1.055 * np.maximum(im, 0.0031308) ** (1 / 2.4) - 0.055)
        if name == "orm":
            im = cv2.resize(im, (px // 2, px // 2), interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(Path(out) / f"{name}.png"), np.round(np.clip(im[::-1, :, ::-1], 0, 1) * 255).astype(np.uint8))
    print(f"picture filled {len(y) / px / px:.0%}, typical distance {np.median(D[:, 0]) * 1000:.1f} mm")


if __name__ == "__main__":
    main(*sys.argv[1:4])
