"""Dystopia's land, for ground.py: a dead city in a desert. In the files x is east and z is south; the avenue runs along x = 0.

That it is a ruined city with a desert round it is from data/domains.json. Its streets, buildings and hills are our own design.
"""
import numpy as np

import ruins
from shield_land import _many

LEVEL = ruins.LEVEL
_map = {}


def heap():
    """How deep the broken concrete lies, one number for each metre."""
    if not _map:
        from scipy.ndimage import gaussian_filter
        n, hurt = 1200, (0.6, 0.35, 0.8, 1.0, 0.8, 0.8, 0.6, 1.2)
        A = np.zeros((n, n), np.float32)
        g = np.arange(n) - n / 2 + 0.5
        for k, x, z, a, _ in ruins.city():
            w, d, _ = ruins.SIZE[k]
            r = int(max(w, d))
            i0, j0 = int(x + n / 2) - r, int(z + n / 2) - r
            X, Z = np.meshgrid(g[i0 : i0 + 2 * r], g[j0 : j0 + 2 * r])
            c, s = np.cos(a), np.sin(a)
            u, v = (X - x) * c - (Z - z) * s, (X - x) * s + (Z - z) * c
            m = (np.abs(u) < w / 2 + 1.5) & (np.abs(v) < d / 2 + 1.5)
            A[j0 : j0 + 2 * r, i0 : i0 + 2 * r] = np.maximum(A[j0 : j0 + 2 * r, i0 : i0 + 2 * r], m * 2.6 * hurt[k])
        _map["heap"] = gaussian_filter(A, 2.6)
    return _map["heap"]


def deep(x, z):
    from scipy.ndimage import map_coordinates
    A = heap(); n = len(A)
    return map_coordinates(A, [np.ravel(z) + n / 2 - 0.5, np.ravel(x) + n / 2 - 0.5], order=1, mode="constant").reshape(np.shape(x))


def base(x, z):
    v = _many()
    x, z = np.asarray(x, float), np.asarray(z, float)
    far = np.hypot(x, z)
    out = np.clip((far - 470) / 160, 0, 1)
    h = LEVEL + 0.35 * v(x / 60, z / 60, 1) + 0.10 * v(x / 9, z / 9, 2)
    k = deep(x, z)
    h += k * (0.55 + 0.75 * v(x / 7, z / 7, 3) + 0.35 * v(x / 2.4, z / 2.4, 4)).clip(0.05, 1.5)
    h += out * (5.0 * v(x / 130, z / 95, 5) + 1.6 * np.abs(v(x / 34, z / 21, 6)) + 0.4 * v(x / 11, z / 7, 7))
    return h + 150 * np.clip((far - 1300) / 1300, 0, 1) * np.maximum(0, 0.2 + 0.75 * v(x / 520, z / 520, 8) + 0.25 * v(x / 130, z / 130, 9))


def splat(x, z):
    k = np.clip(deep(x, z) / 1.2, 0, 1)
    return np.stack([np.zeros_like(k), np.zeros_like(k), 0.35 + 0.25 * k], -1)


def coarse():
    g = np.r_[np.linspace(-3200, -700, 90), np.linspace(-690, 690, 461), np.linspace(700, 3200, 90)]
    X, Z = np.meshgrid(g, g)
    return X, base(X.ravel(), Z.ravel()).reshape(X.shape) - 0.4, Z
