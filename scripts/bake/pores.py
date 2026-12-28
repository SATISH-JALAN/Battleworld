"""Bakes a small repeating picture of skin pores and creases: red and green are slope, blue is height.

python scripts/bake/pores.py
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

N = 512
rng = np.random.default_rng(7)
y, x = np.mgrid[0:N, 0:N] / N


def cells(n):
    """Distance to the edge between two neighbouring patches, wrapping round at the borders."""
    g = int(n**0.5)
    p = (np.stack(np.meshgrid(np.arange(g), np.arange(g)), -1).reshape(-1, 2) + rng.uniform(0.1, 0.9, (g * g, 2))) / g
    d, _ = cKDTree(p, boxsize=1.0000001).query(np.stack([x, y], -1).reshape(-1, 2), k=2)
    return ((d[:, 1] - d[:, 0]) * g).reshape(N, N)


h = np.minimum(cells(900), 0.45) * 1.0 + np.minimum(cells(3600), 0.4) * 0.45 + np.minimum(cells(144), 0.25) * 0.9
h += gaussian_filter(rng.normal(size=(N, N)), 1.2, mode="wrap") * 0.25
h = gaussian_filter(h, 0.8, mode="wrap")
gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0)
s = 3.2 * np.std(np.concatenate([gx, gy]))
im = np.stack([0.5 - gx / s * 0.5, 0.5 + gy / s * 0.5, (h - h.min()) / np.ptp(h)], -1)
out = Path(__file__).resolve().parents[2] / "public/assets/textures/pores.webp"
Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(out, quality=82, method=6)
print(out.stat().st_size // 1024, "KB")
