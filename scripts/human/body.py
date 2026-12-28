"""Real human anatomy to build on: the MakeHuman base mesh, its shapes, skeleton, eyes, teeth and hair (all CC0).

The files live in scripts/bake/raw/makehuman (see scripts/human/README.md). Units: metres, x to the figure's left,
z up, facing -y, the way Blender wants it. Everything here is reused by people.py, which decides who looks like what.
"""
import gzip
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

RAW = Path(__file__).resolve().parent.parent / "bake" / "raw" / "makehuman"
DATA = next(RAW.glob("mpfb/*/src/mpfb/data"))
SYSTEM = RAW / "system"
BODY = 13380  # the first points are the skin; the rest are helpers that clothes and eyes hang on


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def swap(p):
    """MakeHuman's y-up decimetres to z-up metres."""
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1) * 0.1


def read_obj(path):
    V, T, F, G, g = [], [], [], [], ""
    for line in open(path, encoding="utf-8", errors="replace"):
        p = line.split()
        if not p:
            continue
        if p[0] == "v":
            V.append([float(x) for x in p[1:4]])
        elif p[0] == "vt":
            T.append([float(x) for x in p[1:3]])
        elif p[0] == "g":
            g = p[1]
        elif p[0] == "f":
            c = [[int(x or 0) - 1 for x in q.split("/")[:2]] for q in p[1:]]
            if len(c) == 3:
                c.append(c[2])  # a triangle, kept as a folded quad
            F.append(c)
            G.append(g)
    F = np.array(F, np.int32)
    return np.array(V), np.array(T), F[:, :, 0], F[:, :, 1], np.array(G)


@lru_cache(None)
def base():
    return read_obj(DATA / "3dobjs" / "base.obj")


@lru_cache(None)
def target(name):
    """One shape as a list of points and how far each moves."""
    I, D = [], []
    with gzip.open(DATA / "targets" / f"{name}.target.gz", "rt") as f:
        for line in f:
            p = line.split()
            if len(p) == 4 and p[0].isdigit():
                I.append(int(p[0]))
                D.append([float(x) for x in p[1:]])
    return np.array(I, int), np.array(D).reshape(-1, 3)


def shaped(mix):
    """The base mesh with shapes blended in. Names starting with 'both:' are applied to the left and the right."""
    V = base()[0].copy()
    for name, k in mix.items():
        for n in ([name.replace("both:", s) for s in ("l-", "r-")] if "both:" in name else [name.replace("pair:", s) for s in ("left", "right")] if "pair:" in name else [name]):
            i, d = target(n)
            np.add.at(V, i, d * k)
    return V


def male(muscle=1.0, weight=1.0, height=0.0, ideal=0.0, kind="caucasian", age="young"):
    """MakeHuman's own whole-body controls: muscle and weight each from -1 to 1, where 0 is average."""
    out = {f"macrodetails/{kind}-male-{age}": 1.0}
    m = {"minmuscle": max(0, -muscle), "averagemuscle": 1 - abs(muscle), "maxmuscle": max(0, muscle)}
    w = {"minweight": max(0, -weight), "averageweight": 1 - abs(weight), "maxweight": max(0, weight)}
    for a, x in m.items():
        for b, y in w.items():
            if x * y < 1e-3:
                continue
            out[f"macrodetails/universal-male-{age}-{a}-{b}"] = x * y
            if height:
                out[f"macrodetails/height/male-{age}-{a}-{b}-{'max' if height > 0 else 'min'}height"] = x * y * abs(height)
            if ideal:
                out[f"macrodetails/proportions/male-{age}-{a}-{b}-{'ideal' if ideal > 0 else 'uncommon'}proportions"] = x * y * abs(ideal)
    return out


# ---------------------------------------------------------------- skeleton

@lru_cache(None)
def rig():
    r = json.load(open(DATA / "rigs" / "standard" / "rig.default.json"))
    return r.get("bones", r)


@lru_cache(None)
def cubes():
    g = json.load(open(DATA / "mesh_metadata" / "basemesh_vertex_groups.json"))
    return {k: np.concatenate([np.arange(a, b + 1) for a, b in v]) for k, v in g.items()}


def joint(V, end):
    s = end.get("strategy")
    if s == "CUBE":
        return V[cubes()[end["cube_name"]]].mean(0)
    if s == "VERTEX":
        return V[end["vertex_index"]]
    if s == "MEAN":
        return V[end["vertex_indices"]].mean(0)
    raise ValueError(f"unknown joint {end}")


