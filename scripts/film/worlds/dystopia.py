"""Dystopia as a film set: a dead city, the Maestro and the people who fight him. Called by shoot.py after the ground is built.

From data/domains.json: a ruined future after a nuclear war, a desert round the city, a trophy room, the Maestro (an older, crueller Hulk), Ruby Summers, a stranger she takes for Odin, the Destroyer armour, a dream.
How any of it looks is our own design: no published picture, costume or emblem is copied. The armour itself is never shown.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import extras as E
import people
import ruins
import stage as S
import worlds.shield as W
from stage import B, C, CI, RAW

LEVEL = ruins.LEVEL


# ---------------------------------------------------------------- concrete

def concrete(name="concrete", scale=1.0, streaks=True, clean=False):
    """Old concrete: pale plaster gone in patches, dark lines where rain ran down, black above burnt windows, fresh grey where it broke.
    `tone` on the mesh: broken edge (-1 is steel), shade, soot."""
    m, n = E.new(name)
    t = n.n("SeparateXYZ", [n.n("Attribute", attribute_name="tone").outputs["Vector"]]).outputs
    at, rnd = n.n("TexCoord").outputs["Object"], n.n("ObjectInfo").outputs["Random"]
    pos = n.n("NewGeometry").outputs["Position"]
    w = n.times(n.v("ADD", at, n.times((60.0, 13.0, 0.0), rnd)), scale)
    big, mid, fine, dot = n.noise(w, 0.13, 6.0, 0.6), n.noise(w, 0.7, 9.0, 0.66), n.noise(w, 4.6, 9.0, 0.68), n.noise(w, 34.0, 5.0, 0.7)
    k = n.m("ADD", n.m("MULTIPLY", mid, 0.42), n.m("ADD", n.m("MULTIPLY", big, 0.34), n.m("MULTIPLY", t[1], 0.24)))
    c = n.ramp(k, [(0.30, "#46423d"), (0.44, "#706a61"), (0.56, "#8e877c"), (0.70, "#aba395"), (0.84, "#c2b8a6")])
    c = n.mix(n.step(0.45, 0.80, rnd), c, n.v("MULTIPLY", c, (1.05, 0.97, 0.86)))
    bare = n.step(0.555, 0.60, n.noise(n.v("ADD", w, (7.0, 3.0, 5.0)), 0.55, 9.0, 0.62))  # plaster gone: brick and dark mortar behind it
    brick = n.n("TexBrick", {"Vector": n.n("CombineXYZ", [n.m("ADD", n.n("SeparateXYZ", [w]).outputs[0], n.n("SeparateXYZ", [w]).outputs[1]), n.n("SeparateXYZ", [w]).outputs[2], 0.0]), "Color1": (0.20, 0.105, 0.065, 1), "Color2": (0.30, 0.18, 0.115, 1), "Mortar": (0.16, 0.14, 0.12, 1), "Scale": 1.0, "Mortar Size": 0.012, "Brick Width": 0.24, "Row Height": 0.075})
    up = n.m("ABSOLUTE", n.n("SeparateXYZ", [n.n("NewGeometry").outputs["True Normal"]]).outputs[2])
    c = n.mix(n.m("MULTIPLY", n.m("MULTIPLY", bare, 0.75), n.step(0.4, 0.1, up)), c, n.v("MULTIPLY", brick.outputs[0], n.ramp(fine, [(0.3, (0.6, 0.6, 0.6)), (0.7, (1.5, 1.5, 1.5))])))
    c = n.times(c, n.m("ADD", 0.50, n.m("ADD", n.m("MULTIPLY", fine, 0.62), n.m("MULTIPLY", dot, 0.40))))
    if streaks:
        run = n.noise(n.v("MULTIPLY", w, (1.5, 1.5, 0.07)), 1.0, 8.0, 0.68)
        c = n.mix(n.m("MULTIPLY", n.step(0.50, 0.68, run), n.m("MULTIPLY", 0.62, n.step(0.5, 0.1, up))), c, n.times(c, 0.30))
    c = n.mix(n.m("MULTIPLY", t[2], n.step(0.25, 0.60, n.m("ADD", n.m("MULTIPLY", mid, 0.7), n.m("MULTIPLY", t[2], 0.35)))), c, (0.012, 0.010, 0.009))
    raw = n.ramp(n.m("ADD", n.m("MULTIPLY", fine, 0.55), n.m("MULTIPLY", dot, 0.45)), [(0.35, "#5f5a52"), (0.50, "#8a837a"), (0.66, "#aba497")])
    c = n.mix(n.m("MULTIPLY", n.step(0.2, 0.8, t[0]), 0.8), c, raw)
    top = n.n("SeparateXYZ", [n.n("NewGeometry").outputs["Normal"]]).outputs[2]
    c = n.mix(n.m("MULTIPLY", n.step(0.35, 0.95, n.m("ADD", top, n.m("MULTIPLY", n.m("SUBTRACT", mid, 0.5), 1.2))), 0.62), c, n.ramp(fine, [(0.35, "#6b6052"), (0.65, "#8f8270")]))
    c = n.mix(n.step(-0.3, -0.7, t[0]), c, n.ramp(fine, [(0.35, "#2a1710"), (0.65, "#6a3a22")]))
    p = n.n("BsdfPrincipled")
    p.inputs["Roughness"].default_value = 0.92
    p.inputs["Specular IOR Level"].default_value = 0.25
    if clean:  # a city nothing ever happened to: pale stone, and glass in every window
        glass = n.step(-1.3, -1.7, t[0])
        c = n.mix(0.80, c, n.ramp(k, [(0.30, "#b9a78c"), (0.60, "#d8c9ae"), (0.85, "#eadfc8")]))
        c = n.mix(glass, c, n.ramp(rnd, [(0.0, "#10181c"), (1.0, "#1d2a2e")]))
        n.put(p.inputs["Roughness"], n.m("SUBTRACT", 0.80, n.m("MULTIPLY", glass, 0.72)))
        n.put(p.inputs["Specular IOR Level"], n.m("ADD", 0.25, n.m("MULTIPLY", glass, 0.6)))
    n.put(p.inputs["Base Color"], c)
    h = n.m("ADD", n.m("MULTIPLY", mid, 1.2), n.m("ADD", n.m("MULTIPLY", fine, 0.55), n.m("ADD", n.m("MULTIPLY", dot, 0.08), n.m("MULTIPLY", bare, -0.35))))
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.75, "Distance": 0.07 / scale, "Height": h}))
    S.finish(n, p)
    return m


def tone(o, T):
    a = o.data.attributes.new("tone", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", np.asarray(T, np.float32).ravel())


def thing(name, z, key, mat):
    P = z[f"P{key}"]
    o = E.mesh(name, np.stack([P[:, 0], -P[:, 2], P[:, 1]], -1), z[f"F{key}"][:, ::-1], smooth=False)
    o.data.shade_flat()
    tone(o, z[f"T{key}"] if f"T{key}" in z else np.tile([0.7, 0.5, 0.0], (len(P), 1)))
    o.data.materials.append(mat)
    return o


def stand(x, z, a, y=LEVEL, mirror=False, k=1.0):
    return np.array(Matrix.Translation((x, -z, y)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((-k if mirror else k, k, k, 1)))


def the_city(whole=False, skip=lambda x, z: False):
    z = np.load(RAW / "ruins.npz")
    mat = concrete(clean=whole)
    at = {}
    for k, x, q, a, mirror in ruins.city():
        if not skip(x, q):
            at.setdefault(k, []).append(stand(x, q, a, LEVEL - 0.15, mirror))
    for k, M in at.items():
        E.many(f"many ruin{k}", thing(f"ruin{k}", z, f"_whole{k % 3}" if whole else str(k), mat), M)
    return z, mat


def rubble(z, mat, data, near=60000, big=12000, plates=1100, reach=(95, 330)):
    """Broken concrete where the ground is heaped, small pieces near the lens and only large ones far away."""
    rng = np.random.default_rng(21)
    M = data[:, :16].reshape(-1, 4, 4).transpose(0, 2, 1)
    eye = M[:, :3, 3].mean(0); fwd = -M[:, :3, 2].mean(0); yaw = math.atan2(fwd[0], fwd[2])
    deep = heap_at()

    def spots(n, far, lo, hi, power, least):
        r = far * rng.random(n * 6) ** 0.62 + 0.8
        a = yaw + rng.uniform(-0.95, 0.95, n * 6)
        x, q = eye[0] + r * np.sin(a), eye[2] + r * np.cos(a)
        k = deep(x, q)
        ok = rng.random(len(x)) < np.clip(k / 0.9, 0, 1) ** 1.3 + least
        x, q, r = x[ok][:n], q[ok][:n], r[ok][:n]
        s = lo * (hi / lo) ** (rng.random(len(x)) ** power)
        return x, q, s
    for what, (n, far, lo, hi, power, least), keys in (("chunk", (near, reach[0], 0.025, 0.55, 2.7, 0.20), range(6)), ("chunk", (big, reach[1], 0.35, 2.0, 1.8, 0.01), range(6)), ("plate", (plates, reach[1] * 0.6, 0.35, 1.1, 1.0, 0.012), range(5))):
        x, q, s = spots(n, far, lo, hi, power, least)
        kind = rng.integers(0, len(keys), len(x))
        for k in keys:
            i = np.flatnonzero(kind == k)
            if not len(i):
                continue
            o = thing(f"{what}{k}{far}", z, f"_{what}{k}", mat)
            tilt = 0.4 if what == "plate" else 0.55
            Q = [np.array(Matrix.Translation((x[j], -q[j], W.GROUND(x[j], q[j]) + s[j] * (-0.06 if what == "chunk" else 0.10))) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(rng.normal(0, tilt), 4, "X") @ Matrix.Rotation(rng.normal(0, tilt), 4, "Y") @ Matrix.Scale(s[j], 4)) for j in i]
            E.many(f"many {what}{k}{far}", o, Q)


def lamps():
    """Street lamps along the avenue, bent and leaning since the blast."""
    rng = np.random.default_rng(17)
    P, F, n = [], [], 0
    for i in range(-16, 14):
        for side in (-1, 1):
            if rng.random() < 0.42:
                continue
            x, z = side * (10.4 + rng.uniform(-0.3, 0.3)), i * 17.0 + rng.uniform(-3, 3) + 4 * side
            high, lean = rng.choice([7.4, 7.4, 7.0, 3.4]), rng.normal(0, 0.16, 2)
            t = np.linspace(0, 1, 26)
            bend = rng.uniform(0.0, 1.0) ** 2 * 2.6
            C_ = np.stack([x + lean[0] * high * t + (-side) * bend * np.clip(t - 0.5, 0, 1) ** 2 * 4, high * t - bend * 0.5 * np.clip(t - 0.5, 0, 1) ** 2 * 4, z + lean[1] * high * t], -1)
            if high > 5:  # the arm over the street
                a = np.linspace(0.08, 1, 8)[:, None]
                C_ = np.vstack([C_, C_[-1] + a * [-side * 1.7, 0.22 - bend * 0.5, 0]])
            rad = np.r_[np.linspace(0.095, 0.052, 26), np.full(max(0, len(C_) - 26), 0.034)]
            C_[:, 1] += W.GROUND(x, z) - 0.1
            d = np.gradient(C_, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
            u = np.cross(d, [0.1, 0.2, 1.0]); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(d, u)
            q = np.linspace(0, 2 * np.pi, 10, endpoint=False)
            P.append((C_[:, None] + rad[:, None, None] * (np.cos(q)[None, :, None] * u[:, None] + np.sin(q)[None, :, None] * v[:, None])).reshape(-1, 3))
            F.append(grid(len(C_), 10, True) + n); n += len(P[-1])
            if high > 5 and rng.random() < 0.7:  # the lamp itself
                e = C_[-1]; B_ = ruins.Parts(); ruins.box(B_, e - [0.34, 0.07, 0.12], e + [0.34, 0.06, 0.12], (0, 0, 0))
                b, f, _ = B_.done(); P.append(b); F.append(f + n); n += len(b)
    P = np.vstack(P)
    o = E.mesh("lamps", np.stack([P[:, 0], -P[:, 2], P[:, 1]], -1), np.vstack(F)); o.data.materials.append(E.iron())


def heap_at():
    """How deep the rubble lies, without scipy: read from the file ruins make."""
    A = np.load(RAW / "heap.npy"); n = len(A)
    return lambda x, z: A[np.clip((np.asarray(z) + n / 2).astype(int), 0, n - 1), np.clip((np.asarray(x) + n / 2).astype(int), 0, n - 1)]


# ---------------------------------------------------------------- one shot at a time

def build(shot, take, opt, data):
    n, fps = take["frames"], take["fps"]
    W.GROUND = W.ground_of(shot)
    globals()[shot](n, fps, data)
    B.log("Dystopia is up")


def ruin_city(n, fps, data):
    z, mat = the_city()
    lamps()
    rubble(z, mat, data, 4000, 14000, 1500, (160, 420))


def ruin_street(n, fps, data):
    z, mat = the_city()
    lamps()
    rubble(z, mat, data)


# ---------------------------------------------------------------- the Maestro

def elder(src, beard=0.30, seed=4):
    """Years on the Hulk's head: the hair gone white, and a long white beard rooted in the jaw. Our own idea of an old Hulk."""
    skin, rig = src["skin"], src["rig"]
    rng = np.random.default_rng(seed)
    white = lambda n: np.clip(np.array([0.50, 0.475, 0.43]) * rng.lognormal(-0.25, 0.42, (n, 1)) * (1 - 0.72 * (rng.random((n, 1)) < 0.16)), 0.01, 0.8)
    a_, b_ = (np.array(rig.data.bones[k].head_local) for k in ("eyeL", "eyeR"))
    eyes, gap = (a_ + b_) / 2, np.linalg.norm(a_ - b_)
    for h in src["hair"]:
        if "brow" not in h.name:  # the hairline has gone far back, and what is left on top is thin
            at = np.empty(len(h.data.points) * 3, np.float32); h.data.attributes["position"].data.foreach_get("vector", at)
            first = np.empty(len(h.data.curves), np.int32); h.data.curves.foreach_get("first_point_index", first)
            q = (at.reshape(-1, 3)[first] - eyes) / gap
            line = 1.75 - 1.15 * np.clip(np.abs(q[:, 0]) / 1.05, 0, 1) ** 2.2  # how far behind the eyes the hair begins
            keep = np.clip((q[:, 1] - line) / 0.9, 0, 1) ** 1.5 * np.where(q[:, 2] > 1.3, 0.35, 1.0)
            h.data.remove_curves(indices=np.flatnonzero(rng.random(len(q)) > keep).tolist())
        a = h.data.attributes["tone"]; n = len(a.data)
        a.data.foreach_set("color", np.column_stack([white(n) * (0.7 if "brow" in h.name else 1), np.ones(n)]).astype(np.float32).ravel())
    me = skin.data
    P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
    N = np.empty(len(P) * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3)
    me.calc_loop_triangles()
    F = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", F); F = F.reshape(-1, 3)
    a, b = (np.array(rig.data.bones[k].head_local) for k in ("eyeL", "eyeR"))
    mid, d = (a + b) / 2, np.linalg.norm(a - b)
    q = (P - mid) / d
    x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
    st = lambda lo, hi, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))
    w = st(-0.72 + 0.62 * st(0.55, 1.15, x) + 0.05, -0.85 + 0.62 * st(0.55, 1.15, x), z) * st(-2.9, -2.35, z) * st(1.45, 1.05, y) * (N[:, 2] > -0.95)
    lip = ((q[:, 0] / 0.50) ** 2 + ((z + 1.20) / 0.17) ** 2 < 1) & (y < 0.4)
    w = np.where(lip, 0, w)
    side_ = st(0.55, 0.95, x) * st(0.55, 1.25, y) * st(-1.0, -0.2, z) * st(1.75, 1.0, z) * (y < 3.6)
    out = []
    for n, long_, thick, where in ((9000, 0.34, 0.00009, side_), (15000, beard, 0.000105, w), (2600, beard * 0.42, 0.0001, w * (np.abs(z + 0.93) < 0.17) * (x < 0.62) * 3)):
        f = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1) * where[F].mean(1)
        t = rng.choice(len(F), n, p=f / f.sum()); u = rng.dirichlet((1, 1, 1), n)
        p, m = (P[F[t]] * u[..., None]).sum(1), (N[F[t]] * u[..., None]).sum(1)
        qq = (p - mid) / d
        chin = np.exp(-((qq[:, 0] / 0.55) ** 2)) * st(-1.1, -1.9, qq[:, 2])
        L = long_ * (1.0 if where is side_ else 0.35 + 0.65 * chin) * rng.uniform(0.7, 1.1, n)
        # locks: hairs near each other end together
        heads = rng.choice(n, 260, replace=False)
        from mathutils import kdtree
        kd = kdtree.KDTree(len(heads))
        for i, h in enumerate(heads):
            kd.insert(p[h], i)
        kd.balance()
        near = np.array([kd.find(r)[1] for r in p])
        K = 11; s = np.linspace(0, 1, K)
        side = np.sign(qq[:, 0])[:, None] * np.array([1.0, 0, 0])
        mane = where is side_
        tache = where is not w and not mane
        go = m * (0.45 if mane else 0.9) + np.array([0, 0.25 if mane else -0.15, -0.7]) + (side * 0.9 if tache else side * 0.10)
        go /= np.linalg.norm(go, axis=1, keepdims=True)
        fall = np.array([0, 0.05 if mane else -0.10, -1.0]) + (side * 0.0 if mane else side * 0.25 if tache else -side * 0.22 * chin[:, None])
        curve = p[:, None] + (go[:, None] * (s - 0.75 * s**2)[None, :, None] + fall[:, None] * (s**2 * 0.85)[None, :, None]) * L[:, None, None]
        own = curve[heads][near] - p[heads][near][:, None] + p[:, None]
        tip = curve[heads][near]
        g = (0.62 * s**1.4)[None, :, None]
        curve = own * (1 - g) + tip * g
        ph, am = rng.uniform(0, 6.28, (len(heads), 2)), rng.uniform(0.006, 0.016, len(heads))
        wave = am[near][:, None] * s[None] * np.sin(s[None] * 9 * (L[:, None] / 0.3) + ph[near][:, :1])
        wave2 = am[near][:, None] * s[None] * np.cos(s[None] * 8 * (L[:, None] / 0.3) + ph[near][:, 1:])
        curve[..., 0] += wave; curve[..., 1] += wave2
        curve += np.cumsum(rng.normal(0, 1, (n, K, 3)), 1) * s[None, :, None] * 0.0011 * (long_ / 0.3)
        out.append((curve, np.full(n, thick) * rng.uniform(0.7, 1.3, n), white(n)))
    for i, (c, r, t) in enumerate(out):
        o = people.curves(f"beard{i}", c, r, t)
        o.data.materials.append(src["hair"][0].data.materials[0])
        src["hair"].append(o)


