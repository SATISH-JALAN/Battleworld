"""Concrete buildings, whole first and then broken. Plain numbers, so Blender's own Python can run it.

Studied from photos of real ruins (Hashima, Homs, Aleppo): a frame of posts and floor plates, dark windows in rows, floors that fold down where a corner fell away, bent steel at the edges.
Every wall and floor is a sheet cut into small cells. A field of damage takes cells away, so all edges break the way concrete does.
x is along the front, y is up, z is deep. Nothing here copies a real building.
"""
import numpy as np

import rocky

BAY, DEEP, FLOOR = 3.6, 4.2, 3.2


class Parts:
    def __init__(self):
        self.P, self.F, self.T, self.n = [], [], [], 0

    def add(self, P, F, T):
        self.P.append(np.asarray(P, np.float32)); self.F.append(np.asarray(F, np.int64) + self.n); self.T.append(np.broadcast_to(np.asarray(T, np.float32), (len(P), 3))); self.n += len(P)

    def done(self):
        return np.vstack(self.P), np.vstack(self.F), np.vstack(self.T)


def box(q, a, b, tone, rng=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    P = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
    if rng is not None:
        P += rng.normal(0, 0.02, P.shape)
    q.add(P, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], tone)


def rods(q, A, D, rng, thick=0.013):
    """Bent steel bars from points A in directions D."""
    n = len(A)
    if not n:
        return
    l = 0.25 + 0.75 * rng.random(n)[:, None] ** 2
    bend = rng.normal(0, 0.35, (n, 3)) + [0, -0.35, 0]
    t = np.linspace(0, 1, 5)
    C = A[:, None] + D[:, None] * l[:, None] * t[None, :, None] + bend[:, None] * l[:, None] * (t**2)[None, :, None]
    side = np.cross(D, [0.3, 1, 0.2]); side /= np.linalg.norm(side, axis=1)[:, None] + 1e-9
    up = np.cross(D, side)
    a = np.array([0, 2.094, 4.189])
    P = C[:, :, None] + thick * (np.cos(a)[None, None, :, None] * side[:, None, None] + np.sin(a)[None, None, :, None] * up[:, None, None])
    i = np.arange(n * 15).reshape(n, 5, 3)
    F = np.stack([i[:, :-1], np.roll(i, -1, 2)[:, :-1], np.roll(i, -1, 2)[:, 1:], i[:, 1:]], -1).reshape(-1, 4)
    q.add(P.reshape(-1, 3), F, (-1.0, 0.5, 0.0))


