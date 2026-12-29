"""Everything that stands on the ground: the app's stones, plants and buildings in their own places, plus gravel and dry twigs near the lens."""
import json

import bpy
import numpy as np
from mathutils import Matrix

import stage as S
from stage import B, C, CI, RAW, ROOT

_shape = {}


def shape(i):
    """A shape as the app holds it, turned to Blender's axes."""
    if i in _shape:
        return _shape[i]
    b = (RAW / "shapes" / f"{i}.bin").read_bytes()
    k = b.index(b"\n")
    h, at, out = json.loads(b[:k]), k + 1, {}
    for name, size in h["parts"]:
        a = np.frombuffer(b, np.uint32 if name == "index" else np.float32, size // 4, at) if at % 4 == 0 else np.frombuffer(b[at : at + size], np.uint32 if name == "index" else np.float32)
        at += size
        out["index" if name == "index" else name[:-1]] = a if name == "index" else a.reshape(-1, int(name[-1]))
    p = out["position"]
    out["position"] = np.column_stack([p[:, 0], -p[:, 2], p[:, 1]])
    if "index" not in out:
        out["index"] = np.arange(len(p))
    _shape[i] = out
    return out


def mesh(name, P, F, uv=None, col=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P)); me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
    F = np.asarray(F, np.int32)
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, F.shape[1], dtype=np.int32))
    if uv is not None:
        l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", uv[F.ravel()].astype(np.float32).ravel())
    if col is not None:
        a = me.attributes.new("shade", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.column_stack([col[:, :3], np.ones(len(col))]).astype(np.float32).ravel())
    me.update(calc_edges=True)
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def many(name, ob, M):
    """Copies of one thing at many places, as one object. M: n matrices in Blender's axes."""
    L, E, Z = [], [], []
    for m in M:
        l, q, z = Matrix(m).decompose()
        L.append(l), E.append(q.to_euler()), Z.append(z)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(L)); me.vertices.foreach_set("co", np.array(L, np.float32).ravel())
    for k, v in (("turn", E), ("size", Z)):
        a = me.attributes.new(k, "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.array(v, np.float32).ravel())
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    g.interface.new_socket("in", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("out", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = g.nodes.new
    i, u, p = N("NodeGroupInput"), N("NodeGroupOutput"), N("GeometryNodeMeshToPoints")
    s, w = N("GeometryNodeInstanceOnPoints"), N("GeometryNodeObjectInfo")
    w.inputs[0].default_value = ob
    a, b = N("GeometryNodeInputNamedAttribute"), N("GeometryNodeInputNamedAttribute")
    e = N("FunctionNodeEulerToRotation")
    for q, k in ((a, "turn"), (b, "size")):
        q.data_type = "FLOAT_VECTOR"; q.inputs[0].default_value = k
    lk = lambda f, t: g.links.new(f, t)
    lk(i.outputs[0], p.inputs[0]); lk(p.outputs[0], s.inputs["Points"])
    lk(next(x for x in w.outputs if x.name == "Geometry"), s.inputs["Instance"])
    lk(next(x for x in a.outputs if x.enabled), e.inputs[0]); lk(e.outputs[0], s.inputs["Rotation"])
    lk(next(x for x in b.outputs if x.enabled), s.inputs["Scale"]); lk(s.outputs[0], u.inputs[0])
    o.modifiers.new("copies", "NODES").node_group = g
    ob.hide_render = True
    return o


# ---------------------------------------------------------------- what things are made of

def new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, S.Net(m.node_tree)


def shade(n):
    return n.n("SeparateColor", [n.n("Attribute", attribute_name="shade").outputs["Color"]])


def dusty(n, c, amount, normal=None):
    """Blown sand settles on whatever faces up."""
    up = n.n("SeparateXYZ", [normal or n.n("NewGeometry").outputs["Normal"]]).outputs[2]
    pos = n.n("NewGeometry").outputs["Position"]
    k = n.m("MULTIPLY", n.step(0.40, 0.92, n.m("ADD", up, n.m("MULTIPLY", n.m("SUBTRACT", n.noise(pos, 4.0, 8), 0.5), 0.9))), amount)
    return n.mix(k, c, B.srgb("#a5805f")), k


def stone():
    m, n = new("stone")
    o, pos = n.n("TexCoord").outputs["Object"], n.n("NewGeometry").outputs["Position"]
    rnd = n.n("ObjectInfo").outputs["Random"]
    w = n.v("ADD", o, n.times((13.0, 7.0, 3.0), rnd))
    a, b, f = n.noise(w, 1.6, 9.0, 0.62), n.noise(w, 7.0, 8.0, 0.66), n.noise(w, 34.0, 5.0, 0.7)
    lay = n.noise(n.v("MULTIPLY", w, (0.6, 0.6, 9.0)), 1.4, 5.0, 0.6)
    k = n.m("ADD", n.m("ADD", n.m("MULTIPLY", a, 0.35), n.m("MULTIPLY", b, 0.35)), n.m("MULTIPLY", lay, 0.30))
    red = n.ramp(k, [(0.30, "#3a261c"), (0.48, "#7a5038"), (0.62, "#a37452"), (0.80, "#c9a581")])
    grey = n.ramp(k, [(0.30, "#332c27"), (0.50, "#6e6257"), (0.66, "#978a7c"), (0.82, "#c2b5a4")])
    c = n.mix(n.step(0.35, 0.65, rnd), red, grey)
    c = n.times(c, n.m("ADD", 0.62, n.m("MULTIPLY", f, 0.76)))
    import setting
    if setting.ASH[0]:
        c = n.mix(setting.ASH[0], c, n.times((0.92, 0.90, 0.88), n.n("RGBToBW", [c]).outputs[0]))
    pt = n.n("NewGeometry").outputs["Pointiness"]
    c = n.mix(n.m("MULTIPLY", n.step(0.52, 0.60, pt), 0.35), c, n.v("MULTIPLY", c, (1.6, 1.5, 1.4)))
    c = n.mix(n.m("MULTIPLY", n.step(0.49, 0.42, pt), 0.65), c, n.v("MULTIPLY", c, (0.30, 0.26, 0.24)))
    c, k = dusty(n, c, 0.75)
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    p.inputs["Roughness"].default_value = 0.88
    p.inputs["Specular IOR Level"].default_value = 0.3
    h = n.m("ADD", n.m("MULTIPLY", b, 0.7), n.m("MULTIPLY", f, 0.35))
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.75, "Distance": 0.03, "Height": h}))
    S.finish(n, p)
    return m


