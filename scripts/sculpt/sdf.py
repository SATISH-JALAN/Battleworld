"""Digital clay. Bodies are built from muscles (soft-joined ellipsoids and tapered limbs), then turned into a fine mesh.

Metres, z up, facing -y. A shape is a list of parts; every part belongs to a material group.
"""
import math

import numpy as np
from numba import njit, prange

SKIN, CLOTH, LEATHER, METAL, EYE, BONE, WOOD = range(7)
LIMB, BLOB, SHELL, WRAP, SKIRT, GROOVE = 0, 1, 2, 3, 4, 5


class Clay:
    """Collects parts. `mirror` repeats a part on the other side of the body."""

    def __init__(self):
        self.p = []
        self.soft = 1.0  # how far neighbouring muscles melt together

    def _add(self, kind, a, b, r, rot, k, group, cut, thick=0.0):
        self.p.append([kind, *a, *b, *r, *np.asarray(rot, float).reshape(9), k * (self.soft if group == SKIN and not cut else 1), group, -1.0 if cut else 1.0, thick])

    def limb(self, a, b, r1, r2, k=0.02, group=SKIN, cut=False, mirror=False):
        self._add(LIMB, a, b, (r1, r2, max(r1, r2)), np.eye(3), k, group, cut)
        if mirror:
            self.limb((-a[0], *a[1:]), (-b[0], *b[1:]), r1, r2, k, group, cut)

    def blob(self, c, r, axis=None, up=(0, -1, 0), k=0.02, group=SKIN, cut=False, mirror=False):
        """Ellipsoid. `axis` is where its third radius points, `up` roughly where its second radius points."""
        z = np.asarray(axis if axis is not None else (0, 0, 1), float)
        z /= np.linalg.norm(z)
        u = np.asarray(up, float)
        x = np.cross(u, z)
        if np.linalg.norm(x) < 1e-4:
            x = np.cross((1, 0, 0), z)
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        self._add(BLOB, c, (0, 0, 0), r, np.stack([x, y, z]), k, group, cut)
        if mirror:
            ax = None if axis is None else (-axis[0], *axis[1:])
            self.blob((-c[0], *c[1:]), r, ax, (-up[0], *up[1:]), k, group, cut)

    def shell(self, a, b, r1, r2, thick, k=0.004, group=CLOTH, mirror=False):
        """Clothing: the skin pushed out by `thick`, kept only inside the tapered limb a-b."""
        self._add(SHELL, a, b, (r1, r2, thick), np.eye(3), k, group, False)
        if mirror:
            self.shell((-a[0], *a[1:]), (-b[0], *b[1:]), r1, r2, thick, k, group)

    def wrap(self, c, r, thick, axis=None, k=0.004, group=CLOTH, mirror=False):
        """The same, kept inside an ellipsoid: belts, bands, boots."""
        self.blob(c, r, axis, k=k, group=group, mirror=mirror)
        for q in self.p[-(2 if mirror else 1):]:
            q[0], q[22] = WRAP, thick

    def groove(self, pts, r, depth, mirror=False):
        """A crease of fixed depth that follows the skin, wherever the skin is. Negative depth raises a vein."""
        for a, b in zip(pts, pts[1:]):
            for s in (1, -1) if mirror else (1,):
                self._add(GROOVE, (a[0] * s, *a[1:]), (b[0] * s, *b[1:]), (r * 3, r * 3, r), np.eye(3), 0.0, SKIN, False, depth)

    def skirt(self, top, bottom, r0, r1, thick=0.006, folds=11, depth=0.10, hem=0.05, gap=0.0, slits=0, group=CLOTH, at=(0, 0), lean=0.0):
        """Hanging cloth. `gap` opens the front (radians each side); `slits` cuts it into strips."""
        self.p.append([SKIRT, *at, top, *r0, bottom, *r1, thick, folds, depth, hem, gap, slits, lean, 0, 0, 0, 0.004, group, 1.0, 0.0])

    def path(self, pts, radii, k=0.02, group=SKIN, cut=False, mirror=False):
        for i in range(len(pts) - 1):
            self.limb(pts[i], pts[i + 1], radii[i], radii[i + 1], k, group, cut, mirror)

    def loft(self, pts, n=30, box=0.35, k=1.0, group=SKIN, mirror=False, up=(0, 0, 1)):
        """A long form given by its outline: stations of (centre, half width, half height), joined smoothly. `box` squares the sides."""
        C, W, H = np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float), np.array([p[2] for p in pts], float)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
        t = np.linspace(0, s[-1], n)
        from scipy.interpolate import PchipInterpolator as Curve
        C, W, H = Curve(s, C)(t), Curve(s, W)(t), Curve(s, H)(t)
        T = np.gradient(C, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        step = t[1] - t[0]
        for c, w, h, a in zip(C, W, H, T):
            u = np.asarray(up, float) - a * (a @ np.asarray(up, float))
            u /= np.linalg.norm(u)
            for q in (1, -1) if box else (0,):
                self.blob(c + u * h * box * q, (w, h * (1 - box * 0.92), step * 2.1), axis=a, up=u, k=step * 1.1 * k / self.soft, group=group, mirror=mirror)

    def array(self):
        return np.array(self.p, dtype=np.float64)


@njit(cache=True, inline="always")
def _hash(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


@njit(cache=True)
def vnoise(x, y, z, s):
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    f, g, h = x - i, y - j, z - k
    f, g, h = f * f * (3 - 2 * f), g * g * (3 - 2 * g), h * h * (3 - 2 * h)
    r = 0.0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                r += (f if a else 1 - f) * (g if b else 1 - g) * (h if c else 1 - h) * _hash(i + a, j + b, k + c, s)
    return r


@njit(cache=True)
def fbm(x, y, z, s, n):
    a, r = 0.5, 0.0
    for o in range(n):
        r += a * (vnoise(x, y, z, s + o) - 0.5)
        x, y, z, a = x * 2.03 + 11.3, y * 2.03 + 5.1, z * 2.03 + 7.7, a * 0.5
    return r


@njit(cache=True)
def cells(x, y, z, s):
    """Distance to the border between two cells (0 on the crease) and the cell's own random number."""
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    d1, d2, w = 9.0, 9.0, 0.0
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                u, v, t = i + a, j + b, k + c
                px, py, pz = u + _hash(u, v, t, s), v + _hash(u, v, t, s + 1), t + _hash(u, v, t, s + 2)
                d = math.sqrt((x - px) ** 2 + (y - py) ** 2 + (z - pz) ** 2)
                if d < d1:
                    d2, d1, w = d1, d, _hash(u, v, t, s + 3)
                elif d < d2:
                    d2 = d
    return d2 - d1, w


@njit(cache=True, inline="always")
def _limb(x, y, z, q):
    bx, by, bz = q[4] - q[1], q[5] - q[2], q[6] - q[3]
    px, py, pz = x - q[1], y - q[2], z - q[3]
    t = (px * bx + py * by + pz * bz) / (bx * bx + by * by + bz * bz + 1e-12)
    t = min(1.0, max(0.0, t))
    return math.sqrt((px - bx * t) ** 2 + (py - by * t) ** 2 + (pz - bz * t) ** 2) - (q[7] + (q[8] - q[7]) * t)


@njit(cache=True, inline="always")
def _blob(x, y, z, q):
    px, py, pz = x - q[1], y - q[2], z - q[3]
    u = q[10] * px + q[11] * py + q[12] * pz
    v = q[13] * px + q[14] * py + q[15] * pz
    w = q[16] * px + q[17] * py + q[18] * pz
    a, b, c = u / q[7], v / q[8], w / q[9]
    k0 = math.sqrt(a * a + b * b + c * c)
    k1 = math.sqrt((a / q[7]) ** 2 + (b / q[8]) ** 2 + (c / q[9]) ** 2)
    if k1 < 1e-9:
        return -min(q[7], q[8], q[9])
    return k0 * (k0 - 1.0) / k1


@njit(cache=True, inline="always")
def _smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k if k > 0 else 0.0
    return min(a, b) - h * h * h * k * (1.0 / 6.0)


@njit(cache=True)
def _skirt(x, y, z, q):
    t = min(1.0, max(0.0, (q[3] - z) / (q[3] - q[6])))
    x, y = x - q[1], y - q[2] - q[15] * t
    a = math.atan2(y, x)
    n = fbm(math.cos(a) * 1.7 + 3, math.sin(a) * 1.7, z * 0.9, 83, 3)
    fold = math.sin(a * q[10] + n * 9.0) * 0.6 + math.sin(a * (q[10] * 1.7 + 0.5) + 1.3 + n * 7.0) * 0.4
    e = t ** 0.7
    rx, ry = q[4] + (q[7] - q[4]) * e, q[5] + (q[8] - q[5]) * e
    s = 1.0 + q[11] * fold * (0.15 + 0.85 * t) + n * 0.10
    r = math.sqrt((x / rx) ** 2 + (y / ry) ** 2) + 1e-9
    m = min(rx, ry) + abs(rx - ry) * abs(x / rx) / r
    d = abs((r - s) * m) * 0.8 - q[9] * (1.0 + 0.5 * (1 - t))
    low = q[6] + q[12] * (fbm(math.cos(a) * 5, math.sin(a) * 5, 0.0, 87, 3) * 1.6 + 0.25 * fold)
    d = max(d, z - q[3], low - z)
    if q[13] > 0:
        b = abs(math.atan2(math.sin(a + 1.5708), math.cos(a + 1.5708))) + n * 0.25
        d = max(d, (q[13] - b) * r * m)
    if q[14] > 0:
        f = a / 6.2831853 * q[14]
        d = max(d, 0.0035 - abs(f - math.floor(f) - 0.5) * 6.2831853 / q[14] * r * m)
    return d


@njit(cache=True)
def body(x, y, z, P, idx, n):
    """Signed distance and the material group nearest the surface."""
    g = np.full(7, 9.0)
    for m in range(n):
        q = P[idx[m]]
        if q[0] >= 2:
            continue
        d = _limb(x, y, z, q) if q[0] == 0 else _blob(x, y, z, q)
        s = int(q[20])
        g[s] = _smin(g[s], d, q[19]) if q[21] > 0 else -_smin(-g[s], d, q[19])
    for m in range(n):
        q = P[idx[m]]
        if q[0] == 5:
            e = (_limb(x, y, z, q) + q[7]) / q[9]
            if e < 3.0:
                g[0] += q[22] * math.exp(-e * e)
    skin = g[0]
    for m in range(n):
        q = P[idx[m]]
        s = int(q[20])
        if q[0] == 2:
            g[s] = _smin(g[s], -_smin(-(skin - q[9]), -_limb(x, y, z, q), 0.012), q[19])
        elif q[0] == 3:
            g[s] = _smin(g[s], -_smin(-(skin - q[22]), -_blob(x, y, z, q), 0.012), q[19])
        elif q[0] == 4:
            g[s] = _smin(g[s], _skirt(x, y, z, q), q[19])
    best, w = 9.0, 0
    for s in range(7):
        if g[s] < best:
            best, w = g[s], s
    return best, w


@njit(cache=True)
def detail(x, y, z, w, S):
    """Fine relief for each material, in metres. S holds the character's own amounts."""
    if w == SKIN:
        if S[0] > 0:  # hide: creased skin cells, finer on the face, long folds and rough lumps
            m = 1.0
            if S[5] > 0:
                m = min(1.0, max(0.34, (math.sqrt(x * x + (y - S[6]) ** 2 + (z - S[7]) ** 2) / S[5] - 0.8) * 1.6))
            u = 0.6 + 0.9 * vnoise(x * 4, y * 4, z * 4, 101)  # some places are far rougher than others
            wx, wy, wz = x + 0.02 * vnoise(x * 13, y * 13, z * 13, 103), y + 0.02 * vnoise(x * 13, y * 13, z * 13, 105), z + 0.02 * vnoise(x * 13, y * 13, z * 13, 107)
            e1, _ = cells(wx * S[1], wy * S[1], wz * S[1] * 1.5, 3)
            e2, _ = cells(x * S[1] * 2.9, y * S[1] * 2.9, z * S[1] * 2.9, 9)
            f1, f2 = abs(fbm(x * 7, y * 7, z * 15, 21, 4)), abs(fbm(x * 21, y * 21, z * 34, 23, 3))
            crease = max(0.0, 0.035 - f1) * 28 * 1.4 + max(0.0, 0.05 - f2) * 20 * 0.7
            return m * (S[0] * u * (min(e1 * 2.4, 0.5) + 0.45 * min(e2 * 2.2, 0.5) - 0.45) - S[3] * crease * (1.6 - u)) + S[2] * (0.4 + 0.6 * m) * fbm(x * 7, y * 7, z * 7, 31, 5)
        return S[2] * fbm(x * 20, y * 20, z * 20, 31, 4)
    if w == CLOTH:
        return S[4] * fbm(x * 16, y * 16, z * 3.2, 41, 4)
    if w == LEATHER:
        e, _ = cells(x * 70, y * 70, z * 70, 51)
        return 0.0010 * min(e * 2.5, 0.5) + 0.004 * fbm(x * 12, y * 12, z * 12, 55, 4)
    if w == METAL:
        return 0.0022 * fbm(x * 22, y * 22, z * 22, 61, 3) - 0.0016 * max(0.0, fbm(x * 60, y * 60, z * 60, 65, 3))
    if w == BONE:
        return 0.0015 * fbm(x * 30, y * 30, z * 30, 71, 3)
    if w == WOOD:
        return 0.004 * fbm(x * 40, y * 40, z * 4, 75, 4)
    return 0.0


@njit(cache=True, parallel=True)
def field(P, lo, n, h, S):
    B = 10
    nx, ny, nz = n
    F = np.full((nx, ny, nz), 9.0, np.float32)
    G = np.zeros((nx, ny, nz), np.uint8)
    bx, by, bz = (nx + B - 1) // B, (ny + B - 1) // B, (nz + B - 1) // B
    hd = B * h * 0.87
    for bi in prange(bx * by * bz):
        i0, j0, k0 = (bi // (by * bz)) * B, ((bi // bz) % by) * B, (bi % bz) * B
        cx, cy, cz = lo[0] + (i0 + B / 2) * h, lo[1] + (j0 + B / 2) * h, lo[2] + (k0 + B / 2) * h
        idx = np.empty(len(P), np.int64)
        m = 0
        for q in range(len(P)):
            Q = P[q]
            if Q[0] == 4:
                R = max(Q[4], Q[5], Q[7], Q[8]) * 1.25
                r = math.sqrt((cx - Q[1]) ** 2 + (cy - Q[2] - Q[15] * 0.5) ** 2) - R - abs(Q[15])
                d = max(r, cz - Q[3], Q[6] - 0.1 - cz)
            elif Q[0] == 1 or Q[0] == 3:
                d = math.sqrt((cx - Q[1]) ** 2 + (cy - Q[2]) ** 2 + (cz - Q[3]) ** 2) - max(Q[7], Q[8], Q[9])
            else:
                bxx, byy, bzz = Q[4] - Q[1], Q[5] - Q[2], Q[6] - Q[3]
                t = ((cx - Q[1]) * bxx + (cy - Q[2]) * byy + (cz - Q[3]) * bzz) / (bxx * bxx + byy * byy + bzz * bzz + 1e-12)
                t = min(1.0, max(0.0, t))
                d = math.sqrt((cx - Q[1] - bxx * t) ** 2 + (cy - Q[2] - byy * t) ** 2 + (cz - Q[3] - bzz * t) ** 2) - max(Q[7], Q[8])
            if d - hd < 0.05 + Q[19]:
                idx[m] = q
                m += 1
        if m == 0:
            continue
        for i in range(i0, min(nx, i0 + B)):
            for j in range(j0, min(ny, j0 + B)):
                for k in range(k0, min(nz, k0 + B)):
                    x, y, z = lo[0] + i * h, lo[1] + j * h, lo[2] + k * h
                    d, w = body(x, y, z, P, idx, m)
                    if abs(d) < 0.035:
                        d -= detail(x, y, z, w, S)
                    F[i, j, k] = d
                    G[i, j, k] = w
    return F, G


@njit(cache=True)
def _nets(F, G, lo, h):
    nx, ny, nz = F.shape
    I = np.full((nx, ny, nz), -1, np.int32)
    count = 0
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                s = F[i, j, k] < 0
                if (F[i + 1, j, k] < 0) != s or (F[i, j + 1, k] < 0) != s or (F[i, j, k + 1] < 0) != s or (F[i + 1, j + 1, k] < 0) != s or (F[i + 1, j, k + 1] < 0) != s or (F[i, j + 1, k + 1] < 0) != s or (F[i + 1, j + 1, k + 1] < 0) != s:
                    I[i, j, k] = count
                    count += 1
    V = np.empty((count, 3), np.float32)
    W = np.empty(count, np.uint8)
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                v = I[i, j, k]
                if v < 0:
                    continue
                x = y = z = 0.0
                c = 0
                for e in range(12):
                    if e < 4:
                        a, b = (i, j + (e & 1), k + (e >> 1)), (i + 1, j + (e & 1), k + (e >> 1))
                    elif e < 8:
                        a, b = (i + (e & 1), j, k + ((e >> 1) & 1)), (i + (e & 1), j + 1, k + ((e >> 1) & 1))
                    else:
                        a, b = (i + (e & 1), j + ((e >> 1) & 1), k), (i + (e & 1), j + ((e >> 1) & 1), k + 1)
                    p, q = F[a], F[b]
                    if (p < 0) != (q < 0):
                        t = p / (p - q)
                        x += a[0] + (b[0] - a[0]) * t
                        y += a[1] + (b[1] - a[1]) * t
                        z += a[2] + (b[2] - a[2]) * t
                        c += 1
                V[v, 0], V[v, 1], V[v, 2] = lo[0] + x / c * h, lo[1] + y / c * h, lo[2] + z / c * h
                W[v] = G[i, j, k]
    Q = np.empty((count * 3, 4), np.int32)
    m = 0
    for i in range(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                s = F[i, j, k] < 0
                if (F[i + 1, j, k] < 0) != s:
                    a, b, c, d = I[i, j - 1, k - 1], I[i, j, k - 1], I[i, j, k], I[i, j - 1, k]
                    Q[m] = (a, b, c, d) if s else (d, c, b, a)
                    m += 1
                if (F[i, j + 1, k] < 0) != s:
                    a, b, c, d = I[i - 1, j, k - 1], I[i - 1, j, k], I[i, j, k], I[i, j, k - 1]
                    Q[m] = (a, b, c, d) if s else (d, c, b, a)
                    m += 1
                if (F[i, j, k + 1] < 0) != s:
                    a, b, c, d = I[i - 1, j - 1, k], I[i, j - 1, k], I[i, j, k], I[i - 1, j, k]
                    Q[m] = (a, b, c, d) if s else (d, c, b, a)
                    m += 1
    return V, W, Q[:m]


@njit(cache=True)
def _at(F, lo, h, x, y, z):
    a, b, c = (x - lo[0]) / h, (y - lo[1]) / h, (z - lo[2]) / h
    i, j, k = min(max(int(a), 0), F.shape[0] - 2), min(max(int(b), 0), F.shape[1] - 2), min(max(int(c), 0), F.shape[2] - 2)
    f, g, e = a - i, b - j, c - k
    r = 0.0
    for p in range(2):
        for q in range(2):
            for s in range(2):
                r += (f if p else 1 - f) * (g if q else 1 - g) * (e if s else 1 - e) * F[i + p, j + q, k + s]
    return r


@njit(cache=True, parallel=True)
def shade(F, lo, h, V):
    """Normals, and how open each point is close by and further out (0 = deep crease, 1 = open)."""
    n = len(V)
    N = np.empty((n, 3), np.float32)
    A = np.empty((n, 2), np.float32)
    for v in prange(n):
        x, y, z = V[v]
        a = _at(F, lo, h, x + h, y, z) - _at(F, lo, h, x - h, y, z)
        b = _at(F, lo, h, x, y + h, z) - _at(F, lo, h, x, y - h, z)
        c = _at(F, lo, h, x, y, z + h) - _at(F, lo, h, x, y, z - h)
        L = math.sqrt(a * a + b * b + c * c) + 1e-9
        a, b, c = a / L, b / L, c / L
        N[v, 0], N[v, 1], N[v, 2] = a, b, c
        A[v, 0] = min(1.0, max(0.0, min(9.0, _at(F, lo, h, x + a * 0.010, y + b * 0.010, z + c * 0.010)) / 0.010))
        t = 0.0
        for s in (0.03, 0.06, 0.10):
            t += min(1.0, max(0.0, _at(F, lo, h, x + a * s, y + b * s, z + c * s) / s))
        A[v, 1] = t / 3
    return N, A


def sculpt(clay, h, amounts, box=None):
    """Returns points, faces, material group, normals and openness of a fine mesh."""
    P = clay.array()
    solid = P[P[:, 0] < SHELL]
    a = np.concatenate([solid[:, 1:4], solid[solid[:, 0] == LIMB][:, 4:7]])
    r = np.concatenate([solid[:, 7:10].max(1), solid[solid[:, 0] == LIMB][:, 7:10].max(1)])[:, None]
    lo, hi = (a - r).min(0) - 0.05, (a + r).max(0) + 0.05
    for q in P[P[:, 0] == SKIRT]:
        R = 1.3 * max(q[4], q[5], q[7], q[8])
        lo, hi = np.minimum(lo, [q[1] - R, q[2] - R + min(q[15], 0), q[6] - 0.05]), np.maximum(hi, [q[1] + R, q[2] + R + max(q[15], 0), q[3] + 0.05])
    if box is not None:
        lo, hi = np.maximum(lo, box[0]), np.minimum(hi, box[1])
    n = tuple(int(v) for v in np.ceil((hi - lo) / h))
    S = np.zeros(8)
    S[:len(amounts)] = amounts
    F, G = field(P, lo, n, h, S)
    V, W, Q = _nets(F, G, lo, h)
    N, A = shade(F, lo, h, V)
    return V, Q, W, N, A