@lru_cache(None)
def raw_weights():
    w = json.load(open(DATA / "rigs" / "standard" / "weights.default.json"))["weights"]
    W = {}
    for b, pairs in w.items():
        a = np.zeros(len(base()[0]))
        for i, x in pairs:
            a[int(i)] = x
        W[b] = a
    return W


@lru_cache(None)
def owners():
    """Which bones each point follows. Joint markers and helpers, which have none, ride with the nearest skin."""
    from scipy.spatial import cKDTree
    B, W = rig(), raw_weights()
    names = [n for n in B if n in W and W[n].any()]
    M = np.stack([W[n] for n in names], 1)
    t = M.sum(1)
    V = base()[0]
    lost, ok = np.nonzero(t < 0.5)[0], np.nonzero(t >= 0.5)[0]
    M[lost] = M[ok[cKDTree(V[ok]).query(V[lost], k=5)[1]]].mean(1)
    M /= M.sum(1, keepdims=True)
    return names, csr_matrix(np.where(M > 1e-4, M, 0)).tocsc()


def bend(V, turns=None, swell=None):
    """Bends and builds up the body along its bones. `turns` maps a bone to a 3x3 turn, passed on to all it carries.
    `swell` maps a bone to (thicker, longer, how much of the thickening is front to back); thickness is not passed on."""
    turns, swell = turns or {}, dict(swell or {})
    B = rig()
    if "head" in swell:  # the whole face grows or shrinks together, eyes and lids included
        on = {"head"}
        for _ in range(8):
            on |= {n for n in B if B[n].get("parent") in on}
        k = swell["head"] if np.isscalar(swell["head"]) else swell["head"][0]
        swell |= {n: (k, k) for n in on}
    H = {b: joint(V, B[b]["head"]) for b in B}
    T = {b: joint(V, B[b]["tail"]) for b in B}
    M = {}

    def world(b):
        if b in M:
            return M[b]
        p = B[b].get("parent")
        R, at = np.eye(3), H[b]
        if p and p in B:
            Rp, own, hp = world(p)
            R, at = Rp, hp + own @ (H[b] - H[p])
        if b in turns:
            R = R @ turns[b]
        own = R
        if b in swell:
            k = swell[b]
            thick, long_ = (k, 1.0) if np.isscalar(k) else k[:2]
            a = unit(T[b] - H[b])[:, None]
            own = R @ (np.eye(3) * thick + a @ a.T * (long_ - thick))
        M[b] = (R, own, at)
        return M[b]

    names, W = owners()
    out = np.zeros_like(V)
    for j, n in enumerate(names):
        q = slice(W.indptr[j], W.indptr[j + 1])
        i, w = W.indices[q], W.data[q]
        _, own, at = world(n)
        out[i] += w[:, None] * ((V[i] - H[n]) @ own.T + at)
    return out


def around(axis, deg):
    a = unit(np.asarray(axis, float))
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K


def aim(frm, to):
    """The smallest turn that brings one direction onto another."""
    a, b = unit(np.asarray(frm, float)), unit(np.asarray(to, float))
    c = np.cross(a, b)
    s = np.linalg.norm(c)
    return np.eye(3) if s < 1e-9 else around(c, np.degrees(np.arctan2(s, a @ b)))


# ---------------------------------------------------------------- things worn on the mesh

@lru_cache(None)
def asset(path):
    """Eyes, teeth, brows, lashes and hair know which three skin points each of theirs hangs on, so they fit any face."""
    path = Path(path)
    rows, scale, on = [], {}, False
    for line in open(path, encoding="utf-8", errors="replace"):
        p = line.split()
        if not p or p[0].startswith("#"):
            continue
        if p[0] in ("x_scale", "y_scale", "z_scale"):
            scale["xyz".index(p[0][0])] = (int(p[1]), int(p[2]), float(p[3]))
        elif p[0] == "verts":
            on = True
        elif p[0] in ("material", "obj_file", "name", "tag"):
            continue
        elif p[0] in ("weights", "delete_verts"):
            on = False
        elif on:
            rows.append([float(x) for x in p] if len(p) >= 9 else [float(p[0])] * 3 + [1, 0, 0, 0, 0, 0])
    R = np.array([r[:9] for r in rows])
    o = read_obj(next(path.parent.glob("*.obj")))
    return R[:, :3].astype(int), R[:, 3:6], R[:, 6:9], scale, o


