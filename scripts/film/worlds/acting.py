"""Acting for the people of the main story: a pose is a few places (hands, feet, hips) and turns (back, head); arms and legs follow by themselves.

All lengths are shares of the person's own height, so a pose fits a child and a giant. x is the person's left, y up, z forward.
Hands are measured from the middle between the shoulders and move with the chest. Feet are measured on the floor under the person.
"""
import math

import numpy as np

PARENT = {"hips": None, "spine": "hips", "chest": "spine", "neck": "chest", "head": "neck", "jaw": "head", "eyeL": "head", "eyeR": "head", "lidL": "head", "lidR": "head"}
for s in "LR":
    PARENT |= {f"arm{s}": "chest", f"fore{s}": f"arm{s}", f"hand{s}": f"fore{s}", f"knuck{s}": f"hand{s}", f"tips{s}": f"knuck{s}", f"side{s}": f"hand{s}", f"thumb{s}": f"hand{s}", f"nail{s}": f"thumb{s}", f"thigh{s}": "hips", f"shin{s}": f"thigh{s}", f"foot{s}": f"shin{s}"}
BONES = list(PARENT)

#: what a pose may say, and what holds when it says nothing. L and R: hands; Lf and Rf: feet; el: where the elbow points; w: wrist (bend, sideways, roll); c: fingers, -1 flat to 1 fist
REST = dict(hip=(0, 0, 0), turn=0, lean=0, side=0, twist=0, head=(0, 0, 0), L=(0.135, -0.285, 0.055), R=(-0.135, -0.285, 0.055), Lel=(1, -0.1, -0.75), Rel=(-1, -0.1, -0.75), Lw=(0, 0, 0), Rw=(0, 0, 0), Lc=0.0, Rc=0.0,
            Lf=(0.075, 0, 0.0), Rf=(-0.075, 0, 0.0), Lft=(8, 0), Rft=(-8, 0), Lk=(0.12, 0, 1), Rk=(-0.12, 0, 1), jaw=0.0, lids=0.0, brow=0.0, down=0.0)

