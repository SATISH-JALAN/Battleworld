"""Combines Blender's modelled leaves and stones with generated ground into repeating game textures.

  python scripts/bake/materials.py       (after scripts/blender/surfaces.py)

Seven layers, in this order: sand, rock, forest, mud, metal, adobe, bark. For each one:
  <name>_c.webp   colour
  <name>_n.webp   direction x, direction y, height
"""
from pathlib import Path

import cv2
import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent.parent
RAW, OUT = ROOT / "scripts/bake/raw", ROOT / "public/assets/textures"
OUT.mkdir(parents=True, exist_ok=True)
S = 1024


@njit(cache=True)
def h2(x, y, s, p):
    x, y = x % p, y % p
    n = (x * 374761393 + y * 668265263 + s * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 16777215.0


@njit(parallel=True, cache=True)
def noise(p0, octs, seed, gain, ridged):
    """Noise that repeats exactly at the tile edge."""
    out = np.zeros((S, S))
    for j in prange(S):
        for i in range(S):
            a, r, p = 0.5, 0.0, p0
            for o in range(octs):
                x, y = i / S * p, j / S * p
                ix, iy = int(x), int(y)
                u, v = x - ix, y - iy
                u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
                n = (h2(ix, iy, seed + o, p) * (1 - u) + h2(ix + 1, iy, seed + o, p) * u) * (1 - v) + (h2(ix, iy + 1, seed + o, p) * (1 - u) + h2(ix + 1, iy + 1, seed + o, p) * u) * v
                if ridged:
                    n = 1 - abs(2 * n - 1)
                r += a * n
                a *= gain
                p *= 2
            out[j, i] = r
    return out / (0.5 * (1 - gain**octs) / (1 - gain))


@njit(parallel=True, cache=True)
def cells(p, seed, wx, wy):
    """Distance to the nearest crack between cells, and a random value per cell."""
    d, c = np.zeros((S, S)), np.zeros((S, S))
    for j in prange(S):
        for i in range(S):
            x, y = i / S * p + wx[j, i], j / S * p + wy[j, i]
            ix, iy = int(np.floor(x)), int(np.floor(y))
            a = b = 9.0
            k = 0.0
            for oy in range(-2, 3):
                for ox in range(-2, 3):
                    q, r = ix + ox, iy + oy
                    e = np.hypot(q + h2(q, r, seed, p) - x, r + h2(q, r, seed + 9, p) - y)
                    if e < a:
                        b, a, k = a, e, h2(q, r, seed + 5, p)
                    elif e < b:
                        b = e
            d[j, i], c[j, i] = b - a, k
    return d, c


@njit(parallel=True, cache=True)
def chips(px, py, seed, wx, wy, tilt):
    """Broken stone: every piece is a flat face with its own height and lean, so neighbours meet in sharp steps. Also how near the edge is."""
    h, e, big = np.zeros((S, S)), np.zeros((S, S)), 1 << 20
    for j in prange(S):
        for i in range(S):
            x, y = i / S * px + wx[j, i] * px, j / S * py + wy[j, i] * py
            ix, iy = int(np.floor(x)), int(np.floor(y))
            a = b = 9.0
            for oy in range(-2, 3):
                for ox in range(-2, 3):
                    q, r = ix + ox, iy + oy
                    m, n = q % px, r % py
                    dx, dy = x - q - h2(m, n, seed, big), y - r - h2(m, n, seed + 9, big)
                    d = np.hypot(dx, dy)
                    if d < a:
                        b, a = a, d
                        h[j, i] = h2(m, n, seed + 5, big) + ((h2(m, n, seed + 6, big) - 0.5) * dx + (h2(m, n, seed + 7, big) - 0.5) * dy) * tilt
                    elif d < b:
                        b = d
            e[j, i] = b - a
    return h, e


def beds(count, seed, bend, soft=0.0):
    """Level layers of stone, one on another: how far each stands out, where you are inside it (0 to 1), and a random number for each."""
    rng = np.random.default_rng(seed)
    edge = np.sort((np.arange(count) + rng.uniform(-0.42, 0.42, count)) / count)
    v = (np.arange(S)[:, None] / S + bend) % 1
    i = np.searchsorted(edge, v) - 1
    lo, hi = edge[i], np.where(i + 1 >= count, edge[0] + 1, edge[(i + 1) % count])
    lo = np.where(i < 0, edge[-1] - 1, lo)
    t = np.clip((v - lo) / np.maximum(hi - lo, 1e-6), 0, 1)
    return rng.random(count)[i], t, rng.random(count)[i]


def srgb(h):
    return np.array([int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]) ** 2.2


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + b * t


def grad(stops, t):
    out = np.zeros((*t.shape, 3))
    xs = [s[0] for s in stops]
    for k in range(3):
        out[..., k] = np.interp(t, xs, [srgb(s[1])[k] for s in stops])
    return out


def normal(h, strength):
    p = np.pad(h, 2, mode="wrap")
    gx = cv2.Sobel(p, cv2.CV_64F, 1, 0, ksize=3)[2:-2, 2:-2] * strength
    gy = cv2.Sobel(p, cv2.CV_64F, 0, 1, ksize=3)[2:-2, 2:-2] * strength
    n = np.dstack([-gx, gy, np.ones_like(h)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def blur(h, s):
    k = int(s * 4) + 1
    return cv2.GaussianBlur(np.pad(h, k, mode="wrap"), (0, 0), s)[k:-k, k:-k]


def overlay(name, col, h, n, amount=1.0, lift=0.35):
    """Lays the modelled shapes over the ground, with soft contact shadow round them."""
    rd = lambda k: cv2.imread(str(RAW / f"{name}_{k}.png"), cv2.IMREAD_UNCHANGED).astype(np.float64) / 255
    a = rd("albedo")
    m = np.clip((a[:, :, 3] - 0.35) / 0.6, 0, 1) * amount  # the very rim is half see-through and too pale
    c = a[:, :, 2::-1] / np.maximum(a[:, :, 3:], 1e-3)
    nn = rd("normal")[:, :, 2::-1] / np.maximum(a[:, :, 3:], 1e-3) * 2 - 1
    z = rd("height")[:, :, 0]
    col = col * (1 - 0.62 * blur(m, 5) * (1 - m))[..., None] * (1 - 0.35 * blur(m, 14))[..., None]
    col = col * (1 - m[..., None]) + np.clip(c, 0, 1) ** 2.2 * m[..., None]
    n = n * (1 - m[..., None]) + nn * m[..., None]
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    return col, np.clip(h * (1 - m) + (0.5 + lift * z) * m, 0, 1), n


def save(name, col, n, h):
    q = lambda x: (np.clip(x, 0, 1)[:, :, ::-1] * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(str(OUT / f"{name}_c.webp"), q(col ** (1 / 2.2)), [cv2.IMWRITE_WEBP_QUALITY, 84])
    cv2.imwrite(str(OUT / f"{name}_n.webp"), q(np.dstack([n[:, :, 0] * 0.5 + 0.5, n[:, :, 1] * 0.5 + 0.5, h])), [cv2.IMWRITE_WEBP_QUALITY, 84])
    sheet.append(cv2.resize(q(col ** (1 / 2.2)), (384, 384), interpolation=cv2.INTER_AREA))


norm = lambda h: (h - h.min()) / (h.max() - h.min())
sheet = []

# red sand with wind ripples and small stones
def ripples(across, spread, seed):
    """Wind ripples: nearly level crests that wander, fork and die out, a gentle slope up and a steep one down. White noise with only waves of about one length and direction left in it does the same by itself."""
    f = np.fft.fftfreq(S, 1 / S)
    fx, fy = np.meshgrid(f, f)
    z = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=(S, S))) * np.exp(-0.5 * ((fy - across) / (across * 0.10)) ** 2 - 0.5 * (fx / spread) ** 2))
    t, tall = (np.angle(z) / (2 * np.pi)) % 1.0, np.abs(z)
    crest = np.where(t < 0.68, 0.5 - 0.5 * np.cos(np.pi * t / 0.68), 0.5 + 0.5 * np.cos(np.pi * (t - 0.68) / 0.32))
    return blur(crest, 1.6), np.clip(tall / np.percentile(tall, 70), 0, 1) ** 0.8


rp, tall = ripples(17, 2.6, 5)
small, _ = ripples(31, 6.0, 9)
broad, fine, grain, grit = noise(3, 5, 1, 0.55, False), noise(24, 5, 3, 0.60, False), noise(256, 2, 8, 0.6, False), noise(110, 2, 12, 0.6, False)
blown = tall * np.clip((noise(2, 4, 5, 0.55, False) - 0.30) / 0.28, 0.10, 1)  # some places lie smooth
rise = blown * (0.80 * rp + 0.20 * small)
h = norm(0.17 * rise + 0.62 * broad + 0.055 * fine + 0.010 * grain)
# the colour is nearly even: the ripples are seen by their light and shade. Heavier dark grains collect in the hollows.
c = grad([(0, "#94573a"), (0.45, "#ad6c47"), (0.75, "#ba7b54"), (1, "#c98f69")], norm(0.6 * broad + 0.4 * noise(7, 6, 9, 0.62, False)))
c *= (1 - 0.16 * blown * (1 - rp))[..., None] * (0.80 + 0.40 * grain)[..., None] * (0.90 + 0.20 * fine)[..., None]
c = mix(c, srgb("#5a3527") * np.ones(3), np.clip((grit - 0.80) / 0.06, 0, 1) * 0.55)
c = mix(c, srgb("#dcb795") * np.ones(3), np.clip((0.20 - grit) / 0.06, 0, 1) * 0.45)
save("sand", *(lambda r: (r[0], r[2], r[1]))(overlay("sand", c, h * 0.5, normal(blur(0.17 * rise + 0.16 * broad + 0.055 * fine, 1.0) + 0.012 * grain, 9))))

# red sandstone: level beds, finely lined, broken into flat faces, with dark streaks where water runs down
wx, wy = noise(3, 6, 21, 0.52, False) - 0.5, noise(3, 6, 22, 0.52, False) - 0.5
tremble = noise(18, 5, 24, 0.55, False) - 0.5
out, t, k = beds(9, 23, wy * 0.10 + tremble * 0.006)
fine_, ft, fk = beds(64, 26, wy * 0.10 + tremble * 0.010 + wx * 0.015)
ledge = out * (0.75 + 0.25 * np.clip(np.minimum(t * 5, (1 - t) * 9), 0, 1) ** 0.5)  # each bed is rounded off at its edges
f1, e1 = chips(4, 6, 31, wx * 0.10 + tremble * 0.01, wy * 0.07 + tremble * 0.01, 1.1)
f2, e2 = chips(9, 17, 33, wx * 0.09 + tremble * 0.012, wy * 0.05 + tremble * 0.008, 1.3)
f3, _ = chips(26, 48, 35, tremble * 0.014, tremble * 0.010, 1.4)
where = np.clip((noise(3, 5, 37, 0.55, False) - 0.42) * 6, 0, 1)  # broken here, worn smooth there
rg, sandy = noise(5, 7, 27, 0.52, False), noise(128, 3, 28, 0.7, False)
crack = (1 - np.clip(e1 * 14, 0, 1)) * np.clip((noise(4, 5, 39, 0.55, False) - 0.50) * 8, 0, 1)  # only a few run far
lined = (0.5 + 0.5 * np.clip((noise(4, 4, 38, 0.55, False) - 0.35) * 4, 0, 1)) * (fine_ - 0.5)
h = 0.34 * ledge + 0.26 * f1 + where * (0.17 * f2 + 0.045 * f3) + 0.30 * rg + 0.040 * lined + 0.012 * sandy - 0.10 * crack
worn = blur(h, 5)
h = norm(h * (0.35 + 0.65 * where) + worn * (0.65 - 0.65 * where) + 0.020 * lined + 0.008 * sandy)
hollow = np.clip((blur(h, 12) - h) * 9, -0.6, 1)  # below its surroundings: dark; above: pale
x = np.linspace(0, 1, S, endpoint=False)[None, :]
run = norm(blur(np.repeat(noise(26, 5, 40, 0.62, False)[:1], S, 0), 1.2) + 0.35 * noise(3, 5, 42, 0.55, False))
varnish = np.clip((run - 0.52) * 5, 0, 1) * np.clip((noise(2, 4, 44, 0.5, False) - 0.36) * 5, 0, 1) * (1 - 0.6 * where)
tone = norm(0.22 * blur(k, 3.0) + 0.11 * blur(fk, 0.8) + 0.46 * noise(3, 7, 29, 0.62, False) + 0.16 * noise(11, 6, 30, 0.6, False) + 0.10 * rg)
c = grad([(0, "#6b3626"), (0.3, "#8a4a33"), (0.55, "#a5603f"), (0.8, "#b5764f"), (1, "#c69670")], tone)
c *= (1 - 0.42 * np.clip(hollow, 0, 1) + 0.22 * np.clip(-hollow, 0, 1))[..., None] * (1 - 0.55 * crack)[..., None]
c = mix(c, c * [0.42, 0.40, 0.42] + srgb("#2a1a16") * 0.25, varnish * 0.75) * (0.80 + 0.40 * sandy)[..., None]
save("rock", c, normal(h, 7.5), h)

# forest floor: dark soil, moss, modelled leaves and twigs
h = norm(noise(5, 7, 41, 0.58, False))
c = mix(grad([(0, "#1c130c"), (0.5, "#33241a"), (1, "#4c3826")], norm(noise(8, 6, 43, 0.62, False))), grad([(0, "#1f2f12"), (1, "#4a6424")], fine), (noise(4, 5, 45, 0.55, False) - 0.52) * 7)
save("forest", *(lambda r: (r[0], r[2], r[1]))(overlay("forest", c, h * 0.45, normal(h, 8), 0.97)))

# hard bare earth: trodden flat, thin drying cracks in places, grit and dust
wx, wy = noise(5, 6, 51, 0.6, False) - 0.5, noise(5, 6, 52, 0.6, False) - 0.5
d1, k1 = cells(17, 53, wx * 1.9, wy * 1.9)
d2, k2 = cells(45, 55, wx * 3.0, wy * 3.0)
dry = np.clip((noise(3, 5, 54, 0.58, False) - 0.47) * 7, 0, 1)  # cracked here, dusty there
crack = np.clip(1 - d1 * 13, 0, 1) ** 1.3 * dry
hair = np.clip(1 - d2 * 11, 0, 1) ** 1.5 * dry * np.clip((noise(6, 4, 56, 0.55, False) - 0.5) * 6, 0, 1)
curl = np.clip(1 - d1 * 3.0, 0, 1) * dry * (1 - crack)
grit = np.clip((noise(150, 2, 59, 0.6, False) - 0.62) * 7, 0, 1)
lump = noise(7, 7, 57, 0.60, False)
h = norm(0.42 * lump + 0.30 * noise(5, 3, 60, 0.5, False) + 0.055 * curl - 0.13 * crack - 0.045 * hair + 0.030 * k1 * dry + 0.035 * grit + 0.015 * grain)
c = grad([(0, "#5b3e2e"), (0.45, "#7d5741"), (1, "#a67c5f")], norm(0.50 * noise(4, 7, 58, 0.62, False) + 0.10 * k1 * dry + 0.25 * lump + 0.10 * grain))
c = mix(c, np.ones_like(c) * srgb("#b48a6a"), (1 - dry) * 0.35 * noise(9, 5, 50, 0.6, False)) * (1 - 0.62 * crack)[..., None] * (1 - 0.30 * hair)[..., None]
c = mix(c, c * 1.45, grit * 0.6)
save("mud", *(lambda r: (r[0], r[2], r[1]))(overlay("mud", c, h * 0.62, normal(h, 6.5))))

# old metal: paint, rust and scratches
r1 = noise(4, 7, 61, 0.62, False)
r2 = noise(14, 6, 63, 0.62, False)
rust = np.clip((0.55 * r1 + 0.45 * r2 - 0.44) * 9, 0, 1)
h = norm(0.5 * r2 * rust + 0.35 * (1 - rust) + 0.12 * grain)
c = mix(grad([(0, "#3a3a37"), (1, "#6d6a62")], noise(6, 5, 65, 0.55, False)), grad([(0, "#2d130a"), (0.4, "#6b2f16"), (0.75, "#9a4d22"), (1, "#c07a3f")], norm(0.6 * noise(20, 5, 67, 0.65, False) + 0.4 * r1)), rust)
save("metal", c, normal(h, 7), h)

# hand-smoothed mud plaster with straw and rain streaks
x = np.linspace(0, 1, S, endpoint=False)[None, :]
big = noise(3, 5, 71, 0.55, False)
trowel = noise(7, 5, 73, 0.6, False)
streak = blur(np.repeat(np.random.default_rng(5).random((1, S)), S, 0) * noise(2, 4, 75, 0.5, False), 2.2)
rng = np.random.default_rng(6)
straw = np.zeros((S, S), np.float32)
for _ in range(1500):
    a, L, px, py = rng.uniform(0, np.pi), rng.uniform(6, 24), *rng.uniform(0, S, 2)
    for ox in (-S, 0, S):
        for oy in (-S, 0, S):
            cv2.line(straw, (int(px + ox), int(py + oy)), (int(px + ox + np.cos(a) * L), int(py + oy + np.sin(a) * L)), float(rng.uniform(0.4, 1)), 1, cv2.LINE_AA)
# thin straight-sided cracks, only where the plaster dried too fast
d1, k1 = cells(9, 77, (noise(6, 5, 78, 0.6, False) - 0.5) * 1.3, (noise(6, 5, 79, 0.6, False) - 0.5) * 1.3)
d2, _ = cells(26, 83, (noise(9, 5, 84, 0.6, False) - 0.5) * 1.8, (noise(9, 5, 85, 0.6, False) - 0.5) * 1.8)
dried = np.clip((noise(3, 4, 86, 0.55, False) - 0.52) * 7, 0, 1)
crack = np.clip(1 - d1 * 20, 0, 1) ** 1.2 * dried
hair = np.clip(1 - d2 * 14, 0, 1) ** 1.4 * dried * np.clip((noise(5, 4, 87, 0.55, False) - 0.48) * 6, 0, 1)
crumb, lumps = noise(38, 5, 88, 0.66, False), noise(12, 7, 89, 0.62, False)
pit = np.clip((noise(40, 4, 81, 0.6, False) - 0.64) * 7, 0, 1)
h = norm(0.34 * trowel + 0.26 * big + 0.30 * lumps + 0.20 * crumb + 0.045 * straw - 0.13 * crack - 0.05 * hair - 0.13 * pit + 0.03 * grain)
c = grad([(0, "#64442f"), (0.45, "#8f6549"), (0.8, "#a97f5e"), (1, "#bd9671")], norm(0.40 * big + 0.25 * trowel + 0.30 * norm(streak) + 0.22 * lumps + 0.1 * grain))
c = c * (0.72 + 0.56 * crumb)[..., None]
c = mix(c, np.ones_like(c) * srgb("#d8bd8c"), straw * 0.5) * (1 - 0.60 * crack)[..., None] * (1 - 0.30 * hair)[..., None] * (1 - 0.40 * pit)[..., None]
save("adobe", c, normal(blur(h, 0.6), 9), h)

# bark: long upright plates with deep splits
wx, wy = (noise(5, 6, 91, 0.6, False) - 0.5) * 3.0, (noise(5, 6, 92, 0.6, False) - 0.5) * 1.2
d1, k1 = cells(12, 93, wx, wy)
up = 0.5 + 0.5 * np.sin(2 * np.pi * (x * 13 + 1.8 * (noise(3, 6, 95, 0.6, False) * 2 - 1)))
fib = noise(9, 6, 97, 0.62, True)
h = norm(0.55 * up**0.6 + 0.35 * fib + 0.30 * np.clip(d1 * 4, 0, 1))
c = grad([(0, "#1d1510"), (0.4, "#45352a"), (0.75, "#6f5a48"), (1, "#93806a")], h * 0.75 + 0.25 * k1)
c = mix(c, np.ones_like(c) * srgb("#5d6b3a"), np.clip((noise(4, 6, 99, 0.6, False) - 0.56) * 5, 0, 1) * 0.55)
save("bark", c, normal(h, 9), h)

# plant sheet: spread leaf colour under the cut-out edge so no dark outline shows
a = cv2.imread(str(RAW / "foliage_albedo.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
nn = cv2.imread(str(RAW / "foliage_normal.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
al = a[:, :, 3]
rgb, nr = a[:, :, :3] / np.maximum(al, 1e-3)[..., None] * (al > 0.02)[..., None], nn[:, :, :3] / np.maximum(al, 1e-3)[..., None] * (al > 0.02)[..., None]
m = (al > 0.5).astype(np.float32)
fr, fn = rgb * m[..., None], nr * m[..., None]
acc = m.copy()
for s in (2, 5, 12, 30, 80):
    w = cv2.GaussianBlur(m, (0, 0), s)
    k = np.clip(1 - acc, 0, 1)[..., None] * (w > 1e-4)[..., None]
    fr += k * cv2.GaussianBlur(rgb * m[..., None], (0, 0), s) / np.maximum(w, 1e-4)[..., None]
    fn += k * cv2.GaussianBlur(nr * m[..., None], (0, 0), s) / np.maximum(w, 1e-4)[..., None]
    acc = np.maximum(acc, (w > 1e-4).astype(np.float32))
cv2.imwrite(str(OUT / "foliage_c.webp"), (np.clip(np.dstack([fr, al]), 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 86])
cv2.imwrite(str(OUT / "foliage_n.webp"), (np.clip(cv2.resize(fn, (1024, 1024), interpolation=cv2.INTER_AREA), 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 84])
v = np.clip(fr * al[..., None] + 0.75 * (1 - al[..., None]), 0, 1)
sheet.append(cv2.resize((v * 255).astype(np.uint8), (384, 384), interpolation=cv2.INTER_AREA))
cv2.imwrite(str(ROOT / "docs/research/images/materials.jpg"), np.vstack([np.hstack(sheet[:4]), np.hstack(sheet[4:])]))
print({f.name: f.stat().st_size // 1024 for f in sorted(OUT.iterdir())})
