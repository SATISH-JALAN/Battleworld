"""The sea Hulk: "a giant green water creature with fins and long limbs" (data/greenland.json, Planet Hulk #3).

Built on the same anatomy as the people, stretched, with a fish's eyes, gills, webbed hands and fins of thin skin held
up by bony rays. The shape is ours; the comic is only the source for what it is.
"""
import numpy as np

import body as b
import people as pe
import skin as sk
import wardrobe as wd
from skin import noise, step


def tall(k=1.0):
    """Long thin limbs, big hands and feet, a deep chest on a narrow waist."""
    g = lambda a, c=1.0: (a, c)
    return pe.pair({"upperarm01": g(1.22, 1.34), "upperarm02": g(1.20, 1.34), "lowerarm01": g(1.36, 1.42), "lowerarm02": g(1.26, 1.42), "wrist": g(1.42, 1.45), "shoulder01": g(1.32, 1.25), "clavicle": g(1.2, 1.25),
                    "upperleg01": g(1.02, 1.05), "upperleg02": g(1.04, 1.05), "lowerleg01": g(1.10, 1.08), "lowerleg02": g(1.05, 1.08), "foot": g(1.35, 1.45)}
                   | {f"metacarpal{j}": g(1.35, 1.40) for j in (1, 2, 3, 4)} | {f"finger{f}-{j}": g(1.25, 1.50) for f in (1, 2, 3, 4, 5) for j in (1, 2, 3)}) \
        | {"spine01": g(1.26, 1.10), "spine02": g(1.28, 1.10), "spine03": g(1.18, 1.05), "spine04": g(1.02, 1.05), "spine05": g(0.98, 1.05), "neck01": g(1.62, 0.92), "neck02": g(1.55, 0.92), "neck03": g(1.35, 0.95), "head": (1.06, 1.06)}


FACE = {
    "head/head-scale-horiz-incr": 0.35, "head/head-scale-vert-decr": 0.7, "head/head-oval": 0.4, "head/head-round": 0.4, "head/head-back-scale-depth-incr": 0.6, "head/head-age-incr": 0.35,
    "forehead/forehead-trans-backward": 1.2, "forehead/forehead-scale-vert-decr": 1.2, "eyebrows/eyebrows-trans-forward": 0.4, "eyebrows/eyebrows-angle-down": 0.6,
    "eyes/both:eye-scale-incr": 1.7, "eyes/both:eye-trans-out": 0.9, "eyes/both:eye-bag-incr": 0.4,
    "nose/nose-volume-decr": 1.0, "nose/nose-scale-depth-decr": 1.0, "nose/nose-width1-incr": 0.7, "nose/nose-width2-incr": 0.6, "nose/nose-scale-vert-decr": 0.5, "nose/nose-compression-compress": 0.7, "nose/nose-flaring-decr": 0.5,
    "mouth/mouth-scale-horiz-incr": 2.1, "mouth/mouth-angles-down": 0.9, "mouth/mouth-upperlip-volume-decr": 0.8, "mouth/mouth-lowerlip-volume-decr": 0.5, "mouth/mouth-trans-forward": 0.5,
    "chin/chin-width-decr": 0.3, "chin/chin-prominent-decr": 0.4, "chin/chin-jaw-drop-incr": 0.6, "chin/chin-bones-incr": 0.5, "cheek/both:cheek-bones-incr": 0.6, "cheek/both:cheek-volume-decr": 0.9,
    "ears/both:ear-scale-decr": 1.3, "ears/both:ear-wing-decr": 0.8,
    "expression/units/caucasian/mouth-open": 0.34, "expression/units/caucasian/eyebrows-pair:-down": 0.5,
}


