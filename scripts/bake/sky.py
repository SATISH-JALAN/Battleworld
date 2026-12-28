"""Paints Greenland's late-afternoon sky once, so phones only have to show a picture.

  python scripts/bake/sky.py [width]

Light through air is computed physically, then clouds are ray-marched. The result is stored as
radiance = (pixel / 255) ** 2.2 * SCALE. Writes sky.webp (full globe view, sun left out).
"""
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "public/assets/greenland"
SUN = np.array(json.loads((OUT / "terrain.json").read_text())["sun"])
SCALE = 4.0


@njit(cache=True)
def h3(x, y, z):
    n = (x * 374761393 + y * 668265263 + z * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1103515245) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / 16777215.0


@njit(cache=True)
def vn(x, y, z):
    i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
    u, v, w = x - i, y - j, z - k
    u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w)
    a = (h3(i, j, k) * (1 - u) + h3(i + 1, j, k) * u) * (1 - v) + (h3(i, j + 1, k) * (1 - u) + h3(i + 1, j + 1, k) * u) * v
    b = (h3(i, j, k + 1) * (1 - u) + h3(i + 1, j, k + 1) * u) * (1 - v) + (h3(i, j + 1, k + 1) * (1 - u) + h3(i + 1, j + 1, k + 1) * u) * v
    return a * (1 - w) + b * w


@njit(cache=True)
def density(x, y, z, fine):
    """x, z in km; y is 0 at the cloud base and 1 at the top."""
    if y <= 0 or y >= 1:
        return 0.0
    cov = vn(x * 0.16 + 7.3, 0.5, z * 0.16 + 2.1) * 0.62 + vn(x * 0.42 + 1.7, 3.5, z * 0.42) * 0.38
    cov = (cov - 0.535) * 3.3
    if cov <= 0:
        return 0.0
    cov = min(cov, 1.0)
    prof = min(1.0, y / 0.10) * (1 - y ** 1.6) * (0.35 + 0.65 * cov)
    f, a, s = 1.25, 0.5, 0.0
    for o in range(6 if fine else 3):
        n = vn(x * f + 3.1 * o, y * 1.8 * f + 5.3 * o, z * f - 1.7 * o)  # the layer is 1.8 km deep, so lumps are as tall as they are wide
        s += a * abs(2 * n - 1) * 1.35  # round bulges with creases between them, like cauliflower
        f *= 2.13
        a *= 0.52
    d = cov * prof * 1.55 - (1 - s) * 0.70 - 0.10 * (1 - min(1.0, cov * 3.5))  # no loose crumbs round the thin edges
    return min(1.0, max(0.0, d * 3.4))


@njit(cache=True)
def hg(c, g):
    return (1 - g * g) / (4 * np.pi * (1 + g * g - 2 * g * c) ** 1.5)


BR = np.array([5.8e-3, 13.5e-3, 33.1e-3])  # per km
BM = 9.0e-3


@njit(cache=True)
def air(d, sun, out):
    """Single scattering through a clear, slightly dusty atmosphere, plus a cheap fill for repeated scattering."""
    R0, R1 = 6360.0, 6440.0
    y = max(d[1], 0.0)
    b = R0 * y
    L = -b + np.sqrt(b * b + R1 * R1 - R0 * R0)
    n = 28
    odr = odm = 0.0
    c = d[0] * sun[0] + d[1] * sun[1] + d[2] * sun[2]
    pr = 3 / (16 * np.pi) * (1 + c * c)
    pm = 0.75 * hg(c, 0.76) + 0.25 * hg(c, 0.25)
    out[:] = 0
    prev = 0.0
    for i in range(n):
        t1 = L * ((i + 1) / n) ** 2.4
        dt, t = t1 - prev, 0.5 * (t1 + prev)
        prev = t1
        px, py, pz = d[0] * t, R0 + y * t, d[2] * t
        r = np.sqrt(px * px + py * py + pz * pz)
        h = r - R0
        hr, hm = np.exp(-h / 8.0), np.exp(-h / 1.2)
        odr += hr * dt
        odm += hm * dt
        bb = px * sun[0] + py * sun[1] + pz * sun[2]
        S = -bb + np.sqrt(max(0.0, bb * bb + R1 * R1 - r * r))
        lr = lm = 0.0
        for k in range(8):
            s = S * (k + 0.5) / 8
            hh = np.sqrt((px + sun[0] * s) ** 2 + (py + sun[1] * s) ** 2 + (pz + sun[2] * s) ** 2) - R0
            lr += np.exp(-hh / 8.0) * S / 8
            lm += np.exp(-hh / 1.2) * S / 8
        for q in range(3):
            tr = np.exp(-(BR[q] * (odr + lr) + BM * 1.1 * (odm + lm)))
            view = np.exp(-(BR[q] * odr + BM * 1.1 * odm))
            out[q] += (tr * (BR[q] * hr * pr + BM * hm * pm) + view * 0.030 * (BR[q] * hr + 0.5 * BM * hm)) * dt * 21.0


