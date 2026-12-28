"""Shapes Greenland's ground. App design, not story: only the place positions come from data/greenland.json.

  python scripts/bake/terrain.py

Writes public/assets/greenland/: height.dat, far.dat, ground.webp, splat.webp and terrain.json.
Water is at height 0. x is east, z is south, in metres.
"""
import gzip
import json
import time
from pathlib import Path

import cv2
import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "public/assets/greenland"
OUT.mkdir(parents=True, exist_ok=True)
DATA = json.loads((ROOT / "data/greenland.json").read_text(encoding="utf-8"))
P = {p["id"]: p["xz"] for p in DATA["places"]}

HALF, N = 600.0, 1025
FAR_HALF, FAR_N = 4200.0, 257
SUN = np.array([-0.86, 0.40, 0.22])
SUN /= np.linalg.norm(SUN)
ROCK = (285.0, -285.0)  # centre of the red rock the fortress stands on
ROCK_TOP = 66.0

RIVER = np.array([[-222, -10], [-205, 40], [-196, 95], [-212, 150], [-206, 205], [-178, 255], [-172, 300], [-190, 360], [-196, 420], [-190, 600]], float)
FANGS = [(34, 42, 74, 62), (56, 2, 122, 72), (160, 24, 112, 74), (200, 58, 66, 54), (10, 66, 38, 42), (128, 70, 34, 38), (146, -26, 58, 48), (28, -28, 44, 44), (205, 10, 48, 44)]


