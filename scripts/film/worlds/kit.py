"""Parts for every other domain: cities, castles, pyramids, forests, volcanoes, crowds. A shot's plan (scripts/film/domains.py) lists the parts it needs.

What stands where comes from data/domains.json; how it looks is our own design. Nothing here copies a published picture, costume, emblem or building.
Places are x (east), z (south) in metres, heights from the ground there. Angles turn from south (0) toward east.
"""
import importlib
import json
import math

import bpy
import numpy as np
from mathutils import Matrix

import extras as E
import people
import ruins
import stage as S
import worlds.dystopia as D
import worlds.shield as W
from stage import B, C, CI, RAW

NOW = {}  # the shot being built: frames, fps, camera data, options
g = lambda x, z: W.GROUND(x, z)
rgb = lambda h: B.srgb(h) if isinstance(h, str) else h


def build(shot, take, opt, data):
    W.GROUND = W.ground_of(shot)
    M = data[:, :16].reshape(-1, 4, 4).transpose(0, 2, 1)
    NOW.clear(); NOW.update(shot=shot, n=take["frames"], fps=take["fps"], data=data, opt=opt, eye=M[:, :3, 3], fwd=-M[:, :3, 2])
    for part in take["parts"]:
        name, kw = (part, {}) if isinstance(part, str) else (part[0], dict(part[1]) if len(part) > 1 else {})
        (globals().get(name) or getattr(importlib.import_module("worlds.saga"), name))(**kw)
        B.log("built", name)


def at(x, z, a=0.0, k=1.0, y=None, up=0.0):
    """A place in Blender's axes, standing on the ground."""
    return np.array(Matrix.Translation((x, -z, (g(x, z) if y is None else y) + up)) @ Matrix.Rotation(a, 4, "Z") @ (Matrix.Scale(k, 4) if np.isscalar(k) else Matrix.Diagonal((k[0], k[2], k[1], 1))))


def solid(name, q, mat, smooth=False):
    """Boxes and other parts gathered in ruins.Parts (y up), as one object."""
    if not q.P:
        return None
    V, F, T = q.done()
    o = E.mesh(name, np.stack([V[:, 0], -V[:, 2], V[:, 1]], -1), F[:, ::-1], smooth=smooth)
    if not smooth:
        o.data.shade_flat()
    D.tone(o, T); o.data.materials.append(mat)
    return o


def ring(q, x, z, y0, y1, r0, r1, n=28, tone=(0, 0.5, 0), cap=True):
    """A round wall or cone."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    P = np.concatenate([np.stack([x + r * np.cos(a), np.full(n, y), z + r * np.sin(a)], 1) for y, r in ((y0, r0), (y1, max(r1, 0.01)))])
    i = np.arange(n); j = (i + 1) % n
    F = [[a_, a_ + n, b_ + n, b_] for a_, b_ in zip(i, j)]
    if cap:
        P = np.vstack([P, [[x, y1, z]]]); F += [[a_ + n, 2 * n, b_ + n, b_ + n] for a_, b_ in zip(i, j)]
    q.add(P, F, tone)


# ---------------------------------------------------------------- what things are made of

def stone(name="cut", light="#b3a48c", dark="#5f5344", block=(1.6, 0.8), joint=0.02, wear=1.0, rough=0.9, bump=0.06, damp=0.5):
    """Cut blocks with joints, stained by rain, each block a little different."""
    m, n = E.new(name)
    o, pos = n.n("TexCoord").outputs["Object"], n.n("NewGeometry").outputs["Position"]
    s, nr = n.n("SeparateXYZ", [o]).outputs, n.n("SeparateXYZ", [n.n("NewGeometry").outputs["True Normal"]]).outputs
    side = n.m("GREATER_THAN", n.m("ABSOLUTE", nr[0]), n.m("ABSOLUTE", nr[1]))
    u = n.m("ADD", n.m("MULTIPLY", s[1], side), n.m("MULTIPLY", s[0], n.m("SUBTRACT", 1.0, side)))
    b = n.n("TexBrick", {"Vector": n.n("CombineXYZ", [u, s[2], 0.0]), "Color1": (0.2, 0.2, 0.2, 1), "Color2": (0.9, 0.9, 0.9, 1), "Mortar": (0, 0, 0, 1), "Scale": 1.0, "Mortar Size": joint, "Mortar Smooth": 0.3, "Brick Width": block[0], "Row Height": block[1]})
    tone = n.n("SeparateColor", [b.outputs[0]]).outputs[0]
    big, mid, fine = n.noise(pos, 0.12, 7.0, 0.6), n.noise(pos, 1.1, 9.0, 0.66), n.noise(pos, 14.0, 7.0, 0.7)
    k = n.m("ADD", n.m("MULTIPLY", tone, 0.26), n.m("ADD", n.m("MULTIPLY", mid, 0.44), n.m("MULTIPLY", big, 0.30)))
    c = n.ramp(k, [(0.26, dark), (0.66, light)])
    c = n.times(c, n.m("ADD", 0.55, n.m("MULTIPLY", fine, 0.85)))
    run = n.noise(n.v("MULTIPLY", pos, (0.9, 0.9, 0.06)), 1.0, 8.0, 0.66)
    up = n.m("ABSOLUTE", nr[2])
    c = n.mix(n.m("MULTIPLY", n.m("MULTIPLY", n.step(0.50, 0.68, run), n.step(0.6, 0.2, up)), damp), c, n.times(c, 0.34))
    c = n.mix(n.m("MULTIPLY", b.outputs[1], 0.8), c, n.times(c, 0.25))
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Specular IOR Level"].default_value = 0.3
    h = n.m("ADD", n.m("MULTIPLY", mid, 0.9 * wear), n.m("ADD", n.m("MULTIPLY", fine, 0.35), n.m("ADD", n.m("MULTIPLY", tone, 0.35), n.m("MULTIPLY", b.outputs[1], -1.1))))
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.9, "Distance": bump, "Height": h}))
    S.finish(n, p)
    return m


def plain(name, colour, rough=0.8, metal=0.0, bump=0.4, scale=3.0, vary=0.5, glow=None):
    """One colour, with the small differences real paint, roof or metal has."""
    m, n = E.new(name)
    pos = n.n("TexCoord").outputs["Object"]
    a, b = n.noise(pos, scale, 8.0, 0.64), n.noise(pos, scale * 9, 6.0, 0.7)
    c = n.times(rgb(colour), n.m("ADD", 1 - vary * 0.9, n.m("ADD", n.m("MULTIPLY", a, vary), n.m("MULTIPLY", b, vary * 0.8))))
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    p.inputs["Metallic"].default_value = metal
    n.put(p.inputs["Roughness"], n.m("ADD", rough - 0.1, n.m("MULTIPLY", b, 0.2)))
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": bump, "Distance": 0.05 / scale, "Height": n.m("ADD", a, n.m("MULTIPLY", b, 0.4))}))
    if glow:
        p.inputs["Emission Color"].default_value = (*tuple(rgb(glow[0]))[:3], 1); p.inputs["Emission Strength"].default_value = glow[1]
    S.finish(n, p)
    return m


def light(name, colour, power):
    m, n = E.new(name)
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("Emission", [rgb(colour), power]))
    return m


def lamp(x, y, z, power, colour="#ffb070", size=0.3):
    li = bpy.data.lights.new("lamp", "POINT"); li.energy, li.color, li.shadow_soft_size = power, tuple(rgb(colour)[:3]), size
    o = bpy.data.objects.new("lamp", li); o.location = (x, -z, y); bpy.context.collection.objects.link(o)
    return li


def curtain(name="glass", tint="#8ea3ad", frame="#4a4d50", night=0.0, warm=("#ffd9a0", "#fff1d8", "#bfe0ff"), floor=3.6, bay=1.8, neon=None):
    """A tall building's skin: glass between thin posts and floor plates. At night some rooms are lit, each in its own shade."""
    m, n = E.new(name)
    o, rnd = n.n("TexCoord").outputs["Object"], n.n("ObjectInfo").outputs["Random"]
    s, nr = n.n("SeparateXYZ", [o]).outputs, n.n("SeparateXYZ", [n.n("NewGeometry").outputs["True Normal"]]).outputs
    side = n.m("GREATER_THAN", n.m("ABSOLUTE", nr[0]), n.m("ABSOLUTE", nr[1]))
    u = n.m("ADD", n.m("MULTIPLY", s[1], side), n.m("MULTIPLY", s[0], n.m("SUBTRACT", 1.0, side)))
    roof = n.m("GREATER_THAN", n.m("ABSOLUTE", nr[2]), 0.5)
    U, V = n.m("DIVIDE", u, bay), n.m("DIVIDE", s[2], floor)
    fu, fv = n.m("FRACT", U), n.m("FRACT", V)
    post = n.m("MAXIMUM", n.m("GREATER_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", fu, 0.5)), 0.455), n.m("GREATER_THAN", fv, n.m("ADD", 0.70, n.m("MULTIPLY", rnd, 0.2))))
    post = n.m("MAXIMUM", post, roof)
    cell = n.n("CombineXYZ", [n.m("FLOOR", U), n.m("FLOOR", V), n.m("ADD", n.m("MULTIPLY", rnd, 97.0), n.m("MULTIPLY", side, 7.0))])
    w = n.n("TexWhiteNoise", [cell], noise_dimensions="3D")
    many = n.n("SeparateColor", [w.outputs[1]]).outputs
    dirt = n.noise(o, 0.35, 7.0, 0.62)
    shade = n.ramp(rnd, [(0.0, "#6f7377"), (0.35, "#8a7f72"), (0.6, frame), (1.0, "#a59a8a")])
    c = n.mix(post, n.times(rgb(tint), n.m("ADD", 0.10, n.m("MULTIPLY", many[1], 0.22))), n.times(shade, n.m("ADD", 0.55, n.m("MULTIPLY", dirt, 0.9))))
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    n.put(p.inputs["Roughness"], n.m("ADD", 0.05, n.m("ADD", n.m("MULTIPLY", post, 0.65), n.m("MULTIPLY", many[2], 0.08))))
    n.put(p.inputs["Metallic"], n.m("MULTIPLY", n.m("SUBTRACT", 1.0, post), 0.55))
    tip = n.n("Combine" + "XYZ", [n.m("MULTIPLY", n.m("SUBTRACT", many[0], 0.5), 0.035), n.m("MULTIPLY", n.m("SUBTRACT", many[2], 0.5), 0.035), 0.0])  # no two panes hang quite straight
    n.put(p.inputs["Normal"], n.v("NORMALIZE", n.v("ADD", n.n("NewGeometry").outputs["Normal"], tip)))
    if night:
        # rooms are lit in groups; in each, the ceiling is brightest, and blinds and furniture break the light up
        group = n.step(0.34, 0.66, n.noise(cell, 0.11, 2.0, 0.5))
        inside = n.m("MULTIPLY", n.m("ADD", 0.12, n.m("POWER", n.m("DIVIDE", fv, 0.8), 1.7)), n.m("ADD", 0.55, n.m("MULTIPLY", n.step(0.30, 0.75, n.noise(o, 0.8, 3.0, 0.5)), 0.6)))
        on = n.m("MULTIPLY", n.m("MULTIPLY", n.m("LESS_THAN", w.outputs[0], n.m("MULTIPLY", group, night * 2.0)), n.m("SUBTRACT", 1.0, post)), inside)
        hue = n.ramp(many[1], [(0.0, warm[0]), (0.5, warm[1]), (1.0, warm[2])])
        n.put(p.inputs["Emission Color"], hue)
        n.put(p.inputs["Emission Strength"], n.m("MULTIPLY", on, n.m("ADD", 0.25, n.m("MULTIPLY", many[2], 1.5))))
    S.finish(n, p)
    return m


