"""Film set for the story: builds in Blender what the app shows live, but lit and shaded for a camera, not for a phone.

Everything moves exactly as it does in the app: scripts/film/takes.mjs writes down the camera and every bone, frame by frame.
In the files x is east, y is up, z is south. Blender has z up, so points become (x, -z, y).
"""
import json
import math
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "blender"))
import bpy
import bwlib as B
import numpy as np
from mathutils import Matrix, Vector

ROOT, RAW = B.ROOT, HERE / "raw"
PEOPLE, CREATURES = ROOT / "scripts/bake/raw/people", ROOT / "scripts/bake/raw/cast"
C = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
CI = np.linalg.inv(C)
P = lambda x, y, z: Vector((x, -z, y))


# ---------------------------------------------------------------- nodes, written short

class Net:
    """A material or world as a few lines of arithmetic."""

    def __init__(self, tree, clear=True):
        self.t = tree
        if clear:
            tree.nodes.clear()

    def n(self, kind, _in=(), **kw):
        q = self.t.nodes.new("ShaderNode" + kind)
        for k, v in kw.items():
            setattr(q, k, v)
        for i, v in (_in.items() if isinstance(_in, dict) else enumerate(_in)):
            if v is not None:
                self.put(q.inputs[i], v)
        return q

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node):
            self.t.links.new(v.outputs[0], sock)
        else:
            try:
                sock.default_value = v
            except (TypeError, ValueError):
                sock.default_value = (*v, 1) if hasattr(v, "__len__") else (v, v, v)

    def m(self, op, *a, clamp=False):
        q = self.n("Math", a, operation=op)
        q.use_clamp = clamp
        return q.outputs[0]

    def v(self, op, *a):
        q = self.n("VectorMath", a, operation=op)
        return q.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else q.outputs[0]

    def times(self, a, k):
        """A vector or colour, k times as strong."""
        q = self.n("VectorMath", [a], operation="SCALE")
        self.put(next(i for i in q.inputs if i.name == "Scale"), k)
        return q.outputs[0]

    def mix(self, f, a, b, how="MIX"):
        q = self.n("Mix", data_type="RGBA", blend_type=how)
        self.put(q.inputs["Factor"], f)
        self.put([i for i in q.inputs if i.name == "A" and i.type == "RGBA"][0], a)
        self.put([i for i in q.inputs if i.name == "B" and i.type == "RGBA"][0], b)
        return [o for o in q.outputs if o.type == "RGBA"][0]

    def step(self, a, b, x):
        q = self.n("MapRange", {"Value": x, "From Min": a, "From Max": b}, interpolation_type="SMOOTHSTEP")
        return q.outputs[0]

    def noise(self, at, scale, detail=6.0, rough=0.55, kind="FBM"):
        q = self.n("TexNoise", {"Vector": at, "Scale": scale, "Detail": detail, "Roughness": rough}, noise_type=kind)
        return q.outputs[0]

    def img(self, path, uv=None, data=False, ext="REPEAT", interp="Linear"):
        im = bpy.data.images.load(str(path), check_existing=True)
        im.colorspace_settings.name = "Non-Color" if data else "sRGB"
        return self.n("TexImage", {"Vector": uv} if uv is not None else {}, image=im, extension=ext, interpolation=interp)

    def ramp(self, x, stops):
        r = B.ramp(self.t, [(p, B.srgb(c) if isinstance(c, str) else c) for p, c in stops])
        self.put(r.inputs[0], x)
        return r.outputs[0]


# ---------------------------------------------------------------- the air between us and things

AIR = {"haze": 0.00052, "height": 95.0, "sun": None, "sky": None, "dust": 0.0, "winds": [], "sand": (0.62, 0.40, 0.235), "warm": (1.5, 0.98, 0.62)}


def finish(net, surface, displacement=None, solid=None):
    """Every surface ends here: distance fades it into the colour of the sky behind it, thicker near the ground."""
    g = bpy.data.node_groups.get("air") or air_group()
    q = net.t.nodes.new("ShaderNodeGroup")
    q.node_tree = g
    net.put(q.inputs[0], surface)
    out = net.t.nodes.new("ShaderNodeOutputMaterial")
    last = q.outputs[0]
    if solid is not None:  # cut-outs: nothing at all where the picture is empty, not even haze
        last = net.n("MixShader", [solid, net.n("BsdfTransparent"), last]).outputs[0]
    net.t.links.new(last, out.inputs["Surface"])
    if displacement is not None:
        net.put(out.inputs["Displacement"], displacement)