def wall():
    """Sun-dried mud: plaster in thin coats, cracked, washed by rain, broken open to the bricks."""
    m, n = new("adobe")
    pos, o = n.n("NewGeometry").outputs["Position"], n.n("TexCoord").outputs["Object"]
    a, b, f = n.noise(pos, 0.45, 8.0, 0.6), n.noise(pos, 3.2, 9.0, 0.64), n.noise(pos, 26.0, 6.0, 0.68)
    run = n.noise(n.v("MULTIPLY", pos, (2.4, 2.4, 0.16)), 1.0, 7.0, 0.62)
    c = n.ramp(n.m("ADD", n.m("MULTIPLY", a, 0.5), n.m("MULTIPLY", b, 0.5)), [(0.30, "#5d3f2c"), (0.50, "#8f6748"), (0.68, "#b58d68"), (0.85, "#cfab85")])
    c = n.mix(n.m("MULTIPLY", n.step(0.50, 0.72, run), 0.6), c, B.srgb("#4d3526"))
    c = n.times(c, n.m("ADD", 0.7, n.m("MULTIPLY", f, 0.6)))
    ao = shade(n).outputs[0]
    c = n.times(c, n.m("ADD", 0.35, n.m("MULTIPLY", ao, 0.65)))
    cr = n.n("TexVoronoi", {"Vector": n.v("ADD", pos, n.times(n.n("TexNoise", {"Vector": pos, "Scale": 2.0}).outputs[1], 0.35)), "Scale": 1.5}, feature="DISTANCE_TO_EDGE").outputs[0]
    line = n.m("MULTIPLY", n.step(0.022, 0.0, cr), n.step(0.45, 0.60, n.noise(pos, 0.9, 3)))
    c = n.mix(n.m("MULTIPLY", line, 0.8), c, B.srgb("#20140d"))
    # bricks where the plaster fell off
    gone = n.step(0.600, 0.625, n.noise(pos, 0.65, 8.0, 0.60))
    s = n.n("SeparateXYZ", [o])
    nr = n.n("SeparateXYZ", [n.n("NewGeometry").outputs["True Normal"]])
    along = n.mix(n.m("GREATER_THAN", n.m("ABSOLUTE", nr.outputs[0]), n.m("ABSOLUTE", nr.outputs[1])), n.n("CombineXYZ", [s.outputs[0], s.outputs[2], 0]), n.n("CombineXYZ", [s.outputs[1], s.outputs[2], 0]))
    br = n.n("TexBrick", {"Vector": n.v("ADD", along, n.times(n.n("TexNoise", {"Vector": pos, "Scale": 6.0}).outputs[1], 0.05)), "Scale": 1.0, "Mortar Size": 0.018, "Mortar Smooth": 0.5, "Brick Width": 0.44, "Row Height": 0.17})
    n.put(br.inputs[1], B.srgb("#8a5f41")); n.put(br.inputs[2], B.srgb("#6a452f")); n.put(br.inputs[3], B.srgb("#2c1c12"))
    brick = n.times(br.outputs[0], n.m("ADD", 0.6, n.m("MULTIPLY", f, 0.8)))
    c = n.mix(gone, c, brick)
    c, k = dusty(n, c, 0.5)
    h = n.m("ADD", n.m("ADD", n.m("MULTIPLY", b, 0.8), n.m("MULTIPLY", f, 0.22)), n.m("MULTIPLY", line, -0.5))
    h = n.m("ADD", h, n.m("MULTIPLY", gone, n.m("ADD", -0.5, n.m("MULTIPLY", br.outputs[1], -0.6))))
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    p.inputs["Roughness"].default_value = 0.95
    p.inputs["Specular IOR Level"].default_value = 0.2
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.9, "Distance": 0.035, "Height": h}))
    S.finish(n, p)
    return m


