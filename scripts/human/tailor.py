"""Costume parts shared by the people of the main story (saga.py): fitted suits with painted panels, armour, masks, helmets,
hoods, cloaks, collars. All shapes are worked out here from the body they sit on; nothing is traced or taken from another model.

Places are on the plain mesh, in decimetres: chin 6.3, eyes 7.28, crown 8.45, neck 5.9, shoulder 5.3, waist 1.6, crotch -0.6,
knee -3.7, ankle -7.4, sole -8.2; x to the left, z to the front. Colours never include an emblem or a letter.
"""
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.spatial import cKDTree

import body as b
import people as pe
import wardrobe as wd
from skin import noise, step

unit = b.unit


def hexc(c):
    from finish import hexc as f
    return f(c)


# ---------------------------------------------------------------- bodies

def figure(sex="male", ages=None, muscle=0.0, weight=0.0, height=0.0, ideal=0.0, cup=0.0, firm=0.3, kind="caucasian"):
    """MakeHuman's whole-body controls for a man, a woman or a child. ages: how much of baby, child, young, old."""
    out = {}
    both = lambda k, lo, mid, hi: {lo: max(0, -k), mid: 1 - abs(k), hi: max(0, k)}
    m, w = both(muscle, "minmuscle", "averagemuscle", "maxmuscle"), both(weight, "minweight", "averageweight", "maxweight")
    add = lambda n, k: out.__setitem__(n, out.get(n, 0) + k)
    for age, a in (ages or {"young": 1.0}).items():
        add(f"macrodetails/{kind}-{sex}-{age}", a)
        for mk, x in m.items():
            for wk, y in w.items():
                q = a * x * y
                if q < 1e-3:
                    continue
                add(f"macrodetails/universal-{sex}-{age}-{mk}-{wk}", q)
                if height:
                    add(f"macrodetails/height/{sex}-{age}-{mk}-{wk}-{'max' if height > 0 else 'min'}height", q * abs(height))
                if ideal:
                    add(f"macrodetails/proportions/{sex}-{age}-{mk}-{wk}-{'ideal' if ideal > 0 else 'uncommon'}proportions", q * abs(ideal))
                if sex == "female" and age != "baby":
                    for ck, c in both(cup, "mincup", "averagecup", "maxcup").items():
                        for fk, f in both(firm, "minfirmness", "averagefirmness", "maxfirmness").items():
                            if q * c * f > 1e-3 and not (ck == "averagecup" and fk == "averagefirmness"):
                                add(f"breast/{sex}-{age}-{mk}-{wk}-{ck}-{fk}", q * c * f)
    return out


J = lambda n: b.base()[0][b.cubes()[n]].mean(0)


def reach(R):
    """How far down the arm: 0 on the trunk, 0 to 1 the upper arm, 1 to 2 the forearm, more on the hand."""
    P = np.column_stack([np.abs(R[:, 0]), R[:, 1:]])
    a, e, h = J("joint-l-shoulder"), J("joint-l-elbow"), J("joint-l-hand")
    t1, t2 = ((P - a) @ (e - a)) / ((e - a) @ (e - a)), ((P - e) @ (h - e)) / ((h - e) @ (h - e))
    out = np.where(t2 > 0, 1 + t2, np.clip(t1, 0, 1))
    trunk = (P[:, 0] < 1.55) | (P[:, 1] < 1.0) & (P[:, 0] < 2.6)
    return np.where(trunk, 0, out)


ang = lambda R, c=0.1: np.arctan2(R[:, 0], R[:, 2] - c)  # 0 in front, pi behind
soft = lambda d, w=0.02: step(w, -w, d)                   # 1 inside, 0 outside, with a narrow edge
band = lambda v, lo, hi, w=0.02: step(lo - w, lo + w, v) * step(hi + w, hi - w, v)


def zones(rule, vary=0.22, weave=0.10, fade=0.0, wear="#000000"):
    """Paint by place: rule(R) gives (mask, colour, roughness, metal) from the bottom layer up."""
    def f(V, F, R, ao):
        c = wd.hollows(V, F)
        n1, n2, n3 = noise(V, 5.0, 61, 4), noise(V, 26.0, 62, 3), noise(V, 140.0, 63, 2)
        C, r, m = np.zeros((len(V), 3)), np.full(len(V), 0.7), np.zeros(len(V))
        for mask, col, rough, metal in rule(R):
            k = np.broadcast_to(np.asarray(mask, float), len(V))
            C, r, m = wd.mix(C, hexc(col), k), r * (1 - k) + rough * k, m * (1 - k) + metal * k
        C = C * (1 + n1 * vary + n2 * vary * 0.8 + n3 * weave)[:, None].clip(0.5, 1.5)
        C = C * (1 - 0.30 * np.clip(c, 0, 1) + 0.16 * np.clip(-c, 0, 1))[:, None] * (0.45 + 0.55 * ao)[:, None]
        if fade:
            C = wd.mix(C, hexc(wear), np.clip(n1 * 1.4 + n2 - 0.1, 0, 1) * fade)
        return C, np.clip(r + n2 * 0.12 + n3 * 0.10, 0.12, 1), m
    return f


