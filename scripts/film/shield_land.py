"""The Shield's land, for ground.py: a cold plain to the north, the grey land of the dead to the south, a wall between them.

In the files x is east and z is south. The wall runs from west to east through the middle.
Its height, length and what lies behind it are from data/domains.json. Its shape, stone and land are our own design.
"""
import numpy as np

HIGH, LONG, LEVEL = 76.2, 60.0, 13.0  # 250 feet; one piece of wall; where its foot stands


def line(x):
    return 70 * np.sin(np.asarray(x, float) / 1100)


def turn(x):
    return np.arctan(70 / 1100 * np.cos(np.asarray(x, float) / 1100))


def _many(got=[]):
    """The ground's own waves, for a whole row of points at once."""
    if not got:
        from numba import njit, prange
        from ground import vn

        @njit(parallel=True)
        def rows(x, z, s):
            out = np.empty(len(x))
            for i in prange(len(x)):
                out[i] = vn(x[i], z[i], s)
            return out
        got.append(lambda x, z, s: rows(np.ravel(x), np.ravel(z), s).reshape(np.shape(x)))
    return got[0]


def base(x, z):
    v = _many()
    x, z = np.asarray(x, float), np.asarray(z, float)
    s = z - line(x)
    near = np.abs(s)
    h = LEVEL + 3.0 * v(x / 230, z / 230, 1) + 1.0 * v(x / 61, z / 61, 2) + 0.30 * v(x / 17, z / 17, 3)
    south = np.clip((s - 12) / 60, 0, 1)
    h -= 2.0 * south
    h += south * 1.3 * np.maximum(0, v(x / 33, z / 33, 4)) - south * 1.0 * np.maximum(0, v(x / 21 + 5, z / 21, 5)) ** 2
    h += 5.0 * np.exp(-np.maximum(near - 13, 0) / 7) * (0.7 + 0.5 * v(x / 11, z / 11, 6))
    # dry channels wander across it; a low sun fills them with shadow
    for wide, deep, q in ((150, 4.6, 11), (58, 1.5, 12), (24, 0.5, 13)):
        w = v(x / wide + 0.35 * v(x / 40, z / 40, q + 20), z / wide + 0.35 * v(x / 40 + 7, z / 40, q + 21), q)
        h -= deep * np.exp(-((w / 0.22) ** 2)) * np.clip((near - 45) / 40, 0, 1)
    h += 9 * np.clip((near - 160) / 200, 0, 1) * np.maximum(0, v(x / 130, z / 130, 15)) ** 1.5
    return h + 95 * np.clip((near - 600) / 1500, 0, 1) * np.maximum(0, 0.25 + 0.75 * v(x / 420, z / 420, 7) + 0.25 * v(x / 120, z / 120, 8))


def splat(x, z):
    s = np.asarray(z, float) - line(x)
    foot = np.exp(-np.maximum(np.abs(s) - 14, 0) / 10)
    return np.stack([0.35 * foot, np.zeros_like(s), 0.55 + 0.2 * np.clip(s / 40, -1, 1)], -1)


def coarse():
    g = np.linspace(-2600, 2600, 521)
    X, Z = np.meshgrid(g, g)
    return X, base(X.ravel(), Z.ravel()).reshape(X.shape) - 0.5, Z


def piece(which):
    """One 60 m length of the wall, seen from outside: points, faces, joints and plates. x runs along it, z across (south is +), y up."""
    import rocky
    step = 0.13
    way = np.array([(18, -9), (12.6, 7), (9.6, 73.2), (10.9, 74.2), (10.9, 79.2), (9.3, 79.2), (9.3, 76.2), (-9.3, 76.2), (-9.3, 79.2), (-10.9, 79.2), (-10.9, 74.2), (-9.6, 73.2), (-12.6, 7), (-18, -9)], float)
    cut = np.r_[0, np.cumsum(np.hypot(*np.diff(way, axis=0).T))]
    t = np.linspace(0, cut[-1], int(cut[-1] / step))
    d, h = np.interp(t, cut, way[:, 0]), np.interp(t, cut, way[:, 1])
    nd, nh = np.gradient(h), -np.gradient(d)
    k = np.ones(9) / 9
    nd, nh = np.convolve(np.pad(nd, 4, mode="edge"), k, "valid"), np.convolve(np.pad(nh, 4, mode="edge"), k, "valid")
    l = np.hypot(nd, nh); nd, nh = nd / l, nh / l
    u = np.linspace(0, LONG, int(LONG / step) + 1)
    U, D = np.meshgrid(u, d, indexing="ij"); H = np.broadcast_to(h, U.shape).copy()
    ND, NH = np.broadcast_to(nd, U.shape), np.broadcast_to(nh, U.shape)
    # gaps in the parapet, for looking out
    gap = ((U + 1.2) % 5.0) < 1.5
    H = np.where((H > 77.4) & gap, 77.4 + 0.02 * (H - 77.4), H)
    P = np.stack([U, D, H], -1).reshape(-1, 3)
    flat = ((np.abs(D) < 9.2) & (H > 74)).ravel()
    big, j1, w1 = rocky.rough(P, 7.5, 100 + 13 * which, LONG, 100)
    mid, j2, w2 = rocky.rough(P, 2.4, 300 + 13 * which, LONG, 300)
    small = rocky.layers(P, 1.2, 500, 4, LONG)
    out = big * 7.5 * 0.85 + mid * 2.4 * 0.42 + small * 0.20
    # a pier where two pieces meet hides the seam, and gives the wall its rhythm
    e = np.minimum(P[:, 0], LONG - P[:, 0])
    pier = np.clip((6.5 - e) / 1.6, 0, 1); pier = pier * pier * (3 - 2 * pier)
    out = out * np.where(flat, 0.22, np.where(P[:, 2] > 73, 0.55, 1.0)) + pier * 3.4 * np.clip((73.5 - P[:, 2]) / 6, 0, 1)
    V = P.copy()
    V[:, 1] += out * ND.ravel(); V[:, 2] += out * NH.ravel()
    n, m = U.shape
    i = np.arange(n * m).reshape(n, m)
    F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    V[:, 0] -= LONG / 2
    tone = np.stack([np.clip(j1 + 0.55 * j2, 0, 1), w1, w2], -1)
    return np.stack([V[:, 0], V[:, 2], V[:, 1]], -1).astype("f4"), F.astype("i4"), tone.astype("f4")


if __name__ == "__main__":
    import time
    from pathlib import Path
    t = time.time()
    RAW = Path(__file__).resolve().parent / "raw"
    out = {}
    for w in range(3):
        out[f"P{w}"], out[f"F{w}"], out[f"T{w}"] = piece(w)
        print("piece", w, len(out[f"P{w}"]), f"{time.time() - t:.0f} s", flush=True)
    np.savez(RAW / "shield_wall.npz", **out)
