"""How somebody falls when they are hit: a body of joints that goes limp, drops and comes to rest on the real ground.

The app's bones show a person fading into light. On film that looks like magic, and the story has none here: it only says that somebody is killed.
Here they fall. Nothing is shown of the wound. Works on the recorded bones (take.f32) before Blender sees them.
"""
import json

import numpy as np

from pathlib import Path

RAW = Path(__file__).resolve().parent / "raw"
SUB, G = 12, 9.81


class Ground:
    def __init__(self, shot, at, reach=9.0):
        g = np.load(RAW / shot / "ground.npz")
        X, Y, Z = (g[k].ravel() for k in "XYZ")
        q = np.hypot(X - at[0], Z - at[1]) < reach
        x, y, z = X[q], Y[q], Z[q]
        self.s, self.o = 0.06, np.array([at[0] - reach, at[1] - reach])
        n = int(2 * reach / self.s) + 1
        i = np.clip(((np.stack([x, z], 1) - self.o) / self.s).astype(int), 0, n - 1)
        a, w = np.zeros((n, n)), np.zeros((n, n))
        np.add.at(a, (i[:, 0], i[:, 1]), y); np.add.at(w, (i[:, 0], i[:, 1]), 1)
        for _ in range(60):  # fill the holes from their neighbours
            if (w > 0).all():
                break
            A = sum(np.roll(a, d, e) for d in (1, -1) for e in (0, 1)); W = sum(np.roll(w, d, e) for d in (1, -1) for e in (0, 1))
            h = (w == 0) & (W > 0); a[h] = A[h] / W[h]; w[h] = 1; a[~h & (w > 1)] /= w[~h & (w > 1)]; w[~h & (w > 1)] = 1
        self.h = a / np.maximum(w, 1)

    def __call__(self, x, z):
        u = (np.stack([np.asarray(x), np.asarray(z)], -1) - self.o) / self.s - 0.5
        i = np.clip(np.floor(u).astype(int), 0, self.h.shape[0] - 2); f = np.clip(u - i, 0, 1)
        a, b = i[..., 0], i[..., 1]
        return (self.h[a, b] * (1 - f[..., 0]) + self.h[a + 1, b] * f[..., 0]) * (1 - f[..., 1]) + (self.h[a, b + 1] * (1 - f[..., 0]) + self.h[a + 1, b + 1] * f[..., 0]) * f[..., 1]


    def normal(self, x, z, e=0.15):
        n = np.stack([self(x - e, z) - self(x + e, z), np.full(np.shape(x), 2 * e), self(x, z - e) - self(x, z + e)], -1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)


unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def turn(a, b):
    """The shortest turn that brings direction a to b."""
    a, b = unit(a), unit(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -0.9999:
        v = unit(np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0])); return 2 * np.outer(v, v) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def frame(up, side):
    u = unit(up); s = unit(side - u * (side @ u))
    return np.stack([s, u, np.cross(s, u)], 1)


