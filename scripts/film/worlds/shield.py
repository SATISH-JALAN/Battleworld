"""The Shield as a film set: the wall, who comes to it, and the giant it is made of. Called by shoot.py after the ground is built.

What is here is from data/domains.json: a wall 250 feet high; the dead, the machines and the insect-like Wave behind it; Ben Grimm, who is the wall.
How it looks is our own design. The people are only suggested: shapes in fog, backs, and a giant made of the same stone as the wall.
"""
import json
import math
import os

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import extras as E
import people
import rocky
import shield_plan as plan  # bones of old takes only
import stage as S
from stage import B, C, CI, RAW


def wall_line(x):
    return 70 * np.sin(np.asarray(x, float) / 1100)


def wall_turn(x):
    return np.arctan(70 / 1100 * np.cos(np.asarray(x, float) / 1100))


# ---------------------------------------------------------------- stone

def slab(name="slab", where="Object", scale=1.0, fresh=0.0):
    """Great plates of brown stone with dirt in the joints. `tone` on the mesh: joint, big plate, small plate."""
    m, n = E.new(name)
    t = n.n("SeparateColor", [n.n("Attribute", attribute_name="tone").outputs["Color"]]).outputs
    at = n.n("Attribute", attribute_name="rest").outputs[1] if where == "rest" else n.n("TexCoord").outputs["Object"]
    pos = n.n("NewGeometry").outputs["Position"]
    if where != "rest":
        at = n.v("ADD", at, n.times((60.0, 3.0, 0.0), n.n("ObjectInfo").outputs["Random"]))
    p1 = n.times(at, scale)
    big, mid, fine, dot = n.noise(p1, 0.16, 6.0, 0.6), n.noise(p1, 0.9, 9.0, 0.66), n.noise(p1, 5.5, 9.0, 0.68), n.noise(p1, 38.0, 5.0, 0.7)
    k = n.m("ADD", n.m("ADD", n.m("MULTIPLY", t[1], 0.34), n.m("MULTIPLY", t[2], 0.16)), n.m("ADD", n.m("MULTIPLY", mid, 0.30), n.m("MULTIPLY", big, 0.20)))
    c = n.ramp(k, [(0.28, "#4a2c1c"), (0.42, "#7b4a2e"), (0.54, "#9c6440"), (0.66, "#b67e54"), (0.80, "#c79b72")])
    grey = n.ramp(k, [(0.30, "#3b332c"), (0.55, "#75685b"), (0.80, "#a89985")])
    c = n.mix(n.m("MULTIPLY", n.step(0.42, 0.66, n.noise(p1, 0.33, 7.0, 0.6)), 0.55 * (1 - fresh)), c, grey)
    c = n.times(c, n.m("ADD", 0.45, n.m("ADD", n.m("MULTIPLY", fine, 0.70), n.m("MULTIPLY", dot, 0.42))))
    # rain has run down it for years
    if where != "rest":
        run = n.noise(n.v("MULTIPLY", p1, (0.8, 0.8, 0.035)), 1.0, 8.0, 0.66)
        c = n.mix(n.m("MULTIPLY", n.step(0.50, 0.70, run), 0.55), c, n.times(c, 0.34))
        c = n.mix(n.m("MULTIPLY", n.step(0.40, 0.28, run), 0.22), c, B.srgb("#c9b79c"))
    c = n.mix(n.m("MULTIPLY", t[0], 0.86), c, B.srgb("#1c130d"))
    c, d = E.dusty(n, c, 0.24)
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    p.inputs["Roughness"].default_value = 0.9
    p.inputs["Specular IOR Level"].default_value = 0.3
    h = n.m("ADD", n.m("MULTIPLY", mid, 1.0), n.m("ADD", n.m("MULTIPLY", fine, 0.42), n.m("MULTIPLY", dot, 0.08)))
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.9, "Distance": 0.45 / scale if where != "rest" else 0.016, "Height": h}))
    S.finish(n, p)
    return m


def tone(o, T):
    a = o.data.attributes.new("tone", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.column_stack([T, np.ones(len(T))]).astype(np.float32).ravel())


def places(xs, level=13.0):
    """Where each 60 m piece stands. Blender's axes."""
    out = []
    for x in xs:
        out.append(np.array(Matrix.Translation((x, -float(wall_line(x)), level)) @ Matrix.Rotation(-float(wall_turn(x)), 4, "Z") @ Matrix.Diagonal((1.014, 1, 1, 1))))
    return out


def the_wall(skip=lambda x: False, far=60, like=None, one=False):
    """one: every piece of the wall is a copy of the piece in the middle. A close scene with people needs the memory of the other two."""
    z = np.load(RAW / "shield_wall.npz")
    mat = slab()
    rng = np.random.default_rng(2)
    xs = [60.0 * i for i in range(-far, far + 1)]
    like = like or far  # a shorter wall can keep the pieces a longer one would have here
    kind = [int(k) for k in rng.integers(0, 3, 2 * like + 1)][like - far : like + far + 1]
    if one:
        kind = [kind[far]] * len(kind)
    for w in sorted(set(kind)):
        P = z[f"P{w}"]
        o = E.mesh(f"wall{w}", np.stack([P[:, 0], -P[:, 2], P[:, 1]], -1), z[f"F{w}"][:, ::-1])
        tone(o, z[f"T{w}"]); o.data.materials.append(mat)
        at = places([x for x, k in zip(xs, kind) if k == w and not skip(x)])
        if at:
            E.many(f"many wall{w}", o, at)
        else:
            o.hide_render = True
    return mat


