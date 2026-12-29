"""From recipe to game model: paints the skin from photographs, bakes the fine shape into pictures, adds eyes, lashes,
brows, hair, teeth and clothes, gives it a skeleton and writes one .glb.

python scripts/human/finish.py hulk [picture size]
"""
import json
import struct
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from numba import njit, prange
from scipy.ndimage import distance_transform_edt, gaussian_filter

import body as b
import people
from skin import cells, noise, step

ROOT = Path(__file__).resolve().parent.parent.parent
TMP, OUT = ROOT / "scripts" / "bake" / "raw" / "people", ROOT / "public" / "assets" / "models" / "cast"
SKINS = {p.stem: p for p in [*b.SYSTEM.glob("skins/*/*.png"), *b.RAW.glob("skins02/skins/*/*.png")]}

# ---------------------------------------------------------------- skeleton: 163 bones become the few the app moves

BONES = [("hips", None, "root"), ("spine", "hips", "spine05"), ("chest", "spine", "spine03"), ("neck", "chest", "neck01"), ("head", "neck", "head"), ("jaw", "head", "jaw")]
for s in "LR":
    BONES += [(f"eye{s}", "head", f"eye.{s}"), (f"lid{s}", "head", f"eye.{s}"), (f"arm{s}", "chest", f"upperarm01.{s}"), (f"fore{s}", f"arm{s}", f"lowerarm01.{s}"), (f"hand{s}", f"fore{s}", f"wrist.{s}"),
              (f"knuck{s}", f"hand{s}", f"finger3-1.{s}"), (f"tips{s}", f"knuck{s}", f"finger3-2.{s}"), (f"side{s}", f"hand{s}", f"finger2-1.{s}"),  # "side" only marks the line the fingers curl about
              (f"thumb{s}", f"hand{s}", f"finger1-2.{s}"), (f"nail{s}", f"thumb{s}", f"finger1-3.{s}"),
              (f"thigh{s}", "hips", f"upperleg01.{s}"), (f"shin{s}", f"thigh{s}", f"lowerleg01.{s}"), (f"foot{s}", f"shin{s}", f"foot.{s}")]
NAMES = [n for n, *_ in BONES]


def bone_of(n):
    s = n[-1] if n[-2:] in (".L", ".R") else ""
    k = n[:-2] if s else n
    if k in ("root", "pelvis"):
        return "hips"
    if k in ("spine05", "spine04"):
        return "spine"
    if k.startswith(("spine", "clavicle", "shoulder", "breast")):
        return "chest"
    if k in ("neck01", "neck02"):
        return "neck"
    if k in ("jaw", "special04", "oris01", "oris02", "oris06", "oris07") and not (k == "oris06" and not s):
        return "jaw"
    if k.startswith("tongue"):
        return "jaw"
    if k == "orbicularis03":
        return f"lid{s}"
    if k == "eye":
        return f"eye{s}"
    if k.startswith("finger") and k[6] != "1":
        return f"{'knuck' if k.endswith('-1') else 'tips'}{s}"
    if k in ("finger1-2", "finger1-3"):
        return f"{'thumb' if k[-1] == '2' else 'nail'}{s}"
    for a, c in (("upperarm", "arm"), ("lowerarm", "fore"), ("wrist", "hand"), ("metacarpal", "hand"), ("finger", "hand"), ("upperleg", "thigh"), ("lowerleg", "shin"), ("foot", "foot"), ("toe", "foot")):
        if k.startswith(a):
            return f"{c}{s}"
    return "head"


def weights():
    names, W = b.owners()
    out = np.zeros((W.shape[0], len(NAMES)))
    for j, n in enumerate(names):
        q = slice(W.indptr[j], W.indptr[j + 1])
        out[W.indices[q], NAMES.index(bone_of(n))] += W.data[q]
    return out


# ---------------------------------------------------------------- pictures

@njit(cache=True)
def paint(UV, F, FT, A, px, im, hit):
    """Spreads values from the finest mesh over the picture."""
    m = A.shape[1]
    for q in range(len(F)):
        for a, c, e in ((0, 1, 2), (0, 2, 3)):
            i, j, k = F[q, a], F[q, c], F[q, e]
            u, v, w = FT[q, a], FT[q, c], FT[q, e]
            x0, y0, x1, y1, x2, y2 = UV[u, 0] * px, UV[u, 1] * px, UV[v, 0] * px, UV[v, 1] * px, UV[w, 0] * px, UV[w, 1] * px
            d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(d) < 1e-14:
                continue
            for r in range(max(0, int(np.floor(min(y0, y1, y2) - 0.5))), min(px, int(max(y0, y1, y2) + 1.5))):
                for s in range(max(0, int(np.floor(min(x0, x1, x2) - 0.5))), min(px, int(max(x0, x1, x2) + 1.5))):
                    X, Y = s + 0.5, r + 0.5
                    f = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / d
                    g = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / d
                    h = 1 - f - g
                    if f >= -0.02 and g >= -0.02 and h >= -0.02:
                        hit[r, s] = True
                        for z in range(m):
                            im[r, s, z] = f * A[i, z] + g * A[j, z] + h * A[k, z]


