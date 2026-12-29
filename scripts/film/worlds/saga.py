"""The main story's own parts: its cast, what they hold, and the places they meet in. kit.py finds them here by name.

What happens comes from docs/research/secret-wars-scenes.md. How ships, rooms and machines look is our own design; no emblem, panel or published shape is copied.
Places are x (east), z (south), metres. A person with a = 0 looks south, toward a camera that stands south of them.
"""
import os
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector, kdtree

import extras as E
import people
import ruins
import stage as S
import worlds.acting as A
import worlds.letgo as letgo
import worlds.kit as K
import worlds.shield as W
from stage import B, C, CI

NOW, g, rgb, plain, solid, ring, lamp = K.NOW, K.g, K.rgb, K.plain, K.solid, K.ring, K.lamp
GOT = {}
TALL = dict(thanos=2.35, apocalypse=2.5, maestro=2.65, galactus=2.2, valeria=1.28, franklin=1.42)
HAIRS = float(os.environ.get("BW_HAIRS", 0.45))  # share of the hairs that are really there, each a little thicker: hair is what fills the graphics card
THIN = {"reed": 0.62, "thor_old": 0.7, "thor_man": 0.65, "strange": 0.8, "susan": 0.8, "susan_blue": 0.8, "valeria": 0.8, "swan": 0.8, "pryor": 0.8, "thor_jane": 0.8}  # those with many fine locks need fewer hairs in each
OWN = {"valeria", "franklin"}  # their loose clothes are tied to the right limbs already (`own` in scripts/human/saga.py)
BALD = {"doom", "doom_green", "maker", "panther", "panther_gold", "spider", "miles", "cyclops", "prophet", "thanos", "galactus", "johnny"}


# ---------------------------------------------------------------- the cast

def body(model, near):
    """One person ready to copy. near: how close the lens ever comes, in metres; far people need fewer hairs."""
    if model in GOT:
        return GOT[model]
    k = 1.0 if near < 3.5 else 0.5 if near < 8 else 0.2 if near < 18 else 0.08
    people.HAIR.setdefault(model, (max(3, int(30 * k * HAIRS * THIN.get(model, 1.0))), 0.000060 / (k * HAIRS)**0.62, 0.0026)); people.POINTS[model] = 12 if near < 4 else 7 if near < 9 else 5; people.DULL.setdefault(model, (0.80, 0.92)); people.CLEAN.add(model)
    if TALL.get(model, 1.85) > 2.1:
        people.BIG.setdefault(model, TALL[model] / 1.85)
    src = people.load(model)
    src["skin"].data.materials.clear(); src["skin"].data.materials.append(people.skin_material(model))
    src["kit"].data.materials.clear(); src["kit"].data.materials.append(people.kit_material(model))
    hm = people.hair_material(f"hair {model}", wet=0.05)
    for h in src["hair"]:
        h.data.materials.append(hm)
    size = 2048 if near < 3.2 else 1024 if near < 11 else 512  # a face that fills a hundred points of the film needs no picture of two thousand: these fill the memory first
    for im in list(bpy.data.images):
        if im.users == 0:
            bpy.data.images.remove(im)  # the copies inside the model file
        elif f"{os.sep}{model}{os.sep}" in os.path.normpath(im.filepath_raw) and im.size[0] > size:
            im.scale(size, size)
    for q in list(src["skin"].modifiers):
        if q.type == "SUBSURF":
            if near > 9:
                src["skin"].modifiers.remove(q)
            else:  # smoothed once and for all: done anew in every frame, this took longer than all the rest together
                src["skin"].hide_render = False; B.select_only(src["skin"]); q.levels = 1; bpy.ops.object.modifier_apply(modifier=q.name)
    src["armour"] = model in ("doom", "doom_green"); model in OWN or unstick(src, TALL.get(model, 1.85)); loosen(src); find_cape(src, TALL.get(model, 1.85))
    for o in [src["rig"], src["skin"], src["kit"], *src["hair"]]:
        o.hide_render = True
    GOT[model] = src
    return src


def loosen(src):
    """Cloaks and skirts stir a little: whatever hangs clear of the body, most at the hem."""
    ob, r = src["kit"], src["rest"]; me = ob.data
    P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
    o = {b: np.array([m[0, 3], -m[2, 3], m[1, 3]]) for b, m in r.items()}; tall = o["head"][2]
    d = np.full(len(P), 9.0)
    for a, b in (("hips", "chest"), ("chest", "head"), ("thighL", "shinL"), ("thighR", "shinR"), ("shinL", "footL"), ("shinR", "footR"), ("armL", "foreL"), ("armR", "foreR"), ("foreL", "handL"), ("foreR", "handR"), ("handL", "tipsL"), ("handR", "tipsR")):
        v = o[b] - o[a]; t = np.clip(((P - o[a]) @ v) / (v @ v), 0, 1)[:, None]; d = np.minimum(d, np.linalg.norm(P - o[a] - v * t, axis=1))
    w = np.clip((d - 0.115 * tall) / (0.10 * tall), 0, 1) * np.clip((0.80 * tall - P[:, 2]) / (0.55 * tall), 0, 1)
    if (w > 0.2).sum() < 60:
        return
    v = ob.vertex_groups.new(name="loose")
    for i in np.nonzero(w > 0.01)[0]:
        v.add([int(i)], float(w[i]), "REPLACE")
    src["loose"] = True


def cloth(src):
    """Points, outward directions and edges of the clothes, and where each bone begins."""
    me = src["kit"].data; n = len(me.vertices); P, N, E = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32), np.empty(len(me.edges) * 2, np.int32)
    me.vertices.foreach_get("co", P); me.vertices.foreach_get("normal", N); me.edges.foreach_get("vertices", E)
    return P.reshape(-1, 3).astype(float), N.reshape(-1, 3).astype(float), E.reshape(-1, 2), {b: np.array([m[0, 3], -m[2, 3], m[1, 3]]) for b, m in src["rest"].items()}


def unstick(src, tall):
    """Trousers, belts and hems beside a hanging hand were tied to the hand and stretched like rubber when it rose: see letgo.py."""
    ob = src["kit"]; P, N, E, o = cloth(src); names = {g_.index: g_.name for g_ in ob.vertex_groups}; G = [[(e.group, e.weight) for e in v.groups] for v in ob.data.vertices]
    tied = np.array([sum(w for g_, w in gs if names[g_] in letgo.ARM) for gs in G]); any_ = np.array([sum(w for g_, w in gs if names[g_] in letgo.ARM or names[g_] in ("armL", "armR")) for gs in G]); free, own = letgo.free(P, N, E, tied, any_, o, tall)
    for i in np.flatnonzero(free & (tied > 0.0)):
        i = int(i)
        for g_, w in G[i]:
            if names[g_] in letgo.ARM:
                ob.vertex_groups[g_].remove([i])
        b = letgo.LEGS[own[i]][0]; (ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)).add([i], float(tied[i]), "ADD")
    if free.any():
        B.log("cloth taken off the hands", int((free & (tied > 0)).sum()), "points")


def find_cape(src, tall):
    """Which points of the clothes are a cloak: one connected cloth from the shoulders to the shins that hangs clear of the trunk and the legs."""
    ob = src["kit"]; P, _, E, o = cloth(src); piece = letgo.pieces(P, E)[0]; d = np.full(len(P), 9.0)
    for a, b_ in (("hips", "chest"), ("chest", "head"), ("thighL", "shinL"), ("thighR", "shinR"), ("shinL", "footL"), ("shinR", "footR")):
        v = o[b_] - o[a]; t = np.clip(((P - o[a]) @ v) / (v @ v), 0, 1)[:, None]; d = np.minimum(d, np.linalg.norm(P - o[a] - v * t, axis=1))
    got = [k for k, n_ in zip(*np.unique(piece, return_counts=True)) if n_ > 300 and P[piece == k, 2].max() > 0.72 * tall and P[piece == k, 2].min() < 0.34 * tall and np.median(d[piece == k]) > 0.085 * tall]
    if got:
        w = np.isin(piece, got); v = ob.vertex_groups.new(name="cape"); v.add(np.flatnonzero(w).tolist(), 1.0, "REPLACE"); src["cape"] = int(w.sum())
        for a, b_ in (("arm", "fore"), ("fore", "hand"), ("hand", "tips")):  # how thick the sleeves and the armour are: the cloak must go round them
            for s in "LR":
                u = o[f"{a}{s}"]; v = o[f"{b_}{s}"] - u; t = ((P - u) @ v) / (v @ v); d = np.linalg.norm(P - u - v * np.clip(t, 0, 1)[:, None], axis=1); k = ~w & (t > 0) & (t < 1) & (d < 0.085 * tall) & (src.get("armour", False)); src.setdefault("thick", {})[f"{a}{s}"] = float(np.percentile(d[k], 98.5)) if k.sum() > 40 else 0.0
    B.log("cloak", src.get("cape", 0), "points")


def drape(obs, src, tall):
    """No arm goes through the cloak: whatever of it lies between the trunk and an arm is laid over the arm."""
    rig, kit = obs[0], obs[2]; k = tall / 1.85; at = {b: np.array([m[0, 3], -m[2, 3], m[1, 3]]) for b, m in src["rest"].items()}; nodes = bpy.data.node_groups.get("wrap")
    if not nodes:
        nodes = bpy.data.node_groups.new("wrap", "GeometryNodeTree"); nodes.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); nodes.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        i, h, o = (nodes.nodes.new(t) for t in ("NodeGroupInput", "GeometryNodeConvexHull", "NodeGroupOutput")); nodes.links.new(i.outputs[0], h.inputs[0]); nodes.links.new(h.outputs[0], o.inputs[0])
    ball = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float); ball /= np.linalg.norm(ball, axis=1, keepdims=True)
    for s in "LR":
        V, who_ = [], []
        for b, rad, to in ((f"arm{s}", 0.055, None), (f"fore{s}", 0.082, None), (f"hand{s}", 0.072, None), (f"tips{s}", 0.045, None), ("chest", 0.06, None), ("spine", 0.06, None)):
            if b in at:
                rad = max(rad * k, 0.012 * k + 1.12 * max(src.get("thick", {}).get(c, 0.0) for c in (b, {"fore": "arm", "hand": "fore", "tips": "hand"}.get(b[:-1], "") + s))) if b[-1] == s and b[:-1] in ("arm", "fore", "hand", "tips") else rad * k; who_ += [(b, len(V) * len(ball) + j) for j in range(len(ball))]; V.append(at[b] + ball * rad)
        me = bpy.data.meshes.new("arm"); me.from_pydata(np.vstack(V).tolist(), [], []); q = bpy.data.objects.new("arm", me); bpy.context.collection.objects.link(q); q.parent = kit.parent; q.matrix_parent_inverse = kit.matrix_parent_inverse.copy(); q.matrix_basis = kit.matrix_basis.copy(); q.hide_render = True
        for b in dict.fromkeys(b for b, _ in who_):
            q.vertex_groups.new(name=b).add([i for c, i in who_ if c == b], 1.0, "REPLACE")
        q.modifiers.new("bones", "ARMATURE").object = rig; q.modifiers.new("wrap", "NODES").node_group = nodes
        m = kit.modifiers.new(f"over{s}", "SHRINKWRAP"); m.target, m.wrap_method, m.wrap_mode, m.offset, m.vertex_group = q, "NEAREST_SURFACEPOINT", "OUTSIDE", 0.016 * k, "cape"  # OUTSIDE moves only what lies within; OUTSIDE_SURFACE would pull the whole cloak in
    m = kit.modifiers.new("ease", "SMOOTH"); m.factor, m.iterations, m.vertex_group = 0.5, 3, "cape"
    m = kit.modifiers.new("two sides", "DISPLACE"); m.mid_level, m.strength, m.vertex_group = 0.0, 0.007 * k, "cape"  # lining and outside were laid on the same place: a little apart again, or the dark lining shows through


def stir(ob, tall, seed, strength=1.0):
    """The wind in a cloak: slow folds that travel, and a slight pull to one side."""
    t = bpy.data.textures.get("cloak wind") or bpy.data.textures.new("cloak wind", "CLOUDS"); t.noise_scale, t.noise_depth, t.cloud_type = 0.42, 1, "COLOR"  # three different waves, one for each direction: lining and outside of a cloak move together
    e = bpy.data.objects.new("wind", None); bpy.context.collection.objects.link(e)
    for i, (size, power) in enumerate(((0.55, 0.085), (0.20, 0.022))):
        q = ob.modifiers.new(f"wind{i}", "DISPLACE"); q.texture, q.texture_coords, q.texture_coords_object = t, "OBJECT", e; q.direction, q.space = "RGB_TO_XYZ", "LOCAL"; q.vertex_group, q.mid_level, q.strength = "loose", 0.5, 1.25 * power * tall / 1.8 * strength * (1.0 if i == 0 else 0.8)
    v = np.random.default_rng(seed).uniform(-0.3, 0.3, 3)
    n = NOW["n"]; s = np.arange(n + 2) / NOW["fps"]
    people.keys(e, "location", np.column_stack([v[0] * 3 + 0.22 * s, v[1] * 3 + 0.10 * s, v[2] * 3 + 0.34 * s]))


def ground(x, z):
    """What people stand on: the floor of a room when the picture has one, or the land."""
    return NOW["floor"] if "floor" in NOW else g(x, z)


def places(w, n):
    """Where somebody stands or goes, frame by frame: x, height, z, turn, lean forward, lean to the side."""
    t = np.arange(n) / max(n - 1, 1); up = w.get("up", 0.0)
    if "path" in w:  # (share of the shot, x, z, turn, height above the ground or floor, forward, side)
        P = [tuple(p) + (0.0,) * (7 - len(p)) for p in w["path"]]; at = [p[0] for p in P]
        Q = np.stack([np.interp(t, at, [p[i] for p in P]) if w.get("walk") else A.smooth_keys(at, [p[i] for p in P], t) for i in range(1, 7)], 1)
    else:
        Q = np.tile([w.get("x", 0), w.get("z", 0), w.get("a", 0), 0, w.get("tilt", 0), w.get("roll", 0)], (n, 1)).astype(float)
    if "y" in w:
        y = np.full(n, float(w["y"]))
    elif w.get("on") == "seat":  # Doom's throne, or a place on the top of its steps
        y = np.full(n, NOW["seat"] + 0.02)
    elif "floor" in NOW and not w.get("land"):
        y = np.full(n, float(NOW["floor"]))
    else:
        y = np.array([g(x, z) for x, z in Q[:, :2]]); y = np.convolve(np.pad(y, 6, mode="edge"), np.ones(13) / 13, "valid")
    y = y + up + Q[:, 3]
    if w.get("hover"):
        s = np.arange(n) / NOW["fps"]; y = y + w["hover"] * (0.7 * np.sin(s * 1.1 + w.get("x", 0)) + 0.3 * np.sin(s * 2.3))
    return Q, y