def mould(c):
    pe.slopes(0.40, 0.0, -0.06)(c)
    P = b.base()[0]
    at = lambda q: c.V[int(np.argmin(((P[: b.BODY] - q) ** 2).sum(1)))].copy()
    c.pull(at([0.58, 8.0, 0.75]), (0.55, 0.50, 0.75), (-0.16, -0.10, -0.03))  # round corners above the temples
    c.pull(at([0.62, 8.1, 0.10]), (0.50, 0.50, 0.75), (-0.12, -0.05, 0))
    # no outer ears: the points of the plain mesh's ear are pressed flat, and the fan grows from there
    for x in (1, -1):
        ear = np.nonzero((P[:, 0] * x > 0.735) & (P[:, 1] > 6.84) & (P[:, 1] < 7.42) & (P[:, 2] > 0.12) & (P[:, 2] < 0.62))[0]
        ear = ear[ear < b.BODY]
        m = c.V[ear].mean(0)
        c.V[ear] = m + (c.V[ear] - m) * [0.05, 0.55, 0.55] - [0.10 * x, 0, 0]
    c.pull("tip", (0.40, 0.46, 0.60), (0, 0.02, -0.34))       # hardly any nose, only slits
    c.pull((0, 7.10, 1.45), (0.45, 0.50, 0.6), (0, 0, -0.05))
    c.pull((0.34, 7.52, 1.30), (0.30, 0.22, 0.5), (0.03, 0.05, 0.09))  # a ridge above each eye
    c.pull((0, 6.55, 1.35), (0.75, 0.55, 0.8), (0, 0, 0.10))  # the muzzle comes forward instead
    c.size("crown", (1.35, 1.15, 1.5), (0.66, 0.86, 1.0))  # narrow on top, like a fish seen from the front
    c.pull((0, 7.95, 0.95), (0.95, 0.55, 0.7), (0, -0.06, -0.14))  # a low forehead that runs straight back into the crest
    c.pull((0.34, 6.72, 1.20), (0.24, 0.20, 0.45), (0.17, -0.03, -0.05))  # the mouth of a hunting fish: wide, with the corners far back


def carve(s):
    pe.lines(s, 0.25, 0.10, 0.5)
    # gills: four slits on each side of the neck
    for i in range(4):
        L = sk.curve([(6.52 - 0.05 * i, 0.44 - 0.17 * i), (6.32 - 0.05 * i, 0.36 - 0.17 * i), (6.08 - 0.03 * i, 0.40 - 0.17 * i), (5.90 - 0.02 * i, 0.50 - 0.16 * i)])
        q = np.nonzero((np.abs(s.R[:, 0]) > 0.25) & (np.abs(s.R[:, 0]) < 1.0) & (s.R[:, 1] > 5.6) & (s.R[:, 1] < 6.8))[0]
        d, t = sk.along(s.W[q][:, [1, 2]], L)
        end = step(0, 0.2, t) * step(0, 0.2, 1 - t)
        s.h[q] += end * (-0.040 * np.exp(-((d / 0.036) ** 2)) + 0.024 * np.exp(-(((d - 0.075) / 0.040) ** 2)))
        s.blood[q] = np.maximum(s.blood[q], end * np.exp(-((d / 0.03) ** 2)))
    s.veins(sk.VEINS, high=0.012)
    # plates of scale stand up on the shoulders, the back and the outer arms
    k = step(0.2, -0.5, s.R[:, 2]) * step(1.0, 3.0, s.R[:, 1])
    s.h += k * 0.020 * np.clip(noise(s.R, 5.5, 611, 2) * 3, -0.2, 1)


# ---------------------------------------------------------------- fins

def fin(w, name, base, tip, rays, thick=0.010, dip=0.26, curl=0.0, tris=420, weight=None, rows=16):
    """A sheet of skin from a line on the body (base) out to a line in the water (tip), with a bony ray every so often."""
    n = rays * 7 + 1
    at = np.linspace(0, 1, n)
    g = lambda P: np.column_stack([np.interp(at, np.linspace(0, 1, len(P)), P[:, i]) for i in range(3)])
    A, B = g(np.asarray(base, float)), g(np.asarray(tip, float))
    for _ in range(3):
        A[1:-1] = (A[:-2] + A[1:-1] * 2 + A[2:]) / 4
    f = (at * rays) % 1.0
    ray = np.exp(-((np.minimum(f, 1 - f) / 0.13) ** 2))
    long_ = 1 - dip * np.sin(np.pi * f) ** 0.8 + 0.03 * np.sin(np.arange(n) * 2.3)
    v = np.linspace(-0.10, 1, rows)[:, None]  # the root is sunk into the body
    d = B - A
    P = A + d * (v * long_)[..., None]
    side = b.unit(np.cross(d, np.gradient(A, axis=0)))
    P = P + side * ((curl * np.clip(v, 0, 1) ** 2 + 0.018 * np.clip(v, 0, 1) * np.sin(at * rays * np.pi * 2)) * np.linalg.norm(d, axis=1))[..., None]
    t = thick * (0.30 + 1.5 * ray * (1 - 0.65 * np.clip(v, 0, 1)) + 0.9 * step(0.18, -0.02, v))
    V, F = pe.slab(P, t[..., None])
    p = w.solid(name, V, F, spot="cloth", tris=tris, paint=skin_of_fin, weight=weight)
    r = np.column_stack([np.tile(at, rows), np.repeat(v[:, 0], n), np.tile(ray, rows)])
    p["R"] = np.vstack([r, r])
    return p


