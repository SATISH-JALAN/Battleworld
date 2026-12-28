"""The people on the arena's seats: ordinary men and women in plain robes, no one from the comics.

Fourteen of them are built here from simple solids, melted together and creased, then copied to the seats.
Each of the fourteen moves its arms and body at its own speed, so no two neighbours move alike.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import extras as E
import stage as S

ROWS, STEP = 6, 1.15  # as in the app: src/domains/greenland/sets.ts

# how each one stands: where the elbow and the hand are (right side, then left; x out, y back, z up, from the shoulder)
UP, FIST, HANG, FOLD, POINT, MOUTH = [(0.16, -0.02, 0.24), (0.13, -0.08, 0.52)], [(0.24, -0.06, 0.12), (0.17, -0.12, 0.38)], [(0.07, 0.03, -0.29), (0.09, -0.05, -0.54)], [(0.08, -0.07, -0.27), (-0.17, -0.21, -0.23)], [(0.12, -0.24, -0.06), (0.10, -0.52, 0.02)], [(0.14, -0.15, -0.16), (-0.09, -0.21, 0.10)]
KINDS = [  # right arm, left arm, what is on the head, build, how far the arms swing, a second cloth
    (UP, UP, "short", 1.00, 0.34, "sash"), (HANG, HANG, "hood", 1.05, 0.05, None), (FIST, HANG, "short", 1.10, 0.42, None), (FOLD, FOLD, "beard", 1.12, 0.03, "cloak"),
    (HANG, POINT, "long", 0.92, 0.10, None), (MOUTH, MOUTH, "long", 0.95, 0.10, "sash"), (UP, FIST, "beard", 1.08, 0.38, None), (HANG, FOLD, "scarf", 0.94, 0.05, "cloak"),
    (FIST, FIST, "bald", 1.10, 0.30, "sash"), (FOLD, HANG, "hood", 1.00, 0.04, "cloak"), (POINT, HANG, "short", 1.00, 0.12, "cloak"), (HANG, UP, "scarf", 0.96, 0.36, None),
    (FOLD, FOLD, "short", 1.04, 0.03, None), (HANG, HANG, "long", 0.93, 0.06, "sash"),
]
# people in a shirt and trousers. They have numbers of their own, from 100, so the crowds above never change. "child": a bigger head on the same bones, for a size near 0.6
TODAY = {
    100: (HANG, HANG, "short", 0.96, 0.05, "child"), 101: (HANG, HANG, "long", 0.90, 0.05, "child"), 102: (HANG, FOLD, "short", 1.00, 0.05, "child"), 103: (FOLD, FOLD, "long", 0.90, 0.03, "child"), 104: (POINT, HANG, "short", 0.94, 0.08, "child"), 105: (UP, HANG, "long", 0.92, 0.25, "child"),
    110: (HANG, HANG, "short", 1.04, 0.05, "trousers"), 111: (HANG, HANG, "long", 0.92, 0.05, "trousers"), 112: (FOLD, FOLD, "short", 1.06, 0.03, "trousers"), 113: (HANG, FOLD, "long", 0.93, 0.05, "trousers"), 114: (HANG, HANG, "short", 1.04, 0.04, "coat"), 115: (HANG, HANG, "long", 0.95, 0.04, "coat"),
    116: (MOUTH, MOUTH, "long", 0.95, 0.10, "trousers"), 117: (UP, UP, "short", 1.00, 0.30, "trousers"), 118: (FIST, HANG, "short", 1.08, 0.30, "trousers"), 119: (UP, FIST, "long", 0.94, 0.34, "trousers"),
}
SHOULDER = 0.168, 0.005, 1.405


def tube(path, size, n=28, crease=None):
    """A closed skin around a path. size: half width and half depth at each point."""
    P, Z = np.array(path, float), np.array([(s, s) if np.isscalar(s) else s for s in size], float)
    q = np.linspace(0, 2 * np.pi, n, endpoint=False)
    d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    side = np.cross(d, [0, 1, 0]); k = np.linalg.norm(side, axis=1)
    side = np.where(k[:, None] > 0.2, side / (k[:, None] + 1e-9), [1, 0, 0]); front = np.cross(side, d)
    r = np.ones((len(P), n)) if crease is None else crease(P, q)
    V = P[:, None] + side[:, None] * (np.cos(q) * Z[:, :1])[..., None] * r[..., None] + front[:, None] * (np.sin(q) * Z[:, 1:])[..., None] * r[..., None]
    i = np.arange(len(P) * n).reshape(-1, n)
    F = [list(f) for f in np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)]
    return V.reshape(-1, 3), F + [list(i[0][::-1]), list(i[-1])]


def ball(at, r, n=20, turn=0.0):
    a = np.linspace(0.02, math.pi - 0.02, n)
    r = np.array(r, float)
    V, F = tube([(0, 0, -math.cos(t)) for t in a], [math.sin(t) for t in a], n)
    c, s = math.cos(turn), math.sin(turn)
    V = V * r
    V = np.stack([V[:, 0], V[:, 1] * c - V[:, 2] * s, V[:, 1] * s + V[:, 2] * c], 1)
    return V + np.array(at), F


def melt(name, solids, voxel, smooth):
    """Many solids become one skin."""
    V, F, k = [], [], 0
    for v, f in solids:
        V.append(v); F += [[i + k for i in q] for q in f]; k += len(v)
    me = bpy.data.meshes.new(name); me.from_pydata(np.vstack(V).tolist(), [], F); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    S.B.select_only(o)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode="OBJECT")
    m = o.modifiers.new("melt", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel
    if smooth:
        q = o.modifiers.new("soft", "SMOOTH"); q.factor = 0.5; q.iterations = smooth
    d = bpy.context.evaluated_depsgraph_get(); g = o.evaluated_get(d).to_mesh()
    P = np.empty(len(g.vertices) * 3, np.float32); g.vertices.foreach_get("co", P)
    g.calc_loop_triangles(); T = np.empty(len(g.loop_triangles) * 3, np.int32); g.loop_triangles.foreach_get("vertices", T)
    o.evaluated_get(d).to_mesh_clear(); bpy.data.objects.remove(o)
    return P.reshape(-1, 3).copy(), T.reshape(-1, 3).copy()


def person(i):
    right, left, top, wide, swing, extra = TODAY[i] if i in TODAY else KINDS[i]
    today = i in TODAY
    rng = np.random.default_rng(100 + i)
    ph, k = rng.uniform(0, 6.28, 5), rng.integers(5, 14, 5)

    def folds(P, q):
        z = P[:, 2:3]
        deep = np.interp(z, [0.05, 0.7, 1.0, 1.1, 1.5], [0.085, 0.055, 0.030, 0.022, 0.0])
        w = sum(np.sin(k[j] * q[None] + ph[j] + (1.6 - z) * (j - 2) * 0.9) * (0.9 - 0.12 * j) for j in range(5)) / 2.2
        return 1 + deep * (np.abs(w) * 1.5 - 0.6)

    z = np.linspace(0.02, 1.50, 60)
    w = np.interp(z, [0.02, 0.5, 0.93, 1.06, 1.30, 1.42, 1.50], [0.235, 0.215, 0.190, 0.158, 0.186, 0.172, 0.075]) * wide
    d = np.interp(z, [0.02, 0.5, 0.93, 1.06, 1.30, 1.42, 1.50], [0.205, 0.180, 0.152, 0.128, 0.132, 0.100, 0.070]) * wide
    robe = [tube([(0, 0.012 * math.sin(3 * a), a) for a in z], list(zip(w, d)), 120, folds)]
    second = []
    if today:  # a shirt that ends at the hips, two legs and shoes
        low = 0.46 if extra == "coat" else 0.84
        z = np.linspace(low, 1.50, 34 if low > 0.8 else 52)
        w = np.interp(z, [0.46, 0.84, 0.95, 1.08, 1.30, 1.42, 1.50], [0.232 if low < 0.8 else 0.176, 0.190 if low < 0.8 else 0.176, 0.178, 0.162, 0.190, 0.174, 0.070]) * wide
        d = np.interp(z, [0.46, 0.84, 0.95, 1.08, 1.30, 1.42, 1.50], [0.188 if low < 0.8 else 0.132, 0.146 if low < 0.8 else 0.132, 0.136, 0.124, 0.132, 0.102, 0.066]) * wide
        soft = lambda P, q: 1 + np.interp(P[:, 2:3], [0.84, 1.05, 1.5], [0.05, 0.035, 0.0]) * sum(np.sin(k[j] * q[None] + ph[j] + 7 * P[:, 2:3] * (j - 1)) for j in range(3)) / 2
        robe = [tube([(0, 0.004, a) for a in z], list(zip(w, d)), 90, soft)]
        for s in (1, -1):
            y = np.linspace(0.07, 0.93, 30)
            wrinkle = lambda P, q: 1 + 0.05 * np.sin(3 * q[None] + 34 * P[:, 2:3] + ph[1]) * np.interp(P[:, 2:3], [0.07, 0.2, 0.42, 0.52, 0.62, 0.9], [1, 0.7, 0.4, 0.9, 0.4, 0.2])
            second.append(tube([(s * wide * np.interp(a, [0, 0.9], [0.106, 0.084]), 0.010 - 0.012 * math.sin(a * 3.4), a) for a in y], [(np.interp(a, [0, 0.45, 0.93], [0.064, 0.070, 0.090]) * wide, np.interp(a, [0, 0.45, 0.93], [0.068, 0.074, 0.104]) * wide) for a in y], 30, wrinkle))
            for at_, r in (((s * 0.110 * wide, -0.060, 0.040), (0.050, 0.118, 0.040)), ((s * 0.108 * wide, 0.020, 0.052), (0.046, 0.062, 0.052))):
                second.append(ball(at_, r))
    if extra != "cloak" and not today:  # a belt
        robe.append(tube([(0, 0, 1.03), (0, 0, 1.045), (0, 0, 1.075), (0, 0, 1.09)], [(0.150 * wide, 0.120 * wide), (0.172 * wide, 0.142 * wide), (0.172 * wide, 0.142 * wide), (0.150 * wide, 0.120 * wide)], 48))
    skin, bones = [], []
    for s, arm in ((1, right), (-1, left)):
        a = np.array(SHOULDER) * (s * wide, 1, 1)
        e, h = a + np.array(arm[0]) * (s, 1, 1), a + np.array(arm[1]) * (s, 1, 1)
        bones.append((a, e, h))
        wrist = e + (h - e) * 0.80
        ruff = lambda P, q: 1 + 0.07 * np.sin(5 * q[None] + 26 * np.linspace(0, 1, len(P))[:, None])
        b = (0.058, 0.050, 0.040) if today and extra != "coat" else (0.062, 0.056, 0.050) if today else (0.066, 0.060, 0.074)  # sleeve: shoulder, elbow, wrist
        robe.append(ball(a, (0.070, 0.070, 0.066)))
        robe.append(tube([a + (e - a) * t for t in np.linspace(-0.1, 1.05, 14)], np.linspace(b[0], b[1], 14), 24, ruff))
        robe.append(ball(e, (b[1] + 0.002,) * 3))
        robe.append(tube([e + (wrist - e) * t for t in np.linspace(-0.05, 1, 12)], np.linspace(b[1], b[2], 12), 24, ruff))
        skin.append(tube([e + (h - e) * t for t in (0.45, 0.7, 0.92)], [0.036, 0.031, 0.027], 16))
        along = (h - e) / np.linalg.norm(h - e)
        skin.append(tube([h - along * 0.035, h, h + along * 0.045, h + along * 0.082], [(0.024, 0.022), (0.040, 0.026), (0.040, 0.026), (0.020, 0.018)], 16))
    # the head: skull, cheeks, jaw, nose, brow, ears
    tip = rng.uniform(-0.10, 0.12)
    f = 0.95 if top in ("long", "scarf") else 1.0
    face = [ball((0, 0.012, 1.690), (0.076 * f, 0.096, 0.094)), ball((0, -0.030, 1.632), (0.058 * f, 0.062, 0.066)), ball((0, -0.056, 1.594), (0.034 * f, 0.030, 0.026)), ball((0, -0.103, 1.652), (0.012, 0.018, 0.026), turn=0.35),
            ball((0, -0.074, 1.692), (0.050, 0.020, 0.014)), ball((0.027, -0.066, 1.645), (0.022, 0.022, 0.022)), ball((-0.027, -0.066, 1.645), (0.022, 0.022, 0.022)), ball((0, -0.084, 1.618), (0.022, 0.012, 0.012)),
            ball((0.078 * f, 0.010, 1.665), (0.010, 0.018, 0.030)), ball((-0.078 * f, 0.010, 1.665), (0.010, 0.018, 0.030)), tube([(0, 0.012, 1.44), (0, 0.010, 1.55), (0, 0.004, 1.62)], [0.062 * f, 0.050 * f, 0.050 * f], 20)]
    hair, cover = [], []
    tuft = lambda P, q: 1 + 0.035 * np.sin(17 * q[None] + 5 * P[:, 2:3] * 9) + 0.03 * np.sin(7 * q[None] + 40 * P[:, 2:3])
    if top in ("short", "beard", "long"):
        hair += [ball((0, 0.030, 1.712), (0.085, 0.093, 0.088)), ball((0, -0.030, 1.766), (0.062, 0.055, 0.026))]
        for s in (-1, 1):
            hair.append(ball((0.074 * s, 0.028, 1.688), (0.014, 0.030, 0.046)))
    if top == "beard":
        hair += [ball((0, -0.062, 1.586), (0.050, 0.044, 0.050)), ball((0.048, -0.030, 1.618), (0.020, 0.036, 0.046)), ball((-0.048, -0.030, 1.618), (0.020, 0.036, 0.046)), ball((0, -0.062, 1.545), (0.034, 0.030, 0.045))]
    if top == "long":
        hair.append(tube([(0, 0.050, 1.72), (0, 0.075, 1.62), (0, 0.090, 1.50), (0, 0.112, 1.36), (0, 0.120, 1.28)], [(0.080, 0.055), (0.096, 0.048), (0.102, 0.036), (0.080, 0.026), (0.036, 0.014)], 40, tuft))
    if top in ("hood", "scarf"):
        big = 1.0 if top == "hood" else 0.90
        cover += [ball((0, 0.034, 1.700), (0.112 * big, 0.110 * big, 0.122 * big)), ball((0, 0.044, 1.600), (0.118 * big, 0.092 * big, 0.092))]
        for s in (-1, 1):  # its edge stands forward around the face
            cover.append(tube([(0.028 * s, -0.050, 1.800), (0.074 * s * big, -0.072, 1.752), (0.092 * s * big, -0.074, 1.665), (0.082 * s * big, -0.070, 1.575), (0.040 * s, -0.082, 1.500)], [(0.020, 0.024)] * 5, 14))
        cover.append(tube([(0, 0.02, 1.575), (0, 0.012, 1.49), (0, 0.005, 1.40)], [(0.105, 0.088), (0.165 * wide, 0.112), (0.215 * wide, 0.128)], 64, lambda P, q: 1 + 0.05 * np.sin(9 * q[None] + 20 * P[:, 2:3])))
    grow = 1.36 if extra == "child" else 1.0
    turn = np.array(Matrix.Translation((0, 0, 1.49)) @ Matrix.Scale(grow, 4) @ Matrix.Translation((0, 0, -1.49)) @ Matrix.Translation((0, 0, 1.55)) @ Matrix.Rotation(rng.uniform(-0.25, 0.25), 4, "Z") @ Matrix.Rotation(tip, 4, "X") @ Matrix.Translation((0, 0, -1.55)))
    go = lambda solids: [(v @ turn[:3, :3].T + turn[:3, 3], g) for v, g in solids]
    face, hair, cover = go(face), go(hair), go(cover[:-1]) + cover[-1:]
    if extra == "sash":  # a cloth from the left shoulder across the chest and round the back
        q = np.linspace(0, 2 * np.pi, 60)
        P = np.stack([0.198 * wide * np.cos(q) * np.where(np.cos(q) > 0, 0.95, 1.0), 0.150 * wide * np.sin(q), 1.26 - 0.20 * np.cos(q)], 1)
        second.append(tube(P, [(0.030 + 0.010 * math.sin(7 * a), 0.060 + 0.012 * math.sin(4 * a)) for a in q], 18, lambda P, t: 1 + 0.16 * np.sin(4 * t[None] + np.linspace(0, 9, len(P))[:, None])))
    if extra == "cloak":
        def drop(P, q):
            open_ = np.exp(-(((q[None] + np.pi / 2 + np.pi) % (2 * np.pi) - np.pi) / 0.42) ** 2)
            return (1 + np.interp(P[:, 2:3], [0.2, 1.3, 1.5], [0.075, 0.03, 0.0]) * np.sin(11 * q[None] + ph[0] + 2.0 * P[:, 2:3])) * (1 - 0.34 * open_ * (P[:, 2:3] < 1.40))
        z2 = np.linspace(0.30, 1.50, 44)
        second.append(tube([(0, 0.022, a) for a in z2], list(zip(np.interp(z2, [0.3, 1.0, 1.36, 1.44, 1.50], [0.285, 0.252, 0.238, 0.190, 0.085]) * wide, np.interp(z2, [0.3, 1.0, 1.36, 1.44, 1.50], [0.235, 0.190, 0.148, 0.115, 0.080]) * wide)), 120, drop))
    P, T, part, n = [], [], [], 0
    for which, solids, voxel, soft in ((0, robe, 0.017, 1), (1, skin, 0.011, 1), (1, face, 0.0085, 1), (2, hair, 0.010, 1), (3, cover, 0.014, 1), (3, second, 0.016, 1)):
        if solids:
            p, t = melt(f"part{which}", solids, voxel, soft)
            P.append(p); T.append(t + n); part.append(np.full(len(p), which)); n += len(p)
    P, T, part = np.vstack(P), np.vstack(T), np.concatenate(part)
    return P, T, part, bones, swing, top


def near(P, a, b):
    t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * (b - a)), axis=1)


def moved(P, part, bones, turn, lean, twist):
    """The same person a moment later: arms turned at the shoulder, body leaned and twisted from the hips."""
    Q = P.copy()
    for s, (a, e, h) in zip((1, -1), bones):
        d = np.minimum(near(P, a, e), near(P, e, h))
        w = np.clip((0.115 - d) / 0.035, 0, 1) * np.clip(((P - a) @ ((h - a) / np.linalg.norm(h - a)) + 0.03) / 0.12, 0, 1) * ((part != 3) | (d < 0.075))
        R = np.array(Matrix.Rotation(turn * s, 3, "Y") @ Matrix.Rotation(turn * 0.7, 3, "X"))
        Q += w[:, None] * ((P - a) @ R.T + a - P)
    k = np.clip((Q[:, 2] - 0.75) / 0.75, 0, 1) ** 1.3
    c, s = np.cos(twist * k), np.sin(twist * k)
    Q = np.stack([Q[:, 0] * c - Q[:, 1] * s, Q[:, 0] * s + Q[:, 1] * c, Q[:, 2]], 1)
    Q[:, 0] += lean[0] * k; Q[:, 1] += lean[1] * k
    return Q


def dress(hair_=None, cloth_=None, over_=None, clean=False):
    """Wool and linen in faded earth colours, skin of every shade, hair from black to grey: each copy has its own."""
    m, n = E.new("watcher")
    rnd = n.n("ObjectInfo").outputs["Random"]
    again = lambda k: n.m("FRACT", n.m("MULTIPLY", rnd, k))
    pos, o = n.n("NewGeometry").outputs["Position"], n.n("TexCoord").outputs["Object"]
    part = n.n("Attribute", attribute_name="part").outputs[2]
    weave, f = n.noise(n.v("MULTIPLY", o, (90, 90, 14)), 1.0, 5.0, 0.6), n.noise(o, 7.0, 7.0, 0.62)
    dye = [(0.0, "#8d7a60"), (0.12, "#5a4636"), (0.24, "#a99a80"), (0.36, "#6d3b2c"), (0.48, "#4a4f55"), (0.60, "#b9ab90"), (0.70, "#7b6a3f"), (0.80, "#39322d"), (0.90, "#93705a"), (1.0, "#565a48")]
    cloth, over = n.ramp(again(7.31), dye), n.ramp(again(23.7), dye)
    skin = n.ramp(again(13.9), [(0.0, "#3b2418"), (0.3, "#6b4430"), (0.6, "#9a6a4c"), (1.0, "#c49474")])
    hair = n.ramp(again(41.3), [(0.0, "#0f0b09"), (0.45, "#1d1410"), (0.7, "#3a2616"), (0.85, "#5a4630"), (1.0, "#8a857c")])
    several = lambda x, by: n.ramp(again(by), [(i / max(1, len(x) - 1), c) for i, c in enumerate(x)])  # a list: each copy gets one of these colours
    hair, cloth, over = (several(x, by) if isinstance(x, (list, tuple)) else B_(x) if x else y for x, y, by in ((hair_, hair, 41.3), (cloth_, cloth, 7.31), (over_, over, 23.7)))
    is_ = lambda k: n.m("COMPARE", part, k, 0.4)
    c = n.mix(is_(3.0), cloth, over)
    c = n.times(c, n.m("ADD", 0.55, n.m("ADD", n.m("MULTIPLY", f, 0.55), n.m("MULTIPLY", weave, 0.35))))
    c = n.mix(n.m("MULTIPLY", n.step(0.55, 0.05, n.n("SeparateXYZ", [o]).outputs[2]), 0.0 if clean else 0.45), c, B_("#a07a56"))  # dust at the hem
    c = n.mix(is_(1.0), c, n.times(skin, n.m("ADD", 0.8, n.m("MULTIPLY", f, 0.4))))
    c = n.mix(is_(2.0), c, hair)
    c = n.times(c, n.m("ADD", 0.30, n.m("MULTIPLY", n.n("AmbientOcclusion", {"Distance": 0.12}, samples=4).outputs[1], 0.70)))
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    n.put(p.inputs["Roughness"], n.m("SUBTRACT", 0.94, n.m("MULTIPLY", is_(1.0), 0.39)))
    p.inputs["Specular IOR Level"].default_value = 0.25
    n.put(p.inputs["Sheen Weight"], n.m("MULTIPLY", n.m("GREATER_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", part, 1.5)), 1.0), 0.25))
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.6, "Distance": 0.006, "Height": n.m("ADD", n.m("MULTIPLY", weave, 0.6), n.m("MULTIPLY", f, 1.6))}))
    S.finish(n, p)
    return m


def B_(c):
    return S.B.srgb(c)


def strands(V, T, part, top, seed=1, n=9000, k=9):
    """Real hairs for a head that comes close to the lens: they grow from the hair's own surface and are combed from the crown down. Gives strands, points along each, xyz."""
    rng = np.random.default_rng(seed)
    F = np.vstack([T[:, [0, 1, 2]], T[:, [0, 2, 3]]]) if T.shape[1] == 4 else T
    F = F[(part[F] == 2).all(1)]
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    N = np.cross(b - a, c - a); area = np.linalg.norm(N, axis=1); N /= area[:, None] + 1e-12
    i = rng.choice(len(F), n, p=area / area.sum()); u, v = rng.random((2, n)); u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
    P, N = a[i] + (b - a)[i] * u[:, None] + (c - a)[i] * v[:, None], N[i]
    head = V[part == 2]; crown = head[head[:, 2].argmax()]; mid = np.array([crown[0], crown[1], crown[2] - 0.10])
    N *= np.sign((N * (P - mid * [1, 1, 0] - np.outer(np.clip(P[:, 2], 0, mid[2]), [0, 0, 1]))).sum(1))[:, None]  # outward
    long_ = top == "long"
    comb = P - (crown + [0, 0.02, 0.02]); comb -= N * (comb * N).sum(1)[:, None]; comb /= np.linalg.norm(comb, axis=1)[:, None] + 1e-9
    low = np.clip((crown[2] - P[:, 2]) / 0.16, 0, 1)[:, None]
    comb = comb * (1 - low * 0.8) + np.array([0, 0, -1.0]) * low * (1.0 if long_ else 0.7) + rng.normal(0, 0.10 if long_ else 0.22, (n, 3))
    lock = np.floor((P - crown) * 55); lock = (np.sin(lock @ [12.9898, 78.233, 37.719]) * 43758.5453) % 1  # hairs of one lock go the same way
    side = np.cross(N, comb); comb += side * ((lock - 0.5) * 0.7)[:, None]; comb /= np.linalg.norm(comb, axis=1)[:, None]
    l = (rng.uniform(0.10, 0.20, n) if long_ else rng.uniform(0.016, 0.040, n)) * (0.75 + 0.5 * lock)
    if top == "beard":
        l *= np.where(P[:, 1] < mid[1] - 0.05, 1.3, 1.0)
    t = np.linspace(0, 1, k)[None, :, None]
    lift = N * (0.006 if long_ else 0.010)
    Q = P[:, None] - N[:, None] * 0.004 + comb[:, None] * l[:, None, None] * t + lift[:, None] * np.sin(np.pi * np.clip(t * 0.75, 0, 1))
    Q += side[:, None] * (np.sin(t[..., 0] * (6.0 if long_ else 2.0) + 6.28 * lock[:, None]) * t[..., 0] * (0.007 if long_ else 0.003))[..., None]
    Q[..., 2] -= (t[..., 0] ** 2) * l[:, None] * (0.10 if long_ else 0.25)
    return Q


