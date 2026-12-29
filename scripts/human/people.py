"""Who the people of Greenland are, as recipes on top of real anatomy. Names and roles come from data/.

The faces and clothes are our own: general traits (a heavy brow, a wide jaw, swept-back fair hair), with no single
picture, actor, emblem or costume copied.
"""
import numpy as np

import body as b
import skin as sk
import wardrobe as wd
from skin import step

LAND = {}


def marks():
    """Points on the face, found once on the plain mesh and then followed by number whatever the shape."""
    if not LAND:
        V = b.base()[0][: b.BODY]
        near = lambda p: int(np.argmin(((V - p) ** 2).sum(1)))
        LAND.update(tip=near([0, 6.93, 1.70]), chin=near([0, 6.27, 1.48]), bridge=near([0, 7.32, 1.51]), brow=near([0.34, 7.54, 1.42]), corner=near([0.27, 6.66, 1.44]), jaw=near([0.60, 6.55, 0.55]),
                    crown=near([0, 8.45, 0.1]), trap=near([0.85, 5.62, -0.15]), nape=near([0, 6.2, -0.6]), deltoid=near([1.95, 5.35, 0.1]))
    return LAND


class Clay:
    """Moves the control points with soft brushes. Every brush also acts on the mirrored side."""

    def __init__(self, V):
        self.V = V

    def p(self, n):
        return self.V[marks()[n]].copy() if isinstance(n, str) else np.asarray(n, float)

    def _w(self, c, r, s):
        d = np.clip(np.linalg.norm((self.V * [s, 1, 1] - c) / r, axis=1), 0, 1)
        return ((1 - d * d) ** 2)[:, None]

    def pull(self, at, r, by):
        c = self.p(at)
        for s in (1, -1) if abs(c[0]) > 1e-3 else (1,):
            self.V += self._w(c, np.asarray(r, float), s) * np.asarray(by, float) * [s, 1, 1]
        return self

    def size(self, at, r, k):
        c = self.p(at)
        w = [self._w(c, np.asarray(r, float), s) for s in ((1, -1) if abs(c[0]) > 1e-3 else (1,))]
        for s, x in zip((1, -1), w):
            self.V += x * (self.V - c * [s, 1, 1]) * (np.asarray(k, float) - 1)
        return self


# ---------------------------------------------------------------- standing

def relaxed(V, arm=28, fore=(0.16, 0.30), leg=5.0, curl=(28, 62, 84), bow=0.0, wrist=0.0):
    """From the mesh's spread arms to someone standing easy: arms down, elbows soft, fingers half closed."""
    B, H = b.rig(), lambda n: b.joint(V, b.rig()[n]["head"])
    end = lambda n: b.joint(V, b.rig()[n]["tail"])
    turns = {}

    def chain(so_far, bone, frm, to):
        """Turns one bone to point a given way, whatever its parents have already done."""
        g = b.aim(so_far @ frm, to)
        turns[bone] = np.linalg.inv(so_far) @ g @ so_far
        return g @ so_far

    for s, x in (("L", 1), ("R", -1)):
        up = H(f"lowerarm01.{s}") - H(f"upperarm01.{s}")
        want = np.array([x * np.sin(np.radians(arm)), -np.cos(np.radians(arm)), 0.02])
        # part of the way comes from the shoulder blade, as in life
        lift = b.around([0, 0, -x], 10)
        turns[f"shoulder01.{s}"] = lift
        R = chain(lift, f"upperarm01.{s}", up, want)
        R = chain(R, f"lowerarm01.{s}", H(f"wrist.{s}") - H(f"lowerarm01.{s}"), [x * fore[0], -1, fore[1]])
        if wrist:
            t = b.around([0, x, 0], wrist)
            turns[f"wrist.{s}"] = np.linalg.inv(R) @ t @ R
            R = t @ R
        # the hand's own axes: along the fingers, across the knuckles, out of the palm
        along = b.unit(H(f"finger3-1.{s}") - H(f"wrist.{s}"))
        across = b.unit(H(f"finger5-1.{s}") - H(f"finger2-1.{s}"))
        palm = b.unit(np.cross(along, across))
        tip = end(f"finger3-3.{s}") - H(f"finger3-1.{s}")
        if tip @ palm < 0:
            palm = -palm
        for f, k in ((2, 0.80), (3, 0.95), (4, 1.05), (5, 1.10)):
            Q = R
            own = b.unit(H(f"finger{f}-2.{s}") - H(f"finger{f}-1.{s}"))
            flat = b.unit(own - palm * (own @ palm)) * 0.5 + along * 0.5
            for j in (1, 2, 3):
                a = np.radians(curl[j - 1] * k)
                Q = chain(Q, f"finger{f}-{j}.{s}", (H(f"finger{f}-{j + 1}.{s}") if j < 3 else end(f"finger{f}-3.{s}")) - H(f"finger{f}-{j}.{s}"), R @ (np.cos(a) * flat + np.sin(a) * palm))
        Q, c = R, curl[1] / 62
        for j, d in ((1, 0.80 * along - 0.42 * across + 0.45 * c * palm), (2, 0.92 * along - 0.12 * across + 0.40 * c * palm), (3, 0.90 * along + 0.16 * c * across + 0.42 * c * palm)):
            Q = chain(Q, f"finger1-{j}.{s}", (H(f"finger1-{j + 1}.{s}") if j < 3 else end(f"finger1-3.{s}")) - H(f"finger1-{j}.{s}"), R @ d)
        # legs a little apart, knees over the feet
        L = chain(np.eye(3), f"upperleg01.{s}", H(f"lowerleg01.{s}") - H(f"upperleg01.{s}"), [x * np.sin(np.radians(leg)), -1, 0.05])
        L = chain(L, f"lowerleg01.{s}", H(f"foot.{s}") - H(f"lowerleg01.{s}"), [x * np.sin(np.radians(leg * 0.55)), -1, -0.07])
        turns[f"foot.{s}"] = np.linalg.inv(L) @ b.around([0, 1, 0], x * 9)
    if bow:
        for n, k in (("spine03", 0.35), ("spine02", 0.4), ("spine01", 0.25), ("neck02", -0.5), ("head", -0.5)):
            turns[n] = b.around([1, 0, 0], bow * k)
    return turns


def pair(d):
    return {f"{k}.{s}": v for k, v in d.items() for s in "LR"}


def eased(V, bones, turns=8):
    """Smooths the skin around some bones, for places where building up the body has crowded it."""
    names, W = b.owners()
    k = np.clip(sum(np.asarray(W[:, names.index(n)].todense()).ravel() for n in bones), 0, 1)[: b.BODY, None]
    F = b.base()[2][b.base()[4] == "body"]
    E, _ = b.edges(F)
    d = np.bincount(E.ravel(), minlength=b.BODY)[:, None]
    P = V[: b.BODY].copy()
    for _ in range(turns):
        m = np.zeros_like(P)
        np.add.at(m, E[:, 0], P[E[:, 1]])
        np.add.at(m, E[:, 1], P[E[:, 0]])
        P += (m / d - P) * k * 0.6
    V = V.copy()
    V[: b.BODY] = P
    return V


def build(who):
    """The finished control points, standing at ease, in the base mesh's own units."""
    V = b.shaped(who["body"] | who["face"])
    if "swell" in who:
        V = eased(b.bend(V, swell=who["swell"]), ("neck01", "neck02", "neck03", "spine01", "clavicle.L", "clavicle.R"), who.get("ease", 40))
    if "sculpt" in who:
        c = Clay(V)
        who["sculpt"](c)
        V = c.V
    return b.bend(V, relaxed(V, **who["stand"]))


def fine(who, V, levels=3):
    """The skin at full detail, with muscles raised and lines carved."""
    F, FT, G = b.base()[2:]
    k = G == "body"
    f = b.Fine(F[k], FT[k], levels)
    S = f.shape(V[: b.BODY])
    uv = f.places(b.base()[1])
    f.out = f.places(b.layout())
    h = b.onto(len(S), f.F, f.FT, b.look_up(b.muscle(), uv))
    R = f.attr(b.base()[0][: b.BODY])
    h = h * (1 - 0.75 * step(5.0, 5.7, R[:, 1]))  # the neck has its own shape already
    S = S + b.normals(S, f.F) * (h * 0.0052 * who.get("relief", 1.0))[:, None]
    s = sk.Skin(f, S, R)
    s.muscle = h
    s.coarse = b.Fine(F[k], FT[k], levels - 1).F
    if "carve" in who:
        who["carve"](s)
    return f, s.done(), uv, s


# ---------------------------------------------------------------- hair

