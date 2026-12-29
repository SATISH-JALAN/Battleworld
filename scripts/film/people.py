"""The people of the story for the film camera: the same faces and bodies the app loads, with finer skin, real hair strands and wet eyes."""
import json
import struct

import bpy
import bmesh
import numpy as np
from mathutils import Matrix

import stage as S

# where a person's second picture holds what (scripts/human/finish.py, SPOT): left, top, size
SPOT = dict(gear=(0, 0, 0.5), cloth=(0.5, 0, 0.5), hair=(0, 0.5, 0.25), locks=(0.25, 0.5, 0.25), gear2=(0, 0.75, 0.25), horn=(0.25, 0.75, 0.25), eye=(0.5, 0.5, 0.25), teeth=(0.75, 0.5, 0.25), brow=(0.5, 0.75, 0.25), lash=(0.75, 0.75, 0.25))
B_ = S.B.srgb
BIG = {"hulk": 1.5, "doc_green": 1.4, "red_king": 1.5, "sea_giant": 2.2}
#: hairs in one lock, thickness in metres, how loosely they lie
#: people whose clothes and skin are clean: the main story's cast (worlds/saga.py adds them)
CLEAN = set()
HAIR = {"gladiator": (34, 0.000055, 0.0028), "hulk": (26, 0.00009, 0.0045), "doc_green": (26, 0.00009, 0.0042), "red_king": (60, 0.000085, 0.005), "sea_giant": (20, 0.00016, 0.006)}


def rest_of(path):
    """How each bone stands in the file, from its own inverse bind matrices."""
    b = path.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20 : 20 + n])
    blob = b[20 + n + 8 :]
    s = j["skins"][0]
    a = j["accessors"][s["inverseBindMatrices"]]
    v = j["bufferViews"][a["bufferView"]]
    m = np.frombuffer(blob, np.float32, a["count"] * 16, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, 4, 4).transpose(0, 2, 1)
    return {j["nodes"][k]["name"]: np.linalg.inv(m[i].astype(float)) for i, k in enumerate(s["joints"])}


def curves(name, P, radius, colour, taper=0.25):
    """P: strands, points along each, xyz. One hair is one curve."""
    n, k = P.shape[:2]
    c = bpy.data.hair_curves.new(name)
    c.add_curves([k] * n)
    c.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel())
    r = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")
    t = np.linspace(0, 1, k)
    r.data.foreach_set("value", (np.broadcast_to(radius, (n,))[:, None] * (1 - (1 - taper) * t**2)).astype(np.float32).ravel())
    a = c.attributes.new("tone", "FLOAT_COLOR", "CURVE")
    a.data.foreach_set("color", np.column_stack([colour, np.ones(n)]).astype(np.float32).ravel())
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    return o


def hair_material(name="hair", rough=0.32, wet=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = S.Net(m.node_tree)
    a = n.n("Attribute", attribute_name="tone", attribute_type="GEOMETRY")
    h = n.n("BsdfHairPrincipled", model="CHIANG", parametrization="COLOR")
    n.put(h.inputs["Color"], a.outputs["Color"])
    if FORM["on"] and FORM.get("wash"):  # hair turns to light with the rest, and goes strand by strand
        show = n.n("Attribute", attribute_name="show", attribute_type="OBJECT").outputs["Fac"]
        h.inputs["Roughness"].default_value = rough
        lit = n.n("AddShader", [h, n.n("Emission", [(*(tuple(np.array(FORM["colour"][:3]) ** 1.6)), 1.0), n.m("MULTIPLY", n.step(0.97, 0.55, show), FORM["wash"])])])
        S.finish(n, lit, solid=n.m("LESS_THAN", n.m("ADD", n.m("MULTIPLY", n.n("HairInfo").outputs["Random"], 0.36), 0.46), show))
        return m
    h.inputs["Roughness"].default_value = rough
    h.inputs["Radial Roughness"].default_value = 0.42
    h.inputs["Coat"].default_value = 0.15 + wet
    h.inputs["Random Roughness"].default_value = 0.2
    S.finish(n, h)
    return m


def strips(P, uv, F):
    """Splits the kit into its loose pieces. Returns a piece number for every point."""
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]]])
    lab = np.arange(len(P))
    for _ in range(400):  # the smallest number spreads through each piece
        was = lab.copy()
        np.minimum.at(lab, e[:, 0], was[e[:, 1]])
        np.minimum.at(lab, e[:, 1], lab[e[:, 0]])
        lab = lab[lab]
        if (lab == was).all():
            break
    return lab


