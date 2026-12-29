"""The people of the main story, as recipes: who they are and what they wear in Secret Wars (2015).

The general looks (a dark beard, a white hood over iron, a silver helmet with one lens) come from our notes in
docs/research/secret-wars-scenes.md. The faces are our own: no actor, no traced drawing. Emblems and letters are left out.
"""
import numpy as np

from scipy import ndimage

import body as b
import people as pe
import skin as sk
import tailor as ta
import wardrobe as wd
from skin import noise, step
from tailor import ang, band, hexc, reach, soft, unit, zones

MAN = dict(human=True, photo="middleage_lightskinned_male_diffuse", skin="#a8745c", vein="#a08f98", veined=0.12, pores=1.0, rough=0.56, ruddy=0.45, calm=0.6, nose=0.2)
WOMAN = dict(human=True, photo="young_lightskinned_female_diffuse", skin="#c99680", vein="#a08f98", veined=0.05, rough=0.52, ruddy=0.35, calm=0.4, nose=0.1)
FIT = {"torso/torso-vshape-incr": 0.35, "torso/torso-muscle-pectoral-incr": 0.35, "torso/torso-muscle-dorsi-incr": 0.35, "torso/measure-shoulder-dist-incr": 0.35, "arms/both:upperarm-shoulder-muscle-incr": 0.4, "arms/both:upperarm-muscle-incr": 0.3}
X = "expression/units/caucasian/"
STERN = {X + "eyebrows-pair:-down": 0.45, X + "eye-pair:-slit": 0.22}
calm_lines = lambda frown=0.25, fold=0.25, eyes=0.2: lambda s: pe.lines(s, frown, fold, eyes)
crop = lambda R: 0.30 + 0.70 * float(step(7.55, 8.15, R[1]))
beard = lambda count=7600, long_=0.27, wide=0.040, where=ta.full_beard: dict(count=count, long=long_, wide=wide, on="jaw", where=where, trim=lambda R: 0.45 + 0.55 * pe.beard_length(R), go=lambda R, r: np.array([R[0] * (0.9 if R[1] > 6.70 else 0.25), -1.0, 0.30]) + r.normal(0, 0.15, 3), fringe=0, lift=(0.06, 0.35), pieces=3, clear=0.02, seed=3, pale=lambda R: False)


def moustache(R):
    x, y, z = np.abs(R[:, 0]), R[:, 1], R[:, 2]
    return step(6.70, 6.73, y + 0.22 * x) * step(6.84, 6.80, y + 0.22 * x) * step(0.40, 0.30, x) * step(0.015, 0.04, x) * (z > 1.1)


def goatee(R):
    x, y, z = np.abs(R[:, 0]), R[:, 1], R[:, 2]
    lips = np.hypot(x / 0.30, (y - 6.655) / 0.085) < 1
    return (step(6.18, 6.30, y) * step(6.58, 6.50, y) * step(0.24, 0.14, x) * (z > 0.9) + step(6.44, 6.50, y) * step(6.60, 6.55, y) * step(0.14, 0.08, x) * (z > 1.0)) * ~lips


# ---------------------------------------------------------------- Reed Richards

def reed_suit(blue="#1d3f74", dark="#101216", belt="#17181c"):
    def rule(R):
        t, y = reach(R), R[:, 1]
        yield 1, blue, 0.62, 0
        yield soft(5.55 - y + 0.10 * np.abs(R[:, 0]) - 0.0, 0.02) * 0 + step(5.42, 5.46, y - 0.18 * np.abs(R[:, 0]) * (np.abs(R[:, 0]) < 1.2)) * (np.abs(R[:, 0]) < 1.1), dark, 0.6, 0
        yield 0.55 * np.maximum(np.exp(-((np.abs(R[:, 0]) - 1.02 - 0.10 * y * (y < 3)) / 0.018) ** 2) * (np.abs(R[:, 0]) < 1.8) * (t < 0.02) * (y > 1.7), np.exp(-((y + 3.0) / 0.018) ** 2)), "#0d2348", 0.7, 0
    return zones(rule, vary=0.16)


def wear_reed(w, blue="#1d3f74"):
    ta.suit(w, reed_suit(blue), top=6.02, arm=1.46)
    ta.gloves(w, zones(lambda R: [(1, "#111216", 0.48, 0)], vary=0.2), lo=1.40, off=0.06, cuff=0.06)
    ta.boots(w, zones(lambda R: [(1, "#111216", 0.45, 0)], vary=0.2), top=-4.5, cuff=0.04)
    ta.girdle(w, zones(lambda R: [(1, "#121317", 0.42, 0)]), 0.95, 1.52, off=0.12)


REED = dict(
    height=1.86, body=ta.figure(ages={"young": 0.72, "old": 0.28}, muscle=0.42, weight=-0.05, ideal=0.4) | FIT,
    face={"head/head-rectangular": 0.38, "head/head-oval": 0.15, "head/head-age-incr": 0.45, "forehead/forehead-scale-vert-incr": 0.25, "eyebrows/eyebrows-trans-forward": 0.35, "eyebrows/eyebrows-trans-down": 0.25,
          "eyes/both:eye-scale-decr": 0.12, "eyes/both:eye-push1-in": 0.35, "eyes/both:eye-bag-incr": 0.35, "nose/nose-greek-incr": 0.35, "nose/nose-scale-vert-incr": 0.25, "nose/nose-hump-incr": 0.18, "nose/nose-width1-decr": 0.10,
          "mouth/mouth-scale-horiz-incr": 0.15, "mouth/mouth-upperlip-volume-decr": 0.35, "chin/chin-width-incr": 0.35, "chin/chin-height-incr": 0.35, "chin/chin-bones-incr": 0.45, "chin/chin-prominent-incr": 0.25, "cheek/both:cheek-bones-incr": 0.55, "cheek/both:cheek-volume-decr": 0.55, "neck/neck-scale-vert-incr": 0.2} | STERN,
    swell=pe.bulk(0.12, head=1.0), ease=6, stand=dict(arm=23, fore=(0.10, 0.28), leg=5.0, curl=(26, 58, 78), bow=2.0), relief=0.9, carve=lambda s: pe.lines(s, 0.32, 0.40, 0.45),
    paint=MAN | dict(beard="#1d1712", stubble=0.95, hair="#1c1611", shaved=0.8), wear=wear_reed, bare=ta.tight_hide(5.55, 1.36), lashes="#17100c", low_lashes=0.0,
    hair=dict(style=None, colour="#231a14", grey="#8d8a86", contrast=1.1, locks=[dict(count=2900, long=0.52, wide=0.105, go=pe.swept, fringe=1.0, lift=(0.10, 0.50), pieces=5, clear=0.03, fall=0.18, trim=crop, pale=ta.TEMPLE, even=0.8), beard()]),
    brows=dict(style="eyebrow012", colour="#1d1611", hairs=420, tall=1.05, wide=0.0030, long=0.080, full=0.7), eyes=dict(colour="grey", iris="#4d5f6c", bright=0.7),
)


# ---------------------------------------------------------------- Doom

STEEL, IRON = "#a9adb1", "#5d5f63"


def armour_lines(R):
    """Dark gaps between the plates of a suit of armour."""
    t, y, x, z = reach(R), R[:, 1], np.abs(R[:, 0]), R[:, 2]
    g = lambda d, w_=0.022: np.exp(-(d / w_) ** 2)
    trunk = t < 0.02
    k = np.zeros(len(R))
    for a in (3.35, 2.85, 2.35, 1.95):
        k = np.maximum(k, g(y - a - 0.10 * (z > 0) * (1 - x)) * trunk)
    k = np.maximum(k, g(x) * trunk * (y > 3.35) * (y < 5.3) * (z > 0))
    for a in (0.30, 0.62, 0.93, 1.10, 1.45, 1.75):
        k = np.maximum(k, g(t - a, 0.010))
    for a in (-1.6, -2.9, -3.35, -4.15, -5.4, -6.6):
        k = np.maximum(k, g(y - a) * trunk)
    return k


def plate_paint(col=STEEL, dark="#23211f", shine=0.30):
    base = wd.metal(col, dark=dark, rusty=0.03, shine=shine)

    def f(V, F, R, ao):
        C, r, m = base(V, F, R, ao); k = armour_lines(R)
        return wd.mix(C, hexc("#0d0c0b"), k * 0.92), np.clip(r + k * 0.4, 0.15, 1), m * (1 - k)
    return f


def armour(w, col="#8f9398", shine=0.42):
    """Doom's iron: plates over the whole body, with raised cuffs, knees, belt and boots."""
    P = plate_paint(col, shine=shine)
    step_out = lambda R: 0.10 - 0.035 * armour_lines(R)
    w.patch("iron", lambda R: (R[:, 1] < 6.1) & (R[:, 1] > -7.2) & (reach(R) < 1.95), step_out, on="tights", level=2, ease=2, spot="gear", tris=15000, thick=0.004, paint=P)
    w.patch("breast", lambda R: (R[:, 1] < 5.35 - 0.25 * np.abs(R[:, 0])) & (R[:, 1] > 3.30 - 0.25 * (1.2 - np.abs(R[:, 0]))) & (np.abs(R[:, 0]) < 1.55) & (reach(R) < 0.02), 0.17, on="tights", level=2, ease=10, spot="gear", tris=2400, thick=0.008, round=0.003, paint=wd.metal(col, rusty=0.03, shine=shine))
    for nm, lo, hi, o in (("cuff", 1.40, 1.90, 0.17), ("elbow", 0.90, 1.08, 0.15), ("upper", 0.22, 0.60, 0.15)):
        w.patch(nm, lambda R, lo=lo, hi=hi: (reach(R) > lo) & (reach(R) < hi), lambda R, o=o, lo=lo: o + 0.06 * step(lo + 0.10, lo, reach(R)), on="tights", level=2, ease=8, spot="gear", tris=1500, thick=0.007, round=0.002, paint=wd.metal(col, rusty=0.03, shine=shine))
    ta.gloves(w, wd.metal(col, rusty=0.03, shine=shine + 0.05), lo=1.86, off=0.05)
    w.patch("knee", lambda R: (R[:, 1] > -4.35) & (R[:, 1] < -3.0), lambda R: 0.15 + 0.08 * np.exp(-((R[:, 1] + 3.65) / 0.35) ** 2) * (R[:, 2] > 0.4), on="tights", level=2, ease=8, spot="gear", tris=1400, thick=0.007, round=0.002, paint=wd.metal(col, rusty=0.03, shine=shine))
    ta.boots(w, wd.metal(col, rusty=0.03, shine=shine), top=-5.0, off=0.12, sole="#1a1816", cuff=0.05)


def mask_steel(V, F, R, ao):
    """Brushed steel that can be read in the shade of a hood: bare metal there mirrors nothing but darkness."""
    c = np.clip(wd.hollows(V, F) * 1.5, 0, 1); n1, n2 = noise(V, 40.0, 82, 3), noise(V * [1.0, 1.0, 0.12], 220.0, 83, 2)
    C = np.tile(hexc("#a3a7ab"), (len(V), 1)) * (1 + 0.25 * n1 + 0.20 * n2)[:, None]; C = C * (1 - c[:, None]) + hexc("#3a3b3f") * c[:, None]
    return np.clip(C, 0, 1), np.clip(0.40 + 0.2 * n2 + 0.15 * c, 0.2, 0.9), np.full(len(V), 0.45)


def wear_doom(w, cloth="#d9d8d2", worn="#a9a69c", tunic="#d4d2ca"):
    armour(w)
    P = lambda c, k=0.25: wd.cloth(c, worn, dirt="#8d877a", soak=k)
    pe.skirt(w, 1.95, 0.62, tunic, worn, flare=0.19, folds=13, deep=0.022, tris=3600, seed=4, tear=0.0)
    w.pieces[-1]["paint"] = P(tunic, 0.10)
    ta.girdle(w, wd.leather("#3a2a1c", "#7a5c3c"), 1.20, 1.88, off=0.24, thick=0.012)
    ta.disc(w, (0, 1.55, 1.35), 0.050, wd.metal("#b08a3c", rusty=0.02, shine=0.3), "buckle", out=0.030, dome=0.12, bone="hips", ring=0.2)
    ta.cloak(w, 13.0, P(cloth), half=1.10, flare=0.32, wrap=0.42, folds_=17, deep=0.055)
    ta.hood(w, P(cloth, 0.05), size=0.50, face=0.92, peak=0.22, low=4.75)
    ta.iron_mask(w, mask_steel)
    for s in (1, -1):
        ta.disc(w, (0.80 * s, 5.02, 1.0), 0.050, wd.metal("#b99343", rusty=0.02, shine=0.28), f"clasp{s}", out=0.055, dome=0.35, ring=0.25)


