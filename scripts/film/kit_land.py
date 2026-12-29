"""Land for any domain, for ground.py. The shot's plan says what kind (scripts/film/domains.py): flat, hilly, dunes, mountains, a cone, a shore.

In the files x is east and z is south; y = 0 is the sea. These shapes are our own design.
"""
import importlib

import numpy as np

from shield_land import _many

L = {}


def use(meta):
    """Called by ground.py before anything else: which land this shot stands on."""
    global base, splat, coarse
    L.clear(); L.update(meta["land"])
    base, splat, coarse = OWN
    if "like" in L:  # the Shield's plain or the dead city's streets
        m = importlib.import_module(f"{L['like']}_land")
        base, splat, coarse = m.base, m.splat, m.coarse


def base(x, z):
    v = _many()
    x, z = np.asarray(x, float), np.asarray(z, float)
    s = L.get("seed", 0)
    lv, far = L.get("level", 6.0), np.hypot(x, z)
    h = lv + 0.30 * v(x / 60, z / 60, s + 1) * L.get("rough", 1.0) + 0.09 * v(x / 9, z / 9, s + 2) * L.get("rough", 1.0)
    if "hills" in L:
        h = h + L["hills"] * (0.62 * v(x / 190, z / 190, s + 3) + 0.26 * v(x / 71, z / 71, s + 4) + 0.10 * v(x / 27, z / 27, s + 5))
    if "dunes" in L:
        w = v(x / 260 + 0.5 * v(x / 330, z / 330, s + 6), z / 120, s + 7)
        h = h + L["dunes"] * (np.clip(1 - np.abs(w) * 1.6, 0, 1) ** 1.6 + 0.25 * np.clip(1 - np.abs(v(x / 90, z / 47, s + 8)) * 1.8, 0, 1))
    if "mounts" in L:
        high, near, wide = L["mounts"]
        r = 1 - np.abs(v(x / wide, z / wide, s + 9)) * 1.5
        r = r * 0.62 + (1 - np.abs(v(x / wide * 2.3, z / wide * 2.3, s + 10)) * 1.5) * 0.25 + (1 - np.abs(v(x / wide * 5.3, z / wide * 5.3, s + 11)) * 1.5) * 0.13
        h = h + high * np.clip((far - near) / (0.9 * near), 0, 1) ** 1.2 * np.clip(r, 0, 1) ** 1.7
    for px, pz, high, r, hole in L.get("cones", []):
        d = np.hypot(x - px, z - pz) + 0.05 * r * v(x / 60, z / 60, s + 12)
        a = np.arctan2(z - pz, x - px)
        c = np.clip(1 - d / r, 0, 1) ** 1.55 * high * (1 + 0.10 * np.sin(a * 17 + 2 * v(x / 90, z / 90, s + 13)) * np.clip(d / r * 3, 0, 1))
        h = h + np.where(d < hole, c - (1 - d / max(hole, 1e-3)) * hole * 0.7, c) if hole else h + c
    for px, pz, high, top, foot in L.get("peak", []):  # one steep mountain with room on its top, for a castle
        d = np.hypot(x - px, z - pz); d = d + np.clip((d - top) / top, 0, 1) * foot * (0.10 * v(x / 70, z / 70, s + 16) + 0.05 * v(x / 23, z / 23, s + 17))
        h = h + high * np.clip(1 - (d - top) / (foot - top), 0, 1) ** 1.6
    for fx, fz, r, soft in L.get("flat", []):
        k = np.clip((np.hypot(x - fx, z - fz) - r) / soft, 0, 1); k = k * k * (3 - 2 * k)
        h = (lv + 0.10 * v(x / 9, z / 9, s + 2)) * (1 - k) + h * k
    for deg, d0, wide in L.get("sea", []):  # water in one direction, from so many metres on
        a = np.radians(deg)
        k = np.clip((x * np.sin(a) - z * np.cos(a) - d0 - 14 * v(x / 70, z / 70, s + 14)) / wide, 0, 1); k = k * k * (3 - 2 * k)
        h = h * (1 - k) - 7.0 * k
    if "island" in L:
        r, wide = L["island"]
        k = np.clip((far - r - 0.16 * r * v(x / 120, z / 120, s + 15)) / wide, 0, 1); k = k * k * (3 - 2 * k)
        h = h * (1 - k) - 9.0 * k
    return h


def splat(x, z):
    k = np.zeros(np.shape(x))
    r, w, m = L.get("splat", (0.0, 0.0, 0.35))
    return np.stack([k + r, k + w, k + m], -1)


def coarse():
    g = np.r_[np.linspace(-3200, -700, 90), np.linspace(-690, 690, 461), np.linspace(700, 3200, 90)]
    X, Z = np.meshgrid(g, g)
    return X, base(X.ravel(), Z.ravel()).reshape(X.shape) - 0.4, Z


OWN = base, splat, coarse