def in_spot(uv, spot):
    x, y, s = SPOT[spot]
    return (uv[:, 0] > x) & (uv[:, 0] < x + s) & (uv[:, 1] > y) & (uv[:, 1] < y + s)


def strands(P, uv, F, col, model):
    """Every painted strip of hair becomes a lock of single hairs that follows it."""
    x, y, s = SPOT["locks"]
    pick = in_spot(uv, "locks")
    lab = strips(P, uv, F)
    count, thick, loose = HAIR.get(model, HAIR["hulk"])
    big = BIG.get(model, 1.0)
    along = 1 - (1 - (uv[:, 1] - y) / s)  # 0 at the root
    rng = np.random.default_rng(5)
    out, tone, rad = [], [], []
    order = np.argsort(lab[pick], kind="stable")
    ids = np.nonzero(pick)[0][order]
    cut = np.nonzero(np.diff(lab[ids]))[0] + 1
    K = 12
    tt = np.linspace(0, 1, K)
    h, w = col.shape[:2]
    for q in np.split(ids, cut):
        a = along[q]
        lv = np.unique(np.round(a, 3))
        if len(lv) < 3:
            continue
        L, R = [], []
        for v in lv:
            k = q[np.abs(a - v) < 2e-3]
            u = uv[k, 0]
            L.append(P[k[np.argmin(u)]]), R.append(P[k[np.argmax(u)]])
        L, R = np.array(L), np.array(R)
        g = lambda A: np.stack([np.interp(tt, (lv - lv[0]) / (lv[-1] - lv[0]), A[:, i]) for i in range(3)], -1)
        # smooth the bends of the few points a strip has
        L, R = g(L), g(R)
        for _ in range(2):
            for A in (L, R):
                A[1:-1] = (A[:-2] + 2 * A[1:-1] + A[2:]) / 4
        n = count
        f = rng.uniform(-0.12, 1.12, n)
        # hairs gather into a few finer locks toward the tip
        heads = rng.uniform(0, 1, 5)
        to = heads[np.abs(f[:, None] - heads[None]).argmin(1)]
        gather = (0.55 * tt[None] ** 1.3)
        ff = f[:, None] * (1 - gather) + to[:, None] * gather
        base = L[None] * (1 - ff[..., None]) + R[None] * ff[..., None]
        up = np.cross(L[1] - L[0], R[0] - L[0])
        up /= np.linalg.norm(up) + 1e-9
        wob = np.cumsum(rng.normal(0, 1, (n, K, 3)), 1) * (tt[None, :, None] ** 1.1) * 0.30 + rng.normal(0, 1, (n, 1, 3)) * 0.5 * tt[None, :, None]
        base = base + wob * loose * 0.5 + (rng.normal(0, 1, (n, 1)) * loose * 0.6 * (0.3 + 0.7 * tt[None]))[..., None] * up
        # not all equally long
        cutoff = rng.uniform(0.72, 1.05, n)
        p = np.empty_like(base)
        for i in range(3):
            for j in range(n):
                p[j, :, i] = np.interp(tt * min(1, cutoff[j]), tt, base[j, :, i])
        out.append(p)
        c = uv[q].mean(0)
        px = col[min(h - 1, int((y + 0.45 * s) * h)), np.clip((c[0] * w + rng.uniform(-6, 6, n)).astype(int), 0, w - 1)]
        tone.append(px)
        rad.append(np.full(n, thick) * rng.uniform(0.8, 1.25, n))
    if not out:
        return None
    return np.concatenate(out), np.concatenate(rad), np.concatenate(tone)


POINTS = {}  # how many points each hair of a model keeps: far away, a few are enough


def kept(P, uv, F, col, model):
    """The hairs of this person, from the last time they were made if nothing has changed since: making them takes ten seconds."""
    import hashlib
    glb = S.PEOPLE / model / f"{model}.glb"; key = hashlib.md5(repr((glb.stat().st_mtime_ns, glb.stat().st_size, HAIR.get(model, HAIR["hulk"]), BIG.get(model, 1.0), 1)).encode()).hexdigest()[:12]; f = S.RAW / "hair" / f"{model}_{key}.npz"
    if f.exists():
        z = np.load(f); q = (z["p"], z["r"], z["c"])
    else:
        q = strands(P, uv, F, col, model)
        if q is None:
            return None
        f.parent.mkdir(exist_ok=True); np.savez(f, p=q[0].astype(np.float32), r=q[1].astype(np.float32), c=q[2].astype(np.float32))
    n = POINTS.get(model, 12)
    return (q[0][:, np.linspace(0, q[0].shape[1] - 1, n).round().astype(int)], *q[1:]) if n < q[0].shape[1] else q