# ---------------------------------------------------------------- cities

def ruin(whole=False, clear=()):
    """The concrete city of Dystopia's film, broken or whole."""
    D.the_city(whole=whole, skip=lambda x, z: any(math.hypot(x - a, z - b) < r for a, b, r in clear))


def towers(seed=1, step=46.0, reach=620, high=(40, 190), core=260, avenue=13.0, night=0.0, tint="#8ea3ad", clear=(), thin=1.0, warm=("#ffd9a0", "#fff1d8", "#bfe0ff"), centre=(0, 0), crown=True, few=1.0):
    """A modern city: blocks along straight streets, tallest in the middle. An avenue runs north and south at x = 0."""
    rng = np.random.default_rng(seed)
    mats = [curtain(f"glass{i}", t, night=night, floor=f, bay=b, warm=warm) for i, (t, f, b) in enumerate(((tint, 3.6, 1.8), ("#7f8f86", 3.9, 3.0), ("#a08f78", 3.3, 2.2)))]
    trim = plain("trim", "#3c3b3a", 0.8)
    q, parts = [ruins.Parts() for _ in mats], ruins.Parts()
    n = int(reach / step) + 1
    k = 0
    # a camera in the air must see something: nothing tall stands right in front of it
    M = NOW["data"][:: max(1, NOW["n"] // 6), :16].reshape(-1, 4, 4).transpose(0, 2, 1); view = [(m[0, 3] - m[0, 2] * d, m[2, 3] - m[2, 2] * d, m[1, 3] - m[1, 2] * d - 0.12 * d) for m in M for d in range(0, 150, 14)] if M[0, 1, 3] - g(M[0, 0, 3], M[0, 2, 3]) > 14 else []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, z = (i + 0.5) * step + (avenue / 2 if i >= 0 else -avenue / 2), j * step
            far = math.hypot(x - centre[0], z - centre[1])
            if math.hypot(x, z) > reach or any(math.hypot(x - a, z - b) < r for a, b, r in clear) or rng.random() > few:
                continue
            tall = high[0] * 0.45 + (high[1] - high[0]) * math.exp(-(far / core) ** 2) * rng.random() ** 1.3 + high[0] * rng.uniform(0.2, 1.0)
            low = min([h for a, c, h in view if math.hypot(x - a, z - c) < step * 0.62 + 10] or [1e9]) - g(x, z) - 6
            if low < 12:
                continue
            tall = min(tall, low)
            w, d = (step - 13) * rng.uniform(0.62, 1.0), (step - 13) * rng.uniform(0.62, 1.0)
            y, i_ = g(x, z) - 1.0, int(rng.integers(0, len(mats)))
            steps = 1 if tall < 45 else int(rng.integers(1, 4))
            y0 = y
            for s in range(steps):
                f = tall * (1.0 if steps == 1 else (0.5, 0.32, 0.18)[s])
                ruins.box(q[i_], (x - w / 2, y0, z - d / 2), (x + w / 2, y0 + f, z + d / 2), (0, 0.5, 0))
                ruins.box(parts, (x - w / 2 - 0.25, y0 + f, z - d / 2 - 0.25), (x + w / 2 + 0.25, y0 + f + 0.9, z + d / 2 + 0.25), (0, 0.5, 0))
                y0 += f; w *= rng.uniform(0.62, 0.86); d *= rng.uniform(0.62, 0.86)
            for _ in range(int(rng.integers(1, 5))):  # tanks and vents on the roof
                a, b, s = x + rng.uniform(-0.3, 0.3) * w, z + rng.uniform(-0.3, 0.3) * d, rng.uniform(1.2, 3.6)
                ruins.box(parts, (a - s, y0, b - s), (a + s, y0 + 0.9 + rng.uniform(1, 3.5), b + s), (0, 0.5, 0))
            if crown and tall > high[1] * 0.55 and rng.random() < 0.6:
                ring(parts, x, z, y0, y0 + rng.uniform(14, 34), 0.5, 0.08, 8)
            k += 1
    for i, p in enumerate(q):
        if p.n:
            solid(f"towers{i}", p, mats[i])
    solid("roofs", parts, trim)
    # streets: dark asphalt with paler pavements round the blocks, a finger above the ground
    B.log(k, "buildings")


def street(x0=-6.5, x1=6.5, z0=-600, z1=600, colour="#2a2a2b", up=0.05, lines=True, wet=0.35):
    """An avenue one can stand on: asphalt, painted lines, kerbs."""
    m, n = E.new("asphalt")
    pos = n.n("NewGeometry").outputs["Position"]
    s = n.n("SeparateXYZ", [pos]).outputs
    a, b, e = n.noise(pos, 0.35, 7.0, 0.6), n.noise(pos, 6.0, 8.0, 0.68), n.noise(pos, 130.0, 3.0, 0.7)
    c = n.times(rgb(colour), n.m("ADD", 0.45, n.m("ADD", n.m("MULTIPLY", b, 0.6), n.m("MULTIPLY", e, 0.6))))
    if lines:
        dash = n.m("MULTIPLY", n.m("LESS_THAN", n.m("ABSOLUTE", s[0]), 0.09), n.m("LESS_THAN", n.m("FRACT", n.m("DIVIDE", s[1], 9.0)), 0.36))
        c = n.mix(n.m("MULTIPLY", dash, n.step(0.30, 0.50, b)), c, rgb("#a89f8a"))
    p = n.n("BsdfPrincipled")
    n.put(p.inputs["Base Color"], c)
    n.put(p.inputs["Roughness"], n.m("SUBTRACT", 0.88, n.m("MULTIPLY", n.step(0.52, 0.66, a), 0.75 * wet)))
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.5, "Distance": 0.01, "Height": n.m("ADD", e, n.m("MULTIPLY", b, 0.6))}))
    S.finish(n, p)
    z = np.linspace(z0, z1, 160); xs = np.linspace(x0, x1, 5)
    P = np.array([[x, -q, max(g(x, q) for x in (x0, x1)) + up] for q in z for x in xs])
    o = E.mesh("street", P, D.grid(len(z), len(xs), False)); o.data.materials.append(m)
    q = ruins.Parts()
    for a_, b_ in ((x0 - 3.6, x0), (x1, x1 + 3.6)):
        for i in range(len(z) - 1):
            y = g((a_ + b_) / 2, z[i]) + 0.17 + up
            ruins.box(q, (a_, y - 1.5, z[i]), (b_, y, z[i + 1]), (0, 0.5, 0))
    solid("kerb", q, stone("pavement", "#8f8a82", "#55514c", (1.2, 1.2), 0.015, 0.4, 0.85, 0.01, 0.2))


# ---------------------------------------------------------------- old buildings

def pyramids(spots, light="#cdb083", dark="#7f6444"):
    """Stepped courses of cut stone, worn at the edges. spots: x, z, half its width, height."""
    m = stone("pyramid", light, dark, (2.4, 1.25), 0.03, 1.4, 0.95, 0.16, 0.2)
    for i, (x, z, w, h) in enumerate(spots):
        q, n = ruins.Parts(), int(h / 1.25)
        y = g(x, z) - 3
        rng = np.random.default_rng(i)
        for j in range(n):
            r = w * (1 - j / n) + 0.4
            d = rng.uniform(-0.18, 0.18, 4)
            ruins.box(q, (x - r + d[0], y + 3 + j * 1.25 - (3 if j == 0 else 0.1), z - r + d[1]), (x + r + d[2], y + 3 + (j + 1) * 1.25, z + r + d[3]), (0, 0.5, 0))
        solid(f"pyramid{i}", q, m)


def castle(x, z, k=1.0, light="#8d8577", dark="#3f3a34", roof="#2f3438", seed=3, tall=1.0, turn=0.0, gate=True, lit=None, y=None):
    """Curtain walls with battlements, round towers with pointed roofs, a keep on the highest place."""
    rng = np.random.default_rng(seed)
    q, r_, l = ruins.Parts(), ruins.Parts(), ruins.Parts()
    R = 34.0
    pts = [(R * math.cos(a) * (1.25 if i % 2 else 1.0), R * math.sin(a)) for i, a in enumerate(np.linspace(0, 2 * np.pi, 7)[:-1] + 0.4)]

    def tower(a, b, r, h, cone=2.6):
        h *= tall
        ring(q, a, b, -14, h, r * 1.10, r, 30)
        ring(q, a, b, h, h + 1.6, r * 1.18, r * 1.18, 30)
        for t in np.linspace(0, 2 * np.pi, 13)[:-1]:
            c_, s_ = a + math.cos(t) * r * 1.10, b + math.sin(t) * r * 1.10
            ruins.box(q, (c_ - 0.5, h + 1.5, s_ - 0.5), (c_ + 0.5, h + 2.9, s_ + 0.5), (0, 0.6, 0))
        if cone:
            ring(r_, a, b, h + 1.7, h + 1.7 + r * cone, r * 0.98, 0.05, 30, cap=False)
        for f in range(1, int(h / 6)):
            t = rng.uniform(0, 6.28)
            c_, s_ = a + math.cos(t) * r * 1.02, b + math.sin(t) * r * 1.02
            ruins.box(l, (c_ - 0.35, f * 6, s_ - 0.35), (c_ + 0.35, f * 6 + 1.7, s_ + 0.35), (0, 0, 0))
    for i, (a, b) in enumerate(pts):
        tower(a, b, 5.0, 20 + 5 * rng.random())
        c_, d_ = pts[(i + 1) % len(pts)]
        n = int(math.hypot(c_ - a, d_ - b) / 1.2)
        for j in range(n):
            u, v = a + (c_ - a) * (j + 0.5) / n, b + (d_ - b) * (j + 0.5) / n
            ruins.box(q, (u - 1.3, -14, v - 1.3), (u + 1.3, 13 * tall + (1.2 if j % 2 else 0), v + 1.3), (0, 0.5, 0))
    for a, b, r, h in ((0, 0, 9, 42), (11, -8, 5.5, 56), (-12, 6, 6, 34), (3, 13, 4.2, 48), (-7, -13, 4.5, 38)):
        tower(a, b, r, h)
    ruins.box(q, (-15, -14, -12), (15, 27 * tall, 12), (0, 0.5, 0))
    M = at(x, z, turn, k, y)
    for name, p, m in (("castle", q, stone("castle", light, dark, (1.3, 0.62), 0.03, 1.2, 0.93, 0.07, 0.8)), ("roofs", r_, stone("slate", roof, "#17191b", (0.5, 0.34), 0.03, 0.5, 0.7, 0.03, 0.4)), ("slits", l, light_or_dark(lit))):
        solid(name, p, m).matrix_world = Matrix(M)


def pane(colour, power=2.6):
    """A lit window: brighter in some places than others, as when curtains and people are behind it."""
    m, n = E.new("window")
    o = n.n("TexCoord").outputs["Object"]
    a = n.step(0.30, 0.72, n.noise(o, 0.9, 5.0, 0.6))
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("Emission", [rgb(colour), n.m("MULTIPLY", power, n.m("ADD", 0.16, n.m("POWER", a, 1.6)))]))
    return m


def light_or_dark(lit):
    return pane(lit) if lit else plain("dark", "#050505", 0.6, vary=0.1)