def actors(who, focus=None, wind=1.0, key=None):
    """The people of a picture. who: list of dicts:
    m model; p a pose, or [(share of the shot, pose), ...]; x, z, a (turn), k (size), y (height of the floor) or up (above the ground); path [(share, x, z, turn, height, forward, side)] and walk=True to go along it on foot;
    look "cam", another one's number, or a place (x, height, z); talk [(from, to)]; hold [(thing, hand, options)]; show [(share, 0 to 1)] to appear or vanish in light; air for people off the ground; stone for a statue; star: the lens stays sharp on this one."""
    n, eye = NOW["n"], NOW["eye"]; t = np.arange(n) / max(n - 1, 1); heads = NOW.setdefault("heads", []); mine = []
    pos = [places(w, n) for w in who]
    near = {}
    for w, (Q, y) in zip(who, pos):
        d = np.linalg.norm(np.column_stack([Q[:, 0], y + TALL.get(w["m"], 1.85) * 0.8 * w.get("k", 1), Q[:, 1]]) - eye[:n], axis=1).min() / w.get("k", 1); near[w["m"]] = min(near.get(w["m"], 1e9), d)
    if any("show" in w for w in who):
        people.FORM["on"] = True; people.FORM["colour"] = tuple(rgb(next(w.get("light", "#fff2d0") for w in who if "show" in w))[:3]); people.FORM["wash"] = max([w.get("wash", 1.5) for w in who if "show" in w])
    H = [np.column_stack([Q[:, 0], y + TALL.get(w["m"], 1.85) * w.get("k", 1) * 0.92, Q[:, 1]]) for w, (Q, y) in zip(who, pos)]
    for i, (w, (Q, y)) in enumerate(zip(who, pos)):
        src = body(w["m"], near[w["m"]]); k = w.get("k", 1.0); T = np.zeros((n, 4, 4))
        for f in range(n):
            T[f] = np.array(Matrix.Translation((Q[f, 0], y[f], Q[f, 1])) @ Matrix.Rotation(Q[f, 2], 4, "Y") @ Matrix.Rotation(Q[f, 4], 4, "X") @ Matrix.Rotation(Q[f, 5], 4, "Z") @ Matrix.Scale(k, 4))
        look = w.get("look")
        if look is not None:
            look = eye[:n] if isinstance(look, str) else H[look] if isinstance(look, int) else np.tile([look[0], (ground(look[0], look[2]) if "y" not in w else 0.0) + look[1], look[2]], (n, 1))
        p = w.get("p", "stand"); keys = [(0.0, p)] if isinstance(p, (str, dict)) else p
        speed = None
        if w.get("walk"):
            speed = float(np.median(np.linalg.norm(np.diff(Q[:, :2], axis=0), axis=1)) * NOW["fps"]) / k
        names, M = A.play(src["rest"], keys, n, NOW["fps"], seed=int(w.get("seed", i * 7 + len(w["m"]))), look=look, place=T, walk=speed, talk=w.get("talk", ()), alive=0.0 if w.get("stone") else w.get("alive", 1.0), blink=not w.get("stone"), air=bool(w.get("air")), stretch=w.get("stretch"))
        show = np.interp(t, [a for a, _ in w["show"]], [b for _, b in w["show"]]) if "show" in w else np.ones(n)
        if w.get("stone"):
            M = np.repeat(M[:1], n, 0)
        obs = people.act(src, dict(model=w["m"], bones=names), M, show)
        for o in obs:
            o.hide_render = False
        if w.get("stone"):
            for o in obs[1:3]:
                o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(rock(w["stone"] if isinstance(w["stone"], str) else "#a39a8c", k))
            for o in obs[3:]:
                o.hide_render = True
        if src.get("cape") and not w.get("stone") and near[w["m"]] < 14:
            drape(obs, src, TALL.get(w["m"], 1.85))
        if not w.get("stone") and src.get("loose") and wind:
            stir(obs[2], TALL.get(w["m"], 1.85), i, wind)
        if w.get("glow"):
            shine(obs[1:3], w["glow"], w.get("glow_power", 3.0))
        for thing, hand, *more in w.get("hold", ()):
            hold(thing, M[:, names.index(hand)], src["rest"][hand], **(more[0] if more else {}))
        if w.get("amulet"):
            amulet(M[:, names.index("chest")], src["rest"]["chest"], TALL.get(w["m"], 1.85), *([w["amulet"]] if isinstance(w["amulet"], (int, float)) else []))
        mine.append((names, M))
        if not w.get("stone"):
            heads.append((dict(model=w["m"], tall=TALL.get(w["m"], 1.85) * k), M[:, names.index("head"), :3, 3], show))
    NOW.setdefault("acted", []).extend(mine)
    star = focus if focus is not None else next((i for i, w in enumerate(who) if w.get("star")), None)
    if star is not None:
        sharp(H[star] if star not in range(len(mine)) else mine[star][1][:, mine[star][0].index("eyeL"), :3, 3])
        key = 0.3 if key is None else key
        if key:  # a soft lamp beside the lens, the way a film crew lights a face against a bright sky. key: strength, or (strength, side: -1 left, 1 right)
            s, side = key if isinstance(key, (tuple, list)) else (key, -1); f = n // 2; M_ = NOW["data"][f, :16].reshape(4, 4).T; h = mine[star][1][f][mine[star][0].index("head")][:3, 3] if star in range(len(mine)) else H[star][f]
            back = M_[:3, 3] - h; back[1] = 0; back /= np.linalg.norm(back) + 1e-9; k = TALL.get(who[star]["m"], 1.85) * who[star].get("k", 1.0) / 1.85; p = h + (back * 2.2 + M_[:3, 0] * side * 1.5 + np.array([0, 0.55, 0])) * k
            li = bpy.data.lights.new("key", "AREA"); li.shape, li.size, li.energy, li.color = "DISK", 1.3 * k, 260 * s * k * k, tuple(rgb("#ffe6d0")[:3]); o = bpy.data.objects.new("key", li); bpy.context.collection.objects.link(o); o.visible_camera = o.visible_glossy = False
            o.location = (p[0], -p[2], p[1]); to = h - p; o.rotation_euler = Vector((to[0], -to[2], to[1])).to_track_quat("-Z", "Y").to_euler()
    B.log("actors", ", ".join(f"{m} {d:.1f} m" for m, d in near.items()))


def sharp(P):
    """The lens stays sharp on one place that may move."""
    M = NOW["data"][:, :16].reshape(-1, 4, 4).transpose(0, 2, 1); d = np.maximum(((P[: len(M)] - M[:, :3, 3]) * -M[:, :3, 2]).sum(1), 0.3)
    c = bpy.context.scene.camera.data; f = next(f for f in c.animation_data.action.layers[0].strips[0].channelbags[0].fcurves if f.data_path == "dof.focus_distance")
    f.keyframe_points.foreach_set("co", np.column_stack([np.arange(len(d)), d]).ravel()); f.update()


def rock(colour="#a39a8c", k=1.0):
    """Carved stone, weathered, for statues of any size."""
    name = f"carved {colour} {k:.1f}"; m = bpy.data.materials.get(name)
    if m:
        return m
    m, n = E.new(name); r = n.n("Attribute", attribute_name="rest").outputs["Vector"]
    a, b, c_ = n.noise(r, 3.0, 9.0, 0.66), n.noise(r, 22.0, 8.0, 0.7), n.noise(n.v("MULTIPLY", r, (6, 6, 0.6)), 1.0, 7.0, 0.65)
    c = n.times(rgb(colour), n.m("ADD", 0.25, n.m("ADD", n.m("MULTIPLY", a, 0.8), n.m("MULTIPLY", b, 0.5)))); c = n.mix(n.m("MULTIPLY", n.step(0.50, 0.66, c_), 0.55), c, n.times(c, 0.35))
    p = n.n("BsdfPrincipled"); n.put(p.inputs["Base Color"], c); p.inputs["Roughness"].default_value = 0.92; p.inputs["Specular IOR Level"].default_value = 0.25
    crack = n.n("TexVoronoi", {"Vector": n.v("ADD", r, n.times(n.n("TexNoise", {"Vector": r, "Scale": 5.0}).outputs[1], 0.25)), "Scale": 4.0}, feature="DISTANCE_TO_EDGE").outputs[0]
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.8, "Distance": 0.012 * k, "Height": n.m("ADD", n.m("ADD", a, n.m("MULTIPLY", b, 0.4)), n.m("MULTIPLY", n.step(0.0, 0.035, crack), 0.5))}))
    S.finish(n, p)
    return m


def shine(obs, colour, power):
    """Light that burns out of somebody's outline: fire, or power."""
    for o in obs:
        o.data = o.data.copy()
        for i, m in enumerate(list(o.data.materials)):
            m = m.copy(); o.data.materials[i] = m; n = S.Net(m.node_tree, clear=False); out = next(q for q in m.node_tree.nodes if q.type == "OUTPUT_MATERIAL"); was = out.inputs[0].links[0].from_socket
            lw = n.n("LayerWeight", {"Blend": 0.45}).outputs["Facing"]; r = n.n("Attribute", attribute_name="rest").outputs["Vector"]; time = clock(n)
            f = n.noise(n.v("ADD", n.v("MULTIPLY", r, (5, 5, 3)), n.n("CombineXYZ", [0.0, 0.0, n.m("MULTIPLY", time, -1.6)])), 1.0, 5.0, 0.6)
            k = n.m("MULTIPLY", n.m("ADD", 0.10, n.m("POWER", lw, 1.6)), n.m("ADD", 0.25, n.m("MULTIPLY", n.step(0.35, 0.7, f), 1.5)))
            here = n.step(0.02, 0.60, n.n("Attribute", attribute_name="show", attribute_type="OBJECT").outputs["Fac"])  # who has not arrived yet does not shine yet
            n.put(out.inputs[0], n.n("AddShader", [was, n.n("Emission", [rgb(colour), n.m("MULTIPLY", n.m("MULTIPLY", k, power), here)])]))


def clock(n):
    """Seconds since the shot began, inside a material."""
    v = n.n("Value"); E.EACH.append(lambda f: setattr(v.outputs[0], "default_value", f / NOW["fps"]))
    return v.outputs[0]


# ---------------------------------------------------------------- things in hands

def hold(thing, M, rest, out=0.0, turn=(0, 0, 0), size=1.0, colour=None, slide=0.0, **more):
    """Fixes a thing in a fist. It lies across the palm; its long side runs from the little finger to the thumb."""
    obs = THINGS[thing](size=size, **({"colour": colour} if colour else {}), **more)
    s = 1.0 if rest[0, 3] > 0 else -1.0
    # in the resting file the fingers point down and the palm faces the leg: the grip axis then runs forward
    P = Matrix.Translation(rest[:3, 3] + np.array([-0.030 * s, -0.095, 0.030])) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(turn[0]), 4, "X") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[2]), 4, "Z") @ Matrix.Translation((out, slide, 0))
    L = [C @ m @ np.linalg.inv(rest) @ np.array(P) @ CI for m in M]
    l, q, z = people.parts(np.array(L))
    for o in obs:
        o.rotation_mode = "QUATERNION"
        for path, v in (("location", l), ("rotation_quaternion", q), ("scale", z)):
            people.keys(o, path, v)


def amulet(M, rest, tall, power=1.0):
    """A small warm light worn on the breastbone; it follows every breath."""
    P = np.array([0.0, 0.752 * tall, 0.105 * tall, 1.0]); L = (M @ np.linalg.inv(rest) @ P)[:, :3]; q = ruins.Parts(); ring(q, 0, 0, -0.008, 0.008, 0.021, 0.021, 24)
    o = solid("amulet", q, K.light("amulet light", "#ffc65a", 9.0 * power), smooth=True); li = bpy.data.lights.new("amulet", "POINT"); li.energy, li.color, li.shadow_soft_size = 5.0 * power, tuple(rgb("#ffc65a")[:3]), 0.05
    s = bpy.data.objects.new("amulet", li); bpy.context.collection.objects.link(s); D = np.einsum("fij,j->fi", M[:, :3, :3] @ np.linalg.inv(rest)[:3, :3], [0, 0, 1.0]); D /= np.linalg.norm(D, axis=1, keepdims=True)
    o.rotation_mode = "QUATERNION"; R = np.array([Vector((d[0], -d[2], d[1])).to_track_quat("Z", "Y")[:] for d in D])
    people.keys(o, "location", np.column_stack([L[:, 0], -L[:, 2], L[:, 1]])); people.keys(o, "rotation_quaternion", R); J = L + D * 0.09; people.keys(s, "location", np.column_stack([J[:, 0], -J[:, 2], J[:, 1]]))


def rod(name, r, a, b, mat, r2=None, n=20):
    """A round bar along the thing's own upright axis (y)."""
    q = ruins.Parts(); ring(q, 0, 0, a, b, r, r if r2 is None else r2, n); ring(q, 0, 0, a, a + 1e-3, 0.0, r, n)
    return solid(name, q, mat, smooth=True)


def war_hammer(size=1.0, colour="#6d6c6a", glow=None):
    iron, wood = plain("hammer iron", colour, 0.34, 1.0, 1.0, 9.0, 0.6, (glow, 0.6) if glow else None), plain("hammer grip", "#3a2415", 0.75, 0.0, 1.0, 30.0, 0.8)
    q = ruins.Parts(); w, h, d = 0.150 * size, 0.088 * size, 0.088 * size; y = 0.42 * size
    c = 0.022 * size; P = []
    for u, s in ((-w, 1 - c / h * 1.2), (-w + c, 1.0), (-0.055 * size, 1.0), (-0.05 * size, 0.9), (0.05 * size, 0.9), (0.055 * size, 1.0), (w - c, 1.0), (w, 1 - c / h * 1.2)):
        for a, b_ in ((1, 1 - c / h), (1 - c / h, 1), (-1 + c / h, 1), (-1, 1 - c / h), (-1, -1 + c / h), (-1 + c / h, -1), (1 - c / h, -1), (1, -1 + c / h)):
            P.append([a * d * s, y + b_ * h * s, u])
    F = [[i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j] for i in range(7) for j in range(8)] + [[0, 7, 6, 1], [1, 6, 5, 2], [2, 5, 4, 3]] + [[56 + a for a in f][::-1] for f in ([0, 7, 6, 1], [1, 6, 5, 2], [2, 5, 4, 3])]
    q.add(np.array(P), F, (0, 0.5, 0))
    return [solid("hammer", q, iron), rod("grip", 0.021 * size, -0.12 * size, y, wood), rod("cap", 0.028 * size, -0.15 * size, -0.11 * size, iron)]


def trident(size=1.0, colour="#b9923f"):
    m = plain("trident", colour, 0.28, 1.0, 0.4, 12.0, 0.3); out = [rod("shaft", 0.016 * size, -1.0 * size, 0.95 * size, m)]
    t = np.linspace(0, 1, 20)
    for s in (-1, 0, 1):
        P = np.stack([0 * t, 0.92 + 0.55 * t, s * (0.17 * np.sin(np.minimum(1, t * 1.9) * np.pi / 2) - 0.03 * t**3)], 1) * size
        out.append(tube(f"prong{s}", P, 0.015 * size * (1 - t**2.2 * 0.95) + 0.001, m))
    return out


def tube(name, P, r, mat, n=12):
    """A round bar along any line. P in the app's axes."""
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; u = np.cross(T, [0.31, 0.17, 0.94]); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9; v = np.cross(T, u)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); G = P[:, None] + np.broadcast_to(r, len(P))[:, None, None] * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None]); G = G.reshape(-1, 3)
    o = E.mesh(name, np.stack([G[:, 0], -G[:, 2], G[:, 1]], -1), K.D.grid(len(P), n, True)); o.data.materials.append(mat)
    return o


def spear(size=1.0, colour="#3d352b"):
    q = ruins.Parts(); P = [[0, 1.32, 0], [0, 1.0, 0.035], [0.008, 1.0, 0], [0, 1.0, -0.035], [-0.008, 1.0, 0]]; q.add(np.array(P) * size, [[0, 1, 2, 2], [0, 2, 3, 3], [0, 3, 4, 4], [0, 4, 1, 1]], (0, 0.5, 0))
    return [rod("shaft", 0.014 * size, -0.9 * size, 1.02 * size, plain("spear wood", colour, 0.7, vary=0.4)), solid("point", q, plain("spear iron", "#8d9094", 0.3, 1.0))]


def staff(size=1.0, colour="#2a2422"):
    m = plain("staff", colour, 0.45, 0.6); out = trident(size, colour)
    return out + [rod("band", 0.026 * size, 0.84 * size, 0.95 * size, m)]


def lightsword(size=1.0, colour="#ffd27a", at=None):
    """A blade of light. at: the share of the shot when it melts away."""
    m, n = E.new("light blade"); lw = n.n("LayerWeight", {"Blend": 0.5}).outputs["Facing"]; e = n.n("Emission", [n.mix(lw, (1.0, 0.93, 0.75), rgb(colour)), 14.0]); n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], e)
    b = rod("blade", 0.016 * size, 0.08 * size, 1.05 * size, m, 0.006 * size); li = bpy.data.lights.new("blade", "POINT"); li.energy, li.color, li.shadow_soft_size = 40, tuple(rgb(colour)[:3]), 0.25
    o = bpy.data.objects.new("blade light", li); bpy.context.collection.objects.link(o); o.data.shadow_soft_size = 0.3
    return [rod("grip", 0.018 * size, -0.12 * size, 0.08 * size, plain("sword grip", "#2b2118", 0.6)), b, o]