def brows(P, uv, F, col, model):
    pick = in_spot(uv, "brow")
    if not pick.any():
        return None
    x, y, s = SPOT["brow"]
    lab = strips(P, uv, F)
    ids = np.nonzero(pick)[0]
    ids = ids[np.argsort(lab[ids], kind="stable")]
    rng = np.random.default_rng(6)
    big = BIG.get(model, 1.0)
    out, tone = [], []
    h, w = col.shape[:2]
    for q in np.split(ids, np.nonzero(np.diff(lab[ids]))[0] + 1):
        v = np.round(uv[q, 1], 4)
        lv = np.unique(v)
        if len(lv) < 3 or len(lv) > 6:
            continue
        mid = np.array([P[q[v == t]].mean(0) for t in lv])
        if len(mid) != 3:
            mid = np.stack([np.interp(np.linspace(0, 1, 3), np.linspace(0, 1, len(mid)), mid[:, i]) for i in range(3)], -1)
        for _ in range(2):
            out.append(mid + rng.normal(0, 0.0005 * big, 3) + np.linspace(0, 1, 3)[:, None] * rng.normal(0, 0.0006 * big, 3))
            tone.append(col[min(h - 1, int(uv[q, 1].mean() * h)), min(w - 1, int(uv[q, 0].mean() * w))])
    if not out:
        return None
    return np.array(out), np.random.default_rng(1).uniform(0.00005, 0.00008, len(out)) * big, np.array(tone)


#: how dark and how grey the painted hair colour becomes on real strands: weeks without a wash
DULL = {"gladiator": (0.42, 0.62), "hulk": (0.55, 0.7), "doc_green": (0.55, 0.7), "red_king": (0.6, 0.7), "sea_giant": (0.6, 0.7)}


def worn(tone, model, seed=2):
    k, sat = DULL.get(model, (0.6, 0.7))
    rng = np.random.default_rng(seed)
    g = tone @ np.array([0.2126, 0.7152, 0.0722])
    t = (g[:, None] * (1 - sat) + tone * sat) * k * rng.lognormal(0, 0.28, (len(tone), 1))
    dust = rng.random((len(tone), 1)) < 0.06
    return np.clip(np.where(dust, t * 0.5 + 0.10, t), 0.001, 0.8)