def strands(seed=3, px=1024, n=6, twist=0):
    """A picture of n clumps of hair side by side, roots at the top, drawn hair by hair from the back to the front."""
    import cv2
    rng = np.random.default_rng(seed)
    a, c = np.zeros((px, px), np.float32), np.zeros((px, px), np.float32)
    w = px / n
    for k in range(n):
        full, tufts = rng.uniform(0.8, 1.0), np.sort(rng.uniform(-0.30, 0.30, 4))
        count = 74 if not twist else 70
        for j in range(count):
            deep = j / count  # hairs drawn first lie underneath and are darker
            tip = px * (rng.uniform(0.40, 0.99) * full if not twist else rng.uniform(0.9, 0.99))
            t = np.linspace(0, 1, 26 if not twist else 70)
            if twist:
                x, t0 = (k + 0.5) * w + w * 0.27 * (1 - 0.35 * t) * np.sin(t * twist + rng.uniform(0, 6.28)) + rng.normal(0, w * 0.03), 0
            else:  # spread at the root, gathered into a few points at the tip
                r0, t0 = rng.uniform(-0.42, 0.42), 0.26 * rng.uniform(0, 1) ** 1.5  # no two start at the same height, so no straight edge shows
                x0, x1 = (k + 0.5 + r0) * w, (k + 0.5 + tufts[np.argmin(np.abs(tufts - r0 * 0.8))]) * w + rng.normal(0, w * 0.045)
                x = x0 + (x1 - x0) * t**0.8 + rng.normal(0, w * 0.06) * np.sin(t * np.pi)
            pts = np.stack([np.clip(x, k * w + 4, (k + 1) * w - 4), (t0 + (1 - t0) * t) * tip], 1)
            tone = rng.uniform(0.55, 1.25) * (0.45 + 0.75 * deep)
            for i in range(len(t) - 1):
                wide = max(1, int(round((3.6 * min(1, 0.3 + t[i] * 7) if not twist else 8) * (1 - t[i]) ** (0.5 if not twist else 0.25))))
                q = (tuple(int(v * 8) for v in pts[i]), tuple(int(v * 8) for v in pts[i + 1]))
                cv2.line(c, *q, tone * (0.70 + 0.55 * t[i]), wide, cv2.LINE_AA, 3)
                cv2.line(a, *q, 1.0, wide, cv2.LINE_AA, 3)
    return a, np.where(a > 0.05, c / np.maximum(a, 0.05), 1.0)


HAIR = lambda R: _scalp(R) * (R[:, 1] > 6.75) * ~((np.abs(R[:, 0]) > 0.72) & (R[:, 1] < 7.55)) * ~((np.abs(R[:, 0]) > 0.50) & (R[:, 1] < 7.25))


def _scalp(R):
    import finish as fi
    return fi.scalp(R)


def inland(R):
    """0 right on the hairline of the brow and temples, 1 further in."""
    import finish as fi
    x, y, z = R
    side = min(max(0, y - 7.55), 9) if abs(x) > 0.72 else 9
    return float(step(0.0, 0.34, min(y - fi.hairline(np.array(R)[None])[0], side))) if z > -0.1 else 1.0


def messy(R, rng):
    """Forward on top and in front, back and down behind, down at the sides."""
    x, y, z = R
    return np.array([x * 0.5, -0.75 if abs(x) > 0.55 or z < -0.2 else -0.10, 1.0 if z > -0.1 else -0.35]) + rng.normal(0, 0.5, 3)


def sides(R):
    """Hair is cut shorter over the ears and at the nape."""
    return 0.40 + 0.60 * float(step(7.45, 8.05, R[1]))


def swept(R, rng):
    """Combed back from the brow, then down."""
    x, y, z = R
    return np.array([x * 0.8, -0.9 if abs(x) > 0.5 or z < 0 else 0.15, -1.0]) + rng.normal(0, 0.18, 3)


def locks(real, count, long_, wide, seed=1, where=HAIR, go=messy, fringe=1.0, fall=0.26, lift=(0.35, 0.95), pieces=5, clear=0.05, n=6, trim=None, soft=1.0, pale=None, thin=0.68, even=0.0):
    """Loose locks of hair: bent strips that grow out of the skin and lie on it. even: 1 spreads them by area, so that the back of the head, whose mesh is coarse, gets as many as the brow."""
    from scipy.spatial import cKDTree
    S, R, F = real
    N = b.normals(S, F)
    skin = cKDTree(S)
    w = np.clip(where(R), 0, None) * (1 + 2.2 * fringe * (R[:, 2] > 0.75) * (R[:, 1] < 8.35) * (R[:, 1] > 7.6))
    if even:
        a = np.linalg.norm(np.cross(S[F[:, 2]] - S[F[:, 0]], S[F[:, 3 % F.shape[1]]] - S[F[:, 1]]), axis=1); a = sum(np.bincount(F[:, k], a, len(S)) for k in range(F.shape[1])); w = w * (a / a[w > 0].mean()) ** even
    rng = np.random.default_rng(seed)
    soft = soft if where is HAIR else 0  # beards and fur have no such edge
    edge = np.array([inland(r) for r in R]) if soft else np.ones(len(R))
    w = w * (1 + 1.8 * soft * (1 - edge))
    pick = rng.choice(len(S), count, p=w / w.sum())
    P, T, Q = [], [], []
    for j, i in enumerate(pick):
        nn = N[i]
        d0 = go(R[i], rng)
        d0 = b.unit(d0 - nn * (d0 @ nn))
        L = long_ * rng.uniform(0.6, 1.25) * (trim(R[i]) if trim else 1) * (0.62 + 0.38 * edge[i])
        side = b.unit(np.cross(d0, nn))
        W, p, d = wide * rng.uniform(0.7, 1.2) * (0.36 + 0.64 * edge[i]), S[i] - nn * 0.03, b.unit(d0 * 0.75 + nn * rng.uniform(*lift))
        k, m = (rng.integers(0, n) if pale is None else n - 1 if pale(R[i]) and rng.random() < 0.85 else rng.integers(0, n - 1)), pieces  # the last column of the picture is the grey one
        for a in range(m + 1):
            t = a / m
            P += [p - side * W * (1 - thin * t**1.5) / 2, p + side * W * (1 - thin * t**1.5) / 2]
            T += [[(k + 0.02) / n, 1 - t], [(k + 0.98) / n, 1 - t]]
            if a < m:
                o = (m + 1) * 2 * j + a * 2
                Q.append([o, o + 1, o + 3, o + 2])
            p = p + d * L / m
            q = skin.query(p)[1]  # never through the skin
            under = clear + 0.03 * rng.uniform(0, 1) - (p - S[q]) @ N[q]
            if a > 0 and under > 0 and under < 2.5:
                p = p + N[q] * under
                d = b.unit(d - N[q] * min(0, d @ N[q]))
            d = b.unit(d + np.array([0, -fall, 0]) - nn * 0.13 * (fall < 0.4) + rng.normal(0, 0.07, 3))
    P, Q = np.array(P), np.array(Q)
    # hair is lit like the head under it, not strip by strip, and every strip faces outward
    M = N[skin.query(P, k=200)[1]].mean(1)
    own = np.cross(P[Q[:, 1]] - P[Q[:, 0]], P[Q[:, 3]] - P[Q[:, 0]])
    back = (own * M[Q[:, 0]]).sum(1) < 0
    Q[back] = Q[back][:, ::-1]
    return P, np.array(T), Q, b.unit(b.unit(M) + 0.16 * b.unit(b.normals(P, Q)))


def brow_place(style):
    """Where a pair of brows lies on the plain face: how far out, its middle height and half its height."""
    B = b.fit(b.SYSTEM / f"eyebrows/{style}/{style}.mhclo", b.base()[0])[0]
    B = B[B[:, 0] > 0]
    at = np.linspace(B[:, 0].min(), B[:, 0].max(), 12)
    span = np.array([(q.min(), q.max()) for q in (B[np.abs(B[:, 0] - t) < np.ptp(B[:, 0]) / 8, 1] for t in at)])
    return at, span.mean(1), 0.36 * np.ptp(span, axis=1) * np.clip(np.sin(np.linspace(0.25, 3.0, 12)) * 1.6, 0, 1)


def grown_brows(real, r, seed=9):
    """Eyebrows hair by hair: up beside the nose, outward along the ridge, down at the tail; those above lean down, those below lean up."""
    from scipy.spatial import cKDTree
    S, R, F = real
    N = b.normals(S, F)
    ok = np.nonzero((R[:, 2] > 0.6) & (R[:, 1] > 7.0) & (R[:, 1] < 8.2))[0]
    flat, skin = cKDTree(R[ok][:, :2]), cKDTree(S)
    at, mid, half = brow_place(r["style"])
    rng = np.random.default_rng(seed)
    P, T, Q = [], [], []
    for x in (1, -1):
        for _ in range(r["hairs"]):
            t, v = rng.beta(1.25, 1.35), np.clip(rng.normal(0, 0.55), -1.15, 1.15)
            gx = at[0] + (at[-1] - at[0]) * t
            gy = np.interp(gx, at, mid) + v * max(0.010, np.interp(gx, at, half)) * r.get("tall", 1.0) * np.interp(t, [0, 0.12, 0.55, 1], [0.75, 1, 0.85, 0.22])
            i = ok[flat.query([gx * x, gy])[1]]
            a = np.radians(np.interp(t, [0, 0.12, 0.35, 0.7, 1], [82, 58, 26, 4, -20]) - v * 24 + rng.normal(0, 9))
            n = N[i]
            d = np.array([np.cos(a) * x, np.sin(a), -0.45 * np.cos(a) * gx])
            d = b.unit(b.unit(d - n * (d @ n)) + n * rng.uniform(0.10, 0.34))
            L = r.get("long", 0.085) * rng.uniform(0.65, 1.2) * np.interp(t, [0, 0.15, 0.75, 1], [0.75, 1, 1, 0.7])
            wide, side, p, u = r.get("wide", 0.0034) * rng.uniform(0.75, 1.2), b.unit(np.cross(d, n)), S[i] - n * 0.004, rng.uniform(0.04, 0.96)
            o = len(P)
            for k, w in enumerate((1.0, 0.8, 0.12)):
                P += [p - side * wide * w, p + side * wide * w]
                T += [[u - 0.01, 0.98 - 0.48 * k], [u + 0.01, 0.98 - 0.48 * k]]
                p = p + d * L / 2
                j = skin.query(p)[1]
                p = p + N[j] * max(0, 0.004 - (p - S[j]) @ N[j])
                d = b.unit(d - n * 0.16)
            Q += [[o, o + 1, o + 3, o + 2], [o + 2, o + 3, o + 5, o + 4]]
    P, Q = np.array(P), np.array(Q)
    M = N[skin.query(P)[1]]
    own = np.cross(P[Q[:, 1]] - P[Q[:, 0]], P[Q[:, 3]] - P[Q[:, 0]])
    back = (own * M[Q[:, 0]]).sum(1) < 0
    Q[back] = Q[back][:, ::-1]
    return P, np.array(T), Q, M