def skin_of_fin(V, F, R, ao):
    from finish import hexc
    n1, n2 = noise(V, 5.0, 621, 4), noise(V, 34.0, 622, 3)
    v, ray = np.clip(R[:, 1], 0, 1), R[:, 2]
    C = wd.mix(np.tile(hexc("#3d5633"), (len(V), 1)), hexc("#6d7a3e"), np.clip(v * 0.8 + n1, 0, 1))
    C = wd.mix(C, hexc("#7a4a2c"), np.clip((v - 0.62) * 1.7 + n1 * 0.8, 0, 0.75))
    C = wd.mix(C, hexc("#1d2a1a"), np.clip(step(0.10, 0.30, noise(V, 11.0, 623, 3)) * 0.75, 0, 1) * (1 - ray))
    C = wd.mix(C, hexc("#8d8a58"), ray * 0.45)
    C = C * (1 + n2 * 0.6)[:, None].clip(0.5, 1.5) * (0.45 + 0.55 * ao)[:, None]
    return C, np.clip(0.36 + n2 * 0.3 + 0.1 * ray, 0.2, 0.7), np.zeros(len(V))


def on(*names):
    """Hangs a fin on the given bones, split by height when there is more than one."""
    def f(Q, W, all_):
        o = np.zeros_like(W)
        if len(names) == 1:
            o[:, all_.index(names[0])] = 1
            return o
        z = (Q[:, 2] - Q[:, 2].min()) / np.ptp(Q[:, 2]) * (len(names) - 1)
        for i, n in enumerate(names):
            o[:, all_.index(n)] = np.clip(1 - np.abs(z - i), 0, 1)
        return o
    return f