def houses(spots, wall="#b9a587", beam="#2e2219", roof="#6b5a3a", kind="village", lit=None, seed=2):
    """Small houses: x, z, turn, size. village: timber frames and steep thatch. west: plank fronts and a porch. hut: round mud and straw. home: a modern family house, painted boards, white window frames and a porch."""
    rng = np.random.default_rng(seed)
    W_, T_, R_, G_ = (ruins.Parts() for _ in range(4))
    out = []
    for i, (x, z, a, k) in enumerate(spots):
        w, d, h = rng.uniform(5, 8), rng.uniform(6, 9), rng.uniform(3.0, 3.6) * (1.9 if kind == "village" and rng.random() < 0.5 else 1.0)
        q, t, r, l = (ruins.Parts() for _ in range(4))
        if kind == "west":
            w, d, h = rng.uniform(7, 11), 10, rng.uniform(4, 7)
            ruins.box(q, (-w / 2, -1, -d / 2), (w / 2, h, d / 2 - 0.2), (0, 0.5, 0))
            ruins.box(q, (-w / 2 - 0.1, h - 0.4, d / 2 - 0.4), (w / 2 + 0.1, h + rng.uniform(1.4, 2.6), d / 2), (0, 0.6, 0))
            ruins.box(t, (-w / 2, -1, d / 2), (w / 2, 0.28, d / 2 + 2.8), (0, 0.5, 0))
            ruins.box(t, (-w / 2 - 0.2, 3.0, d / 2), (w / 2 + 0.2, 3.14, d / 2 + 3.0), (0, 0.5, 0))
            for u in np.linspace(-w / 2 + 0.15, w / 2 - 0.15, 5):
                ruins.box(t, (u - 0.09, 0.2, d / 2 + 2.6), (u + 0.09, 3.05, d / 2 + 2.78), (0, 0.5, 0))
            for u in (-w / 4, w / 4):
                ruins.box(l, (u - 0.6, 1.1, d / 2 - 0.1), (u + 0.6, 2.5, d / 2 + 0.03), (0, 0, 0))
                ruins.box(l, (u - 0.5, h - 2.1 if h > 5.4 else 1.1, d / 2 - 0.1), (u + 0.5, h - 0.7 if h > 5.4 else 2.5, d / 2 + 0.03), (0, 0, 0))
                ruins.box(t, (u - 0.75, 0.96, d / 2 - 0.1), (u + 0.75, 1.1, d / 2 + 0.10), (0, 0.5, 0)); ruins.box(t, (u - 0.75, 2.5, d / 2 - 0.1), (u + 0.75, 2.64, d / 2 + 0.10), (0, 0.5, 0))
            ruins.box(l, (-0.6, 0.28, d / 2 - 0.1), (0.6, 2.4, d / 2 + 0.05), (0, 0, 0))
        elif kind == "home":
            w, d, h = rng.uniform(8, 10.5), rng.uniform(8, 9.5), 5.5 if rng.random() < 0.6 else 3.1
            top, e, f = h + w * 0.34, 0.45, d / 2
            ruins.box(q, (-w / 2, -1.5, -f), (w / 2, h, f), (0, 0.5, 0))
            q.add(np.array([[-w / 2, h, -f], [w / 2, h, -f], [0, top - 0.1, -f], [-w / 2, h, f], [w / 2, h, f], [0, top - 0.1, f]]), [[0, 2, 1, 1], [3, 4, 5, 5]], (0, 0.5, 0))
            P = np.array([[-w / 2 - e, h - e * 0.68, -f - e], [w / 2 + e, h - e * 0.68, -f - e], [0, top, -f - e], [-w / 2 - e, h - e * 0.68, f + e], [w / 2 + e, h - e * 0.68, f + e], [0, top, f + e]])
            P = np.vstack([P + [0, 0.2, 0], P])
            r.add(P, [[0, 2, 5, 3], [2, 1, 4, 5], [6, 9, 11, 8], [8, 11, 10, 7], [0, 6, 8, 2], [2, 8, 7, 1], [3, 5, 11, 9], [5, 4, 10, 11], [0, 3, 9, 6], [1, 7, 10, 4]], (0, 0.5, 0))
            u = rng.choice([-1, 1]) * w * 0.24
            ruins.box(r, (u - 0.45, h, -1.2), (u + 0.45, top + 0.7, -0.3), (0, 0.5, 0))  # chimney
            def window(u, v, wide_, high_, front=True):
                def bar(a, b, c_, d_, out_):
                    ruins.box(t, *(((a, b, f - 0.05), (c_, d_, f + out_)) if front else ((np.sign(u) * (w / 2) - out_, b, a), (np.sign(u) * (w / 2) + out_, d_, c_))), (0, 0.5, 0))
                m = u if front else front_z
                if front:
                    ruins.box(l, (m - wide_ / 2, v, f - 0.05), (m + wide_ / 2, v + high_, f + 0.03), (0, 0, 0))
                else:
                    ruins.box(l, (np.sign(u) * w / 2 - 0.03, v, m - wide_ / 2), (np.sign(u) * w / 2 + 0.03, v + high_, m + wide_ / 2), (0, 0, 0))
                for a, b, c_, d_, o_ in ((-wide_ / 2 - 0.1, -0.12, wide_ / 2 + 0.1, 0.0, 0.12), (-wide_ / 2 - 0.1, high_, wide_ / 2 + 0.1, high_ + 0.12, 0.09), (-wide_ / 2 - 0.1, 0, -wide_ / 2, high_, 0.07), (wide_ / 2, 0, wide_ / 2 + 0.1, high_, 0.07), (-0.025, 0, 0.025, high_, 0.05), (-wide_ / 2, high_ / 2 - 0.025, wide_ / 2, high_ / 2 + 0.025, 0.05)):
                    bar(m + a, v + b, m + c_, v + d_, o_)
            for v in ([1.0, 3.6] if h > 4 else [1.0]):
                for u in (-w * 0.30, w * 0.30) + ((0.0,) if v > 2 else ()):
                    window(u, v, 1.3, 1.4)
                for s in (-1, 1):
                    for front_z in (-d * 0.25, d * 0.25):
                        window(s, v, 1.1, 1.4, False)
            ruins.box(l, (-0.48, 0.3, f - 0.05), (0.48, 2.4, f + 0.04), (0, 0, 0))
            for a, b, c_, d_ in ((-0.62, 0.3, -0.48, 2.54), (0.48, 0.3, 0.62, 2.54), (-0.62, 2.4, 0.62, 2.54), (-0.36, 0.45, 0.36, 1.3)):
                ruins.box(t, (a, b, f - 0.05), (c_, d_, f + 0.08), (0, 0.5, 0))
            ruins.box(t, (-1.7, -1, f), (1.7, 0.28, f + 1.7), (0, 0.5, 0)); ruins.box(r, (-1.9, 2.75, f), (1.9, 2.9, f + 1.9), (0, 0.5, 0))
            for u in (-1.6, 1.6):
                ruins.box(t, (u - 0.07, 0.2, f + 1.5), (u + 0.07, 2.76, f + 1.64), (0, 0.5, 0))
            for s in (-1, 1):  # white corners
                ruins.box(t, (s * w / 2 - 0.09, -1, f - 0.09), (s * w / 2 + 0.09, h, f + 0.05), (0, 0.5, 0))
        elif kind == "mud":
            h = rng.uniform(3.2, 6.4)
            ruins.box(q, (-w / 2, -1.5, -d / 2), (w / 2, h, d / 2), (0, 0.5, 0))
            for u, v, c_, d_ in ((-w / 2, -d / 2, w / 2, -d / 2 + 0.4), (-w / 2, d / 2 - 0.4, w / 2, d / 2), (-w / 2, -d / 2, -w / 2 + 0.4, d / 2), (w / 2 - 0.4, -d / 2, w / 2, d / 2)):
                ruins.box(q, (u, h - 0.1, v), (c_, h + 0.7, d_), (0, 0.5, 0))
            for u in np.linspace(-w / 2 + 0.7, w / 2 - 0.7, 5):
                ruins.box(t, (u - 0.1, h - 0.55, d / 2 - 0.1), (u + 0.1, h - 0.35, d / 2 + 0.55), (0, 0.5, 0))
            ruins.box(l, (-0.5, -0.2, d / 2 - 0.1), (0.5, 2.0, d / 2 + 0.03), (0, 0, 0)); ruins.box(l, (w / 4 - 0.3, h - 1.6, d / 2 - 0.1), (w / 4 + 0.3, h - 0.9, d / 2 + 0.03), (0, 0, 0))
        else:
            ruins.box(q, (-w / 2, -1.5, -d / 2), (w / 2, h, d / 2), (0, 0.5, 0))
            e, top = 0.55, h + w * 0.72
            P = np.array([[-w / 2 - e, h - 0.4, -d / 2 - e], [w / 2 + e, h - 0.4, -d / 2 - e], [0, top, -d / 2 - e], [-w / 2 - e, h - 0.4, d / 2 + e], [w / 2 + e, h - 0.4, d / 2 + e], [0, top, d / 2 + e]])
            P = np.vstack([P, P - [0, 0.42, 0]])
            r.add(P, [[0, 2, 5, 3], [2, 1, 4, 5], [6, 9, 11, 8], [8, 11, 10, 7], [0, 6, 8, 2], [2, 8, 7, 1], [3, 5, 11, 9], [5, 4, 10, 11], [0, 3, 9, 6], [1, 7, 10, 4]], (0, 0.5, 0))
            q.add(np.array([[-w / 2, h, -d / 2], [w / 2, h, -d / 2], [0, top - 0.5, -d / 2], [-w / 2, h, d / 2], [w / 2, h, d / 2], [0, top - 0.5, d / 2]]), [[0, 2, 1, 1], [3, 4, 5, 5]], (0, 0.5, 0))
            for s in (-1, 1):
                for u in np.linspace(-w / 2, w / 2, 5):
                    ruins.box(t, (u - 0.11, -1, s * d / 2 - 0.05), (u + 0.11, h, s * d / 2 + 0.05), (0, 0.5, 0))
                for u in np.linspace(-d / 2, d / 2, 6):
                    ruins.box(t, (s * w / 2 - 0.05, -1, u - 0.11), (s * w / 2 + 0.05, h, u + 0.11), (0, 0.5, 0))
                for v in np.arange(0.4, h + 0.1, 1.5):
                    ruins.box(t, (-w / 2, v - 0.1, s * d / 2 - 0.05), (w / 2, v + 0.1, s * d / 2 + 0.06), (0, 0.5, 0)); ruins.box(t, (s * w / 2 - 0.05, v - 0.1, -d / 2), (s * w / 2 + 0.06, v + 0.1, d / 2), (0, 0.5, 0))
                for u in (-w / 4, w / 4):
                    ruins.box(l, (u - 0.42, 1.2, s * d / 2 - 0.06), (u + 0.42, 2.2, s * d / 2 + 0.07), (0, 0, 0))
        M = Matrix(at(x, z, a, k))
        for big, p in ((W_, q), (T_, t), (R_, r), (G_, l)):
            if p.n:
                V, F, T = p.done()
                V = np.stack([V[:, 0], -V[:, 2], V[:, 1], np.ones(len(V))], -1) @ np.array(M).T
                big.add(np.stack([V[:, 0], V[:, 2], -V[:, 1]], -1), F, T)
    boards = kind in ("west", "home")
    for name, p, m in (("walls", W_, planks(wall) if boards else plain("plaster", wall, 0.92, bump=0.7, scale=0.8, vary=0.55)), ("beams", T_, plain("white paint", beam, 0.6, bump=0.2, vary=0.15) if kind == "home" else planks(beam)), ("roofs", R_, plain("shingles", roof, 0.9, bump=0.8, scale=9.0, vary=0.5) if kind == "home" else straw(roof)), ("windows", G_, light_or_dark(lit))):
        if p.n:
            solid(name, p, m)