def masonry():
    """Great cut blocks under the arena: chisel marks, chipped corners, soot above and damp below. No two blocks the same."""
    m, n = new("masonry")
    pos, o = n.n("NewGeometry").outputs["Position"], n.n("TexCoord").outputs["Object"]
    rnd = n.n("ObjectInfo").outputs["Random"]
    w = n.v("ADD", pos, n.times((31.0, 17.0, 9.0), rnd))
    a, b, f = n.noise(w, 0.9, 9.0, 0.62), n.noise(w, 5.0, 9.0, 0.68), n.noise(w, 60.0, 6.0, 0.72)
    # each course of stone was cut at a slightly different angle
    nr = n.n("SeparateXYZ", [n.n("NewGeometry").outputs["True Normal"]])
    q = n.n("SeparateXYZ", [w])
    side = n.mix(n.m("GREATER_THAN", n.m("ABSOLUTE", nr.outputs[0]), n.m("ABSOLUTE", nr.outputs[1])), n.n("CombineXYZ", [q.outputs[0], q.outputs[2], 0]), n.n("CombineXYZ", [q.outputs[1], q.outputs[2], 0]))
    e = n.n("SeparateXYZ", [side])
    tilt = n.m("ADD", 0.7, n.m("MULTIPLY", n.m("SUBTRACT", n.noise(w, 0.5, 2.0), 0.5), 2.4))
    run = n.m("ADD", n.m("MULTIPLY", e.outputs[0], tilt), n.m("ADD", e.outputs[1], n.m("MULTIPLY", b, 0.16)))
    cut = n.m("MULTIPLY", n.m("ADD", 0.5, n.m("MULTIPLY", n.m("SINE", n.m("MULTIPLY", run, 150.0)), 0.5)), n.step(0.36, 0.60, n.noise(w, 3.0, 5.0, 0.6)))
    pits = n.step(0.30, 0.05, n.n("TexVoronoi", {"Vector": n.v("ADD", w, n.times(n.n("TexNoise", {"Vector": w, "Scale": 9.0}).outputs[1], 0.08)), "Scale": 16.0}).outputs[0])
    lost = n.step(0.60, 0.66, n.noise(w, 1.9, 9.0, 0.64))  # places where the face has broken away
    c = n.ramp(n.m("ADD", n.m("MULTIPLY", a, 0.45), n.m("ADD", n.m("MULTIPLY", b, 0.40), n.m("MULTIPLY", f, 0.15))), [(0.30, "#2e2823"), (0.46, "#665b50"), (0.60, "#8e8172"), (0.76, "#b9ab98")])
    c = n.times(c, n.m("ADD", 0.62, n.m("MULTIPLY", rnd, 0.66)))
    c = n.mix(n.m("MULTIPLY", lost, 0.55), c, n.v("MULTIPLY", c, (1.55, 1.42, 1.25)))
    c = n.mix(n.m("MULTIPLY", n.m("MULTIPLY", pits, n.step(0.45, 0.60, b)), 0.8), c, B.srgb("#1b1512"))
    drip = n.noise(n.v("MULTIPLY", pos, (3.2, 3.2, 0.22)), 1.0, 7.0, 0.62)
    c = n.mix(n.m("MULTIPLY", n.step(0.50, 0.66, drip), 0.70), c, B.srgb("#2a231d"))
    c = n.mix(n.m("MULTIPLY", n.step(0.40, 0.28, drip), 0.25), c, B.srgb("#c9c2b4"))
    c = n.times(c, n.m("ADD", 0.72, n.m("MULTIPLY", f, 0.56)))
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    n.put(p.inputs["Roughness"], n.m("SUBTRACT", 0.92, n.m("MULTIPLY", n.step(0.50, 0.66, drip), 0.38)))
    p.inputs["Specular IOR Level"].default_value = 0.35
    big = n.n("Bump", {"Strength": 1.0, "Distance": 0.10, "Height": n.m("ADD", n.m("MULTIPLY", a, 0.8), n.m("ADD", n.m("MULTIPLY", b, 0.55), n.m("MULTIPLY", lost, -0.35)))})
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.9, "Distance": 0.012, "Height": n.m("ADD", n.m("MULTIPLY", cut, 0.55), n.m("ADD", n.m("MULTIPLY", f, 0.9), n.m("MULTIPLY", pits, -1.3))), "Normal": big}))
    S.finish(n, p)
    return m


def wood(dark="#241810", mid="#5c4330", light="#94765a", name="timber"):
    m, n = new(name)
    o, pos = n.n("TexCoord").outputs["Object"], n.n("NewGeometry").outputs["Position"]
    if name == "log":  # the grain runs along each log, whichever way it lies
        o = n.n("Attribute", attribute_name="grain").outputs[1]
    g = n.noise(n.v("MULTIPLY", o, (9, 9, 0.7)), 1.6, 9.0, 0.66)
    g2 = n.noise(n.v("MULTIPLY", o, (30, 30, 1.2)), 1.5, 6.0, 0.7)
    k = n.m("ADD", n.m("MULTIPLY", g, 0.65), n.m("MULTIPLY", g2, 0.35))
    c = n.ramp(k, [(0.32, dark), (0.52, mid), (0.72, light)])
    c = n.times(c, n.m("ADD", 0.3, n.m("MULTIPLY", shade(n).outputs[0], 0.7)))
    c, _ = dusty(n, c, 0.45)
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    p.inputs["Roughness"].default_value = 0.85
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.9, "Distance": 0.02, "Height": k}))
    S.finish(n, p)
    return m


def iron():
    m, n = new("iron")
    pos = n.n("NewGeometry").outputs["Position"]
    a, f = n.noise(pos, 1.7, 9.0, 0.66), n.noise(pos, 22.0, 6.0, 0.68)
    k = n.m("ADD", n.m("MULTIPLY", a, 0.7), n.m("MULTIPLY", f, 0.3))
    rust = n.step(0.42, 0.56, k)
    c = n.mix(rust, B.srgb("#4a4744"), n.ramp(k, [(0.42, "#2a130a"), (0.55, "#6b341b"), (0.72, "#9a5a32")]))
    c = n.times(c, n.m("ADD", 0.35, n.m("MULTIPLY", shade(n).outputs[0], 0.65)))
    c, d = dusty(n, c, 0.7)
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    n.put(p.inputs["Metallic"], n.m("MULTIPLY", n.m("SUBTRACT", 1.0, rust), n.m("SUBTRACT", 1.0, d)))
    n.put(p.inputs["Roughness"], n.m("ADD", 0.42, n.m("MULTIPLY", rust, 0.45)))
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.5, "Distance": 0.012, "Height": k}))
    S.finish(n, p)
    return m