def wear(w):
    n = int(w.levels[2].max()) + 1
    R, S = w.R[:n], w.S[:n]
    k = w.k * 10  # metres on this body for a metre on the plain mesh
    arm = pe.arm_place(R)
    # a sail down the spine
    ys = np.linspace(5.75, 0.9, 22)
    line = lambda y: S[(np.abs(R[:, 0]) < 0.10) & (np.abs(R[:, 1] - y) < 0.12) & (R[:, 2] < 0.2)]
    A = np.array([line(y)[np.argmax(line(y)[:, 1])] for y in ys]) * [0, 1, 1]
    t = np.linspace(0, 1, len(ys))
    L = 0.205 * k * (0.35 + np.sin(np.pi * (t * 0.85 + 0.10)) ** 0.9)
    fin(w, "sail", A, A + L[:, None] * np.array([0, 0.93, 0.40]) + L[:, None] * np.outer(t, [0, 0, -0.5]), 11, tris=1500, thick=0.020, weight=on("hips", "spine", "chest"))
    # a crest over the head
    mid = (np.abs(R[:, 0]) < 0.07) & (R[:, 1] > 6.3)
    a = np.radians(np.linspace(58, 188, 14))
    c0 = np.array([0, 7.35, 0.15])
    d = np.stack([0 * a, np.sin(a), np.cos(a)], 1)
    A = np.array([S[mid][np.argmax((b.unit(R[mid] - c0) @ q) * 4 + (R[mid] - c0) @ q * 0.2)] for q in d]) * [0, 1, 1]
    L = 0.115 * k * (0.25 + np.sin(np.pi * np.linspace(0.06, 0.90, 14)))
    lean = np.stack([0 * a, -d[:, 2] + 0.55, d[:, 1] + 0.05], 1)
    fin(w, "crest", A, A + L[:, None] * b.unit(lean), 8, tris=800, thick=0.014, weight=on("head"))
    for s, x in (("L", 1), ("R", -1)):
        mine = R[:, 0] * x > 0
        # a fan where the ear would be
        a = np.linspace(0, 1, 9)
        A = np.array([S[mine][np.argmin(((R[mine] * [x, 1, 1] - p) ** 2).sum(1))] for p in np.column_stack([np.full(9, 0.76), 7.62 - 0.80 * a, 0.44 - 0.22 * a])])
        D = b.unit(np.column_stack([np.full(9, 0.95 * x), 0.62 + 0.15 * np.sin(a * 3), 0.85 - 1.55 * a]))
        fin(w, f"ear{s}", A, A + D * (0.150 * k * (0.62 + 0.5 * np.sin(np.pi * (0.15 + a * 0.75))))[:, None], 6, tris=560, thick=0.013, curl=0.10 * x, weight=on("head"))
        # blades along the forearm and the calf
        out = b.unit(np.array([0.75 * x, 0.72, 0]))
        at = np.linspace(1.10, 1.92, 12)
        slices = [S[mine & (np.abs(arm - q) < 0.05)] for q in at]
        A = np.array([q[np.argmax(q @ out)] for q in slices])
        down = b.unit(A[-1] - A[0])
        u = np.linspace(0, 1, 12)
        L = 0.170 * k * (0.28 + np.sin(np.pi * (0.12 + 0.76 * u)))
        fin(w, f"blade{s}", A, A + L[:, None] * b.unit(out - down * 0.65), 7, tris=620, thick=0.016, weight=on(f"fore{s}"))
        back = b.unit(np.array([0.30 * x, 1, 0]))
        slices = [S[mine & (np.abs(R[:, 1] - y) < 0.12) & (np.abs(R[:, 0]) < 2.4)] for y in np.linspace(-4.3, -6.9, 12)]
        A = np.array([q[np.argmax(q @ back)] for q in slices])
        fin(w, f"calf{s}", A, A + 0.8 * L[:, None] * b.unit(back + [0, 0, 0.55]), 6, tris=420, thick=0.016, weight=on(f"shin{s}"))
        # long fins that hang from the hips
        for i, (lo, hi, long_) in enumerate(((-0.75, 0.75, 0.42), (0.75, 1.75, 0.32), (-1.75, -0.75, 0.32))):
            a = np.linspace(lo, hi, 9)
            ringed = S[(np.abs(R[:, 1] - 0.75) < 0.16) & (np.abs(R[:, 0]) < 2.2)]
            c = ringed.mean(0)
            D = np.column_stack([np.cos(a) * x, np.sin(a), 0 * a])
            A = np.array([ringed[np.argmax(ringed @ q)] for q in D])
            A[:, 2] = c[2]
            fin(w, f"hip{s}{i}", A, A + long_ * k * 0.5 * (D * 0.45 + np.array([0, 0, -1.0])), 6, tris=360, thick=0.014, dip=0.18, weight=on("hips"))
        # skin between the fingers
        J = lambda f, j: w.m(b.joint(w.V, b.rig()[f"finger{f}-{j}.{s}"]["head"])[None])[0]
        E = lambda f: w.m(b.joint(w.V, b.rig()[f"finger{f}-3.{s}"]["tail"])[None])[0]
        parts = []
        for f in (1, 2, 3, 4):
            v = np.linspace(0, 1, 12)
            row = lambda f, top: np.column_stack([np.interp(v, np.linspace(0, 1, 4), np.array([J(f, 1), J(f, 2), J(f, 3), E(f)])[:, i]) for i in range(3)])
            P0, P1 = row(f, 0), row(f + 1, 0)
            u = np.linspace(0, 1, 9)
            reach = 0.86 - (0.34 if f > 1 else 0.42) * np.sin(np.pi * u)
            G = np.empty((12, 9, 3))
            for j, q in enumerate(u):
                for i in range(3):
                    G[:, j, i] = np.interp(v * reach[j], v, P0[:, i] * (1 - q) + P1[:, i] * q)
            parts.append(pe.slab(G, 0.008))
        V, F = pe.many(parts)
        p = w.solid(f"web{s}", V, F, spot="cloth", tris=700, paint=skin_of_fin)
        p["R"] = np.column_stack([np.zeros(len(V)), np.full(len(V), 0.45), np.zeros(len(V))])
    fangs(w, R, S, k)


