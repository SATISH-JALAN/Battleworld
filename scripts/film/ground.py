"""Real ground for the film camera: every crack, stone and grain near the lens is a shape, not a picture.

python scripts/film/ground.py mines_captive

The mesh fans out from the camera, so its squares are about as big as a pixel wherever you look.
"""
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import scipy.ndimage as nd
from numba import njit, prange

HERE = Path(__file__).resolve().parent
RAW, PUB = HERE / "raw", HERE.parent.parent / "public" / "assets" / "greenland"
META = json.loads((RAW / "land.json").read_text())
N, HALF = META["n"], META["half"]
H = np.fromfile(RAW / "height.f32", np.float32).reshape(N, N).astype(np.float64)
SPLAT = cv2.imread(str(PUB / "splat.webp"))[..., ::-1] / 255.0  # red rock, green forest, blue mud


def base(x, z):
    s = (N - 1) / (2 * HALF)
    return nd.map_coordinates(H, [(z + HALF) * s, (x + HALF) * s], order=3, mode="nearest")


def splat(x, z):
    n = SPLAT.shape[0]
    q = [np.clip((z / (2 * HALF) + 0.5) * n - 0.5, 0, n - 1), np.clip((x / (2 * HALF) + 0.5) * n - 0.5, 0, n - 1)]
    return np.stack([nd.map_coordinates(SPLAT[..., k], q, order=1, mode="nearest") for k in range(3)], -1)