def green(kind):
    """Leaves let light through; every plant has its own shade of green, and some are dying."""
    m, n = new(kind)
    rnd = n.n("ObjectInfo").outputs["Random"]
    sh = shade(n)
    if kind == "blade":
        c = n.mix(n.step(0.72, 0.98, sh.outputs[2]), n.mix(sh.outputs[0], B.srgb("#2c3016"), B.srgb("#56652a")), B.srgb("#a08a55"))
        alpha = None
    else:
        im = n.img(ROOT / "scripts/bake/raw/foliage_albedo.png")
        c, alpha = im.outputs[0], im.outputs[1]
        lum = n.v("DOT_PRODUCT", c, (0.3, 0.6, 0.1))
        c = n.mix(0.35, c, n.times(B.srgb("#8a8a5a"), n.m("MULTIPLY", lum, 3.2)))
    if kind == "under":  # the dry bushes of the plain
        c = n.mix(0.30, c, n.v("MULTIPLY", c, (0.9, 0.62, 0.8)))
    c = n.times(c, n.m("ADD", 0.40, n.m("MULTIPLY", rnd, 0.60)))
    c = n.mix(n.m("MULTIPLY", n.step(0.70, 1.0, rnd), 0.45), c, n.v("MULTIPLY", c, (1.75, 1.15, 0.65)))
    c = n.times(c, n.m("ADD", 0.40, n.m("MULTIPLY", sh.outputs[0], 0.60)))
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    p.inputs["Roughness"].default_value = 0.58
    p.inputs["Specular IOR Level"].default_value = 0.22
    t = n.n("BsdfTranslucent", [n.v("MULTIPLY", c, (1.5, 1.75, 0.7))])
    s = n.n("MixShader", [0.38, p, t])
    S.finish(n, s, solid=n.m("GREATER_THAN", alpha, 0.42) if alpha else None)
    return m


def bone():
    m, n = new("bone")
    d = S.CREATURES / "skull"
    pos = n.n("NewGeometry").outputs["Position"]
    rnd = n.n("ObjectInfo").outputs["Random"]
    f = n.noise(pos, 9.0, 8.0, 0.66)
    c = n.img(d / "col.png").outputs[0] if (d / "col.png").exists() else B.srgb("#c9b79a")
    c = n.mix(n.m("MULTIPLY", n.step(0.40, 0.70, f), 0.6), c, B.srgb("#6d5138"))
    c = n.times(c, n.m("ADD", 0.6, n.m("MULTIPLY", rnd, 0.5)))
    c, _ = dusty(n, c, 0.4)
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    p.inputs["Roughness"].default_value = 0.7
    p.inputs["Subsurface Weight"].default_value = 0.15
    p.inputs["Subsurface Radius"].default_value = (0.01, 0.006, 0.004)
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.5, "Distance": 0.006, "Height": f}))
    S.finish(n, p)
    return m


_mat = {}


def cloth():
    """People on the seats, wrapped against the sun: each in a colour of their own."""
    m, n = new("crowd")
    rnd = n.n("ObjectInfo").outputs["Random"]
    pos = n.n("NewGeometry").outputs["Position"]
    c = n.ramp(rnd, [(0.0, "#2b2320"), (0.2, "#5a4230"), (0.4, "#33363b"), (0.6, "#7a6248"), (0.8, "#4a2c22"), (1.0, "#8c7a62")])
    f = n.noise(n.v("MULTIPLY", pos, (3, 3, 0.6)), 5.0, 6.0, 0.6)
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], n.times(c, n.m("ADD", 0.4, n.m("MULTIPLY", f, 1.1))))
    p.inputs["Roughness"].default_value = 0.95
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 1.0, "Distance": 0.08, "Height": f}))
    S.finish(n, p)
    return m