def lamps(xs, side=(-10.2,), power=900):
    """Fires in iron baskets along the top."""
    flame, n = E.new("flame")
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("Emission", [(1.0, 0.42, 0.12), 60.0]))
    for i, x in enumerate(xs):
        for s in side:
            a = float(wall_turn(x))
            p = (x + s * math.sin(a), -(float(wall_line(x)) + s * math.cos(a)), 13 + 79.2 + 0.9)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, segments=12, ring_count=8, location=p)
            bpy.context.object.data.materials.append(flame); bpy.context.object.scale = (1, 1, 1.5)
            l = bpy.data.lights.new("fire", "POINT"); l.energy, l.color, l.shadow_soft_size = power, (1.0, 0.50, 0.20), 0.3
            o = bpy.data.objects.new("fire", l); o.location = (p[0], p[1], p[2] + 0.5); bpy.context.collection.objects.link(o)


# ---------------------------------------------------------------- crowds

def at_home(J, names):
    """The same movement, begun at the origin and walking toward +z."""
    foot = J[:, [names.index(b) for b in ("footL", "footR")], :3, 3].mean(1)
    go = foot[-1] - foot[0]
    hips = J[0, names.index("hips") if "hips" in names else 0]
    if np.hypot(go[0], go[2]) < 0.6:
        go = hips[:3, 2]
    a = math.atan2(go[0], go[2])
    T = np.array(Matrix.Rotation(-a, 4, "Y")) @ np.array(Matrix.Translation((-foot[0, 0], -J[0, [names.index("footL"), names.index("footR")], 1, 3].min(), -foot[0, 2])))
    return T @ J


def cycle(J, n, slow=1.0, start=0, stay=False):
    """Repeats the part of a walk that fits onto itself, for as many frames as needed."""
    A = J.copy()
    z = np.polyval(np.polyfit(np.arange(len(J)), J[:, 0, 2, 3], 1), np.arange(len(J)))
    pace = (z[-1] - z[0]) / (len(J) - 1)
    A[:, :, 2, 3] -= z[:, None]
    y = np.polyval(np.polyfit(np.arange(len(J)), J[:, 0, 1, 3], 1), np.arange(len(J)))  # the hill they were recorded on
    A[:, :, 1, 3] -= y[:, None]
    A[:, :, 1, 3] -= A[:, FEET, 1, 3].min() - ANKLE
    best = min(((np.abs(A[a + T, :, :3, 3] - A[a, :, :3, 3]).mean(), a, T) for a in range(0, min(40, len(J) - 32), 4) for T in range(18, min(64, len(J) - a - 1))), default=None)
    _, a, T = best
    out = []
    for f in range(n):
        t = f * slow + start
        i, k = int(t % T), t % T - int(t % T)
        M = A[a + i] * (1 - k) + A[a + (i + 1 if i + 1 < T else 0)] * k
        M = M.copy(); M[:, 2, 3] += 0 if stay else pace * f * slow
        out.append(M)
    A = np.array(out)
    LAST[0] = pace * slow  # metres each frame, for whoever moves the copies over the ground
    return A


LAST = [0.0]
FEET, ANKLE = [18, 31], 0.10  # where the feet stand in the list of bones, and how high an ankle is
LEGS = ("hips", "thigh", "shin", "foot", "toe", "root", "knee")


def droop(walk, pose, names):
    """The legs of a walk under the bent back of another pose."""
    h = names.index("hips") if "hips" in names else 0
    fit = walk[:, h] @ np.linalg.inv(pose[h])
    out = walk.copy()
    for i, b in enumerate(names):
        if not b.lower().startswith(LEGS):
            out[:, i] = fit @ pose[i]
    return out


def metal():
    m, n = E.new("machine")
    o = n.n("TexCoord")
    a, b = n.noise(o.outputs["Object"], 3.0, 8.0, 0.65), n.noise(o.outputs["Object"], 26.0, 6.0, 0.7)
    v = n.n("TexVoronoi", {"Vector": n.v("MULTIPLY", o.outputs["Object"], (1.0, 1.0, 0.7)), "Scale": 6.5}, feature="DISTANCE_TO_EDGE").outputs[0]
    seam = n.step(0.022, 0.006, v)
    c = n.ramp(n.m("ADD", n.m("MULTIPLY", a, 0.6), n.m("MULTIPLY", b, 0.4)), [(0.3, "#2c2d30"), (0.55, "#6d7075"), (0.8, "#a7abb0")])
    c = n.mix(seam, c, (0.004, 0.004, 0.005))
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    p.inputs["Metallic"].default_value = 1.0
    n.put(p.inputs["Roughness"], n.m("ADD", 0.22, n.m("MULTIPLY", b, 0.36)))
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.7, "Distance": 0.01, "Height": n.m("ADD", n.m("MULTIPLY", seam, -1.2), n.m("MULTIPLY", b, 0.12))}))
    S.finish(n, p)
    return m


def crowd(kinds, at, frames, gap=0, pace=None, picture=None):
    """kinds: list of (model, J, tint or material, size). at: for each kind, matrices in the app's axes."""
    got = {}
    for i, (model, J, look, names, kit) in enumerate(kinds):
        if not at[i]:
            continue
        if model not in got:
            got[model] = src = people.load(model)
            for im in list(bpy.data.images) if picture else ():  # a crowd far away needs no skin of four thousand points
                if f"{os.sep}{model}{os.sep}" in os.path.normpath(im.filepath_raw) and im.size[0] > picture:
                    im.scale(picture, picture)
            src["kit"].data.materials.clear(); src["kit"].data.materials.append(people.kit_material(model))
            hm = people.hair_material(wet=0.0)
            for h in src["hair"]:
                h.data.materials.append(hm)
            src["tints"] = {}
        src = got[model]
        who = dict(model=model, tint="x", bones=names)
        if isinstance(look, str):
            if look not in src["tints"]:
                src["tints"][look] = people.skin_material(model, look)
            mat = src["tints"][look]
        else:
            mat = look
        obs = people.act(src, who, J, np.ones(len(J)), "x", {"x": mat})
        rig, skin = obs[0], obs[1]
        if picture:
            for im in list(bpy.data.images):
                if f"{os.sep}{model}{os.sep}" in os.path.normpath(im.filepath_raw) and im.size[0] > picture:
                    im.scale(picture, picture)
        for m in list(skin.modifiers):
            if m.type == "SUBSURF" and gap > 6:
                skin.modifiers.remove(m)
        for o in obs[1:]:
            if not kit and o is not skin:
                o.hide_render = True
                if picture and o.type == "CURVES":  # hair nobody sees still fills the memory
                    d = o.data; bpy.data.objects.remove(o)
                    if d.users == 0:
                        bpy.data.hair_curves.remove(d)
                continue
            q = copies(f"many {o.name} {i}", o, [np.array(C @ m @ CI) for m in at[i]])
            if pace:
                over_land(q, np.array(at[i]), pace[i])
    for src in got.values():
        for o in [src["rig"], src["skin"], src["kit"], *src["hair"]]:
            o.hide_render = True
    return src