OLD = "#5d6b42"


def only_head(m, low, chin, wide=0.30, throat=0.10):
    """Leaves out whatever a cloak covers, so no elbow ever comes through the cloth."""
    n = S.Net(m.node_tree, clear=False)
    at = n.n("SeparateXYZ", [n.n("Attribute", attribute_name="rest").outputs["Vector"]]).outputs
    here = n.m("MULTIPLY", n.m("GREATER_THAN", at[2], low), n.m("LESS_THAN", n.m("ABSOLUTE", at[0]), n.m("ADD", throat, n.m("MULTIPLY", n.m("GREATER_THAN", at[2], chin), wide - throat))))
    out = next(q for q in m.node_tree.nodes if q.bl_idname == "ShaderNodeOutputMaterial")
    was = out.inputs["Surface"].links[0].from_socket
    n.put(out.inputs["Surface"], n.n("MixShader", [here, n.n("BsdfTransparent"), was]))


def maestro(J, names, tint=OLD, kit=True, beard=0.30, cloaked=False):
    """The Hulk's build, older. J: frames, bones, 4x4 in the app's axes, already in place."""
    src = people.load("hulk")
    src["skin"].data.materials.clear(); src["skin"].data.materials.append(aged("hulk", tint))
    src["kit"].data.materials.clear(); src["kit"].data.materials.append(people.kit_material("hulk"))
    hm = people.hair_material(wet=0.0, rough=0.45)
    for h in src["hair"]:
        h.data.materials.append(hm)
    elder(src, beard)
    if cloaked:
        b = src["rig"].data.bones
        low, chin = b["neck"].head_local[2] - 0.03, b["head"].head_local[2] + 0.01
        only_head(src["skin"].data.materials[0], low, chin); only_head(src["kit"].data.materials[0], low, chin)
    obs = people.act(src, dict(model="hulk", bones=names), J, np.ones(len(J)))
    if not kit:
        obs[2].hide_render = True
    for o in [src["rig"], src["skin"], src["kit"], *src["hair"]]:
        o.hide_render = True
    return src, obs


