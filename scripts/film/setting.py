"""The place around the people: ground, stones, buildings."""
import bpy
import numpy as np

import stage as S
from stage import B, RAW


def colour_of(d, X):
    """What each point of the ground looks like, from what it is made of."""
    lin = lambda h: np.array([((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in (int(h[i : i + 2], 16) / 255 for i in (1, 3, 5))])
    A, sp = d["A"], d["sp"]
    stone, who, crack, plate, drift, trod, steep = A.T
    rock, wood, mud = sp.T
    mix = lambda a, b, k: a * (1 - k[:, None]) + b * k[:, None]
    # small drifts seen from far away look like camouflage: the farther from the lens, the more they become one even tone
    gap = np.hypot(np.gradient(X, axis=1), np.gradient(d["Z"], axis=1)).ravel()
    far = np.clip((gap - 0.018) / 0.05, 0, 1); far = far * far * (3 - 2 * far)
    drift = drift + (0.42 - drift) * far * 0.88 * (drift < 2)
    crack, plate = crack * (1 - 0.8 * far), plate + (0.5 - plate) * far * 0.8
    c = np.broadcast_to(lin("#8e6a4e"), (len(A), 3)).copy()
    c = c * (0.80 + 0.36 * plate[:, None])
    c = mix(c, lin("#b08a68"), np.clip(drift, 0, 1) * 0.85)
    c = mix(c, lin("#7d4a34"), np.clip(rock * 1.2, 0, 1) * 0.8)
    c = mix(c, lin("#41352a"), np.clip(wood * 1.1, 0, 1))
    c = mix(c, lin("#574536"), np.clip(mud * 1.1, 0, 1) * 0.85)
    c = mix(c, lin("#2b1d15"), np.clip(crack, 0, 1) * 0.85)
    c = mix(c, c * 0.82, np.clip(trod, 0, 1))
    kinds = np.array([lin(h) for h in ("#75604e", "#8f7a66", "#5d4c40", "#a3907c", "#7a4f3a", "#6a6059")])
    s = kinds[(who * 5.999).astype(int)] * (0.8 + 0.5 * ((who * 37) % 1))[:, None]
    return mix(c, s, np.clip(stone, 0, 1))


ASH = [0.0]
SOIL = {}  # another colour of earth ("soil") and of cliffs ("cliff"): colour, how completely, how strong its light and dark patches are


def ground_material(name, near):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = S.Net(m.node_tree)
    pos = n.n("NewGeometry").outputs["Position"]
    if near:
        c = n.n("Attribute", attribute_name="col").outputs["Color"]
        k = n.n("Attribute", attribute_name="kind")
        ks = n.n("SeparateColor", [k.outputs["Color"]])
        stone, wet, cliff = ks.outputs[0], ks.outputs[1], ks.outputs[2]
    else:
        c, stone, wet = n.ramp(n.noise(pos, 0.03, 8), [(0.3, "#6d4c38"), (0.7, "#a37e60")]), 0.0, 0.0
        cliff = n.step(0.86, 0.72, n.n("SeparateXYZ", [n.n("NewGeometry").outputs["Normal"]]).outputs[2])
    a, b, e = n.noise(pos, 0.7, 6.0, 0.6), n.noise(pos, 9.0, 7.0, 0.62), n.noise(pos, 160.0, 4.0, 0.7)
    # patches: pale blown dust, darker crust, a little iron red
    big = n.noise(pos, 0.23, 7.0, 0.66)
    mid = n.noise(n.v("ADD", pos, (31.0, 17.0, 0)), 1.15, 8.0, 0.68)
    # seen from far away patches this small would look like camouflage: they melt into one tone, and only broad soft changes stay
    away = n.n("CameraData").outputs["View Distance"]
    close = n.step(170.0, 25.0, away)
    c = n.mix(n.m("MULTIPLY", n.m("MULTIPLY", n.step(0.36, 0.74, big), 0.52), n.m("ADD", 0.12, n.m("MULTIPLY", close, 0.88))), c, n.v("MULTIPLY", c, (1.42, 1.38, 1.30)))
    c = n.mix(n.m("MULTIPLY", n.m("MULTIPLY", n.step(0.40, 0.76, mid), 0.60), n.m("ADD", 0.08, n.m("MULTIPLY", close, 0.92))), c, n.v("MULTIPLY", c, (0.50, 0.46, 0.44)))
    c = n.mix(n.m("MULTIPLY", n.m("MULTIPLY", n.step(0.52, 0.40, mid), 0.30), close), c, n.v("MULTIPLY", c, (1.18, 0.96, 0.80)))
    broad = n.m("ADD", n.m("MULTIPLY", n.noise(pos, 0.011, 6.0, 0.55), 0.7), n.m("MULTIPLY", n.noise(n.v("MULTIPLY", pos, (0.05, 0.012, 0.03)), 1.0, 7.0, 0.62), 0.5))
    c = n.mix(n.m("SUBTRACT", 1.0, close), c, n.times(c, n.m("ADD", 0.42, n.m("MULTIPLY", broad, 0.72))))
    c = n.times(c, n.m("MAXIMUM", 0.15, n.m("ADD", -0.35, n.m("ADD", n.m("MULTIPLY", a, 0.80), n.m("ADD", n.m("MULTIPLY", b, 0.90), n.m("MULTIPLY", e, 0.85))))))
    grains = n.n("TexVoronoi", {"Vector": pos, "Scale": 380.0})
    c = n.mix(n.m("MULTIPLY", n.step(0.72, 0.95, n.n("SeparateColor", [grains.outputs[1]]).outputs[0]), 0.35), c, n.v("MULTIPLY", c, (1.7, 1.62, 1.5)))
    c = n.mix(n.m("MULTIPLY", n.step(0.28, 0.05, n.n("SeparateColor", [grains.outputs[1]]).outputs[1]), 0.35), c, n.v("MULTIPLY", c, (0.45, 0.43, 0.42)))
    if SOIL.get("soil"):
        colour, much, deep = SOIL["soil"]
        c = n.mix(much, c, n.times(B.srgb(colour), n.m("ADD", 1.0 - deep, n.m("MULTIPLY", n.n("RGBToBW", [c]).outputs[0], deep / 0.20))))
    # cliffs: beds of red and pale stone, stained by water running down, split by joints (the ledges themselves are carved in ground.py)
    zed = n.n("SeparateXYZ", [pos]).outputs[2]
    warp = n.noise(pos, 0.035, 5.0, 0.6)
    beds = n.noise(n.n("CombineXYZ", [n.m("MULTIPLY", warp, 2.0), 0.0, n.m("ADD", n.m("MULTIPLY", zed, 0.33), n.m("MULTIPLY", warp, 5.0))]), 1.0, 7.0, 0.66)
    run = n.noise(n.v("MULTIPLY", pos, (0.55, 0.55, 0.045)), 1.0, 8.0, 0.66)
    grit = n.noise(pos, 1.3, 10.0, 0.70)
    wall = n.ramp(n.m("ADD", n.m("MULTIPLY", beds, 0.62), n.m("MULTIPLY", grit, 0.38)), [(0.30, "#4a2a1d"), (0.44, "#7d4730"), (0.54, "#a0603f"), (0.64, "#b98560"), (0.76, "#cfa684")])
    wall = n.mix(n.m("MULTIPLY", n.step(0.50, 0.68, run), 0.62), wall, B.srgb("#4b2c20"))
    wall = n.mix(n.m("MULTIPLY", n.step(0.44, 0.30, run), 0.35), wall, B.srgb("#c39a78"))
    wall = n.times(wall, n.m("ADD", 0.55, n.m("MULTIPLY", b, 0.9)))
    if SOIL.get("cliff"):
        colour, much, deep = SOIL["cliff"]
        wall = n.mix(much, wall, n.times(B.srgb(colour), n.m("ADD", 1.0 - deep, n.m("MULTIPLY", n.n("RGBToBW", [wall]).outputs[0], deep / 0.20))))
    c = n.mix(cliff, c, wall)
    if ASH[0]:
        c = n.mix(ASH[0] * 0.9, c, n.times((1.0, 0.97, 0.92), n.n("RGBToBW", [c]).outputs[0]))
    h = n.m("ADD", n.m("MULTIPLY", e, 0.7), n.m("MULTIPLY", n.m("SUBTRACT", 1.0, grains.outputs[0]), 0.5))
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    n.put(p.inputs["Roughness"], n.m("SUBTRACT", 0.96, n.m("ADD", n.m("MULTIPLY", stone, 0.16), n.m("MULTIPLY", wet, 0.55))))
    coarse = n.m("ADD", n.m("ADD", n.m("MULTIPLY", beds, 0.9), n.m("MULTIPLY", grit, 1.1)), n.m("MULTIPLY", run, 0.8))
    rough_ = n.n("Bump", {"Strength": n.m("MULTIPLY", cliff, 0.95), "Distance": 0.75, "Height": coarse})
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.8, "Distance": 0.006, "Height": h, "Normal": rough_}))
    p.inputs["Specular IOR Level"].default_value = 0.35
    S.finish(n, p)
    return m