def core(src, J, names, M, pace):
    """What shows between a machine's plates: a spine, hips and thigh bones of dark steel."""
    m, n = E.new("core")
    p = n.n("BsdfPrincipled"); a = n.noise(n.n("TexCoord").outputs["Object"], 40.0, 5.0, 0.6)
    n.put(p.inputs["Base Color"], n.ramp(a, [(0.3, "#0d0d0f"), (0.7, "#34363a")])); p.inputs["Metallic"].default_value = 1.0; p.inputs["Roughness"].default_value = 0.38
    S.finish(n, p)
    at = {b: np.array(src["rig"].data.bones[b].head_local) for b in names}

    def rod(a, b, rings):
        """A turned rod from a to b. rings: how far along, how thick."""
        a, b = np.array(a), np.array(b); w = b - a; l = np.linalg.norm(w); w /= l
        u = np.cross(w, [0, 1, 0.1]); u /= np.linalg.norm(u); v = np.cross(w, u)
        q = np.linspace(0, 2 * np.pi, 20, endpoint=False)
        P = np.concatenate([a + w * l * t + r * (np.cos(q)[:, None] * u + np.sin(q)[:, None] * v) for t, r in rings])
        i = np.arange(len(P)).reshape(-1, 20)
        return P, np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
    ribs = [(t + d, r) for t in np.linspace(0, 0.93, 11) for d, r in ((0, 0.062), (0.05, 0.062), (0.052, 0.046), (0.083, 0.046))]
    joint = lambda r: [(0, 0.02), (0.01, r), (0.12, r), (0.13, 0.034), (0.55, 0.034), (0.56, 0.046), (0.86, 0.046), (0.87, 0.058), (1.0, 0.058)]
    hip = at["hips"]
    parts = {"hips": [rod(hip + [0, 0, -0.04], hip + [0, 0, 0.30], ribs), rod((at["thighL"][0] * 1.25, hip[1], at["thighL"][2] + 0.03), (at["thighR"][0] * 1.25, hip[1], at["thighR"][2] + 0.03), [(0, 0.02), (0.005, 0.075), (0.2, 0.082), (0.3, 0.055), (0.42, 0.10), (0.58, 0.10), (0.7, 0.055), (0.8, 0.082), (0.995, 0.075), (1, 0.02)])],
             **{f"thigh{q}": [rod(at[f"thigh{q}"], at[f"shin{q}"], joint(0.078))] for q in "LR"},
             **{f"shin{q}": [rod(at[f"shin{q}"], at[f"foot{q}"], [(0, 0.03), (0.01, 0.066), (0.10, 0.066), (0.12, 0.062), (0.42, 0.066), (0.75, 0.048), (0.80, 0.030), (1.0, 0.030)])] for q in "LR"},
             **{f"foot{q}": [rod(at[f"foot{q}"] + [0, 0.07, -0.045], at[f"foot{q}"] + [0, -0.19, -0.062], [(0, 0.01), (0.01, 0.042), (0.30, 0.052), (0.72, 0.040), (0.98, 0.030), (1, 0.005)])] for q in "LR"}}
    for b, ps in parts.items():
        V = np.vstack([p for p, _ in ps]); k = np.cumsum([0] + [len(p) for p, _ in ps]); F = np.vstack([f + k[i] for i, (_, f) in enumerate(ps)])
        o = E.mesh(f"core {b}", V, F); o.data.materials.append(m); o.rotation_mode = "QUATERNION"
        D = C @ J[:, names.index(b)] @ np.linalg.inv(src["rest"][b]) @ CI
        for path, v in zip(("location", "rotation_quaternion", "scale"), people.parts(D)):
            people.keys(o, path, v)
        over_land(copies(f"many core {b}", o, [np.array(C @ q @ CI) for q in M]), M, pace)


def copies(name, ob, M):
    """Like E.many, but the copies also follow what `ob` itself does (hair on a moving head, a rod on a moving leg)."""
    q = E.many(name, ob, M)
    for x in q.modifiers["copies"].node_group.nodes:
        if x.bl_idname == "GeometryNodeObjectInfo":
            x.transform_space = "RELATIVE"
    return q


def over_land(ob, M, pace):
    """Moves copies of a walker forward, each at its own size and heading, with the ground under its feet."""
    def go(f):
        p = (M @ np.array([0, 0, pace * f, 1]))[:, :3]
        y = [GROUND(x, z) for x, z in p[:, [0, 2]]]
        ob.data.vertices.foreach_set("co", np.stack([p[:, 0], -p[:, 2], y], -1).astype(np.float32).ravel()); ob.data.update()
    E.EACH.append(go)


def put(x, z, a=0.0, k=1.0, y=None):
    y = GROUND(x, z) if y is None else y
    return np.array(Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Scale(k, 4))


