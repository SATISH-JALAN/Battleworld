"""Writes a short film's story and the plan of each shot. python scripts/film/kit_plan.py [domain ...] [ready=1]

Reads scripts/film/domains.py and domains_more.py. Then: python scripts/film/make.py film story=<domain>
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

import domains_more
import kit_land as L
from domains import FILMS
from shield_plan import RAW, look_at

FILMS.update(domains_more.FILMS)
FPS, ROOT = 24, Path(__file__).resolve().parent.parent.parent
sys.path.append(str(ROOT / "scripts/voice")); import google as voice  # noqa: E402  only for the names of the recordings


def spoken(say):
    """Seconds the recorded line lasts, or 0 when it has no recording yet."""
    f = ROOT / "public/assets/voice" / voice.name(say)
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout or 0) if f.exists() else 0.0


def pace(s):
    """Every how many frames one is filmed; the rest are worked out from their neighbours. Little motion needs few."""
    named = {p[0]: p[1] if len(p) > 1 else {} for p in s["parts"]}
    walks = "horde" in named or any(w[1] in ("walk", "march", "stalk") for k in ("cast", "cast2") for w in named.get(k, {}).get("who", []))
    if s.get("step", 2) == 1:
        return 1
    moves = {"punch", "windup", "swing_up", "swing_down", "guard", "flinch", "fly", "dive", "swingline", "fall", "smash", "lift", "work"}
    for q in (p[1] for p in s["parts"] if p[0] == "actors" and len(p) > 1):  # fights and walks need more pictures than talk does
        for w in q["who"]:
            poses = [w.get("p", "stand")] if isinstance(w.get("p", "stand"), (str, dict)) else [b for _, b in w["p"]]
            walks |= bool(w.get("walk") or w.get("path")) or (len(poses) > 1 and any(b in moves for b in poses if isinstance(b, str)))
    walks |= any(p[0] == "crowd" and len(p) > 1 and p[1].get("move") for p in s["parts"]) or any(p[0] in ("raft", "warbarge") and len(p) > 1 and p[1].get("path") for p in s["parts"]) or "giant_ben" in named
    if any(p[0] == "actors" for p in s["parts"]):  # an arm that moves between two filmed pictures four apart comes out torn: people get every second one, and shoot.py adds more where somebody moves fast
        return min(s["step"], 2)
    return min(s["step"], 2) if walks or {"flock", "swarm", "beast", "arena"} & set(named) else 3 if {"fires", "bolts", "lava", "braziers", "beams", "phoenix", "flames_on", "whiteout", "burst", "gate"} & set(named) else 4


def key(domain, ending):
    return domain + ("_end" if ending else "")


def story(domain, ready=None):
    f, out = FILMS[domain], ROOT / f"stories/{domain}.json"
    was = json.loads(out.read_text(encoding="utf8")).get("ready", False) if out.exists() else False
    ch, seen = [], {}
    for title, ending, shots in f["chapters"]:
        ch.append({"moment": key(domain, ending), "title": title, **({"ending": True} if ending else {}),
                   "shots": [{"id": s["name"], "lines": [{"say": a, "facts": b, "source": f["source"]} for a, b in zip(s["say"], s["facts"])]} for s in shots]})
    out.write_text(json.dumps({"id": domain, "title": f["title"], "read": f["read"], "ready": was if ready is None else ready, "chapters": ch}, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def plan(domain, ending, s, moment=None):
    moment = moment or key(domain, ending); name = f"{moment}_{s['name']}"
    read, heard = sum(len(x.split()) / 2.7 + 1.75 for x in s["say"]), [spoken(x) for x in s["say"]]
    secs = max(sum(heard) + 0.375 * (len(heard) - 1) + 0.75, read * 0.82) if all(heard) else read  # as long as the storyteller needs, and not much less for people who read
    L.use({"land": s["land"]}); foot = float(L.base(np.array([np.mean([p[0] for p in s["at"]])]), np.array([np.mean([p[2] for p in s["at"]])]))[0]) if not s["air"] else 0.0
    n, out = int(np.ceil((secs + 0.7) * FPS)), []
    for f in range(n):
        t = f / FPS; k = min(1.3, t / secs)
        mix = lambda ab: np.array(ab[0], float) * (1 - k) + np.array(ab[1], float) * k
        eye, to = mix(s["at"]) + [0, foot, 0], mix(s["look"]) + [0, foot, 0]
        eye[1] = max(eye[1], float(L.base(eye[:1], eye[2:3])[0]) + 0.7)
        eye = eye + np.array([np.sin(t * 0.9), np.sin(t * 1.3 + 1), np.sin(t * 0.7 + 2)]) * (0.03 if s["air"] else 0.010)
        out.append(np.concatenate([look_at(eye, to).T.ravel(), [s["fov"][0] * (1 - k) + s["fov"][1] * k, np.linalg.norm(to - eye)], to]))
    sky = dict(s["sky"]); gel = sky.pop("gel", [1.0, 1.0, 0.98])
    d = RAW / name; d.mkdir(parents=True, exist_ok=True)
    low = float(np.array(out)[:, 13].min())
    meta = dict(name=f"{moment}/{s['name']}", secs=secs, fps=FPS, frames=n, aspect=16 / 9, camera=21, who=[], light=1, mood={}, gel=gel, ink=0, world="kit", land=s["land"], parts=s["parts"], step=pace(s), look=sky, mark=s["mark"])
    (d / "take.json").write_text(json.dumps(meta)); np.array(out, np.float32).tofile(d / "take.f32"); (d / "set.json").write_text("[]"); (d / "opening.json").unlink(missing_ok=True); (d / "frames.json").unlink(missing_ok=True); (d / "ground.npz").unlink(missing_ok=True)
    print(f"{name}: {secs:.1f} s, {n} frames")


if __name__ == "__main__":
    words = [w for w in sys.argv[1:] if "=" not in w]
    ready = {"ready=1": True, "ready=0": False}.get(next((w for w in sys.argv if w.startswith("ready=")), ""), None)
    data = json.loads((ROOT / "data/domains.json").read_text(encoding="utf8")); known = json.dumps(data["domains"] if isinstance(data, dict) else data, ensure_ascii=False)
    for d in words or FILMS:
        for _, _, shots in FILMS[d]["chapters"]:
            for s in shots:
                for f in (x for q in s["facts"] for x in q):
                    assert json.dumps(f, ensure_ascii=False)[1:-1] in known, f"{d}: not in data: {f}"
        story(d, ready)
        for _, ending, shots in FILMS[d]["chapters"]:
            for s in shots:
                plan(d, ending, s)