_trees = {}


def _near(V):
    from scipy.spatial import cKDTree
    k = float(V[: b.BODY].sum())
    if k not in _trees:
        _trees[k] = cKDTree(V[: b.BODY])
    return _trees[k]


def _lidded(iris, P, T, F, FT, side):
    """Shade for the eyeballs: dark towards the corners and under the upper lid, with a dark ring round the iris."""
    import cv2
    n, lab, stat, mid = cv2.connectedComponentsWithStats((iris > 0.5).astype(np.uint8))
    s = len(iris)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    out = np.ones((s, s), np.float32)
    v, t = F.ravel(), FT.ravel()
    best = np.full((s, s), 1e9, np.float32)
    for i in np.argsort(-stat[1:, cv2.CC_STAT_AREA])[:2] + 1:
        r, (cx, cy) = max(stat[i, cv2.CC_STAT_WIDTH], stat[i, cv2.CC_STAT_HEIGHT]) / 2, mid[i]
        near = np.hypot(T[t, 0] * s - cx, (1 - T[t, 1]) * s - cy) < r * 2.2
        A = np.column_stack([T[t[near], 0], 1 - T[t[near], 1], np.ones(near.sum())])
        g = np.linalg.lstsq(A, P[v[near], 1], rcond=None)[0][:2]  # which way is up in this picture
        g = g / max(1e-9, np.linalg.norm(g))
        d, up = np.hypot(xx - cx, yy - cy) / r, ((xx - cx) * g[0] + (yy - cy) * g[1]) / r
        k = (1 - 0.72 * step(1.0, 2.1, d)) * (1 - 0.62 * step(0.05, 1.05, up)) * (1 - 0.45 * np.exp(-(((d - 1.0) / 0.10) ** 2)))
        out, best = np.where(d < best, k, out), np.minimum(best, d)
    return out.astype(np.float32)


def dress(who, kit, V, m, W, real):
    """Eyes, teeth, lashes, brows and hair, each fitted to this face."""
    import finish as fi

    ride = lambda P: W[: b.BODY][_near(V).query(P, k=4)[1]].mean(1)
    e = who["eyes"]
    im = fi.picture(b.SYSTEM / f"eyes/materials/{e['colour']}_eye.png", 1024, True)
    clear = im[..., 3:]  # the outer lens is see-through
    im = fi.lin(im[..., :3])
    lum = im.max(-1, keepdims=True)
    sat = (lum - im.min(-1, keepdims=True)) / np.maximum(lum, 1e-3)
    iris = fi.blur(np.clip((sat - 0.45) * 5, 0, 1) * (lum > 0.004), 1.5)[..., None]
    white = im * fi.hexc(e.get("white", "#c9c2b0")) / fi.hexc("#d8d4cc") * e.get("bright", 0.80)
    tint = fi.hexc(e["iris"]) * np.clip(lum / 0.085, 0.05, 2.6) if "iris" in e else im
    im = white * (1 - iris) + tint * iris
    P, T, F, FT = b.fit(b.SYSTEM / "eyes/high-poly/high-poly.mhclo", V)
    side = P[:, 0] > 0
    kit.fill("eye", np.concatenate([im * _lidded(iris[..., 0], P, T, F, FT, side)[..., None], clear], -1), rough=0.05)
    we = np.zeros((len(P), len(fi.NAMES)))
    we[side, fi.NAMES.index("eyeL")], we[~side, fi.NAMES.index("eyeR")] = 1, 1
    kit.add("eye", m(P), T, F, FT, we)
    if who.get("lashes", "#0a0806"):
        P, T, F, FT = b.fit(b.SYSTEM / "eyelashes/eyelashes01/eyelashes01.mhclo", V)
        lid = V[: b.BODY][_near(V).query(P)[1]]
        mid = np.array([b.joint(V, b.rig()[k]["head"])[1] for k in ("eye.L", "eye.R")])
        low = P[:, 1] < np.where(P[:, 0] > 0, *mid)
        P = np.where(low[:, None], lid + (P - lid) * who.get("low_lashes", 0.45), P)  # the lower ones are short and hardly seen
        a = fi.picture(b.SYSTEM / "eyelashes/eyelashes01/eyelashes01.png", None, True)
        a[..., :3] = fi.hexc(who.get("lashes", "#0a0806"))
        kit.fill("lash", a, rough=0.6)
        kit.add("lash", m(P), T, F, FT, ride(P))
    if who.get("teeth"):
        t = who["teeth"]
        d = b.SYSTEM / "teeth" / t.get("style", "teeth_base")
        P, T, F, FT = b.fit(next(d.glob("*.mhclo")), V)
        im = fi.lin(fi.picture(next((b.SYSTEM / "teeth/teeth_base").glob("*.png")), 1024, True)[..., :3])
        gum = np.clip((im[..., 0] / np.maximum(im[..., 1], 1e-3) - 1.6) * 1.5, 0, 1)[..., None]
        im = im * fi.hexc(t.get("colour", "#d6c99a")) * 1.5 * (1 - gum) + im * 0.6 * gum
        kit.fill("teeth", im, rough=0.25)
        w = np.zeros((len(P), len(fi.NAMES)))
        low = P[:, 1] < b.joint(V, b.rig()["oris05"]["head"])[1] if t.get("split") else np.zeros(len(P), bool)
        w[low, fi.NAMES.index("jaw")], w[~low, fi.NAMES.index("head")] = 1, 1
        kit.add("teeth", m(P), T, F, FT, w)
    if who.get("brows"):
        r = who["brows"]
    if who.get("brows") and "hairs" in r:
        tone = np.random.default_rng(4).uniform(0.6, 1.5, 256)[None, :, None] * np.linspace(1.15, 0.85, 256)[:, None, None]  # each hair its own shade
        kit.fill("brow", np.dstack([np.ones((256, 256, 3)) * fi.hexc(r["colour"]) * tone, np.ones((256, 256))]).astype(np.float32), rough=0.6)
        P, T, Q, N = grown_brows(real, r)
        kit.add("brow", m(P), T, Q, Q, ride(P), b.unit(b.swap(N)))
    elif who.get("brows"):
        P, T, F, FT = b.fit(b.SYSTEM / f"eyebrows/{r['style']}/{r['style']}.mhclo", V)
        a = fi.picture(b.SYSTEM / f"eyebrows/{r['style']}/{r['style']}.png", None, True)
        l = fi.lin(a[..., :3]).mean(-1, keepdims=True)
        a[..., :3] = fi.hexc(r["colour"]) * (0.7 + 0.6 * l / max(1e-4, float(np.median(l[a[..., 3] > 0.5]))))
        a[..., 3] = np.clip(a[..., 3] * r.get("thick", 1.5), 0, 1)
        kit.fill("brow", a, rough=0.62)
        P = P + b.normals(P, F) * 0.006
        kit.add("brow", m(P), T, F, FT, ride(P))
    r = who.get("hair")
    if not r:
        return
    if r.get("style"):
        d = b.SYSTEM / "hair" / r["style"]
        P, T, F, FT = b.fit(d / f"{r['style']}.mhclo", V)
        # a tighter cap than the original, as loose locks go on top
        near = _near(V).query(P)[1]
        P = P + (V[: b.BODY][near] - P) * r.get("flat", 0.80)
        P = P + b.normals(V[: b.BODY], b.base()[2][b.base()[4] == "body"])[near] * 0.025
        a = fi.picture(next(d.glob("*diffuse.png")), 1024, True)
        l = fi.lin(a[..., :3]).mean(-1)
        g = np.clip(l / max(1e-4, float(np.median(l[a[..., 3] > 0.5]))), 0.15, 3.2) ** r.get("contrast", 0.9)
        a[..., :3] = fi.hexc(r["colour"]) * g[..., None]
        gx, gy = np.gradient(fi.blur(g, 1.0))[::-1]
        n = b.unit(np.stack([-gx * 1.6, -gy * 1.6, np.ones_like(gx)], -1))
        kit.fill("hair", a, rough=np.clip(0.60 + (1 - g) * 0.10, 0.4, 0.85), nrm=n * 0.5 + 0.5, ao=np.clip(0.45 + g * 0.45, 0, 1))
        kit.add("hair", m(P), T, F, FT, "head")
    a, tone = strands(twist=r.get("twist", 0))
    col = np.ones(tone.shape + (3,)) * fi.hexc(r["colour"])
    if "grey" in r:  # one clump of the six is grey, for the temples
        col[:, int(tone.shape[1] * 5 / 6):] = fi.hexc(r["grey"])
    kit.fill("locks", np.dstack([col * (tone[..., None] ** r.get("contrast", 0.9)), np.clip(a * 1.3, 0, 1)]), rough=0.62, ao=np.tile(np.linspace(0.45, 1, 512)[:, None], (1, 512)))
    if any(x.get("spot") == "horn" for x in r.get("locks", [])):  # rope-like hair
        a, tone = strands(twist=26)
        kit.fill("horn", np.dstack([np.ones(tone.shape + (3,)) * fi.hexc(r["colour"]) * 1.5 * (tone[..., None] ** 1.2), np.clip(a * 1.3, 0, 1)]), rough=0.75, ao=np.clip(tone * 0.7, 0.25, 1))
    if "fur" in r:
        a, tone = strands(seed=11)
        kit.fill("gear2", np.dstack([np.ones(tone.shape + (3,)) * fi.hexc(r["fur"]) * tone[..., None], np.clip(a * 1.3, 0, 1)]), rough=0.9, ao=np.tile(np.linspace(0.4, 1, 1024)[:, None], (1, 1024)))
    for x in r.get("locks", []):
        x = dict(x)
        spot = x.pop("spot", "locks")
        on = x.pop("on", "head")
        if x.pop("comb", False):
            import hair
            P, T, Q, N = hair.comb(real, **x)
        else:
            P, T, Q, N = locks(real, x.pop("count"), x.pop("long"), x.pop("wide"), **x)
        kit.add(spot, m(P), T, Q, Q, ride(P) if on == "skin" else on, b.unit(b.swap(N)))