def ground_of(shot):
    d = np.load(RAW / shot / "ground.npz")
    X, Z, Y, B_ = d["GX"], d["GZ"], d["GY"] + 0.5, None
    x0, dx, n = X[0, 0], X[0, 1] - X[0, 0], X.shape[0]
    fine = (d["X"].ravel()[::7], d["Z"].ravel()[::7], d["base"][::7])
    from mathutils import kdtree
    t = kdtree.KDTree(len(fine[0]))
    for i, (x, z) in enumerate(zip(fine[0], fine[1])):
        t.insert((x, z, 0), i)
    t.balance()

    near = d["near"] if "near" in d else None

    def at(x, z):
        _, i, d_ = t.find((x, z, 0))
        if d_ < 1.5:
            return float(fine[2][i])
        if near is not None and max(abs(x), abs(z)) < 159:
            u, v = (x + 160) / 2, (z + 160) / 2; i, j = int(u), int(v); u, v = u - i, v - j
            return float((near[j, i] * (1 - u) + near[j, i + 1] * u) * (1 - v) + (near[j + 1, i] * (1 - u) + near[j + 1, i + 1] * u) * v)
        u, v = (x - x0) / dx, (z - x0) / dx
        i, j = int(np.clip(u, 0, n - 2)), int(np.clip(v, 0, n - 2)); u, v = u - i, v - j
        return float((Y[j, i] * (1 - u) + Y[j, i + 1] * u) * (1 - v) + (Y[j + 1, i] * (1 - u) + Y[j + 1, i + 1] * u) * v)
    return at


GROUND = None


def the_dead(frames):
    """Ragged people who should not be walking. Shapes in the fog: nobody in particular."""
    rng = np.random.default_rng(8)
    w, J = plan.bones("river_path", 2); names = w["bones"]
    walk = at_home(J, names)
    poses = [at_home(plan.bones(q, i)[1][a:], names)[0] for q, i, a in (("two_steves_claim", 0, 120), ("two_steves_change", 0, 40), ("sea_hulk_inland", 1, 60), ("doc_green_guide", 1, 200), ("river_plant", 1, 30))]
    neck, head = names.index("neck"), names.index("head")
    tints = ["#596052", "#6b6659", "#4c5148", "#757063", "#5a5046"]
    kinds, at, pace = [], [], []
    for i in range(7):
        p = poses[i % 5].copy()
        # the head hangs forward and to one side
        c = p[neck, :3, 3]
        R = np.array(Matrix.Translation(c) @ Euler((rng.uniform(0.25, 0.65), rng.normal(0, 0.3), rng.normal(0, 0.38))).to_matrix().to_4x4() @ Matrix.Translation(-Vector(c)))
        for b in ("neck", "head", "jaw", "eyeL", "eyeR", "lidL", "lidR"):
            p[names.index(b)] = R @ p[names.index(b)]
        A = droop(cycle(walk, frames, 0.36 + 0.035 * i, 11 * i, stay=True), p, names)
        pace.append(LAST[0])
        kinds.append(("doc_green", A, tints[i % 5], names, True)); at.append([])
    spots = []
    for _ in range(6000):
        z = 118.5 - 78 * rng.random() ** 1.25
        x = -14 + (rng.random() - 0.5) * (9 + (118 - z) * 1.5)
        if all((x - a) ** 2 + (z - b) ** 2 > (0.95 if z > 100 else 0.75) ** 2 for a, b in spots):
            spots.append((x, z))
        if len(spots) >= 460:
            break
    for x, z in spots:
        i, k = int(rng.integers(0, len(kinds))), rng.uniform(0.70, 0.80)
        at[i].append(put(x, z, rng.normal(0.25, 0.2), k) @ np.diag([rng.uniform(0.74, 0.88), 1.0, 0.82, 1.0]))
    crowd(kinds, at, frames, 9, pace)  # 9: no extra smoothing. They stand in fog, and it saves half the memory


def the_machines(frames):
    w, J = plan.bones("river_path", 0); names = w["bones"]
    walk = at_home(J, names)
    # they march in step: straight backs, arms at their sides
    stand = at_home(plan.bones("arrival_order", 0)[1][5:], names)[0]
    kinds = [("gladiator", cycle(walk, frames, 0.86, 0, stay=True), metal(), names, False)]
    pace = [LAST[0]]
    at = [[]]
    for r in range(26):
        for q in range(9):
            m = put(47 - r * 2.0, 231.2 - q * 2.1, 1.38, 1.12)
            path = m[:3, 3] + np.linspace(0, pace[0] * frames, 60)[:, None] * m[:3, 2]
            a, b = np.array(plan.SHOTS["behind_machines"]["at"], float)
            lens = a + np.linspace(0, 1, 60)[:, None] * (b - a)
            if np.linalg.norm((path - lens)[:, [0, 2]], axis=1).min() > 3.2:  # nobody walks through the camera
                at[0].append(m)
    rig = crowd(kinds, at, frames, 0, pace)
    core(rig, kinds[0][1], names, np.array(at[0]), pace[0])
    eye, n = E.new("eye")
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("Emission", [(1.0, 0.06, 0.02), 9.0]))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0125, segments=12, ring_count=8)
    e = bpy.context.object; e.data.materials.append(eye)
    K = kinds[0][1]; ob, M = [], np.array(at[0])
    for side in ("eyeL", "eyeR"):
        i = names.index(side) if side in names else None
        o = E.many(f"many {side}", e, [np.eye(4)] * len(M))
        ob.append((o, i))
    h = names.index("head")
    for o, i in ob:
        side = -1 if o.name.endswith("L") else 1

        def go(f, o=o, i=i, side=side):
            if i is not None:
                p = K[min(f, len(K) - 1), i] @ np.array([0, 0, 0.016, 1])
            else:
                p = K[min(f, len(K) - 1), h] @ np.array([0.033 * side, 0.075, 0.095, 1])
            q = (M @ (p + np.array([0, 0, pace[0] * f, 0])))[:, :3]
            q[:, 1] += np.array([GROUND(*r) for r in (M @ np.array([0, 0, pace[0] * f, 1]))[:, [0, 2]]]) - M[:, 1, 3]
            o.data.vertices.foreach_set("co", np.stack([q[:, 0], -q[:, 2], q[:, 1]], -1).astype(np.float32).ravel()); o.data.update()
        E.EACH.append(go)