def seats(M, more=1.5):
    """The places the app gives, and others between them on the same rows. M: matrices in Blender's axes."""
    rng = np.random.default_rng(5)
    at = M[:, :3, 3]
    c = np.array([(at[:, 0].min() + at[:, 0].max()) / 2, (at[:, 1].min() + at[:, 1].max()) / 2])
    r, a, z = np.hypot(*(at[:, :2] - c).T), np.arctan2(at[:, 1] - c[1], at[:, 0] - c[0]), at[:, 2]
    row = np.round((z - z.min()) / 0.62).astype(int)
    out = []
    for k in range(row.max() + 1):
        q = row == k
        R, h = r[q].mean(), z[q].mean()
        taken = []
        for t in np.concatenate([a[q], rng.uniform(-np.pi, np.pi, int(q.sum() * more))]):
            if all(abs((t - u + np.pi) % (2 * np.pi) - np.pi) * R > 0.50 for u in taken):
                taken.append(t)
        for t in taken:
            s = rng.normal(1.0, 0.045)
            back = R + rng.normal(0, 0.10)
            out.append(np.array(Matrix.Translation((c[0] + math.cos(t) * back, c[1] + math.sin(t) * back, h)) @ Matrix.Rotation(t - math.pi / 2 + rng.normal(0, 0.16), 4, "Z") @ Matrix.Rotation(rng.normal(0, 0.03), 4, "X") @ Matrix.Diagonal((s, s, s, 1))))
    return np.array(out)