def fit(path, V):
    I, W, D, scale, (_, T, F, FT, _) = asset(str(path))
    s = np.array([abs(V[scale[k][0], k] - V[scale[k][1], k]) / scale[k][2] if k in scale else 1.0 for k in range(3)])
    return (V[I] * W[:, :, None]).sum(1) + D * s, T, F, FT


# ---------------------------------------------------------------- finer surfaces

def edges(F):
    E = np.stack([F, np.roll(F, -1, 1)], 2).reshape(-1, 2)
    key = np.sort(E, 1)
    u, inv = np.unique(key[:, 0].astype(np.int64) << 32 | key[:, 1], return_inverse=True)
    return np.stack([u >> 32, u & 0xFFFFFFFF], 1).astype(np.int64), inv.reshape(-1, 4)


def split(F):
    """Every quad becomes four. Returns the new quads and the recipes for smooth and for straight points."""
    n = int(F.max()) + 1
    E, inv = edges(F)
    m, f = len(E), len(F)
    c = n + m + np.arange(f)
    e = n + inv
    Q = np.stack([np.stack([F[:, k], e[:, k], c, e[:, (k + 3) % 4]], 1) for k in range(4)], 1).reshape(-1, 4)
    one = lambda r, col, v, sh: csr_matrix((v, (r, col)), shape=sh)
    fc = one(np.repeat(np.arange(f), 4), F.ravel(), np.full(f * 4, 0.25), (f, n))
    mid = one(np.repeat(np.arange(m), 2), E.ravel(), np.full(m * 2, 0.5), (m, n))
    ef = one(inv.ravel(), np.repeat(np.arange(f), 4), np.ones(f * 4), (m, f))
    faces = np.asarray(ef.sum(1)).ravel()
    inner = faces == 2
    from scipy.sparse import diags, identity, vstack
    es = diags(np.where(inner, 0.5, 1.0)) @ mid + diags(np.where(inner, 0.25, 0.0)) @ (ef @ fc)
    val = np.bincount(E.ravel(), minlength=n).astype(float)
    vf = one(F.ravel(), np.repeat(np.arange(f), 4), np.ones(f * 4), (n, f))
    k = np.maximum(np.asarray(vf.sum(1)).ravel(), 1)
    ve = one(E.ravel(), np.repeat(np.arange(m), 2), np.ones(m * 2), (n, m))
    rim = np.zeros(n, bool)
    rim[E[~inner].ravel()] = True
    soft = diags(1 / k) @ (vf @ fc) * 1.0 + diags(2 / np.maximum(val, 1)) @ (ve @ mid) + diags(np.maximum(k - 3, 0)) @ identity(n, format="csr")
    soft = diags(1 / np.maximum(k, 1)) @ soft
    # open borders follow only themselves
    er = one(E[~inner].ravel(), np.repeat(np.nonzero(~inner)[0], 2), np.ones((~inner).sum() * 2), (n, m))
    border = 0.5 * identity(n, format="csr") + diags(0.5 / np.maximum(np.asarray(er.sum(1)).ravel(), 1)) @ (er @ mid)
    vs = diags((~rim).astype(float)) @ soft + diags(rim.astype(float)) @ border
    return Q, vstack([vs, es, fc]).tocsr(), vstack([identity(n, format="csr"), mid, fc]).tocsr()


class Fine:
    """The skin, refined `levels` times. Smooth for shape, straight for picture places and bone weights."""

    def __init__(self, F, FT, levels):
        self.F, self.FT, self.smooth, self.flat, self.flat_t = F, FT, [], [], []
        for _ in range(levels):
            self.F, s, l = split(self.F)
            self.smooth.append(s)
            self.flat.append(l)
            self.FT, _, t = split(self.FT)
            self.flat_t.append(t)

    def shape(self, V):
        for s in self.smooth:
            V = s @ V[: s.shape[1]]
        return V

    def attr(self, A):
        for s in self.flat:
            A = s @ A[: s.shape[1]]
        return A

    def places(self, T):
        for s in self.flat_t:
            T = s @ T[: s.shape[1]]
        return T