def planks(colour, name="planks"):
    m, n = E.new(name)
    o = n.n("TexCoord").outputs["Object"]
    s, nr = n.n("SeparateXYZ", [o]).outputs, n.n("SeparateXYZ", [n.n("NewGeometry").outputs["True Normal"]]).outputs
    u = n.m("ADD", s[2], n.m("MULTIPLY", n.m("GREATER_THAN", n.m("ABSOLUTE", nr[2]), 0.5), s[0]))
    row = n.m("DIVIDE", u, 0.21)
    gap = n.m("GREATER_THAN", n.m("ABSOLUTE", n.m("SUBTRACT", n.m("FRACT", row), 0.5)), 0.465)
    w = n.n("TexWhiteNoise", [n.m("FLOOR", row)], noise_dimensions="1D") if False else n.n("TexWhiteNoise", [n.n("CombineXYZ", [n.m("FLOOR", row), 0.0, 0.0])], noise_dimensions="3D")
    grain = n.noise(n.v("ADD", n.v("MULTIPLY", o, (0.7, 0.7, 11.0)), n.times(w.outputs[1], 9.0)), 2.2, 9.0, 0.66)
    old = n.noise(o, 0.5, 7.0, 0.64)
    c = n.times(rgb(colour), n.m("ADD", 0.25, n.m("ADD", n.m("MULTIPLY", grain, 1.0), n.m("ADD", n.m("MULTIPLY", w.outputs[0], 0.35), n.m("MULTIPLY", old, 0.35)))))
    c = n.mix(n.m("MULTIPLY", n.step(0.50, 0.68, old), 0.45), c, rgb("#8d8474"))
    c = n.mix(gap, c, n.times(c, 0.15))
    p = n.n("BsdfPrincipled"); n.put(p.inputs["Base Color"], c); p.inputs["Roughness"].default_value = 0.88
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 0.8, "Distance": 0.02, "Height": n.m("SUBTRACT", grain, gap)}))
    S.finish(n, p)
    return m


def straw(colour):
    m, n = E.new("thatch")
    o = n.n("TexCoord").outputs["Object"]
    a, b = n.noise(n.v("MULTIPLY", o, (26, 26, 1.8)), 1.0, 8.0, 0.68), n.noise(o, 0.7, 8.0, 0.64)
    c = n.times(rgb(colour), n.m("ADD", 0.15, n.m("ADD", n.m("MULTIPLY", a, 1.1), n.m("MULTIPLY", b, 0.6))))
    p = n.n("BsdfPrincipled"); n.put(p.inputs["Base Color"], c); p.inputs["Roughness"].default_value = 0.95
    n.put(p.inputs["Normal"], n.n("Bump", {"Strength": 1.0, "Distance": 0.09, "Height": n.m("ADD", a, n.m("MULTIPLY", b, 0.6))}))
    S.finish(n, p)
    return m


# ---------------------------------------------------------------- plants

def plant(which):
    """The app's own plant shapes: kind of material, shape."""
    seen = {}
    for f in ("river_path", "sea_hulk_inland"):
        for t in json.loads((RAW / f / "set.json").read_text()):
            if t["look"] in ("blade", "under"):
                seen.setdefault(t["look"], []).append(t["shape"])
    return list(dict.fromkeys(seen[which]))