def aged(model, tint):
    """Skin with lines cut deeper by the years."""
    m = people.skin_material(model, tint)
    for q in m.node_tree.nodes:
        if q.bl_idname == "ShaderNodeNormalMap":
            q.inputs["Strength"].default_value = 2.3
    return m


# ---------------------------------------------------------------- cloth

def wool(name, dark, light, dust=0.5):
    m, n = E.new(name)
    at = n.n("Attribute", attribute_name="rest").outputs["Vector"]
    a, b, f = n.noise(at, 2.2, 7.0, 0.6), n.noise(at, 11.0, 8.0, 0.66), n.noise(at, 90.0, 4.0, 0.7)
    c = n.ramp(n.m("ADD", n.m("MULTIPLY", a, 0.55), n.m("MULTIPLY", b, 0.45)), [(0.32, dark), (0.68, light)])
    low = n.n("SeparateXYZ", [at]).outputs[1]
    c = n.mix(n.m("MULTIPLY", n.step(0.62, 0.98, n.m("ADD", low, n.m("MULTIPLY", n.m("SUBTRACT", b, 0.5), 0.5))), dust), c, B.srgb("#8a7c68"))
    c = n.times(c, n.m("ADD", 0.55, n.m("MULTIPLY", f, 0.9)))
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    p.inputs["Roughness"].default_value = 0.95
    p.inputs["Specular IOR Level"].default_value = 0.15
    p.inputs["Sheen Weight"].default_value = 0.25
    weave = n.n("TexWave", {"Vector": at, "Scale": 60.0, "Distortion": 2.0}).outputs[0]
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.6, "Distance": 0.006, "Height": n.m("ADD", n.m("MULTIPLY", b, 1.0), n.m("ADD", n.m("MULTIPLY", f, 0.4), n.m("MULTIPLY", weave, 0.12)))}))
    S.finish(n, p)
    return m