def twig(size=1.0, colour="#6b5236"):
    m = plain("twig", colour, 0.85, bump=1.0, scale=40.0); t = np.linspace(0, 1, 14); P = np.stack([0.02 * np.sin(t * 5), -0.05 + 0.34 * t, 0.015 * np.sin(t * 7 + 1)], 1) * size; out = [tube("twig", P, 0.009 * size * (1 - 0.6 * t), m)]
    for i, (a, s) in enumerate(((5, 1), (8, -1), (10, 1))):
        out.append(tube(f"side twig{i}", P[a] + np.stack([s * 0.09 * t[:8] * 2, 0.10 * t[:8] * 2, 0.02 * t[:8]], 1) * size * 0.6, 0.005 * size * (1 - t[:8]), m))
    q = ruins.Parts(); leaf = plain("small leaf", "#5f7f36", 0.6, vary=0.4)
    for i, (y, s) in enumerate(((0.20, 1), (0.25, -1), (0.29, 1), (0.31, -1))):
        u = np.array([[0, 0, 0], [0.035 * s, 0.018, 0.012], [0.075 * s, 0.045, 0.0], [0.03 * s, 0.035, -0.012]]) * size; q.add(u + np.array([0.01, y, 0]) * size, [[0, 1, 2, 3]], (0, 0.5, 0))
    return out + [solid("leaves", q, leaf)]


def burger(size=1.0, colour="#b9772f"):
    out = []
    for name, y, h, r, c in (("bun", 0.012, 0.030, 0.056, "#b9772f"), ("meat", -0.010, 0.016, 0.058, "#3f2417"), ("green", -0.002, 0.010, 0.062, "#5f8a2c"), ("bun low", -0.026, 0.018, 0.055, "#b9772f")):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=36, ring_count=18); o = bpy.context.object; o.data.transform(Matrix.Translation((0, 0, y * size)) @ Matrix.Diagonal((r * size, r * size, h * size, 1))); o.data.shade_smooth(); o.data.materials.append(plain(name, c, 0.6, bump=0.8, scale=40.0, vary=0.3)); out.append(o)
    return out


def card(size=1.0, colour="#cfe6ff"):
    """A thin sheet of light with a picture on it."""
    q = ruins.Parts(); ruins.box(q, (-0.13 * size, -0.02, -0.002), (0.13 * size, 0.17 * size, 0.002), (0, 0.5, 0)); return [solid("sheet", q, screen(colour, 1.6, 7))]


THINGS = dict(hammer=war_hammer, trident=trident, spear=spear, staff=staff, lightsword=lightsword, twig=twig, burger=burger, card=card)


def screen(colour="#7fc4ff", power=2.0, seed=1):
    """A display: soft lines, curves and points of light, no letters."""
    m, n = E.new(f"screen{seed}"); o = n.v("ADD", n.n("TexCoord").outputs["Object"], (seed * 3.1, 0, 0)); s = n.n("SeparateXYZ", [o]).outputs
    line = n.m("GREATER_THAN", n.m("FRACT", n.m("MULTIPLY", s[2], 19.0)), 0.86); wave = n.m("LESS_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", n.m("FRACT", n.m("MULTIPLY", s[2], 2.2)), n.noise(n.n("CombineXYZ", [n.m("ADD", n.m("ADD", s[0], s[1]), n.m("MULTIPLY", clock(n), 0.10)), 0.0, 0.0]), 5.0, 3.0, 0.6))), 0.035)
    k = n.m("ADD", 0.05, n.m("ADD", n.m("MULTIPLY", line, 0.16), n.m("MULTIPLY", wave, 1.0)))
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("Emission", [rgb(colour), n.m("MULTIPLY", k, power)]))
    return m


# ---------------------------------------------------------------- light, fire and sky

def card_of_light(name, x, y, z, size, make, tall=1.0, spin=0.0):
    """A soft picture of light that always faces the lens. make(n, uv, r) gives (colour, strength)."""
    m, n = E.new(name); uv = n.n("SeparateXYZ", [n.n("TexCoord").outputs["Object"]]).outputs; r = n.v("LENGTH", n.n("CombineXYZ", [uv[0], uv[1], 0.0]))
    c, k = make(n, uv, r); n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("AddShader", [n.n("BsdfTransparent"), n.n("Emission", [c, k])]))
    o = E.mesh(name, np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], float), np.array([[0, 1, 2, 3]])); o.data.materials.append(m); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    M = NOW["data"][:, :16].reshape(-1, 4, 4).transpose(0, 2, 1); at = np.broadcast_to(np.array([x, y, z], float), (NOW["n"], 3)) if np.ndim(x) == 0 else np.stack([x, y, z], 1)

    def go(f):
        f = min(f, NOW["n"] - 1); R = Matrix((C @ M[f]).tolist()).to_3x3().to_4x4(); p = at[f]
        o.matrix_world = Matrix.Translation((p[0], -p[2], p[1])) @ R @ Matrix.Rotation(spin, 4, "Z") @ Matrix.Diagonal((size, size * tall, size, 1))
    E.EACH.append(go)
    return o


def level(keys):
    """A strength that changes slowly over the shot, as a node value. keys: [(share, value), ...]"""
    def f(n):
        v = n.n("Value"); at, a = [k for k, _ in keys], [b for _, b in keys]
        E.EACH.append(lambda fr: setattr(v.outputs[0], "default_value", float(A.smooth_keys(at, a, np.array([fr / max(NOW["n"] - 1, 1)]))[0])))
        return v.outputs[0]
    return f


def lantern(x, z, y, power, colour="#ffb070", size=0.3):
    """A lamp out of the picture, at height y above the floor it stands on."""
    lamp(x, ground(x, z) + y, z, power, colour, size)


def burst(x=0, z=0, y=5, size=10, colour="#fff3d8", keys=((0, 0), (0.6, 1)), power=6.0, lamp_=20000, floor=None):
    """A slow swell of light: never a flash. It thins out just above the ground, so that no hard line shows where the light meets the floor."""
    v = level(keys); h = (ground(x, z) if floor is None else floor) + y; soft = min(0.22 * size, 1.4, y * 0.9)
    card_of_light("burst", x, h, z, size, lambda n, uv, r: (n.mix(n.step(0.0, 0.5, r), (1, 0.98, 0.92), rgb(colour)), n.m("MULTIPLY", n.m("MULTIPLY", n.m("MULTIPLY", n.m("POWER", n.step(1.0, 0.0, r), 2.6), n.step(-y / size, (soft - y) / size, uv[1])), power), v(n))))
    li = lamp(x, h, z, 0, colour, size * 0.12); at, a = [k for k, _ in keys], [b for _, b in keys]
    E.EACH.append(lambda f: setattr(li, "energy", lamp_ * float(A.smooth_keys(at, a, np.array([f / max(NOW["n"] - 1, 1)]))[0])))


def whiteout(keys=((0.7, 0), (1, 1)), colour="#ffffff", power=1.0):
    """The whole picture goes slowly to white (or another colour)."""
    m, n = E.new("whiteout"); v = level(keys)(n); n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("MixShader", [v, n.n("BsdfTransparent"), n.n("Emission", [rgb(colour), power * 6])]))
    o = E.mesh("whiteout", np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], float), np.array([[0, 1, 2, 3]])); o.data.materials.append(m); o.parent = bpy.context.scene.camera; o.location = (0, 0, -0.08); o.scale = (0.2, 0.2, 1); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


def beams(spots, colour="#bfe4ff", r=1.3, high=400, keys=((0, 0), (0.3, 1)), power=1.3, lamp_=2500):
    """Columns of light from the sky. spots: x, z[, when it comes, as a share of the shot]."""
    for i, (x, z, *late) in enumerate(spots):
        d = late[0] if late else 0.0; ks = [(min(1, a + d), b) for a, b in keys]; ks = ks if ks[0][0] > 0 else ks; v = level(ks)
        m, n = E.new(f"beam{i}"); o_ = n.n("TexCoord").outputs["Object"]; lw = n.n("LayerWeight", {"Blend": 0.5}).outputs["Facing"]
        f = n.noise(n.v("ADD", n.v("MULTIPLY", o_, (1.5, 1.5, 0.10)), n.n("CombineXYZ", [0.0, 0.0, n.m("MULTIPLY", clock(n), -0.7)])), 1.0, 5.0, 0.6)
        k = n.m("MULTIPLY", n.m("MULTIPLY", n.m("POWER", n.m("SUBTRACT", 1.0, lw), 2.2), n.m("ADD", 0.4, n.m("MULTIPLY", f, 1.2))), n.m("MULTIPLY", v(n), power))
        n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("AddShader", [n.n("BsdfTransparent"), n.n("Emission", [rgb(colour), k])]))
        q = ruins.Parts(); ring(q, 0, 0, 0, high, r, r * 1.3, 40, cap=False); o = solid(f"beam{i}", q, m, True); o.location = (x, -z, g(x, z)); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        li = lamp(x, g(x, z) + 3.0, z, 0, colour, 0.8); at, a = [q_ for q_, _ in ks], [b for _, b in ks]
        E.EACH.append(lambda fr, li=li, at=at, a=a: setattr(li, "energy", lamp_ * float(A.smooth_keys(at, a, np.array([fr / max(NOW["n"] - 1, 1)]))[0])))


def ray(a, b, colour="#ffd27a", r=0.12, keys=((0, 0), (0.2, 1)), power=9.0, lamp_=3000, floor=None, nose=0.08):
    """A beam between two places (x, height, z), thick with light, with a glow where it lands. nose: the share of its length over which it widens from its source."""
    y0 = (lambda p: ground(p[0], p[2])) if floor is None else (lambda p: floor); a, b = np.array([a[0], a[1] + y0(a), a[2]], float), np.array([b[0], b[1] + y0(b), b[2]], float); v = level(keys); t = np.linspace(0, 1, 40)[:, None]
    for i, (w, p_) in enumerate(((r * 0.35, power * 2.2), (r, power * 0.35), (r * 2.6, power * 0.05))):
        m, n = E.new(f"ray{i}"); lw = n.n("LayerWeight", {"Blend": 0.5}).outputs["Facing"]; f = n.noise(n.v("ADD", n.n("NewGeometry").outputs["Position"], n.times((1.0, 0.7, 0.3), n.m("MULTIPLY", clock(n), 6.0))), 0.8 / max(r, 0.05), 4.0, 0.6)
        n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("AddShader", [n.n("BsdfTransparent"), n.n("Emission", [n.mix(0.65 if i == 0 else 0.0, rgb(colour), (1, 1, 1)), n.m("MULTIPLY", n.m("MULTIPLY", n.m("POWER", n.m("SUBTRACT", 1.0, lw), 1.5), n.m("ADD", 0.5, f)), n.m("MULTIPLY", v(n), p_))])]))
        o = tube(f"ray{i}", a + (b - a) * t, w * np.sin(np.pi / 2 * np.clip(t[:, 0] / max(nose, 1e-6), 0.06, 1.0)) * np.sin(np.pi / 2 * np.clip((1 - t[:, 0]) / 0.16, 0.05, 1.0)), m, 20); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    for p, k in ((a + (b - a) * 0.96, 1.0), (a + (b - a) * 0.04, 0.4)):
        li = lamp(p[0], p[1], p[2], 0, colour, 0.5); at, s = [q for q, _ in keys], [q for _, q in keys]
        E.EACH.append(lambda fr, li=li, k=k: setattr(li, "energy", lamp_ * k * float(A.smooth_keys(at, s, np.array([fr / max(NOW["n"] - 1, 1)]))[0])))


def phoenix(x=0, z=0, y=4, size=9, keys=((0, 0.4), (0.5, 1)), power=5.0, back=1.2):
    """A great bird of fire that opens its wings behind somebody. Our own shape, made of moving flame."""
    def make(n, uv, r):
        t = clock(n); ax = n.m("ABSOLUTE", uv[0]); w = n.v("ADD", n.n("CombineXYZ", [uv[0], n.m("SUBTRACT", uv[1], n.m("MULTIPLY", t, 0.55)), n.m("MULTIPLY", t, 0.2)]), (0, 0, 0)); f = n.noise(w, 2.6, 7.0, 0.62)
        # wings: a raised arc from the shoulders out and up; body: a drop; head: a small disc above
        arc = n.m("SUBTRACT", n.m("MULTIPLY", n.m("POWER", ax, 0.55), 0.92), n.m("ADD", 0.20, n.m("MULTIPLY", n.m("POWER", ax, 3.0), 0.22))); under = n.m("SUBTRACT", arc, uv[1])
        feather = n.m("ADD", 0.62, n.m("MULTIPLY", n.m("ABSOLUTE", n.m("SINE", n.m("ADD", n.m("MULTIPLY", ax, 21.0), n.m("MULTIPLY", uv[1], 5.0)))), 0.38)); deep = n.m("MULTIPLY", n.m("MULTIPLY", n.m("POWER", n.m("MAXIMUM", n.m("SUBTRACT", 1.0, ax), 0.0), 0.75), 0.85), feather)  # long feathers near the body, none at the tips
        wing = n.m("MULTIPLY", n.m("MULTIPLY", n.step(-0.06, 0.03, under), n.m("SUBTRACT", 1.0, n.step(0.15, 1.0, n.m("DIVIDE", under, n.m("ADD", deep, 0.03))))), n.step(1.0, 0.80, ax))
        core = n.step(0.36, 0.05, n.v("LENGTH", n.n("CombineXYZ", [n.m("MULTIPLY", uv[0], 1.6), n.m("MULTIPLY", n.m("ADD", uv[1], 0.22), 0.55), 0.0]))); head = n.step(0.20, 0.05, n.v("LENGTH", n.n("CombineXYZ", [n.m("MULTIPLY", uv[0], 2.2), n.m("MULTIPLY", n.m("SUBTRACT", uv[1], 0.06), 0.75), 0.0])))
        s = n.m("MAXIMUM", n.m("MAXIMUM", wing, core), head); k = n.step(0.42, 1.05, n.m("ADD", n.m("MULTIPLY", s, 0.95), n.m("MULTIPLY", n.m("SUBTRACT", f, 0.5), 1.3)))
        return n.ramp(k, [(0.0, (0.30, 0.02, 0.0)), (0.45, (1.0, 0.30, 0.04)), (1.0, (1.0, 0.80, 0.38))]), n.m("MULTIPLY", n.m("MULTIPLY", n.m("POWER", k, 1.4), power), level(keys)(n))
    card_of_light("phoenix", x, g(x, z) + y, z - back, size, make, 0.85)
    li = lamp(x, g(x, z) + y, z + 0.8, 0, "#ff8a3c", 1.2); at, a = [q for q, _ in keys], [q for _, q in keys]
    E.EACH.append(lambda f: setattr(li, "energy", 700 * size * float(A.smooth_keys(at, a, np.array([f / max(NOW["n"] - 1, 1)]))[0])))


def flames_on(i=0, size=1.0, power=5.0, colour=(1.0, 0.42, 0.10), high=1.0):
    """Fire that clings to one of the actors and moves with them. i: their number."""
    names, M = NOW["acted"][i]; P = M[:, names.index("chest"), :3, 3]
    def make(n, uv, r):
        t = clock(n); f = n.noise(n.n("CombineXYZ", [n.m("MULTIPLY", uv[0], 1.4), n.m("SUBTRACT", n.m("MULTIPLY", uv[1], 0.9), n.m("MULTIPLY", t, 1.3)), n.m("MULTIPLY", t, 0.3)]), 1.9, 6.0, 0.62)
        s = n.step(1.0, 0.15, n.v("LENGTH", n.n("CombineXYZ", [n.m("MULTIPLY", uv[0], 1.5), n.m("ADD", n.m("MULTIPLY", uv[1], 0.85), 0.12), 0.0]))); k = n.step(0.45, 1.05, n.m("ADD", n.m("MULTIPLY", s, 0.95), n.m("MULTIPLY", n.m("SUBTRACT", f, 0.5), 1.5)))
        return n.ramp(k, [(0.0, (0.3, 0.02, 0.0)), (0.5, tuple(colour)), (1.0, (1.0, 0.82, 0.45))]), n.m("MULTIPLY", n.m("POWER", k, 1.5), power)
    card_of_light("flames", P[:, 0], P[:, 1] + 0.12 * size, P[:, 2], 1.35 * size, make, high)
    li = lamp(0, 0, 0, 500 * size * size, "#ff8a3c", 0.4 * size); o = next(q for q in bpy.data.objects if q.data == li); people.keys(o, "location", np.column_stack([P[:, 0], -P[:, 2] - 0.5, P[:, 1]]))


