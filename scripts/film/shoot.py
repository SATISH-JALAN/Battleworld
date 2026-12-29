"""Shoots one picture of the story as film.

blender -b --factory-startup -P scripts/film/shoot.py -- mines_captive [frames=60 | 0-177] [px=1280] [samples=48] [out=folder] [step=1]

Needs scripts/film/takes.mjs (camera and bones), ground.py and sky.py first.
"""
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Matrix, Vector

import people
import stage as S
from stage import B, C, CI, RAW

shot, *more = B.script_args()
opt = dict(x.split("=", 1) for x in more)
T0 = time.time()
take = json.loads((RAW / shot / "take.json").read_text())
data = np.fromfile(RAW / shot / "take.f32", np.float32).reshape(take["frames"], -1).astype(float)
import fall
landed = fall.play(shot, take, data)
sun = np.array(json.loads((RAW / "land.json").read_text())["sun"])
sun_b = Vector((sun[0], -sun[2], sun[1])).normalized()
B.reset()
sc = bpy.context.scene
B.use_gpu(int(opt.get("samples", 48)))

# ---------------------------------------------------------------- light and air
mood = take.get("mood") or {}
looks = json.loads((Path(__file__).parent / "look.json").read_text())
opt = {**looks["all"], **take.get("look", {}), **looks.get(shot.removesuffix("_tall"), {}), **opt}
indoors = any(p[0] in ("paving", "inside", "cave", "hall", "bright", "skyroom", "lab") for p in take.get("parts") or [])
sky, soft = (bpy.data.images.load(str(RAW / f)) for f in ("sky_small.hdr" if indoors and (RAW / "sky_small.hdr").exists() else "sky.hdr", "sky_soft.hdr"))  # the full sky takes 128 MB twice: rooms do without
for i in (sky, soft):
    i.colorspace_settings.name = "Linear Rec.709"
S.AIR.update(tint=tuple(np.array(take["gel"]) / np.mean(take["gel"])) if take.get("gel") else (1, 1, 1), sky=soft, sun=sun_b, haze=0.0009 * float(opt["haze"]), roof=float(opt.get("roof", 2.0)), height=float(opt.get("fog", 95.0)), glow=float(opt["glow"]))
if mood.get("haze"):
    S.AIR["dust"] = float(opt.get("storm", 1.0)) / mood["haze"]
if opt.get("beast"):
    S.AIR["beast"] = tuple(opt["beast"])
gel = np.array(take["gel"]) if take.get("gel") else np.ones(3)
w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True
n = S.Net(w.node_tree)
env = n.n("TexEnvironment", image=sky)
w.cycles.sampling_method, w.cycles.sample_map_resolution = "MANUAL", 1024  # by itself it takes the size of the sky picture and half a gigabyte
fill = float(opt["fill"]) * mood.get("sky", 1.0) ** 0.8
lp = n.n("LightPath")
up = n.n("SeparateXYZ", [n.n("NewGeometry").outputs["Position"]]).outputs[2]
tint = tuple(gel / gel.mean())
tone = n.v("MULTIPLY", env.outputs[0], n.mix(n.step(0.0, 0.42, up), (1.12, 0.90, 0.66), (0.98, 0.98, 0.96)))
tone = n.v("MULTIPLY", tone, tint)
if S.AIR["dust"]:  # the storm hides the sky too, least of all straight up
    tone = n.mix(n.step(0.95, 0.10, up), n.times(tone, 0.55), tuple(np.array(S.AIR["sand"]) * 1.28))
if opt.get("veil"):  # fog all the way up: the sky takes the colour the far land fades into
    d_ = n.n("SeparateXYZ", [n.n("NewGeometry").outputs["Position"]])
    low = n.n("CombineXYZ", [d_.outputs[0], d_.outputs[1], n.m("MINIMUM", n.m("ADD", n.m("MAXIMUM", d_.outputs[2], 0.015), 0.02), S.AIR["roof"])])
    far_ = n.v("MULTIPLY", n.n("TexEnvironment", {"Vector": low}, image=soft).outputs[0], tuple(np.array((1.10, 0.88, 0.66)) * S.AIR["glow"] * np.array(S.AIR["tint"])))
    tone = n.mix(n.m("MULTIPLY", n.step(1.0, 0.0, up), float(opt["veil"])), tone, far_)