# ---------------------------------------------------------------- fitted clothes

def folds(R, k=1.0):
    """Where tight cloth creases: waist, crotch, inside of elbows, backs of knees, armpits."""
    t, y, x = reach(R), R[:, 1], np.abs(R[:, 0])
    where = 0.9 * np.exp(-((y - 1.5) / 0.7) ** 2) * (x < 2) + 1.0 * np.exp(-((y + 0.7) / 0.6) ** 2) + 0.9 * np.exp(-((y + 3.8) / 0.5) ** 2) + 1.0 * np.exp(-((t - 1.0) / 0.16) ** 2) * (t > 0.3) + 0.7 * np.exp(-((y - 4.4) / 0.4) ** 2 - ((x - 1.5) / 0.35) ** 2) + 0.5 * np.exp(-((y + 6.9) / 0.4) ** 2)
    n = noise(R * [0.55, 1.6, 0.55], 2.6, 71, 3) * 3
    ridge = 1 - np.abs(np.clip(n * 1.8, -1, 1))
    return k * np.clip(where, 0, 1.2) * ridge**2


def suit(w, paint, top=5.98, low=-7.6, arm=1.93, off=0.035, crease=0.075, name="suit", tris=9000, spot="cloth", on="skin", dip=0.0, cut=None, ease=12, thick=0.004):
    """Cloth drawn tight over the whole body. on: skin shows every muscle, tights are smoother. dip: how deep the neckline goes in front."""
    def keep(R):
        neck = top - dip * step(0.9, 0.0, np.abs(R[:, 0])) * (R[:, 2] > 0.1)
        k = (R[:, 1] < neck) & (R[:, 1] > low) & (reach(R) < arm)
        return k & ~cut(R) if cut else k
    hips = lambda R: step(-2.3, -1.3, R[:, 1]) * step(1.7, 1.1, R[:, 1]) * (reach(R) < 0.02)  # cloth hangs straight over the hips and seat
    return w.patch(name, keep, lambda R: off + crease * folds(R), on=None if on == "skin" else on, level=2, ease=ease, bridge=hips, turns=420, spot=spot, tris=tris, thick=thick, paint=paint)


def gloves(w, paint, lo=1.86, off=0.035, cuff=0.0, spot="gear", tris=3600, name="gloves"):
    p = w.patch(name, lambda R: reach(R) > lo, lambda R: off + cuff * step(lo + 0.16, lo, reach(R)), level=2, ease=3, spot=spot, tris=tris, thick=0.003, paint=paint)
    return p


def boots(w, paint, top=-4.4, off=0.07, sole="#15110e", cuff=0.0, spot="gear", point=0.0, tris=2600):
    top_ = lambda R: top + point * step(0.7, 0.0, np.abs(np.abs(R[:, 0]) - 1.7)) * (R[:, 2] > 0.3)
    crease = lambda R: 0.026 * np.sin(R[:, 1] * 7.5 + 2.5 * noise(R, 1.6, 57, 2) * 6) * step(-7.4, -6.6, R[:, 1]) * step(-5.6, -6.2, R[:, 1])
    w.patch("boots", lambda R: R[:, 1] < top_(R), lambda R: off + 0.04 * step(-6.9, -7.6, R[:, 1]) + crease(R) + cuff * step(top - 0.5, top, R[:, 1]), on="tights", level=2, ease=12, spot=spot, tris=tris, thick=0.006, paint=paint)
    if sole:
        w.patch("soles", lambda R: R[:, 1] < -7.95, off + 0.09, on="tights", level=2, ease=10, spot=spot, tris=800, thick=0.012, paint=wd.leather(sole, "#4a4038"))


def girdle(w, paint, y0=0.95, y1=1.55, off=0.13, thick=0.008, name="belt", tris=900, ease=10):
    return w.patch(name, lambda R: (R[:, 1] > y0) & (R[:, 1] < y1) & (np.abs(R[:, 0]) < 2.2), off, level=2, ease=ease, spot="gear", tris=tris, thick=thick, round=0.002, paint=paint)


def tight_hide(top=5.6, arm=1.80, hands=False, head=False):
    """Skin that clothes always cover is left out of the model."""
    def f(V, F, W):
        R = b.base()[0][: b.BODY]
        hid = (R[:, 1] < top) & (reach(R) < arm if not hands else True)
        if head:
            hid |= head(R)
        return ~hid[F].all(1)
    return f


# ---------------------------------------------------------------- shape of the body, seen from its middle line