def earth(x=0, y=900, z=-900, r=700, tilt=0.3, glow=1.0, turn=0.0, light=(0.4, 0.5, 0.75), red=0.0, move=None, crack=0.0, day=1.0):
    """The Earth from outside: seas, land, clouds and a thin bright edge of air. Our own painting, no photograph. light: where its sun stands."""
    m, n = E.new("earth"); o = n.n("TexCoord").outputs["Object"]; N = n.n("NewGeometry").outputs["Normal"]; d = n.v("NORMALIZE", o)
    c1, c2 = n.noise(d, 1.55, 12.0, 0.58), n.noise(d, 5.0, 10.0, 0.62); land = n.step(0.515, 0.535, n.m("ADD", n.m("MULTIPLY", c1, 0.86), n.m("MULTIPLY", c2, 0.14))); s = n.n("SeparateXYZ", [d]).outputs; pole = n.m("ABSOLUTE", s[2])
    green = n.ramp(n.noise(d, 3.1, 10.0, 0.62), [(0.36, "#24401e"), (0.50, "#4c5a2c"), (0.62, "#a38a5a")]); sea = n.mix(n.step(0.43, 0.53, c1), (0.004, 0.018, 0.055), (0.010, 0.060, 0.11)); c = n.mix(land, sea, green); c = n.mix(n.step(0.84, 0.92, n.m("ADD", pole, n.m("MULTIPLY", c2, 0.08))), c, (0.75, 0.80, 0.85))
    w = n.v("ADD", d, n.times(n.n("TexNoise", {"Vector": d, "Scale": 2.6, "Detail": 6.0}).outputs[1], 0.35)); cl = n.m("MULTIPLY", n.step(0.50, 0.70, n.noise(n.v("MULTIPLY", w, (1, 1, 1.9)), 3.4, 12.0, 0.62)), 0.92); c = n.mix(cl, c, (0.80, 0.82, 0.85))
    L = np.array([light[0], -light[2], light[1]], float); L /= np.linalg.norm(L); lit = n.m("MULTIPLY", n.step(-0.12, 0.45, n.v("DOT_PRODUCT", N, tuple(L))), 1.0); lw = n.n("LayerWeight", {"Blend": 0.5}).outputs["Facing"]
    c = n.times(c, n.m("ADD", 0.05, n.m("MULTIPLY", lit, 1.5 * day))); air = n.times((0.16, 0.38, 1.0), n.m("MULTIPLY", n.m("POWER", lw, 3.2), n.m("ADD", 0.08, n.m("MULTIPLY", lit, 1.6))))
    c = n.v("ADD", c, air)
    if red:
        c = n.mix(red, c, n.v("MULTIPLY", c, (2.2, 0.45, 0.25)))
    if crack:  # it breaks open: seams of fire, growing over the shot
        v = n.n("TexVoronoi", {"Vector": n.v("ADD", n.times(d, 2.2), n.times(n.n("TexNoise", {"Vector": d, "Scale": 4.0, "Detail": 6.0}).outputs[1], 0.7)), "Scale": 1.0}, feature="DISTANCE_TO_EDGE").outputs[0]; k = level(((0, 0.0), (0.55, 0.35), (1, 1.0)))(n)
        c = n.v("ADD", c, n.times((1.0, 0.32, 0.06), n.m("MULTIPLY", n.step(n.m("MULTIPLY", k, 0.16 * crack), 0.0, v), n.m("MULTIPLY", k, 5.0))))
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("Emission", [c, glow]))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=160, ring_count=80); e = bpy.context.object; e.data.shade_smooth(); e.data.materials.append(m); e.visible_shadow = e.visible_diffuse = False
    if move and len(move[0]) == 2:  # [(share of the shot, metres to the east), ...]
        fr = np.linspace(0, 1, NOW["n"]); Q = np.stack([x + A.smooth_keys([a for a, _ in move], [b for _, b in move], fr), np.full(NOW["n"], float(y)), np.full(NOW["n"], float(z))], 1)
    else:
        P = np.array([(x, y, z), move or (x, y, z)], float); fr = np.linspace(0, 1, NOW["n"])[:, None]; Q = P[0] * (1 - fr) + P[1] * fr
    people.keys(e, "location", np.stack([Q[:, 0], -Q[:, 2], Q[:, 1]], 1)); e.scale = (r, r, r)
    people.keys(e, "rotation_euler", np.stack([np.full(NOW["n"], tilt), np.zeros(NOW["n"]), turn + np.arange(NOW["n"]) / NOW["fps"] * 0.004], 1))
    return e


def heaven(low="#e8762c", high="#fff6ea", mid=0.25, power=1.0, stars=0, r=2400, dark=None):
    """Another sky, all round: from one colour below to another above. stars: how many points of light."""
    m, n = E.new("heaven"); o = n.v("NORMALIZE", n.n("TexCoord").outputs["Object"]); s = n.n("SeparateXYZ", [o]).outputs; f = n.noise(o, 1.6, 8.0, 0.6); u = n.m("ADD", n.m("MULTIPLY", s[2], 0.5), n.m("ADD", 0.5, n.m("MULTIPLY", n.m("SUBTRACT", f, 0.5), 0.55)))
    c = n.ramp(u, [(max(0, mid - 0.18), low), (min(1, mid + 0.40), high)])
    if stars:
        v = n.n("TexVoronoi", {"Vector": o, "Scale": stars}); bright = n.n("SeparateColor", [v.outputs[1]]).outputs; k = n.m("MULTIPLY", n.step(0.055, 0.0, v.outputs[0]), n.m("MULTIPLY", n.m("POWER", bright[0], 5.0), 14.0)); c = n.v("ADD", c, n.times(n.mix(bright[1], (1.0, 0.86, 0.70), (0.72, 0.84, 1.0)), k))
        band_ = n.m("MULTIPLY", n.step(0.55, 0.0, n.m("ABSOLUTE", n.v("DOT_PRODUCT", o, (0.5, 0.3, 0.81)))), n.m("POWER", n.noise(o, 3.2, 10.0, 0.68), 3.0)); c = n.v("ADD", c, n.times((0.34, 0.32, 0.42), n.m("MULTIPLY", band_, 0.5)))
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("Emission", [c, power]))
    e = NOW["eye"].mean(0); bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=64, ring_count=32, location=(e[0], -e[2], e[1])); q = bpy.context.object; q.data.shade_smooth(); q.data.materials.append(m); q.visible_shadow = False


def nowhere(colour="#0b0910", rough=0.62, r=160):
    """A dark still floor without an end, for places that are no place."""
    noland(); y = g(0, 0); bpy.ops.mesh.primitive_circle_add(vertices=128, radius=r, fill_type="NGON", location=(0, 0, y)); bpy.context.object.data.materials.append(plain("nowhere", colour, rough)); NOW["floor"] = y


def noland():
    """Nothing below: for rooms that fly and people who fall through light."""
    for o in bpy.data.objects:
        if o.name.split(".")[0] in ("land", "ground") or o.name.startswith(("stones", "many")):
            o.hide_render = True


# ---------------------------------------------------------------- ships

def panels(name="hull", colour="#50565c", rough=0.42, size=(2.4, 1.3), glow=None, metal=0.75):
    """Plates of a ship's skin: joints, small differences between plates, soot in the seams."""
    m, n = E.new(name); o = n.n("TexCoord").outputs["Object"]; s = n.n("SeparateXYZ", [o]).outputs; b = n.n("TexBrick", {"Vector": n.n("CombineXYZ", [s[1], n.m("ADD", s[2], n.m("MULTIPLY", s[0], 0.6)), 0.0]), "Color1": (0.3, 0.3, 0.3, 1), "Color2": (0.8, 0.8, 0.8, 1), "Mortar": (0, 0, 0, 1), "Scale": 1.0, "Mortar Size": 0.018, "Mortar Smooth": 0.2, "Brick Width": size[0], "Row Height": size[1]})
    t = n.n("SeparateColor", [b.outputs[0]]).outputs[0]; d = n.noise(o, 0.6, 9.0, 0.66); f = n.noise(o, 9.0, 7.0, 0.7); c = n.times(rgb(colour), n.m("ADD", 0.35, n.m("ADD", n.m("MULTIPLY", t, 0.5), n.m("MULTIPLY", d, 0.7)))); c = n.mix(n.m("MULTIPLY", b.outputs[1], 0.85), c, (0.01, 0.01, 0.011)); c = n.mix(n.m("MULTIPLY", n.step(0.52, 0.70, d), 0.45), c, (0.05, 0.042, 0.035))
    p = n.n("BsdfPrincipled"); n.put(p.inputs["Base Color"], c); p.inputs["Metallic"].default_value = metal; n.put(p.inputs["Roughness"], n.m("ADD", rough - 0.15, n.m("ADD", n.m("MULTIPLY", f, 0.2), n.m("MULTIPLY", t, 0.15)))); n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.7, "Distance": 0.03, "Height": n.m("SUBTRACT", n.m("MULTIPLY", f, 0.15), b.outputs[1])}))
    S.finish(n, p)
    return m


def shell(t, wide=7.5, high=4.6):
    """The raft's outline at t along its length: half its width, height above and depth below its middle."""
    e = np.clip(1 - np.abs(2 * t - 1) ** 2.6, 0, 1) ** 0.5
    return wide * e * (0.75 + 0.25 * np.sin(np.pi * t**0.8)), high * e**0.9, 2.6 * e**0.8


def hull(q, t0, t1, long_=46, n=40, m=44, jag=0, seed=1):
    """A part of the raft's skin, from t0 to t1 of its length. jag: how ragged its broken end is."""
    rng = np.random.default_rng(seed); a = np.linspace(0, 2 * np.pi, m, endpoint=False); rough_ = rng.uniform(-1, 1, m); rough_ = (rough_ + np.roll(rough_, 1)) * 0.5; P = []
    for i, t in enumerate(np.linspace(t0, t1, n)):
        k = np.full(m, t) + (rough_ * jag / long_ * (i / (n - 1)) ** 6 if jag > 0 else rough_ * -jag / long_ * (1 - i / (n - 1)) ** 6 if jag < 0 else 0); w, h, d = shell(k); c, s = np.cos(a), np.sin(a); sq = lambda v: np.sign(v) * np.abs(v) ** 0.72
        P.append(np.stack([w * sq(c), np.where(s > 0, h, d) * sq(s), (k - 0.5) * long_], 1))
    F = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(n - 1) for j in range(m)]; q.add(np.vstack(P), F, (0, 0.5, 0))


def raft(x=0, z=0, y=3.0, a=0.0, k=1.0, door=True, path=None, torn=None, engine=0.0, lit=1.0, open_=1.0, floor=None, old=0.0, name="raft"):
    """The life raft: a long smooth hull of dark plates, our own design. path: [(share, x, height, z, turn, nose up)]. torn: [(share, metres)] the nose part drifts away. door: an opening in its side with light inside."""
    n = NOW["n"]; skin = panels(f"{name} hull", "#565b60" if not old else "#4f4a42", 0.40 + 0.3 * old); dark, glow = plain("raft inside", "#15171a", 0.7, 0.4), K.light("raft light", "#ffdba6", 3.2 * lit); cut = 0.60
    obs, nose = [], []
    q = ruins.Parts(); hull(q, 0.0, cut if torn else 1.0, jag=2.2 if torn else 0)
    V, F, T = q.done()
    if door:  # leave out the skin where the door is
        c = V[F].mean(1); keep = ~((c[:, 0] > 0) & (np.abs(c[:, 2] + 2.0) < 2.1) & (c[:, 1] > -2.0) & (c[:, 1] < 1.9)); q = ruins.Parts(); q.add(V, F[keep], (0, 0.5, 0))
    obs.append(solid(f"{name} body", q, skin, True))
    if torn:
        q = ruins.Parts(); hull(q, cut, 1.0, jag=-2.2); nose.append(solid(f"{name} nose", q, skin, True)); edge_ = K.light("torn edge", "#ffb066", 5.0)
        for s_, bag, sg in ((cut - 0.012, obs, 1), (cut + 0.012, nose, -1)):
            w, h, d = shell(np.array([s_])); a_ = np.linspace(0, 2 * np.pi, 40); rng = np.random.default_rng(4); bag.append(tube("edge", np.stack([w * 0.9 * np.cos(a_), np.where(np.sin(a_) > 0, h, d) * 0.9 * np.sin(a_), (s_ - 0.5) * 46 + rng.uniform(-0.5, 0.5, 40)], 1), 0.10, edge_, 8))
            q = ruins.Parts(); ring(q, 0, 0, -0.1, 0.1, 0.0, 1.0, 40); o = solid("broken inside", q, dark); o.data.transform(Matrix.Translation((0, -(s_ - 0.5 - 0.02 * sg) * 46, 0)) @ Matrix.Diagonal((float(w[0]) * 0.95, 1, float(h[0]) * 0.85, 1)) @ Matrix.Rotation(math.pi / 2, 4, "X")); bag.append(o)
    if door:
        q = ruins.Parts(); w = 6.3; ruins.box(q, (1.0, -2.0, -4.3), (w, -1.9, 0.3), (0, 0.5, 0)); ruins.box(q, (1.0, 1.9, -4.3), (w, 2.0, 0.3), (0, 0.5, 0)); ruins.box(q, (0.9, -2.0, -4.3), (1.0, 2.0, 0.3), (0, 0.5, 0)); ruins.box(q, (1.0, -2.0, -4.3), (w, 2.0, -4.2), (0, 0.5, 0)); ruins.box(q, (1.0, -2.0, 0.2), (w, 2.0, 0.3), (0, 0.5, 0)); obs.append(solid("lock", q, dark))
        q = ruins.Parts(); ruins.box(q, (1.02, 1.2, -3.8), (1.1, 1.35, -0.2), (0, 0, 0)); ruins.box(q, (2.0, 1.86, -3.6), (5.8, 1.9, -3.3), (0, 0, 0)); ruins.box(q, (2.0, 1.86, -0.7), (5.8, 1.9, -0.4), (0, 0, 0)); obs.append(solid("lock light", q, glow))
        q = ruins.Parts(); m_ = 12; P = np.array([[6.2 + 5.2 * i / m_, -2.0 - (y + 0.15 - 2.0) * (i / m_), u] for i in range(m_ + 1) for u in (-3.9, -0.1)]); P = np.vstack([P, P - [0, 0.14, 0]]); s_ = 2 * (m_ + 1)
        q.add(P, [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(m_)] + [[s_ + 2 * i, s_ + 2 * i + 2, s_ + 2 * i + 3, s_ + 2 * i + 1] for i in range(m_)] + [[2 * i, 2 * i + 2, s_ + 2 * i + 2, s_ + 2 * i] for i in range(m_)] + [[2 * i + 1, s_ + 2 * i + 1, s_ + 2 * i + 3, 2 * i + 3] for i in range(m_)], (0, 0.5, 0)); obs.append(solid("ramp", q, panels("ramp", "#454a4e", 0.6, (0.8, 0.5))))
        li = lamp(0, 0, 0, 420 * lit * k * k, "#ffdba6", 0.6); o = next(b for b in bpy.data.objects if b.data == li); o.location = (3.4, 2.0, 0.9); obs.append(o)
    q = ruins.Parts(); rng = np.random.default_rng(7)
    for s in (-1, 1):  # a row of small windows
        for t in np.linspace(0.16, 0.84, 24):
            if door and s > 0 and abs((t - 0.5) * 46 + 2) < 3.4 or torn and t > cut:
                continue
            w, h, d = shell(np.array([t])); u = 0.30; v_ = float(w[0]) * math.cos(math.asin(min(1, (u) ** (1 / 0.72)))) ** 0.72 + 0.02; ruins.box(q, (s * v_ - 0.05, h[0] * u - 0.16, (t - 0.5) * 46 - 0.42), (s * v_ + 0.05, h[0] * u + 0.16, (t - 0.5) * 46 + 0.42), (0, 0, 0))
    obs.append(solid("raft windows", q, K.light("raft window", "#ffe2b8", 2.4 * lit)))
    if engine:
        for s in (-1, 1):
            q = ruins.Parts(); ring(q, 0, 0, 0, 0.5, 1.15, 1.25, 30); o = solid("engine", q, K.light("engine", "#9fd4ff", 14.0 * engine)); o.data.transform(Matrix.Translation((s * 3.2, 21.0, -0.2)) @ Matrix.Rotation(-math.pi / 2, 4, "X")); obs.append(o)
        li = lamp(0, 0, 0, 30000 * engine * k * k, "#9fd4ff", 1.6); o = next(b for b in bpy.data.objects if b.data == li); o.location = (0, 23.5, 0); obs.append(o)
    t = np.arange(n) / max(n - 1, 1)
    base = (lambda x_, z_: g(x_, z_)) if floor is None else (lambda x_, z_: floor)
    if path:
        P = np.stack([A.smooth_keys([p[0] for p in path], [(tuple(p) + (0,) * (6 - len(p)))[i] for p in path], t) for i in range(1, 6)], 1)
    else:
        P = np.tile([x, base(x, z) + y, z, a, 0.0], (n, 1)).astype(float)
    M = np.array([np.array(Matrix.Translation((p[0], p[1], p[2])) @ Matrix.Rotation(p[3], 4, "Y") @ Matrix.Rotation(-p[4], 4, "X") @ Matrix.Scale(k, 4)) for p in P])

    def fix(o, L):
        l, q_, z_ = people.parts(np.array([C @ m @ CI for m in L]))
        if o.location.length > 0:  # lamps carry their own place
            v = np.array(o.location); l = np.array([(C @ m @ CI @ np.append(v, 1))[:3] for m in L])
        o.rotation_mode = "QUATERNION"
        for p_, v in (("location", l), ("rotation_quaternion", q_), ("scale", z_)):
            people.keys(o, p_, v)
    for o in obs:
        fix(o, M)
    if torn:
        d = A.smooth_keys([p[0] for p in torn], [p[1] for p in torn], t); L = np.array([m @ np.array(Matrix.Translation((0.35 * u, 0.30 * u, u)) @ Matrix.Rotation(-0.010 * u, 4, "X") @ Matrix.Rotation(0.012 * u, 4, "Y")) for m, u in zip(M, d)])
        for o in nose:
            fix(o, L)
    NOW["raft"] = M