# ---------------------------------------------------------------- clothes

def trousers(w, col, waist=1.75, hem=-4.6, tall=0.9, worn="#8a7a62", slack=0.14, tris=5200, seed=5, level=2, puff=1.0, frames=26):
    """Loose cloth on the hips and thighs, torn off at the hem."""
    def keep(R):
        return (R[:, 1] < waist + 0.03 * np.sin(R[:, 0] * 5)) & (R[:, 1] > hem + wd.rag(R, seed=seed) * tall + 0.35 * (R[:, 2] < 0)) & (np.abs(R[:, 0]) < 2.4)
    p = w.patch("trousers", keep, lambda R: puff * (0.10 + 0.13 * step(1.6, 0.2, R[:, 1]) + 0.10 * step(-1.5, -4.0, R[:, 1])), level=level, ease=20, spot="cloth", tris=tris, frames=frames, slack=slack, stiff=7, bend=0.12, mass=0.4, quality=5, thick=0.006, paint=wd.cloth(col, worn))
    hang_straight(p, w.k)
    p["pin"] = step(waist - 0.45, waist - 0.12, p["R"][:, 1])
    return p


def hang_straight(p, k, low=-1.15, full=-0.45, where=None, only=None):
    """Cloth across the seat and the front falls straight instead of following the body: each slice is widened to its outline."""
    from scipy.spatial import ConvexHull
    V, y = p["V"], p["R"][:, 1]
    N = b.normals(V, p["F"])
    share = step(low, full, y) * step(0.95, 0.70, np.abs(N[:, 2])) * (1.0 if where is None else where(p["R"]))
    new, tall = V.copy(), 0.45 * k
    for z in np.arange(V[share > 0, 2].min(), V[:, 2].max() + tall, tall * 0.5):
        near = np.abs(V[:, 2] - z) < tall
        me = np.abs(V[:, 2] - z) <= tall * 0.25 + 1e-6
        q = V[near & (y > low - 0.4) & (True if only is None else only(p["R"])), :2]
        if len(q) < 20 or not (me & (share > 0)).any():
            continue
        o = (q.min(0) + q.max(0)) / 2
        H = q[ConvexHull(q).vertices] - o
        H = np.vstack([H, H[:1]])
        t = np.linspace(0, 1, 40)[:, None, None]
        L = (H[None, :-1] * (1 - t) + H[None, 1:] * t).reshape(-1, 2)
        a, r = np.arctan2(L[:, 1], L[:, 0]), np.linalg.norm(L, axis=1)
        i = np.argsort(a)
        d = V[me, :2] - o
        a2, r2 = np.arctan2(d[:, 1], d[:, 0]), np.linalg.norm(d, axis=1)
        grow = np.maximum(np.interp(a2, a[i], r[i], period=2 * np.pi) / np.maximum(r2, 1e-6), 1)
        new[me, :2] = o + d * (1 + (grow - 1) * share[me])[:, None]
    E, _ = b.edges(p["F"])
    d = np.bincount(E.ravel(), minlength=len(V))[:, None]
    for _ in range(8):
        m = np.zeros_like(new)
        np.add.at(m, E[:, 0], new[E[:, 1]])
        np.add.at(m, E[:, 1], new[E[:, 0]])
        new += (m / d - new) * 0.5 * np.clip(share * 2, 0, 1)[:, None]
    p["V"] = new


def belt(w, y0, y1, off=0.24, tris=900, name="belt", paint=None, thick=0.014, wave=0.0, spot="gear"):
    return w.patch(name, lambda R: (R[:, 1] > y0 + wave * np.sin(R[:, 0] * 3.1)) & (R[:, 1] < y1 + wave * np.sin(R[:, 0] * 3.1)) & (np.abs(R[:, 0]) < 2.2), off, level=2, ease=34, spot=spot, tris=tris, thick=thick, round=0.003, paint=paint or wd.leather("#2c1c12"))


def arm_place(R):
    """How far down the arm a point is: 0 at the shoulder, 1 at the elbow, 2 at the wrist. And which side."""
    J = b.base()[0]
    c = lambda n: J[b.cubes()[n]].mean(0)
    P = R * [1, 1, 1]
    P = np.column_stack([np.abs(P[:, 0]), P[:, 1:]])
    a, e, h = c("joint-l-shoulder"), c("joint-l-elbow"), c("joint-l-hand")
    t1, t2 = ((P - a) @ (e - a)) / ((e - a) @ (e - a)), ((P - e) @ (h - e)) / ((h - e) @ (h - e))
    near = np.linalg.norm(P - (a + np.clip(t1, 0, 1)[:, None] * (e - a)), axis=1) < 1.0
    near2 = np.linalg.norm(P - (e + np.clip(t2, 0, 1.1)[:, None] * (h - e)), axis=1) < 0.75
    return np.where(near2 & (t2 > 0.02), 1 + t2, np.where(near & (P[:, 0] > 1.55), np.clip(t1, 0, 1), -1))


def stiff(Q, W, all_):
    """Hard leather goes with the forearm alone, so it doesn't flare when the elbow bends."""
    o = np.zeros_like(W)
    o[Q[:, 0] > 0, all_.index("foreL")] = 1
    o[Q[:, 0] <= 0, all_.index("foreR")] = 1
    return o


def sleeve(w, lo, hi, side=0, off=0.14, tris=700, name="bracer", paint=None, thick=0.012, spot="gear", ease=14, rag=0.0, weight=None):
    def keep(R):
        t = arm_place(R) + (wd.rag(R, seed=17) * rag if rag else 0)
        return (t > lo) & (t < hi) & ((R[:, 0] * side > 0) if side else True)
    return w.patch(name, keep, off, level=2, ease=ease, spot=spot, tris=tris, thick=thick, round=0.003, paint=paint or wd.leather("#33211a"), weight=weight)


def wraps(w, lo, hi, col="#6d6250", turns=7, side=0, tris=1100, off=0.09):
    """Strips of cloth wound round the forearm: ridges come from the winding."""
    return sleeve(w, lo, hi, side, off=lambda R: off + 0.055 * (0.5 + 0.5 * np.sin(arm_place(R) * turns * 2 * np.pi + np.arctan2(R[:, 2] - 0.9, R[:, 0] * np.sign(R[:, 0]) - 3.6) + wd.noise(R, 3.0, 47, 2) * 3)), name="wraps", paint=wd.cloth(col, "#93876c", soak=0.35), thick=0.007, spot="cloth", tris=tris, ease=2)


def strap(w, a, c, wide, off=0.05, name="strap", tris=1100, paint=None, spot="gear", thick=0.0055):
    """A band over one shoulder and round the back, pulled taut: it follows the tightest line round the body, as real straps do."""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    from scipy.spatial import ConvexHull, cKDTree
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = b.unit(c - a)
    n = np.array([-d[1], d[0], 0.0])
    top = int(w.levels[2].max()) + 1
    R, S = w.R[:top], w.S[:top]
    body = (R[:, 1] > 1.2) & (R[:, 1] < 5.80) & (arm_place(R) < 0.05) & (np.abs(R[:, 0]) < 2.1)
    N = b.normals(S, w.levels[2])[body]
    q, S, skin = S[body & (np.abs((R - a) @ n) < 0.09)], S[body], cKDTree(S[body])
    o = q.mean(0)
    x, y, m = np.linalg.svd(q - o, full_matrices=False)[2]
    flat = np.column_stack([(q - o) @ x, (q - o) @ y])
    H = flat[ConvexHull(flat).vertices]
    H = np.vstack([H, H[:1]])
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))]
    at = np.linspace(0, run[-1], 241)
    L = np.column_stack([np.interp(at, run, H[:, i]) for i in (0, 1)])[:-1]
    L = gaussian_filter1d(L, 3, axis=0, mode="wrap")
    P = o + L[:, :1] * x + L[:, 1:] * y
    go = b.unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    out = np.cross(go, m)
    if (out * (P - o)).sum() < 0:
        out = -out
    u = np.linspace(-1, 1, 9)
    G = P[None] + (u[:, None, None] * wide * w.k * 10 * 0.1) * m + out[None] * off * w.k
    for _ in range(4):  # lift it wherever skin would come through, evenly along the band
        j = skin.query(G)[1]
        need = np.maximum(off * w.k - ((G - S[j]) * N[j]).sum(-1), 0)
        need = gaussian_filter1d(maximum_filter1d(need, 7, axis=1, mode="wrap"), 3, axis=1, mode="wrap")
        G = G + out[None] * (0.35 * need + 0.65 * need.max(0) * 0.5)[..., None]
    G = np.concatenate([G, G[:, :1]], 1)
    crown = (0.6 + 0.4 * (1 - u**4))[:, None, None]
    V, F = slab(G if np.cross(G[1, 0] - G[0, 0], G[0, 1] - G[0, 0]) @ out[0] < 0 else G[::-1], thick * crown)
    p = w.solid(name, V, F, spot=spot, tris=tris, paint=paint or wd.leather("#3a2417", stitch=True))
    p["R"] = np.column_stack([np.tile(np.repeat(u, 241), 2), np.tile(np.tile(np.arange(241) * at[1] / (wide * w.k), 9), 2), np.zeros(len(V))])
    return p


