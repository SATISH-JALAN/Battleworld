"""Cuts clothes and armour to a body. Each piece starts as part of the skin itself, or as a flat sheet, so it always fits.

wear.py (in Blender) then lets the cloth fall, gives hard pieces their thickness and works out soft shadows.
Places are given on the plain mesh in decimetres: waist about y 1.6, knee -3.9, ankle -7.2, elbow at x 3.1.
"""
import json

import numpy as np

import body as b
from skin import noise, step


def welded(V, F):
    """Drops unused points."""
    u, i = np.unique(F.ravel(), return_inverse=True)
    return u, i.reshape(F.shape)


class Wardrobe:
    def __init__(self, S, R, levels, scale):
        """S: finished skin in metres, R: the same points on the plain mesh, levels: quads at each fineness."""
        self.S, self.R, self.levels, self.k = S, R, levels, scale  # scale: metres per plain-mesh decimetre, on this body
        self.pieces, self.over = [], {}

    rim = False  # True: open edges are smoothed only along themselves, so belts keep their height and rims run clean

    def patch(self, name, keep, off, level=1, ease=10, on=None, snug=None, bridge=None, free=False, turns=260, rims=24, **how):
        """A piece of the skin, lifted off by `off` (decimetres of the plain mesh; a number or a rule) and smoothed."""
        if on:  # a smoother stand-in for the skin, such as a stocking without toes
            S, R, F = self.over[on]
        else:
            F = self.levels[level]
            n = int(F.max()) + 1
            S, R = self.S[:n], self.R[:n]
        N = b.normals(S, F)
        K = keep(R)
        F = F[K[F].min(1) > 0.5] if K.dtype != bool else F[K[F].all(1)]
        u, Q = welded(S, F)
        o = off(R[u]) if callable(off) else np.full(len(u), off)
        V = S[u] + N[u] * (o * self.k)[:, None]
        E, _ = b.edges(Q)
        d = np.bincount(E.ravel(), minlength=len(V))[:, None]
        edge = None
        if self.rim:
            h = np.sort(np.concatenate([Q[:, [i, (i + 1) % Q.shape[1]]] for i in range(Q.shape[1])]), 1); h = h[h[:, 0] != h[:, 1]]
            h, times = np.unique(h, axis=0, return_counts=True); B = h[times == 1]
            de = np.bincount(B.ravel(), minlength=len(V))[:, None]; edge = de[:, 0] > 0
        far = None if bridge is None else bridge(R[u])[:, None]
        if snug:
            from scipy.spatial import cKDTree
            tree = cKDTree(S)
        for turn in range(ease + (turns if bridge else 0)):  # cloth and leather bridge the hollows skin runs into
            m = np.zeros_like(V)
            np.add.at(m, E[:, 0], V[E[:, 1]])
            np.add.at(m, E[:, 1], V[E[:, 0]])
            W = V + (m / d - V) * (0.6 if turn < ease else 0.6 * far)
            if edge is not None and edge.any():
                m = np.zeros_like(V); np.add.at(m, B[:, 0], V[B[:, 1]]); np.add.at(m, B[:, 1], V[B[:, 0]])
                W[edge] = V[edge] + (m[edge] / de[edge] - V[edge]) * (0.5 if turn < rims else 0.0)
            if not snug:
                out = ((W - S[u]) * N[u]).sum(1)
                W += N[u] * np.maximum(o * self.k * 0.8 - out, 0)[:, None] * (1 - np.minimum(far * 2, 1) if free else 1.0)
            if snug:  # tight things lie on whatever skin they have slid over
                j = tree.query(W)[1]
                out = ((W - S[j]) * N[j]).sum(1)
                W += N[j] * (np.clip(out, o * self.k * 0.8, o * self.k * snug) - out)[:, None]
            V = W
        self.pieces.append(dict(name=name, V=V, F=Q, R=R[u], **how))
        return self.pieces[-1]

    def sheet(self, name, P, wrap=False, **how):
        """A flat sheet given as a grid of points, rows by columns."""
        r, c = P.shape[:2]
        i = np.arange(r * c).reshape(r, c)
        j = np.roll(i, -1, 1) if wrap else i[:, 1:]
        a = i if wrap else i[:, :-1]
        Q = np.stack([a[:-1], j[:-1], j[1:], a[1:]], -1).reshape(-1, 4)
        if "cut" in how:
            keep = how.pop("cut")
            g = np.stack(np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, r)), -1).reshape(-1, 2)
            Q = Q[keep(g)[Q].all(1)]
        V = P.reshape(-1, 3)
        u, Q = welded(V, Q)
        g = np.stack(np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, r)), -1).reshape(-1, 2)[u]
        # hanging cloth is seen from inside too, so it keeps both of its sides
        self.pieces.append(dict(name=name, both=True, V=V[u], F=Q, R=np.column_stack([g, np.zeros(len(g))]), **how))
        return self.pieces[-1]

    def solid(self, name, V, F, **how):
        """A ready-made shape, such as a buckle or a claw."""
        self.pieces.append(dict(name=name, V=np.asarray(V, float), F=np.asarray(F), R=np.asarray(V, float), **how))
        return self.pieces[-1]

    def save(self, path):
        out, info = {}, []
        F = self.levels[1]
        n = int(F.max()) + 1
        out["BV"], out["BF"] = self.S[:n].astype(np.float32), F.astype(np.int32)
        for i, p in enumerate(self.pieces):
            out[f"V{i}"], out[f"F{i}"], out[f"R{i}"] = p["V"].astype(np.float32), p["F"].astype(np.int32), p["R"].astype(np.float32)
            if "pin" in p:
                out[f"P{i}"] = np.asarray(p["pin"], np.float32)
            info.append({k: v for k, v in p.items() if k not in ("V", "F", "R", "pin", "paint", "weight", "depth")})
        np.savez(path, info=json.dumps(info), **out)