#: the poses the story needs. Angles in degrees: lean forward, side to the left, twist and turn to the left, head (down, left, tilt)
POSES = {
    "stand": dict(),
    "weight": dict(hip=(0.018, -0.006, 0), side=-2, Rf=(-0.095, 0, 0.03), Rft=(-22, 0), L=(0.140, -0.280, 0.045), R=(-0.150, -0.270, 0.075), Rc=0.25),
    "proud": dict(lean=-4, head=(-4, 0, 0), L=(0.175, -0.265, 0.020), R=(-0.175, -0.265, 0.020), Lel=(1, -0.1, -0.7), Rel=(-1, -0.1, -0.7), Lc=0.5, Rc=0.5, Lf=(0.10, 0, 0), Rf=(-0.10, 0, 0)),
    "king": dict(lean=-3, head=(2, 0, 0), L=(0.150, -0.250, 0.10), R=(-0.150, -0.250, 0.10), Lel=(1, -0.2, -0.6), Rel=(-1, -0.2, -0.6), Lc=0.35, Rc=0.35, Lf=(0.095, 0, 0.02), Rf=(-0.095, 0, -0.02)),
    "crossed": dict(L=(-0.075, -0.115, 0.150), R=(0.075, -0.100, 0.165), Lel=(0.8, -0.8, 0.2), Rel=(-0.8, -0.8, 0.2), Lw=(10, 0, 60), Rw=(10, 0, -60), Lc=0.3, Rc=0.3, lean=-2),
    "behind": dict(L=(0.035, -0.255, -0.115), R=(-0.035, -0.255, -0.115), Lel=(1, 0, -0.2), Rel=(-1, 0, -0.2), lean=1),
    "clasped": dict(L=(0.030, -0.235, 0.155), R=(-0.030, -0.235, 0.155), Lel=(1, -0.5, -0.2), Rel=(-1, -0.5, -0.2), Lw=(0, 0, 40), Rw=(0, 0, -40), Lc=0.4, Rc=0.4, head=(8, 0, 0)),
    "talk": dict(R=(-0.110, -0.130, 0.230), Rel=(-0.6, -1, -0.2), Rw=(-10, 0, -70), Rc=-0.35, L=(0.145, -0.270, 0.080), head=(0, 0, 3)),
    "talk2": dict(R=(-0.150, -0.105, 0.240), Rel=(-0.6, -1, -0.2), Rw=(-20, 0, -85), Rc=-0.5, L=(0.125, -0.165, 0.205), Lel=(0.6, -1, -0.2), Lw=(-10, 0, 70), Lc=-0.35, lean=3),
    "point": dict(R=(-0.090, -0.020, 0.420), Rel=(-0.5, -1, 0), Rc=0.75, twist=10, L=(0.140, -0.275, 0.040), Lc=0.3),
    "pointL": dict(L=(0.090, -0.010, 0.420), Lel=(0.5, -1, 0), Lc=0.75, twist=-10),
    "finger": dict(R=(-0.120, 0.045, 0.270), Rel=(-0.6, -1, -0.1), Rw=(-25, 0, -20), Rc=0.55, L=(0.155, -0.250, 0.09), Lc=0.4, lean=-2),
    "raise": dict(R=(-0.150, 0.330, 0.110), Rel=(-1, 0.2, 0.3), Rc=0.9, L=(0.170, -0.240, 0.05), Lc=0.7, lean=-5, head=(-14, 0, 0)),
    "halt": dict(R=(-0.110, 0.020, 0.380), Rel=(-0.5, -1, 0), Rw=(-62, 0, 0), Rc=-0.6, L=(0.150, -0.250, 0.08), Lc=0.3, lean=2),
    "blast": dict(R=(-0.100, 0.000, 0.410), Rel=(-0.6, -0.8, 0), Rw=(-55, 0, 0), Rc=-0.7, L=(0.110, -0.010, 0.400), Lel=(0.6, -0.8, 0), Lw=(-55, 0, 0), Lc=-0.7, lean=8, hip=(0, -0.03, 0), Lf=(0.09, 0, 0.13), Rf=(-0.10, 0, -0.13), Rft=(-25, 0)),
    "reach_far": dict(R=(-0.040, 0.105, 0.425), Rel=(-0.4, -1, 0), Rw=(6, 0, -10), Rc=-0.7, L=(0.180, -0.180, 0.05), Lel=(1, -0.2, -0.6), Lc=-0.2, lean=11, hip=(0, -0.03, 0.04), Lf=(0.08, 0, -0.10), Lft=(20, 0), Rf=(-0.08, 0, 0.17), head=(-4, 0, 0)),
    "reach": dict(R=(-0.060, 0.030, 0.430), Rel=(-0.4, -1, 0), Rw=(-8, 0, -30), Rc=-0.6, L=(0.180, -0.180, 0.05), Lel=(1, -0.2, -0.6), Lc=-0.2, lean=14, hip=(0, -0.03, 0.04), Lf=(0.08, 0, -0.10), Lft=(20, 0), Rf=(-0.08, 0, 0.17), head=(-8, 0, 0)),
    "comfort": dict(R=(-0.105, -0.055, 0.260), Rel=(-0.8, -0.8, 0), Rw=(5, 0, -30), Rc=-0.1, head=(9, 0, 4), lean=3),
    "heart": dict(R=(0.010, -0.090, 0.140), Rel=(-1, -0.8, 0), Rw=(20, 0, -50), Rc=-0.1, head=(8, 0, 0)),
    "face": dict(R=(-0.020, 0.115, 0.165), Rel=(-0.7, -1, 0.1), Rw=(15, 0, -60), Rc=0.1, L=(0.020, 0.110, 0.165), Lel=(0.7, -1, 0.1), Lw=(15, 0, 60), Lc=0.1, head=(16, 0, 0), lean=6),
    "think": dict(R=(-0.025, 0.065, 0.165), Rel=(-0.4, -1, 0.1), Rw=(15, 0, -60), Rc=0.6, L=(-0.055, -0.150, 0.145), Lel=(0.8, -1, 0.1), Lw=(0, 0, 60), Lc=0.4, head=(9, -6, 0)),
    "hold": dict(L=(0.060, -0.140, 0.215), R=(-0.060, -0.140, 0.215), Lel=(0.8, -1, -0.1), Rel=(-0.8, -1, -0.1), Lw=(-5, 0, 60), Rw=(-5, 0, -60), Lc=0.1, Rc=0.1, head=(22, 0, 0), lean=3),
    "kneel": dict(hip=(0, -0.250, -0.020), lean=10, head=(26, 0, 0), Lf=(0.075, 0, 0.170), Lft=(5, 0), Rf=(-0.075, 0.018, -0.250), Rft=(-3, 58), L=(0.075, -0.225, 0.215), Lel=(1, -0.5, -0.4), Lw=(20, 0, 20), Lc=0.3, R=(-0.150, -0.295, 0.110), Rc=0.7),
    "kneel2": dict(hip=(0, -0.258, -0.055), lean=20, head=(32, 0, 0), Rf=(-0.075, 0, 0.150), Rft=(-5, 0), Lf=(0.075, 0.018, -0.275), Lft=(3, 58), R=(-0.060, -0.215, 0.220), Rel=(-1, -0.5, -0.4), Rw=(20, 0, -20), Rc=0.6, L=(0.110, -0.310, 0.205), Lc=0.4),
    "knees": dict(hip=(0, -0.300, -0.130), lean=26, head=(30, 0, 0), Lf=(0.075, 0.018, -0.250), Lft=(3, 62), Rf=(-0.075, 0.018, -0.250), Rft=(-3, 62), L=(0.120, -0.245, 0.215), R=(-0.120, -0.245, 0.215), Lel=(1, -0.2, -0.5), Rel=(-1, -0.2, -0.5), Lc=0.1, Rc=0.1),
    "crouch": dict(hip=(0, -0.200, -0.070), lean=34, head=(-12, 0, 0), Lf=(0.10, 0, 0.12), Rf=(-0.10, 0.03, -0.11), Rft=(-12, 34), L=(0.120, -0.200, 0.230), R=(-0.120, -0.230, 0.200), Lc=0.4, Rc=0.4),
    "perch": dict(hip=(0, -0.335, -0.075), lean=44, head=(-18, 0, 0), Lf=(0.135, 0, 0.055), Rf=(-0.135, 0, 0.055), Lft=(32, 0), Rft=(-32, 0), Lk=(0.8, 0.1, 1), Rk=(-0.8, 0.1, 1), L=(0.045, -0.330, 0.245), R=(-0.045, -0.330, 0.245), Lel=(1, 0, 0), Rel=(-1, 0, 0), Lc=0.2, Rc=0.2),
    "sit": dict(hip=(0, -0.262, 0), lean=-4, head=(4, 0, 0), Lf=(0.085, 0, 0.245), Rf=(-0.085, 0, 0.215), L=(0.150, -0.215, 0.205), R=(-0.150, -0.215, 0.205), Lel=(1, -0.4, -0.5), Rel=(-1, -0.4, -0.5), Lw=(8, 0, 25), Rw=(8, 0, -25), Lc=0.35, Rc=0.35),
    "throne": dict(hip=(0, -0.262, 0), lean=-7, head=(7, 0, 0), Lf=(0.105, 0, 0.250), Rf=(-0.105, 0, 0.205), Lk=(0.35, 0, 1), Rk=(-0.35, 0, 1), L=(0.190, -0.165, 0.175), R=(-0.190, -0.165, 0.175), Lel=(1, -0.7, -0.6), Rel=(-1, -0.7, -0.6), Lw=(10, 0, 20), Rw=(10, 0, -20), Lc=0.45, Rc=0.45),
    "brood": dict(hip=(0, -0.262, 0), lean=20, side=6, head=(6, 0, -6), Lf=(0.105, 0, 0.250), Rf=(-0.105, 0, 0.190), R=(-0.070, 0.045, 0.150), Rel=(-0.5, -1, 0.3), Rw=(20, 0, -40), Rc=0.8, L=(0.170, -0.225, 0.190), Lel=(1, -0.5, -0.5), Lc=0.4),
    "sitfire": dict(hip=(0, -0.335, 0), lean=22, head=(-2, 0, 0), Lf=(0.105, 0, 0.190), Rf=(-0.105, 0, 0.165), Lk=(0.3, 0.6, 1), Rk=(-0.3, 0.6, 1), L=(0.055, -0.165, 0.230), R=(-0.055, -0.175, 0.225), Lel=(1, -0.8, 0), Rel=(-1, -0.8, 0), Lc=0.5, Rc=0.5),
    "ready": dict(hip=(0, -0.050, 0), lean=9, L=(0.105, -0.080, 0.215), R=(-0.120, -0.110, 0.165), Lel=(0.6, -1, -0.3), Rel=(-0.7, -1, -0.4), Lc=0.95, Rc=0.95, Lf=(0.085, 0, 0.115), Rf=(-0.105, 0, -0.125), Rft=(-35, 4), turn=-14, twist=-8, head=(2, 14, 0)),
    "punch": dict(hip=(0, -0.055, 0.045), lean=16, twist=34, R=(-0.035, -0.015, 0.415), Rel=(-0.8, -0.6, -0.2), L=(0.120, -0.095, 0.120), Lel=(0.8, -1, -0.5), Lc=1, Rc=1, Lf=(0.090, 0, 0.170), Rf=(-0.105, 0.02, -0.170), Rft=(-30, 22), head=(4, -8, 0)),
    "windup": dict(hip=(0, -0.055, -0.030), lean=4, twist=-38, R=(-0.170, -0.015, -0.020), Rel=(-1, -0.2, -0.8), L=(0.060, -0.040, 0.290), Lel=(0.8, -1, 0), Lc=1, Rc=1, Lf=(0.090, 0, 0.130), Rf=(-0.105, 0, -0.150), Rft=(-35, 0), head=(4, 24, 0)),
    "swing_up": dict(hip=(0, -0.030, 0), lean=-10, twist=-24, R=(-0.110, 0.300, -0.060), Rel=(-1, 0.4, 0.4), L=(0.020, 0.290, 0.030), Lel=(1, 0.3, 0.5), Lc=1, Rc=1, Lf=(0.095, 0, 0.120), Rf=(-0.105, 0, -0.130), Rft=(-30, 0), head=(-4, 10, 0)),
    "swing_down": dict(hip=(0, -0.090, 0.040), lean=36, twist=14, R=(-0.030, -0.200, 0.330), Rel=(-1, -0.2, 0), L=(0.045, -0.175, 0.330), Lel=(1, -0.2, 0), Lc=1, Rc=1, Lf=(0.095, 0, 0.190), Rf=(-0.105, 0.02, -0.150), Rft=(-25, 20), head=(-6, 0, 0)),
    "guard": dict(hip=(0, -0.040, 0), lean=6, R=(-0.090, -0.060, 0.260), Rel=(-0.8, -1, -0.2), L=(0.075, -0.105, 0.240), Lel=(0.8, -1, -0.2), Lc=0.9, Rc=0.9, Lf=(0.090, 0, 0.100), Rf=(-0.100, 0, -0.110), Rft=(-30, 0)),
    "flinch": dict(hip=(0, -0.060, -0.050), lean=-8, side=-8, twist=-14, head=(12, -28, -8), L=(0.040, 0.080, 0.235), Lel=(1, -0.6, 0.1), Lw=(-30, 0, 0), Lc=-0.4, R=(-0.100, 0.030, 0.200), Rel=(-1, -0.8, 0), Rw=(-20, 0, 0), Rc=-0.2, Lf=(0.09, 0, 0.09), Rf=(-0.105, 0, -0.140)),
    "held": dict(hip=(0, -0.120, 0.010), lean=34, head=(34, 6, 6), side=5, L=(0.150, -0.260, 0.130), R=(-0.140, -0.275, 0.120), Lc=0.2, Rc=0.2, Lf=(0.075, 0, 0.055), Rf=(-0.075, 0.01, -0.075), Rft=(-8, 14)),
    "carry": dict(hip=(0, -0.030, 0), lean=10, L=(0.170, -0.120, 0.215), Lel=(1, -0.8, 0), Lw=(0, 0, 40), Lc=0.4, R=(-0.150, -0.110, 0.220), Rel=(-1, -0.8, 0), Rw=(0, 0, -40), Rc=0.4, head=(14, 14, 4)),
    "fly": dict(lean=4, head=(-6, 0, 0), L=(0.180, -0.240, 0.030), R=(-0.180, -0.230, 0.040), Lc=0.6, Rc=0.6, Lf=(0.050, -0.020, -0.045), Lft=(5, 38), Rf=(-0.055, 0.060, -0.075), Rft=(-5, 48)),
    "dive": dict(lean=-6, head=(-44, 0, 0), R=(-0.090, 0.400, 0.120), Rel=(-1, 0, 0.3), Rc=1, L=(0.120, -0.285, -0.010), Lc=0.9, Lf=(0.035, -0.040, -0.010), Lft=(0, 60), Rf=(-0.040, 0.020, -0.040), Rft=(0, 62)),
    "swingline": dict(lean=-6, head=(-10, 0, 0), R=(-0.050, 0.400, 0.110), Rel=(-1, 0, 0.3), Rc=0.8, L=(0.220, -0.080, 0.190), Lel=(1, -0.6, -0.2), Lc=0.3, Lf=(0.090, 0.180, 0.150), Lft=(10, 30), Rf=(-0.080, 0.050, -0.130), Rft=(-10, 55), Lk=(0.3, 0.2, 1), hip=(0, 0, 0)),
    "fall": dict(lean=-16, head=(-20, 0, 0), L=(0.330, 0.110, 0.110), R=(-0.330, 0.080, 0.130), Lel=(0.6, -1, -0.2), Rel=(-0.6, -1, -0.2), Lc=-0.5, Rc=-0.5, Lf=(0.110, 0.100, 0.090), Lft=(10, 30), Rf=(-0.120, 0.040, -0.110), Rft=(-10, 45)),
    "lie": dict(down=1.0, L=(0.260, -0.200, -0.010), R=(-0.230, -0.230, 0.000), Lc=0.2, Rc=0.3, head=(0, 28, 6), Lf=(0.110, 0, 0.0), Rf=(-0.085, 0, 0.02), Lft=(35, 40), Rft=(-30, 40)),
    "upside": dict(hip=(0, 0, 0), L=(0.250, 0.060, 0.170), R=(-0.170, 0.170, 0.190), Lel=(1, 0.2, -0.3), Rel=(-1, 0.4, -0.2), Lw=(-10, 0, 40), Rw=(-10, 0, -40), Lc=0.1, Rc=0.2, Lf=(0.060, 0.250, 0.120), Lft=(8, 35), Rf=(-0.055, 0.200, 0.170), Rft=(-8, 30), Lk=(0.25, 0, 1), Rk=(-0.25, 0, 1), head=(-8, 0, 0), lean=8),  # for somebody who hangs head down (roll = pi): legs drawn in
    "work": dict(L=(0.110, -0.170, 0.260), R=(-0.090, -0.170, 0.250), Lel=(0.8, -1, -0.2), Rel=(-0.8, -1, -0.2), Lw=(15, 0, 10), Rw=(15, 0, -10), Lc=0.05, Rc=0.05, lean=12, head=(20, 0, 0)),
    "laugh": dict(lean=-12, head=(-24, 0, 4), L=(0.190, -0.200, 0.110), R=(-0.190, -0.200, 0.110), Lel=(1, -0.6, -0.5), Rel=(-1, -0.6, -0.5), Lw=(0, 0, 60), Rw=(0, 0, -60), Lc=0.2, Rc=0.2, jaw=9, Lf=(0.10, 0, 0), Rf=(-0.10, 0, 0)),
    "smash": dict(hip=(0, -0.02, 0), lean=-14, L=(0.150, 0.310, 0.050), R=(-0.150, 0.310, 0.050), Lel=(1, 0.3, 0.3), Rel=(-1, 0.3, 0.3), Lc=1, Rc=1, jaw=14, head=(-10, 0, 0), Lf=(0.13, 0, 0.05), Rf=(-0.13, 0, -0.05), Lft=(20, 0), Rft=(-20, 0)),
    "spider": dict(hip=(0, -0.300, -0.040), lean=38, twist=18, head=(-22, -8, 0), Lf=(0.260, 0, 0.060), Rf=(-0.110, 0.02, -0.050), Lft=(60, 0), Rft=(-20, 40), Lk=(0.8, 0.4, 0.8), Rk=(-0.6, 0.2, 1), L=(0.080, -0.360, 0.190), Lc=0.2, R=(-0.280, 0.020, -0.060), Rel=(-0.6, -0.4, -1), Rc=0.6),
}

unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def rot(axis, deg):
    """Turns about x, y or z for a row of frames."""
    a = np.radians(np.asarray(deg, float)); c, s, o, i = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a)
    m = {"x": [[i, o, o], [o, c, -s], [o, s, c]], "y": [[c, o, s], [o, i, o], [-s, o, c]], "z": [[c, -s, o], [s, c, o], [o, o, i]]}[axis]
    return np.moveaxis(np.array(m), -1, 0) if a.ndim else np.array(m)


def about(R, p):
    """Turns R (frames, 3, 3) about a point p, as 4x4."""
    out = np.tile(np.eye(4), (len(R), 1, 1)); out[:, :3, :3] = R; out[:, :3, 3] = p - np.einsum("fij,...j->fi", R, np.broadcast_to(p, (len(R), 3))[0] if np.ndim(p) == 1 else p) if np.ndim(p) == 1 else p - np.einsum("fij,fj->fi", R, p)
    return out


def frame(d, n):
    d = unit(d); n = unit(n - (n * d).sum(-1, keepdims=True) * d)
    return np.stack([d, n, np.cross(d, n)], -1)


def limb(root, target, pole, a, b):
    """Two bones from root to target. Returns the middle joint, the end, and the side the hinge turns about."""
    v = target - root; l = np.linalg.norm(v, axis=-1, keepdims=True); far = np.clip(l, abs(a - b) + 1e-3, (a + b) * 0.9985); d = v / np.maximum(l, 1e-9)
    p = unit(pole - (pole * d).sum(-1, keepdims=True) * d)
    x = (a * a - b * b + far**2) / (2 * far); h = np.sqrt(np.maximum(a * a - x * x, 0))
    return root + d * x + p * h, root + d * far, unit(np.cross(d, -p))