DOOM = dict(
    height=1.98, body=ta.figure(muscle=0.75, weight=0.15, ideal=0.5) | FIT,
    face={"head/head-square": 0.3, "chin/chin-width-incr": 0.4, "chin/chin-bones-incr": 0.4, "eyes/both:eye-push1-in": 0.2, "nose/nose-scale-depth-decr": 0.7, "ears/both:ear-scale-decr": 1.0} | STERN,
    swell=pe.bulk(0.22, head=0.98), ease=6, stand=dict(arm=25, fore=(0.12, 0.28), leg=6.0, curl=(24, 54, 74), bow=0.0), relief=0.8, carve=calm_lines(0.4),
    paint=MAN | dict(skin="#7d4b3c", ruddy=0.8), wear=wear_doom, bare=ta.tight_hide(5.9, 1.80, hands=True, head=lambda R: (R[:, 1] > 7.60) | (R[:, 2] < 0.45) | (R[:, 1] < 7.02) & (R[:, 1] > 6.2) & (R[:, 2] > 0.70)), lashes=None, hair=None, brows=None, eyes=dict(colour="brown", iris="#4a2f1c", bright=0.95),
)
DOOM_GREEN = DOOM | dict(wear=lambda w: wear_doom(w, "#2f4a2b", "#5d6e4a", "#35512f"))


# ---------------------------------------------------------------- Stephen Strange, the Sheriff

def strange_suit(R):
    t, y, x, z = reach(R), R[:, 1], np.abs(R[:, 0]), R[:, 2]
    yield 1, "#15161a", 0.62, 0
    gold = np.maximum(band(y - 0.10 * x, 4.55, 4.78) * (t < 0.6) * (z > -9), band(x, -1, 0.115) * (z > 0) * (y < 4.6) * (y > 1.6) * (t < 0.02))
    yield gold, "#b98d33", 0.42, 0.35
    yield 0.5 * np.maximum(np.exp(-((np.abs(y - 0.10 * x - 4.665) - 0.135) / 0.014) ** 2) * (t < 0.6), np.exp(-((x - 0.135) / 0.014) ** 2) * (z > 0) * (y < 4.55) * (y > 1.6)), "#5d4316", 0.5, 0.2


def wear_strange(w):
    ta.suit(w, zones(strange_suit, vary=0.18), top=6.10, off=0.04, arm=1.55)
    ta.high_collar(w, zones(lambda R: [(1, "#16171b", 0.55, 0), (step(0.90, 0.94, R[:, 0]), "#b98d33", 0.4, 0.4)]), high=0.78, spread=0.13, gap=0.42, back=0.30, point=0.0)
    ta.girdle(w, wd.metal("#b98d33", rusty=0.02, shine=0.34), 0.95, 1.55, off=0.13)
    ta.gloves(w, zones(lambda R: [(1, "#1a1b1f", 0.5, 0), (band(reach(R), 1.50, 1.58, 0.01), "#b98d33", 0.4, 0.35)]), lo=1.48, cuff=0.04)
    ta.boots(w, zones(lambda R: [(1, "#141518", 0.42, 0)]), top=-4.4, cuff=0.05)


STRANGE = dict(
    height=1.84, body=ta.figure(ages={"young": 0.70, "old": 0.30}, muscle=0.20, weight=-0.20, ideal=0.4) | {k: v * 0.7 for k, v in FIT.items()},
    face={"head/head-oval": 0.30, "head/head-invertedtriangular": 0.30, "head/head-age-incr": 0.5, "head/head-scale-horiz-decr": 0.15, "forehead/forehead-scale-vert-incr": 0.35, "eyebrows/eyebrows-angle-up": 0.35, "eyebrows/eyebrows-trans-forward": 0.25,
          "eyes/both:eye-scale-decr": 0.12, "eyes/both:eye-push1-in": 0.35, "eyes/both:eye-bag-incr": 0.35, "eyes/both:eye-corner2-up": 0.25, "nose/nose-scale-vert-incr": 0.40, "nose/nose-hump-incr": 0.35, "nose/nose-width1-decr": 0.30, "nose/nose-point-width-decr": 0.25, "nose/nose-width3-decr": 0.2,
          "mouth/mouth-upperlip-volume-decr": 0.45, "mouth/mouth-lowerlip-volume-decr": 0.25, "chin/chin-triangle": 0.40, "chin/chin-height-incr": 0.35, "chin/chin-prominent-incr": 0.25, "cheek/both:cheek-bones-incr": 0.95, "cheek/both:cheek-volume-decr": 0.85} | {X + "eyebrows-pair:-extern-up": 0.35, X + "eye-pair:-slit": 0.18, X + "eyebrows-pair:-down": 0.2},
    swell=pe.bulk(0.05, head=1.0), ease=6, stand=dict(arm=22, fore=(0.10, 0.28), leg=4.5, curl=(22, 48, 64), bow=0.0), relief=0.8, carve=lambda s: pe.lines(s, 0.5, 0.5, 0.55),
    paint=MAN | dict(skin="#b08069", ruddy=0.3, hair="#120f0e", shaved=0.85, beard="#141010", stubble=0.12), wear=wear_strange, bare=ta.tight_hide(5.7, 1.42), lashes="#17100c", low_lashes=0.0,
    hair=dict(style=None, colour="#15110f", grey="#a5a29e", contrast=1.1, locks=[*[dict(comb=True, back=True, to=6.95, pale=ta.TEMPLE, seed=s, count=c, cap=l, thick=t, wide=0.10, pieces=8, loose=0.14, uneven=0.12) for s, c, l, t in ((1, 2300, 1.35, 0.16), (7, 1300, 0.8, 0.03))],
          dict(count=340, long=0.17, wide=0.034, on="skin", where=moustache, go=lambda R, r: np.array([np.sign(R[0]) * 1.0, -0.40, 0.2]) + r.normal(0, 0.10, 3), fringe=0, lift=(0.05, 0.2), pieces=3, clear=0.02, seed=6, pale=lambda R: False),
          dict(count=460, long=0.26, wide=0.050, on="jaw", where=goatee, go=lambda R, r: np.array([-R[0] * 0.8, -1.0, 0.2]) + r.normal(0, 0.10, 3), fringe=0, lift=(0.05, 0.3), pieces=3, clear=0.02, seed=8, pale=lambda R: False)]),
    brows=dict(style="eyebrow009", colour="#130f0d", hairs=420, tall=1.05, wide=0.0028, long=0.085, full=0.75), eyes=dict(colour="grey", iris="#5d6b72"),
)


# ---------------------------------------------------------------- Black Panther

def panther_paint(R):
    t, y, x, z = reach(R), R[:, 1], np.abs(R[:, 0]), R[:, 2]
    yield 1, "#0d0d11", 0.66, 0
    g = lambda d, k=0.013: np.exp(-(d / k) ** 2)
    seams = np.maximum.reduce([g(x - 0.95 - 0.12 * (y - 3)) * (t < 0.02) * (y > 1.6) * (z > -0.3), g(t - 0.45, 0.008), g(t - 1.30, 0.008), g(y - 1.55), g(y + 3.1), g(y + 4.6)])
    yield seams * 0.6, "#33343c", 0.30, 0.2


def wear_panther(w):
    P = zones(panther_paint, vary=0.18, weave=0.05)
    s = ta.suit(w, P, top=6.05, off=0.028, spot="cloth", crease=0.05)
    pe.hang_straight(s, w.k, low=-1.25, full=-0.55, where=lambda R: 0.9 * step(1.75, 1.15, R[:, 1]) * step(0.45, -0.15, R[:, 2]) * (reach(R) < 0.05), only=lambda R: reach(R) < 0.05)  # sturdy cloth over the seat
    ta.gloves(w, zones(lambda R: [(1, "#0d0d11", 0.58, 0)]), lo=1.86)
    ta.boots(w, zones(lambda R: [(1, "#0d0d11", 0.36, 0)]), top=-4.8, off=0.06)
    cat = zones(lambda R: [(1, "#0d0d11", 0.60, 0), (0.5 * np.exp(-((np.abs(R[:, 0]) - 0.42 - 0.25 * (R[:, 1] - 7)) / 0.014) ** 2) * (R[:, 2] > 0.4), "#34353d", 0.3, 0.2)], weave=0.05)
    ta.cowl(w, cat, off=0.075, ease=9, low=5.92, tris=5200)
    ta.lens(w, lambda V, F, R, ao: (np.tile(hexc("#e8ecef"), (len(V), 1)), np.full(len(V), 0.25), np.zeros(len(V))), grow=1.0, out=0.045, slant=0.40, tall=0.155, wide=0.25)
    k, parts = w.k, []
    for s in (1, -1):  # short ears
        c, N = ta.at_skin(w, (0.50 * s, 8.10, 0.35)); d = unit(np.array([0.34 * s, 0.08, 1.0])); a, t = np.linspace(0, 2 * np.pi, 21)[:, None], np.linspace(0, 1, 10)[None]
        r = 0.29 * k * (1 - t) ** 0.72; side, fore = unit(np.cross(d, [0, 1, 0])), None; fore = np.cross(d, side)
        G = c - d * 0.10 * k + d * (t * 0.50 * k * np.ones_like(a))[..., None] + side * (np.cos(a) * r)[..., None] + fore * (np.sin(a) * r * 0.42)[..., None]
        i = np.arange(G.shape[0] * 10).reshape(-1, 10); parts.append((G.reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)))
    V, F = pe.many(parts); w.solid("ears", V, F, spot="gear", tris=700, paint=cat, weight="head")
    # a necklace of silver claws
    rad, zof, mid = ta.trunk(w); parts = []
    for u in np.linspace(-1.02, 1.02, 12):
        z = zof(5.62 - 0.55 * np.cos(u) ** 2 * (abs(u) < 1.57)); r = float(rad(np.array([z]), np.array([u]))[0]) + 0.05 * k; p = np.array([r * np.sin(u), float(mid(z)) - r * np.cos(u), z]); o = unit(np.array([np.sin(u), -np.cos(u), 0.15]))
        parts.append(_claw(p, unit(np.array([np.sin(u) * 0.35, -0.55 * np.cos(u), -1.0])), o, 0.052, 0.0085))
    V, F = pe.many(parts); w.solid("claws", V, F, spot="gear", tris=1500, paint=wd.metal("#c9ccd0", rusty=0.0, shine=0.22), weight="chest")


def _claw(p, d, out, L, r):
    a, t = np.linspace(0, 2 * np.pi, 11)[:, None], np.linspace(0, 1, 8)[None]; s = unit(np.cross(d, out)); rr = r * (1 - t**1.6) + 1e-5
    G = p + d * (t * L * np.ones_like(a))[..., None] + out * (0.30 * L * np.sin(t * np.pi * 0.8) * np.ones_like(a))[..., None] + s * (np.cos(a) * rr)[..., None] + out * (np.sin(a) * rr * 0.7)[..., None]
    i = np.arange(G.shape[0] * 8).reshape(-1, 8)
    return G.reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)


PANTHER = dict(
    height=1.86, body=ta.figure(muscle=0.62, weight=-0.10, ideal=0.6) | FIT, face={"head/head-square": 0.15, "chin/chin-width-incr": 0.15, "ears/both:ear-scale-decr": 1.6, "nose/nose-scale-depth-decr": 0.4},
    swell=pe.bulk(0.14, head=0.98), ease=6, stand=dict(arm=24, fore=(0.12, 0.30), leg=6.0, curl=(28, 62, 84), bow=3.0), relief=1.2, carve=calm_lines(0.1),
    paint=dict(human=True, photo="young_darkskinned_male_diffuse", skin="#4a2f22", rough=0.5, ruddy=0.1), wear=wear_panther, bare=ta.tight_hide(5.9, 1.80, hands=True, head=lambda R: (R[:, 1] > 6.0)), lashes=None, hair=None, brows=None, eyes=dict(colour="brown", iris="#2a1a10"),
)


# ---------------------------------------------------------------- shared pieces for the rest

plain = lambda c, r=0.6, m=0.0, vary=0.18: zones(lambda R: [(1, c, r, m)], vary=vary)
GOLD = lambda shine=0.30: wd.metal("#b9923f", dark="#3c2c12", rusty=0.02, shine=shine)
SILVER = lambda shine=0.26: wd.metal("#b4b9be", dark="#2a2a2c", rusty=0.01, shine=shine)
YOUNG = {"young": 1.0}
line = lambda d, k=0.014: np.exp(-(d / k) ** 2)


def loose(w, col, worn, top=5.9, low=-0.9, arm=1.75, off=0.10, name="tunic", seed=5, paint=None, tris=5200, neck=0.0):
    """An ordinary shirt or tunic that falls from the shoulders."""
    p = w.patch(name, lambda R: (R[:, 1] < top - neck * step(0.6, 0, np.abs(R[:, 0])) * (R[:, 2] > 0.2)) & (R[:, 1] > low) & (reach(R) < arm), lambda R: off + 0.05 * folds_(R) + 0.10 * step(1.8, -0.6, R[:, 1]), level=2, ease=22, spot="cloth", tris=tris, thick=0.006, paint=paint or wd.cloth(col, worn, soak=0.0))
    return p