def scatter(n, x, z, r, least=0.0, clear=(), seed=1, wet=False, inside=None):
    """Places on dry ground, thrown by hand."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n * 5):
        a, d = rng.uniform(0, 6.283), r * math.sqrt(rng.uniform((least / r) ** 2, 1))
        p, q = x + d * math.cos(a), z + d * math.sin(a)
        if any(math.hypot(p - u, q - v) < w for u, v, w in clear) or (not wet and g(p, q) < 0.6):
            continue
        out.append((p, q))
        if len(out) >= n:
            break
    return out


def trees(n=300, x=0, z=0, r=200, least=0, clear=(), k=(0.8, 1.4), seed=1, dead=False, view=0.0):
    """view: how wide a lane stays open between the lens and what it looks at, as a share of the distance."""
    rng = np.random.default_rng(seed)
    near = [(float(e[0]), float(e[2]), 5.0) for e in NOW["eye"][:: max(1, len(NOW["eye"]) // 12)]]
    if view:
        e, f = NOW["eye"][len(NOW["eye"]) // 2], NOW["fwd"][len(NOW["fwd"]) // 2]; d_ = math.hypot(e[0] - x, e[2] - z); h = math.hypot(f[0], f[2])
        near += [(float(e[0] + f[0] / h * d_ * t), float(e[2] + f[2] / h * d_ * t), 7 + view * d_ * t) for t in np.linspace(0, 0.9, 14)]
    at_ = scatter(n, x, z, r, least, [*clear, *near], seed)
    for j, pair in enumerate(json.loads((RAW / "trees.json").read_text())):
        M = [at(p, q, rng.uniform(0, 6.28), rng.uniform(*k), up=-0.15) for p, q in at_[j::3]]
        if not M:
            continue
        for i, look in zip(pair, ("solid-bark", "leaf")):
            if dead and look == "leaf":
                continue
            s = E.shape(i)
            o = E.mesh(f"wood {look}{j}", s["position"], s["index"].reshape(-1, 3), s.get("uv"), s.get("color"))
            if s.get("color") is None:
                a = o.data.attributes.new("shade", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.ones(len(s["position"]) * 4, np.float32))
            o.data.materials.append(E.material(look)[1])
            E.many(f"many wood {look}{j}", o, M)


def grass(n=9000, r=26, k=(0.5, 1.1), kind="blade", seed=4, far=None, back=0):
    """Tufts near the lens, where one would see that a green floor is only paint."""
    rng = np.random.default_rng(seed)
    e = NOW["eye"].mean(0); f = NOW["fwd"].mean(0); yaw = math.atan2(f[0], f[2]); e = e - np.array([math.sin(yaw), 0, math.cos(yaw)]) * back  # back: begins behind the lens, for a view from the air
    P = []
    while len(P) < n:
        d, a = 1.0 + (r if far is None else far) * rng.random() ** 1.5, yaw + rng.uniform(-0.8, 0.8)
        p, q = e[0] + d * math.sin(a), e[2] + d * math.cos(a)
        P.append((p, q))
    shapes = plant(kind)
    for j, i in enumerate(shapes):
        s = E.shape(i)
        o = E.mesh(f"{kind}{j}", s["position"], s["index"].reshape(-1, 3), s.get("uv"), s.get("color"))
        o.data.materials.append(E.material(kind)[1])
        E.many(f"many {kind}{j}", o, [at(p, q, rng.uniform(0, 6.28), rng.uniform(*k), up=-0.03) for p, q in P[j :: len(shapes)] if g(p, q) > 0.5])


def branch(P, R, F, a, b, r0, r1, n=12, bend=None):
    """A bent round limb from a to b."""
    t = np.linspace(0, 1, 9)[:, None]
    c = np.array(a) * (1 - t) + np.array(b) * t
    if bend is not None:
        c = c + np.sin(np.pi * t) * np.array(bend)
    d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    u = np.cross(d, [0.13, 0.21, 0.97] if abs(d[0][2]) < 0.9 else [1, 0, 0.1]); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(d, u)
    q = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = (r0 * (1 - t) + r1 * t)[:, :, None] * (1 + 0.16 * np.sin(q * 5 + a[0]) * (r0 > 3))[None, :, None]
    k = sum(len(p) for p in P)
    P.append((c[:, None] + r * (np.cos(q)[None, :, None] * u[:, None] + np.sin(q)[None, :, None] * v[:, None])).reshape(-1, 3))
    F.append(D.grid(len(c), n, True) + k)
    return c[-1]


def great_tree(x, z, high=170, thick=17, seed=5, glow=None, leaves=5200):
    """One tree as tall as a mountain, its roots over the rock and its crown in the clouds."""
    rng = np.random.default_rng(seed)
    P, F, tips = [], [], []
    o = np.array([x, -z, g(x, z) - 6])
    top = branch(P, None, F, o, o + [6, 4, high * 0.42], thick, thick * 0.62, 40, (5, -4, 0))
    for i in range(11):  # roots
        a = i * 0.571 + rng.uniform(-0.2, 0.2); l = rng.uniform(26, 62)
        e = o + [math.cos(a) * l, math.sin(a) * l, 0]; e[2] = g(e[0], -e[1]) - 1.5
        branch(P, None, F, o + [math.cos(a) * thick * 0.5, math.sin(a) * thick * 0.5, 17], e, thick * 0.34, 0.9, 14, (0, 0, 7))

    def grow(p, d, l, r, deep):
        d = d / np.linalg.norm(d)
        e = branch(P, None, F, p, p + d * l, r, r * 0.55, 16 if deep > 2 else 8, rng.normal(0, l * 0.09, 3))
        if deep <= 1:
            tips.extend([e, p + d * l * 0.55])
        if deep:
            for _ in range(3 if deep > 1 else 2):
                q = d + rng.normal(0, 0.62, 3); q[2] = q[2] * 0.55 + 0.16
                grow(e, q, l * rng.uniform(0.62, 0.78), r * 0.52, deep - 1)
    for i in range(6):
        a = i * 1.047 + rng.uniform(-0.3, 0.3)
        grow(top, np.array([math.cos(a), math.sin(a), rng.uniform(0.35, 0.95)]), high * 0.25, thick * 0.42, 4)
    m = E.mesh("great tree", np.vstack(P), np.vstack(F)); a = m.data.attributes.new("shade", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.ones(sum(map(len, P)) * 4, np.float32))
    m.data.materials.append(stone("old bark", "#6d5a47", "#1f1813", (400, 400), 0.0, 1.6, 0.95, 0.9, 1.0))
    tips = np.array(tips); shapes = json.loads((RAW / "trees.json").read_text())
    for j, (_, i) in enumerate(shapes):
        s = E.shape(i); p = s["position"]; mid = (p.max(0) + p.min(0)) / 2; wide = np.ptp(p, axis=0).max()
        c = E.mesh(f"crown{j}", (p - mid) / wide, s["index"].reshape(-1, 3), s.get("uv"), s.get("color")); c.data.materials.append(E.material("leaf")[1])
        pick = tips[rng.integers(0, len(tips), leaves // 90)]
        E.many(f"many crown{j}", c, [np.array(Matrix.Translation(tuple(q + rng.normal(0, 5, 3))) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(rng.normal(0, 0.4), 4, "X") @ Matrix.Scale(rng.uniform(24, 40), 4)) for q in pick])


# ---------------------------------------------------------------- fire, smoke, stone that glows

def lava(x, z, runs=9, long_=900, wide=5.0, start=30, seed=3, colour="#ff4a10", power=9.0):
    """Molten rock finding its own way down a cone, dark crust breaking open over bright seams."""
    m, n = E.new("lava")
    pos, time = n.n("NewGeometry").outputs["Position"], n.n("Value")
    w = n.v("ADD", pos, n.n("CombineXYZ", [0.0, 0.0, n.m("MULTIPLY", time, 0.8)]))
    v = n.n("TexVoronoi", {"Vector": n.v("ADD", n.times(w, 0.22), n.times(n.n("TexNoise", {"Vector": w, "Scale": 0.5}).outputs[1], 0.8)), "Scale": 1.0}, feature="DISTANCE_TO_EDGE").outputs[0]
    hot = n.m("ADD", n.step(0.20, 0.02, v), n.m("MULTIPLY", n.noise(w, 0.35, 6.0, 0.6), 0.35))
    e = n.n("Emission", [n.ramp(hot, [(0.15, "#2a0501"), (0.45, colour), (0.95, "#ffb347")]), n.m("MULTIPLY", n.m("POWER", hot, 1.7), power)])
    p = n.n("BsdfPrincipled"); p.inputs["Base Color"].default_value = (0.012, 0.010, 0.010, 1); p.inputs["Roughness"].default_value = 0.85
    S.finish(n, n.n("AddShader", [p, e]))
    E.EACH.append(lambda f: setattr(time.outputs[0], "default_value", f / NOW["fps"]))
    rng = np.random.default_rng(seed)
    for i in range(runs):
        a = 6.283 * i / runs + rng.uniform(-0.3, 0.3); p_ = np.array([x + math.cos(a) * start, z + math.sin(a) * start]); path = [p_.copy()]; d = np.array([math.cos(a), math.sin(a)])
        for _ in range(int(long_ * rng.uniform(0.4, 1.0) / 5)):
            s = np.array([g(p_[0] + 4, p_[1]) - g(p_[0] - 4, p_[1]), g(p_[0], p_[1] + 4) - g(p_[0], p_[1] - 4)])
            d = 0.72 * d - 0.28 * s / (np.linalg.norm(s) + 1e-6); d /= np.linalg.norm(d); p_ = p_ + d * 5; path.append(p_.copy())
        c = np.array(path); side = np.gradient(c, axis=0); side = np.stack([-side[:, 1], side[:, 0]], 1); side /= np.linalg.norm(side, axis=1)[:, None] + 1e-9
        t = np.linspace(0, 1, len(c)); w_ = wide * (0.5 + 0.9 * t) * (1 + 0.5 * np.sin(t * 23 + i)) * np.clip((1 - t) * 8, 0.1, 1)
        V = [[*(c[j] + side[j] * w_[j] * u), 0] for j in range(len(c)) for u in (-1, -0.5, 0, 0.5, 1)]
        V = [(vx, -vz, g(vx, vz) + 0.9 - 0.8 * abs(u)) for (vx, vz, _), u in zip(V, [-1, -0.5, 0, 0.5, 1] * len(c))]
        o = E.mesh(f"lava{i}", np.array(V), D.grid(len(c), 5, False)); o.data.materials.append(m)


def smoke(spots, colour=(0.10, 0.095, 0.09), rise=6.0, most=0.9):
    """Columns that already stand when the picture begins. spots: x, z, height above the ground, size."""
    out = []
    for x, z, y, s in spots:
        out.append((x, g(x, z) + y, z, s, -40.0, 14.0))
    W.clouds(out, NOW["n"], NOW["fps"], NOW["data"], colour, rise=rise, thin=(0.0, 0.0), most=most)


def column(spots, colour=(0.10, 0.095, 0.09), most=0.62, lean=0.9):
    """Smoke from something burning: thin where it leaves the ground, wider and leaning as it climbs. spots: x, z, height of its foot, how wide it gets."""
    out = []
    for j, (x, z, y, s) in enumerate(spots):
        for i in range(9):
            t = i / 8
            out.append((x + s * lean * t**1.5 + 0.10 * s * math.sin(i * 2.3 + j), g(x, z) + y + s * 2.7 * t, z + 0.05 * i, s * (0.22 + 0.95 * t), -40.0 - 0.7 * i, 14.0))
    W.clouds(out, NOW["n"], NOW["fps"], NOW["data"], colour, rise=1.2, thin=(0.0, 0.0), most=most)


def fires(spots, power=900, size=1.0, colour=(1.0, 0.42, 0.10)):
    """Open flames: soft tongues that always face the lens, and a lamp that breathes but never flashes. spots: x, z, height above ground, size."""
    M = NOW["data"][:, :16].reshape(-1, 4, 4).transpose(0, 2, 1)
    m, n = E.new("flame")
    uv, time, rnd = n.n("SeparateXYZ", [n.n("TexCoord").outputs["Object"]]).outputs, n.n("Value"), n.n("ObjectInfo").outputs["Random"]
    p = n.n("CombineXYZ", [n.m("ADD", n.m("MULTIPLY", uv[0], 1.3), n.m("MULTIPLY", rnd, 50.0)), n.m("SUBTRACT", n.m("MULTIPLY", uv[1], 0.75), n.m("MULTIPLY", time, 1.5)), n.m("MULTIPLY", time, 0.35)])
    f = n.noise(p, 1.5, 6.0, 0.62)
    shape = n.m("SUBTRACT", n.m("SUBTRACT", 1.0, n.m("MULTIPLY", n.m("ABSOLUTE", uv[0]), n.m("ADD", 1.15, n.m("MULTIPLY", n.m("ADD", uv[1], 1.0), 0.75)))), n.m("MULTIPLY", n.m("ADD", uv[1], 1.0), 0.40))
    k = n.step(0.38, 1.0, n.m("ADD", shape, n.m("MULTIPLY", n.m("SUBTRACT", f, 0.5), 1.7)))
    k = n.m("MULTIPLY", k, n.step(-1.0, -0.8, uv[1]))
    n.put(n.t.nodes.new("ShaderNodeOutputMaterial").inputs[0], n.n("AddShader", [n.n("BsdfTransparent"), n.n("Emission", [n.ramp(k, [(0.0, (0.25, 0.02, 0.0)), (0.5, tuple(colour)), (1.0, (1.0, 0.75, 0.35))]), n.m("MULTIPLY", n.m("POWER", k, 1.6), 9.0)])]))
    obs = []
    for i, (x, z, y, s) in enumerate(spots):
        o = E.mesh(f"flame{i}", np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], float), np.array([[0, 1, 2, 3]])); o.data.materials.append(m)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        h = g(x, z) + y
        li = lamp(x, h + s * 0.6, z, power * s * s, "#ff8a3c", 0.3 * s) if i < 14 else None
        obs.append((o, x, z, h, s, li, i))

    def go(fr):
        time.outputs[0].default_value = fr / NOW["fps"]
        c = M[min(fr, len(M) - 1)]
        for o, x, z, h, s, li, i in obs:
            a = math.atan2(c[0, 3] - x, c[2, 3] - z)
            o.matrix_world = Matrix.Translation((x, -z, h + s * 0.95)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Scale(s, 4)
            if li:
                li.energy = power * s * s * (0.92 + 0.08 * math.sin(fr * 0.55 + i) + 0.05 * math.sin(fr * 1.31 + 2 * i))
    E.EACH.append(go)


def crystals(spots, colour="#c24d9a", glow=0.6, seed=6, rough=0.12):
    """Clusters of six-sided crystals. spots: x, z, height of the tallest, how many."""
    m, n = E.new("crystal")
    o, rnd = n.n("TexCoord").outputs["Object"], n.n("ObjectInfo").outputs["Random"]
    lw = n.n("LayerWeight", [0.35]).outputs["Facing"]
    a = n.noise(o, 0.9, 7.0, 0.62)
    c = n.times(rgb(colour), n.m("ADD", 0.45, n.m("MULTIPLY", a, 1.2)))
    p = n.n("BsdfPrincipled"); n.put(p.inputs["Base Color"], c); p.inputs["Roughness"].default_value = rough; p.inputs["Transmission Weight"].default_value = 0.55; p.inputs["IOR"].default_value = 1.5
    n.put(p.inputs["Emission Color"], c); n.put(p.inputs["Emission Strength"], n.m("MULTIPLY", n.m("ADD", 0.25, n.m("MULTIPLY", n.m("POWER", a, 3.0), 4.0)), n.m("MULTIPLY", glow, n.m("ADD", 0.3, n.m("SUBTRACT", 1.0, lw)))))
    S.finish(n, p)
    rng = np.random.default_rng(seed); q = ruins.Parts()
    for x, z, h, k in spots:
        for i in range(k):
            l, r = h * rng.uniform(0.25, 1.0) if i else h, 0
            r = l * rng.uniform(0.07, 0.13)
            t, tilt = rng.uniform(0, 6.283), rng.uniform(0, 0.55) if i else 0.06
            a_ = np.linspace(0, 2 * np.pi, 7)[:-1] + rng.uniform(0, 1)
            P = np.vstack([np.stack([r * 0.8 * np.cos(a_), np.full(6, -0.25 * l), r * 0.8 * np.sin(a_)], 1), np.stack([r * np.cos(a_), l * (0.72 + 0.06 * rng.random(6)), r * np.sin(a_)], 1), [[r * 0.2, l, 0]]])
            R = np.array(Matrix.Rotation(t, 3, "Y") @ Matrix.Rotation(tilt, 3, "X"))
            P = P @ R.T; w = h * 0.24
            u, v = x + rng.normal(0, w) * (i > 0), z + rng.normal(0, w) * (i > 0)
            j = np.arange(6); k_ = (j + 1) % 6
            q.add(P + [u, g(u, v), v], [[b, b + 6, d + 6, d] for b, d in zip(j, k_)] + [[b + 6, 12, d + 6, d + 6] for b, d in zip(j, k_)], (0, 0.5, 0))
    solid("crystals", q, m)


def gem(x, z, y, size=0.06, colour="#40ff80", power=4.5, lamp_=3.0):
    """One cut stone with light in it."""
    bpy.ops.mesh.primitive_ico_sphere_add(radius=size, subdivisions=1, location=(x, -z, g(x, z) + y))
    o = bpy.context.object; o.scale = (1, 0.8, 1.35); o.data.materials.append(plain("gem", colour, 0.1, 0.0, 0.1, glow=(colour, power))); o.data.shade_flat()
    lamp(x, g(x, z) + y + size * 2.5, z, lamp_, colour, size)


def bolts(spots, seed=3, power=1.1e6, wide=0.17):
    """Lightning that writhes slowly and never flashes. spots: x, z, height of its foot above the ground, height of its top."""
    glow = light("bolt", (0.50, 0.70, 1.0, 1), 150.0)
    rng = np.random.default_rng(seed); K, N = 200, 8; obs = []; thin = wide * 0.40
    seeds = rng.uniform(0, 100, (len(spots), N, 3, 7)); jag = np.cumsum(rng.normal(0, 1, (len(spots), N, K, 3)), 2); jag -= np.linspace(0, 1, K)[None, None, :, None] * jag[:, :, -1:]; jag /= np.abs(jag).max((2, 3), keepdims=True)  # the crooked path that real lightning takes
    for i, (x, z, y, top) in enumerate(spots):
        o = people.curves(f"bolt{i}", np.zeros((N, K, 3)), np.full(N, 0.3), np.ones((N, 3)), taper=0.2); o.data.materials.append(glow)
        lamp(x, g(x, z) + y + 5, z, power * (wide / 0.17) ** 2, "#7fb0ff", 3.0)
        obs.append((o, np.array([x, -z, g(x, z) + y]), top))

    def go(f):
        t = f / NOW["fps"]; y = np.linspace(0, 1, K)
        for i, (o, p, top) in enumerate(obs):
            P = np.zeros((N, K, 3)); s = top / 95
            for b in range(N):
                w = np.zeros((K, 3))
                for q, (fr, am) in enumerate(((2, 9), (5, 5), (11, 2.6), (23, 1.3), (47, 0.7))):
                    for x in range(3):
                        h = seeds[i, b, x, q]; w[:, x] += am * s * np.sin(y * fr * 2.1 + h + t * (0.6 + 0.25 * q)) * np.sin(y * fr * 1.3 + h * 1.7 - t * 0.5)
                w = w * 0.55 + jag[i, b] * 5.5 * s; w *= np.minimum(1, y * 5)[:, None]
                if b == 0:
                    P[b] = p + y[:, None] * np.array([0, 0, top]) + w
                else:
                    k0 = int(26 + (seeds[i, b, 0, 0] * 23) % 140); d = np.array([np.cos(seeds[i, b, 1, 1]), np.sin(seeds[i, b, 1, 1]), -0.5]) * (14 + seeds[i, b, 2, 2] % 16) * s
                    P[b] = P[0][k0] + y[:, None] * d + w * 0.35
            o.data.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel())
            R = np.array([thin] + [thin / 3] * (N - 1))[:, None] * (1 - 0.6 * y[None])
            o.data.attributes["radius"].data.foreach_set("value", (np.broadcast_to(R, (N, K)) * (0.85 + 0.15 * np.sin(t * 5 + i * 2))).astype(np.float32).ravel()); o.data.update_tag()
    E.EACH.append(go)


# ---------------------------------------------------------------- people and creatures

def robed(n=60, x=0, z=0, r=12, face=None, clear=(), seed=5, least=0, gap=0.75, spots=None, k=1.0, kinds=None, hair=None, cloth=None, over=None, up=0.0):
    """Ordinary people in plain robes, or in today's clothes (kinds from 100, see watchers.TODAY). up: 0.05 on a street. face: a place (x, z) they look at, or a direction. spots: x, z, turn, size. hair, cloth, over: colours, for someone the story names."""
    import watchers as Q
    rng = np.random.default_rng(seed)
    P = []
    for p in spots or scatter(n * 3, x, z, r, least, clear, seed):
        if spots or all(math.hypot(p[0] - u[0], p[1] - u[1]) > gap for u in P):
            P.append(p)
    P = P if spots else P[:n]
    which, mat = (np.array(kinds) if spots and kinds and len(kinds) == len(P) else rng.choice(kinds or range(len(Q.KINDS)), len(P))), Q.dress(hair, cloth, over, clean=bool(kinds and min(kinds) >= 100))
    for i in sorted(set(which)):
        V, T, part, bones, swing, top = Q.person(int(i))
        o = E.mesh(f"robed{i} {seed}", V, T); a = o.data.attributes.new("part", "FLOAT", "POINT"); a.data.foreach_set("value", part.astype(np.float32)); o.data.materials.append(mat)
        o.shape_key_add(name="Basis")
        b = o.shape_key_add(name="body"); b.data.foreach_set("co", Q.moved(V, part, bones, 0.10 if swing > 0.2 else 0.02, (0.02, -0.015), 0.10).astype(np.float32).ravel()); b.slider_min = -1
        w, ph = rng.uniform(0.2, 0.4), rng.uniform(0, 6.28)
        sway = lambda f, w=w, ph=ph: 0.7 * math.sin(6.283 * w * f / NOW["fps"] + ph)
        for f in range(0, NOW["n"] + 4, 4):
            b.value = sway(f); b.keyframe_insert("value", frame=f)
        M = []
        for p, c in zip(P, which):
            if c == i:
                t = rng.uniform(0, 6.28) if face is None else (face if np.isscalar(face) else math.atan2(face[0] - p[0], face[1] - p[1])) + rng.normal(0, 0.18)
                if len(p) > 2:
                    t = p[2]
                M.append(at(p[0], p[1], t, k * (p[3] if len(p) > 3 else rng.normal(1.0, 0.045)), up=up))
        E.many(f"many robed{i} {seed}", o, M)
        if top in ("short", "beard", "long"):  # whoever comes close gets real hair
            for j, m_ in enumerate(M):
                m_ = np.array(m_); near_ = np.hypot(NOW["eye"][:, 0] - m_[0, 3], -NOW["eye"][:, 2] - m_[1, 3]).min()
                if near_ < 15:
                    S_ = Q.strands(V, T, part, top, seed + 7 * j + int(i), 11000 if near_ < 9 else 5000)
                    f_ = lambda Z: Q.moved(Z.reshape(-1, 3), np.full(Z.size // 3, 2.0), bones, 0, (0.02, -0.015), 0.10).reshape(Z.shape)
                    d_ = f_(S_) - S_; base_ = rgb(hair or ["#17100c", "#241812", "#3a2616", "#0f0b09"][(j + int(i)) % 4]); r2 = np.random.default_rng(j)
                    tint = np.array(tuple(base_)[:3])[None] * r2.uniform(0.6, 1.5, (len(S_), 1)) * r2.uniform(0.92, 1.08, (len(S_), 3))
                    h_ = people.curves(f"hairs{i} {j} {seed}", S_, np.full(len(S_), 0.00042 if near_ < 9 else 0.0007), np.clip(tint, 0.002, 1), taper=0.35)
                    h_.data.materials.append(people.hair_material(f"hairs{i} {j}", 0.38)); h_.matrix_world = Matrix(m_.tolist())
                    E.EACH.append(lambda f, h_=h_, S_=S_, d_=d_, sway=sway: h_.data.attributes["position"].data.foreach_set("vector", (S_ + d_ * sway(f)).astype(np.float32).ravel()))


POSES = {"stand": ("skull_wall_caught", 4, 0), "proud": ("arrival_order", 0, 5), "talk": ("doc_green_guide", 1, 200), "look": ("sea_hulk_inland", 1, 0), "guard": ("two_steves_change", 0, 20), "wait": ("two_steves_claim", 0, 150), "ready": ("arrival_worms", 0, 60), "fight": ("river_plant", 1, 0)}
WALKS = {"walk": ("river_path", 2), "march": ("river_path", 0), "stalk": ("skull_wall_storm", 4)}


def cast(who):
    """People and giants from the first film's own bodies. who: list of (body, pose or walk, x, z, turn, size, skin colour, speed or None).
    body: human (plain working clothes), hulk, fighter (straps and shoulder armour), red_king, or steel for a machine."""
    kinds, spots = [], []
    for body, pose, x, z, a, k, tint, *rest in who:
        model = {"human": "doc_green", "fighter": "gladiator", "steel": "gladiator", "ragged": "doc_green"}.get(body, body)
        if pose in WALKS:
            J, names = D.walker(*WALKS[pose], NOW["n"], rest[0] if rest else 0.7, x, z, a, k, start=int(abs(x * 7 + z * 3)) % 17); M = np.eye(4)
        else:
            J, names = D.still(*POSES[pose], NOW["n"]); M = W.put(x, z, a, k)
        slim = np.diag([0.74, 1.0, 0.80, 1.0]) if body in ("human", "ragged") else np.eye(4)
        if pose in WALKS and body in ("human", "ragged"):  # slimmer, but still over their own feet
            T = np.array(Matrix.Translation((0, 0, 0))); h = names.index("hips"); c, s_ = math.cos(a), math.sin(a)
            R = np.array(Matrix.Rotation(a, 4, "Y")); L_ = R @ slim @ R.T
            out = J.copy()
            for f in range(len(J)):
                p = J[f, h, :3, 3].copy(); q = np.eye(4); q[:3, 3] = p; q_ = np.eye(4); q_[:3, 3] = -p; out[f] = q @ L_ @ q_ @ J[f]
            J = out
        else:
            M = M @ slim
        if tint == "metal":
            tint = plain("man of steel", "#9aa0a6", 0.32, 1.0, 0.3, 2.0, 0.35)
        kinds.append((model, J, W.metal() if body == "steel" else tint, names, body != "steel")); spots.append([M])
    many = [i for i, k in enumerate(kinds) if k[4]]
    if many:
        W.crowd([kinds[i] for i in many], [spots[i] for i in many], NOW["n"])
    for i, k in enumerate(kinds):
        if not k[4]:  # a machine also has a spine, hips and thigh bones between its plates
            W.core(W.crowd([k], [spots[i]], NOW["n"]), k[1], k[3], np.array(spots[i]), 0.0)


def horde(body="ragged", n=200, x=0, z=0, wide=40, deep=60, a=0.0, k=(0.7, 0.8), tints=("#596052", "#6b6659", "#4c5148"), gap=1.0, speed=0.4, seed=8, clear=2.6, far=False):
    """Many of one kind, walking the same way, each at its own pace. a: where they walk."""
    rng = np.random.default_rng(seed)
    model = {"human": "doc_green", "ragged": "doc_green", "fighter": "gladiator", "steel": "gladiator"}.get(body, body)
    w, J = W.plan.bones("river_path", 2 if body != "steel" else 0); names = w["bones"]
    walk = W.at_home(J, names); kinds, spots, pace = [], [], []
    for i in range(1 if body == "steel" else 5):
        A = W.cycle(walk, NOW["n"], speed * (1 + 0.10 * i), 11 * i, stay=True)
        if body == "steel":
            A = W.droop(W.cycle(walk, NOW["n"], speed, 0, stay=True), W.at_home(W.plan.bones("arrival_order", 0)[1][5:], names)[0], names)
        kinds.append((model, A, W.metal() if body == "steel" else tints[i % len(tints)], names, body != "steel")); spots.append([]); pace.append(W.LAST[0])
    P, eye = [], NOW["eye"][:, [0, 2]]
    f, s = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])
    for _ in range(n * 25):
        p = np.array([x, z]) + s * rng.uniform(-wide, wide) + f * rng.uniform(-deep, deep)
        if all((p[0] - u[0]) ** 2 + (p[1] - u[1]) ** 2 > gap**2 for u in P):
            i = int(rng.integers(0, len(kinds))); path = p + np.linspace(0, pace[i] * NOW["n"], 30)[:, None] * f
            if np.linalg.norm(path - eye[np.linspace(0, len(eye) - 1, 30).astype(int)], axis=1).min() < clear:
                continue
            P.append(p); q = W.put(p[0], p[1], a + rng.normal(0, 0.06 if body == "steel" else 0.2), rng.uniform(*k))
            spots[i].append(q @ (np.diag([rng.uniform(0.74, 0.88), 1.0, 0.82, 1.0]) if model == "doc_green" else np.eye(4)))
        if len(P) >= n:
            break
    src = W.crowd(kinds, spots, NOW["n"], 9 if n > 40 else 0, pace, picture=1024 if n > 40 else 2048)
    if body == "steel":
        W.core(src, kinds[0][1], names, np.array(spots[0]), pace[0])


