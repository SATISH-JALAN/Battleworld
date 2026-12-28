"""Things carved into the skin: frown lines, folds, veins, knuckles, scars. Works on the finest mesh.

Lines are given on the plain mesh's face (x to the left, y up, in decimetres; eyes at 0.31, 7.28), so they follow any
face the recipes make. See people.py for who gets what.
"""
import sys
from pathlib import Path

import numpy as np
from numba import njit, prange

import body as b

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sculpt"))
from sdf import fbm  # noqa: E402


@njit(cache=True, parallel=True)
def noise(P, f, seed, octaves):
    r = np.empty(len(P), np.float32)
    for i in prange(len(P)):
        r[i] = fbm(P[i, 0] * f, P[i, 1] * f, P[i, 2] * f, seed, octaves)
    return r


@njit(cache=True, parallel=True)
def cells(P, f, seed):
    """Distance to the nearest and to the second nearest of many scattered points: the pattern of pores and of fine skin lines."""
    r = np.empty((len(P), 2), np.float32)
    for i in prange(len(P)):
        x, y, z = P[i, 0] * f, P[i, 1] * f, P[i, 2] * f
        a, b_, c = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
        d1, d2 = 9.0, 9.0
        for p in range(a - 1, a + 2):
            for q in range(b_ - 1, b_ + 2):
                for s in range(c - 1, c + 2):
                    h = (p * 73856093) ^ (q * 19349663) ^ (s * 83492791) ^ (seed * 2654435)
                    h = (h ^ (h >> 13)) * 1274126177 & 0x7FFFFFFF
                    u, v, w = (h & 1023) / 1023.0, ((h >> 10) & 1023) / 1023.0, ((h >> 20) & 1023) / 1023.0
                    d = (p + u - x) ** 2 + (q + v - y) ** 2 + (s + w - z) ** 2
                    if d < d1:
                        d1, d2 = d, d1
                    elif d < d2:
                        d2 = d
        r[i, 0], r[i, 1] = np.sqrt(d1), np.sqrt(d2)
    return r


@njit(cache=True, parallel=True)
def along(P, L):
    """Distance from every point to a line of short pieces, and how far along the line that is (0 to 1)."""
    n, m = len(P), len(L) - 1
    seg = np.empty(m)
    for k in range(m):
        seg[k] = np.sqrt(((L[k + 1] - L[k]) ** 2).sum())
    total = seg.sum()
    D, T = np.empty(n, np.float32), np.empty(n, np.float32)
    for i in prange(n):
        best, bt, run = 1e9, 0.0, 0.0
        for k in range(m):
            q = 0.0
            for a in range(P.shape[1]):
                q += (P[i, a] - L[k, a]) * (L[k + 1, a] - L[k, a])
            t = min(1.0, max(0.0, q / max(seg[k] ** 2, 1e-12)))
            d = 0.0
            for a in range(P.shape[1]):
                e = P[i, a] - L[k, a] - t * (L[k + 1, a] - L[k, a])
                d += e * e
            if d < best:
                best, bt = d, (run + t * seg[k]) / total
            run += seg[k]
        D[i], T[i] = np.sqrt(best), bt
    return D, T


def curve(pts, n=10):
    """A smooth line through a few points."""
    P = np.asarray(pts, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, c, d, e = P[i - 1], P[i], P[i + 1], P[i + 2]
        out.append(0.5 * (2 * c + (d - a) * t + (2 * a - 5 * c + 4 * d - e) * t**2 + (3 * c - a - 3 * d + e) * t**3))
    return np.vstack(out + [P[-2][None]])


step = lambda a, c, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (c - a), 0, 1))