def logs(P, F):
    """Square beams become round, sun-bleached trunks with rough ends. Returns their points, faces and grain, and what is left of the mesh (planks, doors)."""
    _, one, back = np.unique(np.round(P, 4), axis=0, return_index=True, return_inverse=True)
    back = back.ravel()
    G = back[F]
    root = np.arange(len(one))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    for a, b, c in G:
        i, j, k = find(a), find(b), find(c)
        root[j] = i; root[find(k)] = i
    part = np.array([find(i) for i in range(len(one))])
    face = part[G[:, 0]]
    V, Q, W, keep, at = [], [], [], np.ones(len(F), bool), 0
    rng = np.random.default_rng(4)
    for q in np.unique(face):
        ids = np.flatnonzero(part == q)
        C8 = P[one[ids]].astype(float)
        mid = C8.mean(0)
        if len(ids) == 6:  # the app's roof beams have only three sides
            w = np.linalg.svd(C8 - mid)[2][0]
            along = (C8 - mid) @ w
            r = np.linalg.norm(C8 - mid - along[:, None] * w, axis=1).mean()
            u = np.cross(w, [0.3, 0.2, 0.93]); u /= np.linalg.norm(u)
            C8 = np.array([mid + a * u * r * 0.85 + b * np.cross(w, u) * r * 0.85 + c * w * np.ptp(along) / 2 for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)])
        elif len(ids) != 8:
            continue
        far = C8[np.argsort(((C8 - C8[0]) ** 2).sum(1))]
        e = far[[1, 2, 4]] - far[0]  # the three edges that meet in one corner
        L = np.linalg.norm(e, axis=1)
        if L[2] < 2.6 * L[1] or L[1] > 1.7 * L[0] or abs(np.dot(e[0], e[1])) > 0.2 * L[0] * L[1]:
            continue
        keep[face == q] = False
        u, v, w = e[0] / L[0], e[1] / L[1], e[2] / L[2]
        rows, seg = max(8, int(L[2] / 0.09)), 18
        t = np.linspace(-0.5, 0.5, rows)
        a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
        r = (L[0] + L[1]) * 0.27 * (1 + 0.09 * np.sin(t * rng.uniform(3, 8) + rng.uniform(0, 6)) + rng.uniform(-0.12, 0.12) * t * 2)
        rr = r[:, None] * (1 + 0.07 * np.sin(2 * a + rng.uniform(0, 6)) + 0.045 * np.sin(3 * a + t[:, None] * 5 + rng.uniform(0, 6)) + rng.normal(0, 0.018, (rows, seg)))
        bow = rng.uniform(-0.012, 0.012, 2) * L[2]
        x, y = rr * np.cos(a) + bow[0] * np.cos(t * 3)[:, None], rr * np.sin(a) + bow[1] * np.sin(t * 4)[:, None]
        z = np.repeat((t * L[2])[:, None], seg, 1)
        z[[0, -1]] += rng.normal(0, 0.10 * L[0], (2, seg))
        B = np.stack([x, y, z], -1).reshape(-1, 3)
        i = np.arange(rows * seg).reshape(rows, seg)
        f = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
        ends = [[rows * seg, rows * seg, j1, j0] for j0, j1 in zip(i[0], np.roll(i[0], -1))], [[rows * seg + 1, rows * seg + 1, j0, j1] for j0, j1 in zip(i[-1], np.roll(i[-1], -1))]
        B = np.vstack([B, [0, 0, -0.47 * L[2]], [0, 0, 0.47 * L[2]]])
        V.append(mid + B[:, :1] * u + B[:, 1:2] * v + B[:, 2:] * w)
        W.append(B + [rng.uniform(0, 50), 0, rng.uniform(0, 50)])
        tri = np.vstack([f[:, [0, 1, 2]], f[:, [0, 2, 3]], np.array(ends[0])[:, 1:], np.array(ends[1])[:, 1:]])
        Q.append(tri + at)
        at += len(B)
    return (np.vstack(V), np.vstack(Q), np.vstack(W), F[keep]) if V else (None, None, None, F)


def material(look):
    key = "masonry" if look.startswith("solid-rock-2.4-#8d8a86") else "stone" if look.startswith("solid-rock") else "wall" if "adobe" in look else "bark" if "bark" in look else "timber" if "timber" in look else "iron" if "metal" in look else "mud" if "mud" in look else "bone" if "skulls" in look else look
    if key not in _mat:
        _mat[key] = {"stone": stone, "masonry": masonry, "wall": wall, "timber": wood, "log": lambda: wood("#33251a", "#7a6047", "#b39a7c", "log"), "bark": lambda: wood("#1b1510", "#453a2c", "#7b6f5c", "bark"), "iron": iron, "bone": bone, "mud": stone, "crowd": cloth}.get(key, lambda: green(key if key in ("leaf", "blade") else "under"))()
    return key, _mat[key]


def rocks():
    z, out = np.load(RAW / "rocks.npz"), []
    for i in range(8):
        P = z[f"P{i}"]
        o = mesh(f"rock{i}", P, z[f"F{i}"])
        o.data.materials.append(material("solid-rock")[1])
        out.append((o, np.ptp(P, axis=0).max()))
    return out