def limp(J, names, f0, push, ground, fps=24, turned=0.0):
    """J: frames, bones, 4x4 in the app's axes. From frame f0 the body is thrown with `push` (metres a second, x y z) at the chest and falls. Returns new bones and when it lands."""
    J = J.copy()
    n, at = len(J), {b: i for i, b in enumerate(names)}
    A = J[f0]
    P0 = {b: A[at[b], :3, 3] for b in ("hips", "spine", "chest", "neck", "head", "armL", "foreL", "handL", "armR", "foreR", "handR", "thighL", "shinL", "footL", "thighR", "shinR", "footR")}
    k = (P0["neck"][1] - min(P0["footL"][1], P0["footR"][1])) / 1.46
    lean = unit(P0["head"] - P0["neck"])
    P0["crown"] = P0["head"] + lean * 0.20 * k
    ahead = unit(np.cross(P0["neck"] - P0["hips"], P0["armR"] - P0["armL"]))
    lean_eye = A[at["eyeL"], :3, 3] - A[at["head"], :3, 3]
    if ahead @ lean_eye < 0:
        ahead = -ahead
    for s in "LR":
        P0["toe" + s] = P0["foot" + s] + unit(ahead * [1, 0, 1]) * 0.17 * k - np.array([0, 0.05 * k, 0])
    J_ = list(P0); ix = {b: i for i, b in enumerate(J_)}
    p = np.array([P0[b] for b in J_]); start = p.copy()
    heavy = np.array([{"hips": 0.25, "spine": 0.3, "chest": 0.25, "neck": 0.5, "thighL": 0.35, "thighR": 0.35, "armL": 0.45, "armR": 0.45}.get(b, 1.0) for b in J_])
    r = k * np.array([{"hips": 0.12, "spine": 0.12, "chest": 0.13, "neck": 0.07, "head": 0.09, "crown": 0.08, "armL": 0.09, "armR": 0.09, "foreL": 0.05, "foreR": 0.05, "handL": 0.035, "handR": 0.035, "thighL": 0.10, "thighR": 0.10, "shinL": 0.065, "shinR": 0.065, "footL": 0.06, "footR": 0.06}.get(b, 0.02) for b in J_])
    d = lambda a, b: np.linalg.norm(start[ix[a]] - start[ix[b]])
    stiff, soft, least = [], [], []
    low, high = ("hips", "spine", "thighL", "thighR"), ("chest", "neck", "armL", "armR")
    for g in (low, high):
        stiff += [(a, b, d(a, b), 1.0) for i, a in enumerate(g) for b in g[i + 1 :]]
    stiff += [("spine", "chest", d("spine", "chest"), 1.0), ("neck", "head", d("neck", "head"), 1.0), ("head", "crown", 0.20 * k, 1.0)]
    stiff += [(a, b, d(a, b), 0.22) for a in low for b in high if (a, b) != ("spine", "chest")]
    stiff += [("chest", "crown", d("chest", "crown"), 0.10)] + [("arm" + s, "crown", d("arm" + s, "crown"), 0.06) for s in "LR"]
    for s in "LR":
        stiff += [(a + s, b + s, d(a + s, b + s), 1.0) for a, b in (("arm", "fore"), ("fore", "hand"), ("thigh", "shin"), ("shin", "foot"), ("foot", "toe"))]
        stiff += [("shin" + s, "toe" + s, d("shin" + s, "toe" + s), 0.35)]
        soft += [("chest", "hand" + s), ("neck", "fore" + s), ("hips", "foot" + s), ("spine", "shin" + s), ("thighR" if s == "L" else "thighL", "foot" + s)]
        least += [("arm" + s, "hand" + s, 0.45 * (d("arm" + s, "fore" + s) + d("fore" + s, "hand" + s))), ("thigh" + s, "foot" + s, 0.50 * (d("thigh" + s, "shin" + s) + d("shin" + s, "foot" + s)))]
    least += [("footL", "footR", 0.22 * k), ("shinL", "shinR", 0.17 * k), ("handL", "chest", 0.20 * k), ("handR", "chest", 0.20 * k)]
    soft = [(a, b, d(a, b)) for a, b in soft]
    T = lambda rows: (np.array([ix[q[0]] for q in rows]), np.array([ix[q[1]] for q in rows]), np.array([q[2] for q in rows]))
    dt = 1 / fps / SUB
    push = np.asarray(push, float)
    share = np.array([{"crown": 1.05, "head": 1.05, "neck": 1.0, "chest": 1.0, "armL": 1.0, "armR": 1.0, "spine": 0.75, "hips": 0.55, "thighL": 0.5, "thighR": 0.5, "foreL": 0.6, "foreR": 0.6, "handL": 0.35, "handR": 0.35, "shinL": 0.2, "shinR": 0.2}.get(b, 0.0) for b in J_])
    side = unit(np.cross(push, [0, 1, 0]))
    v = share[:, None] * push + (turned * ((p - p[ix["chest"]]) @ side))[:, None] * unit(push)
    was = p - v * dt
    path, hit = [p.copy()], None
    for f in range(f0 + 1, n):
        for q in range(SUB):
            t = (f - f0 - 1 + q / SUB) / fps
            new = p + (p - was) * 0.9992 + np.array([0, -G * dt * dt, 0]); was, p = p, new
            hold = 0.10 * max(0.0, 1 - t / 0.55)
            for _ in range(14):
                for a, b, L, s in stiff:
                    a, b = ix[a], ix[b]; e = p[b] - p[a]; l = np.sqrt(e @ e); c = e * (s * (l - L) / l / (heavy[a] + heavy[b])); p[a] += c * heavy[a]; p[b] -= c * heavy[b]
                if hold:
                    for a, b, L in soft:
                        a, b = ix[a], ix[b]; e = p[b] - p[a]; l = np.sqrt(e @ e); c = e * (hold * (l - L) / l / (heavy[a] + heavy[b])); p[a] += c * heavy[a]; p[b] -= c * heavy[b]
                for a, b, L in least:
                    a, b = ix[a], ix[b]; e = p[b] - p[a]; l = np.sqrt(e @ e)
                    if l < L:
                        c = e * (0.5 * (l - L) / max(l, 1e-6) / (heavy[a] + heavy[b])); p[a] += c * heavy[a]; p[b] -= c * heavy[b]
                # knees bend forward only, elbows back only
                B_ = frame(p[ix["chest"]] - p[ix["hips"]], p[ix["thighR"]] - p[ix["thighL"]]); front = B_[:, 2] * np.sign(B_[:, 2] @ ahead_of(B_, start, ix, ahead))
                for s in "LR":
                    for a, m, b, w in (("thigh", "shin", "foot", 1.0), ("arm", "fore", "hand", -1.0)):
                        a, m, b = ix[a + s], ix[m + s], ix[b + s]; o = (p[m] - (p[a] + p[b]) / 2) @ front * w
                        if o < 0:
                            q_ = front * w * o * 0.12; p[m] -= q_ * heavy[m]; p[a] += q_ * heavy[a] * heavy[m] / (heavy[a] + heavy[b]); p[b] += q_ * heavy[b] * heavy[m] / (heavy[a] + heavy[b])
                N = ground.normal(p[:, 0], p[:, 2])
                deep = r - (p[:, 1] - ground(p[:, 0], p[:, 2])) * N[:, 1]; under = deep > 0
                p[under] += N[under] * deep[under, None]
            if under.any():  # no bounce, and the ground drags
                slip, N_ = p[under] - was[under], N[under]; into = (slip * N_).sum(-1, keepdims=True) * N_
                along = slip - into; go = np.linalg.norm(along, axis=-1, keepdims=True)
                was[under] = p[under] - along * 0.90 * np.maximum(0, 1 - 2.6 * G * dt * dt / np.maximum(go, 1e-9)) - into * 0.05
                if hit is None and (under[ix["chest"]] or under[ix["spine"]] or under[ix["hips"]]):
                    hit = (f, p[ix["chest"]].copy())
            if t > 1.6:
                was = p - (p - was) * 0.985
        path.append(p.copy())
    Q = np.array(path)
    ker = np.array([1, 2, 1]) / 4
    late = np.arange(len(Q)) > 3
    S_ = np.stack([np.convolve(np.pad(Q[:, a, b], 1, mode="edge"), ker, "valid") for a in range(Q.shape[1]) for b in range(3)], 1).reshape(Q.shape)
    Q[late] = S_[late]
    X = lambda b, i: Q[i, ix[b]]
    lo = lambda i: frame(X("chest", i) - X("hips", i), X("thighR", i) - X("thighL", i))
    up = lambda i: frame(X("neck", i) - X("spine", i), X("armR", i) - X("armL", i))
    L0, U0 = lo(0), up(0)
    fingers = {s: [b for b in names if b.endswith(s) and b[:-1] in ("knuck", "tips", "side", "thumb", "nail")] for s in "LR"}
    face = [b for b in names if b in ("jaw", "eyeL", "eyeR", "lidL", "lidR")]
    for i in range(len(Q)):
        f = f0 + i
        RL, RU = lo(i) @ L0.T, up(i) @ U0.T
        new = {}
        for b, R in (("hips", RL), ("spine", RL), ("chest", RU), ("neck", RU)):
            new[b] = (R, X(b, i))
        h0, h1 = X("crown", 0) - X("head", 0), X("crown", i) - X("head", i)
        new["head"] = (turn(RU @ h0, h1) @ RU, X("head", i))
        for s in "LR":
            for a, b, c, R in (("arm", "fore", "hand", RU), ("thigh", "shin", "foot", RL)):
                R1 = turn(R @ (X(b + s, 0) - X(a + s, 0)), X(b + s, i) - X(a + s, i)) @ R
                R2 = turn(R1 @ (X(c + s, 0) - X(b + s, 0)), X(c + s, i) - X(b + s, i)) @ R1
                new[a + s], new[b + s] = (R1, X(a + s, i)), (R2, X(b + s, i))
                new[c + s] = (R2 if c == "hand" else turn(R2 @ (X("toe" + s, 0) - X("foot" + s, 0)), X("toe" + s, i) - X("foot" + s, i)) @ R2, X(c + s, i))
        for b, (R, x) in new.items():
            J[f, at[b], :3, :3] = R @ A[at[b], :3, :3]; J[f, at[b], :3, 3] = x
        for b, m in [(b, "head") for b in face] + [(b, "hand" + s) for s in "LR" for b in fingers[s]]:
            J[f, at[b]] = J[f, at[m]] @ np.linalg.inv(A[at[m]]) @ A[at[b]]
    return J, hit


