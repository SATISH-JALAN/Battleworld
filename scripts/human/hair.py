"""Long hair, combed: every lock grows from the scalp, follows the skull away from a parting (or back from the brow), falls past the cheeks and is cut at one height.
Measures are those of the plain head (see tailor.py): chin 6.27, eyes 7.29, crown 8.45, shoulders 5.3."""
import numpy as np
from scipy.spatial import cKDTree

import body as b
import people as pe
from skin import step


def comb(real, count=2200, to=5.3, part=0.18, back=False, wide=0.12, thick=0.17, loose=0.10, wave=0.0, curl=0.0, tuck=0.0, pieces=11, clear=0.025, seed=1, n=6, thin=0.55, uneven=0.22, face=0.0, cap=99.0, only=None, pale=None):
    """to: the height where it ends. part: how far off the middle the parting lies. back: no parting, combed back from the brow. thick: how far the outer locks lie off the head.
    wave: slow bends, curl: how the ends turn in, tuck: 1 behind the ears, face: how far front locks may come in over the cheek. cap: the longest a lock may be, for the short hair under the long. pale: where the grey clump of the picture is used."""
    S, R, F = real
    head = R[:, 1] > 5.0; A, *_ = np.linalg.lstsq(np.column_stack([R[head], np.ones(head.sum())]), S[head], rcond=None); left = S - np.column_stack([R, np.ones(len(R))]) @ A
    N, skin, rng = b.normals(R, F), cKDTree(R), np.random.default_rng(seed)
    w = np.clip(pe.HAIR(R), 0, None)
    a = np.linalg.norm(np.cross(R[F[:, 2]] - R[F[:, 0]], R[F[:, 3 % F.shape[1]]] - R[F[:, 1]]), axis=1); a = sum(np.bincount(F[:, k], a, len(R)) for k in range(F.shape[1])); w = w * a
    if only is not None:
        w = w * only(R)
    edge = np.array([pe.inland(r) for r in R[w > 0]]); e_ = np.ones(len(R)); e_[w > 0] = edge; w = w * (1 + 2.0 * (1 - e_)) * (1 + 0.9 * step(7.9, 8.3, R[:, 1])) * (1 + (1.6 * np.exp(-((R[:, 0] - part) / 0.10) ** 2) * (R[:, 1] > 7.9) if not back else 0))
    root = rng.choice(len(R), count, p=w / w.sum()); r = R[root]
    s = np.where(r[:, 0] + rng.normal(0, 0.02, count) > part, 1.0, -1.0) if not back else np.where(r[:, 0] > 0, 1.0, -1.0)
    over = np.clip(step(7.0, 8.4, r[:, 1]) * 0.75 + 0.35 * rng.uniform(0, 1, count), 0, 1); lie = clear + thick * over * step(8.75, 7.9, r[:, 1] + 0.35 * over)  # locks from the top lie over those from below
    lie = np.maximum(lie, clear + 0.70 * thick * over)
    end = to + uneven * (rng.uniform(-1, 1, count) + 1.6 * (rng.random(count) < 0.12)) * 1.0 + 0.9 * (1 - over) * 0.35
    p, d = r - N[root] * 0.02, None; h, path, done = 0.11, [r - N[root] * 0.02], np.zeros(count, bool); ph = rng.uniform(0, 6.28, count)
    for i in range(int((9.2 - to) / h * 1.35)):
        x, y, z = p.T; top = step(7.55, 8.05, y); front = step(0.35, 0.85, z)
        if back:
            up = np.column_stack([x * 0.35, 0.05 * np.ones(count), -np.ones(count)]); down = np.column_stack([-0.03 * x, -np.ones(count), np.where(z > 0.0, -0.75, -0.04)])
        else:
            up = np.column_stack([s * (0.30 + 0.70 * step(-0.65, 0.15, z)), -0.05 - 0.3 * (1 - front), -0.28 * front - 0.45 * step(0.3, -0.3, z)]); down = np.column_stack([s * 0.10 * (np.abs(x) < 0.85), -np.ones(count), -0.20 * front + 0.03 * (z < -0.4)])
        g = up * top[:, None] + down * (1 - top[:, None])
        if wave:
            g = g + wave * np.column_stack([np.sin(i * h * 3.2 + ph), 0 * ph, np.cos(i * h * 2.7 + ph)]) * (1 - top[:, None])
        if curl:
            g = g - curl * np.column_stack([np.sign(x), 0 * x, 0.6 * np.sign(z - 0.1)]) * step(end + 0.8, end, y)[:, None]
        g = b.unit(g + rng.normal(0, loose, (count, 3)))
        d = b.unit(g + 0.4 * N[root]) if d is None else b.unit(0.62 * d + 0.38 * g)
        q = p + d * h
        for _ in range(2):  # never through the skin, nor over the face
            j = skin.query(q)[1]; deep = lie - ((q - R[j]) * N[j]).sum(1); push = (deep > 0) & (deep < 1.2) & (q[:, 1] > 5.6); q = q + N[j] * (np.minimum(deep, h) * push + np.maximum(deep, -h * 0.8) * (deep < 0) * step(7.15, 7.65, q[:, 1]))[:, None]  # and close to the skull until it is past the widest part
            low = np.interp(q[:, 1], [5.6, 6.2, 6.6, 7.2, 7.6, 7.95, 8.15], [0.42, 0.62, 0.76, 0.84, 0.80, 0.55, 0.0]) - face * step(7.9, 7.2, q[:, 1])
            if tuck or back:
                far = q[:, 2] - np.interp(q[:, 1], [6.9, 7.4, 7.9, 8.1], [-0.05, 0.05, 0.30, 2.0]); q[:, 2] -= np.where(q[:, 1] < 8.1, np.clip(far, 0, h * 1.5), 0) * (tuck or 1.0)
            inside = (q[:, 2] > 0.42) & (np.abs(q[:, 0]) < low) & (q[:, 1] < 8.15); q[:, 0] = np.where(inside, np.where(s > 0, 1, -1) * np.minimum(np.abs(q[:, 0]) + h * 0.8, low), q[:, 0])
        d = np.where(done[:, None], d, b.unit(0.5 * d + 0.5 * b.unit(q - p + 1e-9))); q = np.where(done[:, None], p, q); done |= (q[:, 1] < end) | (i * h > cap * (0.75 + 0.5 * rng.random(count) * 0 + 0.25 * over)); p = q; path.append(p)
    C = np.array(path).transpose(1, 0, 2); t_ = np.concatenate([np.zeros((count, 1)), np.linalg.norm(np.diff(C, axis=1), axis=2).cumsum(1)], 1); long_ = np.maximum(t_[:, -1:], 0.05); u = np.linspace(0, 1, pieces + 1)
    G = np.stack([np.stack([np.interp(u, t_[k] / long_[k], C[k, :, c]) for c in range(3)], -1) for k in range(count)])  # locks x points x 3
    for _ in range(2):
        G[:, 1:-1] = 0.25 * G[:, :-2] + 0.5 * G[:, 1:-1] + 0.25 * G[:, 2:]
    flat = G.reshape(-1, 3); j = skin.query(flat)[1]; want = np.repeat(lie, pieces + 1) * np.tile(step(-0.02, 0.30, u), count) + 0.012; deep = want - ((flat - R[j]) * N[j]).sum(1); flat = flat + N[j] * (np.maximum(deep, 0) * (deep < 0.5) * (flat[:, 1] > 6.6))[:, None]; G = flat.reshape(G.shape)
    near = skin.query(flat, k=60)[1]; M = b.unit(N[near].mean(1)); y = flat[:, 1]
    out = b.unit(np.column_stack([flat[:, 0], np.full(len(flat), 0.10), flat[:, 2] - 0.05])); k = step(7.7, 7.0, y)[:, None]; M = b.unit(M * (1 - k) + out * k)  # hanging hair is lit from outside, not like the neck behind it
    D = np.gradient(G, axis=1).reshape(-1, 3); side = b.unit(np.cross(D, M)); turn = np.repeat(rng.normal(0, 0.30, count), pieces + 1)[:, None]; side = b.unit(side * np.cos(turn) + M * np.sin(turn))
    size = np.repeat(wide * rng.uniform(0.6, 1.25, count) * (0.45 + 0.55 * e_[root]), pieces + 1) * (1 - thin * np.tile(u, count) ** 1.6); side = side * size[:, None] / 2
    P = np.stack([flat - side, flat + side], 1).reshape(-1, 3); T = np.zeros((len(P), 2)); c = np.repeat(rng.integers(0, n, count) if pale is None else np.array([n - 1 if pale(q) and rng.random() < 0.85 else rng.integers(0, n - 1) for q in r]), (pieces + 1) * 2); T[:, 0] = (c + np.tile([0.02, 0.98], len(flat))) / n; r0 = np.repeat(rng.uniform(0.72, 0.97, count) if thick > 0.04 else np.full(count, 0.75), (pieces + 1) * 2); T[:, 1] = r0 - (r0 - 0.15) * np.repeat(np.tile(u, count), 2)  # hair by hair at the root, so that no lock begins with a straight edge
    o = (np.arange(count)[:, None] * (pieces + 1) + np.arange(pieces)).ravel() * 2; Q = np.stack([o, o + 1, o + 3, o + 2], 1); M2 = np.repeat(M, 2, 0)
    flip = (np.cross(P[Q[:, 1]] - P[Q[:, 0]], P[Q[:, 3]] - P[Q[:, 0]]) * M2[Q[:, 0]]).sum(1) < 0; Q[flip] = Q[flip][:, ::-1]
    own = b.unit(b.normals(P, Q)); W = np.column_stack([P, np.ones(len(P))]) @ A + left[skin.query(P, k=8)[1]].mean(1)
    return W, T, Q, b.unit(M2 + 0.22 * own)