def trunk(w, extra=None):
    """The outline of head and trunk as a table: radius by height and direction, in metres. Arms are left out."""
    n = int(w.levels[2].max()) + 1
    S, R = w.S[:n], w.R[:n]
    k = (reach(R) < 0.30) & (R[:, 1] > 0.5)
    S, R = S[k], R[k]
    zs = np.linspace(S[:, 2].min(), S[:, 2].max(), 90)
    an = np.linspace(-np.pi, np.pi, 97)[:-1]
    c = lambda z: np.array([0.0, np.interp(z, zs, mid)])
    mid = np.array([(lambda q: (q[:, 1].min() + q[:, 1].max()) / 2 if len(q) else 0.0)(S[np.abs(S[:, 2] - z) < 0.02]) for z in zs])
    a, tab = np.arctan2(S[:, 0], -(S[:, 1] - np.interp(S[:, 2], zs, mid))), np.zeros((len(zs), len(an)))
    r = np.hypot(S[:, 0], S[:, 1] - np.interp(S[:, 2], zs, mid))
    for i, z in enumerate(zs):
        q = np.abs(S[:, 2] - z) < 0.016
        if not q.any():
            tab[i] = tab[i - 1]; continue
        for j, t in enumerate(an):
            d = np.abs((a[q] - t + np.pi) % (2 * np.pi) - np.pi)
            tab[i, j] = r[q][d < 0.09].max() if (d < 0.09).any() else np.nan
        bad = np.isnan(tab[i])
        if bad.any():
            tab[i, bad] = np.interp(an[bad], an[~bad], tab[i, ~bad], period=2 * np.pi) if (~bad).any() else tab[i - 1, bad]
    tab = np.maximum(tab, gaussian_filter(tab, (1, 1), mode=("nearest", "wrap")))
    zof = lambda y: float(np.median(S[np.abs(R[:, 1] - y) < 0.06, 2])) if (np.abs(R[:, 1] - y) < 0.06).any() else float(np.interp(y, [R[:, 1].min(), R[:, 1].max()], [S[:, 2].min(), S[:, 2].max()]))

    def rad(z, t):
        i = np.clip(np.interp(z, zs, np.arange(len(zs))), 0, len(zs) - 1.001); j = ((np.asarray(t) + np.pi) / (2 * np.pi) * 96) % 96
        i0, j0 = i.astype(int), j.astype(int) % 96; u, v = i - i0, j - np.floor(j)
        return (tab[i0, j0] * (1 - u) + tab[i0 + 1, j0] * u) * (1 - v) + (tab[i0, (j0 + 1) % 96] * (1 - u) + tab[i0 + 1, (j0 + 1) % 96] * u) * v
    return rad, zof, lambda z: np.interp(z, zs, mid)


def shell(w, ys, rs, a0, cols=150, sag=None, seed=3, wave=0.0, waves=9):
    """A cloth or metal surface round head and shoulders. ys: heights from top to bottom (plain mesh); rs: how far off the body, in
    decimetres; a0: half the opening in front at each height, in radians. Returns a grid of points."""
    rad, zof, mid = trunk(w)
    k, out = w.k, []
    t = np.linspace(-1, 1, cols)
    for i, (y, r, o) in enumerate(zip(ys, rs, a0)):
        z = zof(min(y, 8.40)) + max(0, y - 8.40) * k
        a = np.pi + t * (np.pi - o)  # from the left edge of the opening round the back to the right edge
        d = rad(np.full(cols, z), a)
        q = (d + r * k) * (1 + wave * np.sin(a * waves + 1.7 * np.sin(a * 2 + i * 0.05) + seed) * np.clip(i / len(ys) * 1.6, 0, 1))
        out.append(np.stack([q * np.sin(a), mid(z) - q * np.cos(a), np.full(cols, z)], 1))
    return np.array(out)


def cap_top(G, w, y, back=0.0):
    """Closes a hood over the crown: extra rows that run to one point."""
    top = np.array([0, G[0, :, 1].mean() + back * w.k, G[0, :, 2].max() + y * w.k])
    s = np.linspace(0, 1, 12)[:, None, None]
    return np.concatenate([top + (G[0][None] - top) * np.sin(s * np.pi / 2) * [1, 1, 0] + (G[0][None] - top) * (1 - np.cos(s * np.pi / 2)) * [0, 0, 1], G[1:]])


def hood(w, paint, size=0.55, face=1.05, peak=0.25, mantle=1.0, seed=3, spot="cloth", tris=6000, low=4.6, frames=0):
    """A loose hood that lies on the shoulders as a wide cowl. face: how far it opens round the face (radians), size: how loose."""
    n = 70
    y = np.interp(np.linspace(0, 1, n), [0, 0.30, 0.55, 0.72, 1], [8.42, 7.5, 6.4, 5.85, low])
    r = np.interp(y, [low, 5.2, 5.75, 6.1, 6.6, 7.4, 8.1, 8.42], [0.30, 0.34, 0.55, 0.80, 0.62 + size * 0.5, 0.42 + size * 0.5, 0.25 + size * 0.6, 0.05 + size])
    r = r + 0.10 * np.exp(-((y - 5.95) / 0.16) ** 2) - 0.10 * np.exp(-((y - 5.55) / 0.13) ** 2) + 0.07 * np.exp(-((y - 5.25) / 0.12) ** 2)
    a0 = np.interp(y, [low, 5.3, 5.75, 6.1, 6.7, 7.4, 7.9, 8.25, 8.42], [0.62, 0.40, 0.22, 0.50, face * 0.92, face, face * 0.86, face * 0.45, 0.0])
    G = shell(w, y, r, a0, wave=0.030, waves=11, seed=seed)
    # the rim of the hood comes forward over the face; the crown leans back a little
    u = np.abs(np.linspace(-1, 1, G.shape[1]))
    rim = step(0.62, 1.0, u)  # 1 at both front edges
    rows = np.interp(y, [5.7, 6.4, 7.6, 8.42], [0, 0.45, 1, 1])
    G[..., 1] -= rim[None] * rows[:, None] * (0.34 + size * 0.35) * w.k
    G[..., 0] *= 1 - 0.10 * rim[None] * rows[:, None]
    G = cap_top(G, w, 0.12 + peak, back=0.30)
    P = G.reshape(-1, 3); q = noise(P, 9.0, 31 + seed, 3)[:, None] * 0.018; G = (P + q * unit(P - P.mean(0))).reshape(G.shape)
    for _ in range(3):
        G[1:-1, 1:-1] = (G[:-2, 1:-1] + G[2:, 1:-1] + G[1:-1, :-2] + G[1:-1, 2:] + 2 * G[1:-1, 1:-1]) / 6
    p = w.sheet("hood", G, spot=spot, tris=tris, thick=0.010, paint=paint)

    def weight(Q, W, names):
        o = np.zeros_like(W); z = Q[:, 2]; a, c = G[..., 2].max(), float(np.median(G[-12, :, 2])); m = c + (a - c) * 0.38
        h = step(m - 0.04, m + 0.10, z); o[:, names.index("head")] = h; o[:, names.index("chest")] = 1 - h
        return o
    p["weight"] = weight
    return p