def grid(rows, cols, ring):
    i = np.arange(rows * cols).reshape(rows, cols)
    if ring:
        return np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
    return np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)


def keep_rest(o, R):
    a = o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.asarray(R, np.float32).ravel())


def cloak(J, names, rest, k, mat, seed=1, head_big=1.0, slim=0.75, neckline=0.0):
    """A heavy hooded cloak hung on somebody who walks. It finds its shape from the bones: in each direction it lies on whatever stands out most.
    k: how big the wearer is, 1 for a person."""
    rng = np.random.default_rng(seed)
    n = len(J)
    X = lambda b: J[:, names.index(b), :3, 3]
    has = lambda *c: next(b for b in c if b in names)
    sl, sr = has("upperarmL", "armL", "shoulderL"), has("upperarmR", "armR", "shoulderR")
    fl, fr = has("foreL", "forearmL", "elbowL", "lowerarmL"), has("foreR", "forearmR", "elbowR", "lowerarmR")
    hl, hr = has("handL", "wristL"), has("handR", "wristR")
    neck, hips = X("neck"), X("hips")
    legs = [("thighL", "shinL"), ("shinL", "footL"), ("thighR", "shinR"), ("shinR", "footR")]
    pts, pad = [], []
    for a, b, w in [(sl, fl, 0.13), (fl, hl, 0.10), (sr, fr, 0.13), (fr, hr, 0.10), ("neck", "hips", 0.20)] + [(a, b, 0.13) for a, b in legs]:
        for t in np.linspace(0, 1, 6):
            pts.append(X(a) * (1 - t) + X(b) * t); pad.append(w * k)
    pts, pad = np.stack(pts, 1), np.array(pad)  # frames, points
    body = np.stack([hips[:, 0], pts[0, :, 1].mean() * np.ones(n), hips[:, 2]], -1)[:, None] * [1, 0, 1]
    pts = np.where([1, 0, 1], body + (pts - body) * np.where(pad > 0.125 * k, 1.0, 1.0)[:, None] * [slim, 1, slim], pts)  # arms held in, under the cloth
    foot = np.minimum(X("footL")[:, 1], X("footR")[:, 1]) - 0.08 * k
    rows, cols = 64, 260
    ang = np.linspace(0, 2 * np.pi, cols, endpoint=False)
    dirs = np.stack([np.sin(ang), np.zeros(cols), np.cos(ang)], -1)
    v = np.linspace(0, 1, rows)
    fold = sum(a * np.sin(ang * m + p) for m, a, p in ((7, 0.5, 1.0), (12, 0.6, 4.0), (19, 0.45, 2.2), (31, 0.22, 0.7)))
    top = neck[:, 1] + (0.03 + neckline) * k
    V = np.zeros((n, rows, cols, 3), np.float32)
    turn = np.unwrap(np.arctan2(*(J[:, names.index("hips"), :3, 2][:, [0, 2]].T)))
    for f in range(n):
        c_, s_ = np.cos(turn[f]), np.sin(turn[f])
        D = dirs @ np.array([[c_, 0, -s_], [0, 1, 0], [s_, 0, c_]])
        prev = np.full(cols, 0.085 * k)
        for i in range(rows):
            h = top[f] * (1 - v[i]) + (foot[f] + 0.05 * k) * v[i]
            mid = neck[f] * (1 - v[i]) + (hips[f] * [1, 0, 1] + [0, h, 0]) * v[i]
            near = np.abs(pts[f, :, 1] - h) < 0.10 * k
            reach = ((pts[f] - mid) @ D.T + pad[:, None] * 1.0) - np.maximum(0, np.abs(pts[f, :, 1] - h) - 0.05 * k)[:, None] * 1.6
            r = np.maximum(reach.max(0), 0.085 * k)
            r = np.minimum(np.maximum(r, prev - 0.004 * k), (0.066 + 1.9 * (v[i] * (top[f] - foot[f]) / k) ** 0.92) * k)
            for _ in range(5):
                r = np.maximum(r * 0.0 + (np.roll(r, 3) + r * 2 + np.roll(r, -3)) / 4, r * 0.985)
            prev = r
            amp = k * (0.003 + 0.058 * np.clip((v[i] - 0.16) / 0.84, 0, 1) ** 0.9)
            sway = 0.02 * k * v[i] ** 2 * np.sin(ang * 2 + f * 0.13)
            V[f, i] = mid * [1, 0, 1] + [0, h, 0] + D * (r + amp * (fold + 1.0) + sway)[:, None]
    ends = V[:, :1].copy()
    for _ in range(3):  # along the height
        V[:, 1:-1] = (V[:, :-2] + 2 * V[:, 1:-1] + V[:, 2:]) / 4
    V[:, :1] = ends
    ker = np.hanning(9)[1:-1]; ker /= ker.sum()
    V = np.stack([np.apply_along_axis(lambda a: np.convolve(np.pad(a, 3, mode="edge"), ker, "valid"), 0, V[..., i].reshape(n, -1)) for i in range(3)], -1).reshape(V.shape)
    V[:, -1, :, 1] += (0.05 * k * np.sin(ang * 23) * np.sin(ang * 9 + 1))[None]
    R = np.stack([np.repeat(ang[None] * 0.9, rows, 0), np.repeat(v[:, None], cols, 1), np.full((rows, cols), seed * 1.0)], -1)
    first = V[0].reshape(-1, 3)
    o = E.mesh(f"cloak{seed}", np.stack([first[:, 0], -first[:, 2], first[:, 1]], -1), grid(rows, cols, True))
    keep_rest(o, R.reshape(-1, 3)); o.data.materials.append(mat)
    s = o.modifiers.new("thick", "SOLIDIFY"); s.thickness = 0.012 * k; s.offset = 0
    o.modifiers.new("fine", "SUBSURF").render_levels = 1

    def go(f):
        p = V[min(f, n - 1)].reshape(-1, 3)
        o.data.vertices.foreach_set("co", np.stack([p[:, 0], -p[:, 2], p[:, 1]], -1).astype(np.float32).ravel()); o.data.update()
    E.EACH.append(go)
    # the hood stands round the head and turns with it
    hc = rest["head"][:3, 3].copy()
    q = k * head_big
    prof = [(0.085, 0.122, 0.150, 0.0), (0.105, 0.134, 0.163, 0.0), (0.090, 0.146, 0.176, 0.0), (0.040, 0.150, 0.180, 0.0), (-0.030, 0.150, 0.178, -0.005), (-0.100, 0.138, 0.160, -0.020), (-0.155, 0.118, 0.130, -0.050), (-0.190, 0.070, 0.075, -0.085), (-0.205, 0.015, 0.018, -0.115)]
    t = np.linspace(0, 1, len(prof)); T = np.linspace(0, 1, 40)
    pr = np.stack([np.interp(T, t, [a[i] for a in prof]) for i in range(4)], -1)
    for _ in range(4):
        pr[1:-1] = (pr[:-2] + 2 * pr[1:-1] + pr[2:]) / 4
    b = np.radians(np.linspace(-152, 152, 90))
    H = np.zeros((40, 90, 3))
    wr = lambda s_: 0.5 * np.sin(b * 5 + s_ * 6) + 0.5 * np.sin(b * 11 + 1 - s_ * 9)
    for i, (z, rx, ry, dy) in enumerate(pr):
        w = 1 + 0.035 * wr(T[i])
        low = np.clip((np.abs(np.degrees(b)) - 95) / 57, 0, 1)
        H[i] = np.stack([np.sin(b) * rx * w * (1 + 0.35 * low), 0.070 + dy + np.cos(b) * ry * w - 0.125 * low, np.full(90, z) - 0.03 * low * (z > 0)], -1)
    HP = H.reshape(-1, 3) * q + hc
    h = E.mesh(f"hood{seed}", np.stack([HP[:, 0], -HP[:, 2], HP[:, 1]], -1), grid(40, 90, False))
    keep_rest(h, np.stack([np.repeat(b[None], 40, 0), np.repeat(T[:, None] * 0.4, 90, 1), np.full((40, 90), seed + 0.5)], -1).reshape(-1, 3)); h.data.materials.append(mat)
    s = h.modifiers.new("thick", "SOLIDIFY"); s.thickness = 0.014 * k; s.offset = 0
    h.modifiers.new("fine", "SUBSURF").render_levels = 1
    h.rotation_mode = "QUATERNION"
    Dm = np.array([C @ m @ np.linalg.inv(rest["head"]) @ CI for m in J[:, names.index("head")]])
    for path, val in zip(("location", "rotation_quaternion", "scale"), people.parts(Dm)):
        people.keys(h, path, val)
    return o, h