def normals(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    return unit(np.stack([sum(np.bincount(F[:, k], n[:, a], len(V)) for k in range(4)) for a in range(3)], 1))


# ---------------------------------------------------------------- relief and photographs

@lru_cache(None)
def muscle():
    """Height of a muscular man's skin, worked back from a CC0 bump picture made for this same mesh."""
    import cv2
    im = cv2.imread(str(next(RAW.glob("skins02/skins/mindfront_aksel_skin/*NRM.png"))))[:, :, ::-1].astype(np.float64) / 255 * 2 - 1
    n = im.shape[0]
    im[:, int(n * 0.645):] = [0, 0, 1]  # the head is sculpted by hand instead
    gx, gy = -im[..., 0] / np.maximum(im[..., 2], 0.3), im[..., 1] / np.maximum(im[..., 2], 0.3)
    fx, fy = np.meshgrid(np.fft.fftfreq(n) * 2 * np.pi, np.fft.fftfreq(n) * 2 * np.pi)
    d = fx * fx + fy * fy
    d[0, 0] = 1
    h = np.real(np.fft.ifft2((-1j * fx * np.fft.fft2(gx) - 1j * fy * np.fft.fft2(gy)) / d))
    # broad swells belong to the mesh; keep the shapes between a finger and a hand wide
    return (cv2.GaussianBlur(h, (0, 0), 2.2) - cv2.GaussianBlur(h, (0, 0), 70)).astype(np.float32)


@lru_cache(None)
def layout():
    """The base mesh's picture places, rearranged so the face gets over twice as many points as in the original."""
    from scipy.sparse.csgraph import connected_components
    T = base()[1]
    FT = base()[3][base()[4] == "body"]
    n = len(T)
    _, l = connected_components(csr_matrix((np.ones(FT.size), (FT.ravel(), np.roll(FT, -1, 1).ravel())), shape=(n, n)), directed=False)
    out = T.copy()

    def stretch(x, lo, hi, a, c, k):
        """Gives the part from a to c k times the room of the rest, end to end the same."""
        w = lambda q: np.interp(q, [lo, a, c, hi], np.cumsum([0, a - lo, (c - a) * k, hi - c]))
        return w(x) / w(hi)

    for at in np.unique(l[FT.ravel()]):
        i = np.nonzero(l == at)[0]
        lo, hi = T[i].min(0), T[i].max(0)
        w, h = hi - lo
        q = (T[i] - lo) / (hi - lo)
        if h > 0.6 and w < 0.4:  # head
            q = np.stack([stretch(T[i, 0], lo[0], hi[0], 0.755, 0.965, 2.0), stretch(T[i, 1], lo[1], hi[1], 0.365, 0.601, 2.6)], 1)
            box = (0.498, 0.012, 0.490, 0.976)
        elif w > 0.6:  # body
            box = (0.006, 0.440, 0.484, 0.550)
        elif w > 0.19:  # hands
            box = (0.006 if lo[0] < 0.5 else 0.250, 0.200, 0.236, 0.228)
        elif 0.15 < h < 0.18:  # feet
            box = (0.006 if lo[0] < 0.1 else 0.200, 0.010, 0.186, 0.178)
        elif w > 0.1:  # inside the mouth
            box = (0.395, 0.010, 0.092, 0.070)
        else:  # behind the eyes
            box = (0.395 if lo[0] < 0.08 else 0.442, 0.100, 0.044, 0.060)
        out[i] = np.array(box[:2]) + q * np.array(box[2:])
    return out


def look_up(im, uv):
    """The picture's value at each place, blended between its nearest points."""
    from scipy.ndimage import map_coordinates
    n = im.shape[0]
    at = np.stack([(1 - uv[:, 1]) * n - 0.5, uv[:, 0] * n - 0.5])
    one = lambda c: map_coordinates(c, at, order=1, mode="nearest")
    return one(im) if im.ndim == 2 else np.stack([one(im[..., k]) for k in range(im.shape[2])], -1)


def onto(points, F, FT, per_place):
    """Averages a value known per picture place onto mesh points, so both sides of a seam agree."""
    c = np.maximum(np.bincount(F.ravel(), minlength=points), 1)
    q = per_place[FT.ravel()].reshape(FT.size, -1)
    s = np.stack([np.bincount(F.ravel(), q[:, k], points) for k in range(q.shape[1])], 1) / c[:, None]
    return s.reshape((points,) + per_place.shape[1:])