def cloak(w, long_, paint, half=1.06, flare=0.42, wrap=0.55, tris=6200, rows=80, cols=150, folds_=15, deep=0.05, seed=2, name="cape", hem=0.03, frames=0, top=5.45, off=0.16):
    """A long heavy cloak in deep folds, open in front: it goes over both shoulders. wrap: how far it comes round to the front (0 back only, 1 closed)."""
    rad, zof, mid = trunk(w)
    n = int(w.levels[2].max()) + 1; S, R = w.S[:n], w.R[:n]; q = S[(R[:, 1] > 4.2) & (R[:, 1] < 5.4) & (reach(R) < 0.55)]
    k, z0 = w.k, zof(top); hw, hd = np.abs(q[:, 0]).max() * half, np.ptp(q[:, 1]) / 2 * 1.12
    cy = (q[:, 1].min() + q[:, 1].max()) / 2 + 0.02
    a = np.linspace(-1, 1, cols) * np.pi * (0.5 + 0.5 * wrap); t = np.linspace(0, 1, rows)
    neck = rad(np.full(cols, z0), np.pi - a) + off * k
    G = np.zeros((rows, cols, 3))
    for i, s in enumerate(t):
        over = step(0, 0.16, s)  # from the neck out over the shoulders, then straight down
        ex, ey = hw * (1 + flare * s), hd * (1 + flare * 1.6 * s)
        shape = 1 / np.sqrt((np.sin(a) / ex) ** 2 + (np.cos(a) / ey) ** 2)
        wave = 1 + deep * np.clip(s * 2.2, 0, 1) * (np.sin(a * folds_ + 1.4 * np.sin(a * 3 + seed) + s * 0.8) + 0.35 * np.sin(a * folds_ * 2.3 + seed))
        r = (neck * (1 - over) + shape * over) * wave
        drop = 0.30 * k * np.sin(np.pi / 2 * min(1, s / 0.16)) ** 1.6 + max(0, s - 0.10) / 0.90 * (long_ * k - 0.30 * k)
        G[i] = np.stack([r * np.sin(a), cy * over + mid(z0) * (1 - over) + r * np.cos(a), np.full(cols, z0 - drop)], 1)
    G[..., 2] += hem * noise(G.reshape(-1, 3), 2.0, seed + 5, 2).reshape(rows, cols) * t[:, None] * 3
    p = w.sheet(name, G, spot="cloth", tris=tris, thick=0.010, paint=paint)
    p["weight"] = lambda Q, W, names: pe._hang(Q, W, names, float(z0))
    return p


def high_collar(w, paint, high=0.75, spread=0.45, gap=0.55, base=5.72, name="collar", tris=1500, spot="gear", point=0.25, back=1.0, thick=0.006):
    """A stiff collar that stands up round the neck, open in front, higher behind."""
    rad, zof, mid = trunk(w); k = w.k
    a = np.linspace(gap, 2 * np.pi - gap, 90); t = np.linspace(0, 1, 16)[:, None]
    tall = high * (0.55 + 0.45 * back * (0.5 - 0.5 * np.cos(a))) * (1 + point * (np.exp(-((a - gap) / 0.35) ** 2) + np.exp(-((2 * np.pi - gap - a) / 0.35) ** 2)))
    z0 = zof(base); r0 = np.minimum(rad(np.full(90, zof(6.02)), a) + 0.20 * k, 1.05 * k)
    r = r0 + (spread * k) * t**1.5; z = z0 + tall * k * t
    G = np.stack([r * np.sin(a), mid(z0) - r * np.cos(a), z * np.ones_like(r)], -1)
    V, F = pe.slab(G[::-1], thick)
    p = w.solid(name, V, F, spot=spot, tris=tris, paint=paint, weight="chest")
    p["R"] = np.column_stack([np.tile(np.repeat(t[::-1, 0], 90), 2), np.tile(np.tile(a, 16), 2), np.repeat([0.0, 1.0], 16 * 90)])
    return p


