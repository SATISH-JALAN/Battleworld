"""The animals and plants that hunt, for the film camera."""
import bpy
import bmesh
import numpy as np

import people
import stage as S

#: scale size in metres, how strongly it stands out, skin or shell
HIDE = {"dinosaur": (0.045, 0.010, 0.62), "worm": (0.10, 0.016, 0.42), "snapper": (0.03, 0.005, 0.72), "bull": (0.012, 0.004, 0.75)}


def material(k):
    d = S.CREATURES / k
    size, deep, rough = HIDE[k]
    m = bpy.data.materials.new(k)
    m.use_nodes = True
    n = S.Net(m.node_tree)
    c = n.img(d / "col.png").outputs[0]
    orm = n.n("SeparateColor", [n.img(d / "orm.png", data=True)])
    rest = n.n("Attribute", attribute_name="rest").outputs["Vector"]
    big, mid, fine = n.noise(rest, 1.3, 8.0, 0.66), n.noise(rest, 9.0, 8.0, 0.68), n.noise(rest, 60.0, 5.0, 0.7)
    lum = n.v("DOT_PRODUCT", c, (0.2126, 0.7152, 0.0722))
    c = n.mix(0.25, c, n.n("CombineXYZ", [lum, lum, lum]))
    c = n.mix(n.m("MULTIPLY", n.step(0.42, 0.66, big), 0.5), c, n.v("MULTIPLY", c, (0.55, 0.50, 0.46)))
    c = n.mix(n.m("MULTIPLY", n.step(0.45, 0.70, mid), 0.5), c, n.v("MULTIPLY", c, (1.5, 1.42, 1.25)))
    vo = n.n("TexVoronoi", {"Vector": n.v("ADD", rest, n.times(n.n("TexNoise", {"Vector": rest, "Scale": 6.0}).outputs[1], size * 0.8)), "Scale": 1 / size, "Randomness": 0.85})
    ve = n.n("TexVoronoi", {"Vector": n.v("ADD", rest, n.times(n.n("TexNoise", {"Vector": rest, "Scale": 6.0}).outputs[1], size * 0.8)), "Scale": 1 / size, "Randomness": 0.85}, feature="DISTANCE_TO_EDGE")
    gap = n.step(0.0, 0.14, ve.outputs[0])
    tone = n.n("SeparateColor", [vo.outputs[1]]).outputs[0]
    c = n.times(c, n.m("MULTIPLY", n.m("ADD", 0.72, n.m("MULTIPLY", tone, 0.5)), n.m("ADD", 0.45, n.m("MULTIPLY", gap, 0.55))))
    up = n.n("SeparateXYZ", [n.n("NewGeometry").outputs["Normal"]]).outputs[2]
    dirt = n.m("MULTIPLY", n.step(0.44, 0.68, n.m("ADD", n.m("MULTIPLY", mid, 0.7), n.m("MULTIPLY", big, 0.3))), 0.55)
    dirt = n.m("MINIMUM", n.m("ADD", dirt, n.m("MULTIPLY", n.step(0.5, 1.0, up), n.m("MULTIPLY", mid, 0.5))), 0.9)
    c = n.mix(dirt, c, S.B.srgb({"snapper": "#3d3a22", "dinosaur": "#5a2f22"}.get(k, "#7d5e44")))
    c = n.times(c, n.m("ADD", 0.30, n.m("MULTIPLY", orm.outputs[0], 0.70)))
    if k == "dinosaur":  # deep red, also in full sun
        c = n.v("MULTIPLY", c, S.AIR.get("beast", (0.60, 0.40, 0.36)))
    if k == "bull":  # the skin under the fur
        c = n.v("MULTIPLY", c, (0.42, 0.40, 0.24))
    h = n.m("ADD", n.m("MULTIPLY", gap, 0.8), n.m("ADD", n.m("MULTIPLY", mid, 0.6), n.m("MULTIPLY", fine, 0.30)))
    nm = n.n("NormalMap", {"Strength": 1.4, "Color": n.img(d / "nrm.png", data=True)}, uv_map="UVMap")
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    n.put(p.inputs["Roughness"], n.m("MINIMUM", 0.95, n.m("ADD", n.m("ADD", n.m("MULTIPLY", orm.outputs[1], 0.6), rough * 0.45), n.m("MULTIPLY", n.m("SUBTRACT", fine, 0.5), 0.4))))
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.75, "Distance": deep, "Height": h, "Normal": nm}))
    if k == "dinosaur":
        p.inputs["Specular IOR Level"].default_value = 0.28
    p.inputs["Subsurface Weight"].default_value = 0.15
    p.inputs["Subsurface Radius"].default_value = (1.0, 0.5, 0.3)
    p.inputs["Subsurface Scale"].default_value = 0.012
    if k in ("worm", "snapper"):
        p.inputs["Coat Weight"].default_value = 0.35 if k == "worm" else 0.10
        p.inputs["Coat Roughness"].default_value = 0.18
    S.finish(n, people.embers(n, rest, p) if k == "dinosaur" else p, solid=people.forming(n, rest) if k == "dinosaur" else None)
    return m