def under(waist, hem):
    """Skin that trousers always cover is left out of the model."""
    def f(V, F, W):
        R = b.base()[0][: b.BODY]
        hid = (R[:, 1] < waist) & (R[:, 1] > hem) & (np.abs(R[:, 0]) < 2.2)
        return ~hid[F].all(1)
    return f


def lines(s, frown=0.5, folds=0.5, eyes=0.4):
    for i, (d, k) in enumerate([(d, frown) for d in sk.FROWN] + [(d, folds) for d in sk.FOLDS] + [(d, eyes) for d in sk.EYES]):
        if k:
            s.fold(**(d | dict(deep=d["deep"] * k)), seed=i)


# ---------------------------------------------------------------- the Hulks

def bulk(k=1.0, legs=1.0, head=0.96, neck=1.0):
    """How much thicker and longer each part grows, from a strong man (0) to a full Hulk (1)."""
    g = lambda a, c=1.0: (1 + (a - 1) * k, 1 + (c - 1) * k)
    l = lambda a, c=1.0: (1 + (a - 1) * k * legs, 1 + (c - 1) * k)
    d = pair({"upperarm01": g(1.62, 1.04), "upperarm02": g(1.62, 1.04), "lowerarm01": g(1.66, 1.06), "lowerarm02": g(1.50, 1.06), "wrist": g(1.46, 1.42), "shoulder01": g(1.42, 1.18), "clavicle": g(1.25, 1.22),
              "upperleg01": l(1.26, 0.97), "upperleg02": l(1.28, 0.97), "lowerleg01": l(1.34, 0.94), "lowerleg02": l(1.28, 0.94), "foot": l(1.36, 1.26)}
             | {f"metacarpal{j}": g(1.42, 1.32) for j in (1, 2, 3, 4)} | {f"finger{f}-{j}": g(1.55, 1.24) for f in (1, 2, 3, 4, 5) for j in (1, 2, 3)} | {f"toe{f}-{j}": g(1.3, 1.1) for f in (1, 2, 3, 4, 5) for j in ((1, 2) if f == 1 else (1, 2, 3))})
    return d | {"spine01": g(1.30, 1.10), "spine02": g(1.32, 1.08), "spine03": g(1.24, 1.0), "spine04": g(1.20, 1.0), "spine05": g(1.16, 1.0), "neck01": g(1 + 0.55 * neck, 0.92), "neck02": g(1 + 0.45 * neck, 0.92), "neck03": g(1.25, 0.95), "head": (head, head)}


STRONG = {
    "torso/torso-vshape-incr": 0.5, "torso/torso-muscle-dorsi-incr": 1.0, "torso/torso-muscle-pectoral-incr": 1.0, "torso/measure-shoulder-dist-incr": 0.9, "torso/torso-scale-depth-incr": 0.5,
    "arms/both:upperarm-muscle-incr": 1.0, "arms/both:upperarm-shoulder-muscle-incr": 1.0, "arms/both:lowerarm-muscle-incr": 1.0,
    "hands/both:hand-fingers-diameter-incr": 1.0, "legs/both:upperleg-muscle-incr": 1.0, "legs/both:lowerleg-muscle-incr": 1.0, "neck/neck-scale-vert-decr": 0.3,
}
SCOWL = {f"expression/units/caucasian/{k}": v for k, v in {"eyebrows-pair:-down": 1.0, "nose-pair:-elevation": 0.4, "nose-compression": 0.5, "mouth-depression": 0.12, "eye-pair:-slit": 0.30}.items()}
HULK_FACE = {
    "head/head-square": 0.38, "head/head-round": 0.25, "head/head-age-incr": 0.25, "head/head-scale-vert-decr": 0.35, "head/head-scale-horiz-incr": 0.35,
    "forehead/forehead-scale-vert-decr": 1.0, "forehead/forehead-nubian-decr": 0.15, "forehead/forehead-trans-backward": 0.35,
    "eyebrows/eyebrows-trans-forward": 0.6, "eyebrows/eyebrows-trans-down": 0.65, "eyebrows/eyebrows-angle-down": 0.8,
    "eyes/both:eye-scale-decr": 0.25, "eyes/both:eye-push1-in": 0.4, "eyes/both:eye-bag-incr": 0.5, "eyes/both:eye-bag-out": 0.4, "eyes/both:eye-eyefold-down": 0.6,
    "nose/nose-width1-incr": 1.0, "nose/nose-width2-incr": 0.8, "nose/nose-width3-incr": 0.9, "nose/nose-flaring-incr": 1.0, "nose/nose-nostrils-width-incr": 0.6, "nose/nose-point-width-incr": 0.9, "nose/nose-scale-vert-decr": 0.6, "nose/nose-scale-depth-decr": 0.8, "nose/nose-compression-compress": 0.4, "nose/nose-point-up": 0.3,
    "mouth/mouth-scale-horiz-incr": 0.9, "mouth/mouth-angles-down": 0.25, "mouth/mouth-trans-down": 0.25, "mouth/mouth-upperlip-volume-decr": 0.3, "mouth/mouth-philtrum-volume-incr": 0.6, "mouth/mouth-laugh-lines-in": 0.6,
    "chin/chin-width-incr": 1.0, "chin/chin-bones-incr": 1.0, "chin/chin-prominent-incr": 0.4, "chin/chin-height-incr": 0.05, "chin/chin-jaw-drop-incr": 0.2, "chin/chin-cleft-incr": 0.3,
    "cheek/both:cheek-bones-incr": 0.9, "cheek/both:cheek-volume-decr": 0.25,
}
GREEN = dict(defined=0.34, photo="old_lightskinned_male_diffuse", skin="#445329", deep="#26331a", light="#5f6e38", flush="#4c4524", lips="#5b5738", nails="#8d8a62", vein="#7f9a8a", hair="#0f0d0a", dirt="#7a4f35", dirty=0.45, pores=1.6, rough=0.58, grain=0.24, mottle=0.85)


def slopes(up=0.42, delt=0.0, crown=0.22):
    """The big muscle from neck to shoulder, which gives a Hulk no visible neck from behind, and a rounder skull."""
    def f(c):
        c.pull("crown", (0.95, 0.9, 1.25), (0, crown, 0))
        c.pull("trap", (1.15, 0.95, 0.9), (-0.05, up, -0.10))
        c.pull("nape", (1.0, 1.0, 0.8), (0, 0.06, -0.20))
        if delt:
            c.size("deltoid", (1.1, 1.1, 1.0), (1 + delt, 1 + delt, 1 + delt))
    return f


def carve_hulk(s):
    lines(s, 0.60, 0.30, 0.20)
    s.swell((0.13, 7.60, 1.5), (0.09, 0.10, 0.4), 0.030)
    s.swell((0.36, 7.50, 1.4), (0.24, 0.07, 0.5), 0.022)
    s.veins(sk.VEINS)


def wear_hulk(w):
    trousers(w, "#352a44", worn="#655870", hem=-4.2, tall=1.3, slack=0.08, puff=0.62)
    belt(w, 1.15, 1.62, 0.42, paint=wd.cloth("#4a3b2a", "#7d6a4c", soak=0.3), spot="cloth", thick=0.022, wave=0.06)


HULK = dict(
    height=2.5, body=b.male(1.0, 0.40) | STRONG, face=HULK_FACE | SCOWL, swell=bulk(1.0), sculpt=slopes(0.46, 0.05, 0.10), stand=dict(arm=30, fore=(0.10, 0.34), leg=9.0, curl=(34, 82, 112), bow=13.0),
    relief=5.2, carve=carve_hulk, clay=(0.22, 0.30, 0.13), paint=GREEN, wear=wear_hulk, bare=under(1.15, -2.9),
    hair=dict(style=None, colour="#1c1611", contrast=1.3, locks=[dict(count=2300, long=0.60, wide=0.100, pieces=6, clear=0.03, fringe=1.3, fall=0.30, lift=(0.12, 0.50)), dict(count=260, long=0.62, wide=0.070, pieces=6, clear=0.09, fall=0.20, lift=(0.30, 0.70), seed=5)]), brows=dict(style="eyebrow012", colour="#12100c", full=0.6, thick=2.2, tall=1.15), eyes=dict(colour="brown", white="#cfc7a4", iris="#7c8f34"),
)


# ---------------------------------------------------------------- Doc Green: calmer, older, dressed for the road