@njit(cache=True)
def turned(N, P, NL, UV, F, FT, px, M):
    """Writes the fine direction in each triangle's own axes, worked out the same way three.js will read them."""
    for q in range(len(F)):
        for a, c, e in ((0, 1, 2), (0, 2, 3)):
            i, j, k, u, v, w = F[q, a], F[q, c], F[q, e], FT[q, a], FT[q, c], FT[q, e]
            x0, y0, x1, y1, x2, y2 = UV[u, 0] * px, UV[u, 1] * px, UV[v, 0] * px, UV[v, 1] * px, UV[w, 0] * px, UV[w, 1] * px
            d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(d) < 1e-14:
                continue
            p0, p1, p2 = P[j, 0] - P[i, 0], P[j, 1] - P[i, 1], P[j, 2] - P[i, 2]
            r0, r1, r2 = P[k, 0] - P[i, 0], P[k, 1] - P[i, 1], P[k, 2] - P[i, 2]
            s0, s1, t0, t1 = UV[v, 0] - UV[u, 0], UV[w, 0] - UV[u, 0], UV[v, 1] - UV[u, 1], UV[w, 1] - UV[u, 1]
            for r in range(max(0, int(np.floor(min(y0, y1, y2) - 0.5))), min(px, int(max(y0, y1, y2) + 1.5))):
                for s in range(max(0, int(np.floor(min(x0, x1, x2) - 0.5))), min(px, int(max(x0, x1, x2) + 1.5))):
                    X, Y = s + 0.5, r + 0.5
                    f = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / d
                    g = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / d
                    h = 1 - f - g
                    if f < -0.02 or g < -0.02 or h < -0.02:
                        continue
                    n0, n1, n2 = f * NL[i, 0] + g * NL[j, 0] + h * NL[k, 0], f * NL[i, 1] + g * NL[j, 1] + h * NL[k, 1], f * NL[i, 2] + g * NL[j, 2] + h * NL[k, 2]
                    z = 1 / np.sqrt(n0 * n0 + n1 * n1 + n2 * n2 + 1e-20)
                    n0, n1, n2 = n0 * z, n1 * z, n2 * z
                    a0, a1, a2 = r1 * n2 - r2 * n1, r2 * n0 - r0 * n2, r0 * n1 - r1 * n0
                    b0, b1, b2 = n1 * p2 - n2 * p1, n2 * p0 - n0 * p2, n0 * p1 - n1 * p0
                    T0, T1, T2 = a0 * s0 + b0 * s1, a1 * s0 + b1 * s1, a2 * s0 + b2 * s1
                    B0, B1, B2 = a0 * t0 + b0 * t1, a1 * t0 + b1 * t1, a2 * t0 + b2 * t1
                    big = max(T0 * T0 + T1 * T1 + T2 * T2, B0 * B0 + B1 * B1 + B2 * B2)
                    if big <= 0:
                        continue
                    z = 1 / np.sqrt(big)
                    T0, T1, T2, B0, B1, B2 = T0 * z, T1 * z, T2 * z, B0 * z, B1 * z, B2 * z
                    m0, m1, m2 = M[r, s, 0], M[r, s, 1], M[r, s, 2]
                    # both picture axes lie flat on the surface, so a 2 by 2 solve is enough
                    tt, bb, tb = T0 * T0 + T1 * T1 + T2 * T2, B0 * B0 + B1 * B1 + B2 * B2, T0 * B0 + T1 * B1 + T2 * B2
                    mt, mb, mn = m0 * T0 + m1 * T1 + m2 * T2, m0 * B0 + m1 * B1 + m2 * B2, m0 * n0 + m1 * n1 + m2 * n2
                    D = tt * bb - tb * tb
                    if abs(D) < 1e-9:
                        continue
                    N[r, s, 0], N[r, s, 1], N[r, s, 2] = (mt * bb - mb * tb) / D, (mb * tt - mt * tb) / D, max(mn, 0.12)


lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 0.0031308) ** (1 / 2.4) - 0.055)
hexc = lambda s: lin(np.array([int(s[i : i + 2], 16) / 255 for i in (1, 3, 5)]))
mix = lambda a, c, t: a + (c - a) * t[..., None]


def picture(path, px=None, alpha=False):
    im = cv2.imread(str(path), cv2.IMREAD_UNCHANGED if alpha else cv2.IMREAD_COLOR)
    im = im[..., [2, 1, 0, 3]] if alpha and im.shape[-1] == 4 else im[..., [2, 1, 0]]
    if px and im.shape[0] != px:
        im = cv2.resize(im, (px, px), interpolation=cv2.INTER_AREA if im.shape[0] > px else cv2.INTER_CUBIC)
    return im.astype(np.float32) / 255