def stubble(P, N, F, eyes, model):
    """A few days' beard on the jaw, chin and upper lip."""
    a, b = eyes
    E, d = (a + b) / 2, np.linalg.norm(a - b)
    q = (P - E) / d  # x across, y back (the face looks to -y), z up, in eye distances
    x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
    st = lambda lo, hi, v: np.clip((v - lo) / (hi - lo), 0, 1) ** 2 * (3 - 2 * np.clip((v - lo) / (hi - lo), 0, 1))
    top = -0.72 - 0.0 * x + 0.42 * st(0.55, 1.05, x)  # up toward the ears
    w = st(top + 0.05, top - 0.10, z) * st(-2.35, -2.0, z) * st(1.25, 0.95, y) * (N[:, 2] > -0.92)
    lip = ((q[:, 0] / 0.46) ** 2 + ((z + 1.18) / 0.15) ** 2 < 1) & (y < 0.35)
    w = np.where(lip, 0, w)
    w *= 1 - 0.55 * st(0.18, 0.42, x) * st(-1.05, -0.85, z)
    area = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
    f = area * w[F].mean(1)
    rng = np.random.default_rng(8)
    n = 11000
    t = rng.choice(len(F), n, p=f / f.sum())
    u = rng.dirichlet((1, 1, 1), n)
    p, m = (P[F[t]] * u[..., None]).sum(1), (N[F[t]] * u[..., None]).sum(1)
    down = np.array([0, 0.25, -1.0]) + rng.normal(0, 0.28, (n, 3))
    L = rng.uniform(0.0012, 0.0034, n)[:, None]
    dr = m * 0.75 + down * 0.6
    dr /= np.linalg.norm(dr, axis=1, keepdims=True)
    dr2 = dr + np.array([0, 0, -0.5]); dr2 /= np.linalg.norm(dr2, axis=1, keepdims=True)
    S_ = np.stack([p - m * 0.0002, p + dr * L * 0.5, p + dr * L * 0.5 + dr2 * L * 0.5], 1)
    c = np.array([0.085, 0.052, 0.030]) * rng.lognormal(0, 0.45, (n, 1))
    return S_, np.full(n, 0.000042) * rng.uniform(0.8, 1.25, n), c


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def skin_material(model, tint=None, files=None):
    d = files or S.PEOPLE / model
    big = BIG.get(model, 1.0)
    m = bpy.data.materials.new(f"skin {model} {tint or ''}")
    m.use_nodes = True
    n = S.Net(m.node_tree)
    col = n.img(d / "skin_col.webp")
    orm = n.n("SeparateColor", [n.img(d / "skin_orm.webp", data=True)])
    rest = n.n("Attribute", attribute_name="rest").outputs["Vector"]
    c = col.outputs[0]
    if tint:
        lum = n.v("DOT_PRODUCT", c, (0.2126, 0.7152, 0.0722))
        h = tint.lstrip("#")
        t = lin(np.array([int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]))
        t = t / (t @ [0.2126, 0.7152, 0.0722])
        c = n.mix(0.92, c, n.times(tuple(t), lum))
    # skin is never one colour: blood near the surface, sun, spots, dirt that sticks where sweat dried
    human = model == "gladiator" or model in CLEAN; neat = 0.0 if model in CLEAN else 1.0; own = 0.45 if model in CLEAN else 1.0
    blot = n.noise(rest, 13 / big, 6.0, 0.62)
    mott = n.noise(rest, 60 / big, 5.0, 0.68)
    fine = n.noise(rest, 260 / big, 4.0, 0.7)
    lum = n.v("DOT_PRODUCT", c, (0.2126, 0.7152, 0.0722))
    c = n.mix((0.22 if human else 0.10) * own, c, n.n("CombineXYZ", [lum, lum, lum]))
    c = n.mix(n.m("MULTIPLY", n.step(0.40, 0.68, blot), 0.45 * own), c, n.v("MULTIPLY", c, (1.12, 0.80, 0.70) if human else (0.80, 0.90, 0.70)))
    c = n.mix(n.m("MULTIPLY", n.step(0.40, 0.70, mott), 0.50 * own), c, n.v("MULTIPLY", c, (0.70, 0.62, 0.56) if human else (0.60, 0.64, 0.58)))
    c = n.mix(n.m("MULTIPLY", n.step(0.55, 0.30, fine), 0.35), c, n.v("MULTIPLY", c, (1.30, 1.27, 1.22)))
    spot = n.n("TexVoronoi", {"Vector": rest, "Scale": 150 / big})
    sp = n.m("MULTIPLY", n.step(0.34, 0.12, spot.outputs[0]), n.m("GREATER_THAN", n.n("SeparateColor", [spot.outputs[1]]).outputs[0], 0.72))
    c = n.mix(n.m("MULTIPLY", sp, 0.42), c, n.v("MULTIPLY", c, (0.52, 0.40, 0.32)))
    smear = n.noise(n.v("MULTIPLY", rest, (1.0, 1.0, 0.45)), 9.0 / big, 9.0, 0.70)
    dirt = n.m("MULTIPLY", n.step(0.47, 0.70, n.m("ADD", n.m("MULTIPLY", smear, 0.78), n.m("MULTIPLY", mott, 0.22))), 0.78)
    sep = n.n("SeparateXYZ", [rest])
    tall = {"gladiator": 1.85, "hulk": 2.45, "doc_green": 2.4, "red_king": 2.9}.get(model, 2.4)
    legs = n.step(0.42 * tall, 0.05 * tall, sep.outputs[2])
    dirt = n.m("MINIMUM", n.m("ADD", dirt, n.m("MULTIPLY", legs, n.m("ADD", 0.25, n.m("MULTIPLY", smear, 0.6)))), 0.92)
    c = n.mix(n.m("MULTIPLY", dirt, neat), c, n.mix(mott, B_("#2b1a10"), B_("#8a6749")))
    ao = orm.outputs[0]
    c = n.times(c, n.m("ADD", 0.38, n.m("MULTIPLY", ao, 0.62)))
    # pores, and the fine net of lines between them
    vo = n.n("TexVoronoi", {"Vector": rest, "Scale": 620 / big}, feature="F1", distance="EUCLIDEAN")
    ln = n.n("TexVoronoi", {"Vector": n.v("ADD", rest, n.times(n.n("TexNoise", {"Vector": rest, "Scale": 260 / big}).outputs[1], 0.0016)), "Scale": 290 / big}, feature="DISTANCE_TO_EDGE")
    pit, crease = n.step(0.0, 0.55, vo.outputs[0]), n.step(0.0, 0.10, ln.outputs[0])
    lump = n.noise(rest, 120 / big, 4.0, 0.66)
    height = n.m("ADD", n.m("ADD", n.m("MULTIPLY", pit, 0.40), n.m("MULTIPLY", crease, 0.50)), n.m("MULTIPLY", lump, 1.7))
    nm = n.n("NormalMap", {"Strength": 1.45, "Color": n.img(d / "skin_nrm.webp", data=True)}, uv_map="UVMap")
    bump = n.n("Bump", {"Strength": 0.60, "Distance": 0.0011 * big, "Height": height, "Normal": nm})
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    sweat = n.step(0.44, 0.62, n.noise(rest, 7.5 / big, 7.0, 0.66))
    bead = n.step(0.42, 0.20, n.n("TexVoronoi", {"Vector": rest, "Scale": 240 / big}).outputs[0])
    r = n.m("ADD", n.m("MULTIPLY", orm.outputs[1], 0.90), n.m("MULTIPLY", n.m("SUBTRACT", 0.45, sweat), 0.34))
    r = n.m("ADD", r, n.m("ADD", n.m("MULTIPLY", dirt, 0.42), n.m("MULTIPLY", n.m("SUBTRACT", fine, 0.5), 0.35)))
    n.put(p.inputs["Roughness"], n.m("MINIMUM", n.m("MAXIMUM", r, 0.22), 0.95))
    n.put(p.inputs["Normal"], bump)
    p.subsurface_method = "RANDOM_WALK"
    p.inputs["Subsurface Weight"].default_value = 0.55
    p.inputs["Subsurface Radius"].default_value = (1.0, 0.36, 0.20) if human else (0.75, 0.85, 0.35)
    p.inputs["Subsurface Scale"].default_value = 0.0026 * big
    p.inputs["Specular IOR Level"].default_value = 0.40
    n.put(p.inputs["Coat Weight"], n.m("MULTIPLY", n.m("MULTIPLY", sweat, n.m("SUBTRACT", 1.0, dirt)), n.m("ADD", 0.12, n.m("MULTIPLY", bead, 0.30))))
    p.inputs["Coat Roughness"].default_value = 0.18
    S.finish(n, embers(n, rest, p), solid=forming(n, rest))
    return m


