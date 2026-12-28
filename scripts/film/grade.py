"""Turns the rendered frames of one shot into a finished clip: lens glow, colour, grain, then video.

python scripts/film/grade.py <frames folder> <out.mp4 | out folder> [fps] [first-last]
"""
import json
import subprocess
import sys
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

import cv2
import numba as nb
import numpy as np

cv2.setNumThreads(2)


def curve(x, dark=0.006, bend=1.0):
    """Deeper shadows, softer whites."""
    y = np.clip((x - dark) / (1 - dark), 0, 1) ** bend
    return y + 0.16 * y * (1 - y) * (2 * y - 1) * 2.0


_v = {}
_LIN = ((np.arange(256) / 255.0) ** 2.2).astype(np.float32)
_HOT = np.clip(_LIN - 0.55, 0, None).astype(np.float32)
_OUT = ((np.linspace(0, 1, 8193) ** 2 * 1.2) ** (1 / 2.2)).astype(np.float32)  # looked up by square root: fine steps where it is steep


@nb.njit(nogil=True, fastmath=True, cache=True)
def _grade(im, glow, lin, out_, vig, g, c, oy, ox, warm, out):
    """The colour of every spot: curve, less colour, cool shadows and warm lights, darker corners, grain."""
    h, w = im.shape[:2]
    H, W = g.shape
    v = np.empty(3, np.float32)
    for y in range(h):
        for x in range(w):
            for k in range(3):  # red, green, blue; the picture itself is stored the other way round
                q = min(max(lin[im[y, x, 2 - k]] + glow[y, x, k], 0.0), 1.2)
                i = np.sqrt(q / 1.2) * 8192.0
                j = min(int(i), 8191)
                q = out_[j] + (out_[j + 1] - out_[j]) * (i - j)
                q = min(max((min(q, 1.0) - 0.006) / 0.994, 0.0), 1.0)
                v[k] = q + 0.32 * q * (1 - q) * (2 * q - 1)
            lum = 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
            lo, hi = min(max(1 - lum * 2.2, 0.0), 1.0) * warm, min(max(lum * 1.8 - 0.8, 0.0), 1.0) * warm
            m = min(max(lum, 0.0), 1.0)
            amount = 0.0085 * (0.35 + 1.3 * np.sqrt(m) * (1 - 0.55 * lum))
            a, b = (y + oy) % H, (x + ox) % W
            for k in range(3):
                q = lum + (v[k] - lum) * 0.86
                q += lo * (-0.010, 0.002, 0.012)[k] + hi * (0.018, 0.004, -0.022)[k]
                q = q * vig[y, x] + amount * (g[a, b] + 0.35 * c[a, b, k])
                out[y, x, 2 - k] = np.uint8(min(max(q, 0.0), 1.0) * 255 + 0.5)


def grain(h, w):
    """Film grain, made once, larger than the picture; every frame takes it from another place."""
    if ("grain", h, w) not in _v:
        rng = np.random.default_rng(7)
        g = cv2.GaussianBlur(rng.standard_normal((h + 331, w + 577), np.float32), (0, 0), 0.62, borderType=cv2.BORDER_REFLECT) * 1.9
        c = cv2.GaussianBlur(rng.standard_normal((h + 331, w + 577, 3), np.float32), (0, 0), 0.7, borderType=cv2.BORDER_REFLECT) * 1.2
        _v[("grain", h, w)] = g, c
    return _v[("grain", h, w)]