def draped(kind, seed, mat):
    """Something from another life under a dust sheet. We never say what."""
    rng = np.random.default_rng(seed)
    prof = {"figure": [(0.0, 1.86), (0.09, 1.84), (0.13, 1.74), (0.14, 1.62), (0.20, 1.55), (0.31, 1.47), (0.36, 1.30), (0.38, 0.9), (0.42, 0.4), (0.50, 0.03)],
            "dome": [(0.0, 0.62), (0.12, 0.60), (0.22, 0.52), (0.28, 0.40), (0.33, 0.22), (0.46, 0.03)],
            "tall": [(0.0, 2.3), (0.035, 2.27), (0.06, 1.9), (0.10, 1.45), (0.36, 1.32), (0.38, 1.1), (0.40, 0.5), (0.52, 0.03)],
            "wide": [(0.0, 0.95), (0.35, 0.94), (0.52, 0.86), (0.57, 0.6), (0.62, 0.3), (0.70, 0.03)]}[kind]
    rows, cols = 90, 220
    p = np.array(prof); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, s[-1], rows)
    r, y = np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])
    a = np.linspace(0, 2 * np.pi, cols, endpoint=False)
    w = np.clip((t / s[-1] - 0.35) / 0.65, 0, 1)
    f = sum(q * np.sin(a[None] * m + rng.uniform(0, 6) + w[:, None] * rng.uniform(-1.5, 1.5)) for m, q in ((3, 0.3), (6, 0.5), (11, 0.55), (17, 0.35), (29, 0.18)))
    wide = 1.0 if kind != "figure" else 0.72
    R = r[:, None] * (1 + 0.05 * f) + 0.075 * w[:, None] ** 1.1 * (f + 0.8)
    P = np.stack([np.sin(a) * R, np.repeat(y[:, None], cols, 1), np.cos(a) * R * wide], -1)
    o = E.mesh(f"sheet{seed}", np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1).reshape(-1, 3), grid(rows, cols, True))
    keep_rest(o, np.stack([np.repeat(a[None], rows, 0), np.repeat(1 - y[:, None] / y.max(), cols, 1) * 0.6, np.full((rows, cols), seed * 1.3)], -1).reshape(-1, 3))
    o.data.materials.append(mat)
    return o