def inside(x=0, z=0, long_=16, wide=3.4, high=3.3, hatch=((0, 0),), out="#bcd8ff", power=5.0, warm="#ffd9a6", seats=True, lit=1.0, floor=0.06, broken=False):
    """A room in the raft, seen down its length toward -z: ribs, light strips, benches, and a hatch at the end. hatch: [(share, 0 open to 1 shut)]."""
    y = g(x, z) + floor; q, d, l = ruins.Parts(), ruins.Parts(), ruins.Parts(); e = z - long_ / 2; s1 = z + long_ / 2 + 5
    ruins.box(q, (x - wide - 0.6, y - 0.4, e), (x + wide + 0.6, y, s1), (0, 0.5, 0))
    prof = [(-1.0, 0.0), (-1.06, 0.45), (-0.98, 0.78), (-0.72, 1.0), (0.72, 1.0), (0.98, 0.78), (1.06, 0.45), (1.0, 0.0)]
    P = np.array([[x + a * wide, y + b * high, c] for c in (e, s1) for a, b in prof]); m = len(prof); q.add(P, [[i, i + 1, m + i + 1, m + i] for i in range(m - 1)] + [[i, m + i, m + i + 1, i + 1] for i in range(m - 1)], (0, 0.5, 0))
    for c in np.arange(e + 0.3, s1, 1.7):  # ribs
        for (a, b), (a2, b2) in zip(prof[:-1], prof[1:]):
            p0, p1 = np.array([x + a * wide, y + b * high]), np.array([x + a2 * wide, y + b2 * high]); c0 = np.array([x, y + high * 0.5]); i0, i1 = p0 + (c0 - p0) * 0.085, p1 + (c0 - p1) * 0.085
            V = np.array([[*p0, c - 0.13], [*p1, c - 0.13], [*i1, c - 0.13], [*i0, c - 0.13], [*p0, c + 0.13], [*p1, c + 0.13], [*i1, c + 0.13], [*i0, c + 0.13]]); d.add(V, [[0, 1, 2, 3], [7, 6, 5, 4], [3, 2, 6, 7]], (0, 0.5, 0))
        for s in (-1, 1):
            ruins.box(l, (x + s * wide * 0.66 - 0.05, y + high * 0.985, c + 0.5), (x + s * wide * 0.66 + 0.05, y + high * 0.999, c + 1.2), (0, 0, 0))
            if seats and abs(c - z) < long_:
                ruins.box(d, (x + s * (wide - 0.55) - 0.35, y, c + 0.28), (x + s * (wide - 0.55) + 0.35, y + 0.46, c + 1.42), (0, 0.5, 0)); ruins.box(d, (x + s * (wide - 0.12) - 0.10, y + 0.46, c + 0.28), (x + s * (wide - 0.12) + 0.10, y + 1.5, c + 1.42), (0, 0.5, 0))
        lamp(x, y + high * 0.9, c + 0.8, 26 * lit, warm, 0.5) if int((c - e) / 1.7) % 2 == 0 else None
    solid("cabin", q, panels("cabin", "#6b7075", 0.5, (1.7, 0.8), metal=0.5)); solid("ribs", d, panels("ribs", "#3b3f44", 0.5, (0.9, 0.5), metal=0.6)); solid("strips", l, K.light("strip", warm, 7.0 * lit))
    # the end wall with its round hatch, and the light behind it
    R, cy = 1.25, y + 1.32; n_ = 48; a = np.linspace(0, 2 * np.pi, n_, endpoint=False); w = ruins.Parts(); far = np.stack([x + 1.09 * wide * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.5, y + high * 0.5 + high * 0.55 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.5, np.full(n_, e)], 1); near = np.stack([x + R * np.cos(a), cy + R * np.sin(a), np.full(n_, e)], 1); i = np.arange(n_); j = (i + 1) % n_
    w.add(np.vstack([far, near]), [[a_, b_, n_ + b_, n_ + a_] for a_, b_ in zip(i, j)], (0, 0.5, 0)); solid("end wall", w, panels("cabin wall", "#5d6267", 0.5, (1.2, 0.8), metal=0.5)); tube("hatch rim", np.stack([x + R * np.cos(np.append(a, a[0])), cy + R * np.sin(np.append(a, a[0])), np.full(n_ + 1, e + 0.03)], 1), 0.09, panels("rim", "#2f3338", 0.4))
    o = E.mesh("outside", np.array([[x - 9, -(e - 6), y - 6], [x + 9, -(e - 6), y - 6], [x + 9, -(e - 6), y + 10], [x - 9, -(e - 6), y + 10]], float), np.array([[0, 1, 2, 3]]), smooth=False); o.data.materials.append(K.light("outside light", out, power)); li = lamp(x, cy, e - 1.0, 900 * power / 5, out, 1.0)
    door = ruins.Parts(); ring(door, 0, 0, 0, 0.22, R * 1.02, R * 0.98, 48); ring(door, 0, 0, 0.22, 0.30, 0.35, 0.33, 24); o = solid("hatch", door, panels("hatch", "#4a4f55", 0.4, (0.8, 0.6))); o.data.transform(Matrix.Rotation(-math.pi / 2, 4, "X")); at, v = [p for p, _ in hatch], [p for _, p in hatch]; k = A.smooth_keys(at, v, np.arange(NOW["n"]) / max(NOW["n"] - 1, 1)); people.keys(o, "location", np.stack([x + 2.7 * (1 - k), np.full(len(k), -(e + 0.12)), np.full(len(k), cy)], 1))
    E.EACH.append(lambda f: setattr(li, "energy", 900 * power / 5 * (1 - float(k[min(f, len(k) - 1)])) ** 1.5))
    NOW["floor"] = y


def warships(spots, colour="#3d4147", glow="#ff7a3a", drift=(0, 0, 6), k=1.0):
    """Heavy ships of the other world's fleet: long blunt hulls with towers under and over. spots: x, height, z, turn, size."""
    q, l = ruins.Parts(), ruins.Parts(); rng = np.random.default_rng(3)
    P = np.array([[-6, -3, -40], [6, -3, -40], [9, 2, -30], [-9, 2, -30], [-7, 5, -38], [7, 5, -38], [-10, -4, 30], [10, -4, 30], [14, 2, 34], [-14, 2, 34], [-10, 7, 32], [10, 7, 32]], float)
    q.add(P, [[0, 1, 7, 6], [1, 2, 8, 7], [2, 5, 11, 8], [5, 4, 10, 11], [4, 3, 9, 10], [3, 0, 6, 9], [6, 7, 8, 9], [9, 8, 11, 10], [1, 0, 3, 2], [2, 3, 4, 5]], (0, 0.5, 0))
    for i in range(46):
        c, w, h, d = rng.uniform(-28, 28), rng.uniform(1.0, 3.6), rng.uniform(1.0, 4.5), rng.uniform(1.5, 6); u = rng.uniform(-7, 7) * (0.7 + c / 90); top = rng.random() < 0.65; y = 5.0 if top else -4.0; ruins.box(q, (u - w, y - (0.4 if top else h), c - d), (u + w, y + (h if top else 0.6), c + d), (0, 0.5, 0))
    for i in range(70):
        c = rng.uniform(-30, 30); s = rng.choice([-1, 1]); u = s * (9.6 + (c + 40) / 74 * 3.6); y = rng.uniform(-0.5, 1.6); ruins.box(l, (u - 0.25, y, c - 0.3), (u + 0.25, y + 0.35, c + 0.3), (0, 0, 0))
    for u in (-6, 0, 6):
        ring(l, u, 0, 0, 0.01, 0.01, 0.01, 8); ruins.box(l, (u - 1.8, -1.5, 33.6), (u + 1.8, 3.2, 34.4), (0, 0, 0))
    a, b = solid("warship", q, panels("warship", colour, 0.55, (3.0, 1.6))), solid("warship lights", l, K.light("warship light", glow, 9.0)); n = NOW["n"]
    for i, (x, y, z, t, s) in enumerate(spots):
        for o in (a, b):
            c_ = o.copy(); bpy.context.collection.objects.link(c_); v = np.arange(n) / NOW["fps"]; d = np.array([math.sin(t) * drift[2], drift[1], math.cos(t) * drift[2]]) * -1; people.keys(c_, "location", np.stack([x + d[0] * v, -(z + d[2] * v), y + d[1] * v], 1)); c_.rotation_euler = (0, 0, t); c_.scale = (s * k,) * 3
    a.hide_render = b.hide_render = True


def warbarge(x=0, y=60, z=-80, a=0.0, k=1.0, path=None, fire=0.0):
    """The Maestro's flying ship: an iron-bound hull like an upturned ribcage, great tusks at its bow, chains and torn banners. Our own shape."""
    iron, wood, ivory = panels("barge iron", "#4a4038", 0.62, (1.6, 1.0)), K.planks("#5a4330", "barge wood"), plain("tusk", "#c9b894", 0.5, bump=0.8, scale=0.6, vary=0.5); obs = []; q = ruins.Parts(); n, m = 34, 26; V = []
    for i in range(n):
        t = i / (n - 1); w = 13 * np.sin(np.pi * (0.12 + 0.80 * t)) ** 0.7; h = 11 * (1 - 0.25 * np.sin(np.pi * t)); b = np.linspace(-1.25, 1.25, m); V.append(np.stack([w * np.sin(b), h * 0.9 - h * np.cos(b * 0.92) * 1.15 + 3.4 * (2 * t - 1) ** 2, np.full(m, (t - 0.5) * 78)], 1))
    q.add(np.vstack(V), [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(n - 1) for j in range(m - 1)] + [[i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1] for i in range(n - 1) for j in range(m - 1)], (0, 0.5, 0)); obs.append(solid("barge", q, wood))
    q = ruins.Parts(); ruins.box(q, (-10.5, 7.0, -30), (10.5, 7.8, 32), (0, 0.5, 0)); ruins.box(q, (-7, 7.8, -30), (7, 17, -14), (0, 0.5, 0)); ruins.box(q, (-4.5, 17, -28), (4.5, 23, -17), (0, 0.5, 0)); obs.append(solid("barge deck", q, iron))
    for i in range(2, n - 1, 3):
        P = V[i] * [1.02, 1.0, 1.0] - [0, 0.12, 0]; obs.append(tube(f"rib{i}", P, 0.5, iron, 8))
    s_ = np.linspace(0, 1, 26)
    for s in (-1, 1):
        for j, (w, l, up) in enumerate(((5.0, 30, 9), (9.5, 24, 16))):
            obs.append(tube(f"tusk{s}{j}", np.stack([s * (w + 4.0 * np.sin(s_ * 2.4)), 2.0 + 3 * j + up * s_**2, 33 + l * np.sin(s_ * 1.5)], 1), 1.7 * (1 - s_**1.6 * 0.95) + 0.05, ivory, 16))
        q = ruins.Parts(); ring(q, 0, 0, 0, 1.0, 2.6, 3.0, 26); o = solid(f"engine{s}", q, K.light("barge fire", "#ff7a2e", 8.0)); o.data.transform(Matrix.Translation((s * 6.0, 39.0, 6.0)) @ Matrix.Rotation(-math.pi / 2, 4, "X")); obs.append(o)
    n_ = NOW["n"]; t = np.arange(n_) / max(n_ - 1, 1); P = np.stack([A.smooth_keys([p[0] for p in path], [(tuple(p) + (0,) * (7 - len(p)))[i] for p in path], t) for i in range(1, 7)], 1) if path else np.tile([x, y, z, a, 0, 0], (n_, 1)).astype(float)
    M = np.array([C @ np.array(Matrix.Translation((p[0], p[1], p[2])) @ Matrix.Rotation(p[3], 4, "Y") @ Matrix.Rotation(p[4], 4, "X") @ Matrix.Rotation(p[5], 4, "Z") @ Matrix.Scale(k, 4)) @ CI for p in P]); l, r, s = people.parts(M)
    for o in obs:
        o.rotation_mode = "QUATERNION"
        for p_, v in (("location", l), ("rotation_quaternion", r), ("scale", s)):
            people.keys(o, p_, v)


# ---------------------------------------------------------------- places

def bark():
    return bpy.data.materials.get("root bark") or K.stone("root bark", "#6a5542", "#1d1611", (400, 400), 0.0, 1.8, 0.95, 0.10, 0.9)


def roots(x=0, z=0, r=26, high=24, n=26, seed=3, open_=0.9, thick=1.5, back=True, hollow=True):
    """Roots of the world tree that come down all round a hall and close over it. open_: half the gap toward the south, in radians. hollow: the dark inside of the trunk behind them, with one opening high up."""
    rng = np.random.default_rng(seed); P, F = [], []; y = g(x, z)
    for i in range(n):
        a = -math.pi / 2 + (rng.uniform(-1, 1) if i % 2 else (i / n * 2 - 1)) * (math.pi - open_) + 0.0; a = -a if False else a; d = r * rng.uniform(0.86, 1.25); b = np.array([x + math.cos(a) * d, -(z + math.sin(a) * d), y - 1.5]); k = thick * rng.uniform(0.6, 1.7); t_ = np.array([x + math.cos(a) * r * rng.uniform(0.0, 0.35), -(z + math.sin(a) * r * rng.uniform(0.0, 0.35)), y + high * rng.uniform(0.95, 1.35)])
        e = K.branch(P, None, F, b, t_, k * 1.25, k * 0.75, 16, (math.cos(a) * r * 0.42, -math.sin(a) * r * 0.42, high * 0.24))
        for _ in range(3):  # thinner ones that split off
            u = rng.uniform(0.15, 0.7); s = b * (1 - u) + t_ * u + np.array([math.cos(a) * r * 0.42, -math.sin(a) * r * 0.42, high * 0.24]) * math.sin(math.pi * u); a2 = a + rng.normal(0, 0.55); f = np.array([x + math.cos(a2) * r * rng.uniform(0.75, 1.3), -(z + math.sin(a2) * r * rng.uniform(0.75, 1.3)), y - 1.0]); K.branch(P, None, F, s, f, k * 0.42, k * 0.2, 9, rng.normal(0, 1.8, 3))
    for i in range(int(n * 0.9)):  # the ceiling
        a, b = rng.uniform(0, 6.283, 2); K.branch(P, None, F, [x + math.cos(a) * r, -(z + math.sin(a) * r), y + high * rng.uniform(0.85, 1.2)], [x + math.cos(b) * r, -(z + math.sin(b) * r), y + high * rng.uniform(0.9, 1.25)], thick * rng.uniform(0.7, 1.5), thick * 0.6, 12, (0, 0, high * 0.25))
    o = E.mesh("roots", np.vstack(P), np.vstack(F)); o.data.materials.append(bark())
    if hollow:
        m, q = 150, 60; A_, U = np.meshgrid(np.linspace(0, 2 * np.pi, m, endpoint=False), np.linspace(0, 1, q)); w = 1 + 0.05 * np.sin(A_ * 9 + 3 * np.sin(U * 4)) + 0.03 * np.sin(A_ * 23 + 5 * U) + 0.02 * np.sin(A_ * 41 + 9 * U)
        R_ = r * 1.45 * w * np.cos(U * 1.28) ** 0.55; H_ = -1.5 + high * 1.75 * np.sin(U * 1.28) / math.sin(1.28); G = np.stack([x + np.cos(A_) * R_, -(z + np.sin(A_) * R_), y + H_], -1).reshape(-1, 3)
        o = E.mesh("trunk", G, K.D.grid(q, m, True)); o.data.materials.append(bark())