def kit_material(model, files=None):
    d = files or S.PEOPLE / model
    big = BIG.get(model, 1.0)
    m = bpy.data.materials.new(f"kit {model}")
    m.use_nodes = True
    n = S.Net(m.node_tree)
    im = n.img(d / "kit_col.webp")
    orm = n.n("SeparateColor", [n.img(d / "kit_orm.webp", data=True)])
    rest = n.n("Attribute", attribute_name="rest").outputs["Vector"]
    uv = n.n("SeparateXYZ", [n.n("UVMap", uv_map="UVMap")])
    k = n.n("CombineXYZ", [uv.outputs[0], uv.outputs[1], 0])
    low = n.m("LESS_THAN", uv.outputs[1], 0.5)
    band = n.m("MULTIPLY", low, n.m("GREATER_THAN", uv.outputs[1], 0.25))
    eye = n.m("MULTIPLY", band, n.m("MULTIPLY", n.m("GREATER_THAN", uv.outputs[0], 0.5), n.m("LESS_THAN", uv.outputs[0], 0.75)))
    teeth = n.m("MULTIPLY", band, n.m("GREATER_THAN", uv.outputs[0], 0.75))
    cloth = n.m("MULTIPLY", n.m("SUBTRACT", 1.0, low), n.m("GREATER_THAN", uv.outputs[0], 0.5))
    k_ = 0.12 if model in CLEAN else 1.0  # how much of the dirt, dust and scratches of the first film's fighters these clothes have
    worn = n.m("MULTIPLY", n.step(0.46, 0.74, n.noise(rest, 11, 9.0, 0.68)), n.m("MULTIPLY", n.m("SUBTRACT", 1.0, low), 0.6 * k_))
    c = n.mix(worn, im.outputs[0], (0.13, 0.085, 0.055))
    g = n.v("DOT_PRODUCT", c, (0.2126, 0.7152, 0.0722))
    c = n.mix(n.m("MULTIPLY", cloth, 0.55 * k_), c, n.times((1.12, 0.98, 0.86), g))  # sun and dust have taken the colour out of the cloth
    c = n.times(c, n.m("MULTIPLY", n.m("ADD", 0.35, n.m("MULTIPLY", orm.outputs[0], 0.65)), n.m("SUBTRACT", 1.0, n.m("MULTIPLY", teeth, 0.45))))
    # threads of the cloth, grain of the leather
    weave = n.n("TexMagic", {"Vector": rest, "Scale": 900 / big, "Distortion": 0.6}, turbulence_depth=1).outputs[1]
    grain = n.n("TexVoronoi", {"Vector": rest, "Scale": 420 / big}, feature="DISTANCE_TO_EDGE").outputs[0]
    dents = n.noise(rest, 60, 6.0, 0.62)
    h = n.m("ADD", n.m("ADD", n.m("MULTIPLY", weave, n.m("MULTIPLY", cloth, 0.8)), n.m("MULTIPLY", n.step(0.0, 0.12, grain), n.m("MULTIPLY", n.m("SUBTRACT", 1.0, low), 0.35))), n.m("MULTIPLY", dents, n.m("MULTIPLY", n.m("SUBTRACT", 1.0, low), 1.2)))
    nm = n.n("NormalMap", {"Strength": 1.0, "Color": n.img(d / "kit_nrm.webp", data=True)}, uv_map="UVMap")
    bump = n.n("Bump", {"Strength": 0.35, "Distance": 0.0009, "Height": h, "Normal": nm})
    p = n.n("BsdfPrincipled")
    metal = n.step(0.70, 0.86, orm.outputs[2])
    # metal that has seen fights: thin bright scratches, brown stains, dust in every hollow
    cut = n.noise(n.v("MULTIPLY", rest, (260, 22, 60)), 1.0, 3.0, 0.7)
    cut2 = n.noise(n.v("MULTIPLY", rest, (30, 240, 190)), 1.0, 3.0, 0.7)
    scratch = n.m("MAXIMUM", n.step(0.66, 0.72, cut), n.step(0.67, 0.73, cut2))
    stain = n.step(0.44, 0.62, n.noise(rest, 26, 8.0, 0.70))
    hollow = n.step(0.75, 0.35, orm.outputs[0])
    c = n.mix(n.m("MULTIPLY", metal, 0.45 * k_), c, B_("#5b5652"))
    c = n.mix(n.m("MULTIPLY", metal, n.m("MULTIPLY", stain, 0.70 * k_)), c, B_("#4a2d1c"))
    c = n.mix(n.m("MULTIPLY", metal, n.m("MULTIPLY", scratch, 0.55 * (0.35 if k_ < 1 else 1))), c, B_("#b5aea6"))
    c = n.mix(n.m("MULTIPLY", hollow, 0.65 * (0.4 if k_ < 1 else 1)), c, B_("#22160f"))
    n.put(p.inputs["Base Color"], n.times(c, n.m("SUBTRACT", 1.0, n.m("MULTIPLY", eye, 0.28))))
    n.put(p.inputs["Metallic"], n.m("MULTIPLY", metal, n.m("SUBTRACT", 1.0, n.m("MAXIMUM", worn, n.m("MAXIMUM", n.m("MULTIPLY", stain, 0.8 * k_), n.m("MULTIPLY", hollow, 0.3 if k_ < 1 else 1.0))))))
    r = n.m("ADD", orm.outputs[1], n.m("ADD", n.m("MULTIPLY", worn, 0.3), n.m("MULTIPLY", metal, n.m("ADD", 0.10 * k_, n.m("MULTIPLY", stain, 0.35 * k_)))))
    n.put(p.inputs["Roughness"], n.m("ADD", n.m("MULTIPLY", r, n.m("SUBTRACT", 1.0, eye)), n.m("MULTIPLY", eye, 0.30)))
    n.put(p.inputs["Coat Weight"], n.m("MULTIPLY", eye, 0.22))  # a full mirror would show the whole film lamp, and the eye would glow
    n.put(p.inputs["Specular IOR Level"], n.m("SUBTRACT", 0.5, n.m("MULTIPLY", eye, 0.38)))
    p.inputs["Coat Roughness"].default_value = 0.03
    n.put(p.inputs["Normal"], bump)
    n.put(p.inputs["Subsurface Weight"], n.m("MULTIPLY", n.m("ADD", eye, teeth), 0.4))
    p.inputs["Subsurface Radius"].default_value = (1, 0.5, 0.4)
    p.inputs["Subsurface Scale"].default_value = 0.002
    S.finish(n, embers(n, rest, p), solid=forming(n, rest, n.m("GREATER_THAN", im.outputs[1], 0.42)))
    return m