# ---------------------------------------------------------------- faces and heads

FACE = lambda R: (R[:, 1] > 6.0) & (R[:, 2] > 0.2)


def eye_place(R, grow=1.0, slant=0.25, tall=0.15, wide=0.24, at=(0.33, 7.29)):
    """Inside (below 1) an almond over each eye, slanted up to the outside."""
    x, y = np.abs(R[:, 0]) - at[0], R[:, 1] - at[1] - slant * (np.abs(R[:, 0]) - at[0])
    return np.where(R[:, 2] > 0.5, np.hypot(x / (wide * grow), y / (tall * grow * np.where(y > 0, 1.0, 0.8))), 9)


def over_ears(R):
    """Where a mask or helmet runs straight past the ears."""
    x, y, z = np.abs(R[:, 0]), R[:, 1], R[:, 2]
    return step(0.62, 0.70, x) * step(6.45, 6.70, y) * step(8.10, 7.90, y) * step(-0.80, -0.55, z) * step(1.05, 0.85, z)


def over_face(R):
    """The same, and across the hollows of the eyes and the mouth."""
    x, y, z = np.abs(R[:, 0]), R[:, 1], R[:, 2]
    eyes = step(0.10, 0.16, x) * step(0.72, 0.62, x) * step(6.92, 7.04, y) * step(7.62, 7.50, y) * step(0.40, 0.60, z)
    mouth = step(0.55, 0.40, x) * step(6.40, 6.50, y) * step(6.90, 6.80, y) * step(0.70, 0.85, z)
    nose = 0.35 * step(0.26, 0.18, x) * step(6.80, 6.90, y) * step(7.45, 7.30, y) * step(0.9, 1.1, z)
    return np.maximum.reduce([over_ears(R), eyes, mouth, nose])


def cowl(w, paint, off=0.05, ease=8, low=5.95, holes=None, spot="gear", name="cowl", tris=5200, thick=0.004, rule=None, level=2):
    """A mask drawn over the whole head: the nose and mouth stay as soft shapes. holes(R): what is left open."""
    def keep(R):
        k = (R[:, 1] > low) & (reach(R) < 0.02) & (np.abs(R[:, 0]) < 1.25)
        return k & ~holes(R) if holes else k
    # ears and nostrils are pressed flat first, as under tight cloth
    p = w.patch(name, keep, rule or off, level=level, ease=ease, spot=spot, tris=tris, thick=thick, paint=paint, bridge=over_face, free=True, turns=420)
    p["weight"] = lambda Q, W, names: _headward(Q, W, names, p)
    return p


def _headward(Q, W, names, p):
    o = np.zeros_like(W); z = Q[:, 2]; lo, hi = z.min(), z.max(); h = step(lo + 0.10 * (hi - lo), lo + 0.34 * (hi - lo), z)
    o[:, names.index("head")], o[:, names.index("neck")] = h, 1 - h
    return o


def _front(piece, at):
    """How far forward the outside of a mask lies at these places (left-right, height), from a small depth picture of it."""
    from scipy.ndimage import map_coordinates
    if "depth" not in piece:
        V, F = piece["V"], piece["F"]; mid = V[F].mean(1); s = 2000.0; lo = V[:, [0, 2]].min(0) - 0.01; size = ((V[:, [0, 2]].max(0) + 0.01 - lo) * s).astype(int)
        D = np.full((size[1], size[0]), float(V[:, 1].max()), np.float32); q = np.round((V[:, [0, 2]] - lo) * s * 16).astype(np.int32)
        for i in np.argsort(-mid[:, 1]):  # from the back to the front
            cv2.fillConvexPoly(D, q[F[i]], float(mid[i, 1]), shift=4)
        piece["depth"] = gaussian_filter(D, 5.0), lo, s
    D, lo, s = piece["depth"]; p = (np.asarray(at) - lo) * s
    return map_coordinates(D, [p[:, 1], p[:, 0]], order=1, mode="nearest")