def seat(x=0, z=0, up=1.6, steps=5, wide=1.0, a=0.0):
    """Doom's throne on its steps: plain cut stone with roots grown round it. Sit there with y = floor + up + 0.02."""
    y = g(x, z); q = ruins.Parts(); m = K.stone("throne stone", "#77716a", "#2b2826", (2.4, 1.2), 0.01, 0.7, 0.6, 0.02, 0.4)
    for i in range(steps):
        h = up * (i + 1) / steps; w = (6.5 - 0.75 * i) * wide; ruins.box(q, (x - w, y - 0.5, z - 6.5), (x + w, y + h, z + 4.6 - 0.62 * i), (0, 0.5, 0))
    h = y + up; ruins.box(q, (x - 0.62, h, z - 0.72), (x + 0.62, h + 0.50, z + 0.08), (0, 0.5, 0)); ruins.box(q, (x - 0.86, h, z - 1.15), (x + 0.86, h + 2.9, z - 0.70), (0, 0.5, 0))
    for s in (-1, 1):
        ruins.box(q, (x + s * 0.74 - 0.14, h, z - 0.72), (x + s * 0.74 + 0.14, h + 0.80, z + 0.12), (0, 0.5, 0)); ruins.box(q, (x + s * 0.80 - 0.16, h + 2.6, z - 1.2), (x + s * 0.80 + 0.16, h + 3.7, z - 0.66), (0, 0.5, 0))
    solid("throne", q, m); P, F, rng = [], [], np.random.default_rng(6)
    for i in range(16):
        s = rng.choice([-1, 1]); p = [x + s * rng.uniform(1.0, 1.8), -(z - rng.uniform(0.9, 1.8)), h - 0.4]; e = [x + rng.uniform(-1.6, 1.6), -(z - rng.uniform(1.1, 2.0)), h + rng.uniform(3.0, 9.0)]; K.branch(P, None, F, p, e, rng.uniform(0.10, 0.26), rng.uniform(0.05, 0.14), 10, (s * rng.uniform(0.2, 1.4), 0.2, 0))
    o = E.mesh("throne roots", np.vstack(P), np.vstack(F)); o.data.materials.append(bark()); NOW["seat"] = h


def paving(x=0, z=0, w=40, d=40, light="#7d766c", dark="#37332f", size=(1.8, 1.8), up=0.05, wet=0.55, name="paving"):
    """A stone floor."""
    q = ruins.Parts(); y = g(x, z); ruins.box(q, (x - w, y - 1.2, z - d), (x + w, y + up, z + d), (0, 0.5, 0)); m, n = E.new(name); p_ = n.n("NewGeometry").outputs["Position"]; s = n.n("SeparateXYZ", [p_]).outputs
    b = n.n("TexBrick", {"Vector": n.n("CombineXYZ", [s[0], s[1], 0.0]), "Color1": (0.25, 0.25, 0.25, 1), "Color2": (0.85, 0.85, 0.85, 1), "Mortar": (0, 0, 0, 1), "Scale": 1.0, "Mortar Size": 0.012, "Mortar Smooth": 0.3, "Brick Width": size[0], "Row Height": size[1]}); t = n.n("SeparateColor", [b.outputs[0]]).outputs[0]
    a, f = n.noise(p_, 0.5, 9.0, 0.66), n.noise(p_, 7.0, 8.0, 0.7); c = n.ramp(n.m("ADD", n.m("MULTIPLY", t, 0.34), n.m("ADD", n.m("MULTIPLY", a, 0.42), n.m("MULTIPLY", f, 0.24))), [(0.28, dark), (0.70, light)]); c = n.mix(n.m("MULTIPLY", b.outputs[1], 0.85), c, n.times(c, 0.2))
    p = n.n("BsdfPrincipled"); n.put(p.inputs["Base Color"], c); n.put(p.inputs["Roughness"], n.m("SUBTRACT", 0.80, n.m("MULTIPLY", n.step(0.40, 0.62, a), wet))); n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.6, "Distance": 0.012, "Height": n.m("ADD", n.m("MULTIPLY", f, 0.6), n.m("SUBTRACT", n.m("MULTIPLY", t, 0.3), b.outputs[1]))})); S.finish(n, p); solid(name, q, m); NOW.setdefault("floor", y + up)


def braziers(spots, power=420, size=0.5, colour=(1.0, 0.42, 0.10)):
    """Iron bowls on stands with fire in them. spots: x, z."""
    q = ruins.Parts()
    for x, z in spots:
        y = g(x, z); ring(q, x, z, y, y + 1.05, 0.05, 0.05, 12); ring(q, x, z, y, y + 0.06, 0.30, 0.26, 20); ring(q, x, z, y + 1.02, y + 1.30, 0.14, 0.40, 24, cap=False); ring(q, x, z, y + 1.12, y + 1.20, 0.05, 0.31, 24)
    solid("braziers", q, plain("brazier", "#2a2624", 0.5, 0.9)); K.fires([(x, z, 1.18, size) for x, z in spots], power, colour=colour)


def balcony(x=0, z=0, w=9, d=5, up=40.0, rail=True, light="#8d8577", dark="#4a443d"):
    """A terrace high on a castle: floor at height up above the ground under it, a stone rail toward the north."""
    y = g(x, z) + up; q = ruins.Parts(); ruins.box(q, (x - w, y - 2.0, z - d), (x + w, y, z + d + 14), (0, 0.5, 0))
    if rail:
        ruins.box(q, (x - w, y + 0.92, z - d), (x + w, y + 1.10, z - d + 0.42), (0, 0.5, 0)); ruins.box(q, (x - w, y, z - d + 0.02), (x + w, y + 0.14, z - d + 0.40), (0, 0.5, 0))
        for u in np.arange(x - w + 0.3, x + w, 0.55):
            ring(q, u, z - d + 0.21, y + 0.12, y + 0.94, 0.10, 0.08, 14)
        for u in (x - w + 0.3, x + w - 0.3):
            ruins.box(q, (u - 0.35, y, z - d - 0.05), (u + 0.35, y + 1.5, z - d + 0.60), (0, 0.5, 0))
    solid("balcony", q, K.stone("balcony", light, dark, (1.6, 0.8), 0.012, 0.8, 0.8, 0.02, 0.5)); NOW["floor"] = y


def colossus(spots, colour="#4a443c"):
    """Fallen beings of stone, as big as hills: only a face or a hand shows. spots: what (face, hand, both), x, z, turn, size, how deep the feet are, lean back, side."""
    for what, x, z, a, k, deep, back, side in spots:
        src = body("strange", 60); n = NOW["n"]; T = np.array(Matrix.Translation((x, g(x, z) - deep, z)) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Rotation(-back, 4, "X") @ Matrix.Rotation(side, 4, "Z") @ Matrix.Scale(k, 4)); pose = {"face": "stand", "hand": dict(A.POSES["raise"], Rc=0.25, Rw=(-25, 0, 0)), "both": dict(A.POSES["halt"], Rc=0.1)}[what]
        names, M = A.play(src["rest"], [(0, pose)], 2, 24, place=np.repeat(T[None], 2, 0), alive=0, blink=False); M = np.repeat(M[:1], n, 0); obs = people.act(src, dict(model="strange", bones=names), M, np.ones(n))
        for o in obs[1:3]:
            o.hide_render = False; o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(rock(colour, k * 0.6))
        for o in obs[3:]:
            o.hide_render = True


def dig(x=0, z=0, r=30, lamps_=6, planks_=True):
    """Work at the bottom of a pit: poles, planks, rope, lamps on stands."""
    q, l = ruins.Parts(), ruins.Parts(); rng = np.random.default_rng(5); y = g(x, z)
    for i in range(lamps_):
        a = 6.283 * i / lamps_ + 0.5; u, v = x + math.cos(a) * r * 0.62, z + math.sin(a) * r * 0.62; h = g(u, v)
        if np.linalg.norm(NOW["eye"][:, [0, 2]] - [u, v], axis=1).min() < 5.5:
            continue  # it would swing right past the lens
        ring(q, u, v, h, h + 3.1, 0.05, 0.05, 10); ruins.box(q, (u - 0.5, h + 3.0, v - 0.08), (u + 0.5, h + 3.35, v + 0.08), (0, 0.5, 0)); ruins.box(l, (u - 0.44, h + 3.05, v + 0.08), (u + 0.44, h + 3.30, v + 0.10), (0, 0, 0)); lamp(u, h + 3.1, v + 0.3, 900, "#ffd9a6", 0.35)
    for i in range(26 if planks_ else 0):
        a, d = rng.uniform(0, 6.283), r * rng.uniform(0.3, 0.9); u, v = x + math.cos(a) * d, z + math.sin(a) * d; h = g(u, v); w = rng.uniform(1.0, 2.6); ruins.box(q, (u - w, h + 0.02, v - 0.14), (u + w, h + 0.08, v + 0.14), (0, 0.5, 0))
    solid("scaffold", q, K.planks("#6d5a42", "scaffold")); solid("work lamps", l, K.light("work lamp", "#ffe6bd", 16.0))


def bright(x=0, z=0, y=0.0, n=26, seed=4, r=26, floor=6.0):
    """The Molecule Man's bright and empty place: orange fading to white, and steps of stone that hang in the air."""
    noland(); heaven("#e2691f", "#fff4e6", 0.34, 1.05); q, rng = ruins.Parts(), np.random.default_rng(seed); b = g(x, z) + y; ring(q, x, z, b - 0.55, b, floor, floor, 60); ring(q, x, z, b - 2.6, b - 0.55, floor * 0.35, floor * 0.92, 60)
    for i in range(n):
        a = i * 0.62 + rng.uniform(-0.2, 0.2); d = floor + 1.6 + i * 0.75; h = b - 2 + 0.62 * i + rng.uniform(-0.6, 0.6); u, v = x + math.cos(a) * d, z - 2 + math.sin(a) * d; w, t = rng.uniform(1.2, 2.4), rng.uniform(0.35, 0.7)
        if np.linalg.norm(NOW["eye"] - [u, h, v], axis=1).min() < 4.0:
            continue
        ruins.box(q, (u - w, h - t, v - w * 0.7), (u + w, h, v + w * 0.7), (0, 0.5, 0))
    solid("steps", q, K.stone("pale stone", "#d9c2a4", "#8c6a4a", (400, 400), 0.0, 1.0, 0.85, 0.05, 0.2)); lamp(x, b + 14, z + 8, 9000, "#fff0dc", 6.0); lamp(x - 8, b + 3, z + 10, 2600, "#ffb678", 4.0); NOW["floor"] = b


def lab(x=0, z=0, colour="#7fc4ff", tables=((-3.2, -2.0, 0.3), (3.4, -2.6, -0.3)), screens=((-4.8, -5.2, 0.35), (0.0, -6.4, 0.0), (4.9, -5.0, -0.35)), warm="#ffcf96", seed=2):
    """A workshop: benches with tools and jars, displays on stands, cables. tables and screens: x, z, turn."""
    q, d, s_ = ruins.Parts(), ruins.Parts(), []; rng = np.random.default_rng(seed); glass = K.light("jar", colour, 3.0); jars = ruins.Parts()
    for tx, tz, a in tables:
        M = np.array(Matrix.Translation((x + tx, ground(x + tx, z + tz), z + tz)) @ Matrix.Rotation(a, 4, "Y")); p = ruins.Parts(); ruins.box(p, (-1.3, 0.86, -0.5), (1.3, 0.94, 0.5), (0, 0.5, 0))
        for u in (-1.2, 1.2):
            for v in (-0.42, 0.42):
                ruins.box(p, (u - 0.04, 0, v - 0.04), (u + 0.04, 0.88, v + 0.04), (0, 0.5, 0))
        for i in range(11):
            u, v, w, h = rng.uniform(-1.1, 1.1), rng.uniform(-0.38, 0.38), rng.uniform(0.03, 0.13), rng.uniform(0.04, 0.32); ruins.box(p, (u - w, 0.94, v - w * 0.7), (u + w, 0.94 + h, v + w * 0.7), (0, 0.5, 0))
        V, F, T = p.done(); q.add((np.column_stack([V, np.ones(len(V))]) @ M.T)[:, :3], F, (0, 0.5, 0))
        for i in range(4):
            u = M @ np.array([rng.uniform(-1.0, 1.0), 0.94, rng.uniform(-0.3, 0.3), 1]); ring(jars, u[0], u[2], u[1], u[1] + rng.uniform(0.12, 0.28), 0.045, 0.045, 14)
    for i, (sx, sz, a) in enumerate(screens):
        h = ground(x + sx, z + sz); p = ruins.Parts(); ruins.box(p, (-1.05, 0, -0.02), (1.05, 1.25, 0.02), (0, 0, 0)); o = solid(f"screen{i}", p, screen(colour, 2.6, i + 2)); o.location, o.rotation_euler = (x + sx, -(z + sz), h + 1.25), (0, 0, a); lamp(x + sx + math.sin(a) * 0.8, h + 1.9, z + sz + math.cos(a) * 0.8, 60, colour, 0.8)
        ring(d, x + sx - 0.9 * math.cos(a), z + sz + 0.9 * math.sin(a), h, h + 1.3, 0.035, 0.035, 10); ring(d, x + sx + 0.9 * math.cos(a), z + sz - 0.9 * math.sin(a), h, h + 1.3, 0.035, 0.035, 10)
    for i in range(9):  # cables on the floor
        t = np.linspace(0, 1, 30); a, b = rng.uniform(-6, 6, 2), rng.uniform(-6, 2, 2); P = np.stack([x + a[0] + (a[1] - a[0]) * t + 0.5 * np.sin(t * 7 + i), 0 * t, z + b[0] + (b[1] - b[0]) * t + 0.5 * np.cos(t * 6 + i)], 1); P[:, 1] = [ground(u, v) + 0.03 for u, _, v in P]; tube(f"cable{i}", P, 0.022, plain("cable", "#17181a", 0.6), 8)
    solid("benches", q, plain("bench", "#5a5650", 0.6, 0.5)); solid("stands", d, plain("stand", "#2b2d30", 0.5, 0.8)); solid("jars", jars, glass); lamp(x, ground(x, z) + 4.2, z - 1, 190, warm, 1.2)