class Skin:
    def __init__(self, f, S, rest):
        self.f, self.S, self.R = f, S, rest
        self.N = b.normals(S, f.F)
        self.h = np.zeros(len(S))
        self.blood = np.zeros(len(S))  # where veins and knuckles tint the skin
        # wobble keeps drawn lines from looking drawn
        w = np.stack([noise(rest, 5.0, s, 3) for s in (301, 302, 303)], 1)
        self.W = rest + w * 0.085
        self.front = step(0.25, 0.75, rest[:, 2]) * step(5.95, 6.15, rest[:, 1])

    def fold(self, pts, deep, wide=0.022, lip=0.28, taper=(0.18, 0.18), both=True, seed=0):
        """A crease with soft raised edges."""
        L = curve(pts)
        for s in (1, -1) if both else (1,):
            i = np.nonzero((self.front > 0) & (np.abs(self.W[:, 0] * s - L[:, 0].mean()) < np.ptp(L[:, 0]) + 0.3) & (np.abs(self.W[:, 1] - L[:, 1].mean()) < np.ptp(L[:, 1]) + 0.3))[0]
            d, t = along(self.W[i][:, :2] * [s, 1], L)
            end = step(0, taper[0], t) * step(0, taper[1], 1 - t) if taper else 1.0
            k = np.clip(0.70 + 1.1 * noise(self.R[i], 7.0, 311 + seed + 40 * (s < 0), 2), 0.1, 1.6)
            r = d / wide
            self.h[i] += self.front[i] * end * k * deep * (-np.exp(-(r**2)) + lip * np.exp(-(((r - 1.9) / 1.15) ** 2)))

    def swell(self, at, r, by):
        for s in (1, -1) if abs(at[0]) > 1e-3 else (1,):
            q = (self.R[:, :3] * [s, 1, 1] - at) / r
            self.h += b.np.exp(-(q**2).sum(1)) * by * (self.R[:, 2] > at[2] - 0.6)

    def veins(self, paths, high=0.020, wide=0.030):
        """Veins wander over the surface from one place to another, taking the easy way round."""
        from scipy.sparse.csgraph import dijkstra
        from scipy.sparse import csr_matrix
        n = self.f.smooth[-1].shape[1]  # one level coarser is plenty for finding the way
        F = self.f.F.reshape(-1, 4)
        E, _ = b.edges(self.coarse)
        P = self.R[:n]
        cost = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) * np.exp(3.2 * noise(P[E].mean(1), 3.6, 401, 3))
        G = csr_matrix((np.r_[cost, cost], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n))
        near = lambda p: int(np.argmin(((P - p) ** 2).sum(1)))
        from scipy.spatial import cKDTree
        for s in (1, -1):
            for a, c, k in paths:
                i, j = near(np.array(a) * [s, 1, 1]), near(np.array(c) * [s, 1, 1])
                _, prev = dijkstra(G, indices=i, return_predecessors=True)
                line = [j]
                while line[-1] != i and prev[line[-1]] >= 0 and len(line) < 4000:
                    line.append(int(prev[line[-1]]))
                L = self.S[line][::3]
                if len(L) < 4:
                    continue
                for _ in range(6):
                    L[1:-1] = (L[:-2] + 2 * L[1:-1] + L[2:]) / 4
                box = ((self.S > L.min(0) - 0.2) & (self.S < L.max(0) + 0.2)).all(1)
                q = np.nonzero(box)[0]
                near_line = cKDTree(L).query(self.S[q], distance_upper_bound=0.16)[0] < 0.15
                q = q[near_line]
                d, t = along(self.S[q], L)
                w = wide * k * (0.75 + 0.5 * step(0, 0.5, t))
                v = np.exp(-((d / w) ** 2)) * step(0, 0.10, t) * step(0, 0.10, 1 - t)
                self.h[q] = np.maximum(self.h[q], self.h[q] + v * high * k * (0.8 + 0.8 * noise(self.R[q], 2.0, 431, 2)))
                self.blood[q] = np.maximum(self.blood[q], np.exp(-((d / (w * 1.7)) ** 2)) * step(0, 0.10, t) * step(0, 0.10, 1 - t))

    def done(self):
        return self.S + self.N * self.h[:, None]