def bug():
    """A winged insect as long as a horse: body in three parts, bent legs, four wings."""
    V, F = [], []

    def ball(c, r, k=8, q=6):
        a = np.linspace(0, 2 * np.pi, k, endpoint=False); b = np.linspace(0, np.pi, q)
        P = np.stack([np.outer(np.sin(b), np.cos(a)), np.outer(np.cos(b), np.ones(k)), np.outer(np.sin(b), np.sin(a))], -1).reshape(-1, 3) * r + c
        i = np.arange(k * q).reshape(q, k); o = sum(map(len, V))
        V.append(P); F.extend((np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4) + o).tolist())
    ball((0, 0, 0), (0.16, 0.34, 0.15)); ball((0, 0.40, 0.03), (0.12, 0.14, 0.12)); ball((0, -0.62, -0.05), (0.15, 0.46, 0.13))
    for s in (-1, 1):
        for y in (-0.12, 0.05, 0.22):
            p = np.array([[0.1 * s, y, -0.05], [0.42 * s, y - 0.1, 0.14], [0.62 * s, y - 0.25, -0.40]])
            o = sum(map(len, V)); w = np.array([0, 0.03, 0.02])
            V.append(np.vstack([p - w, p + w])); F += [[o, o + 1, o + 4, o + 3], [o + 1, o + 2, o + 5, o + 4]]
        for y, l, b in ((0.16, 1.25, 0.30), (-0.05, 0.95, 0.34)):
            o = sum(map(len, V)); up = 0.30 if y > 0 else 0.12
            V.append(np.array([[0.08 * s, y, 0.13], [l * 0.55 * s, y + 0.18, 0.13 + up], [l * s, y - 0.02, 0.13 + up * 1.8], [l * 0.6 * s, y - b, 0.12 + up]])); F.append([o, o + 1, o + 2, o + 3])
    m, n = E.new("shell")
    p = n.n("BsdfPrincipled"); n.put(p.inputs["Base Color"], n.ramp(n.n("ObjectInfo").outputs["Random"], [(0, "#1d1a14"), (0.5, "#33301c"), (1, "#2a1f2b")])); p.inputs["Roughness"].default_value = 0.32
    S.finish(n, p)
    o = E.mesh("bug", np.vstack(V), np.array(F)); o.data.materials.append(m)
    return o


def the_wave(frames, fps):
    rng = np.random.default_rng(5)
    n = 26000
    o = bug()
    lane, dist, high = rng.normal(0, 1, n), rng.random(n), rng.random(n) ** 1.5
    size = rng.uniform(0.9, 2.1, n)
    seed = rng.uniform(0, 100, (n, 3))
    turn = [np.array(Matrix.Rotation(math.radians(180) + rng.normal(0, 0.35), 4, "Z") @ Matrix.Rotation(rng.normal(0, 0.22), 4, "X") @ Matrix.Rotation(rng.normal(0, 0.3), 4, "Y") @ Matrix.Scale(float(s), 4)) for s in size]
    m = E.many("many bug", o, turn)

    def go(f):
        t = f / fps
        d = 30 + 900 * ((dist - t * 0.012) % 1.0) ** 1.35  # how far south of the wall
        body = np.sin(d / 92 + 1.2) * 0.5 + np.sin(d / 37 + t * 0.4) * 0.22
        x = -70 + lane * (26 + d * 0.30) + 60 * np.sin(d / 210 + t * 0.10) + 2.6 * np.sin(seed[:, 0] + t * 2.1)
        y = 16 + (22 + d * 0.16) * (0.35 + 0.6 * body + 1.25 * high) + 1.8 * np.sin(seed[:, 1] + t * 2.7)
        y = np.where(d < 90, y + (90 - d) * 0.9, y)
        z = wall_line(x) + d + 1.8 * np.sin(seed[:, 2] + t * 2.3)
        m.data.vertices.foreach_set("co", np.stack([x, -z, np.maximum(y, 13)], -1).astype(np.float32).ravel()); m.data.update()
    E.EACH.append(go)


def the_top(frames):
    w, _ = plan.bones("two_steves_change", 0); names = w["bones"]
    kinds, at = [], []
    dark = people.kit_material("doc_green")
    take = lambda q, i, a: at_home(plan.bones(q, i)[1][a:], names)
    T = [("doc_green_guide", 1, 200), ("sea_hulk_inland", 1, 0), ("two_steves_change", 0, 20), ("river_plant", 1, 0), ("two_steves_claim", 0, 150)]
    tint = ["#9a7460", "#c49a80", "#6b4634", "#b58c74", "#a98068"]
    for i, (q, k, a) in enumerate(T):
        J = take(q, k, a)
        idx = np.clip(np.arange(frames), 0, 2 * (len(J) - 1)); idx = np.where(idx >= len(J), 2 * (len(J) - 1) - idx, idx).clip(0, len(J) - 1)
        J = J[idx].copy(); J[:, :, 0, 3] -= J[0, 0, 0, 3]; J[:, :, 2, 3] -= J[0, 0, 2, 3]
        kinds.append(("doc_green", J, tint[i], names, True))
        x = (-7.0, -3.4, -1.9, 3.2, 8.5)[i]
        at.append([put(x, float(wall_line(x)) + (7.0, 7.4, 6.4, 7.5, 7.0)[i], (0.2, -0.35, 0.9, 0.1, 0.4)[i], (0.76, 0.72, 0.73, 0.77, 0.75)[i], 13 + 76.45) @ np.diag([0.82, 1.0, 0.85, 1.0])])
    crowd(kinds, at, frames)