def tidy(ob):
    """One closed surface of four-sided faces again, as before it was packed for the graphics card. Remembers where each point rests."""
    me = ob.data
    for a in ("custom_normal", "sharp_edge", "sharp_face"):
        if a in me.attributes:
            me.attributes.remove(me.attributes[a])
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.join_triangles(bm, faces=bm.faces, angle_face_threshold=0.9, angle_shape_threshold=0.9, cmp_uvs=True, cmp_seam=False)
    for q in bm.faces:
        q.smooth = True
    bm.to_mesh(me); bm.free()
    r = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); r.data.foreach_set("vector", co)


#: set by shoot.py when somebody takes shape out of light in this shot, or fades into it
FORM = {"on": False, "colour": (0.08, 1.0, 0.35)}


def edge(n, rest):
    """Where the body is at this moment: a slow large pattern with fine grain in it, compared with `show`."""
    show = n.n("Attribute", attribute_name="show", attribute_type="OBJECT").outputs["Fac"]
    f = n.m("ADD", n.m("MULTIPLY", n.m("ADD", n.m("MULTIPLY", n.noise(rest, 3.2, 3.0, 0.5), 0.62), n.m("MULTIPLY", n.noise(rest, 38.0, 6.0, 0.7), 0.38)), 2.0), -0.50)
    return show, n.m("SUBTRACT", f, n.m("SUBTRACT", n.m("MULTIPLY", show, 1.3), 0.15))


