"""Films the story. python scripts/film/make.py [preview | film] [shot or chapter ...] [story=name] [redo=1] [two=2 films two at once, which is slower on a small graphics card]

preview: three frames of each shot, for a contact sheet (scripts/film/raw/preview).
film: every frame, graded and written to public/assets/film/<story>/, with clips.json. Finished shots are skipped until their clip is deleted.
"""
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT, RAW = HERE.parent.parent, HERE / "raw"
BLENDER = os.environ.get("BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
TAIL = 0.7  # seconds filmed after the words should be over
words = sys.argv[1:]
mode = words.pop(0) if words and words[0] in ("preview", "film") else "preview"
opt = dict(w.split("=", 1) for w in words if "=" in w)
want = [w for w in words if "=" not in w]
STORY = opt.pop("story", "greenland")
two = int(opt.pop("two", 1))
redo = opt.pop("redo", "") == "1"  # film the named shots again; the old clip stays until the new one is ready
S = json.loads((ROOT / f"stories/{STORY}.json").read_text(encoding="utf8"))
shots = [f"{c['moment']}_{x['id']}" for c in S["chapters"] for x in c["shots"]]
if want:
    shots = [s for w in want for s in shots if s == w or s.startswith(w + "_") and w in {c["moment"] for c in S["chapters"]}]
OUT = ROOT / "public/assets/film" / STORY


SMALL = {k: os.environ.get(k, v) for k, v in dict(OPENBLAS_NUM_THREADS="2", MKL_NUM_THREADS="2", OMP_NUM_THREADS="2", NUMBA_NUM_THREADS="4").items()}  # every extra helper sets memory aside, and this computer has little to spare


def run(cmd, log):
    with open(log, "a", encoding="utf8") as f:
        return subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, env=os.environ | SMALL).returncode


from make_room import room  # noqa: E402

busy, gate = [0], threading.Lock()


def slots():
    """How many may film at once. Write 1 into raw/slots to free half the computer after the shot that is running; 2 to go on."""
    f = RAW / "slots"
    return min(two, int(f.read_text())) if f.exists() else two


FULL = {"behind_wave", "behind_machines", "ending_rise", "ending_fall", "sea_hulk_lake", "mines_castle", "offer_strike", "two_steves_last_fight"}  # water, insects, falling stone, fast flights: every frame is filmed


def slow(shot, m):
    """True when nobody in the shot moves more than a few points of the picture from one frame to the next. Then every second frame is enough: grade.py works out the ones between."""
    if shot in FULL:
        return False
    a = np.fromfile(RAW / shot / "take.f32", np.float32).reshape(m["frames"], -1).astype(float)
    I = np.linalg.inv(a[:, :16].reshape(-1, 4, 4).transpose(0, 2, 1))
    f, at, v = 360 / np.tan(np.radians(a[:, 16]) / 2), m["camera"], [0.0]
    for w in m["who"]:
        nb = len(w["bones"])
        P = a[:, at + 1 : at + 1 + nb * 16].reshape(-1, nb, 4, 4)[..., 3, :3]
        at += 1 + nb * 16 + (16 if w["prop"] else 0)
        q = np.einsum("fij,fpj->fpi", I[:, :3], np.concatenate([P, np.ones((*P.shape[:2], 1))], -1))
        z = np.maximum(-q[..., 2], 0.05)
        q = q[..., :2] / z[..., None] * f[:, None, None]
        seen = (z > 0.3) & (np.abs(q[..., 0]) < 660) & (np.abs(q[..., 1]) < 380)
        v += list(np.linalg.norm(np.diff(q, axis=0), axis=-1)[seen[1:] & seen[:-1]])
    return np.percentile(v, 99.5) < 8


def one(shot):
    while True:
        with gate:
            if busy[0] < slots():
                busy[0] += 1
                break
        time.sleep(3)
    try:
        shoot(shot)
    finally:
        with gate:
            busy[0] -= 1