def sheet(q, o, u, v, nu, nv, thick, hurt, rng, tone, hole=None, sag=0.0, steel=0.0, soot=None):
    """A slab of concrete: nu by nv cells from corner o along u and v (one cell each). hurt(P) > 0 is gone. hole: cells left open on purpose."""
    o, u, v = (np.asarray(k, float) for k in (o, u, v))
    n = np.cross(u, v); n = n / np.linalg.norm(n)
    I, J = np.meshgrid(np.arange(nu + 1), np.arange(nv + 1), indexing="ij")
    G = o + I[..., None] * u + J[..., None] * v
    dg = hurt(G.reshape(-1, 3)).reshape(I.shape)
    near = np.clip((dg + 0.45) / 0.45, 0, 1)
    size = min(np.linalg.norm(u), np.linalg.norm(v))
    j = rng.uniform(-0.42, 0.42, (*I.shape, 2)) * (near**0.5 * (near > 0.05))[..., None]
    G = G + j[..., :1] * u + j[..., 1:] * v
    if sag:
        G[..., 1] -= sag * near**3 + 0.10 * near * rng.uniform(0, 1, I.shape)
    c = (G[:-1, :-1] + G[1:, :-1] + G[1:, 1:] + G[:-1, 1:]) / 4
    keep = hurt(c.reshape(-1, 3)).reshape(nu, nv) + rng.uniform(-0.05, 0.05, (nu, nv)) < 0
    cut = np.zeros_like(keep) if hole is None else hole
    keep &= ~cut
    if not keep.any():
        return
    idx = np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1)
    quad = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)[keep]
    A, Bk = (G + n * thick / 2).reshape(-1, 3), (G - n * thick / 2).reshape(-1, 3)
    T = np.zeros((len(A), 3), np.float32); T[:, 1] = tone
    if soot is not None:
        T[:, 2] = soot(A)
    q.add(A, quad, T); q.add(Bk, quad[:, ::-1], T)
    # the thickness, wherever a neighbour is missing
    pad = np.pad(keep, 1)
    gone = np.pad(keep | cut, 1)
    E = []
    for di, dj, a, b in ((-1, 0, (0, 1), (0, 0)), (1, 0, (1, 0), (1, 1)), (0, -1, (0, 0), (1, 0)), (0, 1, (1, 1), (0, 1))):
        m = keep & ~pad[1 + di : nu + 1 + di, 1 + dj : nv + 1 + dj]
        i, k = np.nonzero(m)
        inside = (i + di >= 0) & (i + di < nu) & (k + dj >= 0) & (k + dj < nv)
        broken = inside & ~gone[1 + i + di, 1 + k + dj]
        E.append((idx[i + a[0], k + a[1]], idx[i + b[0], k + b[1]], broken, np.broadcast_to(di * u / np.linalg.norm(u) + dj * v / np.linalg.norm(v), (len(i), 3))))
    a, b, br, out = (np.concatenate([e[k] for e in E]) for k in range(4))
    k = np.arange(len(a))
    P = np.concatenate([A[a], A[b], Bk[b], Bk[a]])
    P[len(a) * 2 :] += rng.normal(0, 0.05, (len(a) * 2, 3)) * np.concatenate([br, br])[:, None]
    m = len(a)
    q.add(P, np.stack([k + m, k, k + 3 * m, k + 2 * m], -1), np.column_stack([np.tile(br, 4) * 1.0, np.full(4 * m, tone), np.zeros(4 * m)]))
    if steel:
        s = np.flatnonzero(br & (rng.random(m) < steel))
        rods(q, (A[a[s]] + Bk[b[s]]) / 2, out[s], rng)


def field(w, h, d, seed, hurt):
    """Where the building is gone: bites out of its corners and top, with a ragged edge."""
    rng = np.random.default_rng(seed)
    bites = []
    for _ in range(int(round(1 + 3 * hurt))):
        r = rng.uniform(0.18, 0.42) * max(w, h) * (0.6 + hurt)
        bites.append((np.array([rng.choice([0, 0.15, 0.5, 0.85, 1]) * w, h * rng.uniform(0.35, 1.15), rng.choice([-0.1, 0.5, 1.1]) * d]), r))
    top = h * (1.04 - 0.30 * hurt * rng.uniform(0.3, 1.2))
    lean = rng.normal(0, 0.35)

    def f(P):
        P = np.asarray(P, np.float32)
        e = 0.34 * rocky.wave(P / 5.2, seed) + 0.20 * rocky.wave(P / 2.0, seed + 1) + 0.12 * rocky.wave(P / 0.8, seed + 2)
        out = np.full(len(P), -9.0)
        for c, r in bites:
            out = np.maximum(out, (r - np.linalg.norm((P - c) * [1, 0.72, 1], axis=1)) / 3.2)
        if hurt > 0:
            out = np.maximum(out, (P[:, 1] - top - lean * (P[:, 0] - w / 2) * 0.5) / 3.6)
            out = np.maximum(out, 2.6 * rocky.wave(P / 7.5 + 9, seed + 3) - 2.75 + 0.9 * hurt)
        return out + e * min(1, hurt * 3)
    if hurt <= 0:
        return lambda P: np.full(len(P), -9.0)
    # what is not joined to the ground has fallen: find the part that still stands
    from scipy.ndimage import label, map_coordinates
    c = 0.6
    nx, ny, nz = (int(k / c) + 9 for k in (w, h + 3, d))
    G = np.stack(np.meshgrid(*(np.arange(k) * c - 2 for k in (nx, ny, nz)), indexing="ij"), -1).reshape(-1, 3)
    solid = (f(G) < -0.06).reshape(nx, ny, nz)
    solid[:, 0:4] = True
    L, _ = label(solid)
    loose = np.where(L == L[0, 0, 0], -1.0, 0.0)
    loose[~solid] = 0.0
    keep = (L == L[0, 0, 0]).astype(np.float32)

    def g(P):
        v = map_coordinates(keep, (np.asarray(P, np.float32).T + 2) / c, order=1, mode="nearest")
        return np.maximum(f(P), 0.5 - 1.6 * v)
    return g