# ---------------------------------------------------------------- the giant

def giant(J, names, mat=None, levels=3, place=None, eyes=False):
    """The Hulk's bones and build, turned to plates of stone. J in the app's axes, already as big as a wall."""
    src = people.load("hulk")
    head = np.array(src["rig"].data.bones["head"].head_local)
    stone = mat or slab("giant", "rest", 14.0, 0.7)
    for skin, deep in ((src["skin"], levels), (src["kit"], levels)):  # his trousers turn to stone as well, so nothing of him is cloth
        for m in list(skin.modifiers):
            if m.type != "ARMATURE":
                skin.modifiers.remove(m)
        B.select_only(skin)
        q = skin.modifiers.new("fine", "SUBSURF"); q.levels = q.render_levels = deep
        while skin.modifiers[0] != q:
            bpy.ops.object.modifier_move_up(modifier=q.name)
        bpy.ops.object.modifier_apply(modifier=q.name)
        me = skin.data
        P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
        N = np.empty(len(P) * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3)
        hd = np.clip((P[:, 2] - head[2] + 0.02) / 0.06, 0, 1) * np.clip(1.4 - np.abs(P[:, 0]) / 0.22, 0, 1)
        hands = np.clip((np.abs(P[:, 0]) - np.quantile(np.abs(P[:, 0]), 0.93)) / 0.05, 0, 1) if skin is src["skin"] else 0 * hd
        fine = np.maximum(hd, hands)
        a, ja, wa = rocky.rough(P, 0.20, 900)
        b, jb, wb = rocky.rough(P, 0.075, 930)
        c = rocky.layers(P, 0.035, 960, 4)
        out = (a * 0.20 * 0.62 + b * 0.075 * 0.30) * (1 - fine) + b * 0.075 * (0.46 * fine) + c * 0.0045
        V = P + N * out[:, None]
        me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.update()
        tone(skin, np.stack([np.clip(np.maximum(ja * (1 - fine), jb * (0.5 + 0.5 * fine)), 0, 1), wa, wb], -1))
        r = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); r.data.foreach_set("vector", P.astype(np.float32).ravel())
        me.materials.clear(); me.materials.append(stone)
    obs = people.act(src, dict(model="hulk", bones=names), J, np.ones(len(J)))
    for o in obs[3:]:
        o.hide_render = True
    for o in [src["rig"], src["skin"], src["kit"], *src["hair"]]:
        o.hide_render = True
    B.log("giant", len(P), "points")
    return src, obs


def big(J, k, x, y, z, a):
    return np.array(Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Scale(k, 4)) @ J


def slowly(J, frames, pace, start=0.0):
    out = []
    for f in range(frames):
        t = min(start + f * pace, len(J) - 1.001); i = int(t); k = t - i
        out.append(J[i] * (1 - k) + J[i + 1] * k)
    return np.array(out)


# ---------------------------------------------------------------- dust and falling stone

def clouds(spots, frames, fps, data, colour=(1.45, 1.22, 0.98), rise=2.0, thin=(9.0, 26.0), last=0.0, most=0.94, round_=None):
    """Billows of dust. spots: x, y, z, size, second it starts, seconds to grow. Soft pictures that always face the lens.
    round_: where somebody walks, x and z for each frame. A billow fades before he reaches it, or its flat picture would cut through him."""
    M = data[:, :16].reshape(-1, 4, 4).transpose(0, 2, 1)
    rng = np.random.default_rng(3)
    obs = []
    for i, (x, y, z, size, t0, grow) in enumerate(spots):
        m, n = E.new(f"cloud{i}")
        uv = n.n("SeparateXYZ", [n.n("TexCoord").outputs["Object"]])
        time = n.n("Value")
        at = n.n("CombineXYZ", [n.m("ADD", uv.outputs[0], i * 3.7), n.m("SUBTRACT", uv.outputs[1], n.m("MULTIPLY", time, 0.16)), n.m("ADD", n.m("MULTIPLY", time, 0.10), i * 1.3)])
        f = n.noise(at, 1.15, 9.0, 0.60)
        r = n.v("LENGTH", n.n("CombineXYZ", [uv.outputs[0], n.m("MULTIPLY", uv.outputs[1], 1.1), 0.0]))
        body = n.step(1.0, 0.12, n.m("ADD", r, n.m("MULTIPLY", n.m("SUBTRACT", f, 0.5), 1.5)))
        thick = n.n("Value")
        high = n.n("SeparateXYZ", [n.n("NewGeometry").outputs["Position"]]).outputs[2]
        a = n.m("MULTIPLY", n.m("MULTIPLY", body, thick), n.step(*thin, high) if thin[1] else 1.0)  # it thins out where it meets the ground, so no edge shows
        lit = n.m("ADD", 0.55, n.m("ADD", n.m("MULTIPLY", n.noise(n.v("ADD", at, (0.13, -0.11, 0.0)), 1.15, 9.0, 0.60), 1.7), n.m("MULTIPLY", uv.outputs[1], 0.22)))
        n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("MixShader", [a, n.n("BsdfTransparent"), n.n("Emission", [n.times(colour, n.m("MULTIPLY", n.m("SUBTRACT", lit, 0.55), 0.9))])]))
        o = E.mesh(f"cloud{i}", np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], float), np.array([[0, 1, 2, 3]]))
        o.data.materials.append(m)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        obs.append((o, time, thick, rng.uniform(-0.05, 0.05)))

    def go(f):
        t = f / fps
        R = Matrix((C @ M[min(f, len(M) - 1)]).tolist()).to_3x3().to_4x4()
        for (x, y, z, size, t0, grow), (o, time, thick, spin) in zip(spots, obs):
            k = max(0.0, (t - t0) / grow)
            s = size * (0.25 + 0.75 * (1 - math.exp(-1.6 * k)))
            o.matrix_world = Matrix.Translation((x, -z, y + s * 0.35 + rise * k)) @ R @ Matrix.Rotation(spin * t, 4, "Z") @ Matrix.Scale(s, 4)
            time.outputs[0].default_value = t * 0.8 + t0
            thick.outputs[0].default_value = min(1.0, k * 4) * most * (max(0.0, 1 - (t - t0) / last) ** 1.5 if last else 1.0)
            if round_ is not None:
                e, (u, v) = M[min(f, len(M) - 1)], round_[min(f, len(round_) - 1)]; far_ = abs((x - u) * e[0, 2] + (z - v) * e[2, 2]) / math.hypot(e[0, 2], e[2, 2])
                if math.hypot(x - u, z - v) < size + 24:
                    thick.outputs[0].default_value *= float(eased(np.float64(far_), 12.0, 25.0))
            o.hide_render = k <= 0 or bool(last and t > t0 + last)
    E.EACH.append(go)