seen = n.n("Background", [tone, float(opt.get("seen", 1.0))])  # how bright the sky looks: at night much darker than the light it gives
lit = n.n("Background", [tone, fill])
n.put(n.t.nodes.new("ShaderNodeOutputWorld").inputs[0], n.n("MixShader", [lp.outputs["Is Camera Ray"], lit, seen]))
li = bpy.data.lights.new("sun", "SUN")
li.energy = float(opt["sun"]) * mood.get("strength", 1.0)
li.angle = math.radians(0.9)
c = mood.get("sun")
li.color = tuple(people.lin(np.array([int(c[i : i + 2], 16) / 255 for i in (1, 3, 5)]))) if c else (1.0, 0.76, 0.52)
li.color = tuple(np.array(li.color) * tint)
so = bpy.data.objects.new("sun", li); bpy.context.collection.objects.link(so)
so.rotation_euler = sun_b.to_track_quat("Z", "Y").to_euler()

# ---------------------------------------------------------------- camera
M = data[:, :16].reshape(-1, 4, 4).transpose(0, 2, 1)
cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); bpy.context.collection.objects.link(co); sc.camera = co
co.rotation_mode = "QUATERNION"
W = np.array([C @ m for m in M])
l, q, z = people.parts(W)
people.keys(co, "location", l); people.keys(co, "rotation_quaternion", q)
cam.sensor_fit, cam.sensor_height = "VERTICAL", 24.0
fov = data[:, 16]
cam.clip_start, cam.clip_end = 0.05, 3000


def camkeys(path, v):
    a = cam.animation_data or cam.animation_data_create()
    if not a.action:
        a.action = bpy.data.actions.new("cam"); a.action_slot = a.action.slots.new(id_type="CAMERA", name="cam"); a.action.layers.new("a").strips.new(type="KEYFRAME")
    bag = a.action.layers[0].strips[0].channelbag(a.action_slot, ensure=True)
    f = bag.fcurves.new(path); f.keyframe_points.add(len(v)); f.keyframe_points.foreach_set("co", np.column_stack([np.arange(len(v)), v]).ravel()); f.update()


camkeys("lens", 12 / np.tan(np.radians(fov) / 2))

# ---------------------------------------------------------------- people
at, heads, got = take["camera"], [], {}
made, furs = {}, []
k = at
for who in take["who"]:
    v = data[:, k]
    people.FORM["on"] |= bool(((v > 0.01) & (v < 0.99)).any())
    k += 1 + len(who["bones"]) * 16 + (16 if who["prop"] else 0)
c = take.get("formed")
people.FORM["colour"] = tuple(people.lin(np.array([int((c or "#4dffa0")[i : i + 2], 16) / 255 for i in (1, 3, 5)])))
for who in take["who"]:
    nb = len(who["bones"])
    show = data[:, at]
    J = data[:, at + 1 : at + 1 + nb * 16].reshape(-1, nb, 4, 4).transpose(0, 1, 3, 2)
    at += 1 + nb * 16
    prop = None
    if who["prop"]:
        prop = data[:, at : at + 16].reshape(-1, 4, 4).transpose(0, 2, 1)
        at += 16
    k = who["model"]
    if (S.PEOPLE / k / f"{k}.glb").exists():
        if k not in got:
            got[k] = src = people.load(k)
            src["skin"].data.materials.clear(); src["skin"].data.materials.append(people.skin_material(k))
            src["kit"].data.materials.clear(); src["kit"].data.materials.append(people.kit_material(k))
            hm = people.hair_material(wet=0.2 if k == "gladiator" else 0.1)
            for h in src["hair"]:
                h.data.materials.append(hm)
            src["tints"] = {}
        src = got[k]
        if who["tint"] and who["tint"] not in src["tints"]:
            src["tints"][who["tint"]] = people.skin_material(k, who["tint"])
        made[len(heads)] = people.act(src, who, J, show, who["tint"], src["tints"])
        heads.append((who, J[:, who["bones"].index("head"), :3, 3], show))
    elif (S.CREATURES / k / f"{k}.glb").exists():
        import creatures
        if k not in got:
            got[k] = creatures.load(k)
        made[len(heads)] = people.act(got[k], who, J, show)
        if k == "bull":
            furs.append(creatures.coat(got[k], who, J))
        heads.append((who, J[:, who["bones"].index("head"), :3, 3], show))
    else:
        B.log("nobody plays", k)
    if prop is not None:
        import things
        o = things.spear(who["size"]) if who["prop"] == "spear" else things.load(who["size"], 1 + len(heads))
        o.rotation_mode = "QUATERNION"
        for path, v in zip(("location", "rotation_quaternion", "scale"), people.parts(np.array([C @ m @ CI for m in prop]))):
            people.keys(o, path, v)
