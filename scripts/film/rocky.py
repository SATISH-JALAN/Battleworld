"""Stone made of plates with deep joints between them: the Shield, and the giant who is the Shield. Plain numbers, so Blender's own Python can run it."""
import numpy as np


def _h(i, j, k, s):
    n = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + k.astype(np.int64) * 2147483647 + s * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF
    return (((n ^ (n >> 15)) & 0xFFFFFF) / 16777215.0).astype(np.float32)


def wave(P, s, per=0):
    """Smooth random waves, -1 to 1. `per`: how many squares until it repeats along the first axis."""
    I = np.floor(P).astype(np.int64)
    f = (P - I).astype(np.float32)
    u = f * f * f * (f * (f * 6 - 15) + 10)
    out = np.zeros(len(P), np.float32)
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                i = I[:, 0] + a
                w = (u[:, 0] if a else 1 - u[:, 0]) * (u[:, 1] if b else 1 - u[:, 1]) * (u[:, 2] if c else 1 - u[:, 2])
                out += w * _h(i % per if per else i, I[:, 1] + b, I[:, 2] + c, s)
    return out * 2 - 1


def layers(P, size, s, octaves=4, per=0.0):
    out, a, q = np.zeros(len(P), np.float32), 0.5, size
    for o in range(octaves):
        out += a * wave(P / q, s + o * 7, int(round(per / q)) if per else 0)
        a *= 0.5
        q /= 2
    return out


def plates(P, size, s, per=0.0, same=None):
    """Which plate each point belongs to, and how far it is from the joint, in plate sizes.
    per: metres until it repeats along x. same: a second seed that is used for the plates at both ends, so different pieces still fit together."""
    n = int(round(per / size)) if per else 0
    Q = P / (per / n if n else size)
    I = np.floor(Q).astype(np.int64)
    d1, d2 = np.full(len(P), 9.0, np.float32), np.full(len(P), 9.0, np.float32)
    who, lean = np.zeros(len(P), np.float32), np.zeros(len(P), np.float32)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                i, j, k = I[:, 0] + a, I[:, 1] + b, I[:, 2] + c
                w = i % n if n else i
                seed = np.where((w == 0) | (w == n - 1), same, s) if same is not None and n else s
                x, y, z = (_h(w, j, k, seed + q) for q in (0, 1, 2))
                dx, dy, dz = (i + 0.12 + 0.76 * x - Q[:, 0]), (j + 0.12 + 0.76 * y - Q[:, 1]), (k + 0.12 + 0.76 * z - Q[:, 2])
                d = np.sqrt(dx * dx + dy * dy + dz * dz).astype(np.float32)
                near = d < d1
                d2 = np.where(near, d1, np.minimum(d2, d))
                who = np.where(near, _h(w, j, k, seed + 3), who)
                lean = np.where(near, (x - 0.5) * dx + (y - 0.5) * dy + (z - 0.5) * dz, lean)
                d1 = np.where(near, d, d1)
    return (d2 - d1) / 2, who, lean


def rough(P, size, s, per=0.0, same=None):
    """How far the stone stands out, in plate sizes, and what it looks like: joint 0-1, plate 0-1."""
    warp = np.stack([wave(P / (size * 0.9) + q, s + 40 + q, int(round(per / (size * 0.9))) if per else 0) for q in range(3)], -1) * size * 0.13
    if per:
        warp[:, 0] = 0
    e, who, lean = plates(P + warp, size, s, per, same)
    round_ = 1 - np.exp(-(e / 0.11) ** 1.2)
    out = 0.14 * (who - 0.5) + 0.20 * round_ + 0.5 * lean * round_ - 0.10
    return out, np.exp(-(e / 0.055) ** 2), who