def blur(x, s, m=None):
    def k(a):
        a = a.astype(np.float32)
        z = max(1, int(s / 6))  # wide blurs give the same answer on a smaller picture, far sooner
        if z == 1:
            return cv2.GaussianBlur(a, (0, 0), s)
        r, c = a.shape[:2]
        return cv2.resize(cv2.GaussianBlur(cv2.resize(a, (c // z, r // z), interpolation=cv2.INTER_AREA), (0, 0), s / z), (c, r), interpolation=cv2.INTER_CUBIC)
    return k(x) if m is None else k(x * m[..., None] if x.ndim == 3 else x * m) / np.maximum(k(m.astype(np.float32)), 1e-3)[(...,) + ((None,) if x.ndim == 3 else ())]


def scalp(R):
    """Where hair grows: above a slope from the brow down to the nape, but not on the ears."""
    return step(-0.05, 0.10, R[..., 1] - hairline(R))


def hairline(R):
    x, y, z = np.moveaxis(R, -1, 0)
    return 6.72 + (z + 0.9) * 0.60 + 0.10 * np.cos(x * 5) - 0.26 * step(0.65, 1.2, z) * step(0.80, 0.40, np.abs(x))


def evened(im, img_uv, f, n, hit, px, turns=6):
    """Photographs disagree a little where picture edges meet. Broad tones are averaged on the body instead, so no line shows."""
    m = hit.astype(np.float32)
    broad = blur(im, px / 170, m)
    v = b.onto(n, f.F, f.FT, b.look_up(spread(broad, hit), img_uv))
    E, _ = b.edges(f.F)
    d = np.maximum(np.bincount(E.ravel(), minlength=n), 1)
    for _ in range(turns):
        v = 0.5 * v + 0.5 * (np.bincount(E[:, 0], v[E[:, 1]], n) + np.bincount(E[:, 1], v[E[:, 0]], n)) / d
    out, h2 = np.zeros((px, px, 1), np.float32), np.zeros((px, px), bool)
    paint((img_uv * [1, -1] + [0, 1]).astype(np.float64), f.F, f.FT, v.reshape(-1, 1).astype(np.float64), px, out, h2)
    return im - broad + out[..., 0]


def skin_pictures(who, img, hit, px, even=lambda x: x):
    """Colour and roughness. The photograph gives pores, lips, nails and flushes; the recipe gives the pigment."""
    p = who["paint"]
    N, R, blood, h, bulge = img[..., :3], img[..., 3:6], img[..., 6], img[..., 7], img[..., 8]
    # where each point sits in the original photographs
    mx, my = spread(img[..., 9], hit) * 2048 - 0.5, (1 - spread(img[..., 10], hit)) * 2048 - 0.5
    pick = lambda a: cv2.remap(a, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    mask = lambda n, _=0: np.clip(pick(picture(b.DATA / "textures" / f"mpfb_{n}.jpg", 2048)[..., 0]), 0, 1)
    ph = np.clip(pick(lin(picture(SKINS[p["photo"]], 2048)).astype(np.float32)), 0.0005, 1)
    m = hit.astype(np.float32)
    L = ph @ np.array([0.30, 0.59, 0.11], np.float32)
    fine = np.clip(np.exp(even(np.log(np.clip(L / np.maximum(blur(L, px / 34, m), 1e-3), 0.2, 3)))), 0.35, 1.9)
    red = np.log(np.maximum(ph[..., 0], 1e-3) / np.maximum(ph[..., 1], 1e-3))
    flush = np.clip((blur(red, px / 700, m) - np.median(red[hit])) * 2.4, -0.6, 1.6)
    flush = even(flush)
    lips, nails, inner, ears = mask("lips", px), np.maximum(mask("fingernails", px), mask("toenails", px)), mask("inside-mouth", px), mask("ears", px)
    flat = R.reshape(-1, 3)
    n = lambda f, s, o: noise(flat, f, s, o).reshape(px, px)
    big, mid, small, dust = n(1.1, 11, 4), n(4.5, 21, 4), n(17.0, 31, 3), n(95.0, 41, 2)
    rise = (h - blur(h, px / 160, m)) * 26
    pit, crest = np.clip(-rise, 0, 1), np.clip(rise, 0, 1)  # inside of folds, and their tops
    # pores and the net of fine lines between them: small and close on the face, wider on the body
    y, z, x = R[..., 1], R[..., 2], np.abs(R[..., 0])
    face = step(5.9, 6.25, y)
    front = face * step(0.35, 0.9, z)
    pores = np.zeros((px, px), np.float32)
    lines_ = np.zeros((px, px), np.float32)
    for f, k in ((58.0, front), (24.0, 1 - front)):
        c = cells(flat, f, 7).reshape(px, px, 2)
        pores += k * np.exp(-((c[..., 0] / 0.30) ** 2))
        lines_ += k * step(0.16, 0.02, c[..., 1] - c[..., 0])
    nose = front * step(0.75, 0.20, x) * step(6.55, 6.85, y) * step(7.75, 7.3, y)
    deep = (0.35 + 0.35 * front + 0.5 * nose * p.get("nose", 1)) * np.clip(0.8 + mid * 1.5, 0.2, 1.5)
    if p.get("human"):
        C = ph * hexc(p["skin"]) / np.median(ph[hit], 0)
        C = mix(C, C * [1.16, 0.74, 0.66], np.clip(flush, 0, 1) * 0.45 * p.get("ruddy", 1))
        C = mix(C, C * [0.90, 1.10, 1.10], np.clip(flush, 0, 1) * p.get("calm", 0))  # the man in the photograph has a red nose
        # blood near the surface on nose, cheeks and ears; cooler round the eyes and where a beard grows
        warm = front * (np.exp(-((x - 0.42) / 0.20) ** 2 - ((y - 7.02) / 0.17) ** 2) + 1.1 * np.exp(-(x / 0.16) ** 2 - ((y - 6.95) / 0.14) ** 2)) + ears * 0.8
        C = mix(C, C * [1.10, 0.76, 0.70], np.clip(warm * (0.75 + mid), 0, 1) * 0.55 * p.get("ruddy", 1))
        C = mix(C, C * [0.80, 0.72, 0.76], np.clip(front * np.exp(-((x - 0.31) / 0.20) ** 2 - ((y - 7.22) / 0.10) ** 2), 0, 1) * 0.5)
    else:
        C = np.empty((px, px, 3), np.float32)
        C[:] = hexc(p["skin"])
        C = mix(C, np.broadcast_to(hexc(p["deep"]), C.shape), np.clip(0.42 - big * 1.6 - mid * 0.6, 0, 1) * 0.75 * p.get("mottle", 0.6))
        C = mix(C, np.broadcast_to(hexc(p["light"]), C.shape), np.clip(0.30 + big * 1.3 + mid * 0.9, 0, 1) * 0.55 * p.get("mottle", 0.6))
        C = mix(C, np.broadcast_to(hexc(p["flush"]), C.shape), np.clip(flush, 0, 1) * p.get("flushed", 0.5))
        if p.get("belly"):  # water creatures: pale below, dark and banded above
            y, z = R[..., 1], R[..., 2]
            pale = step(0.05, 0.75, -N[..., 1] - 0.25 * np.clip(N[..., 2], 0, 1) + 0.35 * mid) * step(-7.5, -3.0, y) * step(3.1, 2.0, np.abs(R[..., 0])) * step(7.35, 6.7, y)
            band = step(0.05, 0.55, np.sin(y * 5.2 + big * 9 + np.abs(R[..., 0]) * 3.0) + mid * 1.4) * (1 - pale) * p.get("bands", 0)
            head = step(6.9, 7.3, y)  # on the head the bands break up into spots, as on a pike
            spots = step(0.04, 0.26, n(7.5, 63, 3) + 0.4 * mid)
            band = band * (1 - head) + head * spots * p.get("bands", 0) * 0.75
            pale = np.maximum(pale, head * step(-0.6, 0.6, z) * step(8.6, 7.3, y) * 0.75 * (1 - 0.8 * spots))  # the pale face fades out over the forehead
            C = C * (1 + 0.35 * head * (1 - pale))[..., None]
            C = mix(C, np.broadcast_to(hexc(p["deep"]), C.shape), band)
            C = mix(C, np.broadcast_to(hexc(p["belly"]), C.shape), pale * 0.8)
        C = C * np.clip(1 + small * 0.30, 0.6, 1.4)[..., None] * (fine ** p.get("pores", 1.5))[..., None]
        C = mix(C, np.broadcast_to(hexc(p["lips"]), C.shape) * fine[..., None], lips * 0.80)
        C = mix(C, np.broadcast_to(hexc(p["nails"]), C.shape) * fine[..., None], nails * 0.9)
        C = mix(C, ph * p.get("mouth", 0.55), inner)
    if not p.get("human"):
        warm = front * (np.exp(-((x - 0.42) / 0.22) ** 2 - ((y - 7.0) / 0.18) ** 2) + np.exp(-(x / 0.18) ** 2 - ((y - 6.95) / 0.16) ** 2)) + ears * 0.6
        C = mix(C, np.broadcast_to(hexc(p["flush"]), C.shape) * fine[..., None], np.clip(warm * (0.7 + mid * 1.5), 0, 1) * 0.40 * p.get("flushed", 0.5) * 2)
        C = C * (1 - 0.45 * np.clip(front * np.exp(-((x - 0.31) / 0.24) ** 2 - ((y - 7.27) / 0.13) ** 2), 0, 1))[..., None]  # deep-set eyes
    C = C * (1 - (0.34 * pores * deep + 0.10 * lines_ * deep) * (1 - lips) * (1 - inner) * (1 - nails))[..., None]
    C = C * np.clip(1 + dust * 0.22 * (1 - inner), 0.7, 1.3)[..., None]  # speckle finer than the photograph holds
    C = mix(C, C * hexc(p.get("vein", "#8a9a80")) * 2.2, np.clip(blood, 0, 1) * p.get("veined", 0.35))
    C = C * (1 - 0.55 * pit)[..., None] * (1 + 0.10 * crest)[..., None]
    # the valleys between muscles are a touch darker, the crests a touch lighter
    g = bulge / max(1e-6, float(np.percentile(np.abs(bulge[hit]), 90))) * p.get("defined", 0.24) * who.get("relief", 1) / 3
    C = C * np.clip(1 + g, 0.62, 1.22)[..., None]
    under = 0.0
    if p.get("hair"):
        s = step(-0.10, 0.17, R[..., 1] - hairline(R) + (fine - 0.5) * 0.20) * (1 - ears) * (1 - inner) * step(6.4, 6.7, R[..., 1])
        C = mix(C, np.broadcast_to(hexc(p["hair"]), C.shape) * (0.6 + fine[..., None] * 0.5), s * p.get("shaved", 0.9))
        under = s  # no shine from the skin between the hairs
    if p.get("beard"):
        # short dense dots along jaw, chin and lip, fading out over the cheeks and the neck
        y, z, x = R[..., 1], R[..., 2], np.abs(R[..., 0])
        side = np.interp(x, [0.0, 0.30, 0.50, 0.66, 0.8], [6.84, 6.80, 6.72, 6.92, 7.10])
        jaw = step(6.05, 6.30, y) * step(side + 0.10, side - 0.10, y + 0.06 * mid) * step(0.15, 0.5, z) * (1 - lips) * (1 - inner) * step(0.10, 0.17, np.hypot(x * 0.8, (y - 6.90)))
        dots = step(0.02, 0.24, n(150.0, 71, 2)) * 0.75 + step(0.0, 0.3, n(75.0, 72, 2)) * 0.25
        C = mix(C, np.broadcast_to(hexc(p["beard"]), C.shape), jaw * (0.24 + 0.62 * dots) * p.get("stubble", 0.7))
    r = who.get("brows")
    if r:  # the skin under the brows is shaded with short hairs too, so they stay solid from any distance
        at, middle, tall_ = people.brow_place(r["style"])
        mid_y = np.interp(x, at, middle)
        half = np.interp(x, at, tall_, left=0, right=0) * r.get("tall", 1.0)
        a = np.radians(28)
        hairs = noise(np.stack([(x * np.cos(a) + y * np.sin(a)) * 16, (y * np.cos(a) - x * np.sin(a)) * 120, z * 0], -1).reshape(-1, 3).astype(np.float64), 1.0, 77, 2).reshape(px, px)
        k = front * step(1.25, 0.55, np.abs(y - mid_y) / np.maximum(half, 1e-3) + hairs * 0.9) * (half > 0.004)
        C = mix(C, np.broadcast_to(hexc(r["colour"]), C.shape) * 0.8, k * np.clip(0.78 + hairs * 0.9, 0, 1) * r.get("full", 0.9))
    if p.get("dirt"):
        # dust gathers low on the legs, on hands and in folds
        low = step(-4.0, -8.0, R[..., 1]) * 0.9 + 0.25 * pit
        d = np.clip(low * (0.55 + mid * 1.6) + np.clip(big + mid * 0.7 - 0.10, 0, 1) * 0.6, 0, 0.85) * (1 - inner) * (1 - lips)
        C = mix(C, np.broadcast_to(hexc(p["dirt"]), C.shape) * (0.8 + 0.4 * fine[..., None]), d * p.get("dirty", 0.6))
    else:
        d = np.zeros((px, px))
    rough = p.get("rough", 0.56) + small * 0.10 - 0.10 * mask("face", px) + d * 0.25 - lips * 0.16 - nails * 0.20 + nose * 0.12 * (1 - p.get("nose", 1)) + pit * 0.12 + inner * 0.2 - (fine - 1) * 0.12 + under * 0.5
    micro = blur(L, 1.2, m) - blur(L, 5.0, m)
    micro = micro / max(1e-4, np.std(micro[hit])) * 0.8 + dust * 2.2 + n(48.0, 43, 2) * 1.6
    micro = micro - (pores * 5.5 + lines_ * 2.0) * deep * (1 - lips)
    micro = micro * (0.45 + 0.55 * step(5.4, 6.2, R[..., 1]))  # the body has fewer points per centimetre than the face
    return np.clip(C, 0.002, 0.95), np.clip(rough, 0.16, 0.95), np.clip((1 - pit * 0.55) * (1 - 0.75 * inner), 0, 1), micro


def spread(im, hit):
    """Carries edge colours outward so blurred copies never pick up the background."""
    k = (id(hit), int(hit.sum()))
    if k not in _spread:
        _spread.clear()
        _spread[k] = distance_transform_edt(~hit, return_distances=False, return_indices=True)
    y, x = _spread[k]
    return im[y, x]


_spread = {}


# ---------------------------------------------------------------- the second picture: eyes, brows, lashes, hair, teeth, clothes

SPOT = dict(gear=(0, 0, 0.5), cloth=(0.5, 0, 0.5), hair=(0, 0.5, 0.25), locks=(0.25, 0.5, 0.25), gear2=(0, 0.75, 0.25), horn=(0.25, 0.75, 0.25), eye=(0.5, 0.5, 0.25), teeth=(0.75, 0.5, 0.25), brow=(0.5, 0.75, 0.25), lash=(0.75, 0.75, 0.25))


class Kit:
    def __init__(self, px):
        self.px = px
        self.rgba = np.zeros((px, px, 4), np.float32)
        self.orm = np.tile(np.array([1, 0.8, 0], np.float32), (px, px, 1))
        self.nrm = np.tile(np.array([0.5, 0.5, 1], np.float32), (px, px, 1))
        self.V, self.N, self.T, self.W, self.F, self.n = [], [], [], [], [], 0

    def box(self, spot):
        x, y, s = (int(round(v * self.px)) for v in SPOT[spot])
        return slice(y, y + s), slice(x, x + s), s

    def fill(self, spot, rgba=None, rough=None, metal=None, nrm=None, ao=None):
        r, c, s = self.box(spot)
        z = lambda im: cv2.resize(np.asarray(im, np.float32), (s, s), interpolation=cv2.INTER_AREA)
        if rgba is not None:
            a = rgba[..., 3:4] if rgba.shape[-1] == 4 else np.ones(rgba.shape[:2] + (1,), np.float32)
            # colour bleeds out under the see-through parts, so edges don't darken
            solid = a[..., 0] > 0.35
            col = spread(rgba[..., :3], solid) if solid.any() and not solid.all() else rgba[..., :3]
            self.rgba[r, c] = np.concatenate([z(col), z(a[..., 0])[..., None]], -1)
        for k, v in ((0, ao), (1, rough), (2, metal)):
            if v is not None:
                self.orm[r, c, k] = v if np.isscalar(v) else z(v)
        if nrm is not None:
            self.nrm[r, c] = z(nrm)

    def add(self, spot, V, T, F, FT, W, N=None):
        """Adds a mesh whose picture places sit inside one spot. W is one bone's name or a full table."""
        x, y, s = SPOT[spot]
        key = F.astype(np.int64) * (len(T) + 1) + FT
        u, inv = np.unique(key.ravel(), return_inverse=True)
        v, t = u // (len(T) + 1), u % (len(T) + 1)
        N = b.normals(V, F) if N is None else N
        uv = np.clip(T[t], 0.001, 0.999)
        self.T.append(np.stack([x + uv[:, 0] * s, y + (1 - uv[:, 1]) * s], 1))
        if isinstance(W, str):
            w = np.zeros((len(V), len(NAMES)))
            w[:, NAMES.index(W)] = 1
            W = w
        self.V.append(V[v]), self.N.append(N[v]), self.W.append(W[v])
        q = inv.reshape(-1, 4) + self.n
        tri = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        self.F.append(tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])])
        self.n += len(v)


# ---------------------------------------------------------------- writing the file

def glb(path, meshes, joints, V_joints):
    """meshes: list of (name, V, N, T, W, tri, {col, orm, nrm} files, see-through?)"""
    blob, views, acc, imgs, tex, mats, prims, nodes = bytearray(), [], [], [], [], [], [], []

    def view(data, target=None):
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)} | ({"target": target} if target else {}))
        blob.extend(data)
        return len(views) - 1

    def put(a, kind, comp, target=34962, lim=False, norm=False):
        acc.append({"bufferView": view(a.tobytes(), target), "componentType": comp, "count": len(a), "type": kind} | ({"min": a.min(0).tolist(), "max": a.max(0).tolist()} if lim else {}) | ({"normalized": True} if norm else {}))
        return len(acc) - 1

    up = lambda p: np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)
    for name, V, N, T, W, tri, files, cut in meshes:
        top = np.argsort(-W, 1)[:, :4]
        w = np.take_along_axis(W, top, 1)
        w = np.where(w < 0.01, 0, w)
        w = (w / w.sum(1, keepdims=True)).astype(np.float32)
        top = np.where(w > 0, top, 0).astype(np.uint8)
        m = {}
        for k, f in files.items():
            imgs.append({"bufferView": view(Path(f).read_bytes()), "mimeType": "image/webp", "name": f"{name}_{k}"})
            tex.append({"sampler": 0, "extensions": {"EXT_texture_webp": {"source": len(imgs) - 1}}})
            m[k] = len(tex) - 1
        mats.append({"name": name, "pbrMetallicRoughness": {"baseColorTexture": {"index": m["col"]}, "metallicRoughnessTexture": {"index": m["orm"]}}, "normalTexture": {"index": m["nrm"]}} | ({"alphaMode": "MASK", "alphaCutoff": 0.42, "doubleSided": True} if cut else {}))
        prims.append({"name": name, "primitives": [{"attributes": {"POSITION": put(up(V).astype(np.float32), "VEC3", 5126, lim=True), "NORMAL": put(up(N).astype(np.float32), "VEC3", 5126), "TEXCOORD_0": put(T.astype(np.float32), "VEC2", 5126), "JOINTS_0": put(top, "VEC4", 5121), "WEIGHTS_0": put(w, "VEC4", 5126)},
                                                  "indices": put(tri.astype(np.uint32).ravel(), "SCALAR", 5125, 34963), "material": len(mats) - 1}]})
    J = up(np.array(V_joints))
    idx = {n: i for i, (n, *_) in enumerate(joints)}
    for i, (n, par, _) in enumerate(joints):
        at = J[i] - (J[idx[par]] if par else 0)
        kids = [idx[c] for c, q, _ in joints if q == n]
        nodes.append({"name": n, "translation": [float(v) for v in at]} | ({"children": kids} if kids else {}))
    inv = np.tile(np.eye(4, dtype=np.float32), (len(J), 1, 1))
    inv[:, 3, :3] = -J  # column order
    skin = put(inv.reshape(-1, 16), "MAT4", 5126, None)
    for i, p in enumerate(prims):
        nodes.append({"name": p["name"], "mesh": i, "skin": 0})
    nodes.append({"name": "rig", "children": [0, *range(len(J), len(J) + len(prims))]})
    while len(blob) % 4:
        blob.append(0)
    doc = {"asset": {"version": "2.0", "generator": "battleworld scripts/human"}, "scene": 0, "scenes": [{"nodes": [len(nodes) - 1]}], "nodes": nodes, "meshes": prims, "materials": mats, "textures": tex, "images": imgs, "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}],
           "skins": [{"joints": list(range(len(J))), "inverseBindMatrices": skin, "skeleton": 0}], "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(blob)}], "extensionsUsed": ["EXT_texture_webp"], "extensionsRequired": ["EXT_texture_webp"]}
    j = json.dumps(doc, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    Path(path).write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(blob)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))