def grade(im, k, warm=1.0):
    h, w = im.shape[:2]
    s = w / 1280
    im = np.ascontiguousarray(im)
    # light spills a little round bright things, more in red, as film does
    small = cv2.resize(cv2.LUT(im, _HOT), (w // 4, h // 4), interpolation=cv2.INTER_AREA)[..., ::-1]
    a = cv2.GaussianBlur(small, (0, 0), 3.0 * s)
    b = cv2.GaussianBlur(small, (0, 0), 16.0 * s)
    glow = cv2.resize(a * np.array([0.30, 0.16, 0.10], np.float32) + b * np.array([0.26, 0.21, 0.16], np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
    if (h, w) not in _v:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)) / 1.414
        _v[(h, w)] = (1 - 0.26 * np.clip(r - 0.35, 0, 1) ** 1.6).astype(np.float32)
    g, c = grain(h, w)
    oy, ox = np.random.default_rng(k).integers(0, [g.shape[0], g.shape[1]])
    out = np.empty_like(im)
    _grade(im, glow, _LIN, _OUT, _v[(h, w)], g, c, int(oy), int(ox), float(warm), out)
    return out


def main(src, out, fps=24, span=None):
    files = sorted(Path(src).glob("[0-9]*.png"))
    if span:
        a, b = map(int, span.split("-"))
        files = [f for f in files if a <= int(f.stem) <= b]
    h, w = cv2.imread(str(files[0])).shape[:2]
    one = lambda f: grade(cv2.imread(str(f)), int(f.stem))
    if not str(out).endswith(".mp4"):
        Path(out).mkdir(parents=True, exist_ok=True)
        for f in files:
            cv2.imwrite(str(Path(out) / f.name), one(f))
        return
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-g", "24", str(out)], stdin=subprocess.PIPE)
    with ThreadPoolExecutor(4) as pool:
        for i in range(0, len(files), 16):
            for im in pool.map(one, files[i : i + 16]):
                p.stdin.write(im.tobytes())
    p.stdin.close()
    p.wait()
    print(out, len(files), "frames", Path(out).stat().st_size // 1024, "KB")


def both(A, B):
    """How every spot moves from A to B, and from B to A."""
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    dis.setFinestScale(1)  # half size: four times quicker, and as close to really filmed frames as full size
    a, b = cv2.cvtColor(A, cv2.COLOR_BGR2GRAY), cv2.cvtColor(B, cv2.COLOR_BGR2GRAY)
    return dis.calc(a, b, None), dis.calc(b, a, None)


def between(A, B, t=0.5, flows=None):
    """A picture between two others (t: 0 the first, 1 the second), for slow shots filmed at every second or third frame. Each spot is carried its part of the way from both sides;
    where one side cannot see it (something passed in front), the other side decides. Checked against really filmed frames: scripts/film/README.md."""
    f, g = flows or both(A, B)
    h, w = A.shape[:2]
    m = np.empty((4, h, w, 2), np.float32)  # where to look in f, g, A and B
    _to(f, -t, m[0]), _to(g, t - 1, m[1])
    warp = lambda I, at, how=cv2.INTER_LINEAR: cv2.remap(I, at, None, how, borderMode=cv2.BORDER_REPLICATE)
    fm, gm = warp(f, m[0]), warp(g, m[1])
    doubt = np.empty((2, h, w), np.float32)
    _to(f, 1.0, m[2]), _to(g, 1.0, m[3])
    _gap(f, warp(g, m[2]), doubt[0]), _gap(g, warp(f, m[3]), doubt[1])
    _to(fm, -t, m[2]), _to(gm, t - 1, m[3])
    out = np.empty_like(A)
    _blend(warp(A, m[2], cv2.INTER_CUBIC), warp(B, m[3], cv2.INTER_CUBIC), warp(doubt[0], m[2]), warp(doubt[1], m[3]), t, out)
    return out


@nb.njit(nogil=True, fastmath=True, cache=True)
def _to(f, k, m):
    for y in range(f.shape[0]):
        for x in range(f.shape[1]):
            m[y, x, 0], m[y, x, 1] = x + f[y, x, 0] * k, y + f[y, x, 1] * k


@nb.njit(nogil=True, fastmath=True, cache=True)
def _gap(p, q, out):
    for y in range(p.shape[0]):
        for x in range(p.shape[1]):
            out[y, x] = np.sqrt((p[y, x, 0] + q[y, x, 0]) ** 2 + (p[y, x, 1] + q[y, x, 1]) ** 2)


@nb.njit(nogil=True, fastmath=True, cache=True)
def _blend(a, b, da, db, t, out):
    for y in range(a.shape[0]):
        for x in range(a.shape[1]):
            ka, kb = np.exp(-da[y, x]) * (1 - t), np.exp(-db[y, x]) * t
            k = ka / (ka + kb + 1e-6)
            for c in range(3):
                out[y, x, c] = np.uint8(a[y, x, c] * k + b[y, x, c] * (1 - k))


@nb.njit(nogil=True, fastmath=True, cache=True)
def _off(q, me, d):
    for y in range(q.shape[0]):
        for x in range(q.shape[1]):
            m = 0
            for c in range(3):
                m = max(m, abs(np.int32(q[y, x, c]) - np.int32(me[y, x, c])))
            d[y, x] = m


@nb.njit(nogil=True, fastmath=True, cache=True)
def _soften(me, q0, d0, q1, d1, out):
    for y in range(me.shape[0]):
        for x in range(me.shape[1]):
            a, b = min(max(1.25 - d0[y, x] / 11.0, 0.0), 1.0), min(max(1.25 - d1[y, x] / 11.0, 0.0), 1.0)
            for c in range(3):
                out[y, x, c] = np.uint8((me[y, x, c] + q0[y, x, c] * a + q1[y, x, c] * b) / (1 + a + b))


def every(files):
    """All frames of a shot in order: a file, or the two files a missing one lies between."""
    have = {int(f.stem): f for f in files}
    last = max(have)
    near = lambda i, way: next(j for j in range(i, last + 1 if way > 0 else -1, way) if j in have)
    out = []
    for i in range(last + 1):
        if i in have:
            out.append(have[i])
        else:
            a, b = near(i, -1), near(i, 1)
            out.append((have[a], have[b], (i - a) / (b - a)))
    return out


_pairs, _lock = {}, threading.Lock()


def load(f):
    """A filmed frame, or one worked out between two. Several frames between the same two share the slow part."""
    if not isinstance(f, tuple):
        return cv2.imread(str(f))
    a, b, t = f
    with _lock:
        p = _pairs.get(a)
        mine = p is None
        if mine:
            p = _pairs[a] = Future()
            for old in list(_pairs)[:-8]:
                del _pairs[old]
    if mine:
        try:
            A, B = cv2.imread(str(a)), cv2.imread(str(b)); p.set_result((A, B, both(A, B)))
        except Exception as e:
            p.set_exception(e)
    A, B, flows = p.result()
    return between(A, B, t, flows)


def steady(files, then=lambda im, i: im, hands=4):
    """Every frame, softened with what its neighbours show of the same spot. Where they disagree (a real change), the frame itself wins."""
    def flow(a, b):
        s = 0.5
        f = cv2.calcOpticalFlowFarneback(cv2.resize(a, None, fx=s, fy=s, interpolation=3), cv2.resize(b, None, fx=s, fy=s, interpolation=3), None, 0.5, 4, 17, 2, 7, 1.5, 0)
        return cv2.resize(f, (a.shape[1], a.shape[0])) / s

    def one(i):
        me = read(i)
        h, w = me.shape[:2]
        g, at, seen = cv2.cvtColor(me, 6), np.empty((h, w, 2), np.float32), []
        for j in (i - 1, i + 1):
            q, d = read(j), np.empty((h, w), np.float32)
            if q is None:
                q, d = me, np.full((h, w), 99, np.float32)  # no neighbour: it counts for nothing
            else:
                _to(flow(g, cv2.cvtColor(q, 6)).astype(np.float32), 1.0, at)
                q = cv2.remap(q, at, None, 1, borderMode=2)
                _off(q, me, d)
                d = cv2.GaussianBlur(d, (0, 0), 1.2)
            seen += [q, d]
        out = np.empty_like(me)
        _soften(me, *seen, out)
        return then(out, i)

    keep = {}

    def read(j):
        return keep[j] if 0 <= j < len(files) else None
    with ThreadPoolExecutor(hands) as pool:
        for i in range(0, len(files), 12):
            new = [j for j in range(i - 1, i + 13) if 0 <= j < len(files) and j not in keep]
            keep.update(zip(new, pool.map(load, [files[j] for j in new])))
            yield from pool.map(one, range(i, min(i + 12, len(files))))
            for j in [j for j in keep if j < i + 10]:
                del keep[j]


MARK = {"offer_strike": [256.15, 67.0, -250.9], "two_steves_last_fight": [267.2, 67.0, -269.6]}  # where a phone should look, when that is not simply the nearest face
EVEN = {"two_steves_away"}  # everybody counts the same, near or far


def subject(shot):
    """Where the people stand across the picture through the shot, 0 left to 1 right, so a narrow phone screen can follow them."""
    d = Path(__file__).resolve().parent / "raw" / shot
    m = json.loads((d / "take.json").read_text())
    a = np.fromfile(d / "take.f32", np.float32).reshape(m["frames"], -1).astype(float)
    M = a[:, :16].reshape(-1, 4, 4).transpose(0, 2, 1)
    P, at = [], m["camera"]
    for w in m["who"]:
        nb = len(w["bones"])
        k = w["bones"].index("head")
        P.append((a[:, at], a[:, at + 1 + k * 16 + 12 : at + 1 + k * 16 + 15]))
        at += 1 + nb * 16 + (16 if w["prop"] else 0)
    out = []
    for f in np.linspace(0, m["frames"] - 1 - 0.5 * m["fps"], 13).astype(int):
        T = np.tan(np.radians(a[f, 16]) / 2) * m["aspect"]
        x, g = [0.5], [0.05]
        mark = m.get("mark") or MARK.get(shot)
        if mark:  # a set of its own says where to look
            v = np.linalg.inv(M[f]) @ np.append(mark, 1)
            x, g = [float(np.clip(v[0] / -v[2] / T / 2 + 0.5, 0, 1))], [1.0]
        for show, H in P:
            v = np.linalg.inv(M[f]) @ np.append(H[f], 1)
            if show[f] < 0.4 or v[2] > -0.4:
                continue
            q = v[0] / -v[2] / T
            if abs(q) < 0.95:
                x.append(q / 2 + 0.5), g.append(0.02 if mark else 1.0 if shot in EVEN else 1 / v[2] ** 2)
        out.append(float(np.average(x, weights=g)))
    s = np.convolve(np.pad(out, 2, mode="edge"), [0.1, 0.2, 0.4, 0.2, 0.1], "valid")
    return [round(float(v), 3) for v in s], m


def clip(shot, story):
    """The finished clip for the app, twice: AV1 for most phones and computers, H.264 for the rest."""
    root = Path(__file__).resolve().parent.parent.parent
    out = root / "public/assets/film" / story
    out.mkdir(parents=True, exist_ok=True)
    aim, m = subject(shot)
    src = Path(__file__).resolve().parent / "raw" / shot / "frames"
    files = every(sorted(src.glob("[0-9]*.png")))
    h, w = cv2.imread(str(files[0])).shape[:2]
    keep = ["-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart"]
    tmp = [out / f"_{shot}.av1.mp4", out / f"_{shot}.h264.mp4"]
    # first one file without loss, then the two small ones in turn: Blender films the next shot meanwhile and needs the memory
    full = src.parent / "full.mkv"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(m["fps"]), "-i", "-", "-an",
                          "-c:v", "libx264", "-threads", "2", "-preset", "ultrafast", "-qp", "0", "-pix_fmt", "yuv420p", *keep[2:-2], str(full)], stdin=subprocess.PIPE)
    from make_room import room
    hands = 5 if room() > 2.6 else 3
    cv2.setNumThreads(1)
    for im in steady(files, grade, hands):
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    code = lambda how, to: ["ffmpeg", "-y", "-loglevel", "error", "-i", str(full), "-an", *how, *keep, str(to)]
    two = [code(["-c:v", "libsvtav1", "-preset", "6", "-crf", "33", "-g", "240", "-svtav1-params", f"tune=0:film-grain=6:lp={4 if hands > 3 else 2}"], tmp[0]), code(["-c:v", "libx264", "-threads", "4", "-preset", "slow", "-crf", "24", "-g", "240"], tmp[1])]
    bad = any([q.wait() for q in [subprocess.Popen(c) for c in two]]) if hands > 3 else any([subprocess.run(c).returncode for c in two])
    if bad:
        raise SystemExit("ffmpeg failed")
    full.unlink()
    for t in tmp:
        t.replace(out / t.name[1:])
    # one shot at a time writes the list; two may finish together
    lock = out / "clips.lock"
    while True:
        try:
            lock.touch(exist_ok=False)
            break
        except FileExistsError:
            time.sleep(0.2)
    try:
        j = out / "clips.json"
        l = json.loads(j.read_text()) if j.exists() else {}
        l[m["name"]] = {"secs": round(len(files) / m["fps"], 3), "aim": aim}
        j.write_text(json.dumps(dict(sorted(l.items())), indent=1))
    finally:
        lock.unlink()
    print(shot, len(files), "frames", *((out / t.name[1:]).stat().st_size // 1024 for t in tmp), "KB")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "clip":
        clip(a[1], a[2] if len(a) > 2 else "greenland")
        raise SystemExit
    main(a[0], a[1], int(a[2]) if len(a) > 2 else 24, a[3] if len(a) > 3 else None)