def wear_doc(w):
    trousers(w, "#4c3d2e", worn="#7a6850", hem=-6.6, tall=0.35, slack=0.11, seed=8, tris=4600, puff=0.75, frames=20)
    def tunic(R):  # a sleeveless shirt: over the shoulders, open at the neck, held by the belt
        x, y, z = np.abs(R[:, 0]), R[:, 1], R[:, 2]
        neck = (np.hypot(x / 0.86, (z + 0.05) / 0.92) < 1) & (y > 5.1)
        vee = (z > 0.1) & (x < 0.10 + 0.72 * step(4.55, 5.75, y))
        return (y > 1.35) & (y < 6.05) & ~neck & ~(vee & (y > 4.55)) & (x < 1.78 + 0.05 * wd.rag(R, seed=14)) & (arm_place(R) < 0.06)
    p = w.patch("tunic", tunic, 0.11, level=2, ease=22, spot="cloth", tris=3600, frames=20, slack=0.12, stiff=7, bend=0.15, mass=0.4, quality=5, thick=0.007, paint=wd.cloth("#6b5a41", "#94835f", soak=0.35))
    p["pin"] = np.maximum(step(5.1, 5.6, p["R"][:, 1]), 0.8 * step(2.1, 1.7, p["R"][:, 1]))
    skirt(w, 1.62, 0.40, "#6b5a41", "#94835f", flare=0.05, folds=9, deep=0.014, tris=2600, seed=6, tear=0.16)
    belt(w, 1.45, 2.05, 0.40, tris=1100)
    wraps(w, 1.25, 1.95, "#7b6c52")


DOC_GREEN = dict(
    height=2.42, body=b.male(0.95, 0.35) | STRONG, stand=dict(arm=27, fore=(0.08, 0.36), leg=6.0, curl=(24, 58, 80), bow=6.0),
    face=HULK_FACE | {"head/head-age-incr": 0.55, "forehead/forehead-scale-vert-decr": 0.45, "forehead/forehead-trans-backward": 0.15, "eyebrows/eyebrows-trans-forward": 0.4, "eyebrows/eyebrows-angle-down": 0.2, "eyebrows/eyebrows-trans-down": 0.4, "nose/nose-width1-incr": 0.6, "nose/nose-width2-incr": 0.5, "nose/nose-scale-vert-decr": 0.1, "nose/nose-scale-depth-decr": 0.3, "nose/nose-flaring-incr": 0.5,
                      "mouth/mouth-angles-down": 0.0, "mouth/mouth-scale-horiz-incr": 0.6, "mouth/mouth-trans-down": 0.1, "chin/chin-width-incr": 0.75, "chin/chin-height-incr": 0.25, "chin/chin-bones-incr": 0.8}
    | {"expression/units/caucasian/eyebrows-pair:-down": 0.35, "expression/units/caucasian/eye-pair:-slit": 0.20, "expression/units/caucasian/mouth-corner-puller": 0.12},
    swell=bulk(0.78, legs=0.9), sculpt=slopes(0.34), relief=2.6, carve=lambda s: (lines(s, 0.40, 0.34, 0.26), s.veins(sk.VEINS, high=0.015)), paint=GREEN | dict(skin="#4f5b31", deep="#333c20", light="#6b7340", flush="#454226", beard="#12100c", stubble=0.95, shaved=0.9), wear=wear_doc, bare=under(1.15, -5.6),
    hair=dict(style=None, colour="#1b1611", locks=[dict(count=1300, long=0.72, wide=0.18, go=swept, fringe=1.3, lift=(0.12, 0.42), clear=0.04, trim=sides)]),
    brows=dict(style="eyebrow012", colour="#1a1611", hairs=420, tall=1.05, wide=0.0036, long=0.100, full=0.6), eyes=dict(colour="brown", white="#cdc6a8", iris="#6f7a35"),
)


def beard_place(R, kind="full"):
    x, y, z = np.abs(R[:, 0]), R[:, 1], R[:, 2]
    lips = np.hypot(x / 0.30, (y - 6.655) / 0.085) < 1
    chin = step(6.16, 6.28, y) * step(6.60, 6.48, y) * step(0.62, 0.45, x) * (z > 0.75)
    lip = step(6.70, 6.73, y) * step(6.82, 6.79, y) * step(0.34, 0.26, x) * (z > 1.2)
    side = step(6.18, 6.30, y - 0.12 * step(0.9, 0.3, z)) * step(6.72, 6.52, y - np.clip(x - 0.45, 0, 1) * 1.7) * (z > 0.15) * (x > 0.30) * (x < 0.80)
    return (chin + 0.8 * lip + (0.9 * side if kind == "full" else 0)) * ~lips


def beard_length(R):
    """Longest on the chin, short where it meets the cheek, and trimmed over the lip."""
    x, y, z = abs(R[0]), R[1], R[2]
    if y > 6.70 and x < 0.40:
        return 0.24
    return 0.22 + 0.78 * float(step(6.80, 6.42, y)) * (0.60 + 0.40 * float(step(0.75, 0.25, x)))


# ---------------------------------------------------------------- the Red King: long dark hair, a beard, a fur-collared mantle

def fur_place(R):
    return (R[:, 1] > 4.75 + 0.35 * np.cos(R[:, 0] * 1.3)) & (R[:, 1] < 5.95) & (np.abs(R[:, 0]) < 2.15) & (arm_place(R) < 0.22) & ~((np.abs(R[:, 0]) < 0.55 + 0.35 * (5.9 - R[:, 1])) & (R[:, 2] > 0.35))


def cape(w, long_, col, worn, half=1.0, flare=0.30, tris=4600, rows=64, cols=112):
    """A heavy cape hung from the shoulders down the back, clear of the arms. long_: how far it falls, in plain-mesh decimetres."""
    from scipy.spatial import cKDTree
    n = int(w.levels[2].max()) + 1
    S, R = w.S[:n], w.R[:n]
    body = (np.abs(R[:, 0]) < 2.15) & (R[:, 1] > -4) & (R[:, 1] < 5.9)
    S, R = S[body], R[body]
    k = w.k
    top = S[(R[:, 1] > 5.0) & (R[:, 1] < 5.6)]
    hw = np.abs(top[:, 0]).max() * 0.93 * half
    u, t = np.linspace(-1, 1, cols), np.linspace(0, 1, rows)
    # the top edge lies along the ridge of the shoulders
    flat = cKDTree(S[:, :1])
    ridge = np.array([S[i][np.argmax(S[i][:, 2])] for i in flat.query_ball_point((u * hw)[:, None], 0.03)])
    z0 = np.convolve(np.pad(ridge[:, 2], 6, mode="edge"), np.ones(13) / 13, "valid") + 0.10 * k
    y0 = np.convolve(np.pad(ridge[:, 1], 6, mode="edge"), np.ones(13) / 13, "valid")
    G = np.zeros((rows, cols, 3))
    G[..., 0] = u * hw * (1 + flare * t[:, None])
    G[..., 2] = z0 - long_ * k * t[:, None]
    side = cKDTree(S[:, [0, 2]])
    near = side.query_ball_point(G[..., [0, 2]].reshape(-1, 2), 0.05)
    back = np.array([S[i][:, 1].max() if len(i) else -9 for i in near]).reshape(rows, cols)
    back[0] = y0
    back = np.maximum.accumulate(back, 0) + 0.12 * k + 0.05 * t[:, None]
    for _ in range(6):
        back[1:-1, 1:-1] = np.maximum(back[1:-1, 1:-1], (back[:-2, 1:-1] + back[2:, 1:-1] + back[1:-1, :-2] + back[1:-1, 2:]) / 4)
    G[..., 1] = back + 0.045 * np.sin(u * 15 + 1.1 * np.sin(u * 5)) * np.clip(t * 2.2, 0, 1)[:, None]
    p = w.sheet("cape", G, spot="cloth", tris=tris, frames=32, slack=0.05, stiff=9, bend=0.5, mass=0.5, quality=5, thick=0.012, paint=wd.cloth(col, worn, soak=0.55), cut=lambda g: g[:, 1] < 0.94 + 0.08 * wd.rag(np.column_stack([g * [12, 0], np.zeros(len(g))]), f=1.0, seed=9))
    p["pin"] = step(0.05, 0.0, p["R"][:, 1])
    p["weight"] = lambda Q, W, names: _hang(Q, W, names, float(z0.max()))
    return p


def wear_king(w):
    trousers(w, "#2b211d", worn="#54453a", hem=-6.4, tall=0.35, slack=0.11, seed=21, tris=4200, puff=0.85, frames=20)
    cape(w, 6.6, "#332622", "#4c3a30")
    skirt(w, 1.72, 0.74, "#301813", "#5a3a2c", flare=0.07, folds=13, deep=0.017, tris=3000, seed=12, tear=0.20)
    w.patch("collar", fur_place, 0.42, level=2, ease=20, spot="gear", tris=1300, thick=0.02, paint=wd.fur("#2e2219", "#58452f"))
    belt(w, 1.30, 2.15, 0.30, tris=1000, paint=wd.leather("#2a1812"))
    sleeve(w, 1.34, 1.96, off=0.085, tris=1300, weight=stiff, paint=wd.leather("#35211a", "#5c4029"))


def _hang(Q, W, names, top):
    """A hanging mantle follows the back near the shoulders and sways with the hips lower down."""
    t = np.clip((top - Q[:, 2]) / top, 0, 1)
    out = np.zeros_like(W)
    c, s, h = names.index("chest"), names.index("spine"), names.index("hips")
    k = step(0.10, 0.55, t)
    out[:, c], out[:, s], out[:, h] = 1 - k, k * 0.5, k * 0.5
    return out