def worn(kit, w, tmp, skin, W):
    """Paints the clothes, copies their folds into pictures and hangs them on the nearest skin."""
    import shutil
    from scipy.spatial import cKDTree
    sys.path.insert(0, str(ROOT / "scripts" / "sculpt"))
    import transfer
    z = np.load(tmp / "worn.npz")
    near = cKDTree(skin)
    done = set()
    for i, p in enumerate(w.pieces):
        V, n, L, A = z[f"V{i}"], z[f"n{i}"], z[f"L{i}"], z[f"A{i}"]
        # quads and triangles together, as folded quads
        at = np.cumsum(n) - n
        Q = np.stack([L[at], L[at + 1], L[at + 2], L[np.where(n > 3, at + 3, at + 2)]], 1)
        d, j = cKDTree(p["V"]).query(V)
        A = np.maximum(A, p.get("open", 0))  # for what should still be seen in a deep shade, such as teeth
        C, rough, met = p["paint"](V, Q, p["R"][j], np.clip(A, 0, 1))
        p["fineV"], p["fineQ"], p["fineC"], p["fineO"] = V, Q, np.clip(C, 0.002, 0.95), np.stack([np.clip(A, 0, 1), rough, met], 1)
    for spot in dict.fromkeys(p["spot"] for p in w.pieces):
        ids = [i for i, p in enumerate(w.pieces) if p["spot"] == spot]
        base, Vs, Qs, Cs, Os = 0, [], [], [], []
        for i in ids:
            p = w.pieces[i]
            Vs.append(p["fineV"]), Qs.append(p["fineQ"] + base), Cs.append(p["fineC"]), Os.append(p["fineO"])
            base += len(p["fineV"])
        d = tmp / f"worn_{spot}"
        d.mkdir(exist_ok=True)
        np.savez(d / "raw.npz", V=np.vstack(Vs), Q=np.vstack(Qs), C=np.vstack(Cs), O=np.vstack(Os))
        P = np.vstack([z[f"lv{i}"][z[f"lt{i}"]] for i in ids])
        U, N = np.vstack([z[f"lu{i}"] for i in ids]), np.vstack([z[f"ln{i}"] for i in ids])
        # the same axes three.js will use, one set for each triangle
        e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
        du, dv = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]
        r = (du[:, 0] * dv[:, 1] - dv[:, 0] * du[:, 1])[:, None]
        r = np.where(np.abs(r) < 1e-12, 1e-12, r)
        tan, bit = (e1 * dv[:, 1:] - e2 * du[:, 1:]) / r, (e2 * du[:, :1] - e1 * dv[:, :1]) / r
        T = b.unit(tan[:, None] - N * (N * tan[:, None]).sum(-1, keepdims=True))
        sign = np.where((np.cross(N, T) * bit[:, None]).sum(-1, keepdims=True) < 0, -1.0, 1.0)
        px = kit.box(spot)[2]
        np.savez(d / "low.npz", px=px, P=P, N=N, T=np.concatenate([T, sign], -1), UV=U)
        transfer.main(d / "low.npz", d / "raw.npz", d)
        o = picture(d / "orm.png")
        kit.fill(spot, lin(picture(d / "col.png")), rough=o[..., 1], metal=o[..., 2], ao=o[..., 0], nrm=picture(d / "nrm.png"))
        for i in ids:
            v, t, u, nn = z[f"lv{i}"], z[f"lt{i}"], z[f"lu{i}"], z[f"ln{i}"]
            key = np.concatenate([t.reshape(-1, 1), np.round(u.reshape(-1, 2) * 1e5), np.round(nn.reshape(-1, 3) * 200)], 1).astype(np.int64)
            _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            P1, U1, N1 = v[t.reshape(-1)][first], u.reshape(-1, 2)[first], nn.reshape(-1, 3)[first]
            rule = w.pieces[i].get("weight")
            if isinstance(rule, str):
                ww = np.zeros((len(P1), len(NAMES)))
                ww[:, NAMES.index(rule)] = 1
            else:
                dd, jj = near.query(P1, k=8)
                if w.pieces[i].get("own"):  # loose clothes: the skin they were cut from counts, not the hand that happens to hang beside them
                    dd, jj = cKDTree(w.R[: len(skin)]).query(w.pieces[i]["R"][cKDTree(w.pieces[i]["V"]).query(P1)[1]], k=8)
                q = 1 / (dd + 0.02) ** 2
                ww = (W[jj] * (q / q.sum(1, keepdims=True))[..., None]).sum(1)
                for a in ("lidL", "lidR", "eyeL", "eyeR", "jaw"):
                    ww[:, NAMES.index("head")] += ww[:, NAMES.index(a)]
                    ww[:, NAMES.index(a)] = 0
                if w.pieces[i].get("own"):  # where sleeve and hip almost touch, a single point may take the wrong side: its neighbours know better
                    at = t.reshape(-1)[first]; full = np.zeros((len(v), len(NAMES))); full[at] = ww; e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]])
                    for _ in range(4):
                        mean = np.zeros_like(full); np.add.at(mean, e[:, 0], full[e[:, 1]]); mean /= np.maximum(np.bincount(e[:, 0], minlength=len(v)), 1)[:, None]
                        lone = np.abs(full - mean).sum(1) > 0.9; full[lone] = mean[lone]
                    ww = full[at]
                if rule:
                    ww = rule(P1, ww, NAMES)
            tri = inv.reshape(-1, 3)
            kit.add(spot, P1, U1, np.column_stack([tri, tri[:, 2]]), np.column_stack([tri, tri[:, 2]]), ww, N1)