def building(bays, deep, floors, seed, hurt):
    rng = np.random.default_rng(seed * 7 + 1)
    q = Parts()
    w, d, h = bays * BAY, deep * DEEP, floors * FLOOR
    D = field(w, h, d, seed, hurt)
    n = 8  # cells in a bay
    cu, cw, ch = BAY / n, DEEP / n, FLOOR / 7
    style = rng.integers(0, 3)
    burnt = rng.random((floors, 40)) < (0.16 + 0.12 * hurt) * (hurt > 0)
    for k in range(floors + 1):  # floor plates
        y, o = k * FLOOR, 0.22
        sheet(q, (-o, y, -o), ((w + 2 * o) / (bays * n), 0, 0), (0, 0, (d + 2 * o) / (deep * n)), bays * n, deep * n, 0.26, D, rng, 0.35 + 0.1 * rng.random(), sag=1.15 * hurt, steel=0.22)
    for i in range(bays + 1):  # posts and beams
        for j in range(deep + 1):
            x, z = i * BAY, j * DEEP
            for k in range(floors):
                c = np.array([[x, (k + s) * FLOOR, z] for s in (0.1, 0.5, 0.9)])
                g = D(c) < 0.10
                if g.all():
                    box(q, (x - 0.22, k * FLOOR, z - 0.22), (x + 0.22, (k + 1) * FLOOR, z + 0.22), (0, 0.5, 0))
                else:
                    if g[0]:  # a stump, with its steel showing
                        t = k * FLOOR + rng.uniform(0.6, 2.2)
                        box(q, (x - 0.22, k * FLOOR, z - 0.22), (x + 0.22, t, z + 0.22), (0.5, 0.5, 0), rng)
                        A = np.array([[x + a * 0.15, t, z + b * 0.15] for a in (-1, 1) for b in (-1, 1)])
                        rods(q, A, np.tile([0.0, 1.0, 0.0], (4, 1)) + rng.normal(0, 0.12, (4, 3)), rng, 0.018)
                    break

    def soot_of(x0, k, ax):
        return lambda P: burnt[k, (np.clip((P[:, ax] - x0) / BAY, 0, 39)).astype(int)] * np.clip((P[:, 1] - k * FLOOR - 1.3) / 1.5, 0, 1)
    for k in range(floors):  # the outside walls
        for side in range(4):
            along = bays if side < 2 else deep
            hole = np.zeros((along * n, 7), bool)
            for b in range(along):
                if side >= 2 and rng.random() < 0.55:
                    continue
                s = b * n
                if k == 0 and rng.random() < 0.7:
                    hole[s + 1 : s + 7, 0:6] = True  # shops and doors
                elif style == 0:
                    hole[s + 2 : s + 6, 2:6] = True
                elif style == 1:
                    hole[s + 1 : s + 7, 2:6] = True
                else:
                    hole[s + 1 : s + 4, 2:6] = True; hole[s + 5 : s + 7, (0 if rng.random() < 0.5 else 2):6] = True
                if rng.random() < (0.10 + 0.25 * hurt) * (hurt > 0):
                    hole[s + 1 : s + 7, 0:6] = True  # the wall under the window fell out
            t, y = 0.20, k * FLOOR
            if side == 0:
                sheet(q, (0, y, -0.02), (cu, 0, 0), (0, ch, 0), bays * n, 7, t, D, rng, 0.6 + 0.12 * rng.random(), hole, soot=soot_of(0, k, 0))
            elif side == 1:
                sheet(q, (0, y, d + 0.02), (cu, 0, 0), (0, ch, 0), bays * n, 7, t, D, rng, 0.6 + 0.12 * rng.random(), hole, soot=soot_of(0, k, 0))
            else:
                x = 0 if side == 2 else w
                sheet(q, (x, y, 0), (0, 0, cw), (0, ch, 0), deep * n, 7, t, D, rng, 0.6 + 0.12 * rng.random(), hole, soot=soot_of(0, k, 2))
        for b in range(1, bays):  # rooms behind them
            if rng.random() < 0.72:
                hole = np.zeros((deep * 4, 4), bool); r = rng.integers(0, deep * 4 - 1); hole[r : r + 1, 0:3] = True
                sheet(q, (b * BAY, k * FLOOR, 0), (0, 0, DEEP / 4), (0, FLOOR / 4, 0), deep * 4, 4, 0.12, D, rng, 0.8, hole)
        hole = np.zeros((bays * 4, 4), bool); hole[rng.integers(0, bays * 4, bays), 0:3] = True
        sheet(q, (0, k * FLOOR, d * 0.48), (BAY / 4, 0, 0), (0, FLOOR / 4, 0), bays * 4, 4, 0.12, D, rng, 0.8, hole)
    # a low wall round the roof, and the head of the stairs
    for o, u, m in (((0, h, 0), (cu, 0, 0), bays * n), ((0, h, d), (cu, 0, 0), bays * n), ((0, h, 0), (0, 0, cw), deep * n), ((w, h, 0), (0, 0, cw), deep * n)):
        sheet(q, o, u, (0, 0.45, 0), m, 2, 0.18, D, rng, 0.6)
    sx, sz = BAY * rng.integers(0, max(1, bays - 1)), DEEP * (deep - 1)
    for o, u, m in (((sx, h, sz), (cu, 0, 0), n), ((sx, h, sz + 3.4), (cu, 0, 0), n), ((sx, h, sz), (0, 0, 0.425), n), ((sx + BAY, h, sz), (0, 0, 0.425), n)):
        sheet(q, o, u, (0, 0.45, 0), m, 6, 0.18, D, rng, 0.65)
    sheet(q, (sx, h + 2.7, sz), (cu, 0, 0), (0, 0, 0.425), n, n, 0.2, D, rng, 0.4)
    if hurt <= 0:  # glass in every window
        for a, b in (((0, 0, 0.12), (w, h, 0.14)), ((0, 0, d - 0.14), (w, h, d - 0.12)), ((0.12, 0, 0), (0.14, h, d)), ((w - 0.14, 0, 0), (w - 0.12, h, d))):
            box(q, a, b, (-2.0, 0.5, 0))
    P, F, T = q.done()
    P = P - [w / 2, 0, d / 2]
    return P.astype(np.float32), F, T.astype(np.float32), (w, d, h)