@njit(cache=True)
def rnd(i, j, s):
    n = (i * 374761393 + j * 668265263 + s * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 16777215.0


@njit(cache=True)
def vn(x, y, s):
    i, j = int(np.floor(x)), int(np.floor(y))
    fx, fy = x - i, y - j
    u, v = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a = rnd(i, j, s) * (1 - u) + rnd(i + 1, j, s) * u
    b = rnd(i, j + 1, s) * (1 - u) + rnd(i + 1, j + 1, s) * u
    return (a * (1 - v) + b * v) * 2 - 1


@njit(cache=True)
def fb(x, y, wave, cell, s, o=9):
    """Layered noise that stops at the size of the mesh, so nothing smaller than a square can flicker."""
    a, r, w = 0.5, 0.0, wave
    for k in range(o):
        keep = min(1.0, max(0.0, (w / cell - 2.0) / 2.0))
        if keep <= 0:
            break
        r += a * keep * vn(x / w + 7.3 * k, y / w - 3.1 * k, s + k)
        w *= 0.47
        a *= 0.52
    return r


@njit(cache=True)
def stones(x, y, size, share, cell, s):
    """Stones half sunk in the ground. Returns height, which stone, and how much of one."""
    keep = min(1.0, max(0.0, (size * 0.5 / cell - 1.2) / 1.5))
    if keep <= 0:
        return 0.0, 0.0, 0.0
    ix, iy = int(np.floor(x / size)), int(np.floor(y / size))
    best, who = 0.0, 0.0
    for j in range(iy - 1, iy + 2):
        for i in range(ix - 1, ix + 2):
            if rnd(i, j, s) > share:
                continue
            r = size * (0.16 + 0.34 * rnd(i, j, s + 1) ** 2.2)
            cx, cy = (i + rnd(i, j, s + 2)) * size, (j + rnd(i, j, s + 3)) * size
            t = rnd(i, j, s + 4) * 6.2832
            dx, dy = x - cx, y - cy
            u, v = dx * np.cos(t) + dy * np.sin(t), -dx * np.sin(t) + dy * np.cos(t)
            u /= 0.72 + 0.5 * rnd(i, j, s + 5)
            # broken, not round: a few flat sides
            e = np.hypot(u, v)
            q = np.arctan2(v, u)
            e *= 1.0 + 0.10 * np.cos(q * 3 + t * 5) + 0.07 * np.cos(q * 5 + t * 9)
            if e < r:
                d = 1 - (e / r) ** 2
                hh = r * (0.55 + 0.5 * rnd(i, j, s + 6)) * min(np.sqrt(d) * 1.05, 0.62 + 0.38 * d)
                if hh > best:
                    best, who = hh, rnd(i, j, s + 7)
    return best * keep, who, (1.0 if best > 0 else 0.0) * keep


@njit(cache=True)
def cracks(x, y, size, s):
    """Distance to the nearest crack between dried plates, in sizes, and which plate."""
    x += size * (0.16 * vn(x / size * 1.3, y / size * 1.3, s + 50) + 0.05 * vn(x / size * 6, y / size * 6, s + 52))
    y += size * (0.16 * vn(x / size * 1.3 + 9, y / size * 1.3, s + 51) + 0.05 * vn(x / size * 6 + 5, y / size * 6, s + 53))
    px, py = x / size, y / size
    ix, iy = int(np.floor(px)), int(np.floor(py))
    f1, bx, by, who = 9e9, 0.0, 0.0, 0.0
    for j in range(iy - 1, iy + 2):
        for i in range(ix - 1, ix + 2):
            cx, cy = i + rnd(i, j, s), j + rnd(i, j, s + 1)
            d = (cx - px) ** 2 + (cy - py) ** 2
            if d < f1:
                f1, bx, by, who = d, cx, cy, rnd(i, j, s + 2)
    e = 9e9
    for j in range(iy - 2, iy + 3):
        for i in range(ix - 2, ix + 3):
            cx, cy = i + rnd(i, j, s), j + rnd(i, j, s + 1)
            dx, dy = cx - bx, cy - by
            l = np.hypot(dx, dy)
            if l > 1e-6:
                e = min(e, ((cx + bx) / 2 - px) * dx / l + ((cy + by) / 2 - py) * dy / l)
    return e, who


@njit(parallel=True, cache=True)
def detail(X, Z, cell, sp, feet, wild, steep):
    """Height to add, and what the ground is made of there: stone, which stone, crack, plate, dust, trodden."""
    n = X.size
    out = np.zeros((n, 8))
    for k in prange(n):
        x, z, c = X[k], Z[k], cell[k]
        rock, wood, mud = sp[k, 0], sp[k, 1], sp[k, 2]
        sand = max(0.0, 1 - rock - wood - mud)
        flat = 1.0 - steep[k]
        big = fb(x, z, 6.0, c, 11)
        h = 0.05 * big + 0.020 * fb(x, z, 0.9, c, 23)
        # dried mud breaks into plates, in patches
        dry = min(1.0, max(0.0, (vn(x / 9.0, z / 9.0, 71) * 0.7 + vn(x / 3.1, z / 3.1, 72) * 0.4 + mud * 1.4 + wild - 0.25) * 2.2)) * (1 - wood) * flat
        crack, plate = 0.0, 0.0
        if dry > 0.02 and c < 0.05:
            keep = min(1.0, max(0.0, (0.05 - c) / 0.03))
            for size, deep, s in ((0.46, 0.042, 81), (0.17, 0.014, 91)):
                e, w = cracks(x, z, size, s)
                wide = (0.030 + 0.05 * rnd(int(w * 1e6), 3, 5)) * max(0.15, 0.8 + 1.1 * vn(x / 0.9, z / 0.9, 77))
                gap = min(1.0, max(0.0, 1 - e / wide))
                curl = np.exp(-e * 9.0) * 0.35
                h += dry * keep * deep * (curl - gap * gap * (3 - 2 * gap) * 1.25 + 0.22 * (w - 0.5))
                if size > 0.3:
                    crack, plate = max(crack, gap * dry * keep), w
                else:
                    crack = max(crack, gap * dry * keep * 0.6)
        # wind-blown sand lies in low ripples and buries the cracks in places
        drift = min(1.0, max(0.0, (vn(x / 4.7 + 3, z / 4.7, 131) + 0.35 * vn(x / 1.3, z / 1.3, 132) + 0.1) * 2.5)) * sand * flat
        h = h * (1 - 0.55 * drift) + drift * 0.012
        if c < 0.035:
            a = x * 0.83 + z * 0.56 + 0.35 * vn(x / 1.1, z / 1.1, 141)
            h += drift * 0.0045 * np.sin(a * 6.2832 / 0.115 + 1.5 * vn(x / 0.6, z / 0.6, 142))
        # grit; everything larger is a stone of its own (extras.py)
        h += 0.0060 * (1 - 0.6 * drift) * fb(x, z, 0.11, c, 31)
        st, who, on = 0.0, 0.0, 0.0
        near = 0.5 + 0.5 * vn(x / 2.6, z / 2.6, 151)
        for size, share, s in ((0.05, 0.40, 181), (0.022, 0.45, 191)):
            q, w, o = stones(x, z, size, share * (0.35 + 1.3 * near) * (1 + 1.2 * rock) * (1 - 0.7 * drift) * (1 - 0.6 * wood), c, s)
            if q > st:
                st, who, on = q, w, o
        st *= flat
        trod = 1.0
        for f in range(feet.shape[0]):
            d = ((x - feet[f, 0]) ** 2 + (z - feet[f, 1]) ** 2) / feet[f, 2] ** 2
            if d < 4:
                trod = min(trod, min(1.0, max(0.0, (d - 0.5) / 1.5)))
        st *= 0.25 + 0.75 * trod
        out[k, 0], out[k, 1], out[k, 2], out[k, 3], out[k, 4], out[k, 5], out[k, 6] = h * (0.45 + 0.55 * trod) + st, on * (st > 0.002), who, crack * (0.3 + 0.7 * trod), plate, drift, 1 - trod
        out[k, 7] = steep[k]
    return out


def take(shot):
    m = json.loads((RAW / shot / "take.json").read_text())
    a = np.fromfile(RAW / shot / "take.f32", np.float32).reshape(m["frames"], -1)
    return m, a


def tracks(m, a, n=26):
    """Old footprints crossing the ground: this road is walked every day. Returns x, z, direction, size."""
    rng = np.random.default_rng(17)
    M = a[len(a) // 2, :16].reshape(4, 4)
    e, d = M[3, :3], -M[2, :3]
    out = []
    for _ in range(n):
        far = rng.uniform(1.5, 16)
        px, pz = e[0] + d[0] * far + rng.normal(0, 0.45 * far), e[2] + d[2] * far + rng.normal(0, 0.45 * far)
        t, big = rng.uniform(0, 6.283), rng.choice([0.29, 0.29, 0.46])
        for k in range(rng.integers(5, 14)):
            s = 1 if k % 2 else -1
            t += rng.normal(0, 0.06)
            px, pz = px + np.cos(t) * big * 2.5, pz + np.sin(t) * big * 2.5
            out.append((px - np.sin(t) * s * big * 0.42, pz + np.cos(t) * s * big * 0.42, t + rng.normal(0, 0.12), big))
    return np.array(out)


@njit(parallel=True, cache=True)
def tread(X, Z, cell, T):
    out = np.zeros(X.size)
    for k in prange(X.size):
        if cell[k] > 0.045:
            continue
        for i in range(T.shape[0]):
            dx, dz, L = X[k] - T[i, 0], Z[k] - T[i, 1], T[i, 3]
            if dx * dx + dz * dz > L * L:
                continue
            u, v = (dx * np.cos(T[i, 2]) + dz * np.sin(T[i, 2])) / L, (-dx * np.sin(T[i, 2]) + dz * np.cos(T[i, 2])) / L
            w = 0.17 + 0.05 * np.sin((u + 0.5) * 5.0) - 0.05 * np.exp(-((u + 0.05) / 0.16) ** 2)
            e = np.hypot(u / 0.5, v / w)
            in_ = min(1.0, max(0.0, (1.0 - e) / 0.22))
            rim = np.exp(-((e - 1.12) / 0.16) ** 2)
            deep = 0.022 * L / 0.29 * (0.7 + 0.6 * np.exp(-((u + 0.33) / 0.15) ** 2) + 0.4 * np.exp(-((u - 0.25) / 0.14) ** 2))
            h = -deep * in_ * in_ * (3 - 2 * in_) + 0.35 * deep * rim
            if abs(h) > abs(out[k]):
                out[k] = h
    return out


def walkers(m, a):
    """Where each foot is, through the shot: nobody stands on a boulder."""
    at, out = m["camera"], []
    for w in m["who"]:
        nb = len(w["bones"])
        M = a[:, at + 1 : at + 1 + nb * 16].reshape(-1, nb, 4, 4)
        for b in ("footL", "footR"):
            if b in w["bones"]:
                p = M[:, w["bones"].index(b), 3, :3]
                out.append(np.column_stack([p[::6, 0], p[::6, 2], np.full(len(p[::6]), 0.34 * w["size"] ** 1.0 * (1.5 if w["model"] in ("hulk", "red_king", "doc_green") else 1.1))]))
        at += 1 + nb * 16 + (16 if w["prop"] else 0)
    return np.vstack(out) if out else np.zeros((0, 3))


@njit(cache=True)
def pillar(x, y, s):
    """Upright blocks between the joints: how far to the nearest joint, and a number for the block."""
    ix, iy = int(np.floor(x)), int(np.floor(y))
    a, b, w = 9.0, 9.0, 0.0
    for j in range(iy - 1, iy + 2):
        for i in range(ix - 1, ix + 2):
            u, v = rnd(i, j, s), rnd(i, j, s + 1)
            d = np.hypot(i + u - x, j + v - y)
            if d < a:
                a, b, w = d, a, rnd(i, j, s + 2)
            elif d < b:
                b = d
    return b - a, w


@njit(cache=True, parallel=True)
def ledges(X, Z, H, cell):
    """How far a cliff stands out, in metres: hard beds stick out, soft ones wear back, joints cut it into upright blocks."""
    out = np.zeros(len(X))
    for k in prange(len(X)):
        x, z, h, c = X[k], Z[k], H[k], cell[k]
        lean = 1.6 * vn(x / 46, z / 46, 71) + 0.35 * vn(x / 9, z / 9, 72)
        v = 0.0
        for thick, deep, s in ((5.2, 1.0, 11), (1.7, 0.42, 23), (0.55, 0.13, 37)):
            if c > thick * 0.35:
                continue
            t = h / thick + lean * 2.7 / thick + 0.10 * vn(x / (thick * 0.8), z / (thick * 0.8), s + 5)
            i = np.floor(t)
            f = t - i
            a, b = rnd(int(i), 3, s), rnd(int(i) + 1, 3, s)
            q = min(1.0, max(0.0, (f - 0.80) / 0.20))
            q = q * q * (3 - 2 * q)
            v += deep * ((a * (1 - q) + b * q) - 0.5 - 0.22 * f)
        wx, wz = x + 1.5 * vn(x / 5, z / 5, 81) + 0.4 * vn(x / 1.4, h / 1.4, 82), z + 1.5 * vn(x / 5 + 9, z / 5, 83) + 0.4 * vn(z / 1.4, h / 1.4, 84)
        for size, deep, s in ((7.5, 0.95, 5), (2.6, 0.34, 15)):
            if c > size * 0.3:
                continue
            e, w = pillar(wx / size, wz / size, s)
            v += deep * ((w - 0.5) * 0.8 - 0.75 * np.exp(-((e / 0.10) ** 2)))
        v += 0.45 * fb(x + h * 0.6, z - h * 0.8, 2.6, c, 91)
        out[k] = v
    return out


INDOORS = ("paving", "inside", "cave", "hall", "bright", "skyroom", "lab")  # rooms with a floor of their own


def fineness(shot):
    """Rows and columns of the ground: fewer under a room's floor, and fewer for the main story, whose pictures hold many people."""
    m = json.loads((RAW / shot / "take.json").read_text())
    parts = m.get("parts") or []; full = any(p[0] in ("horde", "crowd") for p in parts)
    return (240, 320) if any(p[0] in INDOORS for p in parts) else (700, 930) if shot.startswith("sw") and full and m.get("land", {}).get("like") != "shield" else (600, 800) if shot.startswith("sw") and m.get("land", {}).get("like") == "shield" else (860, 1140) if shot.startswith("sw") else (1200, 1600)


def build(shot, wild=0.0, rows=None, cols=None):
    if rows is None:
        rows, cols = fineness(shot)
    t = time.time()
    m, a = take(shot)
    M = a[:, :16].reshape(-1, 4, 4)
    eye, fwd = M[:, 3, :3], -M[:, 2, :3]
    mid, d = eye.mean(0), fwd.mean(0)
    asp, fov = m["aspect"], np.radians(a[:, 16].max())
    side = np.arctan(np.tan(fov / 2) * max(asp, 1.0)) + np.radians(9) + np.ptp(np.arctan2(fwd[:, 0], fwd[:, 2])) / 2
    yaw = np.arctan2(d[0], d[2])
    low = max(0.35, float((eye[:, 1] - base(eye[:, 0], eye[:, 2])).min()))
    move = np.linalg.norm(eye - mid, axis=1).max()
    back = mid[[0, 2]] - np.array([np.sin(yaw), np.cos(yaw)]) * (move + 0.8)
    near = max(0.25, 0.35 * low)
    r = near * (520 / near) ** (np.linspace(0, 1, rows) ** 0.92)
    q = yaw + np.linspace(-side, side, cols)
    R, Q = np.meshgrid(r, q, indexing="ij")
    X, Z = back[0] + R * np.sin(Q), back[1] + R * np.cos(Q)
    cell = np.maximum(np.gradient(r)[:, None] * np.ones_like(Q), R * (2 * side / cols))
    feet = walkers(m, a)
    b = base(X.ravel(), Z.ravel())
    sp = splat(X.ravel(), Z.ravel())
    e = 0.8
    gx, gz = (base(X.ravel() + e, Z.ravel()) - base(X.ravel() - e, Z.ravel())) / (2 * e), (base(X.ravel(), Z.ravel() + e) - base(X.ravel(), Z.ravel() - e)) / (2 * e)
    up = 1 / np.sqrt(1 + gx**2 + gz**2)
    steep = np.clip((0.90 - up) / 0.16, 0, 1)
    D = detail(X.ravel(), Z.ravel(), cell.ravel(), sp, feet, wild, steep)
    soft = (1 - steep) * np.clip(1 - D[:, 3] * 1.5, 0.15, 1) * (1 - 0.8 * sp[:, 0]) * (b > 0.4)
    step = tread(X.ravel(), Z.ravel(), cell.ravel(), tracks(m, a)) * soft
    D[:, 0] = np.where(step < 0, D[:, 0] * (1 + step / 0.05).clip(0.3, 1), D[:, 0]) + step
    D[:, 6] = np.maximum(D[:, 6], np.clip(-step / 0.03, 0, 0.8))
    # cliffs are carved sideways, out of the slope, but never where somebody stands or right at the lens
    size = np.maximum(np.hypot(gx, gz), 1e-3)
    cut = steep * np.clip((R.ravel() - 2.5) / 6, 0, 1)
    for f in np.unique(np.round(np.asarray(feet).reshape(-1, np.asarray(feet).shape[-1])[:, :2] / 0.7) * 0.7, axis=0) if len(feet) else []:
        cut *= np.clip((np.hypot(X.ravel() - f[0], Z.ravel() - f[1]) - 1.2) / 2.5, 0, 1)
    out = cut * ledges(X.ravel(), Z.ravel(), b, cell.ravel())
    X, Z = X - (out * gx / size).reshape(X.shape), Z - (out * gz / size).reshape(Z.shape)
    Y = (b + D[:, 0]).reshape(X.shape)
    # coarse land everywhere else, sunk a little where the fine mesh lies
    k = 2
    gx = np.linspace(-HALF, HALF, N)[::k]
    GX, GZ = np.meshgrid(gx, gx)
    GY = H[::k, ::k] - 0.5
    if m.get("world"):
        import importlib
        GX, GY, GZ = importlib.import_module(f"{m['world']}_land").coarse()
    u = np.linspace(-160, 160, 161); u, v = np.meshgrid(u, u); near = base(u.ravel(), v.ravel()).reshape(u.shape)  # the true heights around the middle of the set, for whoever stands outside the fine mesh (under a high camera)
    np.savez(RAW / shot / "ground.npz", X=X.astype("f4"), Y=Y.astype("f4"), Z=Z.astype("f4"), A=D[:, 1:].astype("f4"), sp=sp.astype("f4"), base=b.astype("f4"), GX=GX.astype("f4"), GY=GY.astype("f4"), GZ=GZ.astype("f4"), feet=feet, near=near.astype("f4"))
    print(f"{shot}: ground of {X.size / 1e6:.1f} million points, camera {low:.2f} m above it, {time.time() - t:.1f} s")


if __name__ == "__main__":
    sys.modules["ground"] = sys.modules["__main__"]
    for s in sys.argv[1:]:
        meta = json.loads((RAW / s / "take.json").read_text())
        w = meta.get("world")
        if w:  # another domain: its own hills
            import importlib
            land = importlib.import_module(f"{w}_land")
            if hasattr(land, "use"):
                land.use(meta)
            base, splat = land.base, land.splat
        build(s)