def save(path, im, q=90):
    im = np.round(np.clip(im, 0, 1) * 255).astype(np.uint8)
    cv2.imwrite(str(path), im[..., [2, 1, 0, 3]] if im.shape[-1] == 4 else im[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, q])
    return path


def main(name, px=2048, stage="all"):
    t0 = last = time.time()

    def tick(what):
        nonlocal last
        now = time.time()
        print(f"  {what} {now - last:.1f} s", flush=True)
        last = now

    who = people.recipe(name)
    tmp = TMP / name
    tmp.mkdir(parents=True, exist_ok=True)
    import pickle
    keep_at = tmp / "shape.pkl"
    if stage == "paint" and keep_at.exists():  # the clothes step already worked out the shape
        V, f, S, uv, s = pickle.loads(keep_at.read_bytes())
    else:
        V = people.build(who)
        f, S, uv, s = people.fine(who, V, 3)
        f.smooth, f.flat, f.flat_t = [], [], []
        keep_at.write_bytes(pickle.dumps((V, f, S, uv, s)))
    foot, top = S[:, 1].min(), S[:, 1].max()
    k = who["height"] / (top - foot) * 10
    m = lambda P: b.swap((np.asarray(P, float) - [0, foot, 0]) * k)
    S = m(S)
    tick("shape")
    from wardrobe import Wardrobe
    w = Wardrobe(S, s.R, {1: b.Fine(b.base()[2][: len(s.coarse) // 16], b.base()[3][: len(s.coarse) // 16], 1).F, 2: s.coarse, 3: f.F}, k / 10)
    q = b.base()[4] == "helper-tights"
    over = b.Fine(b.base()[2][q], b.base()[3][q], 2)
    used, Q = np.unique(over.F.ravel(), return_inverse=True)
    w.V, w.m = V, m
    w.over["tights"] = (m(over.shape(V))[used], over.attr(b.base()[0])[used], Q.reshape(-1, 4))
    if "wear" in who:
        who["wear"](w)
    if stage == "cut":
        w.save(tmp / "pieces.npz")
        tick("cut clothes")
        return
    F, FT, G = b.base()[2:]
    on = G == "body"
    F, FT, UV = F[on], FT[on], b.layout()
    fineN = b.normals(S, f.F)
    smoothN = b.normals(m(s.S), f.F)[: b.BODY]
    low = S[: b.BODY]
    img, hit = np.zeros((px, px, 9), np.float32), np.zeros((px, px), bool)
    out_uv = f.out  # the rearranged places
    top_uv = out_uv * [1, -1] + [0, 1]  # pictures count from the top, as glTF does
    paint(top_uv.astype(np.float64), f.F, f.FT, np.column_stack([fineN, s.R, s.blood, s.h, s.muscle]).astype(np.float64), px, img, hit)
    at = np.zeros((px, px, 2), np.float32)
    paint(top_uv.astype(np.float64), f.FT, f.FT, uv.astype(np.float64), px, at, hit)
    img = np.concatenate([img, at], -1)
    tick("spread shape")
    N = np.zeros((px, px, 3), np.float32)
    N[..., 2] = 1
    # three.js reads places counted from the top too, but its bumps expect the second axis to point up the picture
    turned(N, low, smoothN, (UV * [1, -1] + [0, 1]), F, FT, px, img[..., :3].astype(np.float64))
    tick("turn bumps")
    C, rough, ao, micro = skin_pictures(who, img, hit, px, lambda x: evened(x, out_uv, f, len(S), hit, px))
    gx, gy = cv2.Sobel(micro, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(micro, cv2.CV_32F, 0, 1, ksize=3) / 8
    e = who["paint"].get("grain", 0.26)
    N[..., 0] -= gx * e
    N[..., 1] -= gy * e
    N = b.unit(N)
    occ = tmp / "ao.npy"
    if occ.exists():
        a = np.load(occ)
        im, h2 = np.zeros((px, px, 1), np.float32), np.zeros((px, px), bool)
        fl = b.Fine(F, FT, 1)
        paint((fl.places(UV) * [1, -1] + [0, 1]).astype(np.float64), fl.F, fl.FT, a.reshape(-1, 1).astype(np.float64), px, im, h2)
        ao = ao * np.clip(im[..., 0], 0, 1)
    near = lambda im: spread(im, hit)
    files = dict(col=save(tmp / "skin_col.webp", near(srgb(C)), 88), nrm=save(tmp / "skin_nrm.webp", near(N * 0.5 + 0.5), 90), orm=save(tmp / "skin_orm.webp", cv2.resize(near(np.stack([ao, rough, np.full_like(ao, 0.5)], -1).astype(np.float32)), (px // 2, px // 2), interpolation=cv2.INTER_AREA), 84))
    tick("skin pictures")

    W = weights()
    keep = who["bare"](V, F, W) if "bare" in who else np.ones(len(F), bool)
    if not keep.any():  # covered from head to foot: a scrap under the mask stays, as a model needs some skin
        keep[np.argsort(np.linalg.norm(b.base()[0][F].mean(1) - [0, 6.8, 1.35], axis=1))[:6]] = True
    F, FT = F[keep], FT[keep]
    key = F.astype(np.int64) * (len(UV) + 1) + FT
    u, inv = np.unique(key.ravel(), return_inverse=True)
    vi, ti = u // (len(UV) + 1), u % (len(UV) + 1)
    q = inv.reshape(-1, 4)
    skin = ("skin", low[vi], smoothN[vi], (UV * [1, -1] + [0, 1])[ti], W[: b.BODY][vi], np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), files, False)

    kit = Kit(px)
    n2 = int(s.coarse.max()) + 1
    people.dress(who, kit, V, m, W, (s.S[:n2] + s.N[:n2] * s.h[:n2, None], s.R[:n2], s.coarse))
    if w.pieces:
        worn(kit, w, tmp, low, W[: b.BODY])
    kf = dict(col=save(tmp / "kit_col.webp", np.concatenate([srgb(np.clip(kit.rgba[..., :3], 0, 1)), kit.rgba[..., 3:]], -1), 86), nrm=save(tmp / "kit_nrm.webp", cv2.resize(kit.nrm, (px // 2, px // 2), interpolation=cv2.INTER_AREA), 86), orm=save(tmp / "kit_orm.webp", cv2.resize(kit.orm, (px // 2, px // 2), interpolation=cv2.INTER_AREA), 82))
    kt = ("kit", np.vstack(kit.V), np.vstack(kit.N), np.vstack(kit.T), np.vstack(kit.W), np.vstack(kit.F), kf, True)
    tick("kit")
    J = [m(b.joint(V, b.rig()[r]["head"])) for _, _, r in BONES]
    out = tmp / f"{name}.glb"  # scripts/bake/pack_people.mjs makes the laptop and phone versions from this
    glb(out, [skin, kt], BONES, J)
    tick("write")
    print(name, len(skin[5]), "+", len(kt[5]), "triangles,", round(out.stat().st_size / 1e6, 2), "MB,", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2048, sys.argv[3] if len(sys.argv) > 3 else "all")