def build(M, frames, fps=24):
    at = seats(M)
    rng = np.random.default_rng(9)
    which = rng.integers(0, len(KINDS), len(at))
    mat, points = dress(), 0
    for i in range(len(KINDS)):
        P, T, part, bones, swing, top = person(i)
        points += len(P)
        o = E.mesh(f"watcher{i}", P, T)
        q = o.data.attributes.new("part", "FLOAT", "POINT"); q.data.foreach_set("value", part.astype(np.float32))
        o.data.materials.append(mat)
        o.shape_key_add(name="Basis")
        pace, ph = rng.uniform(1.1, 2.0) if swing > 0.2 else rng.uniform(0.25, 0.5), rng.uniform(0, 6.28, 2)
        sway = 0.035 if swing > 0.2 else 0.014
        for name, Q, w, p in (("arms", moved(P, part, bones, swing, (0, 0), 0), pace, ph[0]), ("body", moved(P, part, bones, 0, (sway * rng.choice([-1, 1]), -sway * 0.8), 0.10), pace * 0.5, ph[1])):
            k = o.shape_key_add(name=name); k.data.foreach_set("co", Q.astype(np.float32).ravel()); k.slider_min, k.slider_max = -1, 1
            for f in range(0, frames + 4, 4):
                k.value = 0.5 * math.sin(6.283 * w * f / fps + p) + 0.22 * math.sin(6.283 * w * 0.37 * f / fps + 2 * p)
                k.keyframe_insert("value", frame=f)
        if (which == i).any():
            E.many(f"many watcher{i}", o, at[which == i])
    S.B.log("watchers", len(at), "people from", len(KINDS), "bodies of", points // len(KINDS), "points")