def smooth_keys(times, values, t):
    """Eases from pose to pose and rests on each one a little."""
    values = np.asarray(values, float); i = np.clip(np.searchsorted(times, t, side="right") - 1, 0, len(times) - 2) if len(times) > 1 else np.zeros(len(t), int)
    if len(times) == 1:
        return np.repeat(values[:1], len(t), 0)
    t0, t1 = np.asarray(times)[i], np.asarray(times)[i + 1]; u = np.clip((t - t0) / np.maximum(t1 - t0, 1e-6), 0, 1); u = u * u * u * (u * (u * 6 - 15) + 10)
    return values[i] + (values[i + 1] - values[i]) * (u.reshape(-1, *[1] * (values.ndim - 1)))


def wander(n, fps, rate, seed, size=1.0):
    """A slow drift between about -1 and 1 that never repeats in a shot."""
    t = np.arange(n) / fps; r = np.random.default_rng(seed); out = np.zeros(n)
    for f, a in ((1.0, 0.6), (1.73, 0.3), (2.9, 0.18)):
        out += a * np.sin(6.2832 * rate * f * t + r.uniform(0, 6.28))
    return out * size


def full(p):
    p = POSES[p] if isinstance(p, str) else ({**POSES[p["like"]], **{k: v for k, v in p.items() if k != "like"}} if "like" in p else p)
    return {k: np.asarray(p.get(k, v), float) for k, v in REST.items()}