def air_group():
    g = bpy.data.node_groups.new("air", "ShaderNodeTree")
    g.interface.new_socket("in", in_out="INPUT", socket_type="NodeSocketShader")
    g.interface.new_socket("out", in_out="OUTPUT", socket_type="NodeSocketShader")
    n = Net(g)
    i, o = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")
    geo, cam, lp = n.n("NewGeometry"), n.n("CameraData"), n.n("LightPath")
    dist = cam.outputs["View Distance"]
    ray = n.times(geo.outputs["Incoming"], -1.0)
    sep = n.n("SeparateXYZ", [ray])
    h = AIR["height"]
    up = n.m("MULTIPLY", sep.outputs[2], dist)
    z1 = n.m("MAXIMUM", n.n("SeparateXYZ", [geo.outputs["Position"]]).outputs[2], 0.0)
    z0 = n.m("MAXIMUM", n.m("SUBTRACT", z1, up), 0.0)
    e0, e1 = n.m("EXPONENT", n.m("DIVIDE", z0, -h)), n.m("EXPONENT", n.m("DIVIDE", z1, -h))
    flat = n.m("LESS_THAN", n.m("ABSOLUTE", up), 0.5)
    t = n.m("DIVIDE", n.m("MULTIPLY", n.m("SUBTRACT", e0, e1), h), n.m("ADD", up, 1e-4))
    t = n.m("ADD", n.m("MULTIPLY", t, n.m("SUBTRACT", 1.0, flat)), n.m("MULTIPLY", e0, flat))
    d = n.m("MULTIPLY", n.m("MULTIPLY", dist, t), AIR["haze"])
    if AIR["dust"]:  # a storm: past this many metres almost nothing is left to see, thicker and thinner as the gusts pass
        wind = n.n("Value")
        AIR["winds"].append(wind)
        w = n.v("ADD", n.v("MULTIPLY", geo.outputs["Position"], (0.03, 0.03, 0.05)), n.n("CombineXYZ", [wind, 0.0, 0.0]))
        d = n.m("ADD", d, n.m("MULTIPLY", n.m("MULTIPLY", dist, AIR["dust"]), n.m("ADD", 0.55, n.m("MULTIPLY", n.noise(w, 1.0, 3.0), 0.9))))
    f = n.m("SUBTRACT", 1.0, n.m("EXPONENT", n.m("MULTIPLY", d, -1.0)))
    low = n.n("CombineXYZ", [sep.outputs[0], sep.outputs[1], n.m("MINIMUM", n.m("ADD", n.m("MAXIMUM", sep.outputs[2], 0.015), 0.02), AIR.get("roof", 2.0))])  # roof: fog keeps the colour of the horizon even when we look up
    sky = n.n("TexEnvironment", {"Vector": low}, image=AIR["sky"])
    gl = AIR.get("glow", 1.0)
    col = n.v("MULTIPLY", sky.outputs[0], tuple(np.array((1.10, 0.88, 0.66)) * gl * np.array(AIR.get("tint", (1, 1, 1)))))
    glow = n.m("MULTIPLY", n.m("POWER", n.m("MAXIMUM", n.v("DOT_PRODUCT", ray, tuple(AIR["sun"])), 0.0), 6.0), 0.45)
    shine = n.mix(glow, col, AIR["warm"])
    if AIR["dust"]:
        shine = n.mix(0.88, shine, n.mix(glow, AIR["sand"], tuple(np.array(AIR["sand"]) * 1.9)))
    em = n.n("Emission", [shine])
    mx = n.n("MixShader", [n.m("MULTIPLY", f, lp.outputs["Is Camera Ray"]), i.outputs[0], em])
    n.put(o.inputs[0], mx)
    return g




# ---------------------------------------------------------------- shapes and pictures

def grid_mesh(name, X, Y, Z):
    """A sheet of squares from three tables, in the app's axes."""
    ny, nx = X.shape
    co = np.stack([X, -Z, Y], -1).reshape(-1, 3).astype(np.float32)
    i = np.arange(ny * nx).reshape(ny, nx)
    f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    a, b, c = co[f[0, 0]], co[f[0, 1]], co[f[0, 2]]
    if np.cross(b - a, c - a)[2] < 0:
        f = f[:, ::-1]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
    me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel().astype(np.int32))
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def picture(path):
    """A picture as numbers, first row on top."""
    im = bpy.data.images.load(str(path), check_existing=True)
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3]