def build(shot, take, opt):
    things = json.loads((RAW / shot / "set.json").read_text())
    import base64
    R, trees = rocks(), []
    piles = [[] for _ in R]
    k = 0
    for t in things:
        if t["look"] in ("spear", "skulls-afar") or "carried" in t["look"] or (opt.get("hide") and opt["hide"] in t["look"]):
            continue
        M = np.frombuffer(base64.b64decode(t["at"]), np.float32).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
        M = np.array([C @ m @ CI for m in M])
        if t["look"] == "impostor":
            trees.append((np.array(t["kinds"], int), M))
            continue
        if t["look"] == "crowd":
            import watchers
            watchers.build(M, take["frames"], take["fps"])
            continue
        g = shape(t["shape"])
        if t["look"].startswith("solid-rock-2.6"):  # the app's light stones become heavy ones, each the same size as before
            s = np.ptp(g["position"], axis=0).max()
            for j, m in enumerate(M):
                size = np.linalg.norm(m[:3, 0]) * s
                q = (hash((round(m[0, 3], 2), round(m[1, 3], 2))) % 4) + (4 if size < 0.7 else 0)
                f = np.eye(4) * (s / R[q][1]); f[3, 3] = 1
                piles[q].append(m @ f)
            continue
        kind, mat = material(t["look"])
        F = g["index"].reshape(-1, 3)
        if kind == "timber":
            V, Q, W, F = logs(g["position"], F)
            if V is not None:
                o = mesh(f"log{k}", V, Q)
                q = o.data.attributes.new("grain", "FLOAT_VECTOR", "POINT"); q.data.foreach_set("vector", W.astype(np.float32).ravel())
                q = o.data.attributes.new("shade", "FLOAT_COLOR", "POINT"); q.data.foreach_set("color", np.ones(len(V) * 4, np.float32))
                o.data.materials.append(material("log")[1])
                if len(M) == 1:
                    o.matrix_world = Matrix(M[0])
                else:
                    many(f"many log{k}", o, M)
            if not len(F):
                continue
        o = mesh(f"{kind}{k}", g["position"], F, g.get("uv"), g.get("color"), smooth=kind not in ("wall", "timber"))
        if g.get("color") is None and kind != "bone":
            a = o.data.attributes.new("shade", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.ones(len(g["position"]) * 4, np.float32))
        o.data.materials.append(mat)
        if len(M) == 1:
            o.matrix_world = Matrix(M[0])
        else:
            many(f"many {kind}{k}", o, M)
        k += 1
    # distant trees stand as whole trees too
    shapes = json.loads((RAW / "trees.json").read_text()) if (RAW / "trees.json").exists() else None
    if trees and shapes and opt.get("trees", "1") == "1":
        for kinds, M in trees:
            for j, pair in enumerate(shapes):
                at = M[kinds == j]
                if not len(at):
                    continue
                rng = np.random.default_rng(j)
                turn = [Matrix(m) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") for m in at]
                for i, look in zip(pair, ("solid-bark", "leaf")):
                    g = shape(i)
                    o = mesh(f"far {look}{j}", g["position"], g["index"].reshape(-1, 3), g.get("uv"), g.get("color"))
                    o.data.materials.append(material(look)[1])
                    many(f"many far {look}{j}", o, turn)
    # gravel and broken stone near the lens, thrown by hand: many small, few large
    d = np.load(RAW / shot / "ground.npz")
    X, Y, Z, A, sp = d["X"], d["Y"], d["Z"], d["A"], d["sp"]
    rng = np.random.default_rng(11)
    ny, nx = X.shape
    eye = np.array([X[0].mean(), Z[0].mean()])
    dist = np.hypot(X - eye[0], Z - eye[1])
    area = np.abs(np.gradient(X, axis=0) * np.gradient(Z, axis=1) - np.gradient(X, axis=1) * np.gradient(Z, axis=0))
    fx, fz = X / 3.1, Z / 3.1
    clump = 0.5 + 0.5 * np.sin(fx * 2.1 + 3 * np.sin(fz * 0.7)) * np.sin(fz * 1.7 + 2 * np.sin(fx * 0.9 + 1))
    trod = A[:, 5].reshape(X.shape)
    base = (0.15 + 1.7 * clump**2) * (1 - 0.9 * trod) * (1 - 0.7 * sp[:, 1].reshape(X.shape)) * (1 + 1.5 * sp[:, 0].reshape(X.shape)) * (Y > 0.25)
    many_ = float(opt.get("gravel", 1))
    for low, high, per, reach in ((0.008, 0.028, 70.0, 9.0), (0.028, 0.08, 16.0, 22.0), (0.08, 0.22, 1.3, 60.0), (0.22, 0.60, 0.07, 140.0)):
        w = base * area * (dist < reach) * per * many_
        n = min(int(w.sum()), 34000)
        if n < 1:
            continue
        at = rng.choice(w.size, n, p=(w / w.sum()).ravel())
        size = low * (high / low) ** (rng.random(n) ** 1.9)
        kind = rng.integers(4, 8, n)
        for i in range(n):
            y, x = divmod(at[i], nx)
            q = Matrix.Translation((X[y, x], -Z[y, x], Y[y, x] + size[i] * rng.uniform(-0.12, 0.12))) @ Matrix.Rotation(rng.uniform(0, 6.283), 4, "Z") @ Matrix.Rotation(rng.normal(0, 0.35), 4, "X")
            s = size[i] / R[kind[i]][1]
            piles[kind[i]].append(np.array(q @ Matrix.Diagonal((s, s * rng.uniform(0.7, 1), s * rng.uniform(0.6, 1), 1))))
    for i, p in enumerate(piles):
        if p:
            many(f"stones{i}", R[i][0], p)
        else:
            R[i][0].hide_render = True
    B.log("stones", sum(map(len, piles)))


# ---------------------------------------------------------------- water, thunder, magic

#: called with the frame number before each picture is taken
EACH = []


def water(shot, take, opt):
    """Real wave shapes near the lens, a plain rippled sheet beyond."""
    d = np.load(RAW / shot / "ground.npz")
    m, n = new("water")
    pos = n.n("NewGeometry").outputs["Position"]
    p = n.n("BsdfPrincipled")
    p.inputs["Base Color"].default_value = (0.008, 0.020, 0.016, 1)
    p.inputs["Roughness"].default_value = 0.06
    p.inputs["IOR"].default_value = 1.333
    p.inputs["Specular IOR Level"].default_value = 0.5
    t = n.n("Value").outputs[0]
    drift = n.n("CombineXYZ", [n.m("MULTIPLY", t, 0.25), n.m("MULTIPLY", t, 0.16), n.m("MULTIPLY", t, 0.20)])
    a = n.noise(n.v("ADD", pos, drift), 1.7, 6.0, 0.55)
    b = n.noise(n.v("ADD", n.times(pos, 0.31), n.times(drift, -0.6)), 1.0, 5.0, 0.55)
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.35, "Distance": 0.10, "Height": n.m("ADD", a, n.m("MULTIPLY", b, 1.6))}))
    S.finish(n, p)
    fps = take["fps"]
    value = t.node
    X, Z = d["X"], d["Z"]
    e = np.array([X[0].mean(), Z[0].mean()])
    bpy.ops.mesh.primitive_plane_add(size=24000, location=(0, 0, -0.10))
    far = bpy.context.object
    far.data.materials.append(m)
    calm = opt.get("sea") != "1"
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    o = bpy.context.object
    w = o.modifiers.new("sea", "OCEAN")
    w.geometry_mode = "GENERATE"
    w.resolution = w.viewport_resolution = 7 if shot.startswith("sw") else 16  # 16 is 3.3 million triangles, far too many behind a crowd of people
    w.spatial_size = 34
    w.repeat_x = w.repeat_y = 5
    w.wave_scale = 0.15 if calm else 0.9
    w.wind_velocity, w.wave_scale_min, w.choppiness, w.damping = (4.2, 0.02, 1.0, 0.3) if calm else (8.0, 0.02, 1.2, 0.2)
    w.random_seed = 4
    o.location = (e[0], -e[1], 0.0)
    o.data.materials.append(m)

    def go(f):
        w.time = f / fps * (0.9 if calm else 1.0) + 3
        value.outputs[0].default_value = f / fps
    EACH.append(go)


