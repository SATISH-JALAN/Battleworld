"""Things people hold."""
import bpy
import numpy as np

import stage as S

_made = {}


def plain(name, dark, light, scale, rough, bump=0.4, stretch=(1, 1, 1)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = S.Net(m.node_tree)
    at = n.v("MULTIPLY", n.n("TexCoord").outputs["Object"], stretch)
    a, b = n.noise(at, scale, 8.0, 0.62), n.noise(at, scale * 5, 6.0, 0.6)
    p = n.n("BsdfPrincipled")
    c = n.ramp(n.m("ADD", n.m("MULTIPLY", a, 0.65), n.m("MULTIPLY", b, 0.35)), [(0.30, dark), (0.72, light)])
    n.put(p.inputs["Base Color"], c)
    p.inputs["Roughness"].default_value = rough
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": bump, "Distance": 0.004, "Height": n.m("ADD", a, n.m("MULTIPLY", b, 0.5))}))
    S.finish(n, p)
    return m


def spear(size=1.0):
    """A shaft cut from a branch, with a chipped stone point tied on."""
    if "spear" not in _made:
        rng = np.random.default_rng(3)
        k, seg = 90, 14
        h = np.linspace(-1.55, 1.55, k)
        r = 0.026 - 0.004 * (h / 1.55) + 0.0016 * np.sin(h * 9) + 0.0022 * np.exp(-((h - 0.4) / 0.03) ** 2) + 0.002 * np.exp(-((h + 0.7) / 0.04) ** 2)
        cx, cy = 0.008 * np.sin(h * 1.7), 0.006 * np.sin(h * 2.3 + 1)
        a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
        V = np.stack([cx[:, None] + r[:, None] * np.cos(a), cy[:, None] + r[:, None] * np.sin(a), np.repeat(h[:, None], seg, 1)], -1).reshape(-1, 3)
        i = np.arange(k * seg).reshape(k, seg)
        F = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
        shaft = S.B.mesh_from("shaft", V.tolist(), F.tolist())
        shaft.data.materials.append(plain("spear wood", "#2a1c11", "#6b4c31", 14, 0.72, 0.6, (1, 1, 0.08)))
        # the point: a leaf shape with flakes struck off both faces
        m, w = 60, 26
        t = np.linspace(0, 1, m)
        wide = 0.062 * np.sin(np.pi * np.clip(t * 0.80 + 0.16, 0, 1)) ** 0.8 * (1 - t**5)
        u = np.linspace(-1, 1, w)
        P = []
        for s in (1, -1):
            f = rng.normal(0, 1, (18, 3))
            X = u[None] * wide[:, None]
            Z = np.repeat(1.44 + 0.44 * t[:, None], w, 1)
            Y = s * (0.016 * (1 - u[None] ** 2) ** 0.75 * np.sin(np.pi * np.clip(t * 0.85 + 0.12, 0, 1))[:, None])
            from mathutils import noise as mn
            chip = np.array([[mn.cell(((x * 60 + 0.6 * z * 30 * s), z * 26, s * 3.0)) for x, z in zip(xr, zr)] for xr, zr in zip(X, Z)])
            Y = Y * (0.80 + 0.35 * chip)
            P.append(np.stack([X, Y, Z], -1).reshape(-1, 3))
        q = np.arange(m * w).reshape(m, w)
        G = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4)
        point = S.B.mesh_from("point", np.vstack(P).tolist(), np.vstack([G, G[:, ::-1] + m * w]).tolist(), smooth=False)
        point.data.materials.append(plain("spear stone", "#2c2a28", "#77706a", 30, 0.45, 0.5))
        # sinew wound round the joint
        th = np.linspace(0, 2 * np.pi * 16, 700)
        L = np.stack([np.cos(th) * 0.0285, np.sin(th) * 0.0285, 1.42 + 0.13 * th / th[-1]], -1)
        import people
        tie = people.curves("tie", L[None], np.array([0.0042]), np.array([[0.20, 0.13, 0.08]]), taper=1)
        tie.data.materials.append(plain("sinew", "#3b2a1c", "#8a6b4a", 60, 0.7))
        _made["spear"] = [shaft, point, tie]
        for o in _made["spear"]:
            o.hide_render = True
    e = bpy.data.objects.new("spear", None)
    bpy.context.collection.objects.link(e)
    for o in _made["spear"]:
        c = o.copy(); c.hide_render = False; c.parent = e
        bpy.context.collection.objects.link(c)
    return e


def load(size=1.0, which=1):
    """The stone two arms carry: as wide, high and deep as the one in the app (LOAD in acting.ts)."""
    import extras
    z = np.load(extras.RAW / "rocks.npz")
    P = z[f"P{which % 8}"].astype(float)
    lo, hi = P.min(0), P.max(0)
    P = (P - (lo + hi) / 2) / (hi - lo) * np.array([1.0, 0.8, 0.75])
    o = extras.mesh(f"load{which}", P, z[f"F{which % 8}"])
    o.data.materials.append(extras.material("solid-rock")[1])
    return o
