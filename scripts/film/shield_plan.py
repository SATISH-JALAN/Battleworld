"""Plans the shots of the Shield: where the camera goes, and who is recorded in front of it. Writes scripts/film/raw/<shot>/take.json, take.f32 and set.json.

python scripts/film/shield_plan.py [shot ...]      then: python scripts/film/make.py preview story=the_shield
People move with the bones of takes that already exist (scripts/film/takes.mjs), put in a new place.
"""
import json
import sys
from pathlib import Path

import numpy as np

import shield_land as L

HERE = Path(__file__).resolve().parent
RAW, FPS = HERE / "raw", 24
S = json.loads((HERE.parent.parent / "stories/the_shield.json").read_text(encoding="utf8"))
SECS = {f"{c['moment']}_{x['id']}": max(x.get("least", 0), sum(len(l["say"].split()) / 2.7 + 1.75 for l in x["lines"])) for c in S["chapters"] for x in c["shots"]}
g = lambda x, z: float(L.base(np.array([x]), np.array([z]))[0])
wall = lambda x: float(L.line(x))

# at, look: from and to. y counts from the ground under that point unless `air`.
SHOTS = {
    "wall_length": dict(at=[(-300, 104, 118), (-236, 92, 104)], look=[(420, 16, 14), (470, 22, 16)], fov=[46, 44], air=True, look_=dict(ash=0.55, roof=0.12, water=0)),
    "wall_south": dict(at=[(34, 1.7, -64), (22, 1.9, -58)], look=[(-14, 38, -6), (-22, 50, -4)], fov=[62, 62], air=False, look_=dict(ash=0.45, roof=0.12, water=0)),
    "behind_dead": dict(at=[(-9, 1.35, 121.5), (-10, 3.4, 129)], look=[(-15, 1.5, 104), (-15, 4.2, 100)], fov=[38, 44], air=False, look_=dict(haze=15, ash=0.85, roof=0.05, fog=46, whole=0.36, water=0)),
    "behind_machines": dict(at=[(60, 1.55, 236), (51, 1.75, 233)], look=[(40, 1.7, 224), (32, 1.8, 222)], fov=[34, 34], air=False, look_=dict(haze=16, ash=0.85, roof=0.05, fog=60, veil=1.15, whole=0.40, water=0)),
    "behind_wave": dict(at=[(-4, 91.4, -5.2), (-2.6, 91.7, -2.6)], look=[(-60, 80, 160), (-52, 86, 160)], fov=[58, 55], air=True, look_=dict(haze=2.2, ash=0.7, roof=0.10, veil=0.75, water=0)),
    "people_top": dict(at=[(-15.5, 91.3, -2.6), (-11.5, 91.2, -2.0)], look=[(0, 90.6, 8.6), (2, 90.7, 8.6)], fov=[42, 38], air=True, look_=dict(haze=1.6, ash=0.6, roof=0.10, water=0)),
    "ending_thanos": dict(at=[(13, 1.2, 62.5), (11.5, 1.35, 59)], look=[(6, 5.0, 40), (3, 13.0, 30)], fov=[54, 56], air=False, look_=dict(haze=1.4, ash=0.6, roof=0.10, water=0)),
    "ending_face": dict(at=[(34, 34, 86), (20, 52, 66)], look=[(-3, 52, 16), (-3, 62, 18)], fov=[46, 38], air=True, look_=dict(haze=1.4, ash=0.6, roof=0.10, water=0)),
    "ending_rise": dict(at=[(74, 3, 168), (80, 5, 178)], look=[(2, 44, 16), (0, 50, 22)], fov=[48, 48], air=False, look_=dict(haze=1.8, ash=0.7, roof=0.10, veil=0.5, water=0)),
    "ending_fall": dict(at=[(-190, 60, 190), (-196, 66, 200)], look=[(40, 34, 0), (60, 26, 0)], fov=[46, 46], air=False, look_=dict(haze=1.8, ash=0.7, roof=0.10, veil=0.5, water=0)),
    # from far away: the whole line goes down, the dust drifts off, and there is no wall any more
    "ending_far": dict(at=[(-330, 92, 760), (-326, 100, 782)], look=[(70, 50, 0), (78, 46, 0)], fov=[36, 38], air=True, look_=dict(haze=1.1, ash=0.7, roof=0.10, veil=0.5, water=0)),
}
STEP = {"ending_rise": 2, "ending_fall": 2, "ending_far": 2, "ending_face": 3}


# what a narrow phone screen should keep in the middle, when that is not the middle of the picture
MARK = {"people_top": [-3.4, 90, 7], "ending_thanos": [8.8, 14.5, 49], "ending_face": [-3, 60, 14], "ending_rise": [4, 46, 14], "ending_far": [10, 40, 300], "behind_machines": [42, 15, 224]}


def look_at(eye, to):
    z = eye - to; z /= np.linalg.norm(z)
    x = np.cross([0, 1, 0], z); x /= np.linalg.norm(x)
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, eye
    return M


def bones(take, who):
    """Every bone of one person in an old take: frames, bones, 4x4."""
    m = json.loads((RAW / take / "take.json").read_text())
    d = np.fromfile(RAW / take / "take.f32", np.float32).reshape(m["frames"], -1).astype(float)
    at = m["camera"]
    for i, w in enumerate(m["who"]):
        nb = len(w["bones"])
        if i == who:
            return w, d[:, at + 1 : at + 1 + nb * 16].reshape(-1, nb, 4, 4).transpose(0, 1, 3, 2)
        at += 1 + nb * 16 + (16 if w["prop"] else 0)


def plan(name):
    s, secs = SHOTS[name], SECS[name]
    n = int(np.ceil((secs + 1.2) * FPS))
    out = []
    for f in range(n):
        k = min(1.3, f / FPS / secs)
        k = k + 0.0  # the camera never stops while the picture lasts
        mix = lambda ab: np.array(ab[0], float) * (1 - k) + np.array(ab[1], float) * k
        eye, to = mix(s["at"]), mix(s["look"])
        if not s["air"]:
            eye[1] += g(*(np.array(s["at"], float).mean(0)[[0, 2]])); to[1] += g(to[0], to[2])
        t = f / FPS  # a hand holds the camera, or a crane does
        eye = eye + np.array([np.sin(t * 0.9), np.sin(t * 1.3 + 1), np.sin(t * 0.7 + 2)]) * (0.012 if not s["air"] else 0.03)
        fov = s["fov"][0] * (1 - k) + s["fov"][1] * k
        out.append(np.concatenate([look_at(eye, to).T.ravel(), [fov, np.linalg.norm(to - eye)], to]))
    d = RAW / name
    d.mkdir(parents=True, exist_ok=True)
    meta = dict(name=name.replace("_", "/", 1), secs=secs, fps=FPS, frames=n, aspect=16 / 9, camera=21, who=[], light=1, mood={}, gel=[0.90, 0.97, 1.10], ink=0, world="shield", look=s["look_"], mark=MARK.get(name))
    if name in STEP:
        meta["step"] = STEP[name]
    (d / "take.json").write_text(json.dumps(meta)); np.array(out, np.float32).tofile(d / "take.f32"); (d / "set.json").write_text("[]")
    for old in ("opening.json",):
        (d / old).unlink(missing_ok=True)
    print(name, f"{secs:.1f} s", n, "frames")


if __name__ == "__main__":
    for q in sys.argv[1:] or SHOTS:
        plan(q)