def gait(speed, tall, legs, n, fps, start=0.0, march=0.0):
    """One stride after another for this speed (metres a second). No foot slides."""
    v = abs(speed); T = 1.06 * (1.3 * math.sqrt(tall / 1.8) / max(v, 0.3)) ** 0.5 * math.sqrt(tall / 1.8) ** 0.5; run = v > 2.3 * math.sqrt(tall / 1.8)
    hold = 0.38 if run else 0.62; t = np.arange(n) / fps; out = {}
    if run:
        T = 0.72 * math.sqrt(tall / 1.8)
    span = hold * v * T / tall
    for s, ph in (("L", 0.0), ("R", 0.5)):
        u = (t / T + ph + start) % 1; st = u < hold; w = (u - hold) / (1 - hold); e = w * w * (3 - 2 * w)
        z = np.where(st, span * (0.5 - u / hold), span * (-0.5 + e)); lift = np.where(st, 0, (0.115 if run else 0.055 + 0.03 * march) * np.sin(np.pi * np.clip(w, 0, 1)) ** 1.2)
        toe = np.where(st, np.where(u < 0.10 * hold / 0.62, -16 * (1 - u / (0.10 * hold / 0.62)), 34 * np.clip((u / hold - 0.62) / 0.38, 0, 1) ** 1.5), 34 * (1 - np.clip(w / 0.55, 0, 1)) - 16 * np.clip((w - 0.55) / 0.45, 0, 1))
        heel = 0.055 * np.clip(toe / 34, 0, 1)  # the ankle rises as the foot rolls over its toes
        out[s] = (z, lift + heel, toe)
    ph = 2 * np.pi * (t / T + start)
    out["hip"] = np.stack([0.010 * np.sin(ph), -0.022 - (0.02 if run else 0.0) - 0.011 * np.cos(2 * ph), 0 * ph], 1); out["turn"], out["swing"] = 5 * np.cos(ph), np.cos(ph)
    out["run"] = run
    return out