folds_ = ta.folds


def hero(w, rule, arm=1.55, glove=None, boot=None, belt=None, top=6.0, dip=0.0, glove_lo=1.50, boot_top=-4.5, belt_at=(0.95, 1.55), vary=0.16, metal_belt=False, cuff=0.05, crease=0.07):
    """The common shape of a costume: a painted suit, gloves, boots and a belt."""
    ta.suit(w, zones(rule, vary=vary), top=top, arm=arm if glove else 1.95, dip=dip, crease=crease)
    if glove:
        ta.gloves(w, glove, lo=glove_lo, off=0.06, cuff=cuff)
    if boot:
        ta.boots(w, boot, top=boot_top, cuff=0.05)
    if belt:
        ta.girdle(w, belt, *belt_at, off=0.12)


HANDS = lambda up=5.6, arm=1.42: ta.tight_hide(up, arm)
STAND = dict(arm=23, fore=(0.10, 0.28), leg=5.0, curl=(24, 54, 74), bow=1.0)
LADY = dict(arm=21, fore=(0.10, 0.26), leg=3.5, curl=(18, 40, 54), bow=0.0)
FACE_W = {"head/head-oval": 0.45, "eyes/both:eye-scale-incr": 0.05, "cheek/both:cheek-bones-incr": 0.35, "chin/chin-width-decr": 0.15, "nose/nose-width1-decr": 0.2, "mouth/mouth-upperlip-volume-incr": 0.1}
long_hair = lambda colour, long_=2.6, count=1500, wide=0.17, go=ta.straight, fall=0.55, top=0.0, **more: dict(style=None, colour=colour, contrast=1.05, locks=[
    dict(count=count, long=long_, wide=wide, go=go, fringe=0.4, lift=(0.05, 0.22), pieces=13, clear=0.05, fall=fall, thin=0.45), dict(count=700, long=0.8, wide=0.12, go=go, fringe=0.6, lift=(0.02, 0.12), pieces=6, clear=0.03, seed=6)] + list(more.get("plus", [])))
combed = lambda colour, plus=(), **how: dict(style=None, colour=colour, contrast=1.05, locks=[dict(comb=True, **how), dict(comb=True, **(how | dict(count=int(how.get("count", 2200) * 0.55), thick=0.03, seed=7, wide=0.15))),
    dict(comb=True, **(how | dict(count=1300, thick=0.0, clear=0.012, seed=5, wide=0.15, pieces=5, cap=0.9)))] + list(plus))  # the second lies close to the skin and the third covers it
short_hair = lambda colour, long_=0.6, count=2300, go=pe.messy, lift=(0.2, 0.7), trim=pe.sides, **more: dict(style=None, colour=colour, contrast=1.1, locks=[dict(count=count, long=long_, wide=0.11, go=go, fringe=1.0, lift=lift, pieces=5, clear=0.03, fall=0.22, trim=trim, even=0.8)] + list(more.get("plus", []))) | ({"grey": more["grey"]} if "grey" in more else {})
fringe_lock = lambda long_=0.75: dict(count=520, long=long_, wide=0.12, go=ta.fringe, fringe=0, lift=(0.15, 0.35), pieces=6, clear=0.04, fall=0.30, seed=9, where=ta.BROW)


# ---------------------------------------------------------------- Susan, Valeria and Franklin

def white_suit(R, base="#dcdcd8", dark="#1a1b1f"):
    t, y, x = reach(R), R[:, 1], np.abs(R[:, 0])
    yield 1, base, 0.62, 0
    bands = np.maximum.reduce([line(y - 5.55 + 0.05 * x, 0.05) * (t < 0.02), line(t - 0.55, 0.030), line(t - 0.68, 0.016), band(x - 0.9 - 0.07 * y, -0.025, 0.025, 0.008) * (t < 0.02) * (y > 1.7)])
    yield bands, dark, 0.55, 0


def wear_susan(w):
    hero(w, white_suit, glove=plain("#1b1c20", 0.5), boot=plain("#1b1c20", 0.45), belt=plain("#1b1c20", 0.45), glove_lo=1.44, arm=1.50, top=6.08)
    ta.high_collar(w, plain("#1b1c20", 0.55), high=0.26, spread=0.05, gap=0.12, back=0.2, point=0.0, base=5.85)


SUSAN = dict(
    height=1.74, body=ta.figure("female", {"young": 0.86, "old": 0.14}, muscle=0.15, weight=-0.12, ideal=0.4, cup=-0.15), face=FACE_W | {"head/head-age-incr": 0.12, "chin/chin-height-incr": 0.1, "nose/nose-scale-vert-incr": 0.1, X + "eyebrows-pair:-down": 0.12},
    swell={}, ease=6, stand=LADY, relief=0.4, carve=calm_lines(0.05, 0.10, 0.08), paint=WOMAN | dict(ruddy=0.3, hair="#8a6b42", shaved=0.95), wear=wear_susan, bare=HANDS(5.7, 1.46), lashes="#2a1c12", low_lashes=0.3,
    hair=combed("#b48a50", to=5.25, part=0.24, curl=0.35, count=2300), brows=dict(style="eyebrow003", colour="#6d5233", hairs=360, tall=0.8, wide=0.0024, long=0.065, full=0.6), eyes=dict(colour="blue", iris="#53708a", bright=0.8),
)
SUSAN_BLUE = SUSAN | dict(wear=lambda w: wear_reed(w))


