"""Bakes a small repeating picture of reptile scales: red and green are slope, blue is height.

python scripts/bake/scales.py
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

N = 512
rng = np.random.default_rng(11)
y, x = np.mgrid[0:N, 0:N] / N


def bumps(n, wobble):
    """Rounded pebbles set close together, a few of them larger, wrapping round at the borders."""
    g = int(n**0.5)
    c = np.stack(np.meshgrid(np.arange(g), np.arange(g)), -1).reshape(-1, 2).astype(float)
    c[:, 0] += 0.5 * (c[:, 1] % 2)
    p = ((c + 0.5 + rng.uniform(-wobble, wobble, c.shape)) / g) % 1
    d, i = cKDTree(p, boxsize=1.0000001).query(np.stack([x, y], -1).reshape(-1, 2), k=2)
    edge = np.clip((d[:, 1] - d[:, 0]) * g * 1.5, 0, 1).reshape(N, N)
    tall = rng.uniform(0.65, 1.0, len(p))[i[:, 0]].reshape(N, N)
    return (1 - (1 - edge) ** 2.4) * tall


h = bumps(196, 0.30) * 1.0 + bumps(1600, 0.35) * 0.22
h += gaussian_filter(rng.normal(size=(N, N)), 1.5, mode="wrap") * 0.35 + gaussian_filter(rng.normal(size=(N, N)), 14, mode="wrap") * 3
h = gaussian_filter(h, 0.9, mode="wrap")
gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0)
s = 3.4 * np.std(np.concatenate([gx, gy]))
im = np.stack([0.5 - gx / s * 0.5, 0.5 + gy / s * 0.5, (h - h.min()) / np.ptp(h)], -1)
out = Path(__file__).resolve().parents[2] / "public/assets/textures/scales.webp"
Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(out, quality=84, method=6)
print(out.stat().st_size // 1024, "KB")