def wall_of_the_shield(far=30, like=None, one=False):
    W.the_wall(far=far, like=like, one=one)


def swarm():
    W.the_wave(NOW["n"], NOW["fps"])


def flock(n=9000, x=0, z=0, y=60, wide=160, long_=700, a=0.0, size=(0.9, 2.1), seed=5, near=48):
    """The insect swarm, anywhere: a river of them in the air, flowing toward a. None comes nearer to the lens than near: they are made to be seen from far away."""
    rng = np.random.default_rng(seed); o = W.bug()
    lane, dist, high, sd = rng.normal(0, 0.42, n), rng.random(n), rng.normal(0, 0.45, n), rng.uniform(0, 100, (n, 3))
    m = E.many("many bug", o, [np.array(Matrix.Rotation(a + rng.normal(0, 0.3), 4, "Z") @ Matrix.Rotation(rng.normal(0, 0.2), 4, "X") @ Matrix.Scale(float(rng.uniform(*size)), 4)) for _ in range(n)])
    f, s = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)])

    def where(fr):
        t = fr / NOW["fps"]; d = long_ * (((dist + t * 0.012) % 1.0) - 0.5)
        l = lane * wide * (0.6 + 0.4 * np.sin(d / 90 + 1)) + 0.25 * wide * np.sin(d / 130 + t * 0.1) + 2.6 * np.sin(sd[:, 0] + t * 2.1)
        h = y + high * y * 0.5 + y * 0.28 * np.sin(d / 80 + t * 0.2) + 1.8 * np.sin(sd[:, 1] + t * 2.7)
        p = np.array([x, z]) + f * d[:, None] + s * l[:, None]
        return np.stack([p[:, 0], np.maximum(h, 4) + 6, p[:, 1]], -1)
    close = np.zeros(n, bool)
    for fr in range(0, NOW["n"], 4):
        close |= np.linalg.norm(where(fr) - NOW["eye"][min(fr, len(NOW["eye"]) - 1)], axis=1) < near

    def go(fr):
        q = where(fr); q[close, 1] = -300.0
        m.data.vertices.foreach_set("co", np.stack([q[:, 0], -q[:, 2], q[:, 1]], -1).astype(np.float32).ravel()); m.data.update()
    E.EACH.append(go)