def lightning(take):
    """The Thors, far off: each a figure of light under its own bolt. It writhes slowly, it never flashes."""
    from people import curves
    rock = json.loads((ROOT / "public/assets/greenland/terrain.json").read_text())["rock"]
    base = rock[2]
    fps = take["fps"]
    glow, n = new("bolt")
    e = n.n("Emission", [(0.50, 0.70, 1.0), 150.0])
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], e)
    halo, n = new("halo")
    lw = n.n("LayerWeight", [0.5]).outputs["Facing"]
    s = n.m("MULTIPLY", n.m("POWER", n.m("SUBTRACT", 1.0, lw), 7.0), 0.55)
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("AddShader", [n.n("Emission", [(0.35, 0.55, 1.0), s]), n.n("BsdfTransparent")]))
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "public/assets/models/figure.glb"))
    fig = max((o for o in bpy.data.objects if o not in old and o.type == "MESH"), key=lambda o: len(o.data.vertices))
    body, n = new("thor")
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("Emission", [(0.62, 0.80, 1.0), 9.0]))
    P = np.array([fig.matrix_world @ v.co for v in fig.data.vertices])
    P = (P - [P[:, 0].mean(), P[:, 1].mean(), P[:, 2].min()]) * (6.0 / np.ptp(P[:, 2]))
    fig = mesh("thor", P, np.array([t.vertices[:] for t in (fig.data.calc_loop_triangles(), fig.data.loop_triangles)[1]]))
    for o in [o for o in bpy.data.objects if o not in old and o != fig]:
        bpy.data.objects.remove(o)
    fig.data.materials.append(body); fig.hide_render = True
    K, B_ = 60, 7
    obs = []
    for i in range(6):
        o = curves(f"bolt{i}", np.zeros((B_, K, 3)), np.full(B_, 0.3), np.ones((B_, 3)), taper=0.2)
        o.data.materials.append(glow)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16)
        h = bpy.context.object; h.data.materials.append(halo); bpy.ops.object.shade_smooth()
        c = fig.copy(); c.hide_render = False; bpy.context.collection.objects.link(c); c.rotation_euler = (0, 0, i * 1.9)
        li = bpy.data.lights.new("bolt", "POINT"); li.energy, li.color, li.shadow_soft_size = 2.4e6, (0.45, 0.68, 1.0), 4
        l = bpy.data.objects.new("bolt", li); bpy.context.collection.objects.link(l)
        obs.append((o, h, c, l))
    rng = np.random.default_rng(3)
    seeds = rng.uniform(0, 100, (6, B_, 3, 5))

    def go(f):
        t = f / fps
        for i, (o, h, c, l) in enumerate(obs):
            a = i * 1.047 + t * 0.10 + np.sin(t * 0.21 + i) * 0.3
            r = 62 + 16 * np.sin(i * 2.3)
            at = np.array([rock[0] + np.cos(a) * r, -(rock[1] + np.sin(a) * r * 0.8), base + 66 + 13 * np.sin(i * 1.7 + t * 0.23)])
            P = np.zeros((B_, K, 3))
            y = np.linspace(0, 1, K)
            for b in range(B_):
                w = np.zeros((K, 3))
                for q, (fr, am) in enumerate(((2, 9), (5, 5), (11, 2.6), (23, 1.3), (47, 0.7))):
                    for x in range(3):
                        g = seeds[i, b if b else 0, x, q]
                        w[:, x] += am * np.sin(y * fr * 2.1 + g + t * (0.6 + 0.25 * q)) * np.sin(y * fr * 1.3 + g * 1.7 - t * 0.5)
                w *= np.minimum(1, y * 5)[:, None]
                top = np.array([0, 0, 95.0])
                if b == 0:
                    P[b] = at + y[:, None] * top + w
                else:  # branches leave the main bolt and die out
                    k0 = int(8 + (seeds[i, b, 0, 0] * 7) % 40)
                    d = np.array([np.cos(seeds[i, b, 1, 1]), np.sin(seeds[i, b, 1, 1]), -0.5]) * (14 + seeds[i, b, 2, 2] % 16)
                    P[b] = P[0][k0] + y[:, None] * d + w * 0.35
            o.data.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel())
            R = np.array([0.17] + [0.055] * (B_ - 1))[:, None] * (1 - 0.6 * y[None])
            o.data.attributes["radius"].data.foreach_set("value", (np.broadcast_to(R, (B_, K)) * (0.85 + 0.15 * np.sin(t * 5 + i * 2))).astype(np.float32).ravel())
            o.data.update_tag()
            h.location = c.location = l.location = at
            h.scale = (8, 8, 11)
            c.location = at - np.array([0, 0, 4.0])
    EACH.append(go)