@njit(cache=True)
def h2(ix, iy, s):
    n = (ix * 374761393 + iy * 668265263 + s * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 16777215.0


@njit(cache=True)
def vnoise(x, y, s):
    ix, iy = int(np.floor(x)), int(np.floor(y))
    fx, fy = x - ix, y - iy
    u = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
    v = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a = h2(ix, iy, s) * (1 - u) + h2(ix + 1, iy, s) * u
    b = h2(ix, iy + 1, s) * (1 - u) + h2(ix + 1, iy + 1, s) * u
    return (a * (1 - v) + b * v) * 2 - 1


@njit(cache=True)
def fbm(x, y, o, s):
    a, r = 0.5, 0.0
    for i in range(o):
        r += a * vnoise(x, y, s + i)
        x, y = 1.6 * x + 1.2 * y + 3.1, -1.2 * x + 1.6 * y + 1.7
        a *= 0.5
    return r


@njit(cache=True)
def ridge(x, y, o, s):
    a, r, w = 0.5, 0.0, 1.0
    for i in range(o):
        n = 1 - abs(vnoise(x, y, s + i))
        n = n * n * w
        w = min(1.0, max(0.0, n * 1.8))
        r += a * n
        x, y = 1.6 * x + 1.2 * y + 3.1, -1.2 * x + 1.6 * y + 1.7
        a *= 0.5
    return r


@njit(cache=True)
def ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


@njit(cache=True)
def seg_dist(px, pz, pts):
    best = 1e9
    for i in range(len(pts) - 1):
        ax, az, bx, bz = pts[i, 0], pts[i, 1], pts[i + 1, 0], pts[i + 1, 1]
        t = ((px - ax) * (bx - ax) + (pz - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2)
        t = min(1.0, max(0.0, t))
        d = np.hypot(px - ax - t * (bx - ax), pz - az - t * (bz - az))
        best = min(best, d)
    return best


@njit(cache=True)
def coast(x):
    c = 338 + 26 * fbm(x * 0.006, 3.3, 4, 11) + 10 * fbm(x * 0.03, 1.3, 3, 14)
    return c - 78 * np.exp(-(((x - 150) / 62) ** 2))


@njit(cache=True)
def base(x, z, fangs, rock):
    """The land before rain. Works at any distance, so the horizon uses it too."""
    wx, wz = x + 22 * fbm(x * 0.008, z * 0.008, 3, 41), z + 22 * fbm(x * 0.008, z * 0.008, 3, 47)
    h = 11 + 9 * fbm(x * 0.0042, z * 0.0042, 5, 1) + 2.2 * fbm(x * 0.022, z * 0.022, 4, 5)
    # wind-blown dunes in the southern desert
    dn = np.exp(-(((x + 20) / 190) ** 2 + ((z - 262) / 95) ** 2))
    u = (x * 0.35 + z + 16 * fbm(x * 0.012, z * 0.012, 3, 21)) * 0.045
    saw = u - np.floor(u)
    dune = (saw / 0.72 if saw < 0.72 else (1 - saw) / 0.28)
    h += dn * (3.4 * dune * dune * (3 - 2 * dune) * (0.6 + 0.8 * vnoise(x * 0.011, z * 0.011, 31)) - 1.0)
    # Fang Mountain: separate teeth with a pass between the two tallest
    m = 0.0
    for i in range(len(fangs)):
        fx, fz, fh, fr = fangs[i]
        d = np.hypot(wx - fx, wz - fz) / fr
        if d < 1.6:
            t = max(0.0, 1 - d / 1.6)
            m = max(m, fh * (0.35 * t * t + 0.65 * t ** 3.1) * (0.80 + 0.42 * ridge(x * 0.021 + i, z * 0.021, 5, 60)))
    h = max(h, h * 0.4 + m) if m > 0 else h
    # the red rock under the fortress: steep sided, flat on top
    d = np.hypot(x - rock[0], z - rock[1]) + 9 * fbm(x * 0.03, z * 0.03, 4, 71)
    top = rock[2] + 1.6 * fbm(x * 0.05, z * 0.05, 3, 75)
    k = 1 - ss(44, 64, d)
    ledge = 1 - ss(58, 96, d)
    h = h * (1 - ledge) + (14 + 9 * fbm(x * 0.03, z * 0.03, 3, 77)) * ledge
    h = h * (1 - k) + top * k
    # badlands: tight gullies
    b = np.exp(-(((x - 262) / 88) ** 2 + ((z - 112) / 78) ** 2))
    h += b * (46 * ridge(x * 0.011, z * 0.011, 6, 81) ** 1.2 - 7)
    # a few lone buttes in the barrens and beyond
    c = vnoise(x * 0.0068 + 4, z * 0.0068 - 2, 91)
    far = ss(330, 520, max(abs(x), abs(z)))
    bt = ss(0.60, 0.70, c + 0.13 * fbm(x * 0.03, z * 0.03, 3, 93))
    h += bt * far * (52 + 34 * vnoise(x * 0.0021, z * 0.0021, 95) + 7 * ridge(x * 0.02, z * 0.02, 4, 97))
    # distant ranges, north and east
    R = np.hypot(x, z)
    n = ss(900, 2600, R) * ss(-0.35, 0.25, -z / (R + 1) + 0.35 * x / (R + 1))
    h += n * 430 * ridge(x * 0.0011, z * 0.0011, 7, 101) ** 1.5
    # layered stone: hard bands stand as cliffs, soft bands lie back as slopes
    e = h - 17.0
    if e > 0:
        L = 12.5 + 5 * vnoise(x * 0.0016, z * 0.0016, 111)
        u = e / L + 0.55 * fbm(x * 0.009, z * 0.009, 4, 113)
        f = u - np.floor(u)
        g = 0.22 * f + 0.78 * ss(0.38, 0.62, f)
        h += (np.floor(u) + g - u) * L * ss(0.0, 9.0, e) * (1 - k * ss(rock[2] - 9, rock[2] - 3, h)) * (0.65 + 0.5 * vnoise(x * 0.013, z * 0.013, 117))
    # sea
    s = z - coast(x)
    if s > -46:
        shore = ss(-46, 10, s)
        h = h * (1 - shore) + (-1.2 - 0.05 * max(0.0, s)) * shore
        h = max(h, -24.0)
    return h


@njit(parallel=True, cache=True)
def grid_base(n, half, fangs, rock):
    H = np.zeros((n, n))
    for j in prange(n):
        for i in range(n):
            H[j, i] = base(-half + 2 * half * i / (n - 1), -half + 2 * half * j / (n - 1), fangs, rock)
    return H


@njit(cache=True)
def erode(H, drops, seed, cell):
    """Rain: each drop runs downhill, digs where it is fast and drops sand where it slows."""
    np.random.seed(seed)
    n = H.shape[0]
    flow = np.zeros_like(H)
    for _ in range(drops):
        x, y = np.random.random() * (n - 3) + 1, np.random.random() * (n - 3) + 1
        dx = dy = 0.0
        speed, water, sed = 1.0, 1.0, 0.0
        for _ in range(64):
            i, j = int(x), int(y)
            u, v = x - i, y - j
            a, b, c, d = H[j, i], H[j, i + 1], H[j + 1, i], H[j + 1, i + 1]
            gx = (b - a) * (1 - v) + (d - c) * v
            gy = (c - a) * (1 - u) + (d - b) * u
            h = a * (1 - u) * (1 - v) + b * u * (1 - v) + c * (1 - u) * v + d * u * v
            if h < -1.0:
                break
            dx = dx * 0.12 - gx * 0.88
            dy = dy * 0.12 - gy * 0.88
            L = np.hypot(dx, dy)
            if L < 1e-6:
                break
            dx, dy = dx / L, dy / L
            nx, ny = x + dx, y + dy
            if nx < 1 or ny < 1 or nx >= n - 2 or ny >= n - 2:
                break
            p, q = int(nx), int(ny)
            uu, vv = nx - p, ny - q
            hn = H[q, p] * (1 - uu) * (1 - vv) + H[q, p + 1] * uu * (1 - vv) + H[q + 1, p] * (1 - uu) * vv + H[q + 1, p + 1] * uu * vv
            dh = hn - h
            cap = max(-dh, 0.012) * speed * water * 5.0
            flow[j, i] += water
            if sed > cap or dh > 0:
                dep = min(dh, sed) if dh > 0 else (sed - cap) * 0.28
                sed -= dep
                H[j, i] += dep * (1 - u) * (1 - v)
                H[j, i + 1] += dep * u * (1 - v)
                H[j + 1, i] += dep * (1 - u) * v
                H[j + 1, i + 1] += dep * u * v
            else:
                er = min((cap - sed) * 0.28, -dh)
                sed += er
                for oj in range(-1, 3):
                    for oi in range(-1, 3):
                        ww = max(0.0, 1.9 - np.hypot(oi - u, oj - v)) / 10.4
                        jj, ii = j + oj, i + oi
                        if 0 <= jj < n and 0 <= ii < n:
                            H[jj, ii] -= er * ww
            speed = np.sqrt(max(0.05, speed * speed - dh * 2.2 / cell))
            water *= 0.985
            x, y = nx, ny
    return flow


@njit(parallel=True, cache=True)
def carve(H, half, river, lake):
    n = H.shape[0]
    for j in prange(n):
        for i in range(n):
            x, z = -half + 2 * half * i / (n - 1), -half + 2 * half * j / (n - 1)
            w = 2.5 * fbm(x * 0.05, z * 0.05, 3, 121)
            d = seg_dist(x, z, river) + w
            k = 1 - ss(6, 42, d)
            H[j, i] = H[j, i] * (1 - k) + min(H[j, i], 1.7 + 0.06 * d) * k
            k = 1 - ss(3.5, 11, d)
            H[j, i] = H[j, i] * (1 - k) + (-2.4) * k
            d = np.hypot((x - lake[0]) * 0.92, (z - lake[1]) * 1.06) + 13 * fbm(x * 0.022, z * 0.022, 4, 131)
            k = 1 - ss(58, 104, d)
            H[j, i] = H[j, i] * (1 - k) + min(H[j, i], 1.6 + 0.05 * d) * k
            k = 1 - ss(38, 66, d)
            H[j, i] = H[j, i] * (1 - k) + (-7.5) * k
    return H


@njit(cache=True)
def level(H, half, cx, cz, r0, r1, to):
    n = H.shape[0]
    for j in range(n):
        for i in range(n):
            x, z = -half + 2 * half * i / (n - 1), -half + 2 * half * j / (n - 1)
            k = 1 - ss(r0, r1, np.hypot(x - cx, z - cz))
            if k > 0:
                H[j, i] = H[j, i] * (1 - k * 0.92) + (to + 0.5 * fbm(x * 0.06, z * 0.06, 3, 141)) * k * 0.92


@njit(cache=True)
def ramp(H, half, cx, cz, a0, a1, r0, r1, h0, h1):
    """A walkable road that winds up the red rock."""
    n = H.shape[0]
    for j in range(n):
        for i in range(n):
            x, z = -half + 2 * half * i / (n - 1) - cx, -half + 2 * half * j / (n - 1) - cz
            r = np.hypot(x, z)
            if r > 90 or r < 30:
                continue
            a = np.degrees(np.arctan2(z, x))
            t = min(1.0, max(0.0, (a - a0) / (a1 - a0)))
            off = max(0.0, a0 - a, a - a1) * r * 0.01745
            k = (1 - ss(4.0, 8.5, abs(r - (r0 + (r1 - r0) * t)))) * (1 - ss(2, 9, off))
            H[j, i] = H[j, i] * (1 - k) + (h0 + (h1 - h0) * t) * k


@njit(parallel=True, cache=True)
def light(H, cell, sun):
    """Sky visibility (ambient) and sun visibility with soft edges, by walking the height map."""
    n = H.shape[0]
    ao, sh = np.zeros_like(H), np.zeros_like(H)
    ln = np.hypot(sun[0], sun[2])
    sx, sz, st = sun[0] / ln, sun[2] / ln, sun[1] / ln
    for j in prange(n):
        for i in range(n):
            h0 = H[j, i]
            occ = 0.0
            for a in range(12):
                t = 2 * np.pi * (a + 0.5) / 12
                cx, cy, best, s = np.cos(t), np.sin(t), 0.0, 1.5
                while s < 90:
                    x, y = int(i + cx * s), int(j + cy * s)
                    if x < 0 or y < 0 or x >= n or y >= n:
                        break
                    best = max(best, (H[y, x] - h0) / (s * cell))
                    s *= 1.32
                occ += best / np.sqrt(1 + best * best)
            ao[j, i] = 1 - occ / 12
            m, s = 1.0, 2.0
            while s < 760:
                x, y = i + sx * s, j + sz * s
                if x < 0 or y < 0 or x >= n - 1 or y >= n - 1:
                    break
                p, q = int(x), int(y)
                u, v = x - p, y - q
                hh = H[q, p] * (1 - u) * (1 - v) + H[q, p + 1] * u * (1 - v) + H[q + 1, p] * (1 - u) * v + H[q + 1, p + 1] * u * v
                gap = h0 + 0.35 + st * s * cell - hh
                m = min(m, 0.5 + 0.5 * gap / (0.018 * s * cell + 0.25))
                if m <= 0:
                    m = 0.0
                    break
                s += 1.0 + s * 0.012
            sh[j, i] = max(0.0, min(1.0, m))
    return ao, sh


def far_axis():
    """Where the far land's points stand along each side: every 20 m under the near land, 12 m just outside it, then wider and wider."""
    inner, first, k = 30, 12.0, FAR_N // 2 - 30
    a, b = 1.0001, 1.2
    for _ in range(80):
        r = (a + b) / 2
        a, b = (r, b) if first * (r**k - 1) / (r - 1) < FAR_HALF - HALF else (a, r)
    out = HALF + np.r_[0, np.cumsum(first * a ** np.arange(k))]
    out[-1] = FAR_HALF
    half = np.r_[np.linspace(0, HALF, inner + 1)[:-1], out]
    return np.r_[-half[:0:-1], half]


def far_land(axis, fangs, rock):
    """The land out to the horizon, worn by rain on a fine map, then measured where the points stand."""
    M = 1401
    B = grid_base(M, FAR_HALF, fangs, rock)
    F, cell = B.copy(), 2 * FAR_HALF / (M - 1)
    erode(F, 1_100_000, 5, cell)
    F = cv2.GaussianBlur(F, (0, 0), 0.6)
    ax = np.abs(np.linspace(-FAR_HALF, FAR_HALF, M))
    e = np.clip((np.maximum(ax[:, None], ax[None, :]) - HALF - 10) / 90, 0, 1)
    e *= 0.50  # full rain would round the table mountains into hills
    F = B * (1 - e) + F * e
    at = ((axis + FAR_HALF) / cell).astype(np.float32)
    X, Y = np.meshgrid(at, at)
    G = cv2.remap(F.astype(np.float32), X, Y, cv2.INTER_LINEAR).astype(np.float64)
    # along the seam both lands must agree exactly
    for j, i in zip(*np.nonzero(np.abs(np.maximum(np.abs(axis[:, None]), np.abs(axis[None, :])) - HALF) < 1)):
        G[j, i] = base(axis[i], axis[j], fangs, rock)
    return G


def seam(H, axis, fangs, rock):
    """The far land runs straight between its points. The last metres of the near land bend to follow it, so no gap shows from above."""
    line = np.linspace(-HALF, HALF, N)
    on = axis[np.abs(axis) <= HALF + 0.01]
    near = np.clip((np.abs(line) - (HALF - 45)) / 45, 0, 1) ** 2
    for side in (-1, 1):
        for turn in (False, True):
            b = np.interp(line, on, [base(v, side * HALF, fangs, rock) if not turn else base(side * HALF, v, fangs, rock) for v in on])
            k = near * (np.sign(line) == side)
            G = H.T if turn else H  # rows are z, columns are x
            G += k[:, None] * (b - G[-1 if side > 0 else 0])[None, :]


def save_height(name, H, lo, hi):
    q = np.clip((H - lo) / (hi - lo) * 65535 + 0.5, 0, 65535).astype(np.int64)
    d = q.copy()
    d[:, 1:] = q[:, 1:] - q[:, :-1]
    d[1:, 0] = q[1:, 0] - q[:-1, 0]
    z = ((d << 1) ^ (d >> 63)) & 0x1FFFF  # zigzag keeps small steps small
    z = (z & 0xFFFF).astype(np.uint16) if z.max() < 65536 else None
    assert z is not None, "height step too large"
    raw = np.concatenate([(z & 255).astype(np.uint8).ravel(), (z >> 8).astype(np.uint8).ravel()]).tobytes()
    (OUT / name).write_bytes(gzip.compress(raw, 9, mtime=0))
    print(name, (OUT / name).stat().st_size // 1024, "KB")


def main():
    t = time.time()
    fangs = np.array(FANGS, float)
    rock = np.array([*ROCK, ROCK_TOP])
    B = grid_base(N, HALF, fangs, rock)
    H = B.copy()
    cell = 2 * HALF / (N - 1)
    flow = erode(H, 650_000, 3, cell)
    H = cv2.GaussianBlur(H, (0, 0), 0.55)
    # keep the outer edge untouched so it meets the horizon mesh exactly
    ax = np.abs(np.linspace(-HALF, HALF, N))
    e = np.clip((np.maximum(ax[:, None], ax[None, :]) - 520) / 60, 0, 1)
    H = H * (1 - e) + B * e
    H = carve(H, HALF, RIVER, np.array(P["gamma_lake"], float))
    level(H, HALF, 214.0, -214.0, 26, 62, 13.0)  # the town
    level(H, HALF, *ROCK, 34, 46, ROCK_TOP)  # the fortress floor
    ramp(H, HALF, *ROCK, 12.0, 128.0, 66.0, 47.0, 15.0, ROCK_TOP)
    level(H, HALF, -60.0, 300.0, 8, 26, float(H[int((300 + HALF) / cell), int((-60 + HALF) / cell)]))
    axis = far_axis()
    seam(H, axis, fangs, rock)
    print("shape", round(time.time() - t, 1), "s", H.min().round(1), H.max().round(1))

    lo, hi = -30.0, 450.0
    save_height("height.dat", H, lo, hi)
    F = far_land(axis, fangs, rock)
    print("far land", F.min().round(1), F.max().round(1))
    save_height("far.dat", F, lo, hi)

    # maps at 2048
    S = 2048
    U = cv2.resize(H.astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC).astype(np.float64)
    c2 = 2 * HALF / S
    ao, sh = light(U, c2, SUN)
    gx = cv2.Sobel(U, cv2.CV_64F, 1, 0, ksize=3, scale=1 / 8) / c2
    gz = cv2.Sobel(U, cv2.CV_64F, 0, 1, ksize=3, scale=1 / 8) / c2
    ny = 1 / np.sqrt(1 + gx * gx + gz * gz)
    ao = cv2.GaussianBlur(ao, (0, 0), 1.0)
    sh = cv2.GaussianBlur(sh, (0, 0), 0.8)
    rgb = np.dstack([sh, ao, np.clip(cv2.resize(np.log1p(flow), (S, S)) / 7, 0, 1)])
    cv2.imwrite(str(OUT / "ground.webp"), (np.clip(rgb, 0, 1)[:, :, ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88])

    X, Z = np.meshgrid(np.linspace(-HALF, HALF, S), np.linspace(-HALF, HALF, S))
    rng = np.random.default_rng(1)
    nz = cv2.GaussianBlur(rng.random((S, S)), (0, 0), 14)
    nz = (nz - nz.mean()) / nz.std()
    n2 = cv2.GaussianBlur(rng.random((S, S)), (0, 0), 3)
    n2 = (n2 - n2.mean()) / n2.std()
    j = P["jungle"]
    dj = np.hypot((X - j[0]) / 1.0, (Z - j[1]) / 1.25)
    riv = np.full((S, S), 1e9)
    for a, b in zip(RIVER[:-1], RIVER[1:]):
        L = ((b - a) ** 2).sum()
        tt = np.clip(((X - a[0]) * (b[0] - a[0]) + (Z - a[1]) * (b[1] - a[1])) / L, 0, 1)
        riv = np.minimum(riv, np.hypot(X - a[0] - tt * (b[0] - a[0]), Z - a[1] - tt * (b[1] - a[1])))
    lake = np.hypot(X - P["gamma_lake"][0], Z - P["gamma_lake"][1])
    sm = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
    forest = np.maximum(1 - sm(88, 138, dj + nz * 10), 0.95 * (1 - sm(22, 62, riv + nz * 9)))
    forest = np.maximum(forest, 0.8 * (1 - sm(72, 112, lake + nz * 9)))
    forest *= sm(0.80, 0.90, ny + n2 * 0.01) * sm(0.5, 2.0, U) * (1 - sm(34, 52, U + nz * 3))
    dk = np.hypot(X - 225, Z + 225)
    mud = 1 - sm(70, 150, dk + nz * 14)
    mud = np.maximum(mud, 0.9 * (1 - sm(0.4, 2.2, U + n2 * 0.25)) * (Z < 300))
    bar = 1 - sm(70, 160, np.hypot(X - P["barrens"][0], (Z - P["barrens"][1]) * 1.3) + nz * 16)
    mud = np.maximum(mud, 0.72 * bar) * (1 - forest)
    rk = 1 - sm(0.76, 0.90, ny + n2 * 0.018)
    spl = np.dstack([rk, forest * (1 - rk * 0.8), mud * (1 - rk)])
    cv2.imwrite(str(OUT / "splat.webp"), (np.clip(spl, 0, 1)[:, :, ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 85])

    meta = dict(half=HALF, n=N, farHalf=FAR_HALF, farN=FAR_N, farAxis=[round(float(v), 1) for v in axis], lo=lo, hi=hi, sun=[round(float(v), 5) for v in SUN], rock=[*ROCK, ROCK_TOP], town=[214.0, -214.0], river=RIVER.tolist())
    (OUT / "terrain.json").write_text(json.dumps(meta), encoding="utf-8")

    # a quick look from above, for checking
    lit = np.clip((-gx * SUN[0] + SUN[1] - gz * SUN[2]) * ny, 0, 1) * sh + 0.25 * ao
    col = np.ones((S, S, 3)) * [0.62, 0.30, 0.18]
    for w, c in ((spl[:, :, 0], [0.42, 0.24, 0.17]), (spl[:, :, 1], [0.12, 0.22, 0.08]), (spl[:, :, 2], [0.33, 0.22, 0.16])):
        col = col * (1 - w[:, :, None]) + np.array(c) * w[:, :, None]
    col = np.where(U[:, :, None] < 0, [0.05, 0.14, 0.15], col * lit[:, :, None] * 1.5)
    img = (np.clip(col, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[:, :, ::-1].copy()
    for p in DATA["places"]:
        c = tuple(int((v + HALF) / (2 * HALF) * S) for v in p["xz"])
        cv2.circle(img, c, 7, (255, 255, 255), 2)
        cv2.putText(img, p["name"][:26], (c[0] + 12, c[1] + 5), 0, 0.7, (255, 255, 255), 2)
    cv2.imwrite(str(ROOT / "docs/research/images/terrain_top.jpg"), cv2.resize(img, (1024, 1024), interpolation=cv2.INTER_AREA))
    at = lambda x, z: H[int((z + HALF) / cell), int((x + HALF) / cell)]
    # can the fortress be seen from the start?
    a, b = np.array([-60, 300]), np.array(ROCK)
    ha, hb = at(*a) + 3, ROCK_TOP + 35
    worst = min((ha + (hb - ha) * k) - at(*(a + (b - a) * k)) for k in np.linspace(0.02, 0.88, 300))
    print("spawn height", at(-60, 300).round(1), "clear line to the fortress tower:", round(float(worst), 1), "m")
    print("done", round(time.time() - t, 1), "s", {f.name: f.stat().st_size // 1024 for f in OUT.iterdir()})


main()