def rag(R, f=2.4, seed=5, tall=0.35):
    """Uneven torn edge: long tears, short nibbles."""
    return noise(R * [1, tall, 1], f, seed, 3) * 1.5 + noise(R * [1, tall, 1], f * 4.5, seed + 1, 2) * 0.45


# ---------------------------------------------------------------- painting

def hollows(V, F, turns=6):
    """How sunken each point is compared with its surroundings, about -1 to 1."""
    E, _ = b.edges(F)
    d = np.maximum(np.bincount(E.ravel(), minlength=len(V)), 1)[:, None]
    N = b.normals(V, F)
    P = V
    for _ in range(turns):
        m = np.zeros_like(P)
        np.add.at(m, E[:, 0], P[E[:, 1]])
        np.add.at(m, E[:, 1], P[E[:, 0]])
        P = m / d
    h = ((P - V) * N).sum(1)
    return np.clip(h / (np.percentile(np.abs(h), 92) + 1e-9), -1, 1)


mix = lambda a, c, t: a + (c - a) * np.asarray(t)[:, None]


def cloth(col, worn="#8a7a62", dirt="#6b4a35", soak=0.5):
    from finish import hexc

    def f(V, F, R, ao):
        c = hollows(V, F)
        n1, n2, n3 = noise(V, 5.0, 61, 4), noise(V, 26.0, 62, 3), noise(V, 140.0, 63, 2)
        C = np.tile(hexc(col), (len(V), 1)) * (1 + n2 * 0.7 + n3 * 0.5 + n1 * 0.5)[:, None].clip(0.35, 1.8)
        C = mix(C, hexc(worn), np.clip(-c * 0.55 + n2 * 0.8, 0, 0.55))
        z = V[:, 2] / max(1e-6, V[:, 2].max())
        C = mix(C, hexc(dirt) * (1 + n2)[:, None].clip(0.6, 1.4), np.clip((0.55 - z) * 0.9 + n1 * 1.5, 0, 1) * soak)
        C = C * (0.55 + 0.45 * ao)[:, None] * (1 - 0.35 * np.clip(c, 0, 1))[:, None]
        return C, np.clip(0.90 + n3 * 0.2, 0.7, 1), np.zeros(len(V))
    return f