def lens(w, paint, grow=1.0, out=0.075, name="lens", spot="gear", over=None, sides=(1, -1), lie=0.8, **how):
    """Smooth eyepieces that follow the face, or the mask they are set in (over). lie: 1 keeps to its shape everywhere, 0 spans it like a disc. sides: which eyes."""
    n = int(w.levels[2].max()) + 1; R, S = w.R[:n], w.S[:n]
    parts, N = [], b.normals(S, w.levels[2])
    over = over or next((q for q in w.pieces if q["name"] == "cowl"), None)
    if over is not None:
        R, S = over["R"], over["V"]; N = b.normals(S, over["F"])
    front = (R[:, 2] > 0.75) & (R[:, 1] > 6.6) & (R[:, 1] < 7.9); T = cKDTree(R[front][:, :2])
    wide, tall, slant, at = how.get("wide", 0.24), how.get("tall", 0.15), how.get("slant", 0.25), how.get("at", (0.33, 7.29))
    for s in sides:
        a, r = np.linspace(0, 2 * np.pi, 49)[None], np.linspace(0.02, 1, 12)[:, None]
        x = np.cos(a) * r * wide * grow; y = np.sin(a) * r * tall * grow * np.where(np.sin(a) > 0, 1.0, 0.8) + slant * x
        P2 = np.stack([(at[0] + x) * s, at[1] + y], -1).reshape(-1, 2)
        d, j = T.query(P2, k=12); q = 1 / (d + 0.02) ** 2; q /= q.sum(1, keepdims=True)
        P = (S[front][j] * q[..., None]).sum(1); M = unit((N[front][j] * q[..., None]).sum(1))
        if over is not None:  # onto the outside of the mask: its cloth also runs in behind the eyelids
            g, h_ = (P2 - P2.mean(0)).T; A = np.column_stack([np.ones_like(g), g, h_, g * g, g * h_, h_ * h_]); P[:, [0, 2]] = A @ np.linalg.lstsq(A, P[:, [0, 2]], rcond=None)[0]  # the folds of the eyelids must not bend its outline
            q = P[:, [0, 2]]; q = (q - q.mean(0)) / np.ptp(q, axis=0).max() * 2; u, v = q.T; A = np.column_stack([np.ones_like(u), u, v, u * u, u * v, v * v, u**3])
            deep = _front(over, P[:, [0, 2]]); smooth = A @ np.linalg.lstsq(A, deep, rcond=None)[0]; P[:, 1] = smooth - np.percentile(np.maximum(smooth - deep, 0), 80)  # one even curve, as of a moulded lens
            M = np.tile([0.0, -1.0, 0.0], (len(P), 1))
        flat = P.reshape(12, 49, 3); edge = flat[-1]; c = edge.mean(0)
        bulge = (1 - r**2) * 0.055
        G = lie * flat + (1 - lie) * (c + (edge[None] - c) * r[..., None]) + unit(M.mean(0)) * ((out + bulge) * w.k)[..., None]
        parts.append(pe.slab(G if s > 0 else G[:, ::-1], 0.003))
    V, F = pe.many(parts)
    return w.solid(name, V, F, spot=spot, tris=700, paint=paint, weight="head")


def iron_mask(w, paint, rivet="#8d8f92"):
    """A riveted iron face: our own plates, bent over this face. Heavy brow, a blunt wedge for the nose, square eye openings, a barred mouth."""
    n = int(w.levels[2].max()) + 1; R, S = w.R[:n], w.S[:n]; k = w.k
    f = (R[:, 1] > 6.05) & (R[:, 1] < 8.45) & (R[:, 2] > -0.3) & (np.abs(R[:, 0]) < 0.95); T = cKDTree(R[f][:, :2] * [1.0, 1.0])
    x, y = np.linspace(-0.80, 0.80, 220), np.linspace(6.18, 8.12, 260); X, Y = np.meshgrid(x, y); q = np.abs(X)
    # depth in plain-mesh decimetres: flat plates that meet in edges
    front = lambda a, c: a + c
    base = 1.58 - 0.62 * np.clip(q - 0.30, 0, 1) ** 1.35 * 1.5 - 0.14 * np.clip(Y - 7.60, 0, 1) ** 1.6 - 0.20 * np.clip(6.65 - Y, 0, 1)
    brow = 0.17 * np.exp(-((Y - (7.50 + 0.14 * q)) / 0.085) ** 2) * step(0.80, 0.55, q)
    ridge = np.clip(1 - q / (0.115 + 0.11 * np.clip((7.38 - Y) / 0.55, 0, 1)), 0, 1)
    nose = 0.30 * np.minimum(1, ridge * 1.9) * step(6.86, 6.94, Y) * np.clip((7.62 - Y) / 0.68, 0, 1) ** 0.75
    cheek = 0.10 * np.exp(-((q - 0.40) / 0.16) ** 2 - ((Y - 6.98) / 0.16) ** 2)
    mouth = 0.06 * step(6.42, 6.47, Y) * step(6.80, 6.75, Y) * step(0.40, 0.35, q)
    chin = 0.13 * np.exp(-((Y - 6.32) / 0.13) ** 2) * step(0.45, 0.20, q)
    Z = base + brow + nose + cheek + mouth + chin
    seam = np.minimum(np.abs(q - (0.47 + 0.10 * (7.2 - Y))), 9)
    Z -= 0.022 * np.exp(-(seam / 0.012) ** 2) * (Y < 7.36) + 0.022 * np.exp(-((Y - 7.72) / 0.012) ** 2)
    # openings
    eye = (np.abs(Y - (7.29 + 0.20 * (q - 0.32))) < 0.088 + 0.02 * (q - 0.3)) & (q > 0.135) & (q < 0.515)
    slot = (Y > 6.545) & (Y < 6.665) & (q < 0.27)
    bars = slot & ((np.abs((X * 100) % 9.0 - 4.5) > 3.35))
    side = q < 0.62 + 0.16 * step(6.4, 6.9, Y) - 0.42 * np.clip(6.42 - Y, 0, 1) * 1.6 - 0.18 * np.clip(Y - 7.75, 0, 1)
    ok = side & ~eye & ~(slot & ~bars)
    # place: the plain mesh's front moved onto this face
    d, j = T.query(np.stack([X.ravel() * 0.9, Y.ravel()], 1), k=24); u = 1 / (d + 0.05) ** 2; u /= u.sum(1, keepdims=True)
    skinZ = (R[f][j, 2] * u).sum(1).reshape(X.shape); skinS = (S[f][j] * u[..., None]).sum(1).reshape(*X.shape, 3)
    ref = lambda a: gaussian_filter(a, 9)
    skinZ, skinS = ref(skinZ), np.stack([ref(skinS[..., i]) for i in range(3)], -1)
    G = np.empty((*X.shape, 3)); G[..., 0] = X * k * 1.02; G[..., 1] = skinS[..., 1] - (np.maximum(Z, skinZ + 0.07) - skinZ) * k
    lift = np.polyfit(Y[:, 110], skinS[:, 110, 2], 1); G[..., 2] = np.polyval(lift, Y)
    over = np.maximum(skinZ + 0.07 - Z, 0).max(); G[..., 1] -= 0.0 * over
    V, F = pe.slab(G, 0.0045)
    m = X.size; keep = ok.ravel(); keep = np.r_[keep, keep]; F = F[keep[F].all(1)]
    V, F, idx = _tight(V, F)
    p = w.solid("mask", V, F, spot="gear", tris=9000, paint=paint, weight="head")
    p["R"] = np.column_stack([np.tile(X.ravel(), 2), np.tile(Y.ravel(), 2), np.tile(Z.ravel(), 2)])[idx]
    # rivets along the plates
    N = unit(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))); N = N * np.sign(-(N[..., 1:2]) + 1e-9)
    spots = [(sx * a, c) for sx in (1, -1) for a, c in ((0.07, 7.83), (0.27, 7.86), (0.47, 7.84), (0.60, 7.60), (0.655, 7.28), (0.66, 6.98), (0.60, 6.68), (0.50, 6.42), (0.30, 6.36), (0.40, 7.12), (0.47, 6.86))]
    parts = []
    for a, c in spots:
        i, j2 = int(np.argmin(np.abs(y - c))), int(np.argmin(np.abs(x - a))); parts.append(pe.stud(G[i, j2], N[i, j2], 0.0036, 0.0022))
    V, F = pe.many(parts); w.solid("rivets", V, F, spot="gear", tris=1400, paint=wd.metal(rivet, rusty=0.02, shine=0.35), weight="head")
    return p