def ahead_of(B_, start, ix, ahead):
    """Which way the body faces now, from the way it faced when it was hit."""
    B0 = frame(start[ix["chest"]] - start[ix["hips"]], start[ix["thighR"]] - start[ix["thighL"]])
    return B_ @ (B0.T @ ahead)


def quat(R):
    """Rotation matrices to quaternions, w first."""
    m = R / np.linalg.norm(R, axis=-2, keepdims=True)
    t = np.stack([1 + m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2], 1 + m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2], 1 - m[..., 0, 0] + m[..., 1, 1] - m[..., 2, 2], 1 - m[..., 0, 0] - m[..., 1, 1] + m[..., 2, 2]], -1)
    a, b, c = m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1]
    d, e, f = m[..., 0, 1] + m[..., 1, 0], m[..., 0, 2] + m[..., 2, 0], m[..., 1, 2] + m[..., 2, 1]
    q = np.stack([np.stack([t[..., 0], a, b, c], -1), np.stack([a, t[..., 1], d, e], -1), np.stack([b, d, t[..., 2], f], -1), np.stack([c, e, f, t[..., 3]], -1)], -2)
    return unit(np.take_along_axis(q, t.argmax(-1)[..., None, None], -2)[..., 0, :])


def mats(q):
    w, x, y, z = np.moveaxis(q, -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1), np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1), np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def blend(A, B_, k, names):
    """From one way of moving to another. k: 0 to 1 for every frame. Hips travel, everything else keeps its length."""
    k = np.clip(k, 0, 1); k = (k * k * (3 - 2 * k))[:, None]
    parent = {"hips": None, "spine": "hips", "chest": "spine", "neck": "chest", "head": "neck", "jaw": "head", "eyeL": "head", "eyeR": "head", "lidL": "head", "lidR": "head"}
    for s in "LR":
        parent |= {"arm" + s: "chest", "fore" + s: "arm" + s, "hand" + s: "fore" + s, "knuck" + s: "hand" + s, "tips" + s: "knuck" + s, "side" + s: "hand" + s, "thumb" + s: "hand" + s, "nail" + s: "thumb" + s, "thigh" + s: "hips", "shin" + s: "thigh" + s, "foot" + s: "shin" + s}
    out, at = np.empty_like(A), {b: i for i, b in enumerate(names)}
    out[...] = np.eye(4)
    for b in sorted(names, key=lambda b: depth(b, parent)):
        i, q = at[b], at.get(parent.get(b))
        a, c = (A[:, i], B_[:, i]) if q is None else (np.linalg.inv(A[:, q]) @ A[:, i], np.linalg.inv(B_[:, q]) @ B_[:, i])
        qa, qc = quat(a[:, :3, :3]), quat(c[:, :3, :3])
        qc = np.where((qa * qc).sum(-1, keepdims=True) < 0, -qc, qc)
        size = np.linalg.norm(a[:, :3, :3], axis=1) * (1 - k) + np.linalg.norm(c[:, :3, :3], axis=1) * k
        m = np.broadcast_to(np.eye(4), a.shape).copy()
        m[:, :3, :3] = mats(unit(qa * (1 - k) + qc * k)) * size[:, None]; m[:, :3, 3] = a[:, :3, 3] * (1 - k) + c[:, :3, 3] * k
        out[:, i] = m if q is None else out[:, q] @ m
    return out