RED_KING = dict(
    height=2.95, body=b.male(1.0, 0.55) | STRONG, stand=dict(arm=33, fore=(0.12, 0.40), leg=9.0, curl=(38, 90, 120), bow=11.0),
    face=HULK_FACE | {"head/head-age-incr": 0.5, "nose/nose-hump-incr": 0.6, "nose/nose-scale-depth-decr": 0.35, "nose/nose-scale-vert-decr": 0.25, "nose/nose-width1-incr": 0.7, "cheek/both:cheek-bones-incr": 1.0, "cheek/both:cheek-volume-decr": 0.7, "chin/chin-prognathism-incr": 0.3, "chin/chin-height-incr": 0.3, "eyes/both:eye-scale-decr": 0.3, "mouth/mouth-angles-down": 0.4}
    | SCOWL | {"expression/units/caucasian/nose-pair:-elevation": 0.55, "expression/units/caucasian/eyebrows-pair:-down": 0.85},
    swell=bulk(1.08, head=0.95), sculpt=slopes(0.50, 0.06), relief=3.0, carve=lambda s: (lines(s, 0.60, 0.40, 0.28), s.veins(sk.VEINS)),
    paint=dict(photo="old_lightskinned_male_diffuse", skin="#6a3322", deep="#3f1a12", light="#8c5038", flush="#552218", lips="#54231c", nails="#6e5344", vein="#8a6a70", hair="#0c0908", dirt="#5f3a2a", dirty=0.35, pores=1.35, rough=0.62, grain=0.17, beard="#0d0a08", stubble=0.85), wear=wear_king, bare=under(1.0, -5.4),
    hair=dict(style=None, colour="#1c1410", fur="#58452f", locks=[dict(count=420, long=1.75, wide=0.17, go=swept, fringe=1.4, fall=0.42, lift=(0.08, 0.30), pieces=8, clear=0.05, spot="horn"), dict(count=760, long=0.8, wide=0.11, go=swept, fringe=0.8, lift=(0.05, 0.25), clear=0.03, seed=4), dict(count=1900, long=0.50, wide=0.075, on="jaw", where=lambda R: beard_place(R, "full"), go=lambda R, r: np.array([R[0] * (0.9 if R[1] > 6.70 else 0.25), -1.0, 0.30]) + r.normal(0, 0.20, 3), fringe=0, lift=(0.1, 0.45), pieces=3, clear=0.02, trim=beard_length),
                                                              dict(count=1500, long=0.55, wide=0.22, on="skin", spot="gear2", where=lambda R: fur_place(R).astype(float), go=lambda R, r: np.array([R[0] * 0.5, -1.0, R[2] * 0.4]) + r.normal(0, 0.35, 3), fringe=0, lift=(0.25, 0.7), pieces=2, clear=0.44, seed=7)]),
    brows=dict(style="eyebrow009", colour="#17110d", hairs=440, tall=1.25, wide=0.0040, long=0.115), eyes=dict(colour="brown", white="#cdb99a", iris="#b0701e"),
)


# ---------------------------------------------------------------- Steve Rogers, the gladiator

def ring(w, y, grow=0.0, n=160):
    """The body's outline at one height: centre and radii of an oval round it, in metres."""
    R, S = w.R[: int(w.levels[2].max()) + 1], w.S[: int(w.levels[2].max()) + 1]
    q = S[(np.abs(R[:, 1] - y) < 0.12) & (np.abs(R[:, 0]) < 2.4)]
    lo, hi = q.min(0), q.max(0)
    return (lo + hi) / 2, (hi - lo)[:2] / 2 + grow


def skirt(w, top, long_, col, worn, flare=0.10, folds=11, deep=0.018, tris=3400, seed=3, tear=0.05):
    """A cloth skirt with folds, let fall from the waist."""
    c, r = ring(w, top, 0.012 * w.k * 10)
    a, t = np.linspace(0, 2 * np.pi, 200, endpoint=False), np.linspace(0, 1, 46)[:, None]
    hip = ring(w, 0.4)[1]
    grow = np.minimum(t * 3.2, 1) * (np.maximum(hip - r, 0).max() + 0.02) + flare * t
    wave = deep * np.clip(t * 4, 0, 1) * np.cos(a * folds + 1.3 * np.sin(a * 2 + seed))
    G = np.stack([c[0] + (r[0] + grow + wave) * np.cos(a), c[1] + (r[1] + grow + wave) * np.sin(a), c[2] - long_ * t * np.ones_like(a)], -1)
    n = lambda g: wd.rag(np.column_stack([g[:, 0] * 16, np.zeros(len(g)), np.zeros(len(g))]), f=1.0, seed=seed)
    p = w.sheet("kilt", G, wrap=True, spot="cloth", tris=tris, frames=34, slack=0.05, stiff=9, bend=0.4, mass=0.35, quality=5, thick=0.005, paint=wd.cloth(col, worn, soak=0.35), cut=lambda g: g[:, 1] < 1 - tear * (0.6 + n(g)))
    p["pin"] = step(0.12, 0.05, p["R"][:, 1])
    p["weight"] = _skirt
    return p


def slab(P, thick):
    """A thin solid from a grid of points: front, back and edges."""
    r, c = P.shape[:2]
    N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    N = b.unit(N)
    V = np.vstack([(P + N * thick / 2).reshape(-1, 3), (P - N * thick / 2).reshape(-1, 3)])
    i = np.arange(r * c).reshape(r, c)
    q = lambda a, d, k: np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 4) if not d else np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4)
    k = r * c
    F = [q(i, False, 0), q(i + k, True, 0)]
    for e in (i[0], i[:, -1], i[-1][::-1], i[::-1, 0]):
        F.append(np.stack([e[:-1], e[:-1] + k, e[1:] + k, e[1:]], 1))
    return V, np.vstack(F)


def many(parts):
    V, F, n = [], [], 0
    for v, f in parts:
        V.append(v), F.append(f + n)
        n += len(v)
    return np.vstack(V), np.vstack(F)


def stud(p, n, r, h):
    """A rivet: a small dome standing on a surface."""
    a, t = np.linspace(0, 2 * np.pi, 9)[:, None], np.linspace(0, 1, 4)[None]
    n = b.unit(np.asarray(n, float))
    x = b.unit(np.cross(n, [0.3, 0.5, 0.8]))
    y = np.cross(n, x)
    rr, hh = r * np.cos(t * np.pi / 2), h * np.sin(t * np.pi / 2)
    P = p + (np.cos(a) * rr)[..., None] * x + (np.sin(a) * rr)[..., None] * y + (hh * np.ones_like(a))[..., None] * n
    i = np.arange(9 * 4).reshape(9, 4)
    return P.reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)


def strips(w, top, long_, count=15, wide=0.052, off=0.030, col="#3b2519", tris=2600):
    """The hanging leather strips of a fighter's belt, each with two rivets."""
    c, r = ring(w, top, off * w.k * 10)
    hip = ring(w, 0.4)[1]
    lean = (np.maximum(hip - r, 0).max() + 0.075) / long_
    parts = []
    for i in range(count):
        a = 2 * np.pi * (i + 0.5) / count
        out, side = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
        base = np.array([c[0] + r[0] * np.cos(a), c[1] + r[1] * np.sin(a), c[2]])
        L = long_ * (1 + 0.05 * np.sin(i * 2.4))
        t, u = np.linspace(0, 1, 14)[:, None], np.linspace(-1, 1, 6)[None]
        end = np.clip(1 - np.clip((t - 0.86) / 0.14, 0, 1) ** 2 * 0.55, 0, 1)
        bow = 0.008 * np.sin(t * 5 + i * 1.7)
        P = base + (u * wide / 2 * end)[..., None] * side + (np.minimum(t * L, 0.13) * lean * 1.5 + np.maximum(t * L - 0.13, 0) * 0.10 + bow - 0.003 * u**2)[..., None] * out - (t * L * np.ones_like(u))[..., None] * np.array([0, 0, 1])
        parts.append(slab(P, 0.005))
        for k in (3, 11):
            parts.append(stud(P[k, 2:4].mean(0) + out * 0.002, out, 0.007, 0.004))
    V, F = many(parts)
    p = w.solid("strips", V, F, spot="gear", tris=tris, paint=wd.leather(col, "#80593a"))
    p["weight"] = _skirt
    return p


def pauldron(w, side, col="#77726a", plates=4, size=1.0, tris=1500):
    """A shoulder guard of overlapping curved plates with rolled edges and rivets."""
    R, S = w.R[: int(w.levels[2].max()) + 1], w.S[: int(w.levels[2].max()) + 1]
    t = arm_place(R)
    here = lambda lo, hi: S[(t > lo) & (t < hi) & (R[:, 0] * side > 0)]
    top, low = here(0.0, 0.15).mean(0), here(0.55, 0.7).mean(0)
    down = b.unit(low - top)
    out = np.array([side, 0, 0.0])
    out = b.unit(out - down * (out @ down))
    front = np.cross(down, out)
    q = here(0.02, 0.35)
    rad = np.percentile(np.linalg.norm((q - top) - ((q - top) @ down)[:, None] * down, axis=1), 90) * 1.05 * size
    parts, L = [], np.linalg.norm(low - top)
    for i in range(plates):
        a = np.linspace(-1.75, 1.75, 30)[:, None]
        v = np.linspace(0, 1, 9)[None]
        z0, z1 = -0.62 + 0.36 * i, -0.62 + 0.36 * i + 0.47  # plates overlap like tiles
        z = (z0 + (z1 - z0) * v) * L * 0.78
        dome = np.sqrt(np.clip(1 - np.clip(-(z0 + (z1 - z0) * v) / 0.85, 0, 1) ** 2, 0.05, 1))
        r = rad * (1.03 + 0.035 * i) * dome + 0.012 * v**3 + 0.006 * (v > 0.9)
        cut = 1 - 0.10 * (np.abs(a) / 1.75) ** 4
        P = top + (np.cos(a * cut) * r)[..., None] * out + (np.sin(a * cut) * r)[..., None] * front + (z * np.ones_like(a))[..., None] * down
        if side < 0:
            P = P[::-1]
        parts.append(slab(P, 0.006))
        for k in (2, 27):
            n = b.unit(P[k, 4] - top - ((P[k, 4] - top) @ down) * down)
            parts.append(stud(P[k, 4] + n * 0.003, n, 0.008, 0.006))
    V, F = many(parts)
    p = w.solid(f"guard{side}", V, F, spot="gear", tris=tris, paint=wd.metal(col, rusty=0.22, shine=0.5))
    arm = "armL" if side > 0 else "armR"

    def weight(Q, W, names):
        o = np.zeros_like(W)
        k = 0.45 + 0.45 * step(-0.2, 0.6, ((Q - top) @ down) / L)
        o[:, names.index(arm)], o[:, names.index("chest")] = k, 1 - k
        return o
    p["weight"] = weight
    return p