def forming(n, rest, solid=None):
    """Those who arrive by magic, or change, dissolve in drifting light. `show` is written on the object, frame by frame."""
    if not FORM["on"]:
        return solid
    here = n.m("LESS_THAN", edge(n, rest)[1], 0.0)
    return n.m("MULTIPLY", here, solid) if solid is not None else here


def embers(n, rest, shader):
    """Light under the skin of somebody who changes: strongest where the body is about to go, never so bright that the shape is lost."""
    if not FORM["on"]:
        return shader
    show, d = edge(n, rest)
    going = n.m("LESS_THAN", show, 0.985)
    k = n.m("MULTIPLY", n.step(-0.16, 0.0, d), going)
    rim = n.m("MULTIPLY", n.n("LayerWeight", {"Blend": 0.35}).outputs["Facing"], n.m("MULTIPLY", n.m("SUBTRACT", 1.0, show), going))
    inside = n.m("MULTIPLY", n.n("NewGeometry").outputs["Backfacing"], going)  # through the holes one sees light, not the dark inside of a head
    c = tuple(np.array(FORM["colour"][:3]) ** 1.6)
    glow = n.m("ADD", n.m("MULTIPLY", inside, 2.4), n.m("ADD", n.m("MULTIPLY", k, 2.6), n.m("MULTIPLY", rim, 1.5)))
    if FORM.get("wash"):  # the whole body becomes light before it breaks up, so that no half a face is ever seen
        glow = n.m("ADD", glow, n.m("MULTIPLY", n.step(0.97, 0.55, show), FORM["wash"]))
    return n.n("AddShader", [shader, n.n("Emission", [(*c, 1.0), glow])])


def load(model):
    """One person ready to copy: skin, kit and hair as separate objects, standing in the file's own pose."""
    folder = S.PEOPLE / model
    path = folder / f"{model}.glb"
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in old]
    rig = next(o for o in new if o.type == "ARMATURE")
    skin = next(o for o in new if o.type == "MESH" and o.name.startswith("skin"))
    kit = next(o for o in new if o.type == "MESH" and o.name.startswith("kit"))
    for o in new:
        if o not in (rig, skin, kit):
            bpy.data.objects.remove(o)
    col = lin(S.picture(folder / "kit_col.webp").astype(np.float32))
    # hair first, from the strips; then the strips go
    me = kit.data
    P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
    F = np.array([p.vertices[:] for p in me.polygons])
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
    luv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", luv); luv = luv.reshape(-1, 2)
    uv = np.zeros((len(P), 2)); uv[lv] = luv; uv[:, 1] = 1 - uv[:, 1]
    hair = []
    for f, tag in ((kept, "hair"), (brows, "brow")):
        q = f(P, uv, F, col, model)
        if q:
            o = curves(f"{tag} {model}", q[0], q[1], worn(q[2], model) * (0.45 if tag == "brow" else 1))
            hair.append(o)
            S.B.log(model, tag, len(q[0]), "hairs")
    gone = in_spot(uv, "locks") | (in_spot(uv, "brow") if len(hair) > 1 else False)
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(gone)[0]], context="VERTS")
    bm.to_mesh(me); bm.free()
    for ob in (skin, kit):
        tidy(ob)
        if ob is skin:
            s = ob.modifiers.new("fine", "SUBSURF"); s.levels = 0; s.render_levels = 1
    if model == "gladiator":
        me = skin.data
        P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
        N = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3)
        me.calc_loop_triangles()
        T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", T)
        e = [np.array(rig.data.bones[k].head_local) for k in ("eyeL", "eyeR")]
        hair.append(curves("stubble", *stubble(P, N, T.reshape(-1, 3), e, model)))
    S.B.log(model, len(skin.data.vertices), "+", len(kit.data.vertices), "points")
    return dict(rig=rig, skin=skin, kit=kit, hair=hair, rest=rest_of(path))