# ---------------------------------------------------------------- light one can see

def shafts(windows, sun, long_, strength, colour=(1.0, 0.80, 0.55), layers=5):
    """Sunlight through tall windows into dusty air. windows: x, y middle, z middle, width along z, height."""
    m, n = E.new("shaft")
    uv = n.n("SeparateXYZ", [n.n("Attribute", attribute_name="rest").outputs["Vector"]])
    pos = n.n("NewGeometry").outputs["Position"]
    time = n.n("Value")
    e = n.m("MULTIPLY", n.step(0.0, 0.22, uv.outputs[1]), n.step(1.0, 0.78, uv.outputs[1]))
    fade = n.m("MULTIPLY", n.step(-0.02, 0.05, uv.outputs[0]), n.m("SUBTRACT", 1.0, n.m("MULTIPLY", uv.outputs[0], 0.75)))
    dust = n.noise(n.v("ADD", n.times(pos, 0.45), n.n("CombineXYZ", [n.m("MULTIPLY", time, 0.05), n.m("MULTIPLY", time, 0.03), n.m("MULTIPLY", time, -0.02)])), 1.0, 5.0, 0.6)
    k = n.m("MULTIPLY", n.m("MULTIPLY", e, fade), n.m("ADD", 0.35, n.m("MULTIPLY", n.step(0.35, 0.7, dust), 1.0)))
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("AddShader", [n.n("Emission", [colour, n.m("MULTIPLY", k, strength)]), n.n("BsdfTransparent")]))
    L = -np.asarray(sun, float) * long_
    P, F, R = [], [], []
    for x, y, z, w, h in windows:
        for i in range(layers):
            c = np.array([x, y, z + w * ((i + 0.5) / layers - 0.5)])
            a, b = c - [0, h / 2, 0], c + [0, h / 2, 0]
            F.append([len(P) + q for q in (0, 1, 2, 3)]); P += [a, b, b + L, a + L]; R += [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]
    P = np.array(P)
    o = E.mesh("shafts", np.stack([P[:, 0], -P[:, 2], P[:, 1]], -1), np.array(F)); keep_rest(o, R); o.data.materials.append(m)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    E.EACH.append(lambda f: setattr(time.outputs[0], "default_value", f / 24))