def depth(b, parent):
    d = 0
    while parent.get(b):
        b = parent[b]; d += 1
    return d


def moved(J, frm, to, a=0.0, y=0.0):
    """Everything turned by a (about the vertical) and carried from one spot on the ground to another."""
    c, s = np.cos(a), np.sin(a)
    m = np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1.0]])
    A, B_ = np.eye(4), np.eye(4); A[:3, 3] = [-frm[0], 0, -frm[1]]; B_[:3, 3] = [to[0], y, to[1]]
    return B_ @ m @ A @ J


class Take:
    """The recorded people of one shot, to read and to write back."""

    def __init__(self, take, data):
        self.who, self.data, self.spans = take["who"], data, []
        at = take["camera"]
        for w in self.who:
            nb = len(w["bones"]); self.spans.append((at, nb)); at += 1 + nb * 16 + (16 if w["prop"] else 0)

    def bones(self, i):
        a, nb = self.spans[i]
        return self.data[:, a + 1 : a + 1 + nb * 16].reshape(-1, nb, 4, 4).transpose(0, 1, 3, 2).copy()

    def write(self, i, J, show=1.0):
        a, nb = self.spans[i]
        self.data[:, a + 1 : a + 1 + nb * 16] = J.transpose(0, 1, 3, 2).reshape(len(J), -1)
        self.data[:, a] = show