def beast(spots):
    """The first film's creatures: dinosaur, bull, worm. spots: which, take, person, x, z, turn, size, speed (0 stands)."""
    import creatures
    for which, take, i, x, z, a, k, slow in spots:
        src = creatures.load(which); w, J = W.plan.bones(take, i); names = w["bones"]
        J = np.linalg.inv(W.put(0, 0, 0, 1, 0)) @ J
        root = J[0, names.index("hips") if "hips" in names else 0]
        T = np.eye(4); T[:3, 3] = -root[:3, 3]; T[1, 3] = -J[0, :, 1, 3].min()
        h = math.atan2(root[0, 2], root[2, 2]); R = np.array(Matrix.Rotation(-h, 4, "Y"))
        idx = np.clip((np.arange(NOW["n"]) * (slow or 0.5)).astype(int), 0, len(J) - 1)
        people.act(src, w, W.put(x, z, a, k) @ (R @ T @ J[idx]), np.ones(NOW["n"]))
        for o in [src["rig"], src["skin"], src["kit"], *src["hair"]]:
            if o:
                o.hide_render = True


def stones(n=60, x=0, z=0, r=40, size=(0.4, 2.5), seed=9, clear=()):
    R, rng = E.rocks(), np.random.default_rng(seed)
    P = scatter(n, x, z, r, 0, [*clear, *[(float(e[0]), float(e[2]), 2.0) for e in NOW["eye"][::20]]], seed)
    for j in range(4):
        M = [at(p, q, rng.uniform(0, 6.28), size[0] * (size[1] / size[0]) ** (rng.random() ** 2) / R[j][1], up=-0.1) for p, q in P[j::4]]
        if M:
            E.many(f"many big{j}", R[j][0], M)
    for o, _ in R:
        o.hide_render = True


# ---------------------------------------------------------------- rooms and arenas

def hall(x=0, z=0, long_=70, wide=13, high=17, light_="#8d8577", dark="#3c3732", glow="#46ff9a", power=9000, steps=True, throne=True, columns=9, roof=True, fire=False):
    """A great room of columns seen down its length (toward -z), lit from behind whatever stands at the end."""
    y = g(x, z); q = ruins.Parts(); m = stone("hall", light_, dark, (2.2, 1.1), 0.012, 0.6, 0.55, 0.03, 0.4)
    ruins.box(q, (x - wide - 9, y - 1, z - long_), (x + wide + 9, y + 0.06, z + 14), (0, 0.5, 0))
    for s in (-1, 1):
        for i in range(columns):
            c = z + 6 - i * (long_ - 4) / columns
            ring(q, x + s * wide * 0.62, c, y, y + high, 1.15, 1.0, 26)
            ruins.box(q, (x + s * wide * 0.62 - 1.6, y, c - 1.6), (x + s * wide * 0.62 + 1.6, y + 0.9, c + 1.6), (0, 0.5, 0)); ruins.box(q, (x + s * wide * 0.62 - 1.6, y + high - 1.2, c - 1.6), (x + s * wide * 0.62 + 1.6, y + high, c + 1.6), (0, 0.5, 0))
        ruins.box(q, (x + s * (wide + 1), y - 1, z - long_), (x + s * (wide + 3), y + high + 3, z + 14), (0, 0.5, 0)) if s < 0 else ruins.box(q, (x + wide + 1, y - 1, z - long_), (x + wide + 3, y + high + 3, z + 14), (0, 0.5, 0))
    if roof:
        ruins.box(q, (x - wide - 3, y + high, z - long_), (x + wide + 3, y + high + 2, z + 14), (0, 0.5, 0))
    ruins.box(q, (x - wide - 3, y - 1, z - long_ - 2), (x + wide + 3, y + high + 3, z - long_), (0, 0.5, 0))
    e = z - long_ + 8
    if steps:
        for i in range(7):
            ruins.box(q, (x - 9 + i * 0.7, y + i * 0.42, e - 8), (x + 9 - i * 0.7, y + (i + 1) * 0.42, e + 6 - i * 0.9), (0, 0.5, 0))
    if throne:
        h = y + 2.94
        ruins.box(q, (x - 1.3, h, e - 2.6), (x + 1.3, h + 1.0, e - 0.4), (0, 0.5, 0)); ruins.box(q, (x - 1.5, h, e - 3.2), (x + 1.5, h + 5.2, e - 2.5), (0, 0.5, 0))
        for s in (-1, 1):
            ruins.box(q, (x + s * 1.45 - 0.28, h, e - 2.6), (x + s * 1.45 + 0.28, h + 1.7, e - 0.3), (0, 0.5, 0)); ruins.box(q, (x + s * 1.35 - 0.2, h + 5.0, e - 3.1), (x + s * 1.35 + 0.2, h + 6.6, e - 2.6), (0, 0.5, 0))
    solid("hall", q, m)
    if glow:
        lamp(x, y + 5.5, z - long_ + 2.0, power, glow, 1.6)
        lamp(x, y + high - 3, z - long_ * 0.4, power * 0.22, glow, 2.5)
    if fire:
        fires([(x + s * wide * 0.36, z - 2 - i * 13, 1.0, 0.7) for i in range(4) for s in (-1, 1)], 500)


def arena(x, z, people_=True):
    """The first film's arena, moved to another place."""
    for i, t in enumerate(json.loads((RAW / "arrival_arena" / "set.json").read_text())):
        import base64
        if t["look"].startswith(("solid-rock-2.4", "solid-timber")) or t["look"] == "crowd":
            M = np.frombuffer(base64.b64decode(t["at"]), np.float32).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float); M = np.array([C @ m @ CI for m in M])
            if not NOW.get("arena") or NOW["arena"][0] != (x, z):
                A = np.array([-1e9, 0, 0])
                s = [q for q in json.loads((RAW / "arrival_arena" / "set.json").read_text()) if q["look"].startswith("solid-rock-2.4")][0]
                m0 = np.frombuffer(base64.b64decode(s["at"]), np.float32).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float); A = np.array([C @ m @ CI for m in m0])[0][:3, 3]
                NOW["arena"] = ((x, z), np.array([x, -z, g(x, z)]) - A)
            M[:, :3, 3] += NOW["arena"][1]
            if t["look"] == "crowd":
                if people_:
                    import watchers
                    watchers.build(M, NOW["n"], NOW["fps"])
                continue
            s = E.shape(t["shape"]); o = E.mesh(f"arena{i}", s["position"], s["index"].reshape(-1, 3), s.get("uv"), s.get("color"), smooth=False)
            if s.get("color") is None:
                a = o.data.attributes.new("shade", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.ones(len(s["position"]) * 4, np.float32))
            o.data.materials.append(E.material(t["look"])[1]); o.matrix_world = Matrix(M[0])


def lampgreen(x=0, z=60, y=30, power=60000):
    """Doom is never drawn: only his green light."""
    lamp(x, y, z, power, "#46ff9a", 5.0)


def blocks(spots, light="#cdb083", dark="#7f6444"):
    """Cut building stones lying about. spots: x, z, turn, size."""
    q = ruins.Parts(); m = stone("block", light, dark, (400, 400), 0.0, 1.2, 0.95, 0.05, 0.2)
    for i, (x, z, a, s) in enumerate(spots):
        p = ruins.Parts(); ruins.box(p, (-s, 0, -s * 0.7), (s, s * 1.1, s * 0.7), (0, 0.5, 0)); solid(f"block{i}", p, m).matrix_world = Matrix(at(x, z, a, up=-0.1))


def barrier(z=30, high=10, x0=-60, x1=60):
    """A wall across the avenue: concrete slabs, steel posts, warning lights."""
    q, p = ruins.Parts(), ruins.Parts()
    for i, x in enumerate(np.arange(x0, x1, 3.0)):
        y = g(x + 1.5, z); ruins.box(q, (x + 0.05, y - 1, z - 0.4), (x + 2.95, y + high + 0.25 * (i % 2), z + 0.4), (0, 0.5, 0)); ruins.box(p, (x - 0.18, y - 1, z + 0.3), (x + 0.18, y + high + 1.4, z + 0.75), (0, 0.5, 0))
        if i % 4 == 2 and abs(x) < 30:
            lamp(x, y + high + 1.8, z + 0.6, 260, "#ff4030", 0.1); bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, segments=12, ring_count=8, location=(x, -z - 0.5, y + high + 1.5)); bpy.context.object.data.materials.append(light("warn", "#ff3020", 18.0))
    solid("barrier", q, D.concrete("slabs", 0.9)); solid("posts", p, plain("steel", "#4b4642", 0.55, 0.8))


def cave(r=34, high=26, n=420, size=(9, 17)):
    """Rock overhead and all round: the space under the streets."""
    R, rng = E.rocks(), np.random.default_rng(12); M = [[] for _ in range(4)]
    for i in range(n):
        a, t = rng.uniform(0, 6.283), rng.uniform(0, 1); s = rng.uniform(*size)
        h = math.sin(t * 1.57) * high; w = (0.35 + 0.65 * math.cos(t * 1.45)) * r + s * 0.4
        x, z = math.cos(a) * w, math.sin(a) * w * 1.6 + 12
        if np.linalg.norm(NOW["eye"][:, [0, 2]] - [x, z], axis=1).min() < s * 0.8 + 2 and h < s + 4:
            continue
        M[i % 4].append(np.array(Matrix.Translation((x, -z, g(0, 12) + h + (s * 0.45 if t > 0.5 else 0))) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "X") @ Matrix.Scale(s / R[i % 4][1], 4)))
    for j in range(4):
        E.many(f"many cave{j}", R[j][0], M[j])
    for o, _ in R:
        o.hide_render = True
    bpy.ops.mesh.primitive_uv_sphere_add(radius=max(r, high) * 2.6, segments=32, ring_count=16, location=(0, -12, g(0, 12)))  # no daylight between the rocks
    bpy.context.object.data.materials.append(plain("deep rock", "#141312", 0.95))


def rooftop(y=60, r=9):
    q = ruins.Parts(); ruins.box(q, (-r, y - 40, -r * 0.6), (r, y, r), (0, 0.5, 0))
    for a, b in (((-r, y, -r * 0.6), (r, y + 0.55, -r * 0.6 + 0.4)), ((-r, y, -r * 0.6), (-r + 0.4, y + 0.55, r)), ((r - 0.4, y, -r * 0.6), (r, y + 0.55, r))):
        ruins.box(q, a, b, (0, 0.5, 0))
    solid("rooftop", q, D.concrete("roof", 0.9))