def _tight(V, F):
    u, i = np.unique(F.ravel(), return_inverse=True)
    return V[u], i.reshape(F.shape), u


def helmet(w, paint, brim=7.62, back=6.6, off=0.10, cheek=0.0, ease=30, name="helm", tris=2600, thick=0.007, nose=0.0, crest=None, side=0.0):
    """A metal cap over the skull. brim: its edge on the brow, back: its edge at the nape, cheek: how far plates come down beside the face."""
    def keep(R):
        x, y, z = np.abs(R[:, 0]), R[:, 1], R[:, 2]
        edge = np.interp(z, [-0.9, 0.0, 0.7, 1.4], [back, back + 0.25 * (brim - back), brim - 0.15, brim])
        k = y > edge
        if cheek:
            k |= (x > 0.50 - 0.10 * step(7.2, 6.6, y)) & (y > brim - cheek) & (z > -0.2) & (z < 1.25)
        if nose:
            k |= (x < 0.085) & (y > brim - nose) & (z > 1.2)
        return k & (reach(R) < 0.02)
    p = w.patch(name, keep, lambda R: off + side * np.exp(-((R[:, 1] - brim) / 0.10) ** 2), level=2, ease=ease, spot="gear", tris=tris, thick=thick, round=0.002, paint=paint, bridge=over_ears, free=True, turns=420, rims=110)
    p["weight"] = "head"
    return p


def wing(w, paint, long_=1.6, feathers=7, at=(0.80, 7.55, 0.35), up=1.0, name="wing", wide=0.30, back=0.55):
    """A pair of metal wings on a helmet: overlapping feathers, fanned up and back."""
    n = int(w.levels[2].max()) + 1; R, S = w.R[:n], w.S[:n]; k = w.k; parts = []
    for s in (1, -1):
        p0 = S[np.argmin(((R - np.array(at) * [s, 1, 1]) ** 2).sum(1))] + np.array([s * 0.12 * k, 0, 0])
        for i in range(feathers):
            q = i / (feathers - 1); d = unit(np.array([s * (0.16 + 0.12 * q), back * (0.35 + 1.25 * q), up * (1.0 - 0.72 * q)])); L = long_ * k * (1 - 0.50 * q) * (0.92 + 0.08 * np.cos(i * 2.2))
            across = unit(np.cross(d, [s, 0, 0])); out = unit(np.cross(across, d)) * s; out = out * np.sign(out[0] * s + 1e-9)
            t, u = np.linspace(0, 1, 16)[:, None], np.linspace(-1, 1, 7)[None]
            W_ = wide * k * 0.5 * np.sqrt(np.clip(1 - np.clip((t - 0.55) / 0.45, 0, 1) ** 2, 0, 1)) * (0.55 + 0.45 * np.clip(t * 4, 0, 1))
            P = p0 + d * (t * L)[..., None] + across * (u * W_)[..., None] + out * ((0.012 * i + 0.05 * k * (1 - u**2) + 0.10 * k * t**2)[..., None]) - d * 0.10 * k
            parts.append(pe.slab(P, 0.004))
    V, F = pe.many(parts)
    return w.solid(name, V, F, spot="gear", tris=2200, paint=paint, weight="head")