LEVEL, KINDS, WHOLE = 6.0, 8, 3
SIZE = [(21.6, 16.8, 6), (28.8, 16.8, 8), (18.0, 16.8, 11), (25.2, 12.6, 5), (14.4, 16.8, 17), (32.4, 16.8, 7), (18.0, 21.0, 24), (21.6, 12.6, 4)]  # front, depth, floors


def city(seed=3, wide=8, long=9):
    """Where every building stands: kind, x, z, turn, mirrored. A wide avenue runs from north to south at x = 0."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(-wide, wide):
        for j in range(-long, long + 1):
            bx, bz = (i + 0.5) * 60 + (4 if i >= 0 else -4), j * 58.0
            far = np.hypot(bx, bz)
            if far > 60 * wide:
                continue
            for side in (-1, 1):
                p = np.array([1.2, 1.2, 1.1, 1.2, 0.9 if far < 260 else 0.15, 1.1, 0.8 if far < 170 else 0.0, 0.9 + far / 250])
                k = int(rng.choice(8, p=p / p.sum()))
                w, d, _ = SIZE[k]
                x = bx + side * (21.5 - d / 2 + rng.uniform(-0.6, 0.6))
                out.append((k, x, bz + rng.uniform(-1, 1) * (46 - w) / 2, side * np.pi / 2 + rng.normal(0, 0.012), rng.random() < 0.5))
    return out


def hall():
    """A great room: 26 m wide, 58 m long, 15 m high, tall windows down both sides, posts in two rows, part of the roof fallen in. y = 0 is under the floor."""
    rng = np.random.default_rng(12)
    q = Parts()
    w, d, h, t = 26.0, 56.0, 15.0, 0.9
    bite = np.array([3.0, h, -24.0])
    def D(P):
        P = np.asarray(P, np.float32)
        e = 0.30 * rocky.wave(P / 3.4, 5) + 0.18 * rocky.wave(P / 1.3, 6) + 0.10 * rocky.wave(P / 0.6, 7)
        return np.maximum((5.2 - np.linalg.norm((P - bite) * [1, 1.3, 0.8], axis=1)) / 2.6, 2.4 * rocky.wave(P / 6.1 + 3, 8) - 2.35 + 0.2 * (P[:, 1] > 11)) + e
    whole = lambda P: np.full(len(P), -9.0)
    z0 = 14.0  # the near end, behind the lens; the room runs to -z
    n = int(d / 0.5)
    for side in (-1, 1):  # long walls with tall windows
        hole = np.zeros((n, 30), bool)
        for k in range(8):
            c = int((7.0 * k + 3.5) / 0.5)
            hole[c - 3 : c + 3, 6:23] = True; hole[c - 2 : c + 2, 23:25] = True
        for off in (-t / 2, t / 2):
            sheet(q, (side * w / 2 + off, 0, z0 - d), (0, 0, 0.5), (0, 0.5, 0), n, 30, 0.12, D, rng, 0.6, hole)
        for k in range(8):  # the depth of each window
            c = z0 - d + 7.0 * k + 3.5
            for s in (-1.5, 1.5):
                box(q, (side * w / 2 - t / 2, 3, c + s - 0.06), (side * w / 2 + t / 2, 11.5, c + s + 0.06), (0, 0.6, 0))
            box(q, (side * w / 2 - t / 2 - 0.12, 2.86, c - 1.7), (side * w / 2 + t / 2 + 0.12, 3.05, c + 1.7), (0, 0.7, 0))
        for k in range(9):  # posts against the wall and in the room
            c = z0 - d + 7.0 * k
            box(q, (side * (w / 2 - 0.75) - 0.35, 0, c - 0.5), (side * (w / 2 - 0.75) + 0.35, h, c + 0.5), (0, 0.55, 0))
            x = side * 7.9
            box(q, (x - 0.55, 0, c - 0.55), (x + 0.55, h - 1.2, c + 0.55), (0, 0.5, 0)); box(q, (x - 0.75, 0, c - 0.75), (x + 0.75, 0.55, c + 0.75), (0, 0.6, 0)); box(q, (x - 0.8, h - 1.9, c - 0.8), (x + 0.8, h - 1.2, c + 0.8), (0, 0.6, 0))
    for k in range(9):
        c = z0 - d + 7.0 * k
        sheet(q, (-w / 2, h - 1.2, c - 0.4), (0.5, 0, 0), (0, 0.6, 0), 52, 2, 0.8, D, rng, 0.5, steel=0.5)
    sheet(q, (-w / 2, h, z0 - d), (0.5, 0, 0), (0, 0, 0.5), 52, n, 0.35, D, rng, 0.4, sag=0.8, steel=0.5)
    sheet(q, (-w / 2, 0, z0 - d), (0.5, 0, 0), (0, 0, 0.5), 52, n, 0.25, whole, rng, 0.35)
    door = np.zeros((52, 30), bool); door[21:31, 0:16] = True
    sheet(q, (-w / 2, 0, z0 - d), (0.5, 0, 0), (0, 0.5, 0), 52, 30, 0.8, whole, rng, 0.6, door)
    sheet(q, (-w / 2, 0, z0), (0.5, 0, 0), (0, 0.5, 0), 52, 30, 0.8, whole, rng, 0.6)
    return q.done()


def chunk(seed, flat=1.0):
    """One broken lump of concrete, about one metre across."""
    rng = np.random.default_rng(seed)
    g = np.linspace(-0.5, 0.5, 6)
    P, F, n = [], [], 0
    for ax in range(3):
        for s in (-0.5, 0.5):
            A, Bk = np.meshgrid(g, g, indexing="ij")
            X = np.empty((36, 3)); X[:, ax] = s; X[:, (ax + 1) % 3] = A.ravel(); X[:, (ax + 2) % 3] = Bk.ravel()
            i = np.arange(36).reshape(6, 6) + n
            f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
            P.append(X); F.append(f if s > 0 else f[:, ::-1]); n += 36
    P, F = np.vstack(P), np.vstack(F)
    P = P * [1, 1, 1] + P[:, [1, 2, 0]] * rng.uniform(-0.22, 0.22, 3)  # out of square
    for _ in range(4):  # knocked off by flat blows
        v = rng.normal(0, 1, 3) * [1, 0.35, 1]; v /= np.linalg.norm(v)
        k = P @ v - rng.uniform(0.34, 0.52)
        P = P - np.maximum(k, 0)[:, None] * v
    P = P + 0.035 * np.stack([rocky.wave(P * 5 + q, seed + q) for q in range(3)], -1)
    return (P * [1, flat, rng.uniform(0.6, 1)]).astype(np.float32), F


def fragment(seed):
    """A piece of floor plate with ragged sides and steel sticking out, lying flat."""
    rng = np.random.default_rng(seed)
    q = Parts()
    a, b = rng.uniform(1.0, 2.2), rng.uniform(0.7, 1.4)
    f = lambda P: (np.hypot(P[:, 0] / a, P[:, 2] / b) - 1) * 1.6 + 0.35 * rocky.wave(P * 1.6 + 5, seed) + 0.2 * rocky.wave(P * 4 + 5, seed + 1)
    sheet(q, (-2.4, 0, -1.8), (0.2, 0, 0), (0, 0, 0.2), 24, 18, 0.24, f, rng, 0.4, steel=0.4, sag=0.12)
    return q.done()


if __name__ == "__main__":
    import sys
    import time
    from pathlib import Path
    out = {}
    KIND = [(6, 4, 6, 1, 0.55), (8, 4, 8, 2, 0.35), (5, 4, 11, 3, 0.75), (7, 3, 5, 4, 0.9), (4, 4, 17, 5, 0.6), (9, 4, 7, 6, 0.7), (5, 5, 24, 8, 0.45), (6, 3, 4, 9, 1.0)]
    for i, k in enumerate(KIND):
        t = time.time()
        P, F, T, size = building(*k)
        out |= {f"P{i}": P, f"F{i}": F.astype(np.int32), f"T{i}": T, f"S{i}": np.array(size)}
        print(i, k, len(P), "points", len(F), "faces", f"{time.time() - t:.1f} s", flush=True)
    for i, k in enumerate([(5, 4, 11, 13, 0.0), (6, 4, 17, 14, 0.0), (5, 5, 26, 15, 0.0)]):
        P, F, T, size = building(*k)
        out |= {f"P_whole{i}": P, f"F_whole{i}": F.astype(np.int32), f"T_whole{i}": T, f"S_whole{i}": np.array(size)}
    P, F, T = hall(); out |= {"P_hall": P, "F_hall": F.astype(np.int32), "T_hall": T}
    for i in range(6):
        P, F = chunk(40 + i, (0.8, 0.45, 0.3, 0.7, 0.22, 0.5)[i]); out |= {f"P_chunk{i}": P, f"F_chunk{i}": F.astype(np.int32)}
    for i in range(5):
        P, F, T = fragment(60 + i); out |= {f"P_plate{i}": P, f"F_plate{i}": F.astype(np.int32), f"T_plate{i}": T}
    f = Path(__file__).resolve().parent / "raw/ruins.npz"
    np.savez(f, **out); print(f"{f.stat().st_size / 1e6:.0f} MB")