for src in got.values():
    for o in [src["rig"], src["skin"], src["kit"], *src["hair"]]:
        if o:
            o.hide_render = True

# sharpest on whoever the camera looks at
look = data[:, 17:18][:, 0]
fwd = -M[:, :3, 2]
eye = M[:, :3, 3]
sharp = look.copy()
if heads:
    Z_, score = [], []
    for who, h, show in heads:
        d = h - eye
        z_ = (d * fwd).sum(1)
        off = np.linalg.norm(d - z_[:, None] * fwd, axis=1) / np.maximum(z_, 0.1)
        Z_.append(z_)
        score.append(off + 5 * ((show < 0.5) | (z_ < 0.3)) - (0.12 if who["model"] == "gladiator" else 0))
    pad = lambda a, k: np.convolve(np.pad(a, len(k) // 2, mode="edge"), k / k.sum(), "valid")
    Z_, score = np.array(Z_), np.array([pad(x, np.ones(25)) for x in score])
    now, who_ = int(score[:, 0].argmin()), []
    for f_ in range(score.shape[1]):  # stay with one person until another is clearly nearer the middle of the picture
        if score[:, f_].min() < score[now, f_] - 0.10:
            now = int(score[:, f_].argmin())
        who_.append(now if score[now, f_] < 0.5 else -1)
    want = np.array([Z_[w, f_] - 0.06 if w >= 0 else look[f_] for f_, w in enumerate(who_)])
    sharp = np.maximum(np.exp(pad(np.log(np.maximum(want, 0.3)), np.hanning(19))), 0.3)
    B.log("sharp on", [heads[w][0]["model"] if w >= 0 else "the view" for w in dict.fromkeys(who_)])
cam.dof.use_dof = True
cam.dof.aperture_fstop = float(opt.get("f", 2.4))
cam.dof.aperture_blades = 9
camkeys("dof.focus_distance", sharp)

for q in opt.get("key") or []:  # a lamp of its own, placed from whoever stands first: metres right, up and toward the camera
    if "cam" in q:  # a white board carried beside the camera, the way a film crew lights a face against the sun
        a = bpy.data.lights.new("board", "AREA"); a.shape, a.size, a.energy = "DISK", q.get("size", 4), q["power"]
        a.color = tuple(people.lin(np.array([int(q["colour"][i : i + 2], 16) / 255 for i in (1, 3, 5)])))
        ao = bpy.data.objects.new("board", a); bpy.context.collection.objects.link(ao)
        ao.parent = co; ao.location = (q["cam"][0], q["cam"][1], 1.5); ao.rotation_euler = (np.radians(-3), np.radians(np.degrees(np.arctan2(q["cam"][0], 9))), 0)
        ao.visible_camera = False
        continue
    who, h, _ = heads[q.get("who", 0)]
    f0 = int(take["frames"] * 0.5)
    right, back = M[f0, :3, 0], M[f0, :3, 2]
    p0 = h[f0] + right * q["at"][0] + np.array([0, q["at"][1], 0]) + np.array([back[0], 0, back[2]]) * q["at"][2]
    a = bpy.data.lights.new("key", "AREA"); a.shape, a.size, a.energy = "DISK", q.get("size", 1.5), q["power"]
    a.color = tuple(people.lin(np.array([int(q["colour"][i : i + 2], 16) / 255 for i in (1, 3, 5)])))
    ao = bpy.data.objects.new("key", a); bpy.context.collection.objects.link(ao)
    ao.location = (p0[0], -p0[2], p0[1])
    to = h[f0] - p0 - [0, 0.25, 0]
    ao.rotation_euler = Vector((to[0], -to[2], to[1])).to_track_quat("-Z", "Y").to_euler()
    ao.visible_camera = False

# ---------------------------------------------------------------- set
import extras
import setting
setting.build(shot, take, opt)
fall.dust(landed, take, data)
if take.get("world"):
    import importlib
    importlib.import_module(f"worlds.{take['world']}").build(shot, take, opt, data)

if take.get("world") == "kit":  # the main story's people are made by the set itself (worlds/saga.py): the light meter must know where they stand
    heads += sys.modules["worlds.kit"].NOW.get("heads", [])

if opt.get("stats"):  # what is heavy: triangles and hair points as they reach the renderer, copies counted once, and the pictures
    dg = bpy.context.evaluated_depsgraph_get(); seen_, rows, many = set(), [], {}
    for i_ in dg.object_instances:
        o_ = i_.object; many[o_.original.name] = many.get(o_.original.name, 0) + 1
        if o_.original.name in seen_ or o_.type not in ("MESH", "CURVES"):
            continue
        seen_.add(o_.original.name); d_ = o_.data; rows.append((len(d_.points) if o_.type == "CURVES" else sum(len(p_.vertices) - 2 for p_ in d_.polygons), o_.type, o_.original.name, [(m_.type, getattr(m_, "render_levels", "")) for m_ in o_.modifiers], o_.original.hide_render))
    for r_ in sorted(rows, key=lambda r_: -r_[0])[:28]:
        print("  s ", *r_, "x", many[r_[2]])
    for im_ in sorted(bpy.data.images, key=lambda im_: -im_.size[0] * im_.size[1])[:40]:
        print("  s ", im_.name, tuple(im_.size), im_.is_float, im_.users)
    raise SystemExit

for m in bpy.data.materials:  # haze glows, but it is not a lamp: without this every triangle on the island counts as one
    m.cycles.emission_sampling = "NONE"
# people far from the lens need no extra smoothing
for i, (who, h, show) in enumerate(heads):
    if i in made and np.linalg.norm(h - eye, axis=1).min() > 6.5:
        for o in made[i]:
            for q in o.modifiers:
                if q.type == "SUBSURF":
                    o.modifiers.remove(q)

# ---------------------------------------------------------------- film
px = int(opt.get("px", 1280))
r = sc.render
r.resolution_x, r.resolution_y = px, int(round(px / take["aspect"] / 2) * 2)
r.fps = take["fps"]
r.use_persistent_data = True
r.use_motion_blur = opt.get("blur", "1") == "1"
r.motion_blur_shutter = 0.5
cy = sc.cycles
cy.samples = int(opt.get("samples", 48))
cy.use_adaptive_sampling, cy.adaptive_threshold = True, 0.04
cy.use_denoising, cy.denoiser = True, "OPTIX"
cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.transparent_max_bounces = 6, 2, 2, 4, int(opt.get("veils", 128))
cy.min_transparent_bounces = cy.transparent_max_bounces  # without this, thin dust is cut off by chance and leaves dark specks
cy.sample_clamp_indirect, cy.sample_clamp_direct = 4.0, 0
cy.caustics_reflective = cy.caustics_refractive = False
cy.use_light_tree = False
sc.cycles_curves.shape = "RIBBONS"
r.film_transparent = False
cy.seed = 0
if opt.get("tex"):  # no picture finer than this: a film 1280 points wide does not need 4K cloth
    r.use_simplify, cy.texture_limit_render, r.simplify_subdivision_render = True, str(opt["tex"]), 6
vs = sc.view_settings
vs.view_transform, vs.look = "AgX", "AgX - Medium High Contrast"
im = r.image_settings
im.file_format, im.color_mode = "PNG", "RGB"
im.color_depth, im.compression = "8", 15
out = Path(opt.get("out") or RAW / shot / "frames")
out.mkdir(parents=True, exist_ok=True)


def meter():
    """Sets the lens opening like a camera assistant: small test pictures, read where the people stand."""
    keep = r.resolution_x, r.resolution_y, cy.samples, r.use_motion_blur, im.file_format
    r.resolution_x, r.resolution_y, cy.samples, r.use_motion_blur = 256, int(256 / take["aspect"]), 16, False
    vs.exposure = opening = float(opt["ev"]) if "ev" in opt else 0.6
    want_people, want_all = float(opt["people"]), float(opt["whole"])
    tests = [int(take["frames"] * x) for x in (0.2, 0.7)]
    for step in range(3):
        g, a = [], []
        for f in tests:
            for go in extras.EACH + furs:
                go(f)
            sc.frame_set(f)
            t = str(out / "meter.png"); r.filepath = t
            bpy.ops.render.render(write_still=True)
            i = bpy.data.images.load(t); q = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(q)
            h, w_ = i.size[1], i.size[0]
            q = q.reshape(h, w_, 4)[::-1, :, :3] @ np.array([0.2126, 0.7152, 0.0722]); bpy.data.images.remove(i)
            a.append(np.sort(q.ravel())[int(q.size * 0.1) : int(q.size * 0.9)].mean())
            T_ = np.tan(np.radians(fov[f]) / 2)
            for who, H, show in heads:
                if show[f] < 0.5:
                    continue
                size = {"gladiator": 1.85, "hulk": 2.45, "doc_green": 2.4, "red_king": 2.9}.get(who["model"], who.get("tall", 3.0))
                for drop, weight in ((0.0, 3), (0.18, 2), (0.35, 1)):
                    v = np.linalg.inv(M[f]) @ np.append(H[f] - [0, drop * size, 0], 1)
                    if v[2] > -0.3:
                        continue
                    x, y = v[0] / -v[2] / T_ / take["aspect"], v[1] / -v[2] / T_
                    if abs(x) > 0.95 or abs(y) > 0.95:
                        continue
                    k = max(1, int(0.06 * size / -v[2] / T_ * h))
                    cx, cy_ = int((x + 1) / 2 * w_), int((1 - y) / 2 * h)
                    g += [(q[max(0, cy_ - k) : cy_ + k + 1, max(0, cx - k) : cx + k + 1].mean(), weight / -v[2])]
        all_ = float(np.mean(a))
        near = float(np.average([x for x, _ in g], weights=[x for _, x in g])) if g else None
        # display brightness to stops, roughly
        stops = lambda want, is_: 2.4 * np.log2(max(want, 0.02) / max(is_, 0.02))
        e = stops(want_all, all_) if near is None else 0.6 * stops(want_people, near) + 0.4 * stops(want_all, all_)
        opening += float(np.clip(e, -2.0, 2.5)) * (0.7 if step else 0.85)
        vs.exposure = opening
        B.log(f"light meter: whole {all_:.2f}, people {near if near is None else round(near, 2)}, opening {opening:.2f}")
    r.resolution_x, r.resolution_y, cy.samples, r.use_motion_blur = keep[:4]
    return opening


if opt.get("weigh"):  # what each kind of thing costs: memory and seconds for one tiny frame, adding one kind after the other
    r.resolution_x, r.resolution_y, cy.samples = 128, 72, 1; r.use_persistent_data = False; vs.exposure = 1.0
    kinds_ = {"skin": [], "kit": [], "hair": [], "brow": []}
    for o in bpy.data.objects:
        k_ = o.name.split(".")[0].split(" ")[0]
        if k_ in kinds_ and not o.hide_render:
            kinds_[k_].append(o)
    def tiny(what):
        for q_ in (1, 2):
            t = time.time(); sc.frame_set(80 + q_); a_ = time.time() - t; r.filepath = str(RAW / "t.png"); bpy.ops.render.render(write_still=False); print(f"  w {what}: {B.held():.0f} MB, set {a_:.2f} s, all {time.time() - t:.2f} s", flush=True)
    for k_ in kinds_:
        for o in kinds_[k_]:
            o.animation_data_clear() if False else None; o.hide_render = True
    w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 512; tiny("the set alone")
    for o in kinds_["skin"]:
        o.hide_render = False
    tiny("+ skin"); subs = [m for o in kinds_["skin"] for m in o.modifiers if m.type == "SUBSURF"]; print("  w ", len(subs), "smoothed,", [(len(o.data.vertices), [m.type for m in o.modifiers], len(o.data.attributes), len(o.vertex_groups)) for o in kinds_["skin"]])
    for m in subs: m.use_limit_surface = False; m.quality = 1
    tiny("smoothed simply")
    for m in subs: m.show_render = False
    tiny("not smoothed")
    for o in kinds_["kit"] + kinds_["hair"] + kinds_["brow"]:
        o.hide_render = False
    tiny("and everything else")
    raise SystemExit

note = RAW / shot / "opening.json"
if "exposure" in opt:
    vs.exposure = float(opt["exposure"])
elif note.exists() and not opt.get("meter"):
    vs.exposure = json.loads(note.read_text())
else:
    note.write_text(json.dumps(meter()))
spec = opt.get("frames", "60")
a, _, b = spec.partition("-")
frames = range(int(a), int(b) + 1, int(opt.get("step", 1))) if b else [int(x) for x in spec.split(",")]
B.log(f"set ready in {time.time() - T0:.1f} s")
if opt.get("time"):  # what takes long: each line leaves one more thing out
    def one(what, f):
        t = time.time(); sc.frame_set(f); a = time.time() - t; r.filepath = str(out / "t.png"); bpy.ops.render.render(write_still=False); B.log(f"{what}: set {a:.2f} s, all {time.time() - t:.2f} s")
    one("first", 60); one("as it is", 61); one("as it is", 62)
    r.use_motion_blur = False; one("no blur", 63); one("no blur", 64)
    for o in bpy.data.objects:
        if o.type == "CURVES": o.hide_render = True
    one("no hair", 65); one("no hair", 66)
    for o in bpy.data.objects:
        if o.name.startswith("many"): o.hide_render = True
    one("no copies", 67); one("no copies", 68)
    for o in bpy.data.objects:
        if o.name.startswith("skin"):
            for m in o.modifiers:
                if m.type == "SUBSURF": m.show_render = False
    one("no smoothing", 69); one("no smoothing", 70)
    cy.samples = 4; one("4 samples", 71); one("4 samples", 72)
    raise SystemExit
def quick(most=7.0):
    """The frames left out between two filmed ones where a body part moves more than `most` points of the picture: worked out from their neighbours they would come out torn."""
    import worlds.kit as K_
    D, more, step = np.asarray(K_.NOW["data"], float), set(), frames.step; T_ = D[:, :16].reshape(-1, 4, 4).transpose(0, 2, 1); I_ = np.linalg.inv(T_); lens = 360 / np.tan(np.radians(D[:, 16]) / 2)
    for _, M in K_.NOW.get("acted", []):
        P = np.asarray(M)[:, :, :3, 3]; n = min(len(P), len(I_)); far = lambda Q: np.einsum("fij,fpj->fpi", I_[:n - step, :3, :3], Q) + I_[:n - step, None, :3, 3]
        a_, b_ = far(P[: n - step]), far(P[step:n]); z = np.maximum(-a_[..., 2], 0.05), np.maximum(-b_[..., 2], 0.05); q = [v[..., :2] / w[..., None] * lens[: n - step, None, None] for v, w in zip((a_, b_), z)]
        seen = (a_[..., 2] < -0.2) & (np.abs(q[0][..., 0]) < 700) & (np.abs(q[0][..., 1]) < 420); go = (np.linalg.norm(q[1] - q[0], axis=-1) * seen).max(1)
        for i in frames:
            if i < n - step and go[i] > most:
                more |= set(range(i + 1, i + step))
    return sorted(set(frames) | {i for i in more if i <= frames[-1]})


if b and frames.step > 1 and take.get("world") == "kit":
    try:
        frames = quick(); (RAW / shot / "frames.json").write_text(json.dumps(frames)); B.log(f"{len(frames)} frames to film")
    except Exception as e:  # without it the shot is filmed evenly
        B.log("evenly filmed:", e)
for f in frames:
    p = out / f"{f:04d}.png"
    if b and p.exists() and not opt.get("again"):
        continue
    t = time.time()
    for go in extras.EACH + furs:
        go(f)
    sc.frame_set(f)
    r.filepath = str(p)
    bpy.ops.render.render(write_still=True)
    B.log(f"frame {f}: {time.time() - t:.1f} s")