def tumble(stones, frames, fps, mat):
    """Stones that fall. stones: x, y, z, size, second it lets go, sideways speed x and z."""
    z = np.load(RAW / "rocks.npz")
    rng = np.random.default_rng(6)
    kind = rng.integers(0, 4, len(stones))
    Q = np.array(stones, float)
    spin = rng.normal(0, 1.1, (len(Q), 3)); start = rng.uniform(0, 6.28, (len(Q), 3))
    for w in range(4):
        i = np.flatnonzero(kind == w)
        if not len(i):
            continue
        P = z[f"P{w}"]
        o = E.mesh(f"block{w}", P / np.ptp(P, axis=0).max(), z[f"F{w}"])
        tone(o, np.column_stack([np.zeros(len(P)), np.full(len(P), 0.3 + 0.15 * w), np.full(len(P), 0.5)]))
        o.data.materials.append(mat)
        m = E.many(f"many block{w}", o, [np.eye(4)] * len(i))
        q = Q[i]
        m.data.attributes["size"].data.foreach_set("vector", (np.repeat(q[:, 3:4], 3, 1) * rng.uniform(0.7, 1.0, (len(i), 3))).astype(np.float32).ravel())

        def go(f, m=m, q=q, i=i):
            t = np.maximum(0, f / fps - q[:, 4])
            floor = 12.5 + q[:, 3] * 0.25
            y = q[:, 1] - 0.5 * 9.8 * t * t
            land = np.sqrt(np.maximum(0, (q[:, 1] - floor)) * 2 / 9.8)
            tt = np.minimum(t, land)
            y = np.maximum(y, floor)
            p = np.stack([q[:, 0] + q[:, 5] * tt, -(q[:, 2] + q[:, 6] * tt), y], -1)
            m.data.vertices.foreach_set("co", p.astype(np.float32).ravel())
            m.data.attributes["turn"].data.foreach_set("vector", (start[i] + spin[i] * tt[:, None]).astype(np.float32).ravel()); m.data.update()
        E.EACH.append(go)


# ---------------------------------------------------------------- one shot at a time

def build(shot, take, opt, data):
    global GROUND
    n, fps = take["frames"], take["fps"]
    GROUND = ground_of(shot)
    if shot in ("wall_length", "wall_south"):
        the_wall(far=150)
    elif shot == "behind_dead":
        the_wall(far=5, like=20); the_dead(n)
    elif shot == "behind_machines":
        the_wall(far=6, like=20); the_machines(n)
    elif shot == "behind_wave":
        the_wall(far=30); the_wave(n, fps)
    elif shot == "people_top":
        the_wall(far=40); the_top(n)
    elif shot in ("ending_thanos", "ending_face", "ending_rise", "ending_fall", "ending_far"):
        import_module(shot)(n, fps, data)
    # iron and flame carry no haze, so keep the emission of everything else out of the lamps
    B.log("the Shield is up")


def import_module(shot):
    return {"ending_thanos": thanos, "ending_face": face, "ending_rise": rise, "ending_fall": fall, "ending_far": far}[shot]


def thanos(n, fps, data):
    the_wall(far=30)
    w, J = plan.bones("skull_wall_storm", 4); names = w["bones"]
    walk = cycle(at_home(J, names), n, 0.72, 0)
    crowd([("hulk", walk, "#5b4a63", names, True)], [[put(9.5, 54.5, math.pi + 0.12, 1.0)]], n)


def face(n, fps, data):
    mat = the_wall(far=30)
    w, J = plan.bones("skull_wall_storm", 4); names = w["bones"]
    stand = at_home(plan.bones("skull_wall_caught", 4)[1], names)
    k = 24.0
    G = big(slowly(stand, n, 0.12, 5), k, -3, 8.0, float(wall_line(-3)) + 6.5, 0.0)
    giant(G, names)
    # he begins to stir: grit and small stones come loose around him
    rng = np.random.default_rng(8)
    tumble([(rng.uniform(-26, 20), rng.uniform(38, 84), float(wall_line(0)) + rng.uniform(11, 17), 0.25 + 1.5 * rng.random() ** 3, 2.6 + 6.5 * rng.random() ** 0.7, rng.normal(0, 0.7), rng.uniform(0.6, 3.0)) for _ in range(170)], n, fps, mat)


