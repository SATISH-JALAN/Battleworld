"""Plans the shots of Dystopia: where the camera goes. Writes scripts/film/raw/<shot>/take.json, take.f32 and set.json.

python scripts/film/dystopia_plan.py [shot ...]      then: python scripts/film/make.py preview story=dystopia
"""
import json
import sys
from pathlib import Path

import numpy as np

import dystopia_land as L
from shield_plan import RAW, look_at

FPS = 24
S = json.loads((Path(__file__).resolve().parent.parent.parent / "stories/dystopia.json").read_text(encoding="utf8"))
SECS = {f"{c['moment']}_{x['id']}": sum(len(l["say"].split()) / 2.7 + 1.75 for l in x["lines"]) for c in S["chapters"] for x in c["shots"]}
g = lambda x, z: float(L.base(np.array([x]), np.array([z]))[0])

# at, look: from and to. y counts from the ground under that point unless `air`.
SHOTS = {
    "ruin_city": dict(at=[(-34, 66, 262), (-14, 54, 226)], look=[(14, 22, 20), (12, 24, 0)], fov=[44, 42], air=True, look_=dict(haze=2.6, ash=0.8, roof=0.10, veil=0.55, fog=110, water=0)),
    "ruin_street": dict(at=[(3.5, 0.75, 96), (2.6, 1.7, 90)], look=[(-1, 6.0, 40), (-2, 10, 36)], fov=[56, 58], air=False, look_=dict(haze=5.5, ash=0.8, roof=0.10, veil=0.75, water=0)),
    "ruler_hall": dict(at=[(-2.6, 10.6, 5.5), (-2.2, 10.75, 2.2)], look=[(0.4, 12.0, -14), (0.6, 11.4, -12)], fov=[44, 40], air=True, look_=dict(haze=5, ash=0.8, roof=0.10, whole=0.30, people=0.30, water=0)),
    "rebels_fighters": dict(at=[(0.9, 1.15, 105.6), (0.5, 1.35, 104.9)], look=[(0.6, 1.9, 98), (0.4, 2.5, 96)], fov=[46, 44], air=False, look_=dict(haze=7, ash=0.8, roof=0.10, veil=0.8, water=0)),
    "rebels_stranger": dict(at=[(0.42, 1.45, 89.6), (0.36, 1.35, 88.9)], look=[(0.25, 1.62, 79), (0.2, 1.55, 81)], fov=[33, 31], air=False, look_=dict(haze=9, ash=0.8, roof=0.10, veil=0.85, water=0)),
    "rebels_mask": dict(at=[(0.1, 1.95, 86.9), (-0.25, 2.12, 86.15)], look=[(0.12, 2.10, 84.1), (0.05, 2.22, 84.1)], fov=[32, 26], air=False, look_=dict(haze=7, ash=0.8, roof=0.10, veil=0.8, water=0, key=[dict(cam=[-1.6, 0.5], colour="#ffdcb4", power=26, size=1.2)])),
    "armour_desert": dict(at=[(5.5, 1.3, 675.5), (6.5, 1.7, 679)], look=[(-1, 1.9, 668), (-1.0, 2.2, 671)], fov=[42, 42], air=False, look_=dict(haze=3.0, ash=0.4, roof=0.10, veil=0.4, water=0)),
    "ending_dream": dict(at=[(1.3, 61.9, 156.5), (0.5, 62.1, 172.5)], look=[(0, 62.2, 130), (0, 62.6, 140)], fov=[46, 40], air=True, gel=[1.20, 1.0, 0.76], look_=dict(haze=3.4, ash=0.2, roof=0.12, veil=0.5, fog=70, glow=1.5, exposure=-1.6, water=0)),
}
MARK = {"ruler_hall": [0.9, 11, -13], "rebels_stranger": [0.0, 7.5, 80], "ending_dream": [0.2, 62, 145.5], "armour_desert": [0, 8, 670]}


def plan(name):
    s, secs = SHOTS[name], SECS[name]
    n = int(np.ceil((secs + 1.2) * FPS))
    out = []
    foot = g(*(np.array(s["at"], float).mean(0)[[0, 2]]))
    for f in range(n):
        t = f / FPS
        k = min(1.3, t / secs)
        mix = lambda ab: np.array(ab[0], float) * (1 - k) + np.array(ab[1], float) * k
        eye, to = mix(s["at"]), mix(s["look"])
        if not s["air"]:
            eye[1] += foot; to[1] += foot
        eye = eye + np.array([np.sin(t * 0.9), np.sin(t * 1.3 + 1), np.sin(t * 0.7 + 2)]) * (0.012 if not s["air"] else 0.05)
        out.append(np.concatenate([look_at(eye, to).T.ravel(), [s["fov"][0] * (1 - k) + s["fov"][1] * k, np.linalg.norm(to - eye)], to]))
    d = RAW / name
    d.mkdir(parents=True, exist_ok=True)
    meta = dict(name=name.replace("_", "/", 1), secs=secs, fps=FPS, frames=n, aspect=16 / 9, camera=21, who=[], light=1, mood={}, gel=s.get("gel", [1.0, 1.0, 0.97]), ink=0, world="dystopia", look=s["look_"], mark=MARK.get(name))
    (d / "take.json").write_text(json.dumps(meta)); np.array(out, np.float32).tofile(d / "take.f32"); (d / "set.json").write_text("[]")
    (d / "opening.json").unlink(missing_ok=True)
    print(name, f"{secs:.1f} s", n, "frames")


if __name__ == "__main__":
    for q in sys.argv[1:] or SHOTS:
        plan(q)