def hem(w, paint, y0=1.05, y1=-3.1, off=0.13, side=0.10, front=0.42, folds=9, deep=0.035, rows=36, cols=132, tris=3600, seed=4):
    """The lower half of a long loose tunic: it hangs straight down from the widest place above it, all round, so that the shape of the hips does not show. side, front: how much wider it is at the bottom."""
    from scipy.spatial import ConvexHull
    n = int(w.levels[2].max()) + 1; S, R = w.S[:n], w.R[:n]; q = (reach(R) < 0.02) & (np.abs(R[:, 0]) < 2.2); S, R = S[q], R[q]
    at = lambda y: float(np.median(S[np.abs(R[:, 1] - y) < 0.10, 2])); z0, z1 = at(y0), at(y1); a = np.linspace(-np.pi, np.pi, cols + 1)[:-1]; d = np.stack([np.sin(a), -np.cos(a)], 1)
    c = np.array([0.0, np.ptp(S[np.abs(S[:, 2] - z0) < 0.02, 1]) / 2 + S[np.abs(S[:, 2] - z0) < 0.02, 1].min()]); G = np.zeros((rows, cols, 3))
    for i, s in enumerate(np.linspace(0, 1, rows)):
        z = z0 + (z1 - z0) * s; h = ConvexHull(S[(S[:, 2] > z - 0.012) & (S[:, 2] < z0 + 0.012), :2] - c).equations; m = d @ h[:, :2].T
        r = np.where(m > 1e-6, -h[:, 2] / np.maximum(m, 1e-6), 9.0).min(1); r = pe.gaussian_filter1d(r, 2.5, mode="wrap") if hasattr(pe, "gaussian_filter1d") else (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
        r = r + w.k * (off + s * (side * np.sin(a) ** 2 + front * np.cos(a) ** 2)); r = r * (1 + deep * s * (np.sin(a * folds + 1.3 * np.sin(2 * a + seed)) + 0.4 * np.sin(a * folds * 2.1 + seed)))
        G[i] = np.column_stack([c + d * r[:, None], np.full(cols, z)])
    p = w.sheet("hem", G, wrap=True, spot="cloth", tris=tris, thick=0.007, paint=paint); long_ = z0 - z1

    def weight(Q, W, names):
        low = step(0.10, 0.95, (z0 - Q[:, 2]) / long_) * 0.7; left = step(-0.07, 0.07, Q[:, 0]); o = np.zeros_like(W)
        o[:, names.index("hips")] = 1 - low; o[:, names.index("thighL")], o[:, names.index("thighR")] = low * left, low * (1 - left); return o
    p["weight"] = weight
    return p


def wear_child(w, base="#dcdcd8"):
    """A long loose tunic to the knee with a belt, over loose trousers and boots."""
    p = loose(w, base, "#c4c2ba", top=6.0, low=0.80, arm=1.88, off=0.10, paint=zones(lambda R: [(1, base, 0.8, 0), (np.maximum(line(R[:, 1] - 5.45, 0.05) * (reach(R) < 0.02), line(reach(R) - 1.70, 0.03)), "#1b1c20", 0.7, 0)])); p["own"] = True
    hem(w, zones(lambda R: [(1, base, 0.8, 0), (line(R[:, 1] - 0.955, 0.012), "#1b1c20", 0.7, 0)]))
    q = w.patch("legs", lambda R: (R[:, 1] < -1.7) & (R[:, 1] > -6.65), lambda R: 0.12 + 0.05 * folds_(R), on="tights", level=2, ease=14, spot="cloth", tris=3200, thick=0.006, paint=plain(base, 0.85)); q["own"] = True
    ta.boots(w, plain("#1b1c20", 0.5), top=-6.1, off=0.22)
    ta.girdle(w, plain("#1b1c20", 0.5), 0.95, 1.25, off=0.20)["own"] = True


KID = dict(ease=6, swell={}, relief=0.1, carve=lambda s: None, stand=dict(arm=20, fore=(0.08, 0.20), leg=3.0, curl=(16, 34, 46), bow=0.0), wear=wear_child, bare=ta.tight_hide(5.6, 1.72))
VALERIA = KID | dict(
    height=1.28, body=ta.figure("female", {"child": 1.0}), face={"head/head-oval": 0.3, "eyes/both:eye-scale-incr": 0.15, "cheek/both:cheek-volume-incr": 0.2}, paint=WOMAN | dict(skin="#cf9e88", ruddy=0.4, pores=0.4, hair="#94754a", shaved=0.95),
    hair=combed("#c09a5c", to=5.35, part=-0.12, count=2200, wide=0.10), lashes="#3a281a", low_lashes=0.2, brows=dict(style="eyebrow003", colour="#806140", hairs=300, tall=0.8, wide=0.0024, long=0.06, full=0.5), eyes=dict(colour="blue", iris="#53708a", bright=0.85),
)
FRANKLIN = KID | dict(
    height=1.42, body=ta.figure("male", {"child": 1.0}), face={"head/head-oval": 0.2, "head/head-round": 0.15, "eyes/both:eye-scale-incr": 0.1}, paint=WOMAN | dict(skin="#cb9880", ruddy=0.4, pores=0.4),
    hair=short_hair("#b08c56", 0.62, 2200), lashes="#3a281a", low_lashes=0.2, brows=dict(style="eyebrow002", colour="#7d5f3d", hairs=300, tall=0.8, wide=0.0024, long=0.06, full=0.5), eyes=dict(colour="blue", iris="#53708a", bright=0.85),
)


# ---------------------------------------------------------------- Thanos and the Cabal

def carve_thanos(s):
    pe.lines(s, 0.5, 0.45, 0.35)
    for x, d in ((0.055, 0.050), (0.155, 0.055), (0.265, 0.050), (0.375, 0.040)):  # deep furrows down the chin
        s.fold(pts=[(x, 6.50, 1.3), (x * 1.05, 6.42, 1.3), (x * 1.06, 6.28, 1.2), (x * 0.95, 6.16, 1.0)], deep=d, wide=0.026, lip=0.6, seed=int(x * 100))


def wear_thanos(w):
    blue, gold = wd.metal("#24304f", dark="#0c0f18", rusty=0.02, shine=0.38), GOLD(0.30)
    ta.suit(w, zones(lambda R: [(1, "#1c2742", 0.55, 0.1)], vary=0.2), top=5.75, arm=1.42, off=0.05, crease=0.05)
    w.patch("breast", lambda R: (R[:, 1] < 5.45 - 0.35 * np.abs(R[:, 0])) & (R[:, 1] > 3.0) & (np.abs(R[:, 0]) < 1.62) & (reach(R) < 0.02), 0.20, level=2, ease=16, spot="gear", tris=2600, thick=0.012, round=0.004, paint=gold)
    w.patch("ribs", lambda R: (R[:, 1] < 3.0) & (R[:, 1] > 1.70) & (np.abs(R[:, 0]) < 0.62) & (R[:, 2] > 0) & (reach(R) < 0.02), 0.18, level=2, ease=16, spot="gear", tris=900, thick=0.010, round=0.003, paint=gold)
    ta.girdle(w, gold, 1.15, 1.66, off=0.22, thick=0.012)
    ta.gloves(w, gold, lo=1.36, off=0.09, cuff=0.12)
    ta.boots(w, gold, top=-4.0, off=0.13, sole="#2a2010", cuff=0.10)
    for s in (1, -1):
        pe.pauldron(w, s, col="#b9923f", plates=3, size=1.02)
        w.pieces[-1]["paint"] = gold
    ta.helmet(w, gold, brim=7.72, back=6.35, off=0.10, cheek=1.30, ease=22, tris=3400, thick=0.010)


THANOS = dict(
    height=2.35, body=b.male(1.0, 0.45) | pe.STRONG, stand=dict(arm=31, fore=(0.10, 0.34), leg=8.0, curl=(34, 82, 110), bow=3.0),
    face={"head/head-square": 0.7, "head/head-age-incr": 0.35, "forehead/forehead-scale-vert-decr": 0.4, "eyebrows/eyebrows-trans-forward": 0.6, "eyebrows/eyebrows-trans-down": 0.45, "eyes/both:eye-push1-in": 0.45, "eyes/both:eye-scale-decr": 0.25, "nose/nose-width1-incr": 0.5, "nose/nose-width3-incr": 0.4, "nose/nose-scale-depth-decr": 0.35,
          "mouth/mouth-scale-horiz-incr": 0.6, "mouth/mouth-upperlip-volume-decr": 0.6, "mouth/mouth-lowerlip-volume-decr": 0.4, "mouth/mouth-angles-down": 0.4, "chin/chin-width-incr": 1.0, "chin/chin-height-incr": 0.75, "chin/chin-bones-incr": 1.0, "chin/chin-prominent-incr": 0.55, "cheek/both:cheek-bones-incr": 0.9, "cheek/both:cheek-volume-decr": 0.5}
    | {k: v * 0.75 for k, v in pe.SCOWL.items()}, swell=pe.bulk(0.72, head=0.97), ease=8, sculpt=pe.slopes(0.32, 0.04, 0.05), relief=2.6, carve=carve_thanos,
    paint=dict(photo="old_lightskinned_male_diffuse", skin="#5c4a78", deep="#332748", light="#80709a", flush="#5a3a62", lips="#4d3a62", nails="#6e6288", vein="#75689a", hair="#1a1424", dirty=0.0, pores=1.4, rough=0.58, grain=0.17), wear=wear_thanos, bare=ta.tight_hide(5.5, 1.38), lashes=None,
    hair=None, brows=None, eyes=dict(colour="brown", white="#c9bfa8", iris="#8a5a22"),
)


def wear_namor(w):
    P = zones(lambda R: [(1, "#121318", 0.42, 0), (band(R[:, 0], -0.05, 0.05, 0.01) * (R[:, 2] > 0) * (R[:, 1] > 1.6) * 0 + line(np.abs(R[:, 0]) - 1.15 - 0.1 * R[:, 1] * (R[:, 1] < 3), 0.03) * (R[:, 1] > 1.7) * (R[:, 2] > 0), "#b08b3a", 0.4, 0.4)])
    ta.suit(w, P, top=6.0, arm=0.02, cut=lambda R: (np.abs(R[:, 0]) > 1.48) & (R[:, 1] > 3.6), off=0.04)
    ta.high_collar(w, zones(lambda R: [(1, "#14151a", 0.5, 0), (step(0.88, 0.93, R[:, 0]), "#b08b3a", 0.35, 0.5)]), high=0.95, spread=0.55, gap=0.75, point=0.45, back=0.6)
    ta.girdle(w, GOLD(), 0.95, 1.55, off=0.13)
    ta.boots(w, plain("#121318", 0.4), top=-4.6)
    for s in (1, -1):
        pe.sleeve(w, 1.52, 1.86, side=s, off=0.12, name=f"bracer{s}", paint=GOLD(), tris=700)


NAMOR = dict(
    height=1.88, body=ta.figure(ages={"young": 0.85, "old": 0.15}, muscle=0.75, weight=-0.15, ideal=0.6) | FIT,
    face={"head/head-triangular": 0.0, "head/head-invertedtriangular": 0.45, "head/head-age-incr": 0.2, "forehead/forehead-scale-vert-incr": 0.2, "eyebrows/eyebrows-angle-up": 0.8, "eyes/both:eye-corner2-up": 0.55, "eyes/both:eye-push1-in": 0.25, "ears/both:ear-shape-pointed": 1.0, "ears/both:ear-scale-vert-incr": 0.5, "nose/nose-greek-incr": 0.4, "nose/nose-width1-decr": 0.25, "cheek/both:cheek-bones-incr": 1.0, "cheek/both:cheek-volume-decr": 0.75, "chin/chin-width-incr": 0.2, "chin/chin-bones-incr": 0.4, "mouth/mouth-angles-down": 0.3, X + "eyebrows-pair:-extern-up": 0.7, X + "eyebrows-pair:-down": 0.35},
    swell=pe.bulk(0.20, head=0.98), ease=6, stand=STAND, relief=1.6, carve=lambda s: (pe.lines(s, 0.35, 0.35, 0.25), s.veins(sk.VEINS, high=0.010)),
    paint=MAN | dict(photo="young_lightskinned_male_diffuse", skin="#ab7b64", ruddy=0.25, hair="#0e0c0c", shaved=0.75), wear=wear_namor, bare=lambda V, F, W: ~(lambda R: (R[:, 1] < 5.5) & (np.abs(R[:, 0]) < 1.36) & (reach(R) < 0.02))(b.base()[0][: b.BODY])[F].all(1), lashes="#120e0c", low_lashes=0.0,
    hair=short_hair("#100e0f", 0.50, 2500, go=pe.swept, lift=(0.05, 0.28)), brows=dict(style="eyebrow009", colour="#0f0c0b", hairs=440, tall=1.1, wide=0.0030, long=0.085, full=0.8), eyes=dict(colour="grey", iris="#5c6a70"),
)


def wear_maker(w):
    P = zones(lambda R: [(1, "#121317", 0.45, 0), (np.maximum(line(np.abs(R[:, 0]) - 0.5 - 0.09 * R[:, 1], 0.028) * (R[:, 1] > 1.7) * (reach(R) < 0.02), line(reach(R) - 0.6, 0.014)), "#7c8187", 0.4, 0.4)])
    ta.suit(w, P, top=6.05, arm=1.95, off=0.045)
    ta.gloves(w, plain("#17181c", 0.4), lo=1.62, off=0.07, cuff=0.05); ta.boots(w, plain("#14151a", 0.4), top=-4.3)
    ta.girdle(w, SILVER(), 0.95, 1.55, off=0.12)
    # a tall smooth helmet that hides the whole head, with one round lens
    k = w.k; rad, zof, mid = ta.trunk(w); zc, zt = zof(6.0), zof(8.40) + 0.95 * k; c0 = float(mid(zof(7.3))) - 0.02
    t, a = np.linspace(0, 1, 60)[:, None], np.linspace(0, 2 * np.pi, 97)[None]
    ex = 0.98 * k * np.interp(t, [0, 0.12, 0.35, 0.7, 0.88, 1], [0.60, 0.74, 0.92, 1.0, 0.80, 0.02]); ey = 1.22 * k * np.interp(t, [0, 0.12, 0.35, 0.7, 0.88, 1], [0.62, 0.78, 0.96, 1.02, 0.80, 0.02])
    z = zc + (zt - zc) * (t + 0.0 * a)
    G = np.stack([ex * np.sin(a), c0 - ey * np.cos(a) - 0.10 * k * np.sin(t * np.pi), z], -1)
    V, F = pe.slab(G[::-1], 0.006); w.solid("helm", V, F, spot="gear", tris=3000, paint=SILVER(0.20), weight="head")
    zi = 34; p = G[zi, 0]; X_, Z_ = np.array([1.0, 0, 0]), np.array([0, 0, 1.0]); aa, tt = np.linspace(0, 2 * np.pi, 49)[:, None], np.linspace(0.01, 1, 16)[None]
    for nm, r0, r1, col, up in (("rim", 0.034, 0.050, plain("#2b2d31", 0.3, 0.8), 0.010), ("lens", 0.0, 0.036, plain("#0a1014", 0.06, 0.0), 0.006)):
        q = r0 + (r1 - r0) * tt; h = up + (0.008 * np.sin(tt * np.pi) if nm == "rim" else 0.010 * (1 - tt**2))
        P2 = p + (np.cos(aa) * q)[..., None] * X_ + (np.sin(aa) * q)[..., None] * Z_ - (h * np.ones_like(aa))[..., None] * np.array([0, 1.0, 0]) + ((np.cos(aa) * q) ** 2 * 5.0)[..., None] * np.array([0, 1.0, 0])
        V, F = pe.slab(P2, 0.004); w.solid(nm, V, F, spot="gear", tris=600, paint=col, weight="head")


MAKER = REED | dict(wear=wear_maker, bare=ta.tight_hide(5.9, 1.80, hands=True, head=lambda R: R[:, 1] > 5.9), hair=None, brows=None, lashes=None, carve=calm_lines(0.2), body=ta.figure(muscle=0.30, weight=-0.15, ideal=0.4) | FIT)


def wear_swan(w):
    hero(w, lambda R: [(1, "#111216", 0.42, 0), (np.maximum(band(np.abs(R[:, 0]) - 0.30 - 0.16 * (R[:, 1] - 1.6), -0.05, 0.05, 0.01) * (R[:, 1] > 1.6) * (R[:, 2] > 0) * (reach(R) < 0.02), 0), "#8f9399", 0.4, 0.3)], glove=plain("#131418", 0.4), boot=plain("#131418", 0.4), belt=SILVER(), top=6.05)
    ta.high_collar(w, plain("#131418", 0.45), high=0.55, spread=0.25, gap=0.6, point=0.3, back=0.7)
    ta.cloak(w, 11.0, wd.cloth("#15161b", "#2b2c33", soak=0.0), half=0.98, flare=0.22, wrap=0.10, folds_=13)


SWAN = dict(
    height=1.78, body=ta.figure("female", muscle=0.2, weight=-0.15, ideal=0.4, cup=-0.2), face=FACE_W | {"cheek/both:cheek-volume-decr": 0.4, "eyebrows/eyebrows-angle-up": 0.5, "chin/chin-triangle": 0.3, X + "eyebrows-pair:-down": 0.35}, swell={}, ease=6, stand=LADY, relief=0.5, carve=calm_lines(0.1, 0.1, 0.05),
    paint=WOMAN | dict(skin="#c3a598", ruddy=0.05, hair="#0f0e11", shaved=1.0), wear=wear_swan, bare=HANDS(5.7, 1.5), lashes="#120e0c", low_lashes=0.4, hair=combed("#131216", to=4.1, back=True, count=2300, wide=0.11), brows=dict(style="eyebrow004", colour="#0f0c0c", hairs=360, tall=0.8, wide=0.0025, long=0.065, full=0.7), eyes=dict(colour="ice", iris="#93a4ad"),
)


def wear_prophet(w):
    ta.suit(w, plain("#1b1a1c", 0.6), top=6.0, arm=1.95)
    ta.boots(w, wd.leather("#1a1512", "#4d3b2b"), top=-4.2); ta.gloves(w, wd.leather("#1a1512", "#4d3b2b"), lo=1.70, off=0.07, cuff=0.05)
    ta.cloak(w, 11.6, wd.cloth("#211d1d", "#463a34", dirt="#5a4636", soak=0.5), half=1.06, flare=0.26, wrap=0.72, folds_=15, deep=0.045)
    ta.high_collar(w, wd.leather("#1d1917", "#4d3b2b"), high=0.7, spread=0.35, gap=0.6)
    skull(w)


def skull(w):
    """A long horned skull of some beast, worn over the face."""
    k = w.k; rad, zof, mid = ta.trunk(w); z0 = zof(7.30); y0 = float(mid(z0)); t, a = np.meshgrid(np.linspace(0, 1, 90), np.linspace(-np.pi, np.pi, 121), indexing="ij"); gone = (np.abs(a) > 2.35) & (t > 0.35)
    for a0, t0, ra, rt in ((0.72, 0.375, 0.30, 0.075), (0.26, 0.86, 0.17, 0.075)):  # the points next to a hole are moved onto its edge
        e = np.hypot((np.abs(a) - a0) / ra, (t - t0) / rt); hole = e < 1; near = ndimage.binary_dilation(hole, np.ones((3, 3))) & ~hole; gone |= hole
        a = np.where(near, np.sign(a) * (a0 + (np.abs(a) - a0) / np.maximum(e, 0.5)), a); t = np.where(near, t0 + (t - t0) / np.maximum(e, 0.5), t)
    # a tapering box: broad at the brow, long at the muzzle
    wide = k * np.interp(t, [0, 0.10, 0.30, 0.48, 0.75, 1], [0.15, 0.80, 1.08, 0.92, 0.58, 0.40]); deep = k * np.interp(t, [0, 0.10, 0.30, 0.48, 0.75, 1], [0.15, 0.95, 1.22, 1.00, 0.55, 0.36])
    cy = y0 - k * np.interp(t, [0, 0.3, 0.6, 1], [0.0, 0.05, 0.62, 1.15]); z = z0 + k * np.interp(t, [0, 0.10, 0.3, 0.6, 1], [1.45, 1.35, 0.85, -0.25, -1.45])
    sq = lambda v: np.sign(v) * np.abs(v) ** 0.78
    def shell(small):
        G = np.stack([small * wide * sq(np.sin(a)), cy - small * deep * sq(np.cos(a)), z], -1)
        G[..., 1] -= 0.10 * k * np.exp(-(a / 0.12) ** 2) * np.interp(t, [0, 0.2, 0.6, 1], [0, 0.6, 1, 0.4]) + 0.10 * k * np.exp(-((np.abs(a) - 0.62) / 0.16) ** 2 - ((t - 0.27) / 0.05) ** 2)
        return G
    V, F = pe.slab(shell(1.0)[::-1], 0.007); keep = np.tile(~gone[::-1].ravel(), 2); F = F[keep[F].all(1)]; V, F, _ = ta._tight(V, F)
    dark = shell(0.86)[8:86, 20:101]; V2, F2 = pe.slab(dark[::-1], 0.003); w.solid("dark", V2, F2, spot="gear", tris=500, paint=plain("#070606", 0.9), weight="head")  # nothing shows through the holes
    w.solid("skull", V, F, spot="gear", tris=5200, paint=wd.bone("#b9ab8c", "#3d3022"), weight="head")
    horns = []
    for s in (1, -1):
        q = np.linspace(0, 1, 26); horns.append(np.stack([s * k * (0.80 + 1.35 * np.sin(q * 1.9)), y0 + k * (0.10 + 0.55 * q**1.5) * 1.0, z0 + k * (0.95 + 1.9 * q**1.7)], 1))
    r = k * 0.27 * (1 - np.linspace(0, 1, 26) ** 1.4 * 0.93); ta.tubes(w, horns, r, wd.bone("#6d5c46", "#231a12"), bone="head", name="horns", tris=1300)


PROPHET = dict(height=1.88, body=ta.figure(muscle=0.35, ideal=0.4) | FIT, face={"ears/both:ear-scale-decr": 1.0}, swell=pe.bulk(0.08, head=0.92), ease=6, stand=STAND, relief=0.6, carve=calm_lines(0.2), paint=MAN, wear=wear_prophet, bare=ta.tight_hide(5.9, 1.80, hands=True), lashes=None, hair=None, brows=None, eyes=dict(colour="blue", iris="#3f5f7d"))


# ---------------------------------------------------------------- the barons

def wear_sinister(w):
    hero(w, lambda R: [(1, "#15161d", 0.38, 0.05), (np.maximum(line(np.abs(R[:, 0]) - 0.75 - 0.1 * (R[:, 1] - 2), 0.02) * (R[:, 1] > 1.7) * (reach(R) < 0.02), 0) * 0.7, "#5a1519", 0.4, 0)], glove=plain("#15161d", 0.32), boot=plain("#15161d", 0.32), belt=wd.metal("#7e1a1f", dark="#25080a", rusty=0.0, shine=0.3), top=6.05)
    ta.high_collar(w, zones(lambda R: [(1, "#15161d", 0.45, 0), (R[:, 2] > 0.5, "#8c1a1f", 0.5, 0)]), high=1.55, spread=0.95, gap=0.80, point=0.35, back=1.0)
    # the cloak hangs in separate ribbons
    G, k = [], w.k; rad, zof, mid = ta.trunk(w); z0 = zof(5.3); rng = np.random.default_rng(4); parts = []
    for i, u in enumerate(np.linspace(-1.35, 1.35, 19)):
        L = (10.5 + rng.uniform(-1.5, 1.2)) * k; t, v = np.linspace(0, 1, 40)[:, None], np.linspace(-1, 1, 5)[None]; a = np.pi - u + v * 0.055
        r0 = float(rad(np.array([z0]), np.array([np.pi - u]))[0]) + 0.16 * k; r = r0 + (0.10 + 0.24 * t + 0.05 * np.sin(t * 7 + i * 1.7)) * np.clip(t * 4, 0, 1) + 0.5 * k * np.clip(t * 6, 0, 1); a = a + 0.10 * np.sin(t * 5 + i)
        P = np.stack([r * np.sin(a), float(mid(z0)) - r * np.cos(a), z0 - L * t + 0.02 * v * np.sin(t * 9 + i)], -1); parts.append(pe.slab(P, 0.004))
    V, F = pe.many(parts); p = w.solid("ribbons", V, F, spot="cloth", tris=5200, paint=plain("#17181f", 0.42)); p["weight"] = lambda Q, W, names: pe._hang(Q, W, names, float(z0))
    p = ta.disc(w, (0, 7.93, 1.35), 0.016, wd.metal("#a01218", dark="#300406", rusty=0.0, shine=0.15), "gem", out=0.002, dome=0.35, bone="head", tris=300)


SINISTER = dict(
    height=1.92, body=ta.figure(muscle=0.45, weight=-0.15, ideal=0.5) | FIT,
    face={"head/head-invertedtriangular": 0.4, "head/head-rectangular": 0.25, "eyebrows/eyebrows-angle-up": 1.0, "eyes/both:eye-corner2-up": 0.4, "eyes/both:eye-push1-in": 0.45, "nose/nose-greek-incr": 0.3, "nose/nose-width1-decr": 0.3, "chin/chin-triangle": 0.4, "chin/chin-height-incr": 0.4, "chin/chin-prominent-incr": 0.35, "cheek/both:cheek-bones-incr": 1.0, "cheek/both:cheek-volume-decr": 0.9, "mouth/mouth-scale-horiz-incr": 0.45, "mouth/mouth-angles-up": 0.35, X + "eyebrows-pair:-extern-up": 0.8, X + "mouth-corner-puller": 0.35},
    swell=pe.bulk(0.12, head=1.0), ease=6, stand=STAND, relief=0.8, carve=lambda s: pe.lines(s, 0.3, 0.7, 0.4), paint=dict(human=True, photo="middleage_lightskinned_male_diffuse", skin="#cfcdca", vein="#9aa0a8", rough=0.5, ruddy=0.0, calm=0.8, hair="#0d0c0e", shaved=0.6), wear=wear_sinister, bare=HANDS(5.7, 1.5), lashes="#0d0b0c", low_lashes=0.5,
    hair=short_hair("#0e0d10", 0.62, 2600, go=pe.swept, lift=(0.03, 0.18), trim=None, plus=[dict(count=700, long=0.46, wide=0.055, on="jaw", where=goatee, go=lambda R, r: np.array([-R[0] * 1.4, -1.0, 0.35]) + r.normal(0, 0.07, 3), fringe=0, lift=(0.05, 0.25), pieces=4, clear=0.02, seed=8)]),
    brows=dict(style="eyebrow009", colour="#0c0b0d", hairs=460, tall=1.0, wide=0.0030, long=0.085, full=0.9), eyes=dict(colour="brown", iris="#7c1518", white="#d8cfcb"),
)


def braddock(R, a="#1d2f66", c="#8e1f24", pale="#d9d9d6"):
    t, y, x, z = reach(R), R[:, 1], np.abs(R[:, 0]), R[:, 2]
    yield 1, a, 0.6, 0
    yield step(4.0, 4.05, y - 0.35 * x) * (t < 0.7), c, 0.6, 0
    cross = np.maximum(band(y - 3.95, -0.10, 0.10) * (t < 0.02), band(x, -1, 0.10) * (y > 1.65))
    yield cross * (t < 0.02), pale, 0.55, 0
    yield band(np.abs(x * 0.9 - np.abs(y - 3.95) * 0.75), -1, 0.05) * (t < 0.02) * (y > 1.65) * (z > -9), pale, 0.55, 0
    yield band(t, 1.02, 1.10, 0.01), pale, 0.55, 0


def wear_brian(w):
    hero(w, braddock, glove=plain("#d6d6d2", 0.55), boot=plain("#8e1f24", 0.42), belt=plain("#d6d6d2", 0.45), glove_lo=1.40, arm=1.45)


def wear_james(w):
    armour(w, "#8c8f94", shine=0.36)
    ta.girdle(w, wd.leather("#2b1f16", "#6b5038"), 1.40, 1.80, off=0.24)


BRIAN = dict(
    height=1.96, body=ta.figure(muscle=0.85, weight=0.1, ideal=0.5) | FIT, face={"head/head-square": 0.4, "chin/chin-width-incr": 0.5, "chin/chin-bones-incr": 0.5, "chin/chin-cleft-incr": 0.4, "cheek/both:cheek-bones-incr": 0.4, "eyebrows/eyebrows-trans-forward": 0.35} | STERN, swell=pe.bulk(0.28, head=0.97), ease=6, stand=STAND, relief=0.9, carve=calm_lines(0.3),
    paint=MAN | dict(photo="young_lightskinned_male_diffuse", skin="#b88871", hair="#7d6137", shaved=0.6, beard="#7d6137", stubble=0.15), wear=wear_brian, bare=HANDS(5.6, 1.42), lashes="#3a2a1a", low_lashes=0.0, hair=short_hair("#8d6c3c", 0.58, 2700, go=pe.swept, lift=(0.04, 0.24), trim=None), brows=dict(style="eyebrow012", colour="#60482a", hairs=400, tall=1.0, wide=0.0028, long=0.08, full=0.7), eyes=dict(colour="blue", iris="#53708a", bright=0.8),
)
JAMES = BRIAN | dict(height=1.86, body=ta.figure(muscle=0.4, ideal=0.4) | FIT, face={"head/head-oval": 0.3, "chin/chin-triangle": 0.25, "cheek/both:cheek-volume-decr": 0.5, "nose/nose-scale-vert-incr": 0.3} | STERN, swell=pe.bulk(0.10, head=1.0), wear=wear_james, bare=ta.tight_hide(5.9, 1.80, hands=True), hair=short_hair("#4a3420", 0.70, 2700, go=pe.swept, lift=(0.04, 0.24), trim=None), brows=dict(style="eyebrow009", colour="#35251a", hairs=400, tall=1.0, wide=0.0028, long=0.08, full=0.7), eyes=dict(colour="brown", iris="#4f3a22"))


def wear_pryor(w):
    ta.suit(w, plain("#17131a", 0.5), top=5.9, arm=1.80, off=0.05, dip=0.35)
    pe.skirt(w, 1.55, 0.95, "#18141b", "#2c2530", flare=0.16, folds=15, deep=0.020, tris=4200, seed=6, tear=0.02)
    ta.girdle(w, GOLD(), 0.95, 1.55, off=0.12); ta.boots(w, plain("#141116", 0.45), top=-4.5)
    ta.cloak(w, 12.0, wd.cloth("#1a151d", "#332a37", soak=0.0), half=1.0, flare=0.26, wrap=0.12, folds_=14)
    ta.high_collar(w, plain("#17131a", 0.45), high=0.9, spread=0.6, gap=0.9, point=0.2)


PRYOR = SWAN | dict(height=1.76, wear=wear_pryor, paint=WOMAN | dict(skin="#c79a86", ruddy=0.25, hair="#5f1c10", shaved=0.95), bare=HANDS(5.3, 1.6), hair=combed("#8a2a14", to=3.9, back=True, count=2500, wide=0.12, thick=0.24, wave=0.35), brows=dict(style="eyebrow004", colour="#4f1f12", hairs=360, tall=0.8, wide=0.0025, long=0.065, full=0.7), eyes=dict(colour="green", iris="#5a7a4c", bright=0.9))


def wear_apocalypse(w):
    steel = wd.metal("#2b3a5c", dark="#0b0f19", rusty=0.03, shine=0.36)
    ta.suit(w, plain("#141a28", 0.5, 0.2), top=5.9, arm=1.45, off=0.05, crease=0.04)
    w.patch("breast", lambda R: (R[:, 1] < 5.55 - 0.25 * np.abs(R[:, 0])) & (R[:, 1] > 1.7) & (np.abs(R[:, 0]) < 1.70) & (reach(R) < 0.02), lambda R: 0.24 + 0.05 * (np.abs((R[:, 1] * 1.6) % 1 - 0.5) > 0.12), level=2, ease=8, spot="gear", tris=3600, thick=0.014, round=0.004, paint=steel)
    ta.girdle(w, wd.metal("#5a5f68", rusty=0.03, shine=0.34), 1.05, 1.70, off=0.34, thick=0.016)
    ta.gloves(w, steel, lo=1.30, off=0.11, cuff=0.14); ta.boots(w, steel, top=-3.7, off=0.16, sole="#10131a", cuff=0.12)
    for s in (1, -1):
        pe.pauldron(w, s, col="#2b3a5c", plates=4, size=1.10); w.pieces[-1]["paint"] = steel
    # thick tubes from the back to the arms
    k, paths = w.k, []
    for s in (1, -1):
        for d in (0.0, 0.16):
            p0, p1 = ta.at_skin(w, (1.0 * s, 4.2 - d, -0.8))[0], ta.at_skin(w, (2.75 * s, 3.8 - d, -0.1))[0]; q = np.linspace(0, 1, 30)[:, None]
            paths.append(p0 + (p1 - p0) * q + np.array([s * 0.5, 1.6, 0.4 - 2.4 * d]) * k * np.sin(q * np.pi) * 0.9)
    ta.tubes(w, paths, 0.020, wd.metal("#3c4048", rusty=0.02, shine=0.42), bone="chest", name="tubes", tris=1800)
    ta.high_collar(w, steel, high=0.95, spread=0.70, gap=0.95, point=0.2, thick=0.012)


APOCALYPSE = THANOS | dict(
    height=2.5, body=b.male(1.0, 0.35) | pe.STRONG, wear=wear_apocalypse, carve=lambda s: (pe.lines(s, 0.5, 0.7, 0.3), [s.fold(pts=[(0.24, 6.72, 1.4), (0.42, 6.62, 1.3), (0.62, 6.60, 1.0)], deep=0.045, wide=0.022, seed=4), s.fold(pts=[(0.20, 6.58, 1.4), (0.36, 6.42, 1.2), (0.46, 6.25, 1.0)], deep=0.040, wide=0.022, seed=5)]),
    face={"head/head-rectangular": 0.7, "head/head-age-incr": 0.35, "eyebrows/eyebrows-trans-forward": 0.6, "eyebrows/eyebrows-angle-up": 0.4, "eyes/both:eye-push1-in": 0.6, "eyes/both:eye-scale-decr": 0.25, "nose/nose-scale-depth-decr": 0.6, "nose/nose-width1-incr": 0.3, "mouth/mouth-scale-horiz-incr": 1.0, "mouth/mouth-upperlip-volume-decr": 0.8, "mouth/mouth-lowerlip-volume-decr": 0.5, "chin/chin-width-incr": 0.8, "chin/chin-height-incr": 0.6, "chin/chin-bones-incr": 1.0, "cheek/both:cheek-bones-incr": 1.0, "cheek/both:cheek-volume-decr": 1.0} | {k: v * 0.8 for k, v in pe.SCOWL.items()},
    paint=dict(photo="old_lightskinned_male_diffuse", skin="#6e7880", deep="#2d3440", light="#98a1a6", flush="#5b6068", lips="#20304e", nails="#545c66", vein="#7f8a98", hair="#0e1016", dirty=0.0, pores=1.2, rough=0.55, grain=0.17), bare=ta.tight_hide(5.6, 1.34), eyes=dict(colour="brown", white="#cfd2cc", iris="#8c1c18"),
    hair=short_hair("#0d0e13", 0.6, 1500, go=pe.swept, lift=(0.02, 0.12), trim=None),
)


def wear_maestro(w):
    pe.trousers(w, "#3a3026", worn="#6d5c46", hem=-4.4, tall=1.2, slack=0.10, puff=0.62)
    ta.girdle(w, wd.leather("#3a291b", "#775a3e"), 1.05, 1.70, off=0.36, thick=0.022)
    ta.cloak(w, 8.6, wd.cloth("#4a1d1c", "#6d3a34", dirt="#4d3a2a", soak=0.4), half=0.98, flare=0.20, wrap=0.06, folds_=12)
    P, k, hs = wd.metal("#8a7340", dark="#2a2011", rusty=0.2, shine=0.42), w.k, []
    for s in (1, -1):
        pe.pauldron(w, s, col="#8a7340", plates=4, size=1.06); w.pieces[-1]["paint"] = P
        p0, N = ta.at_skin(w, (1.95 * s, 5.05, 0.0)); q = np.linspace(0, 1, 22)[:, None]
        for f in (-0.35, 0.35):
            hs.append(p0 + np.array([0, f, 0]) * k + np.array([s * 1.0, 0, 0]) * k * 1.25 * np.sin(q * 1.4) + np.array([0, 0, 1.0]) * k * (0.1 + 1.55 * q**1.8))
        pe.sleeve(w, 1.35, 1.85, side=s, off=0.14, name=f"bracer{s}", paint=P, tris=800)
    ta.tubes(w, hs, k * 0.24 * (1 - np.linspace(0, 1, 22) ** 1.5 * 0.94), wd.bone("#8b7a5c", "#2c2216"), bone="chest", name="spikes", tris=1500)


MAESTRO = pe.HULK | dict(
    height=2.65, face=pe.HULK_FACE | pe.SCOWL | {"head/head-age-incr": 0.8, "cheek/both:cheek-volume-decr": 0.8, "nose/nose-hump-incr": 0.4}, wear=wear_maestro, bare=pe.under(1.15, -2.9), carve=lambda s: (pe.lines(s, 0.75, 0.75, 0.6), s.veins(sk.VEINS)),
    paint=pe.GREEN | dict(hair="#46502f", shaved=0.5), hair=dict(style=None, colour="#a9a69c", contrast=1.0, locks=[dict(count=1300, long=1.9, wide=0.16, go=pe.swept, fringe=0.0, fall=0.45, lift=(0.03, 0.14), pieces=9, clear=0.04, where=lambda R: pe.HAIR(R) * step(7.98, 7.80, R[:, 1] + 0.25 * step(0.0, 0.6, R[:, 2]))), beard(3400, 0.95, 0.095) | dict(pieces=6, trim=None)]),
    brows=dict(style="eyebrow012", colour="#8f8c82", full=0.8, thick=2.2, tall=1.2),
)


# ---------------------------------------------------------------- the Thors

def mail(R):
    """Dark mail or leather with fine rows."""
    yield 1, "#1b1c20", 0.5, 0.25
    yield 0.45 * (np.sin(R[:, 1] * 34) * np.sin((R[:, 0] + R[:, 2]) * 34) > 0.1), "#4c4f55", 0.4, 0.6


def plates_front(w, paint, r=0.050, rows=((4.55, 0.62), (3.75, 0.55), (2.95, 0.48))):
    for i, (y, x) in enumerate(rows):
        for s in (1, -1):
            ta.disc(w, (x * s, y, 1.2), r, paint, f"disc{i}{s}", out=0.030, dome=0.30, ring=0.15)


def wear_thor(w, tunic="#17181c", capecol="#7a1518", helm=True, long_=11.6, wings=1.5, plate=False, arms=None):
    ta.suit(w, zones(mail, vary=0.1), top=5.9, arm=1.90, off=0.045, crease=0.05)
    w.patch("jerkin", lambda R: (R[:, 1] < 5.65 - 0.28 * np.exp(-(R[:, 0] / 0.5) ** 2) * (R[:, 2] > 0)) & (R[:, 1] > -0.75) & (np.abs(R[:, 0]) < 1.72) & (reach(R) < 0.02), lambda R: 0.11 + 0.04 * step(1.4, -0.6, R[:, 1]), level=2, ease=20, spot="gear", tris=3400, thick=0.010, round=0.002, paint=SILVER(0.34) if plate else wd.leather(tunic, "#3f3a36"))
    if not plate:
        plates_front(w, SILVER())
    ta.girdle(w, wd.leather("#3a2516", "#7a5c3c"), 0.98, 1.66, off=0.22, thick=0.012); ta.disc(w, (0, 1.32, 1.3), 0.052, GOLD(), "buckle", out=0.034, dome=0.2, bone="hips", ring=0.25)
    ta.boots(w, wd.leather("#2a1d14", "#6b4f35"), top=-3.9, off=0.11, cuff=0.07)
    for s in (1, -1):
        pe.sleeve(w, 1.36, 1.86, side=s, off=0.12, name=f"bracer{s}", paint=wd.leather("#2a1d14", "#6b4f35") if arms != s else SILVER(), tris=800)
        ta.disc(w, (1.10 * s, 5.10, 0.95), 0.046, SILVER(), f"clasp{s}", out=0.05, dome=0.35, ring=0.2)
    p = pe.cape(w, long_, capecol, capecol, half=1.02, flare=0.34); p["paint"] = wd.cloth(capecol, capecol, soak=0.1); p["cut"] = None; p.pop("cut")
    if helm:
        ta.helmet(w, SILVER(), brim=7.72, back=6.75, off=0.11, cheek=0.0, side=0.05)
        if wings:
            ta.wing(w, SILVER(0.30), long_=wings)


beard_long = lambda n=5200, L=0.95: beard(n, L, 0.060) | dict(pieces=6, trim=lambda R: 0.35 + 0.65 * float(step(6.75, 6.40, R[1])))


def wear_thor_old(w):
    wear_thor(w, tunic="#241d18", capecol="#5b1516", long_=11.2, wings=0, arms=1)
    studs = []  # a studded helmet with small wings
    for a in np.linspace(-1.9, 1.9, 13):
        c, N = ta.at_skin(w, (0.92 * np.sin(a), 7.84, 0.25 + 1.12 * np.cos(a))); studs.append(pe.stud(c + N * 0.012, N, 0.0075, 0.006))
    V, F = pe.many(studs); w.solid("studs", V, F, spot="gear", tris=900, paint=SILVER(), weight="head"); ta.wing(w, SILVER(0.32), long_=0.95, feathers=5)
    hide = wd.leather("#17110d", "#4a382a"); ta.lens(w, hide, out=0.085, lie=0.15, name="patch", sides=(-1,), wide=0.33, tall=0.27, slant=-0.05, at=(0.34, 7.27))
    cord = lambda pts: np.array([c + N * 0.004 for c, N in (ta.at_skin(w, (x, y, 1.32 * max(0.02, 1 - (abs(x) / 1.02) ** 2.4))) for x, y in pts)])
    from scipy.ndimage import gaussian_filter1d
    ta.tubes(w, [gaussian_filter1d(cord([(x, 7.44 + 0.40 * (x + 0.2)) for x in np.linspace(-0.2, 0.98, 26)]), 2.0, axis=0, mode="nearest"), gaussian_filter1d(cord([(x, 7.34 + 0.35 * (-x - 0.55)) for x in np.linspace(-0.55, -0.99, 14)]), 1.5, axis=0, mode="nearest")], 0.0042, hide, bone="head", name="strap", tris=700)


THOR_OLD = dict(
    height=1.96, body=ta.figure(ages={"young": 0.35, "old": 0.65}, muscle=0.85, weight=0.45, ideal=0.2) | FIT, face={"head/head-square": 0.45, "head/head-age-incr": 0.8, "nose/nose-width1-incr": 0.4, "nose/nose-hump-incr": 0.4, "cheek/both:cheek-bones-incr": 0.5, "eyes/both:eye-bag-incr": 0.6, "eyebrows/eyebrows-trans-forward": 0.5} | STERN,
    swell=pe.bulk(0.32, head=0.98), ease=6, stand=STAND, relief=1.0, carve=lambda s: pe.lines(s, 0.6, 0.6, 0.7), paint=MAN | dict(photo="old_lightskinned_male_diffuse", skin="#b27c66", ruddy=0.9, hair="#8c5a44", beard="#8c5a44", stubble=0.6), wear=wear_thor_old, bare=HANDS(5.5, 1.40), lashes="#5a3f30", low_lashes=0.0,
    hair=combed("#9b6552", to=5.35, back=True, thick=0.04, clear=0.012, count=1700, plus=[beard_long()]), brows=dict(style="eyebrow012", colour="#8a5b48", hairs=440, tall=1.2, wide=0.0032, long=0.10, full=0.8), eyes=dict(colour="blue", iris="#53708a", bright=0.7),
)
THOR_YOUNG = dict(
    height=1.92, body=ta.figure(muscle=0.85, weight=-0.05, ideal=0.6) | FIT, face={"head/head-square": 0.3, "chin/chin-width-incr": 0.3, "chin/chin-bones-incr": 0.35, "cheek/both:cheek-bones-incr": 0.4, "eyebrows/eyebrows-trans-forward": 0.2, X + "eyebrows-pair:-down": 0.2}, swell=pe.bulk(0.26, head=0.98), ease=6, stand=STAND, relief=1.1, carve=calm_lines(0.15, 0.15, 0.1),
    paint=MAN | dict(photo="young_lightskinned_male_diffuse", skin="#b98a72", hair="#8a6b40", shaved=0.9), wear=lambda w: wear_thor(w, wings=1.35), bare=HANDS(5.5, 1.40), lashes="#3a2a1a", low_lashes=0.0,
    hair=combed("#ad8a50", to=5.1, back=True, thick=0.04, clear=0.012, count=2000), brows=dict(style="eyebrow009", colour="#6d5230", hairs=400, tall=1.0, wide=0.0028, long=0.08, full=0.7), eyes=dict(colour="blue", iris="#53708a", bright=0.85),
)
THOR_NOVICE = THOR_YOUNG | dict(wear=lambda w: (loose(w, "#6d5f4c", "#8d7f68", top=5.7, low=-1.2, arm=1.0, off=0.12, neck=0.4), pe.trousers(w, "#3b3128", worn="#65543f", hem=-6.6, slack=0.12), ta.girdle(w, wd.leather("#3a2516", "#7a5c3c"), 1.2, 1.6, off=0.28), ta.boots(w, wd.leather("#2a1d14", "#6b4f35"), top=-5.2, off=0.13)), bare=ta.tight_hide(5.0, 0.7))
THOR_MAN = THOR_OLD | dict(  # one of the many Thors: a dark full beard
    height=1.93, body=ta.figure(ages={"young": 0.7, "old": 0.3}, muscle=0.8, weight=0.2, ideal=0.4) | FIT, wear=lambda w: wear_thor(w, tunic="#22252b", capecol="#6b1719", wings=1.2), carve=calm_lines(0.4, 0.35, 0.3), paint=MAN | dict(skin="#a5735b", hair="#2a1c12", beard="#2a1c12", stubble=0.8),
    hair=combed("#2d1f14", to=5.6, back=True, thick=0.04, clear=0.012, count=1700, plus=[beard(5600, 0.55, 0.055)]), brows=dict(style="eyebrow012", colour="#23170f", hairs=440, tall=1.1, wide=0.0030, long=0.09, full=0.8), eyes=dict(colour="brown", iris="#4f3a22"),
)


def wear_jane(w):
    wear_thor(w, tunic="#1b1c22", capecol="#7a1518", helm=False, plate=False)
    ta.helmet(w, SILVER(0.22), brim=7.60, back=6.7, off=0.10, cheek=0.75, side=0.03, tris=3000); ta.wing(w, SILVER(0.26), long_=1.45)


THOR_JANE = dict(
    height=1.80, body=ta.figure("female", muscle=0.55, weight=-0.02, ideal=0.4, cup=-0.2), face=FACE_W | {"chin/chin-bones-incr": 0.2, X + "eyebrows-pair:-down": 0.3}, swell=pe.bulk(0.05, head=1.0), ease=6, stand=LADY, relief=0.7, carve=calm_lines(0.1, 0.1, 0.05), paint=WOMAN | dict(skin="#c08f78", hair="#866638", shaved=0.95), wear=wear_jane, bare=HANDS(5.5, 1.40), lashes="#2a1c12", low_lashes=0.3,
    hair=combed("#aa8448", to=4.5, back=True, thick=0.04, clear=0.012, count=2100), brows=dict(style="eyebrow003", colour="#6d5233", hairs=360, tall=0.8, wide=0.0024, long=0.065, full=0.6), eyes=dict(colour="blue", iris="#53708a", bright=0.85),
)


# ---------------------------------------------------------------- the others from Reed's raft

def wear_carol(w):
    hero(w, lambda R: [(1, "#18264a", 0.5, 0.05), (step(4.55, 4.60, R[:, 1] - 0.10 * np.abs(R[:, 0])) * (reach(R) < 0.55), "#8f1d22", 0.5, 0.05), (line(R[:, 1] - 0.10 * np.abs(R[:, 0]) - 4.57, 0.045) * (reach(R) < 0.55), "#b9923f", 0.35, 0.5)], glove=plain("#8f1d22", 0.42), boot=plain("#8f1d22", 0.40), top=6.08, boot_top=-3.9)
    ta.girdle(w, wd.cloth("#8f1d22", "#a8443f", soak=0.0), 0.85, 1.55, off=0.13); ta.girdle(w, GOLD(), 1.12, 1.26, off=0.17, name="chain", tris=500)


CAROL = SUSAN | dict(height=1.78, body=ta.figure("female", muscle=0.5, weight=-0.08, ideal=0.4, cup=-0.2), face=FACE_W | {"chin/chin-bones-incr": 0.3, "head/head-square": 0.15, X + "eyebrows-pair:-down": 0.3}, relief=0.7, wear=wear_carol, bare=HANDS(5.7, 1.46), hair=combed("#b08c54", to=6.35, back=True, count=2400, wide=0.10, thick=0.20, cap=1.7))


def wear_quill(w):
    ta.suit(w, plain("#26272c", 0.6), top=5.95, arm=1.9, off=0.05); ta.boots(w, wd.leather("#1c1613", "#54402f"), top=-4.2); ta.girdle(w, wd.leather("#2a1d14", "#6b4f35"), 1.25, 1.62, off=0.17)
    coat = wd.leather("#5a1a18", "#8a4238", shine=0.45)
    w.patch("coat", lambda R: (R[:, 1] < 5.85) & (R[:, 1] > 0.6) & (reach(R) < 1.84) & ~((np.abs(R[:, 0]) < 0.42 + 0.03 * (5.8 - R[:, 1])) & (R[:, 2] > 0.1)), lambda R: 0.17 + 0.05 * folds_(R), level=2, ease=16, spot="gear", tris=4200, thick=0.008, paint=coat)
    ta.high_collar(w, coat, high=0.45, spread=0.28, gap=0.55, point=0.2, back=0.5)
    # the long skirts of the coat, open in front
    c, r = pe.ring(w, 1.0, 0.10 * w.k * 1.6); a, t = np.linspace(-np.pi / 2 + 0.42, 1.5 * np.pi - 0.42, 150), np.linspace(0, 1, 46)[:, None]
    q = 0.02 + 0.20 * t + 0.018 * np.clip(t * 3, 0, 1) * np.cos(a * 13); G = np.stack([c[0] + (r[0] + q) * np.cos(a), c[1] + (r[1] + q) * np.sin(a), c[2] - 6.4 * w.k * t * np.ones_like(a)], -1)
    p = w.sheet("tails", G, spot="gear", tris=3000, thick=0.006, paint=coat); p["weight"] = pe._skirt


QUILL = dict(
    height=1.87, body=ta.figure(muscle=0.45, weight=-0.02, ideal=0.5) | FIT, face={"head/head-square": 0.25, "chin/chin-width-incr": 0.3, "cheek/both:cheek-bones-incr": 0.3, "nose/nose-width1-incr": 0.1, X + "eyebrows-pair:-down": 0.15}, swell=pe.bulk(0.10, head=1.0), ease=6, stand=STAND, relief=0.8, carve=calm_lines(0.2),
    paint=MAN | dict(photo="young_lightskinned_male_diffuse", skin="#b58570", hair="#8a6a3c", shaved=0.6, beard="#7d6137", stubble=0.6), wear=wear_quill, bare=ta.tight_hide(5.6, 1.72), lashes="#3a2a1a", low_lashes=0.0, hair=short_hair("#94713e", 0.60, 2700, go=pe.swept, lift=(0.08, 0.36), trim=None), brows=dict(style="eyebrow012", colour="#60482a", hairs=400, tall=1.0, wide=0.0028, long=0.08, full=0.7), eyes=dict(colour="blue", iris="#53708a", bright=0.8),
)


def webbing(R, face=False):
    """A net of fine lines: rays from the middle of the face, and sagging rings between them on the body."""
    x, y, z = np.abs(R[:, 0]), R[:, 1], R[:, 2]
    if face:
        dx, dy = R[:, 0] * 1.35 + 1e-6, y - 7.12; r, a = np.hypot(dx, dy) + 0.9 * np.clip(0.9 - z, 0, 3), np.arctan2(dy, dx); n = 18
        ray = np.abs((a / (2 * np.pi) * n) % 1 - 0.5) * 2; sag = r * (1 + 0.075 * (1 - ray**2))  # rings that hang between the rays
        return np.maximum(line((1 - ray) * np.pi * r / n, 0.011) * (r > 0.06), line((sag * 5.2) % 1 - 0.5, 0.075))
    t = reach(R); a = np.where(t > 0.02, np.arctan2(R[:, 2] - 0.1, y - 4.2) * 3, np.arctan2(R[:, 0], z - 0.1) * 5); q = np.abs((a / 1.05) % 1 - 0.5) * 2
    v = np.where(t > 0.02, t * 12, y * 3.0) - 0.30 * q**2
    return np.maximum(line((1 - q) / 2, 0.050), line((v % 1) - 0.5, 0.075))


def wear_spider(w, main="#8d1a1f", other="#1b2b5e", web="#1a0c0e", red=None):
    def rule(R):
        t, y, x, z = reach(R), R[:, 1], np.abs(R[:, 0]), R[:, 2]
        if red is None:  # red and blue
            yield 1, other, 0.55, 0
            k = np.maximum.reduce([(step(1.45, 1.38, x - 0.12 * (y - 3) * (y > 3)) * (t < 0.02) * (y > 2.9)), step(0.75, 0.68, x) * (t < 0.02) * (y > 1.3) * (z > -9), band(y, 1.25, 1.75) * (t < 0.02), step(0.98, 1.02, t), step(-4.35, -4.42, y), step(5.05, 5.1, y) * (t < 0.6)])
            yield k, main, 0.5, 0
            yield webbing(R) * k * 0.85, web, 0.6, 0
        else:  # black with red lines
            yield 1, main, 0.5, 0
            k = step(4.15, 4.35, y - 0.35 * x + 0.25 * noise(R, 1.5, 5, 2)) * (t < 0.75)
            yield webbing(R) * k, red, 0.5, 0
            yield np.maximum(line(t - 1.72, 0.03), 0), red, 0.5, 0
    ta.suit(w, zones(rule, vary=0.10, weave=0.12), top=6.2, arm=1.95, off=0.022, crease=0.05, tris=12000)
    ta.gloves(w, zones(lambda R: [(1, main, 0.5, 0), (webbing(R) * 0.8 * (red is None), web, 0.6, 0)], vary=0.1), lo=1.88, off=0.030, spot="cloth")
    ta.boots(w, zones(lambda R: [(1, main, 0.5, 0)], vary=0.1), top=-6.6, off=0.05, sole=None, spot="cloth")
    ta.cowl(w, zones(lambda R: [(1, main, 0.5, 0), (webbing(R, True) * (0.85 if red is None else 1.0), web if red is None else red, 0.6, 0)], vary=0.08, weave=0.1), off=0.055, ease=14, low=5.85, spot="gear", tris=6500)
    ta.lens(w, plain("#15151a" if red is None else red, 0.4), grow=1.26, out=0.012, name="rims", slant=0.42, tall=0.20, wide=0.27)
    ta.lens(w, plain("#e6e9ea", 0.22), grow=1.0, out=0.040, name="lens", slant=0.42, tall=0.20, wide=0.27)


SPIDER = dict(
    height=1.78, body=ta.figure(muscle=0.35, weight=-0.30, ideal=0.6) | {k: v * 0.7 for k, v in FIT.items()}, face={"head/head-oval": 0.5, "ears/both:ear-scale-decr": 1.6, "nose/nose-scale-depth-decr": 0.5}, swell=pe.bulk(0.04, head=1.0), ease=6, stand=dict(arm=22, fore=(0.12, 0.28), leg=5.0, curl=(20, 44, 60), bow=2.0), relief=1.0, carve=lambda s: None,
    paint=MAN, wear=wear_spider, bare=ta.tight_hide(5.9, 1.80, hands=True, head=lambda R: R[:, 1] > 5.9), lashes=None, hair=None, brows=None, eyes=dict(colour="brown"),
)
MILES = SPIDER | dict(height=1.70, body=ta.figure(ages={"young": 0.8, "child": 0.2}, muscle=0.15, weight=-0.35, ideal=0.5), wear=lambda w: wear_spider(w, main="#121216", other="#121216", web="#9c1a20", red="#9c1a20"))


def wear_cyclops(w):
    hero(w, lambda R: [(1, "#141519", 0.45, 0), (np.maximum(line(np.abs(R[:, 0]) - 0.15 - 0.33 * np.abs(R[:, 1] - 3.4), 0.05) * (reach(R) < 0.02) * (R[:, 1] > 1.7), 0), "#9c1a20", 0.4, 0)], glove=plain("#9c1a20", 0.4), boot=plain("#9c1a20", 0.4), belt=plain("#9c1a20", 0.4), top=6.1)
    def cross(R):  # two red bands that cross between the eyes
        x, y = np.abs(R[:, 0]), R[:, 1] - 7.28
        return band(np.abs(y) - 0.85 * x, -0.13, 0.13, 0.02) * (R[:, 2] > 0.1)
    ta.cowl(w, zones(lambda R: [(1, "#141519", 0.42, 0), (cross(R), "#a3191d", 0.35, 0.1)]), off=0.055, ease=10, low=5.9, holes=lambda R: (R[:, 1] < 6.95) & (R[:, 2] > 0.55) & (np.abs(R[:, 0]) < 0.62) & (R[:, 1] > 6.1))


CYCLOPS = QUILL | dict(height=1.88, wear=wear_cyclops, body=ta.figure(muscle=0.45, weight=-0.15, ideal=0.5) | FIT, bare=lambda V, F, W: ~(lambda R: ((R[:, 1] < 5.9) | (R[:, 1] > 7.02) | (R[:, 2] < 0.45)))(b.base()[0][: b.BODY])[F].all(1), hair=None, brows=None, lashes=None, face={"head/head-rectangular": 0.35, "chin/chin-width-incr": 0.35, "chin/chin-bones-incr": 0.3, "cheek/both:cheek-volume-decr": 0.4, "ears/both:ear-scale-decr": 1.4, "mouth/mouth-angles-down": 0.3})


# ---------------------------------------------------------------- the Molecule Man, Doom at the end, the gauntlet

def wear_reece(w):
    loose(w, "#26382c", "#4a5a48", top=5.75, low=-1.4, arm=1.84, off=0.13, name="jacket", neck=0.35); pe.trousers(w, "#23302a", worn="#4a5648", hem=-7.0, slack=0.13); ta.boots(w, wd.leather("#1c1613", "#54402f"), top=-6.6, off=0.10)
    w.patch("shirt", lambda R: (R[:, 1] < 5.95) & (R[:, 1] > 4.4) & (reach(R) < 0.02) & (np.abs(R[:, 0]) < 0.9), 0.07, level=2, ease=10, spot="cloth", tris=900, thick=0.003, paint=wd.cloth("#8b8878", "#a5a292", soak=0.0))


REECE = dict(
    height=1.73, body=ta.figure(ages={"young": 0.62, "old": 0.38}, muscle=-0.45, weight=-0.55), face={"head/head-oval": 0.4, "head/head-age-incr": 0.6, "forehead/forehead-scale-vert-incr": 0.4, "eyes/both:eye-push1-in": 0.45, "eyes/both:eye-bag-incr": 0.8, "nose/nose-scale-vert-incr": 0.3, "nose/nose-width1-decr": 0.2, "nose/nose-hump-incr": 0.3, "chin/chin-width-decr": 0.3, "chin/chin-prominent-decr": 0.2, "cheek/both:cheek-volume-decr": 1.0, "cheek/both:cheek-bones-incr": 0.6, "mouth/mouth-upperlip-volume-decr": 0.4, "ears/both:ear-scale-incr": 0.3, X + "eyebrows-pair:-extern-up": 0.0},
    swell={}, ease=6, stand=dict(arm=18, fore=(0.08, 0.20), leg=3.5, curl=(18, 40, 52), bow=5.0), relief=0.3, carve=lambda s: pe.lines(s, 0.35, 0.65, 0.6), paint=MAN | dict(skin="#b58c78", ruddy=0.35, hair="#6b5236", shaved=0.2, beard="#5a4430", stubble=0.5), wear=wear_reece, bare=ta.tight_hide(5.0, 1.72), lashes="#4a3826", low_lashes=0.0,
    hair=short_hair("#75593a", 0.72, 1900, lift=(0.2, 0.8), trim=None), brows=dict(style="eyebrow002", colour="#5a4430", hairs=320, tall=0.9, wide=0.0026, long=0.07, full=0.5), eyes=dict(colour="brownlight", iris="#7a6040"),
)


def wear_doom_end(w):
    armour(w); pe.skirt(w, 1.95, 0.55, "#33502f", "#5d6e4a", flare=0.10, folds=13, deep=0.020, tris=3600, seed=4, tear=0.0)
    ta.girdle(w, wd.leather("#3a2a1c", "#7a5c3c"), 1.20, 1.88, off=0.24, thick=0.012); ta.disc(w, (0, 1.55, 1.35), 0.050, GOLD(), "buckle", out=0.030, dome=0.12, bone="hips", ring=0.2)
    ta.cloak(w, 13.0, wd.cloth("#2f4a2b", "#5d6e4a", soak=0.1), half=1.10, flare=0.30, wrap=0.42, folds_=17, deep=0.055)
    # the hood lies folded back round the neck
    y = np.linspace(6.05, 4.8, 40); r = 0.34 + 0.52 * np.exp(-((y - 5.62) / 0.24) ** 2) + 0.10 * np.sin(y * 17); G = ta.shell(w, y, r, np.interp(y, [4.8, 5.4, 6.05], [0.55, 0.42, 0.75]), wave=0.05, waves=9); p = w.sheet("cowl", G, spot="cloth", tris=4000, thick=0.012, paint=wd.cloth("#2f4a2b", "#5d6e4a", soak=0.0)); p["weight"] = "chest"
    for s in (1, -1):
        ta.disc(w, (0.80 * s, 5.02, 1.0), 0.050, GOLD(), f"clasp{s}", out=0.055, dome=0.35, ring=0.25)


DOOM_END = DOOM | dict(
    face={"head/head-square": 0.25, "head/head-rectangular": 0.25, "head/head-age-incr": 0.25, "chin/chin-width-incr": 0.4, "chin/chin-bones-incr": 0.5, "chin/chin-height-incr": 0.2, "chin/chin-cleft-incr": 0.2, "eyebrows/eyebrows-trans-forward": 0.35, "eyes/both:eye-push1-in": 0.35, "nose/nose-greek-incr": 0.5, "nose/nose-scale-vert-incr": 0.2, "cheek/both:cheek-bones-incr": 0.6, "cheek/both:cheek-volume-decr": 0.30,
          # he smiles, and laughs once his jaw opens: the last picture of the story
          "expression/units/caucasian/mouth-corner-puller": 0.85, "expression/units/caucasian/mouth-elevation": 0.20, "expression/units/caucasian/eyebrows-left-up": 0.45, "expression/units/caucasian/eyebrows-right-up": 0.45},
    wear=wear_doom_end, bare=ta.tight_hide(5.6, 1.80, hands=True), paint=MAN | dict(skin="#ad7b63", ruddy=0.3, hair="#241811", shaved=0.7), carve=calm_lines(0.25, 0.3, 0.3), lashes="#17100c", low_lashes=0.0, hair=short_hair("#2a1c13", 0.70, 2400, go=pe.swept, lift=(0.12, 0.45), trim=None), brows=dict(style="eyebrow012", colour="#1f150e", hairs=420, tall=1.05, wide=0.0030, long=0.08, full=0.7), eyes=dict(colour="brown", iris="#4a2f1c"),
)


def wear_gauntlet(w):
    wear_panther(w); gold = GOLD(0.22)
    w.patch("gauntlet", lambda R: (reach(R) > 1.45) & (R[:, 0] > 0), lambda R: 0.085 + 0.10 * step(1.62, 1.45, reach(R)), level=2, ease=3, spot="gear", tris=3000, thick=0.006, round=0.002, paint=gold)
    n = int(w.levels[2].max()) + 1; R, S = w.R[:n], w.S[:n]; N = b.normals(S, w.levels[2])
    for i, col in enumerate(("#7a2ab0", "#2b55c8", "#c02424", "#d07a1c", "#2f9a42")):  # stones on the knuckles and the back of the hand
        base = [J_(f"joint-l-finger-{f}-1") for f in (2, 3, 4, 5)] + [(J_("joint-l-finger-3-1") + J_("joint-l-hand")) / 2]
        j = np.argsort(((R - base[i]) ** 2).sum(1) - 0.0)[:400]; j = j[np.argmax((N[j] * unit(np.array([0.55, 0.0, 0.85]))).sum(1))]
        X_ = unit(np.cross([0.1, 0.2, 1.0], N[j])); Y_ = np.cross(N[j], X_); a, t = np.linspace(0, 2 * np.pi, 25)[:, None], np.linspace(0.01, 1, 8)[None]; r = 0.0085 if i < 4 else 0.014
        P = S[j] + N[j] * 0.011 + (np.cos(a) * t * r)[..., None] * X_ + (np.sin(a) * t * r)[..., None] * Y_ + (0.7 * r * np.sqrt(np.clip(1 - t**2, 0, 1)) * np.ones_like(a))[..., None] * N[j]
        V, F = pe.slab(P[::-1], 0.002); w.solid(f"stone{i}", V, F, spot="gear", tris=160, paint=plain(col, 0.08, 0.0, 0.0), weight="handL")


J_ = lambda n: ta.J(n)
PANTHER_GOLD = PANTHER | dict(wear=wear_gauntlet)


# ---------------------------------------------------------------- Galactus, and a man of fire

def wear_galactus(w):
    P, blue = wd.metal("#4a2f6b", dark="#170d25", rusty=0.02, shine=0.36), wd.metal("#2c3f80", dark="#0c1228", rusty=0.02, shine=0.34)
    ta.suit(w, plain("#2b2148", 0.45, 0.3), top=6.0, arm=1.4, off=0.06, crease=0.03)
    w.patch("breast", lambda R: (R[:, 1] < 5.6) & (R[:, 1] > 2.2) & (np.abs(R[:, 0]) < 1.7) & (reach(R) < 0.02), lambda R: 0.26 + 0.05 * (np.abs(R[:, 0]) > 0.55), level=2, ease=14, spot="gear", tris=2600, thick=0.014, round=0.004, paint=P)
    ta.girdle(w, blue, 1.0, 1.9, off=0.32, thick=0.016); ta.gloves(w, blue, lo=1.2, off=0.12, cuff=0.2); ta.boots(w, blue, top=-3.4, off=0.17, sole="#141a30", cuff=0.16)
    pe.skirt(w, 1.2, 0.30, "#3a2857", "#4d3a6b", flare=0.12, folds=9, deep=0.012, tris=1800, seed=2, tear=0.0)
    for s in (1, -1):
        pe.pauldron(w, s, col="#4a2f6b", plates=4, size=1.16); w.pieces[-1]["paint"] = P
    ta.helmet(w, P, brim=7.62, back=6.3, off=0.13, cheek=1.35, ease=22, tris=3600, thick=0.012, side=0.04)
    k = w.k; parts = []
    for s in (1, -1):  # two tall blades that stand out from the sides of the helmet
        c = ta.at_skin(w, (0.95 * s, 7.6, 0.0))[0]; t, v = np.linspace(0, 1, 24)[:, None], np.linspace(-1, 1, 9)[None]; W_ = k * 0.42 * (1 - 0.55 * t)
        parts.append(pe.slab(c + np.stack([s * k * (0.12 + 0.75 * np.sin(t * 1.35)) * np.ones_like(v), v * W_, k * (-0.25 + 2.1 * t**1.2) * np.ones_like(v)], -1), 0.014))
    V, F = pe.many(parts); w.solid("blades", V, F, spot="gear", tris=1200, paint=P, weight="head")


GALACTUS = dict(
    height=2.2, body=b.male(0.9, 0.35) | pe.STRONG, face={"head/head-square": 0.5, "head/head-age-incr": 0.35, "chin/chin-width-incr": 0.6, "chin/chin-bones-incr": 0.6, "eyebrows/eyebrows-trans-forward": 0.5, "eyes/both:eye-push1-in": 0.5, "mouth/mouth-angles-down": 0.4, "mouth/mouth-upperlip-volume-decr": 0.5} | STERN, swell=pe.bulk(0.42, head=0.97), ease=8, stand=dict(arm=28, fore=(0.10, 0.30), leg=6.0, curl=(30, 70, 96), bow=0.0), relief=1.0, carve=calm_lines(0.5, 0.5, 0.3),
    paint=dict(human=True, photo="old_lightskinned_male_diffuse", skin="#94665a", rough=0.55, ruddy=0.2, calm=0.7), wear=wear_galactus, bare=ta.tight_hide(5.6, 1.34), lashes=None, hair=None, brows=None, eyes=dict(colour="ice", iris="#c8d4dc"),
)
JOHNNY = SPIDER | dict(wear=lambda w: ta.suit(w, plain("#c05a18", 0.6), top=5.95, arm=1.95), bare=ta.tight_hide(5.6, 1.85), face={"head/head-oval": 0.3, "chin/chin-width-incr": 0.2}, height=1.80)
CAST = "reed doom strange panther thanos susan valeria franklin maker reece sinister thor_old thor_young thor_man thor_jane thor_novice namor brian james spider miles carol quill cyclops swan prophet pryor apocalypse maestro doom_green doom_end panther_gold galactus johnny susan_blue".split()


def clean_rims(wear):
    """Belts, helmets and hems of this cast keep clean edges."""
    def f(w):
        w.rim = True
        return wear(w)
    return f


for _r in [v for k, v in list(globals().items()) if k.isupper() and isinstance(v, dict) and "wear" in v]:
    _r["wear"] = clean_rims(_r["wear"])