def other(shot):
    t = json.loads((RAW / shot / "take.json").read_text())
    return Take(t, np.fromfile(RAW / shot / "take.f32", np.float32).reshape(t["frames"], -1).astype(float))


def facing(J, names, f=0):
    """Compass turn of a body, from its shoulders and hips."""
    X = lambda b: J[f, names.index(b), :3, 3]
    a = np.cross(X("neck") - X("hips"), X("armR") - X("armL")); e = J[f, names.index("eyeL"), :3, 3] - J[f, names.index("head"), :3, 3]
    a = a if a @ e > 0 else -a
    return np.arctan2(a[0], a[2])


hold = lambda J, i: J[np.clip(i, 0, len(J) - 1)]


def strike(T, shot):
    """Steve runs in and hits once. The Red King goes down."""
    S, K, n = T.bones(0), T.bones(1), len(T.data)
    sn, kn = T.who[0]["bones"], T.who[1]["bones"]
    h = lambda J, b, f: J[f, b, :3, 3]
    end, king = h(S, sn.index("hips"), 60)[[0, 2]], h(K, kn.index("hips"), 30)[[0, 2]]
    g = Ground(shot, king)
    d = unit(king - end); near = king - d * 1.22
    # the run ends an arm's length from him, not three steps away
    x = S[:, sn.index("hips")][:, [0, 2], 3]; go = near - end
    S[:, :, 0, 3] += go[0]; S[:, :, 2, 3] += go[1]; S[:, :, 1, 3] += (g(x[:, 0] + go[0], x[:, 1] + go[1]) - g(x[:, 0], x[:, 1]))[:, None]
    # the blow comes from the last fight, where he has it recorded
    o = other("two_steves_last_fight"); F = o.bones(3)
    spot = F[:, sn.index("hips"), [0, 2], 3].mean(0); aim = np.arctan2(*d)
    foot = lambda J, f: min(J[f, sn.index("footL"), 1, 3], J[f, sn.index("footR"), 1, 3])
    hit = 33
    P = hold(F, np.arange(n) - hit + 12)
    P = moved(P, spot, near, aim - facing(F, sn, 30) - 0.15)
    P[:, :, 1, 3] += foot(S, 60) - foot(P, hit)
    f = np.arange(n)
    J = blend(S, P, (f - 22) / 7, sn)
    J = blend(J, hold(S, np.maximum(f, 60)), (f - (hit + 9)) / 16, sn)
    T.write(0, J)
    K2, land = limp(K, kn, hit, np.array([2.2, 0.1, -1.0]), g, turned=0.5)  # back and to the side, onto the path: the edge of the cliff is close
    T.write(1, K2)
    return [land]


def last(T, shot):
    """The two men who are both Steve Rogers. One stays down."""
    n, i, j = len(T.data), 3, 6
    A, B_ = T.bones(i), T.bones(j); names = T.who[i]["bones"]
    pa, pb = (J[:, names.index("hips"), [0, 2], 3].mean(0) for J in (A, B_))
    d = unit(pb - pa); mid = (pa + pb) / 2; g = Ground(shot, mid)
    qa, qb = mid - d * 0.44, mid + d * 0.44
    lift = lambda p, q: float(g(*q) - g(*p))
    A = moved(A, pa, qa, 0, lift(pa, qa)); B_ = moved(B_, pb, qb, 0, lift(pb, qb))
    hit, f = 48, np.arange(n)
    o = other("offer_strike"); I = hold(o.bones(0), np.full(n, 80) + (f % 30))
    I = moved(I, I[0, names.index("hips"), [0, 2], 3], qa, facing(A, names, 0) - facing(I, names, 0))
    I[:, :, 1, 3] += min(A[0, names.index("footL"), 1, 3], A[0, names.index("footR"), 1, 3]) - min(I[0, names.index("footL"), 1, 3], I[0, names.index("footR"), 1, 3])
    T.write(i, blend(A, I, (f - hit - 8) / 18, names))
    B2, land = limp(B_, names, hit, np.array([d[0] * 2.7, 0.7, d[1] * 2.7]), g, turned=-0.8)
    T.write(j, B2)
    return [land]


SWAP = 74