def tubes(w, paths, r, paint, bone="chest", name="tubes", tris=1500):
    """Round bars along lines given in metres."""
    parts = []
    for P in paths:
        P = np.asarray(P, float); T = unit(np.gradient(P, axis=0)); up = np.array([0.2, 0.3, 1.0]); A = unit(np.cross(T, up)); B_ = np.cross(T, A)
        a = np.linspace(0, 2 * np.pi, 13)[None]; rr = np.broadcast_to(np.asarray(r, float), len(P))[:, None]
        G = P[:, None] + (np.cos(a) * rr)[..., None] * A[:, None] + (np.sin(a) * rr)[..., None] * B_[:, None]
        i = np.arange(G.shape[0] * 13).reshape(-1, 13)
        parts.append((G.reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)))
    V, F = pe.many(parts)
    return w.solid(name, V, F, spot="gear", tris=tris, paint=paint, weight=bone)


def at_skin(w, p):
    """The place on this body that belongs to a place on the plain mesh, and which way is out."""
    n = int(w.levels[2].max()) + 1; i = int(np.argmin(((w.R[:n] - np.asarray(p, float)) ** 2).sum(1)))
    if not hasattr(w, "N2"):
        w.N2 = b.normals(w.S[:n], w.levels[2])
    return w.S[i], w.N2[i]


def disc(w, p, r, paint, name, out=0.02, dome=0.4, bone="chest", tris=420, ring=0.0):
    """A round piece lying on the body: a clasp, a stone, a lens."""
    c, N = at_skin(w, p); X = unit(np.cross([0.1, 0.2, 1.0], N)); Y = np.cross(N, X)
    a, t = np.linspace(0, 2 * np.pi, 41)[:, None], np.linspace(0.01, 1, 14)[None]
    h = dome * r * np.sqrt(np.clip(1 - t**2, 0, 1)) + ring * r * np.exp(-((t - 0.90) / 0.06) ** 2)
    P = c + N * out + (np.cos(a) * t * r)[..., None] * X + (np.sin(a) * t * r)[..., None] * Y + (h * np.ones_like(a))[..., None] * N
    V, F = pe.slab(P[::-1], 0.004)
    q = w.solid(name, V, F, spot="gear", tris=tris, paint=paint, weight=bone); q["R"] = np.column_stack([np.tile((t * np.ones_like(a)).ravel(), 2), np.zeros((len(V), 2))])
    return q


# ---------------------------------------------------------------- hair

def full_beard(R):
    """A beard over jaw, chin and upper lip, up to the sideburns; never on the ears or the throat."""
    x, y, z = np.abs(R[:, 0]), R[:, 1], R[:, 2]
    lips = np.hypot(x / 0.31, (y - 6.655) / 0.080) < 1
    jaw = step(6.20, 6.28, y - 0.12 * step(1.0, 0.5, z)) * step(6.84, 6.70, y - 0.9 * np.clip(x - 0.40, 0, 1)) * (z > 0.46) * (x < 0.76) * ~((y > 6.60) & (z < 0.72))
    lip = step(6.70, 6.73, y) * step(6.88, 6.84, y + 0.10 * x) * step(0.46, 0.38, x) * (z > 1.0)
    burn = step(6.6, 6.8, y) * step(7.50, 7.30, y) * (x > 0.55) * (x < 0.735) * (z > 0.72) * (z < 0.95)
    return np.maximum.reduce([jaw, 0.9 * lip, 0.8 * burn]) * ~lips


def straight(R, rng):
    """Long hair from a parting: out to the sides, then down."""
    x, y, z = R
    return np.array([np.sign(x + 0.02) * (0.9 if y > 8.0 else 0.35), -0.55 if y > 8.0 else -1.2, 0.35 * (z > 0.6) - 0.25 * (z < 0)]) + rng.normal(0, 0.10, 3)


def back_and_down(R, rng):
    x, y, z = R
    return np.array([x * 0.6, -0.9 if abs(x) > 0.45 or z < 0.1 else 0.25, -1.0]) + rng.normal(0, 0.10, 3)


def fringe(R, rng):
    x, y, z = R
    return np.array([x * 0.25, -0.8, 1.0]) + rng.normal(0, 0.06, 3)


BROW = lambda R: ((R[:, 1] > 7.80) & (R[:, 1] < 8.35) & (R[:, 2] > 0.75) & (np.abs(R[:, 0]) < 0.62)).astype(float)
TEMPLE = lambda R: (R[1] < 7.86) and (abs(R[0]) > 0.52) and (R[2] > -0.05)