def leather(col, worn="#5c4029", shine=0.52, stitch=False):
    from finish import hexc

    def f(V, F, R, ao):
        c = hollows(V, F)
        n1, n2, n3 = noise(V, 7.0, 71, 4), noise(V, 34.0, 72, 3), noise(V, 120.0, 73, 2)
        C = np.tile(hexc(col), (len(V), 1)) * (1 + n1 * 0.7 + n2 * 0.5)[:, None].clip(0.4, 1.7)
        w = np.clip(-c * 1.1 - 0.25 + n2 * 1.1, 0, 0.8)
        C = mix(C, hexc(worn), w)
        if stitch:  # a line of pale thread near both edges, and rubbed rims
            e = np.abs(R[:, 0])
            C = mix(C, hexc(worn), step(0.90, 1.0, e) * 0.6)
            C = C * (1 - 0.45 * np.exp(-(((e - 0.74) / 0.07) ** 2)))[:, None]
            C = mix(C, hexc("#a98d62"), np.exp(-(((e - 0.74) / 0.045) ** 2)) * step(-0.1, 0.35, np.sin(R[:, 1] * 11)) * 0.75)
        C = C * (0.45 + 0.55 * ao)[:, None] * (1 - 0.45 * np.clip(c, 0, 1))[:, None]
        return C, np.clip(shine + n3 * 0.3 + w * 0.15 - n1 * 0.1, 0.25, 0.95), np.zeros(len(V))
    return f


def metal(col, dark="#241c14", rust="#6b3a20", shine=0.46, rusty=0.3):
    from finish import hexc

    def f(V, F, R, ao):
        c = hollows(V, F)
        n1, n2, n3 = noise(V, 9.0, 81, 4), noise(V, 40.0, 82, 3), noise(V, 160.0, 83, 2)
        C = np.tile(hexc(col), (len(V), 1)) * (1 + n2 * 0.4)[:, None]
        t = np.clip(c * 1.2 + n1 * 1.4 - 0.05, 0, 1)
        C = mix(C, hexc(dark), t * 0.85)
        r = np.clip(n1 * 1.8 + n2 * 0.8 - 0.25, 0, 1) * rusty * 2
        C = mix(C, hexc(rust), np.clip(r, 0, 1))
        C = C * (0.5 + 0.5 * ao)[:, None]
        return C, np.clip(shine + n3 * 0.25 + t * 0.25 + r * 0.4, 0.15, 0.95), np.where(r > 0.5, 0.0, 1.0)
    return f


def bone(col="#cdbf9a", dark="#4a3826"):
    from finish import hexc

    def f(V, F, R, ao):
        c = hollows(V, F)
        n1, n2 = noise(V, 12.0, 91, 4), noise(V, 60.0, 92, 3)
        C = mix(np.tile(hexc(col), (len(V), 1)), hexc(dark), np.clip(c * 0.8 + n1 * 1.2 + n2 * 0.5 + (1 - ao) * 0.8, 0, 0.9))
        return C, np.clip(0.42 + n2 * 0.4, 0.25, 0.8), np.zeros(len(V))
    return f


def fur(col, tip="#8a765a"):
    from finish import hexc

    def f(V, F, R, ao):
        n1, n2 = noise(V, 14.0, 95, 4), noise(V * [1, 1, 0.35], 90.0, 96, 3)
        C = mix(np.tile(hexc(col), (len(V), 1)), hexc(tip), np.clip(0.3 + n1 + n2 * 1.6, 0, 1))
        return C * (0.5 + 0.5 * ao)[:, None], np.full(len(V), 0.95), np.zeros(len(V))
    return f