def beam(take):
    """A column of warm light standing in the desert, with sparks rising in it."""
    b = take["beam"]
    land = json.loads((RAW / "land.json").read_text())
    H = np.fromfile(RAW / "height.f32", np.float32).reshape(land["n"], land["n"])
    s = (land["n"] - 1) / (2 * land["half"])
    x, z = b["at"]
    y = float(H[int((z + land["half"]) * s), int((x + land["half"]) * s)])
    m, n = new("beam")
    o = n.n("TexCoord").outputs["Object"]
    sep = n.n("SeparateXYZ", [o])
    k, t = n.n("Value"), n.n("Value")
    a = n.n("CombineXYZ", [n.times(sep.outputs[0], 1.0) if False else sep.outputs[0], sep.outputs[1], n.m("SUBTRACT", n.m("MULTIPLY", sep.outputs[2], 0.05), n.m("MULTIPLY", t, 0.35))])
    f = n.m("POWER", n.noise(a, 2.2, 5.0, 0.6), 2.2)
    face = n.m("POWER", n.m("SUBTRACT", 1.0, n.n("LayerWeight", [0.5]).outputs["Facing"]), 2.4)
    fade = n.step(26.0, 0.0, sep.outputs[2])
    st = n.m("MULTIPLY", n.m("MULTIPLY", n.m("MULTIPLY", f, face), fade), n.m("MULTIPLY", k, 5.0))
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("AddShader", [n.n("Emission", [(1.0, 0.60, 0.24), st]), n.n("BsdfTransparent")]))
    parts = []
    for r in (1.2, 2.3, 3.4):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=30, location=(x, -z, y + 14), vertices=96, end_fill_type="NOTHING")
        c = bpy.context.object; bpy.ops.object.shade_smooth()
        c.data.transform(__import__("mathutils").Matrix.Translation((0, 0, 15))); c.location.z = y - 1
        c.data.materials.append(m); c.visible_shadow = False; parts.append(c)
    spark, n = new("spark")
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("Emission", [(1.0, 0.62, 0.25), 45.0]))
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=1)
    one = bpy.context.object; one.data.materials.append(spark)
    rng = np.random.default_rng(7); R = rng.random((420, 4))
    from mathutils import Matrix as Mx
    ob = many("sparks", one, [np.eye(4)] * len(R))
    li = bpy.data.lights.new("beam", "POINT"); li.color, li.shadow_soft_size = (1.0, 0.62, 0.28), 2.0
    l = bpy.data.objects.new("beam", li); l.location = (x, -z, y + 3.5); bpy.context.collection.objects.link(l)
    fps = take["fps"]
    st_ = lambda a, b_, v: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, (v - a) / (b_ - a))))
    ramp = lambda r, v: r[0] + (r[1] - r[0]) * st_(r[2], r[2] + r[3], v)

    def go(fr):
        v = fr / fps
        q = ramp(b["up"], v) * ramp(b["down"], v)
        k.outputs[0].default_value, t.outputs[0].default_value = q, v
        li.energy = 2600 * q
        h = (R[:, 1] + v * (0.10 + 0.16 * R[:, 2])) % 1
        an = R[:, 2] * 6.283 + v * (0.5 + R[:, 0]) + h * 2
        rr = 3.1 * np.sqrt(R[:, 0])
        P = np.column_stack([x + np.cos(an) * rr, -z + np.sin(an) * rr, y + h * 9])
        z_ = 0.016 * np.sin(h * np.pi) * q * (0.4 + R[:, 3])
        ob.data.vertices.foreach_set("co", P.astype(np.float32).ravel())
        ob.data.attributes["size"].data.foreach_set("vector", np.repeat(np.maximum(z_, 1e-5), 3).astype(np.float32))
        ob.data.update_tag()
    EACH.append(go)


def gusts(shot, take, opt):
    """Sheets of blown sand between the lens and the people."""
    d = np.fromfile(RAW / shot / "take.f32", np.float32).reshape(take["frames"], -1).astype(float)
    M = d[len(d) // 2, :16].reshape(4, 4).T
    B4 = C @ M
    fps = take["fps"]
    vals = []
    for i, away in enumerate((1.6, 2.6, 4.2, 6.5, 9.0, 13.0, 19.0, 27.0)):
        m, n = new(f"gust{i}")
        uv = n.n("SeparateXYZ", [n.n("TexCoord").outputs["Object"]])
        v = n.n("Value")
        at = n.n("CombineXYZ", [n.m("ADD", n.m("MULTIPLY", uv.outputs[0], 0.9), v), n.m("ADD", n.m("MULTIPLY", uv.outputs[1], 2.6), n.m("MULTIPLY", v, 0.12)), i * 7.7])
        f = n.step(0.44, 0.80, n.noise(at, 0.55 if i > 3 else 0.9, 7.0, 0.62))
        edge = n.m("MULTIPLY", n.step(1.0, 0.55, n.m("ABSOLUTE", n.m("DIVIDE", uv.outputs[1], 1.0))), 1.0)
        a = n.m("MULTIPLY", n.m("MULTIPLY", f, edge), 0.42)
        n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("MixShader", [a, n.n("BsdfTransparent"), n.n("Emission", [tuple(np.array(S.AIR["sand"]) * 1.15)])]))
        s = away * 1.5
        o = mesh(f"gust{i}", np.array([[-2.2, -1, 0], [2.2, -1, 0], [2.2, 1, 0], [-2.2, 1, 0]], float), np.array([[0, 1, 2, 3]]))
        o.data.materials.append(m)
        o.matrix_world = Matrix(B4) @ Matrix.Translation((0, -0.15 * away, -away)) @ Matrix.Scale(s, 4)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        vals.append((v, 2.6 / s ** 0.75))

    def go(f):
        t = f / fps
        for v, k in vals:
            v.outputs[0].default_value = -t * k
        for v in S.AIR["winds"]:
            v.outputs[0].default_value = -t * 0.35
    EACH.append(go)


_still = build


def build(shot, take, opt):
    _still(shot, take, opt)
    d = np.load(RAW / shot / "ground.npz")
    if min(float(d["Y"].min()), float(d["GY"].min())) < 0.3 and opt.get("water", "1") == "1":
        water(shot, take, opt)
    if S.AIR["dust"]:
        gusts(shot, take, opt)
    if take.get("thors"):
        lightning(take)
    if take.get("beam"):
        beam(take)