def change(T, shot):
    """Doc Green becomes a man. He sinks as the green light grows, smoke hides him, and when it clears the man stands there."""
    n, D, S = len(T.data), T.bones(0), T.bones(1); f = np.arange(n)
    dn = T.who[0]["bones"]; spot = D[:, dn.index("hips"), :3, 3].mean(0); low = np.minimum(D[:, dn.index("footL"), 1, 3], D[:, dn.index("footR"), 1, 3])
    k = np.clip((f - 42) / (SWAP - 42), 0, 1); k = 1 - 0.20 * k * k * (3 - 2 * k)
    m = np.zeros((n, 4, 4)); m[:, [0, 1, 2], [0, 1, 2]] = k[:, None]; m[:, 3, 3] = 1; m[:, 0, 3] = spot[0] * (1 - k); m[:, 2, 3] = spot[2] * (1 - k); m[:, 1, 3] = low * (1 - k)
    T.write(0, m[:, None] @ D, (f < SWAP).astype(float)); T.write(1, S, (f >= SWAP).astype(float))
    return []


ACTS = {"offer_strike": strike, "two_steves_last_fight": last, "two_steves_change": change}


def play(shot, take, data):
    """Changes the recorded bones of this shot. Returns where and when bodies land, for the dust."""
    act = ACTS.get(shot.removesuffix("_tall"))
    return [x for x in act(Take(take, data), shot) if x] if act else []


def dust(landed, take, data):
    """A little dust where a body comes down: low, thin, the colour of the ground, and lit as the ground is. Runs inside Blender."""
    from worlds.shield import clouds
    if take["name"] == "two_steves/change":
        import bpy
        fps = take["fps"]
        x, y, z = other("two_steves_change").bones(0)[45, take["who"][0]["bones"].index("hips"), :3, 3]; y -= 1.12
        eye = data[SWAP, :16].reshape(4, 4).T[:3, 3]; to = unit((eye - [x, y, z]) * [1, 0, 1]); side = np.array([to[2], 0, -to[0]])
        rng = np.random.default_rng(4)
        def around(n, near, far, size, lo, hi, first, last_):
            h = rng.permutation(np.linspace(lo, hi, n)); w = rng.uniform(-0.42, 0.42, n); d = rng.uniform(near, far, n)
            return [(*(np.array([x, y, z]) + to * d[i] + side * w[i] + [0, h[i], 0]), rng.uniform(*size), first + (last_ - first) * i / n, 0.75) for i in range(n)]
        clouds(around(10, -0.6, -0.1, (0.8, 1.2), 0.0, 1.7, 1.5, 2.5), take["frames"], fps, data, (0.10, 0.26, 0.13), rise=0.30, thin=(y, y + 0.35), last=3.2, most=0.75)
        clouds(around(18, 0.5, 1.0, (0.75, 1.15), 0.0, 1.9, 1.75, 2.75), take["frames"], fps, data, (0.185, 0.19, 0.135), rise=0.22, thin=(y - 0.05, y + 0.25), last=2.7, most=0.96)
        li = bpy.data.lights.new("change", "POINT"); li.color = (0.22, 1.0, 0.36); li.shadow_soft_size = 0.35
        o = bpy.data.objects.new("change", li); o.location = (x + to[0] * 0.75, -(z + to[2] * 0.75), y + 1.0); bpy.context.collection.objects.link(o)
        for f, e in ((36, 0), (60, 90), (SWAP, 260), (SWAP + 14, 90), (SWAP + 36, 0)):
            li.energy = e; li.keyframe_insert("energy", frame=f)
    if not landed:
        return
    fps, spots, rng = take["fps"], [], np.random.default_rng(5)
    for f, p in landed:
        for i in range(7):
            a = i * 0.9 + rng.uniform(-0.3, 0.3)
            spots.append((p[0] + np.sin(a) * 0.6, p[1] - 0.34, p[2] + np.cos(a) * 0.6, rng.uniform(0.40, 0.70), (f - 1) / fps + rng.uniform(0, 0.08), rng.uniform(0.8, 1.2)))
    low = landed[0][1][1] - 0.26
    shade = 0.26 if take["name"] == "two_steves/last_fight" else 0.8  # that yard lies in the shadow of the wall
    colour = tuple(shade * np.array(take.get("gel") or [1, 1, 1]) * [1.0, 0.68, 0.50])
    clouds(spots, take["frames"], fps, data, colour, rise=0.04, thin=(low, low + 0.40), last=1.7, most=0.34)
