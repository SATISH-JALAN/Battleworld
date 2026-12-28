"""Builds every 3D model for Greenland from code. All designs are our own.

  blender --background --factory-startup --python scripts/blender/models.py -- [rocks trees fortress village wreck arena raft figure]

Colour channel on each model: red = ambient shade, green = how much wind moves it, blue = material mix.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh
import bpy
import bwlib as B
import numpy as np
from mathutils import Matrix, Vector, noise

which = B.script_args() or ["rocks", "trees", "fortress", "village", "wreck", "arena", "raft", "figure"]


def mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def colour(o, fn):
    a = o.data.color_attributes.get("Col") or o.data.color_attributes.new("Col", "BYTE_COLOR", "POINT")
    o.data.color_attributes.active_color = a
    for i, v in enumerate(o.data.vertices):
        a.data[i].color = (*fn(i, v), 1)


def even_ao(o, near=0.75, share=0.92):
    """Points hidden inside a joint are black, which spreads over whole plates. They take most of the light of their neighbours on the same surface instead."""
    from mathutils import kdtree
    a, vs = o.data.color_attributes["Col"].data, o.data.vertices
    tree = kdtree.KDTree(len(vs))
    for v in vs:
        tree.insert(v.co, v.index)
    tree.balance()
    was = [d.color[0] for d in a]
    for v in vs:
        side = [was[i] for _, i, _ in tree.find_range(v.co, near) if vs[i].normal.dot(v.normal) > 0.75]
        c = a[v.index].color
        a[v.index].color = (max(c[0], share * float(np.percentile(side, 75))), c[1], c[2], 1)


def bake_ao(o, ground=None, samples=48, dist=6.0, blue=None, keep=()):
    """Ambient shade from Cycles, stored on the corners of the mesh."""
    a = o.data.color_attributes.get("Col") or o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    o.data.color_attributes.active_color = a
    g = None
    if ground is not None:
        bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, ground))
        g = bpy.context.object
    sc = bpy.context.scene
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.light_settings.distance = dist
    sc.cycles.samples = samples
    sc.render.bake.target = "VERTEX_COLORS"
    others = [x for x in bpy.context.scene.objects if x not in (o, g) and x.type == "MESH" and x not in keep]
    for x in others:  # models are built on one spot, so hide the rest or they shade each other
        x.hide_render = True
    B.select_only(o)
    bpy.ops.object.bake(type="AO")
    for x in others:
        x.hide_render = False
    if g:
        bpy.data.objects.remove(g, do_unlink=True)
    n = len(o.data.vertices)
    c = np.empty(n * 4, np.float32)
    a.data.foreach_get("color", c)
    c = c.reshape(-1, 4)
    c[:, 1] = 0
    c[:, 2] = 0 if blue is None else [blue(v) for v in o.data.vertices]
    c[:, 3] = 1
    a.data.foreach_set("color", c.ravel())


def export(name, obs, **kw):
    for o in obs:
        B.log("  ", o.name, tris(o) if o.type == "MESH" else o.type, "triangles")
    B.export_glb(B.MODELS / f"{name}.glb", obs, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_yup=True, **kw)


def join(obs, name):
    B.select_only(*obs)
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = o.data.name = name
    return o


def solid(verts, faces, name="s"):
    return B.mesh_from(name, verts, faces, smooth=False)


def box(cx, cy, w, d, z0, z1, taper=0.9, yaw=0.0):
    c, s = math.cos(yaw), math.sin(yaw)
    V = []
    for z, k in ((z0, 1.0), (z1, taper)):
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            px, py = x * w / 2 * k, y * d / 2 * k
            V.append((cx + c * px - s * py, cy + s * px + c * py, z))
    return solid(V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def cone(cx, cy, r0, r1, z0, z1, n=14):
    V = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z) for r, z in ((r0, z0), (r1, z1)) for i in range(n)]
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    return solid(V, F)


def adobe(parts, cuts, name, voxel, target, wobble=0.12, bump=0.05):
    """Fuses blocks into one hand-shaped mud building: melt together, sag, weather, simplify."""
    o = join(parts, name)
    B.apply_mod(o, "REMESH", mode="VOXEL", voxel_size=voxel)
    if cuts:
        c = join(cuts, name + "_cut")
        m = o.modifiers.new("cut", "BOOLEAN")
        m.operation, m.object, m.solver = "DIFFERENCE", c, "MANIFOLD"
        B.select_only(o)
        bpy.ops.object.modifier_apply(modifier="cut")
        bpy.data.objects.remove(c, do_unlink=True)
        B.apply_mod(o, "REMESH", mode="VOXEL", voxel_size=voxel)
    B.apply_mod(o, "SMOOTH", factor=0.5, iterations=3)
    n = len(o.data.vertices)
    C, N = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    # read normals once: touching v.normal after moving a point makes Blender redo all of them
    o.data.vertices.foreach_get("co", C)
    o.data.vertices.foreach_get("normal", N)
    C, N = C.reshape(-1, 3), N.reshape(-1, 3)
    f, D, G = 0.16, np.empty((n, 3), np.float32), np.empty((n, 1), np.float32)
    for i in range(n):
        p = Vector(C[i])
        D[i] = noise.noise(p * f + Vector((9, 0, 0))), noise.noise(p * f + Vector((0, 9, 0))), 0.4 * noise.noise(p * f + Vector((0, 0, 9)))
        # rain runs down the walls and leaves vertical grooves
        G[i] = noise.noise(Vector((p.x * 1.3, p.y * 1.3, p.z * 0.10))) + 0.6 * noise.noise(p * 1.9)
    o.data.vertices.foreach_set("co", (C + D * wobble * 2 + N * G * bump).ravel())
    o.data.update()
    t = tris(o)
    if t > target:
        B.apply_mod(o, "DECIMATE", ratio=target / t)
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    return o


def stake(p, d, L, r=0.09):
    d = Vector(d).normalized()
    a = d.orthogonal().normalized()
    b = d.cross(a)
    V = [Vector(p) + d * z + (a * math.cos(t) + b * math.sin(t)) * r for z in (-0.6, L) for t in (0, 2.09, 4.19)]
    return solid(V, [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5), (3, 4, 5)])


# ------------------------------------------------------------------ arena
def arena():
    """The arena near Doomstadt, seen only in the story: a ring of dark dressed stone, a wall of blocks, tiers of seats and an arcade. Our own design."""
    rng = np.random.default_rng(21)
    out, R, n = [], 17.0, 40
    gate = lambda i: i % 20 in (0, 19)  # two ways in, facing each other
    P = []

    def ring(r, w, d, z0, z1, i, k=0.0, taper=1.0, wob=0.012):
        a = 2 * math.pi * (i + 0.5 + k) / n
        P.append(box(r * math.cos(a), r * math.sin(a), d, w, z0, z1, taper, a + rng.normal(0, wob)))

    for i in range(n):
        step = 2 * math.pi / n
        if not gate(i):
            for c in range(5):  # courses of heavy blocks, joints shifted from row to row
                ring(R + 0.7 + rng.normal(0, 0.025), step * (R + 0.7) * 0.985, 1.4, -1.2 if c == 0 else c * 0.84, (c + 1) * 0.84 - 0.03, i, 0.5 * (c % 2) if not (gate(i + 1) or gate(i - 1)) else 0.0, 0.985)
        else:
            ring(R + 0.7, step * (R + 0.7) * 1.01, 1.5, 3.3, 4.2, i)  # lintel over the gate
        ring(R + 0.65, step * (R + 0.9) * 0.99, 1.75, 4.2, 4.55, i, 0, 0.98)  # coping
        ring(R + (3.4 if gate(i) else 1.5), step * (R + 3.4) * 1.02, 0.3, -1.2, 4.2, i, 0, 1.0, 0.0)  # closes the joints from behind
        if i % 4 == 2:
            ring(R - 0.12, 0.9, 0.7, -1.0, 4.2, i, 0, 0.94)  # pilasters
        for t in range(6):  # seats
            ring(R + 2.1 + t * 1.15, step * (R + 2.1 + t * 1.15) * 0.995, 1.17, 2.6 + t * 0.62, 3.9 + t * 0.62, i, 0, 1.0, 0.004)
        r = R + 9.4  # an arcade closes the view above the seats
        ring(r, 1.05, 1.0, 5.6, 12.0, i, 0, 0.86)
        ring(r, 1.35, 1.3, 11.8, 12.35, i)
        ring(r, step * r * 1.0, 1.25, 12.35, 13.7, i, 0.5, 0.99)
        ring(r + 0.05, step * r * 1.0, 1.7, 13.7, 14.15, i, 0.5, 0.98)
        ring(r + 2.6, step * (r + 2.6) * 1.01, 0.8, 5.0, 13.2, i)
    o = join(P, "arena_stone")
    B.apply_mod(o, "BEVEL", width=0.045, segments=1, limit_method="ANGLE", angle_limit=0.6)
    o.data.materials.append(mat("rock"))
    bake_ao(o, ground=0.0, dist=5.0)
    out.append(o)
    T = []
    for side in (0, math.pi):  # doors of split logs, shut
        for k in range(17):
            a = side + (k - 8) * 0.0225
            T.append(box((R + 0.95) * math.cos(a), (R + 0.95) * math.sin(a), 0.22, 0.36, -0.3, 3.4, 0.97, a + rng.normal(0, 0.03)))
        for z in (0.8, 2.5):
            T.append(box((R + 0.72) * math.cos(side), (R + 0.72) * math.sin(side), 0.14, 5.9, z, z + 0.26, 1.0, side))
    for i in range(n):
        if i % 4 == 2:  # torch poles along the wall
            a = 2 * math.pi * (i + 0.5) / n
            T.append(stake((R * 0.985 * math.cos(a), R * 0.985 * math.sin(a), 3.2), (-math.cos(a) * 0.35, -math.sin(a) * 0.35, 1), 1.5, 0.07))
    s = join(T, "arena_timber")
    s.data.materials.append(mat("timber"))
    bake_ao(s, ground=0.0, dist=1.5)
    export("arena", [o, s])


# ------------------------------------------------------------------ raft
def raft():
    """A life raft from the recap: a long dark hull of plates and ribs. The comics are not copied: nothing about its looks is a story fact."""
    rng = np.random.default_rng(3)
    n, V, F = 10, [], []
    prof = [(-5.2, 0.55), (-4.6, 1.05), (-3.0, 1.32), (0.0, 1.42), (2.6, 1.25), (4.4, 0.86), (5.6, 0.36), (6.0, 0.06)]
    for x, r in prof:
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            V.append((x, r * math.cos(a) * 1.12, r * math.sin(a) * 0.86))
    for j in range(len(prof) - 1):
        for k in range(n):
            F.append((j * n + k, (j + 1) * n + k, (j + 1) * n + (k + 1) % n, j * n + (k + 1) % n))
    F.append(tuple(range(n)))
    P = [solid(V, F)]
    B.apply_mod(P[0], "SUBSURF", levels=1, subdivision_type="SIMPLE")

    def tube(x, r, w, t):
        VV, FF = [], []
        for dx, rr in ((-w, r), (-w, r + t), (w, r + t), (w, r)):
            for k in range(20):
                a = 2 * math.pi * k / 20
                VV.append((x + dx, rr * math.cos(a) * 1.12, rr * math.sin(a) * 0.86))
        for q in range(4):
            for k in range(20):
                FF.append((q * 20 + k, q * 20 + (k + 1) % 20, (q + 1) % 4 * 20 + (k + 1) % 20, (q + 1) % 4 * 20 + k))
        return solid(VV, FF)
    for x, r in ((-3.9, 1.12), (-2.4, 1.30), (-0.8, 1.36), (0.9, 1.36), (2.4, 1.24), (3.8, 0.96)):
        P.append(tube(x, r, 0.13, 0.17))
    P.append(tube(-5.1, 0.62, 0.5, 0.30))
    for k in range(26):  # boxes and panels between the ribs
        a, x = rng.uniform(0, 6.283), rng.uniform(-3.5, 3.2)
        r = float(np.interp(x, [p[0] for p in prof], [p[1] for p in prof])) * 0.97
        b = box(0, 0, rng.uniform(0.25, 0.9), rng.uniform(0.18, 0.5), -0.04, rng.uniform(0.05, 0.16), 0.86)
        b.matrix_world = Matrix.Translation((x, r * math.cos(a) * 1.12, r * math.sin(a) * 0.86)) @ Matrix.Rotation(a - math.pi / 2, 4, "X")
        P.append(b)
    for s in (-1, 1):  # three fins to steady it
        f = box(0, 0, 2.2, 0.14, 0, 1.5, 0.45)
        f.matrix_world = Matrix.Translation((-4.0, s * 1.05, 0.15)) @ Matrix.Rotation(-s * 1.2, 4, "X")
        P.append(f)
    P.append(box(-4.0, 0, 2.2, 0.14, 0.7, 2.1, 0.45))
    for o in P:
        B.select_only(o)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o = join(P, "raft")
    B.apply_mod(o, "BEVEL", width=0.018, segments=1, limit_method="ANGLE", angle_limit=0.7)
    o.data.materials.clear()
    o.data.materials.append(mat("metal"))
    bake_ao(o, dist=1.2)
    export("raft", [o])


# ------------------------------------------------------------------ rocks
def rocks():
    out = []
    for i, (seed, sq) in enumerate([(7, (1.2, 1.0, 0.8)), (12, (1.0, 0.8, 1.15)), (31, (1.45, 0.95, 0.5)), (44, (0.95, 1.0, 0.72))]):
        hi = B.rock_mesh(f"rock{i}", seed, subdiv=6, squash=sq, planes=12 + i)
        lo = hi.copy()
        lo.data = hi.data.copy()
        lo.name = lo.data.name = f"rock{i}_lo"
        bpy.context.collection.objects.link(lo)
        B.apply_mod(hi, "DECIMATE", ratio=1500 / tris(hi))
        B.apply_mod(lo, "DECIMATE", ratio=160 / tris(lo))
        for o in (hi, lo):
            o.data.materials.append(mat("rock"))
            bake_ao(o, ground=-0.35, dist=1.2)
            out.append(o)
    export("rocks", out)


# ------------------------------------------------------------------ trees
def tube(P, r0, r1, sides):
    n = len(P)
    V, F = [], []
    for i, p in enumerate(P):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        a = t.cross(Vector((0.13, 0.21, 0.97))).normalized()
        b = t.cross(a)
        r = r0 + (r1 - r0) * i / (n - 1)
        for k in range(sides):
            q = 2 * math.pi * k / sides
            V.append(p + (a * math.cos(q) + b * math.sin(q)) * r)
    for i in range(n - 1):
        for k in range(sides):
            F.append((i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k))
    return V, F


def trees():
    obs = []
    for ti, (seed, H, spread, cards) in enumerate([(3, 13.5, 5.2, 400), (8, 10.5, 4.4, 320), (15, 17.0, 6.0, 450)]):
        rng = np.random.default_rng(seed)
        V, F = [], []

        def add(P, r0, r1, sides):
            v, f = tube(P, r0, r1, sides)
            n = len(V)
            V.extend(v)
            F.extend(tuple(i + n for i in q) for q in f)

        P, p = [], Vector((0, 0, -0.5))
        lean = Vector((rng.normal(0, 0.06), rng.normal(0, 0.06), 0))
        for i in range(11):
            P.append(p.copy())
            p += (Vector((0, 0, 1)) + lean + Vector((rng.normal(0, 0.05), rng.normal(0, 0.05), 0))) * H * 0.72 / 10
        add(P, 0.40, 0.17, 9)
        for k in range(6):  # buttress roots
            a = k / 6 * 6.283 + rng.normal(0, 0.2)
            d = Vector((math.cos(a), math.sin(a), 0))
            add([Vector((0, 0, 1.5)) + d * 0.22, Vector((0, 0, 0.7)) + d * 0.5, Vector((0, 0, 0.12)) + d * 0.95, Vector((0, 0, -0.35)) + d * 1.6], 0.17, 0.06, 5)
        tips = []
        for k in range(11):
            t = 0.52 + 0.48 * k / 10
            b = P[min(10, int(t * 10))].copy()
            a = k * 2.4 + rng.normal(0, 0.3)
            L = spread * (1.05 - 0.45 * abs(t - 0.72) * 2) * rng.uniform(0.75, 1.1)
            d = Vector((math.cos(a), math.sin(a), rng.uniform(0.25, 0.75))).normalized()
            Q = []
            for s in range(6):
                Q.append(b.copy())
                b += (d + Vector((rng.normal(0, 0.12), rng.normal(0, 0.12), 0.06 * s))).normalized() * L / 5
            add(Q, 0.12, 0.03, 5)
            tips += [Q[3], Q[4], Q[5], Q[5]]
        trunk = B.mesh_from(f"tree{ti}_bark", V, F)
        trunk.data.materials.append(mat("bark"))
        colour(trunk, lambda i, v: (min(1, 0.35 + 0.05 * abs(v.co.z)) if v.co.z < H * 0.5 else 0.5, max(0, v.co.z / H) ** 2 * 0.5, 0))
        ctr = Vector((P[-1].x, P[-1].y, H * 0.74))
        V, F, UV, N, C = [], [], [], [], []
        for k in range(cards):
            q = tips[k % len(tips)] + Vector((rng.normal(0, 0.95), rng.normal(0, 0.95), rng.normal(0.1, 0.7)))
            o = q - ctr
            out = Vector((o.x / spread, o.y / spread, o.z / (H * 0.24)))
            depth = min(1.0, out.length)
            nrm = (Vector((out.x, out.y, out.z * 0.8 + 0.45))).normalized()
            up = (nrm + Vector(rng.normal(0, 0.45, 3))).normalized()
            t = up.orthogonal().normalized()
            t = (Matrix.Rotation(rng.uniform(0, 6.283), 3, up) @ t).normalized()
            b = up.cross(t)
            s = rng.uniform(0.72, 1.2)
            n = len(V)
            for (x, y) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                V.append(q + (t * x + b * y) * s - up * 0.22 * s)
                UV.append((0.25 + x * 0.235, 0.75 + y * 0.235))
                N.append((nrm + (t * x + b * y) * 0.35).normalized())
                C.append((0.30 + 0.70 * depth ** 1.5, 0.6 + 0.4 * depth, rng.random()))
            V.append(q)
            UV.append((0.25, 0.75))
            N.append(nrm)
            C.append((0.30 + 0.70 * depth ** 1.5, 0.6, C[-1][2]))
            F += [(n, n + 1, n + 4), (n + 1, n + 2, n + 4), (n + 2, n + 3, n + 4), (n + 3, n, n + 4)]
        leaf = B.mesh_from(f"tree{ti}_leaf", V, F)
        leaf.data.materials.append(mat("leaf"))
        uv = leaf.data.uv_layers.new(name="UVMap")
        for l in leaf.data.loops:
            uv.data[l.index].uv = UV[l.vertex_index]
        leaf.data.normals_split_custom_set_from_vertices([tuple(n) for n in N])
        colour(leaf, lambda i, v: C[i])
        obs += [trunk, leaf]
    export("trees", obs)


# ------------------------------------------------------------------ the citadel
def fortress():
    rng = np.random.default_rng(5)
    P, cuts, stakes = [], [], []
    gate = math.radians(-128)  # game angle 128 degrees: south-west
    n = 11
    ring = []
    for i in range(n):
        a = gate + 2 * math.pi * (i + 0.5) / n
        r = 33.5 + rng.uniform(-1.8, 1.8)
        ring.append((r * math.cos(a), r * math.sin(a)))
    for i in range(n):
        (ax, ay), (bx, by) = ring[i - 1], ring[i]
        L, yaw = math.hypot(bx - ax, by - ay), math.atan2(by - ay, bx - ax)
        P.append(box((ax + bx) / 2, (ay + by) / 2, L + 1, 3.4, -9, 8.6 + rng.uniform(-0.6, 0.6), 0.93, yaw))
        h = 13 + rng.uniform(-1.5, 2.5) + (3.5 if i in (0, n - 1) else 0)
        P.append(cone(ax, ay, 4.4, 2.7, -10, h))
        P.append(cone(ax, ay, 2.5, 0.35, h - 0.6, h + 3.2, 10))
        for k in range(int(L // 2.6)):  # row of rounded battlements
            t = (k + 0.5) / int(L // 2.6)
            P.append(cone(ax + (bx - ax) * t, ay + (by - ay) * t, 0.85, 0.25, 7.6, 10.5 + rng.uniform(-0.2, 0.3), 8))
        for z in (3.0, 5.6):
            for k in range(6):
                t = (k + 0.7) / 6.4
                ox, oy = (by - ay) / L, -(bx - ax) / L
                stakes.append(stake((ax + (bx - ax) * t + ox * 1.6, ay + (by - ay) * t + oy * 1.6, z), (ox, oy, 0.1), 1.15))
    gx, gy = math.cos(gate), math.sin(gate)
    cuts.append(box(gx * 32, gy * 32, 14, 4.6, -1.0, 6.2, 0.86, gate))
    # keep: stacked, leaning blocks with one tall tower
    blocks = [(2, 3, 25, 21, 19, 0.88, 0.2), (3, 4, 17, 15, 31, 0.86, 0.35), (5, 6, 10.5, 9.5, 44, 0.80, 0.25), (-9, 9, 10, 10, 27, 0.82, 0.6), (12, -5, 9, 11, 25, 0.84, 0.1), (-8, -7, 12, 9, 13, 0.9, -0.3), (-14, 2, 8, 9, 10, 0.9, 0.5), (13, 12, 8, 8, 17, 0.84, 0.9), (1, -13, 9, 7, 9, 0.9, 0.15), (-3, 17, 12, 8, 12, 0.9, 0.3), (18, 3, 7, 9, 12, 0.88, -0.2)]
    for (x, y, w, d, h, tp, yaw) in blocks:
        P.append(box(x, y, w, d, -6, h, tp, yaw))
        c, s = math.cos(yaw), math.sin(yaw)
        for sx in (-1, 1):
            for sy in (-1, 1):
                px, py = sx * w / 2 * tp * 0.93, sy * d / 2 * tp * 0.93
                P.append(cone(x + c * px - s * py, y + s * px + c * py, 1.05 + w * 0.012, 0.22, h - 3, h + 2.4 + w * 0.06, 9))
        for sx, sy, L in ((1, 0, w), (-1, 0, w), (0, 1, d), (0, -1, d)):  # buttresses, stakes, window slits
            m = d if sx else w
            for k in range(max(2, int(m // 3.6))):
                t = ((k + 0.5) / max(2, int(m // 3.6)) - 0.5) * m * 0.86
                px, py = sx * L / 2 + (0 if sx else t), sy * L / 2 + (0 if sy else t)
                P.append(cone(x + c * px - s * py, y + s * px + c * py, 0.95, 0.4, -6, h * 0.94, 8))
                z = h * 0.55
                while z < h - 2:
                    k2 = 1 - (1 - tp) * z / h
                    qx, qy = px * (k2 if sx else 1), py * (k2 if sy else 1)
                    stakes.append(stake((x + c * qx - s * qy, y + s * qx + c * qy, z), (c * sx - s * sy, s * sx + c * sy, 0.08), 1.5))
                    z += 3.1
                if k and h > 11:
                    u = t - m * 0.43 / max(2, int(m // 3.6))
                    for z in np.arange(h * 0.42, h - 4, 5.2):
                        k2 = 1 - (1 - tp) * z / h
                        qx, qy = (sx * L / 2 * k2 if sx else u), (sy * L / 2 * k2 if sy else u)
                        cuts.append(box(x + c * qx - s * qy, y + s * qx + c * qy, 2.6 if sx else 0.75, 2.6 if sy else 0.75, z, z + 1.9, 0.9, yaw))
    o = adobe(P, cuts, "fortress", 0.42, 30000, wobble=0.16, bump=0.13)
    o.data.materials.clear()
    o.data.materials.append(mat("adobe"))
    bake_ao(o, ground=-0.4, dist=9, keep=stakes)
    st = join(stakes, "stakes")
    st.data.materials.append(mat("timber"))
    colour(st, lambda i, v: (0.6, 0, 0))
    export("fortress", [o, st])


# ------------------------------------------------------------------ the town and the mines
def village():
    """Hand-built mud houses on the scale of the people who live there: a door has to let a Hulk through."""
    rng = np.random.default_rng(9)
    out = []
    for i in range(4):
        P, cuts, stakes = [], [], []
        w, d, h = [(6, 5, 4.2), (5, 5, 6.2), (8, 5.5, 4.0), (4.4, 4.4, 3.4)][i]
        wall = lambda z, half, top=h: half * (1 - 0.12 * (z + 1.5) / (top + 1.5))  # the walls lean inward
        if i == 3:
            for k in range(6):  # beehive hut
                P.append(cone(0, 0, 2.7 * math.cos(k * 0.235), 2.7 * math.cos((k + 1) * 0.235), k * 0.85 - (1.5 if k == 0 else 0.1), (k + 1) * 0.85, 16))
            P.append(cone(0, 0, 3.0, 2.72, -1.5, 0.4, 16))
        else:
            blocks = [(0, 0, w, d, h)] + ([(3.6, 0.4, 3.6, 4, 3.4)] if i == 1 else []) + ([(-2.2, 0.3, 3.4, 4, 6.4)] if i == 2 else [])
            for x, y, bw, bd, bh in blocks:
                P.append(box(x, y, bw, bd, -1.5, bh, 0.88))
                P.append(box(x, y, bw + 0.55, bd + 0.55, -1.5, 0.42, 0.90))  # the foot is thicker, where rain splashes and mud is added each year
                x0, x1 = x - bw * 0.44 + 0.47, x + bw * 0.44 - 0.47
                x0 = max(x0, {(1, 3.4): 2.75, (2, 4.0): -0.35}.get((i, bh), x0))  # but not through the taller part next to it
                cuts.append(box((x0 + x1) / 2, y, x1 - x0, bd * 0.88 - 0.95, bh - 0.42, bh + 1.5, 1.0))  # a flat roof behind a low rim
            for sx in (-1, 1):
                for sy in (-1, 1):
                    P.append(cone(sx * w / 2 * 0.84, sy * d / 2 * 0.84, 0.44, 0.12, h - 1, h + 0.9, 8))
                    P.append(cone(sx * w / 2 * 0.95, sy * d / 2 * 0.95, 0.60, 0.34, -1.5, h - 0.6, 8))  # rounded corners, thicker below
            for t in (-0.30, 0.34):  # buttresses against the long walls
                P.append(cone(-w / 2 * 0.97, t * d, 0.46, 0.20, -1.5, h * 0.82, 8))
                P.append(cone(t * w, d / 2 * 0.97, 0.46, 0.20, -1.5, h * 0.86, 8))
            for k in range(4):
                t = (k + 0.5) / 4 - 0.5
                stakes.append(stake((t * w * 0.8, -wall(h - 0.75, d / 2), h - 0.75), (0, -1, 0.05), 0.95, 0.085))
                stakes.append(stake((wall(h - 0.75, w / 2), t * d * 0.8, h - 0.75), (1, 0, 0.05), 0.95, 0.085))
        # the doorway, its frame of split logs, and a barred window
        top, half = (2.55, 0.66) if i == 3 else (2.75, 0.74)
        front = 2.02 if i == 3 else wall(top, d / 2)
        cuts.append(box(0.3, -d / 2, half * 2, 2.8, -0.4, top, 0.94))
        for k in range(2):
            stakes.append(box(0.3 + rng.uniform(-0.05, 0.05), -front + 0.10 - 0.02 * k, half * 2 + 0.95 - 0.2 * k, 0.42, top - 0.04 + 0.17 * k, top + 0.12 + 0.17 * k, 0.94, rng.normal(0, 0.012)))
        if i != 3:
            for sx in (-1, 1):
                stakes.append(box(0.3 + sx * (half - 0.02), -wall(1.2, d / 2) + 0.16, 0.17, 0.26, -0.4, top, 0.92, rng.normal(0, 0.03)))
            for y, z0 in ((0.45, 2.0), *(((-1.2, 4.0),) if i == 1 else ())):
                cuts.append(box(w / 2, y, 1.7, 0.85, z0, z0 + 0.95, 0.94))
                for k in range(3):
                    stakes.append(box(wall(z0 + 0.5, w / 2) - 0.17, y - 0.24 + 0.24 * k, 0.075, 0.075, z0 - 0.08, z0 + 1.02, 1.0, 0.5 * k))
        else:
            cuts.append(box(2.0, 0.5, 1.6, 0.6, 1.9, 2.6, 0.94))
        o = adobe(P, cuts, f"hut{i}", 0.13, 1900 if i < 3 else 1100, wobble=0.09, bump=0.035)
        o.data.materials.clear()
        o.data.materials.append(mat("adobe"))
        bake_ao(o, ground=0.0, dist=2.5, keep=stakes)
        s = join(stakes, f"hut{i}_timber")
        s.data.materials.append(mat("timber"))
        bake_ao(s, dist=0.8)
        out += [s, o]
    # mine mouth: heavy timber frames going into the rock
    T = []
    for k in range(4):
        y, l = k * 2.1, rng.uniform(-0.12, 0.12)
        T += [box(-1.75 + l, y, 0.42, 0.42, -1, 3.3, 0.9), box(1.75 + l, y, 0.42, 0.42, -1, 3.3, 0.9), box(l, y, 4.7, 0.46, 3.2, 3.68, 1.0, rng.normal(0, 0.02))]
    for k in range(9):
        T.append(box(-2.0 + k * 0.5, 3.1, 0.42, 7.4, 3.68, 3.80, 1.0, rng.normal(0, 0.015)))
    m = join(T, "mine")
    B.apply_mod(m, "BEVEL", width=0.05, segments=1)
    m.data.materials.append(mat("timber"))
    bake_ao(m, ground=0, dist=2.5)
    # fire bowl
    b = join([cone(0, 0, 0.34, 0.62, 0.75, 1.05, 12), cone(0, 0, 0.16, 0.12, 0, 0.8, 8), cone(0, 0, 0.45, 0.2, -0.1, 0.14, 10)], "brazier")
    b.data.materials.append(mat("metal"))
    bake_ao(b, ground=0, dist=0.8)
    export("village", out + [m, b])


# ------------------------------------------------------------------ the wreck in the desert
def wreck():
    rng = np.random.default_rng(21)
    parts = []
    R, L, na, nl = 3.3, 19.0, 18, 13
    prof = lambda t: R * (0.42 + 0.58 * min(1, (t + 0.02) / 0.22) ** 0.6) * (1 - 0.10 * max(0, t - 0.7) / 0.3)
    for i in range(nl):
        for k in range(na):
            t = (i + 0.5) / nl
            miss = 0.10 + 0.75 * max(0, t - 0.62) / 0.38 + (0.25 if 3 < k < 9 and 0.35 < t < 0.6 else 0)
            if rng.random() < miss:
                continue
            # curved plates laid edge to edge and riveted, dented in the middle, sprung at the corners toward the torn end
            g, j, bent = 0.0, rng.normal(0, 0.006), max(0, t - 0.5) * 2
            a0, a1 = 2 * math.pi * (k + g) / na, 2 * math.pi * (k + 1 - g) / na
            y0, y1 = L * (i + g) / nl, L * (i + 1 - g) / nl
            m = 4
            u, v = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, m))
            dent = -abs(rng.normal(0, 0.075)) * (0.6 + bent) * (16 * u * (1 - u) * v * (1 - v)) ** 0.7 * np.exp(-((u - rng.uniform(0.2, 0.8)) ** 2 + (v - rng.uniform(0.2, 0.8)) ** 2) / 0.06)
            corner = sum(max(0, rng.normal(0, 0.10)) * bent * np.clip(1 - np.hypot(u - cu, v - cv) / 0.55, 0, 1) ** 2 for cu in (0, 1) for cv in (0, 1))
            A, Y = a0 + (a1 - a0) * u, y0 + (y1 - y0) * v
            r = np.vectorize(prof)(np.clip(Y / L, 0, 1)) + j + dent + corner
            grid = lambda e: [tuple(p) for p in np.stack([(r + e) * np.cos(A), Y, (r + e) * np.sin(A)], -1).reshape(-1, 3)]
            q = lambda x, y: y * m + x
            top = [(q(x, y), q(x + 1, y), q(x + 1, y + 1), q(x, y + 1)) for y in range(m - 1) for x in range(m - 1)]
            rim = [q(x, 0) for x in range(m)] + [q(m - 1, y) for y in range(1, m)] + [q(x, m - 1) for x in range(m - 2, -1, -1)] + [q(0, y) for y in range(m - 2, 0, -1)]
            n = m * m
            parts.append(B.mesh_from('s', grid(0.0) + grid(0.035), top + [tuple(x + n for x in reversed(f)) for f in top], smooth=True))
            parts.append(solid(grid(0.0) + grid(0.035), [(rim[x], rim[x] + n, rim[(x + 1) % len(rim)] + n, rim[(x + 1) % len(rim)]) for x in range(len(rim))]))
            # a row of rivets along two edges
            P = np.array(grid(0.035)).reshape(m, m, 3)
            for line in (P[:, 0] * 0.90 + P[:, 1] * 0.10, P[0] * 0.90 + P[1] * 0.10):
                for w in (0.125, 0.375, 0.625, 0.875):
                    c = np.array([np.interp(w * (m - 1), range(m), line[:, x]) for x in range(3)])
                    out = np.array([math.cos(math.atan2(c[2], c[0])), 0, math.sin(math.atan2(c[2], c[0]))])
                    side, d = np.array([-out[2], 0, out[0]]) * 0.030, np.array([0, 0.030, 0])
                    parts.append(solid([tuple(c - side), tuple(c - d), tuple(c + side), tuple(c + d), tuple(c + out * 0.024)], [(1, 0, 4), (2, 1, 4), (3, 2, 4), (0, 3, 4)]))
    for i in range(nl + 1):  # ribs
        y = L * i / nl
        r = prof(y / L) - 0.12
        stop = na if i < nl * 0.75 else int(na * rng.uniform(0.45, 0.8))
        for k in range(stop):
            V = []
            for a in (2 * math.pi * k / na, 2 * math.pi * (k + 1) / na):
                for dr, dy in ((0, -0.09), (0, 0.09), (-0.26, 0.09), (-0.26, -0.09)):
                    V.append(((r + dr) * math.cos(a), y + dy, (r + dr) * math.sin(a)))
            parts.append(solid(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]))
    for a in np.linspace(0, 2 * math.pi, 7)[:-1]:  # long beams
        e = L * rng.uniform(0.85, 1.12)
        parts.append(box(R * 0.90 * math.cos(a), e / 2, 0.22, e, R * 0.90 * math.sin(a) - 0.11, R * 0.90 * math.sin(a) + 0.11, 1.0))
    # torn fin and a broken mast
    for k in range(4):
        parts.append(box(R + 1.4 + k * 1.5, 5.4 + k * 0.75, 1.46, 4.6 - k * 0.8, -0.13, 0.13, 1.0, 0.18))
    parts.append(box(0, 8.4, 0.5, 0.5, R - 0.3, R + 4.6, 0.6, 0.3))
    parts.append(cone(0, 0, 0.1, 0.1, 0, 0.1, 6))
    for q in range(3):  # three engine bells at the closed end
        a = q * 2.094 + 0.5
        parts.append(cone(0.75 * math.cos(a), 0.75 * math.sin(a), 0.30, 0.62, 0, 1.4, 12))
        o = parts[-1]
        o.data.transform(Matrix.Translation((0, 0.05, 0)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    w = join(parts, "wreck")
    w.data.materials.append(mat("metal"))
    w.data.transform(Matrix.Translation((0, -L / 2, 0)))
    w.data.transform(Matrix.Rotation(math.radians(-13), 4, "X") @ Matrix.Rotation(math.radians(24), 4, "Y"))
    w.data.transform(Matrix.Translation((0, 0, 0.9)))
    bake_ao(w, ground=0, dist=3)
    even_ao(w)
    export("wreck", [w])


# ------------------------------------------------------------------ the visitor
def figure():
    J = dict(hips=(0, 0, 0.98), spine=(0, 0.008, 1.16), chest=(0, 0.004, 1.36), neck=(0, 0.0, 1.50), head=(0, -0.012, 1.58), top=(0, -0.016, 1.64),
             shL=(0.17, 0.01, 1.43), elL=(0.255, 0.02, 1.16), wrL=(0.30, -0.02, 0.91), haL=(0.315, -0.045, 0.80),
             thL=(0.092, 0, 0.93), knL=(0.108, -0.015, 0.51), anL=(0.115, 0.02, 0.085), toL=(0.13, -0.15, 0.03))
    rad = dict(hips=(0.142, 0.105), spine=(0.122, 0.090), chest=(0.152, 0.105), neck=(0.050, 0.050), head=(0.044, 0.046), top=(0.05, 0.055),
               shL=(0.062, 0.062), elL=(0.040, 0.040), wrL=(0.028, 0.028), haL=(0.030, 0.018), thL=(0.086, 0.09), knL=(0.054, 0.056), anL=(0.036, 0.040), toL=(0.036, 0.022))
    E = [("hips", "spine"), ("spine", "chest"), ("chest", "neck"), ("neck", "head"), ("head", "top"), ("chest", "shL"), ("shL", "elL"), ("elL", "wrL"), ("wrL", "haL"), ("hips", "thL"), ("thL", "knL"), ("knL", "anL"), ("anL", "toL")]
    for k in list(J):
        if k.endswith("L"):
            J[k[:-1] + "R"] = (-J[k][0], *J[k][1:])
            rad[k[:-1] + "R"] = rad[k]
    E += [(a[:-1] + "R" if a.endswith("L") else a, b[:-1] + "R") for a, b in E if b.endswith("L")]
    names = list(J)
    me = bpy.data.meshes.new("figure")
    me.from_pydata([J[k] for k in names], [(names.index(a), names.index(b)) for a, b in E], [])
    o = bpy.data.objects.new("figure", me)
    bpy.context.collection.objects.link(o)
    B.select_only(o)
    m = o.modifiers.new("skin", "SKIN")
    m.branch_smoothing = 0.6
    for i, k in enumerate(names):
        s = o.data.skin_vertices[0].data[i]
        s.radius = rad[k]
        s.use_root = k == "hips"
    bpy.ops.object.modifier_apply(modifier="skin")
    B.apply_mod(o, "SUBSURF", levels=2)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1, location=(0, -0.018, 1.665))
    hd = bpy.context.object
    hd.scale = (0.080, 0.098, 0.118)
    B.select_only(hd)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o = join([hd, o], "figure")
    B.apply_mod(o, "REMESH", mode="VOXEL", voxel_size=0.012)
    B.apply_mod(o, "SMOOTH", factor=0.5, iterations=9)
    B.apply_mod(o, "DECIMATE", ratio=5200 / tris(o))
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    o.data.materials.append(mat("light"))
    bpy.ops.object.armature_add(enter_editmode=True)
    arm = bpy.context.object
    arm.name = "rig"
    eb = arm.data.edit_bones
    eb.remove(eb[0])
    bones = [("hips", "hips", "spine", None), ("spine", "spine", "chest", "hips"), ("chest", "chest", "neck", "spine"), ("head", "neck", "top", "chest")]
    for s in "LR":
        bones += [(f"arm{s}", f"sh{s}", f"el{s}", "chest"), (f"fore{s}", f"el{s}", f"ha{s}", f"arm{s}"), (f"thigh{s}", f"th{s}", f"kn{s}", "hips"), (f"shin{s}", f"kn{s}", f"an{s}", f"thigh{s}"), (f"foot{s}", f"an{s}", f"to{s}", f"shin{s}")]
    for n, a, b, p in bones:
        e = eb.new(n)
        e.head, e.tail = J[a], J[b]
        if p:
            e.parent = eb[p]
    bpy.ops.object.mode_set(mode="OBJECT")
    B.select_only(o, arm)
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    B.log("weights on", sum(1 for v in o.data.vertices if v.groups), "of", len(o.data.vertices))
    B.export_glb(B.MODELS / "figure.glb", [o, arm], export_apply=False, export_skins=True, export_animations=False)


def preview(name, cam, target, lens=40):
    """A quick look at one model in warm light."""
    B.reset()
    B.use_gpu(48)
    bpy.ops.import_scene.gltf(filepath=str(B.MODELS / f"{name}.glb"))
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    looks = dict(rock=B.rock_material(), adobe=B.rock_material("a", "#4a3020", "#7d5a42", "#a9836a", "#8f6a50", 0.2), timber=B.rock_material("t", "#1f140c", "#3a281a", "#54402c", "#4a3a2a"), metal=B.rock_material("m", "#2a1a14", "#6b3a22", "#7a7468", "#8a4a2a"), bark=B.rock_material("b", "#1f1710", "#3f3020", "#5a4a34", "#4a4a2a"))
    leaf = bpy.data.materials.new("lf")
    leaf.use_nodes = True
    nt = leaf.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    p = B.ROOT / "scripts/bake/raw/foliage_albedo.png"
    if p.exists():
        t.image = bpy.data.images.load(str(p))
        bs = nt.nodes["Principled BSDF"]
        nt.links.new(t.outputs[0], bs.inputs["Base Color"])
        nt.links.new(t.outputs[1], bs.inputs["Alpha"])
    looks["leaf"] = leaf
    light = bpy.data.materials.new("lt")
    looks["light"] = light
    x = 0
    for o in obs:
        base = o.name.split("_")[0]
        for s in o.material_slots:
            s.material = looks.get(s.material.name.split(".")[0], s.material)
        if name in ("rocks", "trees", "village") and base not in ("mine", "brazier"):
            i = int(base[-1])
            o.location.x += i * dict(rocks=2.8, trees=11, village=11)[name]
            if name == "rocks" and o.name.endswith("_lo"):
                o.location.y += 3
        elif base in ("mine", "brazier"):
            o.location.x += 44 if base == "mine" else 50
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, 0 if name != "rocks" else -0.35))
    bpy.context.object.data.materials.append(B.rock_material("g", "#7a4128", "#a65a36", "#c07a4c", "#b1623b", 0.6))
    B.sun_and_sky(elev=26, azim=-70)
    B.camera(cam, target, lens)
    B.render(B.IMAGES / f"model_{name}.png", 1000, 560)


JOBS = dict(raft=raft, arena=arena, rocks=rocks, trees=trees, fortress=fortress, village=village, wreck=wreck, figure=figure)
LOOK = dict(raft=((7, -13, 5), (0, 0, 0.4)), arena=((12.5, -4, 2.2), (-14, 4, 4.5)), rocks=((4.2, -9.5, 3.2), (4.2, 1, 0.2)), trees=((11, -34, 7), (11, 0, 8)), fortress=((-62, -80, 26), (0, 0, 17)), village=((24, -34, 11), (24, 0, 2)), wreck=((17, -17, 6), (0, 0, 2)), figure=((1.3, -3.4, 1.5), (0, 0, 0.95)))
for w in which:
    B.reset()
    B.use_gpu(48)
    JOBS[w]()
    preview(w, *LOOK[w])
