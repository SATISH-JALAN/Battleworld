"""The beasts and plants of Greenland, sculpted as clay. People, and the sea Hulk, are made in scripts/human instead.

Every design here is ours. Nothing is taken from a comic, film or photograph.
"""
import numpy as np

from sdf import BONE, CLOTH, EYE, LEATHER, METAL, SKIN, WOOD, fbm
from numba import njit, prange

V = lambda *a: np.array(a, float)
mix = lambda a, b, t: a + (b - a) * t
unit = lambda v: v / np.linalg.norm(v)


def hexc(s):
    c = np.array([int(s[i : i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


@njit(cache=True, parallel=True)
def noise_at(V, f, s, n):
    r = np.empty(len(V), np.float32)
    for i in prange(len(V)):
        r[i] = fbm(V[i, 0] * f, V[i, 1] * f, V[i, 2] * f, s, n) + 0.5
    return r


step = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
lerp = lambda a, b, t: a * (1 - t[:, None]) + b * t[:, None]


def painter(skin, dark, light, cloth="#5a4632", leather="#3b2417", metal="#8a6a3c", eye="#c9a14a", bone="#c9b994", wood="#5d4128", mud=0.45, height=1.8, eyes=None, under=None, stripe=0.0):
    """Colour from material, creases, height and slow noise, the way a model painter layers washes."""
    S, D, L = hexc(skin), hexc(dark), hexc(light)

    def paint(V_, N, A, W):
        n1, n2, n3 = noise_at(V_, 3.1, 5, 4), noise_at(V_, 19.0, 15, 4), noise_at(V_, 90.0, 25, 2)
        cav, far = A[:, 0], A[:, 1]
        n4 = noise_at(V_ * [1.0, 1.0, 0.7], 6.5 * 1.8 / height, 201, 5)
        C = lerp(np.tile(D, (len(V_), 1)), np.tile(S, (len(V_), 1)), step(0.10, 0.80, cav * 0.75 + (n2 - 0.5) * 0.8))
        C = lerp(C, np.tile(L, (len(V_), 1)), step(0.50, 0.85, n4) * 0.55 + step(0.62, 0.85, n2) * 0.22)
        C = lerp(C, np.tile(D * 1.6, (len(V_), 1)), step(0.42, 0.18, n1) * 0.55)  # darker patches
        C = lerp(C, np.tile(L * [1.05, 0.80, 0.62], (len(V_), 1)), step(0.66, 0.80, noise_at(V_, 13.0 * 1.8 / height, 211, 3)) * 0.35)  # raw, sun-burnt spots
        C *= (0.74 + 0.52 * n3)[:, None] * (0.55 + 0.45 * step(0.0, 0.6, far))[:, None] * (0.72 + 0.28 * step(0.05, 0.7, cav))[:, None]
        if under:
            C = lerp(C, np.tile(hexc(under), (len(V_), 1)) * (0.7 + 0.6 * n2)[:, None], step(0.15, -0.75, N[:, 2]) * 0.75 * (W == SKIN))
        if stripe:
            C *= (1 - stripe * step(0.52, 0.62, noise_at(V_ * [0.35, 1.6, 0.5], 3.0 / height, 77, 3)) * step(-0.2, 0.5, N[:, 2]))[:, None]
        for g, h, a in ((CLOTH, cloth, 0.45), (LEATHER, leather, 0.6), (METAL, metal, 0.5), (BONE, bone, 0.5), (WOOD, wood, 0.5)):
            k = W == g
            C[k] = hexc(h) * ((1 - a) + a * 2 * (n2[k] * 0.6 + n3[k] * 0.4))[:, None] * (0.30 + 0.70 * cav[k])[:, None]
        k = W == EYE
        if eyes is not None and k.any():
            c, r, *look = eyes
            q = V_[k] * [1, 1, 1]
            side = np.sign(q[:, 0])[:, None]
            axis = np.array([0.0, -1.0, -0.08]) if not look else np.array(look[0]) * np.concatenate([side, np.ones((len(q), 2))], 1)
            u = (q - np.array(c) * np.concatenate([side, np.ones((len(q), 2))], 1)) / r
            t = 1 - (u * axis / np.linalg.norm(axis, axis=-1, keepdims=True)).sum(1)
            pupil = t < 0.035 if not look else (np.abs(u[:, 1] + 0.42) < 0.13 * (1 - np.clip(np.abs(u[:, 2]) / 0.75, 0, 1))) & (t < 0.5)
            if look:
                t = t * 0.24
            C[k] = np.where(pupil[:, None], 0.004, np.where(t[:, None] < 0.13, hexc(eye), hexc("#b9a88c") * 0.55))
        elif k.any():
            C[k] = hexc(eye)
        # dust and dried mud climb from the feet
        m = step(0.34 * height, 0.0, V_[:, 2] + (n1 - 0.5) * 0.5 * height) * mud + step(0.6, 0.95, N[:, 2]) * 0.12 * mud
        m = np.clip(m * (0.55 + n2), 0, 0.85) * (W != EYE)
        return lerp(C, np.tile(hexc("#7a4a30"), (len(V_), 1)), m)

    return paint


def dinosaur():
    """Devil Dinosaur, built like a real great hunter (deep box of a skull, thick neck, heavy thighs) in weathered red hide."""
    from sdf import Clay
    c = Clay()
    c.soft = 1.0
    mid = lambda y, top, low, w: ((0, y, (top + low) / 2), w, (top - low) / 2)
    c.loft([mid(6.7, 2.99, 2.93, 0.03), mid(5.7, 2.98, 2.74, 0.09), mid(4.7, 3.03, 2.56, 0.17), mid(3.7, 3.15, 2.42, 0.27), mid(2.7, 3.33, 2.30, 0.38), mid(1.7, 3.53, 2.19, 0.49), mid(0.8, 3.68, 2.13, 0.57),
            mid(0.0, 3.74, 2.10, 0.60), mid(-0.8, 3.76, 2.00, 0.69), mid(-1.4, 3.78, 2.06, 0.70), mid(-1.95, 3.86, 2.32, 0.60), mid(-2.25, 3.92, 2.66, 0.48)], n=54, box=0.30)
    c.loft([((0, -1.55, 3.00), 0.56, 0.78), ((0, -2.10, 3.36), 0.50, 0.70), ((0, -2.52, 3.80), 0.45, 0.62), ((0, -2.86, 4.20), 0.42, 0.55), ((0, -3.18, 4.48), 0.40, 0.47), ((0, -3.42, 4.56), 0.36, 0.40)], n=20, box=0.30)
    # the skull in its own frame: t along it, h up, x out
    L, H = 1.78, V(0, -3.22, 4.55)
    a = np.radians(9)
    f, u = V(0, -np.cos(a), -np.sin(a)), V(0, -np.sin(a), np.cos(a))
    at = lambda t, h, x=0.0: H + f * (t * L) + u * h + V(x, 0, 0)
    TOP = ([0.0, 0.10, 0.22, 0.34, 0.45, 0.58, 0.72, 0.84, 0.93, 1.0], [0.28, 0.41, 0.475, 0.490, 0.465, 0.445, 0.425, 0.390, 0.325, 0.21], [-0.16, -0.20, -0.20, -0.17, -0.13, -0.11, -0.12, -0.13, -0.12, -0.09], [0.32, 0.43, 0.47, 0.43, 0.34, 0.27, 0.240, 0.222, 0.195, 0.14])
    c.loft([(at(t, (p + q) / 2), w, (p - q) / 2) for t, p, q, w in zip(*TOP)], n=34, box=0.42)
    wide, lip = lambda t: float(np.interp(t, TOP[0], TOP[3])), lambda t: float(np.interp(t, TOP[0], TOP[2]))
    # the lower jaw hangs open a little, turning about its hinge
    o, hinge = np.radians(23), (0.12, -0.16)

    def jaw(t, h, x=0.0):
        y, z = (t - hinge[0]) * L, h - hinge[1]
        return at(hinge[0] + (y * np.cos(o) + z * np.sin(o)) / L, hinge[1] - y * np.sin(o) + z * np.cos(o), x)

    LOW = ([0.06, 0.20, 0.35, 0.50, 0.65, 0.80, 0.90, 0.98], [-0.10, -0.15, -0.15, -0.14, -0.13, -0.12, -0.12, -0.14], [-0.44, -0.50, -0.45, -0.385, -0.345, -0.33, -0.31, -0.27], [0.33, 0.38, 0.31, 0.24, 0.205, 0.188, 0.168, 0.12])
    c.loft([(jaw(t, (p + q) / 2), w, (p - q) / 2) for t, p, q, w in zip(*LOW)], n=28, box=0.38)
    lw, lt = lambda t: float(np.interp(t, LOW[0], LOW[3])), lambda t: float(np.interp(t, LOW[0], LOW[1]))
    # hollow of the mouth, then the tongue
    c.path([at(0.30, -0.20), at(0.55, -0.235), at(0.80, -0.27)], [0.10, 0.145, 0.105], k=0.05, cut=True)
    c.path([jaw(0.42, -0.13), jaw(0.66, -0.115), jaw(0.88, -0.12)], [0.10, 0.115, 0.080], k=0.04, cut=True)
    c.loft([(jaw(0.32, -0.20), 0.10, 0.05), (jaw(0.52, -0.155), 0.105, 0.045), (jaw(0.70, -0.150), 0.090, 0.035), (jaw(0.82, -0.165), 0.045, 0.020)], n=12, box=0)
    # cheeks of muscle, brow bosses, hollows before the eyes, rough nose ridge, nostrils
    c.blob(at(0.13, 0.02, 0.37), (0.13, 0.26, 0.26), axis=f, up=u, k=0.10, mirror=True)
    c.blob(at(0.17, -0.26, 0.33), (0.11, 0.24, 0.24), axis=f, up=u, k=0.10, mirror=True)
    c.path([at(0.22, 0.345, 0.390), at(0.31, 0.370, 0.375), at(0.40, 0.375, 0.310)], [0.040, 0.052, 0.040], k=0.08, mirror=True)
    c.limb(at(0.415, 0.400, 0.27), at(0.435, 0.445, 0.255), 0.050, 0.018, k=0.06, mirror=True)
    c.blob(at(0.555, 0.12, 0.345), (0.10, 0.12, 0.17), axis=f, up=u, k=0.10, cut=True, mirror=True)
    c.blob(at(0.11, 0.20, 0.50), (0.07, 0.12, 0.09), axis=f, up=u, k=0.09, cut=True, mirror=True)
    for i in range(9):
        t = 0.49 + 0.050 * i
        c.blob(at(t, float(np.interp(t, TOP[0], TOP[1])) + 0.005, 0.055 + 0.02 * (i % 2)), (0.032, 0.022, 0.042), axis=f, up=u, k=0.04, mirror=True)
    c.blob(at(0.945, 0.125, 0.135), (0.035, 0.030, 0.050), axis=f, up=u, k=0.03, cut=True, mirror=True)
    # lips: a soft rim that hides the roots of the teeth
    T = np.linspace(0.33, 0.97, 13)
    c.path([at(t, lip(t) + 0.012, wide(t) * 0.84) for t in T], [0.034] * 13, k=0.045, mirror=True)
    c.path([jaw(t, lt(t) - 0.012, lw(t) * 0.84) for t in T[:-1]], [0.030] * 12, k=0.045, mirror=True)
    for i in range(13):
        t = 0.40 + 0.043 * i
        long_ = (0.150 + 0.115 * np.exp(-(((t - 0.62) / 0.17) ** 2))) * (0.72 + 0.28 * ((i * 5) % 4) / 3)
        x = wide(t) * 0.70
        c.path([at(t, lip(t) + 0.05, x), at(t - 0.004, lip(t) - long_ * 0.55, x + 0.006), at(t - 0.020, lip(t) - long_, x - 0.006)], [0.036, 0.027, 0.003], k=0.002, group=BONE, mirror=True)
    for i in range(12):
        t = 0.42 + 0.043 * i
        long_ = 0.105 + 0.055 * ((i * 7) % 5) / 4
        x = lw(t) * 0.52  # these close inside the upper ones, and never touch them
        c.path([jaw(t, lt(t) - 0.05, x), jaw(t - 0.003, lt(t) + long_ * 0.5, x), jaw(t - 0.014, lt(t) + long_, x - 0.010)], [0.028, 0.020, 0.003], k=0.002, group=BONE, mirror=True)
    for x in (0.035, 0.095):  # small ones across the front
        c.path([at(0.965, lip(0.965) + 0.05, x), at(0.970, lip(0.965) - 0.06, x), at(0.955, lip(0.965) - 0.12, x)], [0.026, 0.020, 0.003], k=0.002, group=BONE, mirror=True)
        c.path([jaw(0.905, lt(0.90) - 0.05, x * 0.75), jaw(0.910, lt(0.90) + 0.04, x * 0.75), jaw(0.900, lt(0.90) + 0.085, x * 0.75)], [0.022, 0.017, 0.003], k=0.002, group=BONE, mirror=True)
    # the eye sits deep under its brow
    e = at(0.325, 0.245, 0.385)
    c.blob(e + V(0.035, 0, 0), (0.075, 0.075, 0.085), axis=f, up=u, k=0.04, cut=True, mirror=True)
    c.blob(e, (0.055, 0.056, 0.056), k=0.002, group=EYE, mirror=True)
    for h1, r0 in ((0.058, 0.026), (-0.056, 0.022)):
        c.path([e + f * 0.080 + V(-0.012, 0, 0), e + u * h1 + V(0.030, 0, 0), e - f * 0.080 + V(-0.008, 0, 0)], [r0 * 0.7, r0, r0 * 0.7], k=0.014, mirror=True)
    # ribs, belly and shoulder under the hide
    for i in range(8):
        y = -1.80 + 0.25 * i
        c.limb((0.60, y, 3.20), (0.62, y + 0.14, 2.52), 0.060, 0.050, k=0.09, mirror=True)
    c.blob((0.42, -1.85, 2.95), (0.22, 0.36, 0.52), axis=(0, -0.2, 1), k=0.12, mirror=True)
    c.blob((0.30, 1.35, 2.78), (0.26, 0.36, 0.95), axis=(0, 1, -0.10), k=0.12, mirror=True)
    # legs like a huge bird's: great thighs, long shins, three toes
    hip, kn, an_, ft = V(0.46, 0.10, 2.92), V(0.70, -0.74, 1.88), V(0.64, 0.44, 1.02), V(0.66, -0.02, 0.22)
    c.loft([(hip + V(0, 0.10, 0.10), 0.30, 0.66), (mix(hip, kn, 0.30) + V(0.06, 0.08, 0), 0.34, 0.70), (mix(hip, kn, 0.65) + V(0.05, 0.02, 0), 0.29, 0.52), (kn + V(0, 0, 0.02), 0.21, 0.30)], n=14, box=0.25, mirror=True, up=(0, -1, 0))
    c.blob(mix(hip, kn, 0.45) + V(0.22, -0.20, 0.06), (0.14, 0.24, 0.56), axis=kn - hip, k=0.10, mirror=True)
    c.loft([(kn + V(0, 0, 0.05), 0.20, 0.27), (mix(kn, an_, 0.28) + V(0.01, 0.07, -0.02), 0.20, 0.28), (mix(kn, an_, 0.62) + V(0, 0.04, 0), 0.135, 0.185), (an_, 0.115, 0.140)], n=14, box=0.2, mirror=True, up=(0, -1, 0))
    c.loft([(an_ + V(0, 0.05, 0.03), 0.120, 0.150), (mix(an_, ft, 0.5), 0.110, 0.115), (ft, 0.140, 0.140)], n=9, box=0.2, mirror=True, up=(0, -1, 0))
    for dx, dy, l in ((-0.27, -0.66, 1.0), (0.03, -0.86, 1.08), (0.31, -0.64, 0.95)):
        p, b = ft + V(dx * 0.32, -0.04, -0.05), ft + V(dx, dy * 0.74, -0.100)
        for j in range(4):  # pads under each joint
            q = mix(p, b, j / 3)
            c.blob(q + V(0, 0, 0.012 * (3 - j)), (0.108 - 0.010 * j, 0.105 - 0.008 * j, 0.135), axis=b - p, k=0.05, mirror=True)
        c.path([b + V(0, -0.03, 0.035), b + V(dx * 0.12, -0.17, 0.045), b + V(dx * 0.20, -0.31, -0.085)], [0.062, 0.046, 0.006], k=0.004, group=BONE, mirror=True)
    c.limb(ft + V(-0.08, 0.06, 0.14), ft + V(-0.20, 0.24, 0.03), 0.055, 0.035, k=0.03, mirror=True)
    # small arms, two claws
    s, el, w = V(0.46, -2.05, 2.78), V(0.60, -1.80, 2.42), V(0.54, -2.13, 2.20)
    c.path([s, el, w], [0.150, 0.095, 0.060], k=0.06, mirror=True)
    for dx in (-0.05, 0.05):
        q = w + V(dx, -0.13, -0.09)
        c.limb(w, q, 0.046, 0.036, k=0.02, mirror=True)
        c.path([q, q + V(0, -0.075, -0.05), q + V(0, -0.075, -0.16)], [0.030, 0.022, 0.003], k=0.003, group=BONE, mirror=True)
    # loose folds of hide at the throat, behind the jaw and where the legs join
    for i in range(6):
        y, z = -3.02 + 0.17 * i, 3.72 - 0.20 * i
        c.groove([V(0.02, y - 0.10, z - 0.06), V(0.22, y - 0.02, z + 0.02), V(0.40, y + 0.13, z + 0.26)], 0.020, 0.030, mirror=True)
    for i in range(4):
        c.groove([V(0.40, -0.55 - 0.16 * i, 2.35 + 0.02 * i), V(0.62, -0.42 - 0.16 * i, 2.62), V(0.70, -0.20 - 0.16 * i, 2.95)], 0.022, 0.020, mirror=True)
    # the outline of the trunk, to lay things on its side: height t from 0 (below) to 1 (above)
    TRUNK = [(5.7, 2.98, 2.74, 0.09), (4.7, 3.03, 2.56, 0.17), (3.7, 3.15, 2.42, 0.27), (2.7, 3.33, 2.30, 0.38), (1.7, 3.53, 2.19, 0.49), (0.8, 3.68, 2.13, 0.57), (0.0, 3.74, 2.10, 0.60), (-0.8, 3.76, 2.00, 0.69), (-1.4, 3.78, 2.06, 0.70), (-1.95, 3.86, 2.32, 0.60)]

    def flank(y, t):
        top, low, w = (float(np.interp(-y, [-q[0] for q in TRUNK], [q[k] for q in TRUNK])) for k in (1, 2, 3))
        g = np.pi * (t - 0.5)
        return V(w * np.sign(np.cos(g)) * abs(np.cos(g)) ** 0.8, y, (top + low) / 2 + (top - low) / 2 * np.sin(g))

    # the great muscles of the thigh and calf part from one another, and the hide creases where the leg bends
    for x, y0, y1 in ((0.88, 0.42, -0.42), (0.96, 0.02, -0.62), (0.90, -0.40, -0.88)):
        c.groove([V(x - 0.10, y0, 3.10), V(x, (y0 + y1) / 2 + 0.05, 2.62), V(x + 0.02, y1, 2.10)], 0.040, 0.034, mirror=True)
    c.groove([V(0.86, -0.50, 1.80), V(0.84, 0.02, 1.46), V(0.76, 0.34, 1.16)], 0.030, 0.026, mirror=True)
    for i in range(4):
        z = 1.98 - 0.085 * i
        c.groove([V(0.62, -1.00 + 0.03 * i, z), V(0.88, -0.84 + 0.05 * i, z - 0.02), V(0.92, -0.56 + 0.06 * i, z + 0.05)], 0.016, 0.020, mirror=True)
        c.groove([V(0.58, 0.60, 1.16 - 0.075 * i), V(0.76, 0.46, 1.14 - 0.075 * i), V(0.78, 0.30, 1.13 - 0.075 * i)], 0.014, 0.016, mirror=True)
    # folds hang down the sides of the neck and the belly, and ring the tail
    rng = np.random.default_rng(12)
    for i in range(9):
        a_, b_ = V(0, -2.02 - 0.125 * i, 3.60 + 0.115 * i), 0.56 - 0.018 * i
        c.groove([a_ + V(b_ * 0.62, 0.20, 0.42), a_ + V(b_ * 1.02, 0.02, 0.06), a_ + V(b_ * 0.86, -0.17, -0.36), a_ + V(b_ * 0.35, -0.30, -0.62)], 0.020, 0.022 + 0.010 * (i % 2), mirror=True)
    for i in range(12):
        y = -1.75 + 0.20 * i
        c.groove([flank(y + 0.10, 0.52 + 0.06 * (i % 3)), flank(y + 0.02, 0.30), flank(y - 0.05, 0.10)], 0.018, 0.016 + 0.008 * (i % 2), mirror=True)
    for i in range(24):
        y = 1.25 + 0.185 * i
        c.groove([flank(y, 0.90), flank(y + 0.05, 0.62), flank(y + 0.03, 0.34), flank(y - 0.05, 0.08)], 0.017 - 0.0003 * i, 0.013 + 0.006 * (i % 2), mirror=True)
    # large scales stand among the small ones, in loose rows along the back, the flank and the neck
    for i in range(150):
        y, t = rng.uniform(-1.9, 5.2), float(rng.choice([0.50, 0.62, 0.74, 0.86])) + rng.normal(0, 0.022)
        q = flank(y, t)
        r = rng.uniform(0.020, 0.040) * (1.1 - 0.10 * max(y, 0))
        c.blob(q, (r, r * 1.25, r), axis=(0, 1, 0), k=0.018, mirror=True)
    for i in range(44):
        k, g = rng.uniform(0, 1), rng.choice([0.25, 0.55, 0.85]) + rng.normal(0, 0.05)
        o_, w_, h_ = mix(V(0, -2.05, 3.32), V(0, -3.10, 4.42), k), 0.51 - 0.09 * k, 0.70 - 0.20 * k
        c.blob(o_ + V(w_ * np.cos(g), h_ * np.sin(g) * 0.55, h_ * np.sin(g) * 0.80), np.array([1, 1.2, 1]) * rng.uniform(0.020, 0.034), axis=(0, -0.7, 0.7), k=0.018, mirror=True)
    # a ridge of plates from the neck to the tail, tallest over the shoulders
    P = [V(0, -3.30, 4.96), V(0, -2.95, 4.72), V(0, -2.62, 4.32), V(0, -2.22, 3.98), V(0, -1.6, 3.80), V(0, -0.8, 3.77), V(0, 0.2, 3.73), V(0, 1.2, 3.60), V(0, 2.4, 3.38), V(0, 3.6, 3.16), V(0, 4.8, 3.02), V(0, 6.0, 2.96)]
    D = np.r_[0, np.cumsum([np.linalg.norm(b - p) for p, b in zip(P, P[1:])])]
    for i in range(58):
        d = 0.10 + (D[-1] - 0.3) * i / 57
        q = V(0, np.interp(d, D, [p[1] for p in P]), np.interp(d, D, [p[2] for p in P]))
        g = V(0, np.interp(d + 0.1, D, [p[1] for p in P]), np.interp(d + 0.1, D, [p[2] for p in P])) - q
        n = unit(V(0, -g[2], g[1])) if g[1] > 0 else V(0, 0, 1)
        n = n if n[2] > 0 else -n
        tall = (0.09 + 0.15 * np.exp(-(((d - 2.6) / 2.2) ** 2))) * (0.75 + 0.5 * ((i * 7) % 5) / 4) * (1 - 0.5 * i / 57)
        back = unit(g) * tall * 0.55
        c.path([q - n * 0.06, q + n * tall * 0.5 + back * 0.4, q + n * tall + back], [0.070, 0.040, 0.006], k=0.030)
    hide = painter("#74190f", "#260a07", "#9c3a22", eye="#d08a1e", bone="#a58c60", mud=0.14, height=4.8, under="#8f5a44", stripe=0.70, eyes=(e, 0.056, (0.93, -0.36, 0.03)))

    def paint(V_, N, A, W):
        C = hide(V_, N, A, W)
        q = V_ - H
        t, h, x = (q @ f) / L, q @ u, np.abs(V_[:, 0])
        # flesh inside the mouth, darker toward the throat
        inside = (W == SKIN) * step(0.24, 0.32, t) * step(1.0, 0.95, t) * (x < np.interp(t, TOP[0], TOP[3]) * 0.74) * (h < np.interp(t, TOP[0], TOP[2]) + 0.05) * (h > np.interp(t, [0.2, 1.0], [-0.30, -0.62]))
        flesh = lerp(np.tile(hexc("#3a0f0e"), (len(V_), 1)), np.tile(hexc("#8c4440"), (len(V_), 1)), step(0.35, 0.75, t))
        C = lerp(C, flesh * (0.7 + 0.6 * noise_at(V_, 24.0, 401, 3))[:, None], inside.astype(float) * 0.92)
        # old hide is never one red: dark saddles over the back, dusty brown and grey worn patches, a paler flank, dark skin deep in the folds
        S_ = (W == SKIN).astype(float)
        m1, m2, m3 = noise_at(V_ * [1, 0.7, 1.2], 1.5, 431, 4), noise_at(V_, 4.2, 433, 4), noise_at(V_, 11.0, 435, 3)
        C = lerp(C, np.tile(hexc("#2b0f0b"), (len(V_), 1)), S_ * step(0.52, 0.72, m1 + 0.22 * N[:, 2]) * 0.62)
        C = lerp(C, np.tile(hexc("#7d4a34"), (len(V_), 1)), S_ * step(0.56, 0.74, m2) * 0.50)
        C = lerp(C, np.tile(hexc("#8d6a58"), (len(V_), 1)), S_ * step(0.62, 0.80, m3) * step(0.75, 0.2, np.abs(N[:, 2])) * 0.35)
        C = lerp(C, np.tile(hexc("#1c0806"), (len(V_), 1)), S_ * step(0.72, 0.30, A[:, 0]) * 0.55)
        # yellowed roots, paler points
        k = W == BONE
        C[k] *= (0.62 + 0.55 * noise_at(V_[k], 14.0, 411, 3))[:, None]
        # brown at the gums, on both rows: how far a tooth stands from its own jaw
        h2 = hinge[1] + (t[k] - hinge[0]) * L * np.sin(o) + (h[k] - hinge[1]) * np.cos(o)
        out_ = np.where(h[k] > np.interp(t[k], TOP[0], TOP[2]) - 0.30, np.interp(t[k], TOP[0], TOP[2]) - h[k], h2 - np.interp(t[k], LOW[0], LOW[1]))
        C[k] = lerp(C[k], np.tile(hexc("#4a2c16"), (int(k.sum()), 1)), step(0.10, -0.01, out_) * (t[k] > 0.25) * 0.8)
        # pale scars across the snout
        s = np.abs(noise_at(V_ * [1, 1, 2.2], 5.0, 421, 2) - 0.5)
        C = lerp(C, np.tile(hexc("#a8705c"), (len(V_), 1)), step(0.012, 0.0, s) * step(0.3, 0.5, t) * (W == SKIN) * 0.45)
        return C

    def dry(V_, W):
        q = V_ - H
        t, h, x = (q @ f) / L, q @ u, np.abs(V_[:, 0])
        wet = step(0.24, 0.32, t) * step(1.0, 0.95, t) * (x < np.interp(t, TOP[0], TOP[3]) * 0.74) * (h < np.interp(t, TOP[0], TOP[2]) + 0.05) * (h > np.interp(t, [0.2, 1.0], [-0.30, -0.62]))
        return (W == SKIN) * np.where(wet > 0.5, -0.12, 0.20)

    def mouth(P):
        """Which points surely belong to the skull (1), the lower jaw (2) or the body (3), and how firmly each jaw holds what is on it."""
        y, h = (P - H) @ f, (P - H) @ u
        z, w = y - hinge[0] * L, h - hinge[1]
        y2, h2 = hinge[0] * L + z * np.cos(o) - w * np.sin(o), hinge[1] + z * np.sin(o) + w * np.cos(o)
        t, t2 = y / L, y2 / L
        up = (t > 0.30) & (t < 1.2) & (h > np.interp(t, TOP[0], TOP[2]) + 0.09)
        down = (t2 > 0.30) & (t2 < 1.2) & (h2 < np.interp(t2, LOW[0], LOW[1]) - 0.07) & (h < 0.1) & (h2 > -0.9)
        return np.where(up, 1, np.where(down, 2, np.where(t < 0.20, 3, 0))), np.clip((np.maximum(t, t2) - 0.32) / 0.14, 0, 1)

    return dict(clay=c, mouth=mouth, dry=dry, joints=dict(hips=V(0, 0, 3.0), chest=V(0, -1.6, 3.1), neck=V(0, -2.35, 3.5), head=V(0, -3.25, 4.45), nose=at(0.95, 0.05), jaw=at(*hinge), chin=jaw(0.9, -0.2), tail1=V(0, 1.4, 2.85), tail2=V(0, 3.3, 2.75), tail3=V(0, 5.0, 2.82), tip=V(0, 6.6, 2.96), th=hip, kn=kn, an=an_, to=ft),
                relief=[0.013, 13.0, 0.034, 0.0024, 0.0], paint=paint, zoom=(0, -4.0, 4.35, 1.15), scale=1, side_eye=e)


def bull():
    """A bull Hulk: a huge grey horned beast. Built like a bison crossed with a rhinoceros: hump, deep chest, folded hide."""
    from sdf import Clay
    c = Clay()
    c.soft = 1.0
    mid = lambda y, top, low, w: ((0, y, (top + low) / 2), w, (top - low) / 2)
    c.loft([mid(1.66, 2.10, 1.58, 0.22), mid(1.45, 2.24, 1.36, 0.42), mid(1.05, 2.30, 1.22, 0.55), mid(0.55, 2.28, 1.12, 0.60), mid(0.0, 2.38, 1.04, 0.68), mid(-0.45, 2.66, 1.02, 0.70), mid(-0.85, 2.78, 1.06, 0.62), mid(-1.20, 2.62, 1.16, 0.48), mid(-1.55, 2.38, 1.28, 0.36), mid(-1.80, 2.20, 1.42, 0.27)], n=44, box=0.25)
    # great muscles under the hide
    c.blob((0.40, -0.78, 1.90), (0.24, 0.40, 0.66), axis=(0.10, 0.30, 1), k=0.10, mirror=True)
    c.blob((0.46, -0.42, 1.52), (0.20, 0.30, 0.42), axis=(0, 0.5, 1), k=0.09, mirror=True)
    c.blob((0.24, -0.70, 2.46), (0.20, 0.52, 0.30), k=0.12, mirror=True)
    c.blob((0.30, 1.16, 1.84), (0.24, 0.44, 0.52), axis=(0, -0.2, 1), k=0.10, mirror=True)
    for i in range(7):
        y = -0.18 + 0.17 * i
        c.limb((0.578, y, 1.98 - 0.02 * i), (0.578, y + 0.12, 1.40 + 0.02 * i), 0.052, 0.040, k=0.13, mirror=True)
    # legs: shoulder, elbow, knee, thin shin, split hoof
    front = [(V(0.42, -0.78, 1.72), 0.24, 0.42), (V(0.46, -0.62, 1.28), 0.185, 0.290), (V(0.47, -0.66, 0.98), 0.150, 0.200), (V(0.46, -0.72, 0.68), 0.120, 0.135), (V(0.46, -0.72, 0.58), 0.122, 0.140), (V(0.46, -0.71, 0.40), 0.088, 0.105), (V(0.46, -0.74, 0.22), 0.112, 0.125), (V(0.46, -0.80, 0.12), 0.115, 0.135)]
    back = [(V(0.34, 1.20, 1.86), 0.26, 0.52), (V(0.42, 1.08, 1.42), 0.235, 0.390), (V(0.44, 1.00, 1.14), 0.180, 0.260), (V(0.44, 1.20, 0.88), 0.125, 0.185), (V(0.43, 1.42, 0.68), 0.098, 0.150), (V(0.43, 1.42, 0.52), 0.086, 0.112), (V(0.43, 1.36, 0.30), 0.082, 0.098), (V(0.43, 1.30, 0.13), 0.112, 0.130)]
    for q in (front, back):
        c.loft(q, n=24, box=0.18, mirror=True, up=(0, -1, 0))
        w = q[-1][0]
        for s in (-1, 1):
            c.loft([(w + V(0.055 * s, 0.03, -0.01), 0.050, 0.105), (w + V(0.062 * s, -0.03, -0.075), 0.060, 0.125), (w + V(0.066 * s, -0.06, -0.120), 0.064, 0.140)], n=5, box=0.1, group=BONE, mirror=True, up=(0, -1, 0))
            c.blob(w + V(0.05 * s, 0.15, 0.06), (0.032, 0.040, 0.050), k=0.01, group=BONE, mirror=True)
    # the skull in its own frame: t down the face, h out of the brow, x to the side
    L, H, a = 0.98, V(0, -1.74, 2.02), np.radians(47)
    f, u = V(0, -np.cos(a), -np.sin(a)), V(0, -np.sin(a), np.cos(a))
    at = lambda t, h, x=0.0: H + f * (t * L) + u * h + V(x, 0, 0)
    TOP = ([-0.06, 0.08, 0.22, 0.38, 0.55, 0.72, 0.86, 0.96, 1.03], [0.15, 0.215, 0.215, 0.185, 0.150, 0.130, 0.135, 0.115, 0.050], [-0.24, -0.34, -0.35, -0.31, -0.245, -0.205, -0.205, -0.185, -0.110], [0.20, 0.265, 0.270, 0.220, 0.170, 0.152, 0.178, 0.168, 0.100])
    c.loft([(at(t, (p + q) / 2), w, (p - q) / 2) for t, p, q, w in zip(*TOP)], n=26, box=0.34)
    wide = lambda t: float(np.interp(t, TOP[0], TOP[3]))
    c.blob(at(0.20, -0.15, 0.225), (0.075, 0.20, 0.20), axis=f, up=u, k=0.06, mirror=True)  # jaw muscle
    c.path([at(0.12, 0.16, 0.235), at(0.24, 0.115, 0.262), at(0.36, 0.075, 0.232)], [0.050, 0.056, 0.036], k=0.06, mirror=True)  # brow
    c.blob(at(0.50, -0.01, 0.215), (0.050, 0.085, 0.140), axis=f, up=u, k=0.07, cut=True, mirror=True)
    c.path([at(0.02, 0.205, 0.0), at(0.12, 0.255, 0.0), at(0.24, 0.235, 0.0)], [0.16, 0.18, 0.12], k=0.08)  # thick boss of bone between the horns
    for i in range(16):  # rough knobs on the boss
        t, x = 0.00 + 0.085 * (i % 4) + 0.02 * (i // 4 % 2), -0.150 + 0.100 * (i // 4)
        c.blob(at(t, 0.355 - 0.55 * x * x - 0.9 * (t - 0.12) ** 2, x), (0.045, 0.026, 0.045), axis=f, up=u, k=0.03, group=SKIN)
    # wide wet nose, slit of the mouth, lower lip
    c.blob(at(0.985, 0.035, 0.0), (0.120, 0.060, 0.050), axis=f, up=u, k=0.04)
    c.blob(at(1.000, 0.030, 0.080), (0.036, 0.024, 0.055), axis=f + V(0.5, 0, 0), up=u, k=0.02, cut=True, mirror=True)
    c.path([at(0.985, -0.095, 0.0), at(0.93, -0.100, 0.130), at(0.78, -0.095, 0.180), at(0.62, -0.085, 0.185)], [0.013, 0.013, 0.011, 0.005], k=0.018, cut=True, mirror=True)
    c.blob(at(0.92, -0.170, 0.0), (0.115, 0.055, 0.090), axis=f, up=u, k=0.04)
    for i in range(5):  # wrinkles over the nose
        c.groove([at(0.70 + 0.042 * i, 0.142, 0.0), at(0.70 + 0.042 * i, 0.115, 0.095), at(0.67 + 0.042 * i, 0.02, wide(0.7) + 0.01)], 0.012, 0.012, mirror=True)
    e = at(0.285, 0.035, 0.232)
    c.blob(e + V(0.03, 0, 0), (0.055, 0.050, 0.060), axis=f, up=u, k=0.03, cut=True, mirror=True)
    c.blob(e, (0.046, 0.046, 0.046), k=0.002, group=EYE, mirror=True)
    for h1, r0 in ((0.044, 0.022), (-0.042, 0.018)):
        c.path([e + f * 0.060 + V(-0.012, 0, 0), e + u * h1 + V(0.024, 0, 0), e - f * 0.060 + V(-0.006, 0, 0)], [r0 * 0.7, r0, r0 * 0.7], k=0.012, mirror=True)
    # horns: thick, ridged at the root, sweeping out, forward and up to a point
    from scipy.interpolate import PchipInterpolator as Curve
    K = np.array([at(0.03, 0.10, 0.17), V(0.52, -1.80, 2.16), V(0.84, -1.94, 2.12), V(1.06, -2.26, 2.14), V(1.08, -2.60, 2.34), V(0.98, -2.80, 2.66)])
    g = Curve(np.linspace(0, 1, 6), K)
    T = np.linspace(0, 1, 30)
    R = 0.150 * (1 - T**1.5) ** 0.85 + 0.004
    c.path([V(*g(t)) for t in T], list(R), k=0.012, group=BONE, mirror=True)
    for i, t in enumerate(np.linspace(0.05, 0.60, 15)):
        d = g(t + 0.01) - g(t)
        r = float(np.interp(t, T, R))
        c.blob(g(t), (r * 1.09, r * 1.09, 0.016), axis=d, up=(0, 0, 1), k=0.016, group=BONE, mirror=True)
    c.loft([(V(0.27, -1.64, 2.00), 0.040, 0.050), (V(0.42, -1.58, 1.96), 0.030, 0.095), (V(0.60, -1.56, 1.86), 0.006, 0.030)], n=8, box=0, mirror=True, up=(0, 0.3, 1))  # ears
    # loose hide: throat, shoulder and flank folds
    c.loft([(V(0, -1.72, 1.36), 0.050, 0.10), (V(0, -1.45, 1.16), 0.060, 0.17), (V(0, -1.15, 0.98), 0.070, 0.16), (V(0, -0.85, 0.95), 0.08, 0.08)], n=12, box=0)
    for y0, y1 in ((-0.22, -0.02), (0.78, 0.92)):
        c.groove([V(0.45, y0, 1.12), V(0.70, (y0 + y1) / 2, 1.60), V(0.60, y1, 2.20)], 0.030, 0.034, mirror=True)
    for z in (1.18, 1.06, 0.94):
        c.groove([V(0.30, -0.78, z), V(0.48, -0.90, z + 0.02), V(0.66, -0.70, z + 0.05)], 0.018, 0.020, mirror=True)
    # bony studs down the spine and a tufted tail
    for i in range(15):
        y = -1.45 + 0.21 * i
        z = float(np.interp(y, [-1.55, -1.20, -0.85, -0.45, 0.0, 0.55, 1.05, 1.45, 1.66], [2.38, 2.62, 2.78, 2.66, 2.38, 2.28, 2.30, 2.24, 2.10]))
        c.blob((0, y, z), (0.060, 0.090, 0.075), k=0.05)
        c.blob((0.13, y + 0.10, z - 0.045), (0.045, 0.060, 0.045), k=0.05, mirror=True)
    c.path([V(0, 1.68, 2.00), V(0, 1.86, 1.72), V(0.03, 1.92, 1.30), V(0.05, 1.90, 0.98)], [0.085, 0.052, 0.034, 0.030], k=0.05)
    rng = np.random.default_rng(3)
    for i in range(16):
        d = rng.normal(0, 0.05, 2)
        c.path([V(0.05, 1.90, 1.02), V(0.05 + d[0], 1.90 + d[1], 0.86), V(0.05 + d[0] * 1.3, 1.90 + d[1] * 1.3, 0.64)], [0.020, 0.016, 0.002], k=0.012, group=WOOD)
    hide = painter("#38342f", "#1e1b18", "#48423b", eye="#2e180b", bone="#7d6e55", wood="#1c1613", mud=0.10, height=2.7, stripe=0.10, under="#4c463e", eyes=(e, 0.046, (0.90, -0.42, 0.10)))

    def paint(V_, N, A, W):
        C = hide(V_, N, A, W)
        # a coat has one colour with slow changes, not the spots of bare skin
        even = np.tile(hexc("#5a5650"), (len(V_), 1)) * (0.62 + 0.76 * noise_at(V_, 1.6, 441, 3))[:, None] * (0.45 + 0.55 * step(0.05, 0.7, A[:, 0]))[:, None]
        C = lerp(C, even, (W == SKIN) * 0.72)
        q = V_ - H
        t = (q @ f) / L
        near = np.abs(V_[:, 0]) < 0.25
        C = lerp(C, np.tile(hexc("#1c1717"), (len(V_), 1)) * (0.7 + 0.6 * noise_at(V_, 30.0, 431, 3))[:, None], (W == SKIN) * near * step(0.93, 0.99, t) * step(1.3, 1.2, t) * 0.85)  # the nose
        C *= np.where((W == SKIN) & (coat(V_, N, W) < 0.07), 0.42, 1.0)[:, None]  # bare skin is darker than the hair
        k = W == EYE  # a dark wet eye, brown where light falls in, with a wide pupil
        d = (V_[k] - e * np.stack([np.sign(V_[k][:, 0]), np.ones(k.sum()), np.ones(k.sum())], 1)) / 0.046
        C[k] = np.where((np.hypot((d @ f) / 0.46, (d @ u) / 0.26) < 1)[:, None], 0.003, hexc("#2b160a") * (0.55 + 0.6 * step(0.95, 0.30, np.hypot(d @ f, d @ u)))[:, None])
        k = W == BONE
        far = np.linalg.norm(V_[k] - g(0)[None] * np.stack([np.sign(V_[k][:, 0]), np.ones(k.sum()), np.ones(k.sum())], 1), axis=1)
        C[k] = lerp(C[k], np.tile(hexc("#17120f"), (k.sum(), 1)), step(0.75, 1.35, far) * (V_[k][:, 2] > 1.5) * 0.85)  # horns darken to the tip
        z = V_[:, 2]
        C = lerp(C, np.tile(hexc("#2a2018"), (len(V_), 1)) * (0.7 + 0.6 * noise_at(V_, 9.0, 433, 3))[:, None], step(0.95, 0.25, z + 0.35 * noise_at(V_, 5.0, 434, 3)) * 0.75)  # forest mud up the shins
        C = lerp(C, np.tile(hexc("#1a1410"), (len(V_), 1)), (k & (z < 0.6)) * 0.85)  # dark hooves
        return C

    def coat(V_, N, W):
        """How long the hair is, 0 to 0.7 for 0 to 10 cm: short on the flanks, a mane over hump and throat, curls between the horns, a beard, bare nose and eyes."""
        x, y, z = V_.T
        q = V_ - H
        t, h, slow = (q @ f) / L, q @ u, noise_at(V_, 5.0, 451, 3)
        on = lambda *c: np.prod([step(a, b, w) for a, b, w in c], 0)
        k = 0.13 + 0.42 * on((-0.05, -0.75, y), (1.9, 2.5, z)) + 0.40 * on((-0.55, -0.95, y), (1.55, 1.15, z), (0.42, 0.18, np.abs(x)))
        head = on((-0.12, 0.02, t), (0.42, 0.30, np.abs(x)), (-1.30, -1.60, y))
        k = lerp(k[:, None], (0.135 + 0.40 * on((0.36, 0.16, t), (-0.02, 0.10, h)) + 0.46 * on((0.52, 0.66, t), (-0.08, -0.17, h)))[:, None], head)[:, 0]
        k *= (0.76 + 0.48 * slow) * np.where(head > 0.5, 1, step(0.30, 1.25, z) * 0.2 + 0.8)
        k *= step(0.96, 0.86, t * (head > 0.5) + (h < -0.12) * -0.2)
        for side in (-1, 1):
            k *= step(0.055, 0.10, np.linalg.norm(V_ - e * [side, 1, 1], axis=1))
        return np.clip(np.where(W == SKIN, k, np.where(W == WOOD, 0.35, 0.0)), 0, 0.7)

    return dict(coat=coat, clay=c, joints=dict(hips=V(0, 1.2, 1.85), chest=V(0, -0.6, 2.0), head=V(0, -1.62, 1.92), nose=at(0.98, 0), fl=V(0.42, -0.74, 1.62), fk=V(0.46, -0.72, 0.62), ff=V(0.46, -0.78, 0.10), bl=V(0.38, 1.14, 1.60), bk=V(0.43, 1.40, 0.68), bf=V(0.43, 1.32, 0.10)),
                relief=[0.005, 15, 0.012, 0.0014, 0.0], paint=paint, zoom=(0, -2.05, 1.80, 1.05), scale=1)


def worm():
    """A gamma worm: large, grey, burrowing, with many legs and a round mouth. It rears out of the ground."""
    from scipy.interpolate import CubicSpline
    from sdf import Clay
    c = Clay()
    c.soft = 1.0
    K = np.array([(0.00, 1.42, -0.90), (0.02, 1.42, 0.00), (0.05, 1.32, 0.95), (0.03, 1.02, 1.90), (-0.02, 0.42, 2.70), (-0.02, -0.38, 3.02), (0.0, -1.08, 2.80), (0.0, -1.52, 2.42)])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]
    g = CubicSpline(s / s[-1], K)
    r = lambda t: float(np.interp(t, [0, 0.25, 0.55, 0.80, 0.92, 1.0], [0.56, 0.54, 0.47, 0.42, 0.44, 0.40]))
    n = 27
    side = V(1, 0, 0)
    for i in range(n + 1):
        t = i / n
        p, d = g(t), unit(g(t, 1))
        belly = -unit(np.cross(d, side)) if np.cross(d, side)[2] > 0 or t < 0.4 else unit(np.cross(d, side)) * -1
        R = r(t)
        c.blob(p, (R, R * 0.95, 0.20), axis=d, up=side, k=0.055)
        # a plate over the back of every ring, each lying over the next like roof tiles
        back = -belly
        if i < n:
            c.blob(p + back * R * 0.20 + d * 0.02, (R * 1.06, R * 0.90, 0.088), axis=unit(d - back * 0.30), up=side, k=0.018)
            for x in (-0.55, 0.0, 0.55):  # keels on the plate
                w = unit(back * np.cos(x) + side * np.sin(x))
                q = p + back * R * 0.10 + w * R * 1.00
                c.path([q - d * 0.10 - w * 0.03, q + w * 0.030, q + d * 0.11 + w * 0.045], [0.032, 0.036, 0.008], k=0.035)
            # soft belly between the legs
            c.blob(p + belly * R * 0.55, (R * 0.55, R * 0.52, 0.085), axis=d, up=side, k=0.045)
            for q in (1, -1):  # a jointed leg on each side, ending in a claw
                wave = np.sin(i * 0.85 + (0.6 if q > 0 else 0))
                a = p + side * q * R * 0.82 + belly * R * 0.50
                b1 = a + side * q * 0.30 - belly * 0.06 + d * (0.07 + 0.10 * wave)
                b2 = b1 + side * q * 0.14 + belly * 0.30 + d * 0.14 * wave
                b3 = b2 - side * q * 0.06 + belly * 0.27 - d * 0.02
                c.path([a - side * q * 0.06, a + side * q * 0.05], [0.085, 0.066], k=0.04)
                c.path([a, b1], [0.060, 0.042], k=0.016)
                c.blob(b1, (0.050, 0.050, 0.050), k=0.010)
                c.path([b1, b2], [0.040, 0.026], k=0.010)
                c.path([b2, b3], [0.027, 0.003], k=0.006, group=BONE)
            if i % 2 == 0:  # breathing holes
                for q in (1, -1):
                    c.blob(p + side * q * R * 1.00 + back * R * 0.04, (0.030, 0.045, 0.030), k=0.02, cut=True)
    e, d = g(1.0), unit(g(1.0, 1))
    v = unit(np.cross(d, side))
    ring = lambda a: side * np.cos(a) + v * np.sin(a)
    # the mouth: a thick folded lip, a deep throat, three rings of hooked teeth
    m = 30
    for i in range(m):
        a = 2 * np.pi * i / m
        c.path([e - d * 0.10 + ring(a) * 0.41, e + d * 0.07 + ring(a) * 0.455, e + d * 0.15 + ring(a) * 0.375], [0.070, 0.066 + 0.012 * (i % 2), 0.040], k=0.040)
    c.limb(e - d * 0.95, e - d * 0.10, 0.10, 0.27, k=0.04, cut=True)
    c.limb(e - d * 0.10, e + d * 0.34, 0.27, 0.40, k=0.03, cut=True)
    for i in range(5):  # rings of muscle down the throat
        z, r0 = -0.10 - 0.13 * i, 0.270 - 0.028 * i
        for j in range(18):
            c.blob(e + d * z + ring(2 * np.pi * j / 18) * r0, (0.052, 0.052, 0.030), axis=d, k=0.03)
    for k, (r0, z, long_, count) in enumerate(((0.365, 0.10, 0.150, 28), (0.300, -0.03, 0.120, 22), (0.245, -0.16, 0.095, 16))):
        for i in range(count):
            a = 2 * np.pi * (i + 0.5 * (k % 2)) / count
            L = long_ * (0.80 + 0.35 * ((i * 7) % 5) / 4)
            q = e + d * z + ring(a) * r0
            c.path([q + ring(a) * 0.03, q + d * 0.055 - ring(a) * L * 0.45, q - d * 0.030 - ring(a) * L], [0.027, 0.018, 0.002], k=0.005, group=BONE)
    for i in range(14):  # feelers round the lip
        a = 2 * np.pi * (i + 0.5) / 14
        q, l = e + d * 0.03 + ring(a) * 0.47, 0.10 + 0.05 * ((i * 5) % 3)
        c.path([q, q + ring(a) * l * 0.8 + d * 0.05, q + ring(a) * l + d * (0.05 + l)], [0.034, 0.022, 0.004], k=0.02)
    skin = painter("#67605a", "#1a1513", "#9a9085", bone="#b9a37a", mud=0.55, height=3.2)

    def paint(V_, N, A, W):
        C = skin(V_, N, A, W)
        q = V_ - e
        z = q @ d
        w = np.linalg.norm(q - z[:, None] * d, axis=1)
        T = np.linspace(0, 1, 200)
        from scipy.spatial import cKDTree
        j = cKDTree(g(T)).query(V_)[1]
        D = g(T, 1)[j]
        under = np.cross(D, side)
        under = -under / np.linalg.norm(under, axis=1)[:, None]
        soft = step(0.25, 0.75, ((V_ - g(T)[j]) * under).sum(1) / 0.45) * (W == SKIN)
        C = lerp(C, np.tile(hexc("#7d5f55"), (len(V_), 1)) * (0.6 + 0.8 * noise_at(V_, 16.0, 441, 3))[:, None], soft * 0.65)
        inward = step(0.15, -0.25, (N * (q - z[:, None] * d)).sum(1) / np.maximum(w, 1e-3))
        gum = (W == SKIN) * step(0.44, 0.38, w) * step(-1.0, -0.8, z) * np.maximum(inward, step(0.02, 0.10, z))
        C = lerp(C, lerp(np.tile(hexc("#2a0d0c"), (len(V_), 1)), np.tile(hexc("#8a4540"), (len(V_), 1)), step(-0.5, 0.10, z)) * (0.7 + 0.6 * noise_at(V_, 26.0, 442, 3))[:, None], gum * 0.9)
        # faint green where the gamma shows through between the plates
        C = lerp(C, np.tile(hexc("#5c6f45"), (len(V_), 1)), (W == SKIN) * step(0.55, 0.25, A[:, 0]) * (1 - gum) * 0.35)
        return C

    return dict(clay=c, joints=dict(base=g(0.02), mid=g(0.45), neck=g(0.75), head=e), relief=[0.010, 15, 0.022, 0.0018, 0.0], paint=paint, zoom=(*e, 0.85), scale=1)


def snapper():
    """A Hulk-eater plant: green, with a toothed mouth. Two thin ruffled lobes, like a flytrap's, on a braided stem over thick leaves."""
    from sdf import Clay
    c = Clay()
    c.soft = 1.0
    rng = np.random.default_rng(8)
    traps = []

    def vine(stem, wide, turns=5.2, strands=4, thorns=True):
        for j in range(strands):
            pts = []
            for i in range(17):
                t = i / 16
                p = np.array([np.interp(t, np.linspace(0, 1, len(stem)), [q[k] for q in stem]) for k in range(3)])
                a = j * 2 * np.pi / strands + t * turns
                pts.append(p + V(np.cos(a), np.sin(a) * 0.8, np.sin(a) * 0.3) * (wide - wide * 0.35 * t))
            c.path(pts, list(np.linspace(wide * 1.02, wide * 0.66, 17)), k=0.010)
            for i in range(2, 16, 2) if thorns else ():
                a = rng.uniform(0, 6.28)
                c.path([pts[i], pts[i] + V(np.cos(a), np.sin(a), 0.1) * wide * 1.1, pts[i] + V(np.cos(a), np.sin(a), 0.5) * wide * 1.7], [wide * 0.28, wide * 0.15, 0.002], k=0.010, group=BONE)

    def trap(o, turn, size, gape):
        """One mouth. gape: how far each lobe opens from the middle, in radians."""
        F = V(np.sin(turn), -np.cos(turn), 0)
        x = V(np.cos(turn), np.sin(turn), 0)
        c.blob(o, (0.15 * size, 0.15 * size, 0.13 * size), k=0.05 * size)
        for tilt, s in ((gape[0], 1), (-gape[1], -1)):
            d, up = F * np.cos(tilt) + V(0, 0, np.sin(tilt)), (-F * np.sin(tilt) + V(0, 0, np.cos(tilt))) * s
            out = lambda a: 0.60 + 0.76 * np.cos(a), lambda a: (0.60 + 0.06 * np.cos(2 * a)) * np.sin(a)
            edge = lambda a, k=1.0: o + size * (d * (0.55 + (out[0](a) - 0.55) * k) + x * out[1](a) * k + up * (0.05 * np.sin(5 * a + s) + 0.03 * np.sin(11 * a) - 0.05) * k)
            # the lobe: a shallow dish, built from the hinge outward in thin overlapping leaves
            mid = o + size * (d * 0.60 + up * 0.03)
            c.blob(mid, (0.60 * size, 0.205 * size, 0.76 * size), axis=d, up=up, k=0.04 * size)
            c.blob(mid - up * 0.150 * size, (0.555 * size, 0.235 * size, 0.70 * size), axis=d, up=up, k=0.02 * size, cut=True)
            for i in range(-6, 7):  # ribs over the outside, from the hinge to the rim
                a = i * 0.235
                q = [o + size * up * 0.10] + [mid + size * (d * (0.72 * t * np.cos(a * 1.12) - 0.10 * (1 - t)) + x * 0.56 * t * np.sin(a * 1.12) + up * (0.205 * np.sqrt(max(0.02, 1 - t * t)) - 0.012)) for t in (0.25, 0.5, 0.72, 0.9)] + [edge(a * 1.12) + up * 0.01 * size]
                c.path(q, [0.040 * size, 0.036 * size, 0.031 * size, 0.026 * size, 0.020 * size, 0.014 * size], k=0.022 * size)
            for i in range(-5, 6):  # folds between them on the inside
                a = i * 0.27
                c.path([mid + size * (d * (0.62 * t * np.cos(a) - 0.12 * (1 - t)) + x * 0.48 * t * np.sin(a) - up * (0.150 - 0.235 * np.sqrt(max(0.02, 1 - t * t)) - 0.004)) for t in (0.15, 0.45, 0.7, 0.9)], [0.024 * size, 0.022 * size, 0.018 * size, 0.010 * size], k=0.030 * size)
            L = [edge(a) for a in np.linspace(-2.35, 2.35, 45)]
            c.path(L, [0.022 * size + 0.007 * size * abs(np.sin(i * 1.9)) for i in range(45)], k=0.022 * size)  # ruffled rim
            for i in range(31):  # thorns along the rim, uneven, leaning inward
                a = (i - 15) * 0.128 + rng.uniform(-0.03, 0.03)
                w = unit(d * np.cos(a) + x * np.sin(a))
                t, h = edge(a), size * rng.uniform(0.17, 0.40) * (1 - 0.40 * abs(a) / 1.9)
                bow = size * rng.uniform(0.05, 0.13)
                c.path([t - up * 0.01, t + w * bow - up * h * 0.40, t + w * bow * 0.9 - up * h * 0.75, t + w * bow * 0.3 - up * h], [0.026 * size, 0.017 * size, 0.010 * size, 0.0015], k=0.012 * size, group=BONE)
            traps.append((o, d, up, x, size))

    stem = [V(0, 0.55, -0.05), V(0.06, 0.66, 0.40), V(0.03, 0.55, 0.90), V(0, 0.22, 1.30), V(0, -0.16, 1.46)]
    vine(stem, 0.080)
    trap(V(0, -0.20, 1.46), 0.0, 1.0, (0.66, 0.40))
    # two younger ones, half closed, lower down
    vine([V(0.10, 0.60, 0.05), V(0.45, 0.62, 0.42), V(0.66, 0.40, 0.72), V(0.72, 0.16, 0.80)], 0.036, strands=3, thorns=False)
    trap(V(0.72, 0.12, 0.80), 0.55, 0.46, (0.46, 0.16))
    vine([V(-0.10, 0.60, 0.05), V(-0.42, 0.72, 0.34), V(-0.66, 0.62, 0.55), V(-0.74, 0.46, 0.60)], 0.030, strands=3, thorns=False)
    trap(V(-0.75, 0.42, 0.60), -0.75, 0.36, (0.34, 0.10))
    for i in range(11):  # thick curling leaves on the ground, each with a midrib and a toothed edge
        a, L = 2 * np.pi * i / 11 + 0.25, 0.92 + 0.20 * ((i * 5) % 4) / 1.5
        w, q = V(np.cos(a), np.sin(a), 0), V(0, 0.55, 0.05)
        x = V(-np.sin(a), np.cos(a), 0)
        rise, sway = 0.26 + 0.20 * ((i * 3) % 4) / 3, rng.uniform(-0.18, 0.18)
        way = lambda t: q + w * L * t + x * sway * t * t + V(0, 0, rise * np.sin(np.pi * min(1, t * 0.92)) * 1.05 + 0.02)
        for sgn in (1, -1):  # two halves folded up from the midrib
            c.loft([(way(t) + x * sgn * 0.095 * np.sin(np.pi * t**0.8) ** 0.8 + V(0, 0, 0.030 * np.sin(np.pi * t) + 0.012 * np.sin(t * 19 + i)), max(0.012, 0.115 * np.sin(np.pi * t**0.8) ** 0.8), 0.017) for t in np.linspace(0.06, 0.985, 9)], n=17, box=0, up=tuple(V(0, 0, 1) - x * sgn * 0.38))
        c.path([way(t) - V(0, 0, 0.004) for t in np.linspace(0, 0.97, 9)], list(np.linspace(0.036, 0.010, 9)), k=0.02)
        for t in np.linspace(0.20, 0.92, 11):
            for sgn in (1, -1):
                b_ = way(t) + x * sgn * 0.205 * np.sin(np.pi * t**0.8) ** 0.8 + V(0, 0, 0.065 * np.sin(np.pi * t))
                c.path([way(t - 0.05) + V(0, 0, 0.008), b_], [0.012, 0.006], k=0.014)
                c.path([b_, b_ + x * sgn * 0.040 + w * 0.03], [0.012, 0.002], k=0.006, group=BONE)
    leaf = painter("#41511f", "#141c0a", "#74803a", bone="#b9a86f", mud=0.30, height=1.9)

    def paint(V_, N, A, W):
        C = leaf(V_, N, A, W)
        k = W == BONE
        # thorns are dark at the root and pale at the tip
        C[k] = lerp(np.tile(hexc("#4a2a1c"), (k.sum(), 1)), C[k] * 1.1, step(0.25, 0.75, noise_at(V_[k], 9.0, 452, 3) * 0.5 + 0.5 * A[k][:, 1]))
        for o, d, up, x, size in traps:
            q = (V_ - o - d * 0.60 * size) / size
            f, h, w = q @ d, q @ up, q @ x
            r = np.hypot(w / 0.60, f / 0.78)
            lobe = (r < 1.03) * (h > -0.16) * (h < 0.26) * (W == SKIN)
            inner = lobe * step(-0.05, 0.35, -(N @ up))
            a = np.arctan2(w, f + 0.62)
            vein = step(0.30, 0.10, np.abs(((a / 0.105 + 0.6 * (noise_at(V_, 7.0 / size, 455, 3) - 0.5)) % 1) - 0.5)) * step(0.15, 0.5, r)
            flesh = lerp(np.tile(hexc("#4a0d12"), (len(V_), 1)), np.tile(hexc("#9c3a38"), (len(V_), 1)), step(0.35, 0.72, noise_at(V_, 9.0 / size, 451, 4)) * 0.6 + 0.4 * r)
            flesh = lerp(flesh, np.tile(hexc("#74803a"), (len(V_), 1)), step(0.80, 1.0, r) * 0.7)
            C = lerp(C, flesh * (0.35 + 0.65 * A[:, 0])[:, None] * (1 - 0.40 * vein)[:, None], inner * 0.95)
            C = lerp(C, np.tile(hexc("#4f1f24"), (len(V_), 1)), lobe * (1 - inner) * np.maximum(vein * 0.55, step(0.78, 1.0, r) * 0.60))
        return C

    def mouth(P):
        o, _, _, _, size = traps[0]
        near, seed = np.linalg.norm(P - o, axis=1), np.zeros(len(P), int)
        for k, (_, d, up, x, _) in enumerate(traps[:2], 1):
            q = P - (o + d * 0.60 + up * 0.03)
            seed[(np.abs(q @ up - 0.10) < 0.13) & (np.hypot(q @ d, q @ x) < 0.68) & (near > 0.40)] = k
        for p, *_, s in traps[2:]:
            seed[np.linalg.norm(P - p, axis=1) < 0.7 * s] = 3
        seed[(P[:, 2] < 0.55) | (P[:, 1] > 0.25)] = 3
        return seed, np.clip((near - 0.18) / 0.25, 0, 1)

    return dict(clay=c, mouth=mouth, joints=dict(base=stem[0], mid=stem[2], neck=stem[3], head=stem[4], tip=V(0, -1.2, 1.5)), relief=[0.006, 24, 0.020, 0.0016, 0.0], paint=paint, zoom=(0, -0.75, 1.50, 0.95), scale=1)


def skull(old=False):
    """One stone of the wall in the Barrens: a Hulk's skull without its lower jaw, dried and sand-worn. About a metre deep, facing -y.
    `old` has lain there longer: a hole in the crown, a broken cheek and few teeth left."""
    from sdf import Clay
    c = Clay()
    rng = np.random.default_rng(12 if old else 5)
    c.blob((0, 0.12, 0.13), (0.335, 0.44, 0.33), k=0.05)  # brain case
    c.blob((0, 0.33, 0.05), (0.27, 0.22, 0.24), k=0.10)
    c.blob((0, -0.15, 0.14), (0.285, 0.25, 0.23), k=0.10)  # low forehead
    c.blob((0.27, 0.06, 0.03), (0.10, 0.20, 0.17), k=0.08, mirror=True)
    c.blob((0, -0.255, 0.115), (0.265, 0.165, 0.150), k=0.09)  # the brow grows out of the forehead
    c.blob((0.205, -0.225, -0.020), (0.110, 0.125, 0.130), k=0.06, mirror=True)  # wall behind the eyes
    c.blob((0, 0.16, -0.14), (0.20, 0.27, 0.13), k=0.08)  # underside
    c.blob((0.245, 0.13, -0.19), (0.055, 0.075, 0.10), k=0.05, mirror=True)
    c.path([(0, -0.405, 0.060), (0.10, -0.420, 0.092), (0.21, -0.375, 0.090), (0.300, -0.285, 0.030)], [0.040, 0.050, 0.047, 0.040], k=0.085, mirror=True)  # the heavy brow
    c.blob((0, -0.27, -0.17), (0.165, 0.16, 0.19), k=0.07)  # the face under it
    c.blob((0.125, -0.315, -0.190), (0.105, 0.115, 0.105), k=0.07, mirror=True)  # below the eyes
    c.blob((0, -0.28, -0.305), (0.178, 0.180, 0.095), k=0.06)  # upper jaw
    c.path([(0.305, -0.275, 0.030), (0.310, -0.285, -0.060), (0.272, -0.315, -0.135), (0.175, -0.365, -0.200)], [0.034, 0.038, 0.052, 0.050], k=0.075, mirror=True)  # cheekbone
    if not old:
        c.path([(0.300, -0.28, -0.110), (0.372, -0.15, -0.100), (0.372, -0.02, -0.085), (0.300, 0.09, -0.060)], [0.030, 0.021, 0.019, 0.030], k=0.030, mirror=True)
    else:
        c.path([(0.300, -0.28, -0.110), (0.365, -0.16, -0.103), (0.372, -0.12, -0.10)], [0.030, 0.021, 0.012], k=0.030)
        c.path([(-0.300, -0.28, -0.110), (-0.372, -0.15, -0.100), (-0.372, -0.02, -0.085), (-0.300, 0.09, -0.060)], [0.030, 0.021, 0.019, 0.030], k=0.030)
    c.path([(0, -0.415, 0.030), (0, -0.452, -0.035), (0, -0.478, -0.085)], [0.040, 0.034, 0.018], k=0.035)  # bridge of the nose
    # hollows
    c.blob((0.385, -0.12, 0.035), (0.085, 0.13, 0.14), k=0.07, cut=True, mirror=True)  # temples
    c.blob((0.158, -0.420, -0.036), (0.099, 0.200, 0.080), axis=(0.16, 0.10, 1), k=0.034, cut=True, mirror=True)  # eye sockets
    c.blob((0.128, -0.270, -0.045), (0.045, 0.10, 0.038), k=0.04, cut=True, mirror=True)
    c.blob((0.034, -0.455, -0.150), (0.036, 0.16, 0.070), axis=(0.30, 0, 1), k=0.016, cut=True, mirror=True)  # nose
    c.blob((0.055, -0.44, -0.185), (0.032, 0.14, 0.032), k=0.02, cut=True, mirror=True)
    c.blob((0.262, -0.345, -0.255), (0.070, 0.10, 0.060), k=0.05, cut=True, mirror=True)  # under the cheeks
    c.blob((0, -0.225, -0.415), (0.105, 0.150, 0.070), k=0.03, cut=True)  # palate
    c.blob((0.215, -0.085, -0.205), (0.090, 0.090, 0.150), k=0.05, cut=True, mirror=True)  # where the jaw muscle passed
    # teeth, worn and uneven, the canines long
    for i in range(16):
        a = (i - 7.5) * 0.200
        if rng.random() < (0.62 if old else 0.12):
            continue
        q = V(np.sin(a) * 0.158, -0.262 - 0.172 * np.cos(a), -0.352)
        out = V(np.sin(a), -np.cos(a), 0)
        fang = abs(abs(i - 7.5) - 2.5) < 0.1
        w, L = (0.0215 if fang else 0.0190 if abs(i - 7.5) < 3 else 0.0235), (0.118 if fang else rng.uniform(0.058, 0.076))
        c.path([q + V(0, 0, 0.045), q - V(0, 0, 0.030), q - V(0, 0, L) - out * 0.010], [w * 0.72, w, w * (0.42 if fang else 0.80)], k=0.007, group=BONE)
    if old:
        c.blob((0.13, 0.02, 0.45), (0.115, 0.150, 0.13), k=0.012, cut=True)
        c.blob((0.21, 0.11, 0.42), (0.075, 0.085, 0.10), k=0.010, cut=True)
        c.blob((0, 0.12, 0.13), (0.290, 0.390, 0.285), k=0.01, cut=True)  # it is hollow

    def crack(a, b, wander, r, depth, n=14):
        """A wandering line over the bone. Points sit near the surface; the groove finds it."""
        a, b, pts = V(*a), V(*b), []
        for t in np.linspace(0, 1, n):
            p = a * (1 - t) + b * t + rng.normal(0, wander, 3)
            o = V(0, 0.12, 0.13)
            u = (p - o) / [0.335, 0.44, 0.33]
            pts.append(o + (p - o) / np.linalg.norm(u))
        c.groove(pts, r, depth)

    crack((0.33, -0.10, 0.10), (-0.33, -0.10, 0.10), 0.014, 0.0060, 0.009, 40)  # where the plates of the crown meet
    crack((0, -0.06, 0.47), (0, 0.52, 0.18), 0.014, 0.0060, 0.009, 34)
    crack((0, 0.50, 0.24), (0.30, 0.34, -0.06), 0.014, 0.0055, 0.008, 24)
    crack((0, 0.50, 0.24), (-0.30, 0.34, -0.06), 0.014, 0.0055, 0.008, 24)
    for k in range(5 if old else 3):
        a, d = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
        q = V(0.335 * np.cos(a), 0.12 + 0.44 * np.sin(a), 0.22)
        crack(q, q + V(np.cos(d) * 0.22, np.sin(d) * 0.22, rng.uniform(0.05, 0.25)), 0.012, 0.0040, 0.010, 12)

    bone, pale, dirt, dark = map(hexc, ("#94805f", "#c4b390", "#5a3f2a", "#1a100b"))

    def paint(V_, N, A, W):
        n1, n2, n3 = noise_at(V_, 5.0, 31, 4), noise_at(V_, 21.0, 35, 4), noise_at(V_, 80.0, 39, 2)
        cav, far = A[:, 0], A[:, 1]
        T = lambda k: np.tile(k, (len(V_), 1))
        C = lerp(T(bone), T(pale), step(0.40, 0.75, n1) * 0.75)
        C = lerp(C, T(dirt), step(0.62, 0.30, cav + (n2 - 0.5) * 0.35) * 0.85)  # soil stays in every crease
        C = lerp(C, T(dirt * 1.25), step(0.60, 0.78, n2) * 0.45)
        C = lerp(C, T(hexc("#8a5a3a")), step(0.05, -0.40, V_[:, 2] + (n1 - 0.5) * 0.4) * 0.45)
        C = lerp(C, T(hexc("#b9a071")), (W == BONE) * 0.55)
        C = lerp(C, T(dark), step(0.72, 0.22, far) * 0.95)
        return C * (0.78 + 0.44 * n3)[:, None]

    return dict(clay=c, joints=dict(base=V(0, 0.4, 0), head=V(0, -0.4, 0), neck=V(0, 0.1, 0)), relief=[0.0, 1, 0.012, 0.0, 0.0], paint=paint, zoom=(0, -0.30, -0.08, 0.45), scale=1)


CAST = dict(dinosaur=dinosaur, bull=bull, worm=worm, snapper=snapper, skull=skull, skull_old=lambda: skull(True))

"""Skeletons: bone, where it starts, where it ends, parent, and how far its pull reaches (share of its own length is not enough for thick bodies)."""
DINO = [("hips", "hips", "chest", None), ("chest", "chest", "neck", "hips"), ("neck", "neck", "head", "chest"), ("head", "head", "nose", "neck"), ("jaw", "jaw", "chin", "head"),
        ("tail1", "hips", "tail1", "hips"), ("tail2", "tail1", "tail2", "tail1"), ("tail3", "tail2", "tail3", "tail2"), ("tail4", "tail3", "tip", "tail3")]
for s_ in "LR":
    DINO += [(f"thigh{s_}", f"th{s_}", f"kn{s_}", "hips"), (f"shin{s_}", f"kn{s_}", f"an{s_}", f"thigh{s_}"), (f"foot{s_}", f"an{s_}", f"to{s_}", f"shin{s_}")]
BULL = [("hips", "hips", "chest", None), ("chest", "chest", "head", "hips"), ("head", "head", "nose", "chest")]
for s_ in "LR":
    BULL += [(f"arm{s_}", f"fl{s_}", f"fk{s_}", "chest"), (f"fore{s_}", f"fk{s_}", f"ff{s_}", f"arm{s_}"), (f"thigh{s_}", f"bl{s_}", f"bk{s_}", "hips"), (f"shin{s_}", f"bk{s_}", f"bf{s_}", f"thigh{s_}")]
WORM = [("base", "base", "mid", None), ("mid", "mid", "neck", "base"), ("head", "neck", "head", "mid")]
SNAP = [("base", "base", "mid", None), ("mid", "mid", "neck", "base"), ("head", "head", "tip", "mid"), ("jaw", "head", "chin", "mid")]
ONE = [("base", "base", "head", None)]
RIG = dict(dinosaur=DINO, bull=BULL, worm=WORM, snapper=SNAP, skull=ONE, skull_old=ONE)
# fine voxel, coarse voxel (mm), triangles, colour picture size
SIZE = dict(dinosaur=(10.5, 23, 26000, 2048), bull=(7.5, 15, 20000, 2048), worm=(8.0, 16, 22000, 2048), snapper=(6.0, 12, 18000, 2048), skull=(4.5, 9, 1500, 1024), skull_old=(4.5, 9, 1500, 1024))


def both_sides(J):
    """Left and right copies of every joint that is off the middle."""
    out = {}
    for k, v in J.items():
        v = np.asarray(v, float)
        if abs(v[0]) > 0.02 and k not in ("mid", "tip", "head", "neck", "base"):
            out[k + "L"], out[k + "R"] = v, v * [-1, 1, 1]
        else:
            out[k] = v
    if "crown" not in out and "neck" in out and "head" in out:
        out["crown"] = out["head"] + (out["head"] - out["neck"]) * [0, 0.2, 1.6]
    if "chin" not in out and "tip" in out:
        out["chin"] = out["tip"] * [1, 1, 0.75]
    return out