def fire(x, y, z, power=60, size=0.12):
    """A small open fire: a few tongues of light and a lamp that never flashes, only breathes."""
    li = bpy.data.lights.new("fire", "POINT"); li.color, li.shadow_soft_size, li.energy = (1.0, 0.46, 0.16), 0.18, power
    o = bpy.data.objects.new("fire", li); o.location = (x, -z, y + 0.35); bpy.context.collection.objects.link(o)
    E.EACH.append(lambda f: setattr(li, "energy", power * (0.92 + 0.08 * math.sin(f * 0.55) + 0.05 * math.sin(f * 1.31 + 1))))


# ---------------------------------------------------------------- people of the city

def still(q, i, a, n, names_of=None):
    """Somebody from an old take, standing at the origin, moving back and forth through what was recorded so they never freeze."""
    w, J = W.plan.bones(q, i); names = w["bones"]
    J = W.at_home(J[a:], names)
    k = np.arange(n); m = len(J) - 1
    k = k % (2 * m); k = np.where(k > m, 2 * m - k, k)
    J = J[k].copy()
    J[:, :, 0, 3] -= J[0, 0, 0, 3]; J[:, :, 2, 3] -= J[0, 0, 2, 3]
    return J, names


def rebels(spots, n):
    """People of the resistance: plain working clothes, nobody in particular. spots: x, z, turn, size, which pose, skin."""
    T = [("doc_green_guide", 1, 200), ("sea_hulk_inland", 1, 0), ("two_steves_change", 0, 20), ("river_plant", 1, 0), ("two_steves_claim", 0, 150), ("skull_wall_choice", 1, 60)]
    kinds, at = [], []
    for x, z, a, k, i, tint in spots:
        J, names = still(*T[i % 6], n)
        kinds.append(("doc_green", J, tint, names, True)); at.append([W.put(x, z, a, k) @ np.diag([0.72, 1.0, 0.78, 1.0])])
    return W.crowd(kinds, at, n)


def walker(q, i, n, slow, x, z, a, k, start=0):
    """Somebody walking from a place, in a direction, with the ground under them."""
    w, J = W.plan.bones(q, i); names = w["bones"]
    J = W.cycle(W.at_home(J, names), n, slow, start)
    M = W.put(x, z, a, k, 0.0)
    J = M @ J
    y = np.array([W.GROUND(*p) for p in J[:, names.index("hips")][:, [0, 2], 3]])
    y = np.convolve(np.pad(y, 6, mode="edge"), np.ones(13) / 13, "valid")
    J[:, :, 1, 3] += y[:, None]
    return J, names


SUN = np.array([-0.8832733706659412, 0.410821567739176, 0.22595086225273067])