def skyroom(x=0, z=0, r=8.0, high=4.2, colour="#8fd0ff", up=200.0, table=True, sky=None):
    """A round flying laboratory with a ring of tall windows; clouds outside. Its floor is at height up."""
    y = g(x, z) + up; q, d, l = ruins.Parts(), ruins.Parts(), ruins.Parts(); ring(q, x, z, y - 0.6, y, r * 1.05, r * 1.05, 64); ring(q, x, z, y + high, y + high + 0.5, r * 1.06, r * 1.06, 64); ring(q, x, z, y + high - 0.001, y + high, 0.0, r * 1.05, 64)
    for a in np.linspace(0, 2 * np.pi, 21)[:-1]:
        c, s = math.cos(a), math.sin(a); p0 = np.array([x + c * r, z + s * r]); ring(d, p0[0], p0[1], y, y + high, 0.14, 0.14, 12)
        if np.linalg.norm(NOW["eye"].mean(0)[[0, 2]] - p0) > 3:
            ring(l, x + c * r * 0.93, z + s * r * 0.93, y + high - 0.10, y + high - 0.03, 0.16, 0.16, 14)
    ring(d, x, z, y, y + 0.85, r * 1.02, r * 1.02, 64, cap=False)
    if table:
        ring(d, x, z - 1.2, y, y + 0.90, 0.9, 1.25, 48); m, n = E.new("map of light"); o_ = n.n("TexCoord").outputs["Object"]; v = n.n("TexVoronoi", {"Vector": n.v("ADD", o_, n.n("CombineXYZ", [0.0, 0.0, n.m("MULTIPLY", clock(n), 0.05)])), "Scale": 9.0}); k = n.m("ADD", n.step(0.14, 0.0, v.outputs[0]), 0.05); n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("AddShader", [n.n("BsdfTransparent"), n.n("Emission", [rgb(colour), n.m("MULTIPLY", k, 2.2)])]))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.62, segments=48, ring_count=24, location=(x, -(z - 1.2), y + 1.75)); o = bpy.context.object; o.data.materials.append(m); o.visible_shadow = False; people.keys(o, "rotation_euler", np.stack([np.zeros(NOW["n"]), np.zeros(NOW["n"]), np.arange(NOW["n"]) * 0.004], 1)); lamp(x, y + 1.7, z - 1.2, 130, colour, 0.5)
    solid("room", q, panels("room", "#6f757b", 0.45, (1.4, 1.4), metal=0.5)); solid("posts", d, panels("posts", "#3f454b", 0.4, (0.8, 0.8))); solid("spots", l, K.light("spot", "#fff0dc", 12.0)); lamp(x, y + high - 0.5, z, 260, "#fff0dc", 1.0); NOW["floor"] = y


def gate(x=0, z=0, r=1.7, a=0.0, colour="#ffc861", keys=((0, 0), (0.3, 1)), power=3.0, up=0.0, lamp_=2600):
    """A golden gate: a ring of light with another place behind it."""
    y = g(x, z) + up + r * 0.98; t = np.linspace(0, 2 * np.pi, 80); R = np.array(Matrix.Rotation(a, 3, "Y")); v = level(keys)
    m, n = E.new("gate rim"); f = n.noise(n.v("ADD", n.n("NewGeometry").outputs["Position"], n.n("CombineXYZ", [0.0, 0.0, n.m("MULTIPLY", clock(n), 1.2)])), 3.0, 5.0, 0.6); n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("MixShader", [n.step(0.0, 0.25, v(n)), n.n("BsdfTransparent"), n.n("Emission", [rgb(colour), n.m("MULTIPLY", n.m("MULTIPLY", n.m("ADD", 0.4, f), 12.0), v(n))])]))
    P = np.stack([r * np.cos(t), r * np.sin(t), 0 * t], 1) @ R.T + [x, y, z]; tube("gate rim", P, 0.05 * r / 1.7, m)
    m, n = E.new("gate light"); o_ = n.n("TexCoord").outputs["Object"]; s = n.n("SeparateXYZ", [o_]).outputs; rr = n.v("LENGTH", n.n("CombineXYZ", [s[0], s[2], 0.0])); f = n.noise(n.v("ADD", n.times(o_, 1.3), n.n("CombineXYZ", [0.0, n.m("MULTIPLY", clock(n), 0.4), 0.0])), 1.2, 7.0, 0.62); k = n.m("ADD", n.m("MULTIPLY", n.step(0.3 * r, r, rr), 0.75), n.m("MULTIPLY", n.step(0.35, 0.8, f), 0.7))
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("MixShader", [n.m("MULTIPLY", v(n), 0.88), n.n("BsdfTransparent"), n.n("Emission", [n.mix(k, (1.0, 0.86, 0.55), rgb(colour)), n.m("MULTIPLY", k, power)])]))
    q = np.vstack([[0, 0, 0], np.stack([r * np.cos(t), 0 * t, r * np.sin(t)], 1)]); o = E.mesh("gate", q, np.array([[0, i, i + 1, i + 1] for i in range(1, 80)])[:, [0, 1, 2, 2]], smooth=False) if False else E.mesh("gate", q, np.array([[0, i, i + 1] for i in range(1, 80)]), smooth=False); o.data.materials.append(m); o.location, o.rotation_euler = (x, -z, y), (0, 0, a); o.visible_shadow = False
    li = lamp(x + math.sin(a) * 0.6, y, z + math.cos(a) * 0.6, 0, colour, 0.9); at, s_ = [p for p, _ in keys], [p for _, p in keys]; E.EACH.append(lambda fr: setattr(li, "energy", lamp_ * float(A.smooth_keys(at, s_, np.array([fr / max(NOW["n"] - 1, 1)]))[0])))


def coffin(x=0, z=0, a=0.0, up=0.0):
    """A closed stone tomb on two steps, with candles round it."""
    y = g(x, z) + up; q, l = ruins.Parts(), ruins.Parts(); ruins.box(q, (-1.0, 0, -1.9), (1.0, 0.16, 1.9), (0, 0.5, 0)); ruins.box(q, (-0.8, 0.16, -1.6), (0.8, 0.30, 1.6), (0, 0.5, 0)); ruins.box(q, (-0.52, 0.30, -1.2), (0.52, 0.95, 1.2), (0, 0.5, 0)); ruins.box(q, (-0.60, 0.95, -1.28), (0.60, 1.08, 1.28), (0, 0.5, 0)); o = solid("tomb", q, K.stone("tomb", "#a39c90", "#5b554d", (400, 400), 0.0, 0.5, 0.5, 0.01, 0.3)); o.location, o.rotation_euler = (x, -z, y), (0, 0, a); spots = [(s * 1.5, t) for s in (-1, 1) for t in np.linspace(-1.7, 1.7, 6)]; w = ruins.Parts(); rng = np.random.default_rng(3)
    for u, v in spots:
        px, pz = x + u * math.cos(a) + v * math.sin(a), z - u * math.sin(a) + v * math.cos(a); h = rng.uniform(0.25, 0.7); ring(w, px, pz, y, y + h, 0.04, 0.035, 12); ring(l, px, pz, y + h + 0.01, y + h + 0.075, 0.014, 0.002, 8)
    solid("candles", w, plain("wax", "#d8cba6", 0.5, vary=0.2)); solid("candle flames", l, K.light("candle flame", "#ffc070", 30.0)); lamp(x, y + 1.0, z + 2.2, 45, "#ffb45e", 0.6); lamp(x, y + 1.0, z - 2.2, 45, "#ffb45e", 0.6)


def strand(points, r=0.006, colour="#dfe6ea"):
    """A thread of web, pulled tight. points: (x, height above ground, z) from and to."""
    for i, (a, b) in enumerate(points):
        t = np.linspace(0, 1, 12)[:, None]; a, b = np.array(a, float), np.array(b, float); tube(f"web{i}", a + (b - a) * t - np.array([0, 1, 0]) * 0.02 * np.sin(np.pi * t), r, plain("web", colour, 0.3, vary=0.1), 6)


def web_from(i=0, hand="handR", to=(0, 80, 0)):
    """A thread from an actor's hand to a fixed place, frame by frame."""
    names, M = NOW["acted"][i]; P = M[:, names.index(hand), :3, 3]; o = people.curves(f"web{i}", np.zeros((1, 2, 3)), np.full(1, 0.012), np.ones((1, 3)), taper=1.0); o.data.materials.append(K.light("web", "#e9eef2", 0.9)); T = np.array(to, float)
    E.EACH.append(lambda f: (o.data.attributes["position"].data.foreach_set("vector", np.array([[P[min(f, len(P) - 1)][0], -P[min(f, len(P) - 1)][2], P[min(f, len(P) - 1)][1]], [T[0], -T[2], T[1]]], np.float32).ravel()), o.data.update_tag()))


def giant_ben(x=0, z=0, a=0.0, k=26.0, walk=True, take=None, speed=0.35, start=0.0, sink=0.0, colour="#b5652c", fall_=None):
    """Ben Grimm as tall as a tower: the Shield film's giant, in orange stone. fall_: (from which share of the picture he goes down on his back, how far in radians)."""
    J, names = (K.D.walker("river_path", 0, NOW["n"], speed, 0, 0, 0, 1.0) if walk else K.D.still(*K.POSES[take or "stand"], NOW["n"])); J = np.asarray(J).copy()
    p = J[0, names.index("hips"), :3, 3].copy(); J[:, :, 0, 3] -= p[0]; J[:, :, 2, 3] -= p[2]; low = J[0, :, 1, 3].min(); J[:, :, 1, 3] -= low - 0.10
    if fall_:
        s = np.clip((np.linspace(0, 1, len(J)) - fall_[0]) / (1 - fall_[0]), 0, 1) ** 2.2; J = np.array([np.array(Matrix.Rotation(-fall_[1] * float(v), 4, "X")) for v in s])[:, None] @ J
    M = np.array(Matrix.Translation((x, g(x, z) - sink, z)) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Scale(k / 2.45, 4)); m = W.slab("ben", "rest", 14.0, 0.35); tint_(m, colour); W.giant(M @ J, names, m, 2)


def tint_(m, colour):
    """Turns grey stone to another colour."""
    n = S.Net(m.node_tree, clear=False); p = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); l = p.inputs["Base Color"].links
    if l:
        s = l[0].from_socket; g_ = n.v("DOT_PRODUCT", s, (0.2126, 0.7152, 0.0722)); n.put(p.inputs["Base Color"], n.v("MULTIPLY", n.times(rgb(colour), 3.6), n.n("CombineXYZ", [g_, g_, g_])))


def crowd(models, n=60, x=0, z=0, wide=20, deep=20, a=0.0, gap=1.1, p=("ready", "swing_up", "guard", "weight"), k=(0.94, 1.06), hold_=None, seed=4, clear=(), up=0.0, move=0.0, kinds=6, lane=0.0, jitter=0.25, air=False, high=(0, 0), face=None, land=False):
    """Many of the cast's own bodies, for armies of Thors, soldiers of the barons or statues. A few are acted, the rest are copies in other places, each turned a little.
    move: metres a second they walk toward a. lane: half the width of a free lane in the middle. high: heights, for people in the air."""
    GROUND_ = g if land else ground; rng = np.random.default_rng(seed); f, s = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)]); P = []; eye = NOW["eye"][:, [0, 2]]
    for _ in range(n * 40):
        q = np.array([x, z]) + s * rng.uniform(-wide, wide) + f * rng.uniform(-deep, deep)
        if abs((q - [x, z]) @ s) < lane or any(math.hypot(q[0] - u, q[1] - v) < r for u, v, r in clear) or any((q[0] - u[0]) ** 2 + (q[1] - u[1]) ** 2 < gap**2 for u in P) or (np.linalg.norm(q + f * np.linspace(0, move * NOW["n"] / NOW["fps"], 12)[:, None] - eye[np.linspace(0, len(eye) - 1, 12).astype(int)], axis=1).min() < 2.4 and not high[1] > 6):
            continue
        P.append(q)
        if len(P) >= n:
            break
    first = P[:kinds]; who = []
    for i, m in enumerate(models * (kinds // len(models) + 1)):
        if i >= min(kinds, len(P)):
            break
        who.append((m, p[i % len(p)]))
    N, sec = NOW["n"], np.arange(NOW["n"]) / NOW["fps"]; near = min((np.linalg.norm(eye - q, axis=1).min() for q in P), default=99)
    for i, (m, pose) in enumerate(who):
        mine = P[i :: len(who)]; src = body(m, near); names, M = A.play(src["rest"], [(0, pose)] if not isinstance(pose, list) else pose, N, NOW["fps"], seed=seed + i, walk=move / 1.0 if move and not air else None, air=air); obs = []
        for j, q in enumerate(mine):
            y = up + (rng.uniform(*high) if high[1] else 0); t = a + rng.normal(0, jitter) if face is None else math.atan2(face[0] - q[0], face[1] - q[1]) + rng.normal(0, 0.12); c = rng.uniform(*k)
            if j == 0:
                T = np.array([np.array(Matrix.Translation((q[0] + f[0] * move * u, GROUND_(q[0] + f[0] * move * u, q[1] + f[1] * move * u) + y, q[1] + f[1] * move * u)) @ Matrix.Rotation(t, 4, "Y") @ Matrix.Scale(c, 4)) for u in sec]); obs = people.act(src, dict(model=m, bones=names), T[:, None] @ M, np.ones(N)); base = T[0]; things_ = []
                for o in obs:
                    o.hide_render = False
                if hold_:
                    was = set(bpy.data.objects); hold(hold_[0], (T[:, None] @ M)[:, names.index(hold_[1])], src["rest"][hold_[1]], **(hold_[2] if len(hold_) > 2 else {})); things_ = [o for o in bpy.data.objects if o not in was]
                group = bpy.data.collections.new(f"crowd{seed}{i}")
                for o in obs[1:] + things_:
                    if o.type != "LIGHT":
                        group.objects.link(o)
            else:
                T = np.array(Matrix.Translation((q[0], GROUND_(*q) + y, q[1])) @ Matrix.Rotation(t, 4, "Y") @ Matrix.Scale(c, 4)); L = C @ T @ np.linalg.inv(base) @ CI
                e = bpy.data.objects.new(f"copy{seed}{i}{j}", None); e.instance_type, e.instance_collection = "COLLECTION", group; bpy.context.collection.objects.link(e); e.matrix_world = Matrix(L.tolist())
    B.log(len(P), "in the crowd,", len(who), "acted")


# ---------------------------------------------------------------- things of single scenes

def moved(before, path):
    """Moves everything built since `before` as one. path: [(share, dx, up, dz, turn, nose up, roll)], turning round the middle of the scene."""
    n = NOW["n"]; t = np.arange(n) / max(n - 1, 1); P = np.stack([A.smooth_keys([p[0] for p in path], [(tuple(p) + (0,) * (7 - len(p)))[i] for p in path], t) for i in range(1, 7)], 1)
    for o in [o for o in bpy.data.objects if o not in before and o.parent is None and o.type in ("MESH", "LIGHT", "CURVES")]:
        W0 = np.array(o.matrix_world if any(abs(v) > 1e-9 for v in (*o.location, *o.rotation_euler)) or tuple(o.scale) != (1, 1, 1) else Matrix.Identity(4))
        M = np.array([C @ np.array(Matrix.Translation((p[0], p[1], p[2])) @ Matrix.Rotation(p[3], 4, "Y") @ Matrix.Rotation(p[4], 4, "X") @ Matrix.Rotation(p[5], 4, "Z")) @ CI @ W0 for p in P]); l, q, s = people.parts(M); o.rotation_mode = "QUATERNION"
        for p_, v in (("location", l), ("rotation_quaternion", q), ("scale", s)):
            people.keys(o, p_, v)


def moving(parts, path, about=(0, 0, 0)):
    """Other parts of a picture that travel together: a castle that floats, a tower that falls. about: the place they turn round."""
    was = set(bpy.data.objects)
    for name, kw in parts:
        (getattr(K, name, None) or globals()[name])(**kw)
    bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o not in was and o.parent is None and o.type in ("MESH", "LIGHT", "CURVES")]:
        o.matrix_world = Matrix.Translation((-about[0], about[2], -about[1])) @ o.matrix_world
    bpy.context.view_layer.update()
    moved(was, [(p[0], p[1] + about[0], p[2] + about[1], p[3] + about[2], *p[4:]) for p in path])


def volley(shots, size=1.15):
    """Spears that fly. shots: from (x, height, z), to (x, height, z), when they leave and when they land, as shares of the picture."""
    n = NOW["n"]; t = np.arange(n) / max(n - 1, 1)
    for a, b, t0, t1 in shots:
        a, b = np.array(a, float), np.array(b, float); a[1] += ground(a[0], a[2]); b[1] += ground(b[0], b[2]); obs = spear(size=size); u = np.clip((t - t0) / max(t1 - t0, 1e-3), 0, 1); P = a + (b - a) * u[:, None]; P[:, 1] += 0.25 * np.sin(np.pi * u); d = (b - a) / np.linalg.norm(b - a)
        s = np.cross([0, 1, 0], d); s /= np.linalg.norm(s) + 1e-9; R = np.eye(4); R[:3, 0], R[:3, 1], R[:3, 2] = s, d, np.cross(s, d); M = np.array([C @ (np.array(Matrix.Translation(tuple(p))) @ R) @ CI for p in P]); l, q, z = people.parts(M)
        for o in obs:
            o.rotation_mode = "QUATERNION"; people.keys(o, "location", l); people.keys(o, "rotation_quaternion", q); people.keys(o, "scale", z); people.keys(o, "hide_render", (t < t0).astype(float), single=True)


def temple(x=0, z=0, r=11, high=8, light="#e4e0d6", dark="#8a8578", door=True):
    """A white dome on a ring of columns, steps all round."""
    y = g(x, z); q = ruins.Parts()
    for i in range(4):
        ring(q, x, z, y - 1, y + 0.35 * (i + 1), r * 1.28 - i * 0.55, r * 1.28 - i * 0.55, 72)
    b = y + 1.4
    for a in np.linspace(0, 2 * np.pi, 19)[:-1]:
        if not (door and abs(math.sin(a) - 1) < 0.02):
            ring(q, x + math.cos(a) * r, z + math.sin(a) * r, b, b + high * 0.62, 0.52, 0.44, 24); ring(q, x + math.cos(a) * r, z + math.sin(a) * r, b + high * 0.60, b + high * 0.66, 0.62, 0.72, 24)
    ring(q, x, z, b + high * 0.66, b + high * 0.80, r * 1.09, r * 1.11, 72); ring(q, x, z, b, b + high * 0.66, r * 0.72, r * 0.72, 72, cap=False); t = np.linspace(0, np.pi / 2, 22)
    for u, v in zip(t[:-1], t[1:]):
        ring(q, x, z, b + high * 0.80 + r * 0.86 * math.sin(u), b + high * 0.80 + r * 0.86 * math.sin(v), r * 1.0 * math.cos(u), max(r * math.cos(v), 0.02), 96, cap=False)
    solid("temple", q, K.stone("temple", light, dark, (2.6, 1.3), 0.012, 0.6, 0.6, 0.02, 0.4))


def tanks(spots, colour="#7fe0c4", high=2.7, r=0.72, up=None):
    """Tall glass cylinders with something floating inside, lit from below. spots: x, z."""
    metal, glow = panels("tank metal", "#4d545a", 0.4, (0.6, 0.4)), K.light("tank light", colour, 5.0); q, l = ruins.Parts(), ruins.Parts(); y = up if up is not None else ground(*spots[0])
    m, n = E.new("tank glass"); lw = n.n("LayerWeight", {"Blend": 0.35}).outputs["Facing"]; p = n.n("BsdfGlossy", [(0.85, 0.95, 0.95, 1), 0.04]); f = n.noise(n.v("MULTIPLY", n.n("TexCoord").outputs["Object"], (1, 1, 0.5)), 2.0, 5.0, 0.6); e = n.n("Emission", [rgb(colour), n.m("MULTIPLY", f, 0.55)])
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("AddShader", [n.n("MixShader", [n.m("MULTIPLY", n.m("POWER", lw, 2.0), 0.7), n.n("BsdfTransparent"), p]), n.n("MixShader", [0.35, n.n("BsdfTransparent", [(0, 0, 0, 1)]), e])]))
    c = ruins.Parts()
    for x, z in spots:
        ring(q, x, z, y, y + 0.35, r * 1.25, r * 1.12, 48); ring(q, x, z, y + 0.35 + high, y + 0.75 + high, r * 1.12, r * 1.2, 48); ring(l, x, z, y + 0.352, y + 0.37, r * 0.9, r * 0.9, 48); ring(c, x, z, y + 0.35, y + 0.35 + high, r, r, 48, cap=False); lamp(x, y + 0.8, z, 60, colour, 0.5); lamp(x, y + high, z, 40, colour, 0.5)
    solid("tank ends", q, metal); solid("tank lights", l, glow); solid("tank glass", c, m, True).visible_shadow = False