def keys(ob, path, V, start=0, single=False):
    """Writes one value per frame, straight into the animation."""
    ad = ob.animation_data or ob.animation_data_create()
    if not ad.action:
        ad.action = bpy.data.actions.new(ob.name)
        slot = ad.action.slots.new(id_type="OBJECT", name=ob.name)
        ad.action_slot = slot
        ad.action.layers.new("a").strips.new(type="KEYFRAME")
    bag = ad.action.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)
    V = np.asarray(V, float)
    V = V[:, None] if V.ndim == 1 else V
    n = len(V)
    for i in range(V.shape[1]):
        f = bag.fcurves.new(path) if single else bag.fcurves.new(path, index=i)
        f.keyframe_points.add(n)
        f.keyframe_points.foreach_set("co", np.column_stack([np.arange(n) + start, V[:, i]]).ravel())
        f.keyframe_points.foreach_set("interpolation", np.ones(n, np.int32))
        f.update()


def parts(M):
    """Place, turn and size of a row of matrices, without the turn ever jumping to its opposite."""
    L, Q, Z = [], [], []
    last = None
    for m in M:
        l, q, z = Matrix(m).decompose()
        if last is not None and q.dot(last) < 0:
            q.negate()
        last = q.copy()
        L.append(l), Q.append(q), Z.append(z)
    return np.array(L), np.array(Q), np.array(Z)


def act(src, who, M, show, tint=None, skins={}):
    """A copy of this person that moves as recorded. M: frames, bones, 4x4 in the app's axes."""
    col = bpy.context.collection
    rig = src["rig"].copy(); rig.data = src["rig"].data.copy(); rig.animation_data_clear(); col.objects.link(rig)
    got = [rig]
    for k in ("skin", "kit") if src["kit"] else ("skin",):
        o = src[k].copy(); col.objects.link(o); o.parent = rig
        for m in o.modifiers:
            if m.type == "ARMATURE":
                m.object = rig
        got.append(o)
    if tint:
        got[1].data = got[1].data.copy()
        got[1].data.materials.clear(); got[1].data.materials.append(skins[tint])
    S.B.select_only(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    for e in rig.data.edit_bones:
        e.use_connect = False
    for e in rig.data.edit_bones:
        e.parent = None
    bpy.ops.object.mode_set(mode="OBJECT")
    names = who["bones"]
    D = {}
    for i, b in enumerate(names):
        d = S.C @ M[:, i] @ np.linalg.inv(src["rest"][b]) @ S.CI
        D[b] = d
        if b not in rig.pose.bones:
            continue
        pb = rig.pose.bones[b]
        pb.rotation_mode = "QUATERNION"
        l = np.array(pb.bone.matrix_local)
        l_, q_, z_ = parts(np.linalg.inv(l) @ d @ l)
        for path, v in (("location", l_), ("rotation_quaternion", q_), ("scale", z_)):
            keys(rig, f'pose.bones["{b}"].{path}', v)
    for h in src["hair"]:
        o = h.copy(); col.objects.link(o); o.rotation_mode = "QUATERNION"
        for path, v in zip(("location", "rotation_quaternion", "scale"), parts(D["head"])):
            keys(o, path, v)
        got.append(o)
    for o in got[1:]:
        o["show"] = 1.0
        if show.min() < 0.99:
            keys(o, '["show"]', show, single=True)
            keys(o, "hide_render", (show < ((0.46 if FORM.get("wash") else 0.55) if o.type == "CURVES" else 0.01)).astype(float), single=True)
    return got