def play(rest, keys, n, fps, seed=0, look=None, place=None, walk=None, talk=(), alive=1.0, blink=True, air=False, stretch=None):
    """Moves one person. rest: how each bone stands in the file. keys: [(share of the shot, pose), ...]. look: frames x 3, a place in the world to look at.
    place: frames x 4 x 4, where the person stands. walk: metres a second, or None. Returns frames x bones x 4 x 4 in the app's axes."""
    names = [b for b in BONES if b in rest]; O = {b: rest[b][:3, 3] for b in names}
    H = O["eyeL"][1] / 0.935; t = np.arange(n) / max(n - 1, 1); sec = np.arange(n) / fps; r = np.random.default_rng(seed + 100)
    P = [full(p) for _, p in keys]; at = [k for k, _ in keys]
    C = {k: smooth_keys(at, np.stack([p[k] for p in P]), t) for k in REST}
    g = gait(walk, H, None, n, fps, start=r.uniform(0, 1)) if walk else None
    # life: breath, weight that moves from foot to foot, small unrest of the hands and the head
    breath = np.sin(6.2832 * (0.24 * sec + r.uniform())) * alive; drift = wander(n, fps, 0.07, seed + 1, alive); drift2 = wander(n, fps, 0.05, seed + 2, alive)
    hip = C["hip"] + np.stack([0.006 * drift, 0.0008 * breath - 0.002 * np.abs(drift), 0.003 * drift2], 1); turn, lean, side, twist = C["turn"] + 0.8 * drift, C["lean"] + 0.5 * breath + 0.7 * drift2, C["side"] - 0.8 * drift, C["twist"] + 1.2 * drift2
    if g:
        hip = hip + g["hip"]; turn = turn + g["turn"]; twist = twist - 2.0 * g["turn"]; lean = lean + (9 if g["run"] else 2.5)
    X = {}
    one = lambda p: np.broadcast_to(np.asarray(p, float), (n, 3))

    def joint(b, R):
        up = X[PARENT[b]]; T = np.tile(np.eye(4), (n, 1, 1)); T[:, :3, :3] = R; T[:, :3, 3] = O[b] - np.einsum("fij,j->fi", R, O[b]); X[b] = up @ T
    Xh = np.tile(np.eye(4), (n, 1, 1)); Rh = rot("y", turn) @ rot("x", lean * 0.22); Xh[:, :3, :3] = Rh; Xh[:, :3, 3] = O["hips"] + hip * H - np.einsum("fij,j->fi", Rh, O["hips"]); X["hips"] = Xh
    joint("spine", rot("y", twist * 0.4) @ rot("z", side * 0.5) @ rot("x", lean * 0.36)); joint("chest", rot("y", twist * 0.6) @ rot("z", side * 0.5) @ rot("x", lean * 0.42 - 0.5 * breath))
    W = place if place is not None else np.tile(np.eye(4), (n, 1, 1))
    if C["down"].any():  # over onto the back: heels stay where they were, the back rests on the ground
        d = np.clip(C["down"], 0, 1) ** 1.6; L = np.tile(np.eye(4), (n, 1, 1)); L[:, :3, :3] = rot("x", -88 * d); L[:, 1, 3] = 0.072 * H * d; W = W @ L
    Winv = np.linalg.inv(W)
    # the head: as the pose says, or toward whatever is looked at; neck and head share the way, the eyes do the rest
    want = C["head"] + np.stack([1.4 * wander(n, fps, 0.11, seed + 3), 2.4 * wander(n, fps, 0.08, seed + 4), 1.0 * wander(n, fps, 0.06, seed + 5)], 1) * alive
    eyes = np.zeros((n, 2))
    if look is not None:
        e = np.einsum("fij,fj->fi", Winv[:, :3], np.column_stack([look, np.ones(n)])); mid = np.einsum("fij,j->fi", X["chest"][:, :3], np.append(O["eyeL"] * [0, 1, 1], 1)); v = e - mid
        yaw, pitch = np.degrees(np.arctan2(v[:, 0], v[:, 2])), -np.degrees(np.arctan2(v[:, 1], np.hypot(v[:, 0], v[:, 2]))); own = turn + twist * 0.8
        yaw = own + (yaw - own + 180) % 360 - 180; hy, hp = own + np.clip(yaw - own, -68, 68) * 0.86, np.clip(pitch, -42, 40) * 0.86
        want = np.stack([hp + want[:, 0] * 0.25, hy + want[:, 1] * 0.25, want[:, 2]], 1); eyes = np.stack([np.clip(yaw - hy, -26, 26), np.clip(pitch - hp, -16, 16)], 1)
    Rw = rot("y", want[:, 1]) @ rot("x", want[:, 0]) @ rot("z", want[:, 2]); Rc = X["chest"][:, :3, :3]; rel = np.transpose(Rc, (0, 2, 1)) @ Rw
    half = np.array([_part(m, 0.45) for m in rel]); joint("neck", half); joint("head", np.transpose(half, (0, 2, 1)) @ rel)
    dart = np.repeat(r.normal(0, 1, (int(n / fps / 0.8) + 2, 2)), int(fps * 0.8), 0)[:n] * [3.0, 1.4] * alive  # eyes jump, they do not glide
    shut = np.zeros(n)
    if blink:
        k = r.uniform(0.3, 2.6)
        while k < n / fps:
            shut = np.maximum(shut, np.clip(1 - np.abs(sec - k) / 0.11, 0, 1)); k += r.uniform(1.8, 4.6)
    shut = np.clip(np.maximum(shut * 1.4, C["lids"]), 0, 1)
    for s in "LR":
        if f"eye{s}" in O:
            joint(f"eye{s}", rot("y", eyes[:, 0] + dart[:, 0]) @ rot("x", eyes[:, 1] + dart[:, 1])); joint(f"lid{s}", rot("x", shut * 31.5 + np.clip(eyes[:, 1], 0, 16) * 0.5))
    jaw = C["jaw"].copy()
    for a, z in talk:  # when this one speaks: from and to, as shares of the shot
        on = np.clip((t - a) * 25, 0, 1) * np.clip((z - t) * 25, 0, 1); jaw = jaw + on * np.clip(3.2 + 3.4 * np.sin(sec * 19 + seed) * np.sin(sec * 6.1 + 1) + 1.6 * np.sin(sec * 11.3), 0, 8)
    if "jaw" in O:
        joint("jaw", rot("x", jaw))
    far = smooth_keys([a for a, _ in stretch], [b for _, b in stretch], t) if stretch else np.ones(n)  # how many times as long the right arm grows
    Xc = X["chest"]; mid = (O["armL"] + O["armR"]) / 2
    for s, m in (("L", 1), ("R", -1)):
        a0, e0, h0 = O[f"arm{s}"], O[f"fore{s}"], O[f"hand{s}"]; la, lb = np.linalg.norm(e0 - a0), np.linalg.norm(h0 - e0)
        aim = C[s] + np.stack([0.004 * wander(n, fps, 0.09, seed + 11 + m), 0.004 * wander(n, fps, 0.13, seed + 13 + m) + 0.002 * breath, 0.005 * wander(n, fps, 0.08, seed + 15 + m)], 1) * alive
        if g:
            hang = np.clip((-aim[:, 1] - 0.16) / 0.10, 0, 1); aim = aim + np.stack([0 * hang, 0.012 * np.abs(g["swing"]) * hang, -m * g["swing"] * (0.115 if g["run"] else 0.085) * hang], 1)
        root = np.einsum("fij,j->fi", Xc[:, :3], np.append(a0, 1)); goal = np.einsum("fij,fj->fi", Xc[:, :3], np.column_stack([mid + aim * H, np.ones(n)])); pole = np.einsum("fij,fj->fi", Xc[:, :3, :3], C[f"{s}el"])
        el, wr, hinge = limb(root, goal, pole, la, lb)
        if stretch and s == "R":
            ln = np.linalg.norm(wr - root, axis=1, keepdims=True); bend = np.clip((far[:, None] - 1) / 1.6, 0, 1) * 0.88; el, wr = el + (wr - root) * (far[:, None] - 1) * 0.42, wr + (wr - root) * (far[:, None] - 1); el = el * (1 - bend) + (root + (wr - root) * 0.5) * bend  # the longer it is, the straighter
        d0 = unit(e0 - a0); f0 = unit(h0 - e0); n0 = unit(np.cross(d0, f0)); A0, B0 = frame(d0, n0), frame(f0, n0)
        Ra, Rb = frame(el - root, hinge) @ A0.T, frame(wr - el, hinge) @ B0.T
        La, Lb = ((np.linalg.norm(q, axis=1) / l if stretch and s == "R" else np.ones(n)) for q, l in ((el - root, la), (wr - el, lb)))
        grow = lambda v, l: np.eye(3) + (l - 1)[:, None, None] * np.outer(v, v)
        roll = C[f"{s}w"][:, 2]; ax = unit(wr - el); Rb2 = _spin(ax, roll * 0.5) @ Rb; hand = _spin(ax, roll) @ Rb
        out = lambda R, p0, p: _put(R, p0, p)
        X[f"arm{s}"], X[f"fore{s}"] = out(Ra @ grow(d0, La), a0, root), out(Rb2 @ grow(f0, Lb), e0, el)
        side_ = unit(np.cross(f0, [0, 0, 1.0])) if abs(f0[2]) < 0.9 else np.array([1.0, 0, 0])
        X[f"hand{s}"] = out(hand @ rot("x", C[f"{s}w"][:, 0]) @ rot("z", C[f"{s}w"][:, 1]), h0, wr)
        k0, t0 = O[f"knuck{s}"], O[f"tips{s}"]; curl = unit(np.cross(unit(k0 - h0), unit(t0 - k0))); c = C[f"{s}c"] + 0.05 * wander(n, fps, 0.15, seed + 20 + m) * alive
        for b, q in ((f"knuck{s}", 52), (f"tips{s}", 58), (f"side{s}", 50), (f"thumb{s}", 14), (f"nail{s}", 24)):
            if b in O:
                joint(b, _spin(one(curl), np.where(c > 0, c * q, c * q * 0.62)))
    for s, m in (("L", 1), ("R", -1)):
        a0, e0, h0 = O[f"thigh{s}"], O[f"shin{s}"], O[f"foot{s}"]; la, lb = np.linalg.norm(e0 - a0), np.linalg.norm(h0 - e0); f = C[f"{s}f"].copy(); toe = C[f"{s}ft"][:, 1].copy(); yaw = C[f"{s}ft"][:, 0]
        if g:
            z, lift, tt = g[s]; f = np.stack([np.full(n, m * 0.052), lift, z], 1); toe = tt
        goal = f * H + np.stack([0 * toe, h0[1] + 0 * toe, 0 * toe], 1)
        if air:  # hanging in the air: feet are measured from where they would be under the hips
            goal = goal + hip * H
        lift_ = np.where((f[:, 1] < 0.05) & (toe > 0) & (not g) & (not air), np.sin(np.radians(np.clip(toe, 0, 80))) * 0.085 * H, 0); goal[:, 1] += lift_
        root = np.einsum("fij,j->fi", X["hips"][:, :3], np.append(a0, 1)); Rt = rot("y", turn); pole = np.einsum("fij,fj->fi", Rt, C[f"{s}k"])
        kn, an, hinge = limb(root, goal, pole, la, lb); d0, f0 = unit(e0 - a0), unit(h0 - e0); n0 = unit(np.cross(d0, unit(f0 + [0, 0, -0.35]))); A0, B0 = frame(d0, n0), frame(f0, n0)
        X[f"thigh{s}"], X[f"shin{s}"] = _put(frame(kn - root, hinge) @ A0.T, a0, root), _put(frame(an - kn, hinge) @ B0.T, e0, kn)
        X[f"foot{s}"] = _put(rot("y", yaw + (turn * 0.3 if g is None else 0)) @ rot("x", toe), h0, an)
    return names, np.stack([W @ X[b] @ rest[b] for b in names], 1)


def _put(R, p0, p):
    out = np.tile(np.eye(4), (len(R), 1, 1)); out[:, :3, :3] = R; out[:, :3, 3] = p - np.einsum("fij,j->fi", R, p0)
    return out


def _spin(ax, deg):
    a = np.radians(np.asarray(deg, float)); x, y, z = np.moveaxis(ax, -1, 0); K = np.zeros((len(ax), 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -z, y, z, -x, -y, x
    return np.eye(3) + np.sin(a)[:, None, None] * K + (1 - np.cos(a))[:, None, None] * (K @ K)


def _part(R, k):
    """A share of a turn."""
    c = np.clip((np.trace(R) - 1) / 2, -1, 1); a = math.acos(c)
    if a < 1e-5:
        return np.eye(3)
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * math.sin(a))
    return _spin(v[None], [math.degrees(a * k)])[0]