def ruler_hall(n, fps, data):
    """The trophy room: tall windows, sheets over whatever he has kept, and the Maestro walking through his own light."""
    z = np.load(RAW / "ruins.npz")
    mat = concrete("hall", 0.8)
    o = thing("hall", z, "_hall", mat); o.location = (0, 0, LEVEL + 3)
    y0 = LEVEL + 3
    shafts([(-13.2, y0 + 7.2, -q * 7.0 + 3.5, 2.6, 8.6) for q in range(-1, 7)], SUN, 31, 0.10)
    linen = wool("linen", "#6d675c", "#b4ab99", 0.7)
    plinth, _ = concrete("plinth", 1.4, False), None
    rng = np.random.default_rng(3)
    kinds = ["figure", "dome", "figure", "tall", "wide", "figure", "dome", "tall"]
    for i in range(12):
        side = -1 if i % 2 else 1
        x, q = side * 5.4 + rng.uniform(-0.2, 0.2), 4 - (i // 2) * 5.0 + rng.uniform(-0.3, 0.3)
        P = ruins.Parts(); ruins.box(P, (-0.62, 0, -0.62), (0.62, 0.55, 0.62), (0, 0.6, 0)); ruins.box(P, (-0.72, 0, -0.72), (0.72, 0.12, 0.72), (0, 0.4, 0)); ruins.box(P, (-0.70, 0.55, -0.70), (0.70, 0.64, 0.70), (0, 0.7, 0))
        V, F, T = P.done()
        b = E.mesh(f"plinth{i}", np.stack([V[:, 0], -V[:, 2], V[:, 1]], -1), F[:, ::-1], smooth=False); b.data.shade_flat(); tone(b, T); b.data.materials.append(plinth); b.location = (x, -q, y0 + 0.13)
        d = draped(kinds[(i * 3 + 1) % 8], 30 + i, linen); d.location = (x, -q, y0 + 0.77); d.rotation_euler[2] = rng.uniform(0, 6)
    # broken roof on the floor
    for j in range(900):
        pass
    w, J = W.plan.bones("skull_wall_storm", 4); names = w["bones"]
    A = W.cycle(W.at_home(J, names), n, 0.62, 0)
    A = W.put(0.9, -15.5, 0.10, 1.0, y0 + 0.13) @ A
    maestro(A, names)


def rebels_fighters(n, fps, data):
    z, mat = the_city()
    lamps()
    rubble(z, mat, data, 40000, 8000, 900)
    skins = ["#8a6552", "#b58c74", "#5f3f30", "#a98068", "#76523f", "#c49a80", "#8a6552"]
    rebels([(x, q, a, k, i, skins[i]) for i, (x, q, a, k) in enumerate(((-2.7, 101.6, 3.3, 0.76), (-1.35, 100.2, 2.9, 0.72), (0.15, 101.0, 3.2, 0.75), (1.55, 99.6, 3.5, 0.71), (2.75, 101.7, 2.8, 0.74), (4.0, 100.4, 3.1, 0.77), (-4.1, 99.4, 3.0, 0.73)))], n)


def rebels_stranger(n, fps, data):
    z, mat = the_city()
    lamps()
    rubble(z, mat, data, 40000, 8000, 900)
    J, names = walker("river_path", 2, n, 0.80, -0.55, 77.6, 0.04, 0.98)
    src = people.load("hulk")
    cloak(J, names, src["rest"], 1.32, wool("grey wool", "#2a2622", "#5d5348"), 1, 1.0, 0.78)
    for o in [src["rig"], src["skin"], src["kit"], *src["hair"]]:
        o.hide_render = True
    maestro(J, names, beard=0.42, cloaked=True)
    G, gn = walker("river_path", 2, n, 0.86, 0.95, 79.2, 0.04, 0.70, 14)
    G = G.copy()
    cloak(G, gn, people_rest("doc_green"), 0.90, wool("red wool", "#2c1714", "#5a332b"), 2, 1.18, 0.55)
    # her face stays in the shade of the hood: we do not say what she looks like
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=20)
    e = bpy.context.object; e.scale = (0.128, 0.10, 0.185); e.data.shade_smooth()
    bpy.ops.object.transform_apply(scale=True)
    dark, q = E.new("shade"); p = q.n("BsdfPrincipled"); p.inputs["Base Color"].default_value = (0.03, 0.018, 0.012, 1); p.inputs["Roughness"].default_value = 0.8; S.finish(q, p); e.data.materials.append(dark)
    hc = people_rest("doc_green")["head"]
    c = hc[:3, 3] + np.array([0, 0.045, -0.01])
    e.data.transform(Matrix.Translation((c[0], -c[2], c[1]))); e.rotation_mode = "QUATERNION"
    for path, val in zip(("location", "rotation_quaternion", "scale"), people.parts(np.array([C @ m @ np.linalg.inv(hc) @ CI for m in G[:, gn.index("head")]]))):
        people.keys(e, path, val)
    rebels([(-1.12, 86.75, 2.9, 0.75, 1, "#8a6552"), (1.98, 86.6, 3.5, 0.73, 3, "#a98068")], n)


def people_rest(model):
    return people.rest_of(S.PEOPLE / model / f"{model}.glb")


def rebels_mask(n, fps, data):
    z, mat = the_city()
    lamps()
    rubble(z, mat, data, 20000, 8000, 600)
    J, names = still("skull_wall_caught", 4, 0, n)
    J = W.put(0, 84.0, -0.42, 1.0) @ J
    # the head comes up as the words are said
    h, k = names.index("head"), np.clip((np.arange(n) / fps - 0.7) / 1.6, 0, 1); k = k * k * (3 - 2 * k)
    for f in range(n):
        c = J[f, names.index("neck"), :3, 3]
        R = np.array(Matrix.Translation(c) @ Matrix.Rotation(0.42 * (1 - k[f]) - 0.05 * k[f], 4, "X") @ Matrix.Translation(-Vector(c)))
        for b in ("head", "jaw", "eyeL", "eyeR", "lidL", "lidR"):
            if b in names:
                J[f, names.index(b)] = R @ J[f, names.index(b)]
    src, obs = maestro(J, names, beard=0.34, cloaked=True)
    cloak(J, names, src["rest"], 1.38, wool("grey wool", "#2a2622", "#5d5348"), 1, 1.06, 0.85, -0.03)


def armour_desert(n, fps, data):
    z, mat = the_city()
    J, names = walker("skull_wall_storm", 4, n, 0.80, 0, 668, 0.0, 1.0)
    maestro(J, names)


def ending_dream(n, fps, data):
    """The dream: a whole city in golden light, seen past the Maestro from inside a dark room. The lens goes back, the door gets smaller."""
    the_city(whole=True)
    y0, stone = 60.0, concrete("room", 0.9)
    P = ruins.Parts()
    b = lambda p, q, k=0.5: ruins.box(P, p, q, (0, k, 0))
    b((-9, y0 - 1.2, 138), (9, y0, 200))  # floor, out onto the terrace
    b((-9, y0, 138), (9, y0 + 0.55, 138.6), 0.7)
    for x0, x1 in ((-14, -3.4), (3.4, 14)):
        b((x0, y0 - 1, 152), (x1, y0 + 14, 153.6))
    b((-3.4, y0 + 7.4, 152), (3.4, y0 + 14, 153.6))
    b((-14, y0 - 1, 153.6), (-8, y0 + 14, 200), 0.4); b((8, y0 - 1, 153.6), (14, y0 + 14, 200), 0.4); b((-14, y0 + 11, 153.6), (14, y0 + 14, 200), 0.4); b((-14, y0 - 1, 200), (14, y0 + 14, 201), 0.4)
    for x in (-3.4, 3.4):
        b((x - 0.35, y0, 151.7), (x + 0.35, y0 + 7.4, 153.9), 0.65)
    b((-3.9, y0 + 7.2, 151.7), (3.9, y0 + 7.9, 153.9), 0.65)
    V, F, T = P.done()
    o = E.mesh("room", np.stack([V[:, 0], -V[:, 2], V[:, 1]], -1), F[:, ::-1], smooth=False); o.data.shade_flat(); tone(o, T); o.data.materials.append(stone)
    J, names = still("skull_wall_caught", 4, 0, n)
    maestro(W.put(0.2, 145.5, math.pi, 1.0, y0) @ J, names)