def eased(t, a, b):
    k = np.clip((t - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def rise(n, fps, data):
    """First only grit falls. Then the wall around him gives way, he straightens up in the dust, and walks."""
    mat = the_wall(skip=lambda x: -70 < x < 80, far=40)
    falls([-60.0, 0.0, 60.0], lambda x: {0: 2.0, -60: 2.9, 60: 3.3}[int(x)], n, fps, mat, blocks=0)
    w, J = plan.bones("skull_wall_storm", 4); names = w["bones"]
    walk = cycle(at_home(J, names), n, 0.20, 4)
    t = np.arange(n) / fps
    go = np.minimum(np.cumsum(eased(t, 5.2, 7.4)), n - 1.001); i = go.astype(int); k = (go - i)[:, None, None, None]
    G = big(walk[i] * (1 - k) + walk[i + 1] * k, 29.0, 0, 13.0, float(wall_line(0)) + 6, 0.35)
    G[:, :, 1, 3] -= (15 * (1 - eased(t, 3.0, 6.2)))[:, None]
    giant(G, names)
    rubble(n, fps, data, mat, (-75, 85), 3.4, G[:, 0, [0, 2], 3])


def rubble(n, fps, data, mat, span, late=0.0, round_=None):
    rng = np.random.default_rng(12)
    st = []
    for _ in range(420):
        x = rng.uniform(*span)
        st.append((x, rng.uniform(9, 70) * rng.random() ** 0.5, float(wall_line(x)) + rng.normal(2, 9), rng.uniform(1.2, 7.5), late + rng.uniform(-1.8, 2.2), rng.normal(0, 2), rng.normal(4, 3)))
    for edge, out in ((-90, -1), (90, 1)):  # the broken ends of the wall are ragged
        for _ in range(130):
            h = 76 * rng.random()
            st.append((edge + out * rng.uniform(-2.5, 4.0) - out * 6 * (1 - h / 76) ** 2, 13 + h, float(wall_line(edge)) + rng.uniform(-11, 12.5) * (1 - 0.25 * h / 76), rng.uniform(3.0, 9.0), 99, 0, 0))
    tumble(st, n, fps, mat)
    cl = [(rng.uniform(*span), 8, float(wall_line(0)) + rng.uniform(4, 44), rng.uniform(26, 56), late + rng.uniform(-3.2, 0.6) * (0.45 if late else 1), rng.uniform(1.4, 3.0)) for _ in range(34 if late else 24)]
    clouds(cl, n, fps, data, round_=round_)


def falls(xs, when, n, fps, mat, blocks=70, size=(0.8, 6.5), seed=4):
    """Pieces of wall that lean out, break and go down. when: at which second the piece at x lets go. Gives back where and when, for the dust."""
    rng = np.random.default_rng(seed)
    src = [bpy.data.objects[f"wall{w}"] for w in range(3)]
    order, st = [], []
    for j, x in enumerate(xs):
        o = src[j % 3].copy(); o.hide_render = False; bpy.context.collection.objects.link(o)
        t0 = when(x) + rng.uniform(0, 0.12)
        order.append((o, Matrix(places([float(x)])[0].tolist()), t0, rng.uniform(0.6, 1.3), rng.uniform(-0.12, 0.12), x))
        for _ in range(blocks):
            a = x + rng.uniform(-30, 30)
            st.append((a, rng.uniform(12, 80), float(wall_line(a)) + rng.uniform(-6 if size[0] > 2 else 8, 14), rng.uniform(*size), t0 + rng.uniform(0, 0.9), rng.normal(0, 3), rng.uniform(-4 if size[0] > 2 else 2, 11)))

    def go(f):
        t = f / fps
        for o, M, t0, lean, roll, x in order:
            k = max(0.0, t - t0)
            drop = 0.5 * 9.8 * 0.85 * k * k
            shake = 0.10 * math.sin(41 * t + x) * max(0.0, 1 - abs(t - t0) / 0.9)  # it trembles before it goes
            o.matrix_world = M @ Matrix.Translation((shake, 0, -drop)) @ Matrix.Rotation(-min(0.55, 0.085 * lean * k * k), 4, "X") @ Matrix.Rotation(roll * min(1.5, k) * 0.5, 4, "Y")
            o.hide_render = drop > 95
    E.EACH.append(go)
    if st:
        tumble(st, n, fps, mat)
    return [(x, t0) for _, _, t0, _, _, x in order]


def fall(n, fps, data):
    """The break runs along the wall, piece after piece, until it is out of sight."""
    mat = the_wall(skip=lambda x: -180 < x < 1500, far=50)
    at = falls(list(range(-120, 1500, 60)), lambda x: 1.3 + abs(x - 60) / 60 * 0.26, n, fps, mat, blocks=60)
    rng = np.random.default_rng(4)
    clouds([(x + rng.uniform(-30, 30), 8, float(wall_line(x)) + rng.uniform(8, 40), rng.uniform(40, 78), t0 + rng.uniform(0.15, 1.3), rng.uniform(1.6, 3.2)) for x, t0 in at for _ in range(5 if x < 500 else 3)], n, fps, data)


def far(n, fps, data):
    """The same wall from far away. When the dust has gone, only a low line of rubble is left, and the land behind it lies open."""
    end = 2400
    mat = the_wall(skip=lambda x: abs(x) < end, far=60)
    at = falls(list(range(-end + 60, end, 60)), lambda x: 0.9 + abs(x - 60) / 60 * 0.17, n, fps, mat, blocks=34, size=(3.0, 11.0))
    rng = np.random.default_rng(9)
    clouds([(x + rng.uniform(-40, 40), 6, float(wall_line(x)) + rng.uniform(-10, 40), rng.uniform(60, 118), t0 + rng.uniform(0.2, 1.4), rng.uniform(1.8, 3.4)) for x, t0 in at for _ in range(3 if abs(x - 100) < 900 else 1)], n, fps, data, last=7.6, most=0.95)
    # and he walks on, as tall as the wall was
    w, J = plan.bones("skull_wall_storm", 4); names = w["bones"]
    giant(big(cycle(at_home(J, names), n, 0.20, 4), 29.0, -50, 12.6, 330.0, 1.75), names)