def build(shot, take, opt):
    d = np.load(RAW / shot / "ground.npz")
    X, Y, Z = d["X"], d["Y"], d["Z"]
    ASH[0] = float(opt.get("ash", 0))
    SOIL.clear(); SOIL.update({k: opt[k] for k in ("soil", "cliff") if opt.get(k)})
    g = S.grid_mesh("ground", X, Y, Z)
    me = g.data
    c = colour_of(d, X)
    if opt.get("ash"):  # land where the red has gone out of the earth
        c = c * (1 - opt["ash"]) + (c @ np.array([0.30, 0.55, 0.15]))[:, None] * np.array([1.0, 0.97, 0.92]) * opt["ash"]
    a = me.attributes.new("col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.column_stack([c, np.ones(len(c))]).astype(np.float32).ravel())
    k = me.attributes.new("kind", "FLOAT_COLOR", "POINT")
    y = Y.ravel()
    wet = np.clip((1.0 - y) / 1.0, 0, 1) * 0.8
    k.data.foreach_set("color", np.column_stack([d["A"][:, 0], wet, np.maximum(d["A"][:, 6], np.clip(d["sp"][:, 0] * 1.4 - 0.3, 0, 1)), np.ones(len(c))]).astype(np.float32).ravel())
    me.materials.append(ground_material("ground", True))
    # the rest of the island, with the part the fine ground covers left out
    GX, GY, GZ = d["GX"], d["GY"], d["GZ"]
    far = S.grid_mesh("land", GX, GY, GZ)
    far.data.materials.append(ground_material("land", False))
    del d, X, Y, Z, c, y, wet
    import gc
    gc.collect()
    import extras
    extras.build(shot, take, opt)