def disc(w, y, r, col, name="buckle", up=0.0):
    """A plain round buckle at the front of the belt."""
    c, e = ring(w, y)
    at = np.array([c[0], c[1] - e[1] - 0.030 * w.k * 10, c[2] + up])
    a, t = np.linspace(0, 2 * np.pi, 33)[:, None], np.linspace(0.02, 1, 12)[None]
    h = 0.010 * (1 - t**2) + 0.007 * np.exp(-(((t - 0.88) / 0.07) ** 2)) + 0.004 * np.exp(-(((t - 0.45) / 0.06) ** 2))
    P = at + (np.cos(a) * t * r)[..., None] * np.array([1, 0, 0]) + (np.sin(a) * t * r)[..., None] * np.array([0, 0, 1]) + (h * np.ones_like(a))[..., None] * np.array([0, -1, 0])
    V, F = slab(P, 0.005)
    return w.solid(name, V, F, spot="gear", tris=360, paint=wd.metal(col, rusty=0.05), weight="hips")


def wear_steve(w):
    skirt(w, 1.55, 0.44, "#64231c", "#93503f", flare=0.07)
    strips(w, 1.62, 0.33)
    belt(w, 1.28, 2.05, 0.30, tris=1000, paint=wd.leather("#32201a", "#85603d"))
    disc(w, 1.66, 0.052, "#8a7a55")
    # a harness: two straps that cross, with a guard on each shoulder
    strap(w, (0.95, 5.3, 0.6), (-1.15, 2.0, 0.9), 0.21, off=0.03, paint=wd.leather("#402819", "#8a6440", stitch=True))
    strap(w, (-0.95, 5.3, 0.6), (1.15, 2.0, 0.9), 0.21, off=0.075, name="strap2", paint=wd.leather("#402819", "#8a6440", stitch=True))
    pauldron(w, 1)
    pauldron(w, -1)
    sleeve(w, 1.33, 1.95, off=0.065, tris=1100, weight=stiff, paint=wd.leather("#4a2c1c", "#93683f"))
    # tall boots over a stocking shape, so no toes show: upper, turned-down cuff, sole and three buckled bands
    foot = lambda R: step(-6.9, -7.6, R[:, 1])
    fold = lambda R: 0.030 * np.sin(R[:, 1] * 7.5 + 2.5 * wd.noise(R, 1.6, 57, 2) * 6) * step(-7.4, -6.6, R[:, 1]) * step(-4.4, -5.2, R[:, 1])
    tan = wd.leather("#4f241b", "#8a573c")
    w.patch("boots", lambda R: R[:, 1] < -4.15, lambda R: 0.07 + 0.05 * foot(R) + fold(R), on="tights", level=2, ease=14, spot="gear", tris=2600, thick=0.006, paint=tan)
    w.patch("cuff", lambda R: (R[:, 1] < -4.02 + 0.10 * np.sin(R[:, 0] * 9)) & (R[:, 1] > -4.75 + 0.10 * np.sin(R[:, 0] * 7 + R[:, 2] * 5)), lambda R: 0.15 + 0.05 * step(-4.2, -4.7, R[:, 1]), on="tights", level=2, ease=6, spot="gear", tris=900, thick=0.008, paint=wd.leather("#3a2118", "#8a6240"))
    w.patch("soles", lambda R: R[:, 1] < -7.98, 0.17, on="tights", level=2, ease=10, spot="gear", tris=900, thick=0.012, paint=wd.leather("#1d130e", "#5b4532"))
    for i, (y, lean) in enumerate(((-5.25, 0.10), (-6.05, -0.08), (-6.85, 0.22))):
        w.patch(f"band{i}", lambda R, y=y, lean=lean: np.abs(R[:, 1] - y - lean * R[:, 2]) < 0.10, 0.17, on="tights", level=2, ease=14, spot="gear", tris=500, thick=0.007, paint=wd.leather("#33201a", "#7d5a3c"))


def _skirt(Q, W, names):
    """Hangs from the hips; lower down each side goes along with its own leg."""
    top = Q[:, 2].max()
    low = step(0.06, 0.40, top - Q[:, 2]) * 0.62
    left = step(-0.10, 0.10, Q[:, 0])
    out = np.zeros_like(W)
    out[:, names.index("hips")] = 1 - low
    out[:, names.index("thighL")], out[:, names.index("thighR")] = low * left, low * (1 - left)
    return out


def boots_hide(F):
    R = b.base()[0][: b.BODY]
    return ~(R[:, 1] < -5.2)[F].all(1)


STEVE = dict(
    height=1.88, body=b.male(0.85, 0.15, 0.0, 0.8) | {"torso/torso-vshape-incr": 0.5, "torso/torso-muscle-pectoral-incr": 0.6, "torso/torso-muscle-dorsi-incr": 0.5, "torso/measure-shoulder-dist-incr": 0.5, "arms/both:upperarm-muscle-incr": 0.7, "arms/both:upperarm-shoulder-muscle-incr": 0.7, "arms/both:lowerarm-muscle-incr": 0.7},
    face={"head/head-square": 0.30, "head/head-rectangular": 0.10, "head/head-age-incr": 0.30, "forehead/forehead-scale-vert-decr": 0.1, "eyebrows/eyebrows-trans-forward": 0.25, "eyebrows/eyebrows-trans-down": 0.25,
          "eyes/both:eye-scale-decr": 0.15, "eyes/both:eye-push1-in": 0.2, "nose/nose-width1-incr": 0.15, "nose/nose-greek-incr": 0.25, "nose/nose-point-width-incr": 0.1, "mouth/mouth-scale-horiz-incr": 0.2, "mouth/mouth-upperlip-volume-decr": 0.3, "mouth/mouth-lowerlip-volume-decr": 0.1,
          "chin/chin-width-incr": 0.65, "chin/chin-bones-incr": 0.55, "chin/chin-prominent-incr": 0.35, "chin/chin-cleft-incr": 0.35, "chin/chin-height-incr": 0.1, "cheek/both:cheek-bones-incr": 0.45, "cheek/both:cheek-volume-decr": 0.35,
          "expression/units/caucasian/eyebrows-pair:-down": 0.45, "expression/units/caucasian/eye-pair:-slit": 0.36},
    swell=bulk(0.20, head=1.0), ease=6, stand=dict(arm=23, fore=(0.10, 0.30), leg=6.0, curl=(28, 66, 92), bow=2.0), relief=1.35, carve=lambda s: (lines(s, 0.20, 0.16, 0.16), s.veins(sk.VEINS, high=0.010, wide=0.022)),
    paint=dict(human=True, photo="middleage_lightskinned_male_diffuse", skin="#a66d54", vein="#a08f98", veined=0.18, dirt="#6e4632", dirty=0.40, beard="#5a4128", stubble=0.62, hair="#5b4022", shaved=0.85, rough=0.58, ruddy=0.2, calm=0.6, nose=0.2), wear=wear_steve, bare=lambda V, F, W: under(1.0, -0.6)(V, F, W) & boots_hide(F),
    hair=dict(style=None, colour="#845a27", contrast=1.15, locks=[dict(count=1850, long=0.76, wide=0.145, go=swept, fringe=1.6, lift=(0.16, 0.62), pieces=6, clear=0.04, fall=0.22, trim=sides)]), brows=dict(style="eyebrow012", colour="#48351f", hairs=360, tall=0.92, wide=0.0027, long=0.076, full=0.55), lashes="#2c2016", low_lashes=0.0, eyes=dict(colour="blue", iris="#2a3034"),
)
GLADIATOR = STEVE


def recipe(name):
    """A figure by its model name, here, in sea.py or in saga.py."""
    import importlib
    if name.upper() in globals():
        return globals()[name.upper()]
    return next(getattr(m, name.upper()) for m in map(importlib.import_module, ("sea", "saga")) if hasattr(m, name.upper()))


if __name__ == "__main__":
    import sys

    who = recipe(sys.argv[1])
    V = build(who)
    f, S, uv, _ = fine(who, V, 3)
    foot, top = S[:, 1].min(), S[:, 1].max()
    k = who["height"] / (top - foot) * 10
    out = {}
    put = lambda i, P, F, c: out.update({f"V{i}": b.swap((P - [0, foot, 0]) * k), f"F{i}": F, f"C{i}": np.array(c)})
    put(0, S, f.F, who.get("clay", (0.35, 0.30, 0.27)))
    e, _, eF, _ = b.fit(b.SYSTEM / "eyes/low-poly/low-poly.mhclo", V)
    put(1, e, eF, (0.75, 0.70, 0.55, 1.0))
    tip = V[marks()["tip"]]
    h, size = b.swap((tip - [0, foot, 0]) * k), (top - tip[1]) * k / 10
    np.savez(sys.argv[2], head=[h[0], h[1] + size * 0.6, h[2] + size * 0.10, size * 1.12], tall=who["height"], **out)