def shoot(shot):
    t = time.time()
    d, log = RAW / shot, RAW / shot / "log.txt"
    log.write_text("")
    if not (d / "ground.npz").exists():
        run([sys.executable, str(HERE / "ground.py"), shot], log)
    m = json.loads((d / "take.json").read_text())
    n = min(m["frames"], int(round((m["secs"] + TAIL) * m["fps"])))
    film = mode == "film"
    step = (m.get("step") or (2 if slow(shot, m) else 1)) if film else 1  # a plan may ask for fewer: only the camera moves, and slowly
    n -= (n - 1) % step  # begins and ends on a filmed frame
    need = len(range(0, n, step))

    def missing():
        """Frames still to film. One cut short while it was being saved is thrown away."""
        gone = []; more_ = d / "frames.json"  # the camera asks for extra pictures where a body moves fast
        for i in json.loads(more_.read_text()) if more_.exists() and step > 1 else range(0, n, step):
            p = out / f"{i:04d}.png"
            if p.exists() and b"IEND" not in p.read_bytes()[-12:]:
                p.unlink()
            if not p.exists():
                gone.append(i)
        return gone

    frames = f"0-{n - 1}" if film else ",".join(str(int(n * k)) for k in (0.12, 0.5, 0.88))
    out = d / "frames" if film else RAW / "preview" / shot
    more = [f"{k}={v}" for k, v in ({"px": 1280, "samples": 10} if film else {"px": 640, "samples": 24}) .items() if k not in opt] + [f"{k}={v}" for k, v in opt.items()]
    if film:
        missing()
    else:
        for f in out.glob("*.png"):
            f.unlink()
    for turn in range(0 if film and not missing() else 6 if film else 3):  # two films at once can run out of memory: frames already taken are kept, so trying again costs little
        if not (d / "ground.npz").exists():
            run([sys.executable, str(HERE / "ground.py"), shot], log)
        code = run([BLENDER, "-b", "--factory-startup", "-P", str(HERE / "shoot.py"), "--", shot, f"frames={frames}", f"out={out}", *([f"step={step}"] if film else ["again=1"]), *more], log)
        if not missing() if film else len(list(out.glob("0*.png"))) >= 3 or b"Traceback" in log.read_bytes() and b"out of" not in log.read_bytes():
            break
        time.sleep(10 * turn + 5)  # other programs may give some memory back
        print(f"{time.strftime('%H:%M')} {shot}: stopped early, trying again", flush=True)
    (d / "ground.npz").unlink(missing_ok=True)
    need = len(json.loads((d / "frames.json").read_text())) if film and step > 1 and (d / "frames.json").exists() else need
    note = f"{n if film else 3} frames{f' ({need} filmed)' if step > 1 else ''}, {(time.time() - t) / 60:.1f} min"
    if film and not missing():  # steadying, colour and the clip itself need no graphics card: the next shot films meanwhile
        if room() > (13 if m["world"] == "shield" else 5):
            lab.submit(finish, shot, out, log, note)
        else:  # a big set and the clip before it do not fit into memory together
            finish(shot, out, log, note)
    else:
        made = len(list(out.glob("*.png"))) if out.exists() else 0
        tell(shot, log, note + (" NOT FINISHED" if film or made < 3 else ""))


def finish(shot, out, log, note):
    for turn in range(5):  # the next shot is filming meanwhile, and at its fullest it can leave too little memory: wait and try again
        before = log.read_text(encoding="utf8", errors="ignore")
        if run([sys.executable, str(HERE / "grade.py"), "clip", shot, STORY], log) == 0:
            for f in out.glob("*.png"):
                f.unlink()
            break
        if turn < 4:
            log.write_text(before, encoding="utf8"); time.sleep(45)
    else:
        note += " NOT FINISHED"
    tell(shot, log, note)


def tell(shot, log, note):
    bad = [x for x in log.read_text(encoding="utf8", errors="ignore").splitlines() if any(w in x for w in ("Error", "ERROR", "Malloc returns null")) and "HIP" not in x]
    print(f"{time.strftime('%H:%M')} {shot}: {note}{' ' + bad[-1] if bad else ''}", flush=True)


shots = [s for s in shots if (RAW / s / "take.json").exists()]  # the others are borrowed from another film
todo = [s for s in shots if mode == "preview" or redo and want or not (OUT / f"{s}.h264.mp4").exists()]
with ThreadPoolExecutor(1) as lab, ThreadPoolExecutor(two) as pool:
    list(pool.map(one, todo))