def bedroom(x=0, z=0, light="#ffb56a"):
    """A child's bed in a tall stone room, one candle, a window with the evening in it."""
    y = ground(x, z); q, w, c, l = ruins.Parts(), ruins.Parts(), ruins.Parts(), ruins.Parts()
    ruins.box(w, (x - 1.25, y + 0.30, z - 1.9), (x + 0.05, y + 0.46, z + 0.35), (0, 0.5, 0)); ruins.box(w, (x - 1.32, y, z - 2.02), (x + 0.12, y + 1.35, z - 1.90), (0, 0.5, 0)); ruins.box(w, (x - 1.32, y, z + 0.32), (x + 0.12, y + 0.75, z + 0.42), (0, 0.5, 0)); ruins.box(w, (x + 0.55, y, z - 1.75), (x + 1.05, y + 0.62, z - 1.25), (0, 0.5, 0))
    o = E.mesh("blanket", *soft_box((x - 0.60, y + 0.58, z - 0.55), (0.70, 0.15, 0.92), 0.05, 3)); o.data.materials.append(plain("blanket", "#6d3a3a", 0.95, bump=1.2, scale=14.0, vary=0.5)); o = E.mesh("pillow", *soft_box((x - 0.60, y + 0.62, z - 1.60), (0.48, 0.13, 0.24), 0.02, 5)); o.data.materials.append(plain("pillow", "#cfc7b8", 0.9, bump=0.8, scale=9.0))
    for a, b_, c_, d in ((x - 5, x + 5, z - 3.6, z - 3.2), (x - 5.2, x - 4.8, z - 4, z + 6), (x + 4.8, x + 5.2, z - 4, z + 6)):
        if d - c_ < 1:  # the back wall, with a window
            ruins.box(q, (a, y, c_), (x + 0.9, y + 5, d), (0, 0.5, 0)); ruins.box(q, (x + 2.3, y, c_), (b_, y + 5, d), (0, 0.5, 0)); ruins.box(q, (x + 0.9, y, c_), (x + 2.3, y + 1.0, d), (0, 0.5, 0)); ruins.box(q, (x + 0.9, y + 3.2, c_), (x + 2.3, y + 5, d), (0, 0.5, 0))
        else:
            ruins.box(q, (a, y, c_), (b_, y + 5, d), (0, 0.5, 0))
    ruins.box(q, (x - 5, y + 4.9, z - 4), (x + 5, y + 5.2, z + 6), (0, 0.5, 0)); ring(c, x + 0.8, z - 1.5, y + 0.62, y + 0.80, 0.022, 0.022, 14); solid("room walls", q, K.stone("bedroom stone", "#8b8172", "#443c32", (1.1, 0.6), 0.012, 0.8, 0.85, 0.03, 0.4)); solid("bed", w, K.planks("#5a4028", "bed")); solid("candle", c, plain("wax", "#e8dcc0", 0.5)); K.fires([(x + 0.8, z - 1.5, y + 0.80 - g(x + 0.8, z - 1.5), 0.045)], 55); lamp(x + 0.75, y + 1.15, z - 1.1, 26, light, 0.12)


def soft_box(c, half, wave, seed):
    """A cushion: rounded edges and slow bumps."""
    n = 34; a, b = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); h = ((1 - np.abs(a) ** 6) * (1 - np.abs(b) ** 6)) ** 0.4; rng = np.random.default_rng(seed); w = sum(rng.normal(0, 1) * np.sin(a * rng.uniform(2, 7) + b * rng.uniform(2, 7) + rng.uniform(0, 6)) for _ in range(7)) / 4
    T = np.stack([c[0] + a * half[0], -(c[2] + b * half[2]), c[1] + h * half[1] + wave * w * h], -1).reshape(-1, 3); B_ = T.copy(); B_[:, 2] = c[1] - h.ravel() * half[1]; F = K.D.grid(n, n, False); return np.vstack([T, B_]), np.vstack([F, F[:, ::-1] + n * n])


def crag(x=0, z=0, y=60, r=30, deep=38, seed=4, colour="#6b645a", top=1.0):
    """A floating rock: flat above, ragged below."""
    m, n = 96, 44; a, u = np.meshgrid(np.linspace(0, 2 * np.pi, m, endpoint=False), np.linspace(0, 1, n)); rng = np.random.default_rng(seed); ph = rng.uniform(0, 6, 12); w = 1 + sum(0.16 / (k + 1) ** 0.6 * np.sin(a * (k + 2) + ph[k] + u * (2 + k)) for k in range(9))
    R = r * w * np.where(u < 0.12, u / 0.12, (1 - (u - 0.12) / 0.88) ** 0.75 * (1 + 0.10 * np.sin(u * 40 + a * 3))); H = np.where(u < 0.12, top * np.sin(a * 5 + ph[1]) * u, -deep * ((u - 0.12) / 0.88) ** 0.9 * (1 + 0.10 * np.sin(a * 7 + ph[2])))
    V = np.stack([x + R * np.cos(a), -(z + R * np.sin(a)), y + H], -1).reshape(-1, 3); o = E.mesh("crag", V, K.D.grid(n, m, True)); o.data.materials.append(K.stone("crag", colour, "#2c2822", (400, 400), 0.0, 2.0, 0.95, 0.6, 0.8))


def skiff(path, k=1.0, glow="#8fd0ff"):
    """Star-Lord's small ship: a blunt body with two swept wings and an engine glow. Our own shape. path: [(share, x, height, z, turn, nose up, roll)]."""
    was = set(bpy.data.objects); q, l = ruins.Parts(), ruins.Parts(); n, m = 26, 24; V = []
    for i in range(n):
        t = i / (n - 1); w = 1.6 * math.sin(math.pi * (0.10 + 0.72 * t)) ** 0.8; a = np.linspace(0, 2 * np.pi, m, endpoint=False); V.append(np.stack([w * np.cos(a), 0.62 * w * np.sin(a) + 0.15, np.full(m, (t - 0.45) * 9)], 1))
    q.add(np.vstack(V) * k, K.D.grid(n, m, True), (0, 0.5, 0))
    for s in (-1, 1):
        P = np.array([[s * 1.2, 0.1, -2.6], [s * 1.2, 0.1, 1.6], [s * 6.2, -0.7, -2.2], [s * 6.2, -0.7, -3.6]]); q.add(np.vstack([P, P + [0, 0.18, 0]]) * k, [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]], (0, 0.5, 0)); ruins.box(l, (s * 1.0 - 0.45, -0.05, -4.25) if k == 1 else tuple(np.array((s * 1.0 - 0.45, -0.05, -4.25)) * k), tuple(np.array((s * 1.0 + 0.45, 0.5, -4.05)) * k), (0, 0, 0))
    solid("skiff", q, panels("skiff", "#7d6a4e", 0.42, (0.9, 0.5)), True); solid("skiff fire", l, K.light("skiff fire", glow, 14.0)); moved(was, path)


def beetle(x=0, z=0, y=0.0, a=0.0, k=1.0, path=None):
    """One of the wave's great insects: plates over plates, thin legs, and wings that are only a shimmer. Our own shape. Its back is at height y + 1.1 k."""
    was = set(bpy.data.objects); q = ruins.Parts(); m = plain("shell", "#2f3d2a", 0.28, 0.2, 0.9, 5.0, 0.8); n, w_ = 40, 32
    for c, l, w, h in (((0, 0.55, -1.3), 2.1, 1.05, 0.62), ((0, 0.72, 0.9), 0.95, 0.88, 0.58), ((0, 0.62, 2.05), 0.62, 0.55, 0.42)):
        t, b = np.meshgrid(np.linspace(0.02, np.pi - 0.02, n), np.linspace(0, 2 * np.pi, w_, endpoint=False), indexing="ij"); s = 1 + 0.05 * np.sin(np.cos(t) * 16) ; P = np.stack([c[0] + w * np.sin(t) * np.cos(b) * s, c[1] + h * np.sin(t) * np.sin(b) * s, c[2] + l * np.cos(t)], -1).reshape(-1, 3); q.add(P * k, K.D.grid(n, w_, True), (0, 0.5, 0))
    obs = solid("beetle", q, m, True)
    for s in (-1, 1):
        for i, zz in enumerate((-0.4, 0.5, 1.3)):
            P = np.array([[s * 0.7, 0.45, zz], [s * 1.7, 1.05, zz + 0.2 * (i - 1)], [s * 2.3, -0.2, zz + 0.4 * (i - 1)], [s * 2.5, -1.0, zz + 0.5 * (i - 1)]]) * k; u = np.linspace(0, 1, 16); tube(f"leg{s}{i}", np.stack([np.interp(u, np.linspace(0, 1, 4), P[:, j]) for j in range(3)], 1), 0.075 * k * (1 - 0.6 * u), m, 8)
        P = np.array([[s * 0.15, 0.9, 2.5], [s * 0.35, 1.5, 3.1], [s * 0.6, 1.4, 3.9]]) * k; u = np.linspace(0, 1, 14); tube(f"feeler{s}", np.stack([np.interp(u, [0, 0.5, 1], P[:, j]) for j in range(3)], 1), 0.03 * k * (1 - 0.7 * u), m, 6)
        wm, wn = E.new(f"wing{s}"); wn.put(wn.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], wn.n("MixShader", [0.22, wn.n("BsdfTransparent"), wn.n("BsdfGlossy", [(0.8, 0.85, 0.7, 1), 0.2])]))
        for j, up in enumerate((0.9, 0.35, -0.2)):  # beats too fast to see: three positions at once
            P = np.array([[s * 0.3, 1.2, 0.6], [s * 3.4, 1.3 + up * 1.6, 0.2], [s * 3.6, 1.2 + up * 1.7, -1.2], [s * 0.4, 1.15, -0.8]]) * k; o = E.mesh(f"wing{s}{j}", np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1), np.array([[0, 1, 2, 3]])); o.data.materials.append(wm)
    moved(was, path or [(0, x, y, z, a), (1, x, y, z, a)])


def treasure(x=0, z=0, up=1.15, stones=("#ff3a2a", "#ffb020", "#30d060", "#3a80ff", "#b040ff", "#ffe060"), turn=0.0):
    """A golden glove with six stones on a block of white stone."""
    y = ground(x, z); q = ruins.Parts(); ruins.box(q, (x - 0.42, y, z - 0.34), (x + 0.42, y + up, z + 0.34), (0, 0.5, 0)); ruins.box(q, (x - 0.50, y + up, z - 0.42), (x + 0.50, y + up + 0.08, z + 0.42), (0, 0.5, 0)); solid("block", q, K.stone("white block", "#d9d4c8", "#8d8778", (4, 4), 0.0, 0.5, 0.6, 0.015, 0.3))
    gold = plain("glove gold", "#c8962e", 0.24, 1.0, 0.8, 10.0, 0.4); b_ = y + up + 0.08; t = np.linspace(0, 1, 24); R = np.array(Matrix.Rotation(turn, 3, "Y")); at_ = lambda P: np.asarray(P) @ R.T + [x, b_, z]
    tube("cuff", at_(np.stack([0 * t, 0.30 * t, 0 * t], 1)), 0.105 - 0.045 * np.minimum(1, t * 1.3) + 0.012 * np.sin(t * 28), gold, 36); tube("palm", at_(np.stack([0 * t, 0.27 + 0.15 * t, 0 * t], 1)), 0.052 + 0.020 * np.sin(t * np.pi * 0.8), gold, 30)
    for i in range(4):
        s = (i - 1.5) * 0.034; tube(f"finger{i}", at_(np.stack([s + s * 0.5 * t, 0.40 + 0.115 * t * (1 - 0.06 * (i - 1.4) ** 2), 0.05 * t**2], 1)), 0.0165 - 0.004 * t, gold, 14); c = at_([[s * 1.02, 0.405, 0.045]])[0]; K.gem(c[0], c[2], c[1] - g(c[0], c[2]), 0.017, stones[i], 5.0, 0.6)
    tube("thumb", at_(np.stack([-0.055 - 0.055 * t, 0.33 + 0.085 * t, 0.03 * t], 1)), 0.019 - 0.004 * t, gold, 14)
    for (u, v, w), c, s in (((-0.075, 0.365, 0.045), stones[4], 0.017), ((0, 0.345, 0.062), stones[5], 0.026)):
        p = at_([[u, v, w]])[0]; K.gem(p[0], p[2], p[1] - g(p[0], p[2]), s, c, 5.0, 0.9)
    lamp(x + 0.3, b_ + 0.8, z + 0.7, 16, "#ffe2b0", 0.3)