def load(k):
    path = S.CREATURES / k / f"{k}.glb"
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in old]
    rig = next(o for o in new if o.type == "ARMATURE")
    body = max((o for o in new if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    for o in new:
        if o not in (rig, body):
            bpy.data.objects.remove(o)
    people.tidy(body)
    s = body.modifiers.new("fine", "SUBSURF"); s.levels = 0; s.render_levels = 1
    body.data.materials.clear(); body.data.materials.append(material(k))
    S.B.log(k, len(body.data.vertices), "points")
    return dict(rig=rig, skin=body, kit=None, hair=[], rest=people.rest_of(path), tints={})


def coat(src, who, M, n=110000):
    """Fur: every hair grows from the skin and follows the bones its root is tied to. Gives back what moves it, frame by frame."""
    body = src["skin"]
    if "fur" not in src:
        me = body.data
        g = lambda a, k, m, t: (lambda v: (a.foreach_get(k, v), v)[1])(np.empty(m, t))
        nv = len(me.vertices)
        P, N = g(me.vertices, "co", nv * 3, np.float32).reshape(-1, 3), g(me.vertices, "normal", nv * 3, np.float32).reshape(-1, 3)
        me.calc_loop_triangles()
        T = g(me.loop_triangles, "vertices", len(me.loop_triangles) * 3, np.int32).reshape(-1, 3)
        L = g(me.loop_triangles, "loops", len(me.loop_triangles) * 3, np.int32).reshape(-1, 3)
        uv = g(me.uv_layers[0].data, "uv", len(me.loops) * 2, np.float32).reshape(-1, 2)
        W = np.zeros((nv, len(body.vertex_groups)), np.float32)
        for v in me.vertices:
            for q in v.groups:
                W[v.index, q.group] = q.weight
        W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
        orm, col = S.picture(S.CREATURES / "bull" / "orm.png"), people.lin(S.picture(S.CREATURES / "bull" / "col.png"))
        at = lambda im, u: im[np.clip(((1 - u[:, 1]) * im.shape[0]).astype(int), 0, im.shape[0] - 1), np.clip((u[:, 0] * im.shape[1]).astype(int), 0, im.shape[1] - 1)]
        rng = np.random.default_rng(4)
        long_ = at(orm, uv[L].mean(1))[:, 2]
        area = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1)
        w = area * np.where(long_ > 0.05, 0.35 + 1.4 * long_, 0)
        t = rng.choice(len(T), n, p=w / w.sum())
        u = rng.dirichlet((1, 1, 1), n)[..., None]
        p, m = (P[T[t]] * u).sum(1), (N[T[t]] * u).sum(1)
        m /= np.linalg.norm(m, axis=1, keepdims=True)
        q = (uv[L[t]] * u).sum(1)
        l = at(orm, q)[:, 2]
        size = (0.034 + 0.30 * np.clip(l, 0, 1) ** 1.15) * rng.uniform(0.55, 1.25, n)
        # hair lies back toward the tail and hangs; the animal looks along -y in Blender
        tail = np.array([0, 1.0, -0.55])
        lie = tail - m * (m @ tail)[:, None]
        lie /= np.maximum(np.linalg.norm(lie, axis=1, keepdims=True), 1e-6)
        clump = np.stack([np.sin(p @ a * 38) for a in rng.normal(0, 1, (3, 3))], -1) * 0.35
        d = m * 0.62 + lie * 0.75 + clump * 0.6 + rng.normal(0, 0.16, (n, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        K = 6
        H = np.empty((n, K, 3), np.float32); H[:, 0] = p - m * 0.004
        for k in range(1, K):
            H[:, k] = H[:, k - 1] + d * (size / (K - 1))[:, None]
            d = d + np.array([0, 0.05, -0.26]) * (size / 0.15)[:, None] - m * 0.10 + rng.normal(0, 0.05, (n, 3))
            d /= np.linalg.norm(d, axis=1, keepdims=True)
        c = np.clip(at(col, q) * rng.lognormal(0, 0.42, (n, 1)) * np.array([0.34, 0.33, 0.17]), 0.002, 0.6)
        src["fur"] = (H, (W[T[t]] * u).sum(1), c, [g_.name for g_ in body.vertex_groups], rng.uniform(0.0008, 0.0016, n))
        src["fur look"] = people.hair_material("fur", rough=0.42)
    H, W, c, names, r = src["fur"]
    o = people.curves("fur", H, r, c, taper=0.15)
    o.data.materials.append(src["fur look"])
    D = {b: S.C @ M[:, i] @ np.linalg.inv(src["rest"][b]) @ S.CI for i, b in enumerate(who["bones"])}
    D = np.stack([D.get(b, np.broadcast_to(np.eye(4), (len(M), 4, 4))) for b in names], 1)  # frames, bones, 4, 4

    def go(f):
        A = np.einsum("nb,bij->nij", W, D[min(f, len(D) - 1)].astype(np.float32))
        X = np.einsum("nij,nkj->nki", A[:, :3, :3], H) + A[:, None, :3, 3]
        o.data.attributes["position"].data.foreach_set("vector", X.astype(np.float32).ravel())
        o.data.update_tag()
    return go