@njit(parallel=True, cache=True)
def paint(w, h, sun, img):
    base, top = 1.5, 3.3
    sc = np.array([1.0, 0.80, 0.57]) * 21.0  # sunlight after the air has reddened it
    for j in prange(h):
        a = np.zeros(3)
        el = np.pi / 2 - np.pi * (j + 0.5) / h
        for i in range(w):
            az = 2 * np.pi * (i + 0.5) / w - np.pi
            ce = np.cos(el)
            d = np.array([ce * np.cos(az), np.sin(el), ce * np.sin(az)])
            air(d, sun, a)
            c0, c1, c2 = a[0], a[1], a[2]
            if d[1] > 0.018:
                t0, t1 = base / d[1], top / d[1]
                t1 = min(t1, t0 + 14.0)
                n = 60
                dt = (t1 - t0) / n
                c = d[0] * sun[0] + d[1] * sun[1] + d[2] * sun[2]
                ph = 0.62 * hg(c, 0.72) + 0.38 * hg(c, -0.12)
                T = 1.0
                r = g = b = 0.0
                t = t0 + dt * h3(i, j, 5)
                far = np.exp(-t0 / 26.0)
                for _ in range(n):
                    x, z = d[0] * t, d[2] * t
                    y = (d[1] * t - base) / (top - base)
                    e = density(x, y, z, True)
                    if e > 0.004:
                        od, s = 0.0, 0.07
                        for k in range(6):
                            od += density(x + sun[0] * s, y + sun[1] * s / (top - base), z + sun[2] * s, k < 2) * 0.13 * (1.45 ** k)
                            s += 0.13 * 1.45 ** k
                        sig = 13.0
                        be = np.exp(-sig * od) + 0.32 * np.exp(-sig * od * 0.22) + 0.10 * np.exp(-sig * od * 0.06)
                        pw = 1 - 0.65 * np.exp(-e * 9.0)
                        amb = 0.24 + 0.50 * y
                        step = 1 - np.exp(-e * sig * dt)
                        k1 = be * pw * ph * 1.35
                        r += T * step * (sc[0] * k1 + 0.46 * amb)
                        g += T * step * (sc[1] * k1 + 0.50 * amb)
                        b += T * step * (sc[2] * k1 + 0.62 * amb)
                        T *= 1 - step
                        if T < 0.01:
                            break
                    t += dt
                A = 1 - T
                # clouds fade into the haze with distance
                c0 = c0 * T + (r * far + c0 * A * (1 - far))
                c1 = c1 * T + (g * far + c1 * A * (1 - far))
                c2 = c2 * T + (b * far + c2 * A * (1 - far))
            # dust near the horizon, in the red of the ground
            hz = np.exp(-max(d[1], 0.0) * 15.0) * 0.42
            lum = 0.3 * c0 + 0.5 * c1 + 0.2 * c2
            c0 = c0 * (1 - hz) + lum * 1.22 * hz
            c1 = c1 * (1 - hz) + lum * 0.93 * hz
            c2 = c2 * (1 - hz) + lum * 0.72 * hz
            if d[1] < 0:
                k = min(1.0, -d[1] * 6)
                c0 = c0 * (1 - k) + 0.30 * k
                c1 = c1 * (1 - k) + 0.17 * k
                c2 = c2 * (1 - k) + 0.11 * k
            img[j, i, 0], img[j, i, 1], img[j, i, 2] = c0, c1, c2


t = time.time()
W = int(sys.argv[1]) if len(sys.argv) > 1 else 4096
img = np.zeros((W // 2, W, 3))
paint(W, W // 2, SUN, img)
print("radiance", img.min().round(3), np.percentile(img, 50).round(3), np.percentile(img, 99).round(3), img.max().round(2))
soft = cv2.GaussianBlur(img, (0, 0), W / 4096 * 0.7)
enc = (np.clip(soft / SCALE, 0, 1) ** (1 / 2.2) * 255 + np.random.default_rng(1).random(img.shape)).astype(np.uint8)[:, :, ::-1]
cv2.imwrite(str(OUT / "sky.webp"), enc, [cv2.IMWRITE_WEBP_QUALITY, 97])
cv2.imwrite(str(OUT / "sky_2k.webp"), cv2.resize(enc, (2048, 1024), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 96])
look = lambda x: np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1) ** (1 / 2.2)
cv2.imwrite(str(ROOT / "docs/research/images/sky.jpg"), cv2.resize((look(soft * 0.75) * 255).astype(np.uint8)[: W // 4 + W // 40, :, ::-1], (1600, 440), interpolation=cv2.INTER_AREA))
print("done", round(time.time() - t, 1), "s", (OUT / "sky.webp").stat().st_size // 1024, "KB")