def wet_teeth(V, F, R, ao):
    """Pale teeth that still show in the shade of an open mouth."""
    C, rough, metal = wd.bone("#d8cfa8", "#6a5c38")(V, F, R, np.maximum(ao, 0.75))
    return C * 1.15, rough * 0.6, metal


def spike(p, n, r, h):
    """A thin cone with a slight curve, sharp at the end."""
    a, t = np.linspace(0, 2 * np.pi, 9)[:, None], np.linspace(0, 1, 5)[None]
    n = b.unit(np.asarray(n, float))
    x = b.unit(np.cross(n, [0.3, 0.5, 0.8]))
    y = np.cross(n, x)
    rr = r * (1 - t**1.15) + 1e-5
    P = p + (np.cos(a) * rr)[..., None] * x + (np.sin(a) * rr)[..., None] * y + (h * t * np.ones_like(a))[..., None] * n + (0.10 * h * t**2 * np.ones_like(a))[..., None] * np.array([0, 1.0, 0])
    i = np.arange(9 * 5).reshape(9, 5)
    return P.reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)


def fangs(w, R, S, k):
    """Thin uneven teeth, standing where a jaw's teeth stand."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(4)
    lips = (R[:, 2] > 1.0) & (np.abs(R[:, 0]) < 0.5) & (R[:, 1] > 6.3) & (R[:, 1] < 7.1)
    N = b.normals(S, w.levels[2])[lips]
    S, skin = S[lips], cKDTree(S[lips])
    at = next((b.SYSTEM / "teeth/teeth_base").glob("*.mhclo"))
    P0, P = b.fit(at, b.base()[0])[0], w.m(b.fit(at, w.V)[0])
    cut = (P0[:, 1].min() + P0[:, 1].max()) / 2
    for name, way, bone, count in (("up", -1, "head", 11), ("low", 1, "jaw", 9)):
        mine = P0[:, 1] > cut if way < 0 else P0[:, 1] < cut
        A0, A = P0[mine], P[mine]
        parts = []
        for x in np.linspace(-0.235, 0.235, count):
            q = np.abs(A0[:, 0] - x) < 0.030
            front = A0[q, 2] > A0[q, 2].max() - 0.05
            p = A[q][front].mean(0) + np.array([0, 0, -way * 0.010 * k])
            for _ in range(12):  # the root stays behind the lip
                j = skin.query(p)[1]
                if (p - S[j]) @ N[j] < -0.005 * k:
                    break
                p = p + [0, 0.003 * k, 0]
            L = k * rng.uniform(0.026, 0.056) * (1.15 - 1.5 * abs(x)) * (1 if way < 0 else 0.7)
            parts.append(spike(p, np.array([x * 0.3 + rng.normal(0, 0.10), -0.18, way]), 0.0058 * k * rng.uniform(0.8, 1.2), L))
        V, F = pe.many(parts)
        p = w.solid(f"fangs_{name}", V, F, spot="gear", tris=2600, paint=wet_teeth, weight=bone)
        p["open"] = 0.40


SEA_GIANT = dict(
    height=4.1, body=b.male(0.85, 0.10, 0.4) | {"torso/torso-vshape-incr": 1.0, "torso/torso-muscle-dorsi-incr": 0.8, "torso/torso-muscle-pectoral-incr": 0.5, "arms/both:upperarm-shoulder-muscle-incr": 0.6, "arms/both:lowerarm-muscle-incr": 0.8},
    face=FACE, swell=tall(), sculpt=mould, stand=dict(arm=34, fore=(0.34, 0.42), leg=9.0, curl=(16, 34, 42), bow=17.0), relief=3.0, carve=carve,
    paint=dict(photo="old_lightskinned_male_diffuse", skin="#2c4231", deep="#101d16", light="#4c6240", flush="#5b5a34", lips="#4d5034", nails="#2a2c1c", vein="#7fa08a", pores=1.0, rough=0.40, grain=0.16, mottle=1.0, belly="#5f6a49", bands=0.75, mouth=0.4, dirt=None),
    wear=wear, lashes=None, teeth=None, brows=None, hair=None, eyes=dict(colour="brown", white="#4a4a22", iris="#c9b23a", bright=0.8),
)