FROWN = [
    # between the brows: two short uneven furrows that lean apart
    dict(pts=[(0.050, 7.395), (0.066, 7.470), (0.092, 7.560), (0.100, 7.650)], deep=0.050, wide=0.021, lip=0.7, taper=(0.15, 0.45)),
    dict(pts=[(0.150, 7.560), (0.172, 7.640), (0.160, 7.710)], deep=0.026, wide=0.020, taper=(0.3, 0.5)),
    # across the root of the nose
    dict(pts=[(0.0, 7.385), (0.07, 7.395), (0.15, 7.36)], deep=0.034, wide=0.018, taper=(0.001, 0.4)),
    dict(pts=[(0.0, 7.315), (0.06, 7.310), (0.12, 7.27)], deep=0.020, wide=0.015, taper=(0.001, 0.4)),
    # forehead, dipping in the middle
    dict(pts=[(0.0, 7.765), (0.12, 7.800), (0.30, 7.840), (0.52, 7.780)], deep=0.026, wide=0.024, taper=(0.001, 0.5)),
    dict(pts=[(0.02, 7.875), (0.16, 7.905), (0.34, 7.930), (0.50, 7.870)], deep=0.020, wide=0.022, taper=(0.2, 0.4)),
    dict(pts=[(0.20, 7.975), (0.32, 7.995), (0.42, 7.985)], deep=0.012, wide=0.020, taper=(0.3, 0.5)),
]
FOLDS = [
    dict(pts=[(0.225, 6.990), (0.300, 6.900), (0.365, 6.780), (0.385, 6.660)], deep=0.060, wide=0.050, lip=0.10, taper=(0.15, 0.5)),
    dict(pts=[(0.310, 6.620), (0.340, 6.510), (0.330, 6.390)], deep=0.012, wide=0.030, lip=0.0),
    dict(pts=[(0.0, 6.495), (0.12, 6.490), (0.22, 6.520)], deep=0.022, wide=0.028, taper=(0.001, 0.4)),
]
EYES = [
    dict(pts=[(0.150, 7.190), (0.240, 7.105), (0.360, 7.085), (0.480, 7.140)], deep=0.020, wide=0.016),
    dict(pts=[(0.170, 7.130), (0.270, 7.040), (0.400, 7.030)], deep=0.012, wide=0.016),
    dict(pts=[(0.520, 7.300), (0.600, 7.340), (0.690, 7.400)], deep=0.020, wide=0.014),
    dict(pts=[(0.525, 7.265), (0.610, 7.270), (0.710, 7.290)], deep=0.020, wide=0.014),
    dict(pts=[(0.515, 7.225), (0.600, 7.195), (0.690, 7.170)], deep=0.016, wide=0.014),
]
# from the wrist up to the shoulder, down the calves, on the neck and temples (plain-mesh places)
VEINS = [
    ((4.05, 2.80, 1.45), (3.35, 3.60, 0.50), 1.0), ((4.20, 2.75, 1.30), (3.00, 3.75, -0.05), 0.8), ((3.75, 2.95, 1.35), (2.95, 3.40, 0.45), 0.8), ((3.60, 3.30, 0.90), (3.95, 2.70, 1.60), 0.6),
    ((3.10, 3.75, 0.55), (2.05, 5.10, 0.72), 1.1), ((2.60, 4.10, 0.55), (2.95, 3.55, 0.55), 0.7),
    ((4.35, 2.20, 1.95), (4.15, 2.65, 1.55), 0.7), ((4.50, 2.15, 1.75), (4.25, 2.70, 1.40), 0.6),
    ((1.75, 5.30, 0.62), (0.95, 4.85, 1.00), 0.7), ((0.55, 5.50, 0.60), (0.55, 6.10, 0.60), 0.55), ((0.68, 7.45, 0.85), (0.62, 7.95, 0.75), 0.55),
    ((1.35, -3.6, 0.4), (1.15, -5.9, 0.5), 0.8), ((0.75, -3.4, 0.3), (0.95, -6.2, 0.3), 0.7),
]