def cast2(who, y):
    """Like cast, on a floor at height y instead of the ground."""
    keep, W.GROUND = W.GROUND, lambda x, z: y
    try:
        cast(who)
    finally:
        W.GROUND = keep


def robes(n=26, x0=6.9, x1=9.6, z0=0, z1=80, seed=3):
    """People on the pavements."""
    rng = np.random.default_rng(seed)
    robed(spots=[(s * rng.uniform(x0, x1), rng.uniform(z0, z1), rng.choice([0.0, 3.14]) + rng.normal(0, 0.2)) for s in rng.choice([-1, 1], n)])


def hammer(x=0, z=-3.0, turn=0.5, y=0.0):
    """A plain war hammer that stands on its head on a low block of stone. Our own: a rough cut block of iron and a bound wooden handle, no signs or patterns."""
    iron = plain("hammer iron", "#5d5a55", 0.42, 1.0, 1.2, 9.0, 0.7); wood = plain("hammer grip", "#3a2415", 0.75, 0.0, 1.0, 30.0, 0.8); rock = plain("hammer block", "#6d6355", 0.92, 0.0, 1.6, 2.2, 0.7)
    base = g(x, z) + y; R = Matrix.Rotation(turn, 4, "Z")

    def box(size, up, mat, soft, tilt=0.0):
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
        o.data.transform(Matrix.Diagonal((*size, 1)))
        b = o.modifiers.new("edge", "BEVEL"); b.width, b.segments = soft, 3
        q = o.modifiers.new("fine", "SUBSURF"); q.subdivision_type = "SIMPLE"; q.levels = q.render_levels = 5
        t = bpy.data.textures.new("chips", "CLOUDS"); t.noise_scale = 0.09 if soft < 0.03 else 0.3; d = o.modifiers.new("chips", "DISPLACE"); d.texture, d.strength, d.mid_level = t, 0.012 if soft < 0.03 else 0.05, 0.5
        o.matrix_world = Matrix.Translation((x, -z, base + up)) @ R @ Matrix.Rotation(tilt, 4, "X"); o.data.materials.append(mat)
        for f in o.data.polygons: f.use_smooth = True
        return o
    box((1.5, 1.1, 0.62), 0.30, rock, 0.05)
    box((0.52, 0.30, 0.29), 0.755, iron, 0.022)
    top = 0.90
    for i, (r, l) in enumerate(((0.030, 0.62), (0.036, 0.46), (0.044, 0.035))):  # wood, the leather round it, the cap at its end
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=l, vertices=40); o = bpy.context.object
        o.matrix_world = Matrix.Translation((x, -z, base + top + (0.31, 0.34, 0.63)[i])); o.data.materials.append((wood, wood, iron)[i])
        for f in o.data.polygons: f.use_smooth = True
    ring_ = [(0.0375 * math.cos(a), 0.0375 * math.sin(a), 0.11 + a / 6.283 * 0.030) for a in np.linspace(0, 6.283 * 15, 700)]
    o = people.curves("binding", np.array([ring_]), np.full(1, 0.008), np.ones((1, 3)), taper=1.0); o.data.materials.append(wood); o.location = (x, -z, base + top)


def airfield(hangars=(), tower=None, lamps=None, sock=None, colour="#5f665c"):
    """The bare needs of an air base, our own: round-backed sheds of ribbed metal, a watch tower, lamps along the runway, a wind sock.
    hangars: x, z, turn, size. tower, sock: x, z. lamps: x on both sides, first z, last z, step. No aircraft: how they look is not in the data."""
    metal, inside, frame = plain("hangar", colour, 0.55, 0.55, 1.1, 1.6, 0.6), plain("hangar inside", "#17181a", 0.9), plain("hangar frame", "#2e322f", 0.6, 0.4)
    shell, dark, bars, lit = (ruins.Parts() for _ in range(4))
    a = np.linspace(0, np.pi, 25)
    for x, z, turn, k in hangars:
        M = Matrix(at(x, z, turn, k)); w, d, h = 13.0, 34.0, 10.5
        put = lambda P: (lambda V: np.stack([V[:, 0], V[:, 2], -V[:, 1]], -1))(np.stack([P[:, 0], -P[:, 2], P[:, 1], np.ones(len(P))], -1) @ np.array(M).T)
        rib = np.arange(0, d + 0.01, 0.55)  # every second ring stands a little out: ribbed sheets
        for r_, part, turned in ((0.0, shell, False), (-0.35, dark, True)):
            P = np.array([[(w + r_ + (0.07 if i % 2 else 0)) * np.cos(t), (h + r_ + (0.07 if i % 2 else 0)) * np.sin(t) - 0.3, -v] for i, v in enumerate(rib) for t in a])
            n = len(a); F = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(len(rib) - 1) for j in range(n - 1)]
            part.add(put(P), [f[::-1] for f in F] if turned else F, (0, 0.5, 0))
        for v in (-0.4, -d):  # the face over the doors, and the closed back
            low = 6.6 if v == -0.4 else -0.3
            P, F = [], []
            for i in range(len(a) - 1):
                p, q = [(w * np.cos(t), max(h * np.sin(t) - 0.3, low)) for t in a[i : i + 2]]
                b = len(P); P += [[p[0], low, v], [q[0], low, v], [q[0], q[1], v], [p[0], p[1], v]]; F.append([b, b + 1, b + 2, b + 3])
            shell.add(put(np.array(P)), F, (0, 0.5, 0))
        for x0, x1 in ((-12.6, -7.4), (7.4, 12.6)):  # doors, slid open
            q = ruins.Parts(); ruins.box(q, (x0, -0.3, -0.25), (x1, 6.7, -0.05), (0, 0.5, 0)); V, F, _ = q.done(); shell.add(put(V), F, (0, 0.6, 0))
        for x0, y0, x1, y1 in ((-12.7, 6.5, 12.7, 6.9), (-7.5, -0.3, -7.2, 6.6), (7.2, -0.3, 7.5, 6.6)):
            q = ruins.Parts(); ruins.box(q, (x0, y0, -0.5), (x1, y1, 0.12), (0, 0.5, 0)); V, F, _ = q.done(); bars.add(put(V), F, (0, 0.5, 0))
        spot = np.array(M) @ np.array([0, 9.0 , 7.5, 1]); lamp(spot[0], -spot[1], spot[2], 500, "#ffcf96", 0.5)
    y = lambda x, z: g(x, z)
    if tower:
        x, z = tower; b = y(x, z)
        ruins.box(shell, (x - 2.2, b - 1, z - 2.2), (x + 2.2, b + 10, z + 2.2), (0, 0.5, 0)); ruins.box(bars, (x - 4, b + 10, z - 4), (x + 4, b + 10.4, z + 4), (0, 0.5, 0))
        ruins.box(lit, (x - 2.9, b + 10.5, z - 2.9), (x + 2.9, b + 13, z + 2.9), (0, 0.5, 0)); ruins.box(bars, (x - 3.6, b + 13, z - 3.6), (x + 3.6, b + 13.5, z + 3.6), (0, 0.5, 0))
        for u in (-2.95, -1, 1, 2.95):
            for s in (-2.95, 2.95):
                ruins.box(bars, (x + u - 0.08, b + 10.4, z + s - 0.08), (x + u + 0.08, b + 13, z + s + 0.08), (0, 0.5, 0)); ruins.box(bars, (x + s - 0.08, b + 10.4, z + u - 0.08), (x + s + 0.08, b + 13, z + u + 0.08), (0, 0.5, 0))
        ring(bars, x, z, b + 13.5, b + 19, 0.07, 0.03, 8)
    if lamps:
        w, z0, z1, step = lamps; bulbs = ruins.Parts()
        for z in np.arange(z0, z1, step):
            for x in (-w, w):
                ring(bars, x, z, y(x, z) - 0.2, y(x, z) + 0.45, 0.07, 0.07, 8); ring(bulbs, x, z, y(x, z) + 0.45, y(x, z) + 0.66, 0.11, 0.08, 10)
        solid("runway lamps", bulbs, light("runway lamp", "#ffd68a", 14.0))
    if sock:
        x, z = sock; b = y(x, z); ring(bars, x, z, b - 0.5, b + 7, 0.09, 0.06, 10); cloth = ruins.Parts(); c = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        rows_ = [(0.0, 0.42, 0.0), (0.9, 0.38, -0.08), (1.8, 0.32, -0.30), (2.7, 0.25, -0.62), (3.4, 0.19, -0.98)]
        P = np.array([[x + 0.1 + u, b + 6.6 + r * np.sin(t) + s, z + r * np.cos(t)] for u, r, s in rows_ for t in c]); n = len(c)
        cloth.add(P, [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(rows_) - 1) for j in range(n)], (0, 0.5, 0)); solid("wind sock", cloth, plain("wind sock", "#c4571f", 0.9, vary=0.3), True)
    solid("hangars", shell, metal); solid("hangar inside", dark, inside); solid("hangar frames", bars, frame)
    if lit.n:
        solid("tower glass", lit, pane("#ffe2ae", 1.6))


def shark(x=0, z=-40, tox=6, toz=-14, high=3.2):
    """What shows of a giant shark: its fin and a strip of back, coming through the waves. From and to where, over the whole shot. The sea is at 0."""
    skin = plain("shark", "#2b3236", 0.28, 0.0, 0.35, 1.2, 0.5)
    t = np.linspace(0, 1, 26); lead, trail = -0.55 * high * (1 - t) ** 1.25 + 0.42 * high * t**1.8, 0.62 * high * (1 - t) ** 0.7 + 0.50 * high * t**2.2 + 0.10 * high * np.sin(np.pi * t) * -1.4
    a = np.linspace(0, 2 * np.pi, 28, endpoint=False); P = []
    for l, r, h in zip(lead, np.maximum(trail, lead + 0.05), t):
        c, w = (l + r) / 2, (r - l) / 2
        P += [((0.13 * high * (1 - h) ** 0.7 + 0.015) * np.sin(q) * (0.55 - 0.45 * np.cos(q)), c + w * -np.cos(q), h * high) for q in a]
    fin = E.mesh("fin", np.array(P), D.grid(len(t), len(a), True), smooth=True)
    u = np.linspace(0, 1, 30); back = np.array([(1.15 * high * 0.5 * np.sin(np.pi * v) ** 0.6 * np.cos(q), (v - 0.42) * 4.6 * high, 0.36 * high * np.sin(np.pi * v) ** 0.8 * np.sin(q) - 0.10 * high) for v in u for q in a])
    hump = E.mesh("back", back, D.grid(len(u), len(a), True), smooth=True)
    turn = math.atan2(tox - x, -(toz - z))  # it swims with its nose toward -y
    for o in (fin, hump):
        o.data.materials.append(skin)
        for f in range(0, NOW["n"] + 6, 6):
            k = f / NOW["n"]; s = f / NOW["fps"]
            o.location = (x + (tox - x) * k + 0.35 * math.sin(s * 1.5), -(z + (toz - z) * k), 0.12 * math.sin(s * 1.1) - 0.1); o.rotation_euler = (0.04 * math.sin(s * 1.1), 0.05 * math.sin(s * 1.5), math.pi - turn + 0.09 * math.sin(s * 1.5 + 1.2))
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
