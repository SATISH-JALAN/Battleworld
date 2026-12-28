"""Renders real modelled leaves, stones and grass from straight above, for use as textures.

  blender --background --factory-startup --python scripts/blender/surfaces.py

Writes raw pictures to scripts/bake/raw/. scripts/bake/materials.py turns them into game textures.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import bwlib as B
import numpy as np

RAW = B.ROOT / "scripts/bake/raw"
RAW.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(11)


class Pile:
    """Collects many small shapes into one mesh with a colour on every corner."""

    def __init__(self):
        self.v, self.f, self.c, self.n = [], [], [], 0

    def add(self, V, F, C):
        self.v.append(V)
        self.f.append(np.asarray(F) + self.n)
        self.c.append(np.broadcast_to(C, (len(V), 3)))
        self.n += len(V)

    def build(self, name):
        V, F, C = np.concatenate(self.v), np.concatenate(self.f), np.concatenate(self.c)
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        k = F.shape[1]
        me.loops.add(len(F) * k)
        me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, len(F) * k, k, dtype=np.int32))
        me.update(calc_edges=True)
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[np.clip(C, 0, 1), np.ones(len(C))].astype(np.float32).ravel())
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        return o


def rot(yaw, pitch, roll):
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    Z = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    X = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Y = np.array([[cr, 0, sr], [0, 1, 0], [-sr, 0, cr]])
    return Z @ X @ Y


def leaf(L, W, fold=0.35, curl=0.25, tip=1.5, nu=7, nv=13):
    """One leaf along +y with a midrib, side veins and a curl."""
    u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv))
    half = W * np.sin(np.pi * np.clip(v, 0.001, 1) ** 0.75) ** 0.9 * (1 - v ** (tip * 3)) + W * 0.03
    x = u * half
    z = np.abs(u) * half * fold - curl * L * v * v + 0.012 * L * np.sin(v * 38 - np.abs(u) * 5) * np.abs(u)
    V = np.stack([x, v * L, z], -1).reshape(-1, 3)
    i = np.arange((nv - 1) * nu).reshape(nv - 1, nu)[:, :-1].ravel()
    F = np.stack([i, i + 1, i + nu + 1, i + nu], -1)
    rib = np.exp(-((u * 5) ** 2)) * 0.8 + 0.28 * np.maximum(0, np.sin(v * 38 - np.abs(u) * 5)) ** 4
    return V, F, rib.reshape(-1, 1)


def tube(P, r0, r1, sides=5):
    P = np.asarray(P, float)
    n = len(P)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    a = np.cross(T, [0.13, 0.21, 0.97])
    a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9
    b = np.cross(T, a)
    th = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    r = np.linspace(r0, r1, n)[:, None, None]
    V = (P[:, None] + r * (np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None])).reshape(-1, 3)
    F = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(n - 1) for k in range(sides)]
    return V, np.array(F)


def mats():
    """Three flat materials: colour with soft contact shade, direction, height."""
    out = {}
    for kind in ("albedo", "normal", "height"):
        m = bpy.data.materials.new(kind)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        e = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(e.outputs[0], o.inputs[0])
        if kind == "albedo":
            c = nt.nodes.new("ShaderNodeVertexColor")
            c.layer_name = "Col"
            ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
            ao.inputs["Distance"].default_value = 0.05
            ao.samples = 8
            g = nt.nodes.new("ShaderNodeMath")
            g.operation = "MULTIPLY_ADD"
            g.inputs[1].default_value = 0.65
            g.inputs[2].default_value = 0.35
            nt.links.new(ao.outputs["AO"], g.inputs[0])
            mx = nt.nodes.new("ShaderNodeVectorMath")
            mx.operation = "SCALE"
            nt.links.new(c.outputs[0], mx.inputs[0])
            nt.links.new(g.outputs[0], mx.inputs["Scale"])
            nt.links.new(mx.outputs[0], e.inputs[0])
        else:
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            if kind == "normal":
                a = nt.nodes.new("ShaderNodeVectorMath")
                a.operation = "MULTIPLY_ADD"
                a.inputs[1].default_value = (0.5, 0.5, 0.5)
                a.inputs[2].default_value = (0.5, 0.5, 0.5)
                nt.links.new(geo.outputs["Normal"], a.inputs[0])
                nt.links.new(a.outputs[0], e.inputs[0])
            else:
                s = nt.nodes.new("ShaderNodeSeparateXYZ")
                k = nt.nodes.new("ShaderNodeMath")
                k.operation = "MULTIPLY"
                k.inputs[1].default_value = 8.0
                nt.links.new(geo.outputs["Position"], s.inputs[0])
                nt.links.new(s.outputs["Z"], k.inputs[0])
                nt.links.new(k.outputs[0], e.inputs[0])
        out[kind] = m
    return out


def shoot(name, size, scale=1.0, samples=24, kinds=("albedo", "normal", "height")):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("c")
    cam.type = "ORTHO"
    cam.ortho_scale = scale
    o = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(o)
    o.location = (0, 0, 5)
    sc.camera = o
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    M = mats()
    for k in kinds:
        sc.view_settings.view_transform = "Standard" if k == "albedo" else "Raw"
        sc.view_settings.look = "None"
        bpy.context.view_layer.material_override = M[k]
        sc.render.filepath = str(RAW / f"{name}_{k}.png")
        bpy.ops.render.render(write_still=True)
    bpy.context.view_layer.material_override = None
    B.log("shot", name)


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def lin(h):
    return np.array(B.srgb(h))


def wrap_add(pile, V, F, C, reach):
    """Repeats a shape across the tile edge so the texture repeats without a seam."""
    c = V.mean(0)
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            if abs(c[0] + ox) < 0.5 + reach and abs(c[1] + oy) < 0.5 + reach:
                pile.add(V + [ox, oy, 0], F, C)


def stones(name, count, smin, smax, cols, sink=0.35, power=2.6):
    shapes = []
    for i in range(7):
        o = B.rock_mesh(f"p{i}", 300 + i, subdiv=4, squash=(1, 0.85, 0.62), planes=9, strata=0.05)
        V = np.array([v.co[:] for v in o.data.vertices])
        F = np.array([p.vertices[:] for p in o.data.polygons])
        shapes.append((V, F))
        bpy.data.objects.remove(o, do_unlink=True)
    p = Pile()
    for _ in range(count):
        V, F = shapes[rng.integers(len(shapes))]
        s = smin + (smax - smin) * rng.random() ** power
        R = rot(rng.uniform(0, 6.28), rng.normal(0, 0.25), rng.normal(0, 0.25))
        x, y = rng.uniform(-0.5, 0.5, 2)
        W = (V * s) @ R.T + [x, y, s * (0.62 - sink)]
        c = lin(cols[rng.integers(len(cols))]) * rng.uniform(0.75, 1.2)
        shade = 0.86 + 0.22 * np.sin(V[:, :1] * 9 + V[:, 1:2] * 7 + s * 900) * np.cos(V[:, 2:3] * 11)
        wrap_add(p, W, F, c * shade, s * 1.2)
    p.build(name)


def litter():
    p = Pile()
    dry = ["#5a3a1c", "#6d4a24", "#7d5a2c", "#4a2f18", "#8a6a34", "#3d2a17"]
    green = ["#2f4a1c", "#3d5a22", "#4c6b2a"]
    for i in range(1050):
        L = rng.uniform(0.035, 0.095)
        V, F, rib = leaf(L, L * rng.uniform(0.2, 0.36), rng.uniform(0.1, 0.6), rng.uniform(-0.35, 0.5))
        V = (V - [0, L / 2, 0]) @ rot(rng.uniform(0, 6.28), rng.normal(0, 0.25), rng.normal(0, 0.35)).T
        x, y = rng.uniform(-0.5, 0.5, 2)
        V = V + [x, y, 0.012 + 0.055 * i / 1050]
        c = lin((green if rng.random() < 0.13 else dry)[rng.integers(3)]) * rng.uniform(0.7, 1.35)
        wrap_add(p, V, F, c * (0.85 + 0.55 * rib), 0.1)
    for _ in range(46):  # twigs
        n, a = 7, rng.uniform(0, 6.28)
        L = rng.uniform(0.08, 0.3)
        q = np.cumsum(np.c_[np.cos(a + rng.normal(0, 0.18, n)), np.sin(a + rng.normal(0, 0.18, n)), np.zeros(n)] * L / n, 0)
        r = rng.uniform(0.002, 0.0055)
        V, F = tube(q + [*rng.uniform(-0.5, 0.5, 2), 0.07], r, r * 0.4, 6)
        wrap_add(p, V, F, lin("#3a2a1c") * rng.uniform(0.7, 1.5), 0.3)
    p.build("litter")


def foliage():
    """A 2 x 2 sheet: leafy branch, fern frond, grass tuft, dry shrub."""
    p = Pile()
    greens = ["#3d4f22", "#4a5c26", "#33441d", "#5a6a2e", "#455527"]
    # leafy branch, top left
    cx, cy = -0.5, 0.5
    for b in range(34):
        a = b * 2.39996 + rng.normal(0, 0.15)
        L = 0.43 * math.sqrt((b + 5) / 39) * rng.uniform(0.85, 1.05)
        n = 13
        bend = rng.normal(0, 0.45)
        q = np.array([[cx + math.cos(a + bend * k / n) * L * k / n, cy + math.sin(a + bend * k / n) * L * k / n, 0.02 * math.sin(k + b) + 0.002 * b] for k in range(n)])
        V, F = tube(q, 0.0042, 0.0012)
        p.add(V, F, lin("#4a3a24"))
        for k in range(2, n):
            for side in (-1, 1):
                l = rng.uniform(0.036, 0.062) * (1.1 - 0.3 * k / n)
                V, F, rib = leaf(l, l * 0.29, rng.uniform(0.15, 0.4), rng.uniform(0.0, 0.35), nu=5, nv=9)
                V = V @ rot(a + bend * k / n - 1.57 + side * rng.uniform(0.5, 1.1), rng.normal(-0.1, 0.3), rng.normal(0, 0.45)).T + q[k] + [0, 0, rng.uniform(0, 0.10)]
                p.add(V, F, lin(greens[rng.integers(5)]) * rng.uniform(0.6, 1.45) * (0.92 + 0.5 * rib))
    # fern frond, top right, growing up from the bottom edge of its cell
    ox, oy = 0.5, 0.02
    n = 46
    stem = np.array([[ox + 0.03 * math.sin(k / n * 2.2), oy + 0.95 * k / n, 0.0] for k in range(n)])
    V, F = tube(stem, 0.007, 0.0015)
    p.add(V, F, lin("#5b6b2c"))
    for k in range(4, n - 1):
        t = k / n
        l = 0.40 * math.sin(math.pi * min(1, t * 0.93 + 0.12)) ** 0.8 * (1 - t * 0.35)
        for side in (-1, 1):
            V, F, rib = leaf(l, 0.0155 + 0.006 * (1 - t), 0.3, 0.05, nu=5, nv=15)
            w = 1 + 0.35 * np.sin(np.linspace(0, l * 260, len(V)))[:, None]
            V = np.c_[V[:, :1] * w, V[:, 1:]]
            V = V @ rot(side * -(1.25 - 0.45 * t) + rng.normal(0, 0.04), 0, side * 0.3).T + stem[k]
            p.add(V, F, lin(greens[rng.integers(5)]) * rng.uniform(0.85, 1.5) * (0.9 + 0.6 * rib))
    # grass tuft, bottom left
    for _ in range(120):
        x = -0.5 + rng.normal(0, 0.075)
        L, lean = rng.uniform(0.45, 0.97), rng.normal(0, 0.30)
        n = 9
        k = np.linspace(0, 1, n)
        px, py = x + lean * k ** 2 * 0.9 * L, -0.985 + L * k * (1 - 0.18 * abs(lean) * k)
        w = 0.0085 * (1 - k ** 2.2) * rng.uniform(0.7, 1.3)
        z = rng.uniform(0, 0.2)
        V = np.concatenate([np.c_[px - w, py, np.full(n, z)], np.c_[px + w, py, np.full(n, z + 0.006)]])
        F = [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)]
        c = lin(["#6f7a34", "#8a8a45", "#59692a", "#a29a5a", "#4b5f26"][rng.integers(5)]) * rng.uniform(0.8, 1.25)
        p.add(V, np.array(F), c * np.r_[0.55 + 0.6 * k, 0.55 + 0.6 * k][:, None])

    # dry shrub, bottom right
    def grow(q, a, L, r, depth):
        n = 5
        pts = [np.array(q)]
        for _ in range(n):
            a += rng.normal(0, 0.14)
            pts.append(pts[-1] + [math.cos(a) * L / n, math.sin(a) * L / n, rng.normal(0, 0.006)])
        P = np.array(pts)
        if abs(P[-1, 0] - 0.5) > 0.47 or P[-1, 1] > -0.03 or P[-1, 1] < -0.98:
            return
        V, F = tube(P, r, r * 0.6, 5)
        p.add(V, F, lin("#8d7350") * rng.uniform(0.6, 1.2))
        if depth == 0:
            for _ in range(3):
                V, F, rib = leaf(rng.uniform(0.02, 0.04), 0.008, 0.3, 0.1, nu=3, nv=5)
                p.add(V @ rot(rng.uniform(0, 6.28), 0, 0).T + P[-1], F, lin("#8a8148") * rng.uniform(0.7, 1.2))
            return
        for _ in range(rng.integers(2, 4)):
            grow(P[rng.integers(3, n + 1)], a + rng.normal(0, 0.55), L * rng.uniform(0.62, 0.85), r * 0.62, depth - 1)

    for _ in range(13):
        grow([0.5 + rng.normal(0, 0.03), -0.985, rng.uniform(0, 0.1)], 1.57 + rng.normal(0, 0.62), 0.30, 0.0075, 4)
    p.build("foliage")


JOBS = dict(
    foliage=lambda: (foliage(), shoot("foliage", 2048, 2.0, kinds=("albedo", "normal"))),
    forest=lambda: (litter(), shoot("forest", 1024)),
    sand=lambda: (stones("sand", 330, 0.003, 0.030, ["#8f5236", "#a0694a", "#7a4632", "#b98a66", "#6a3b2b", "#9c7a62"]), shoot("sand", 1024)),
    mud=lambda: (stones("mud", 150, 0.003, 0.022, ["#5d4636", "#75604c", "#4a382c", "#8a7560"], sink=0.5), shoot("mud", 1024)),
)
B.reset()
B.use_gpu(24)
for w in B.script_args() or JOBS:
    clear()
    JOBS[w]()
