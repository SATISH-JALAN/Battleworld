"""Every picture of the main story has a plan, every part and every person in it exists. python scripts/film/saga_check.py"""
import inspect
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "human")]
import saga  # noqa: E402
from saga_words import CHAPTERS  # noqa: E402

src = (HERE / "worlds/saga.py").read_text(encoding="utf8") + "\n" + (HERE / "worlds/kit.py").read_text(encoding="utf8")
parts = {m[1]: [a.split("=")[0].strip().lstrip("*") for a in re.split(r",(?![^(\[]*[)\]])", m[2])] for m in re.finditer(r"^def (\w+)\((.*)\):", src, re.M)}
poses = set(re.findall(r'^    "(\w+)": dict\(', (HERE / "worlds/acting.py").read_text(encoding="utf8"), re.M))
import saga as _  # noqa: E402
cast = set(re.findall(r'"(\w+)"', re.search(r"^CAST = (.*)$", (HERE.parent / "human/saga.py").read_text(encoding="utf8"), re.M)[1])) or set()
cast |= set(re.search(r'^CAST = "(.*?)"', (HERE.parent / "human/saga.py").read_text(encoding="utf8"), re.M)[1].split()) if re.search(r'^CAST = "', (HERE.parent / "human/saga.py").read_text(encoding="utf8"), re.M) else set()
OK = {"m", "p", "x", "z", "a", "k", "y", "up", "path", "walk", "look", "talk", "hold", "show", "light", "air", "hover", "stone", "star", "glow", "glow_power", "stretch", "tilt", "roll", "seed", "alive", "on", "land"}
bad, used = [], {}


def look(name, ps):
    for q in ps:
        n, kw = q[0], q[1] if len(q) > 1 else {}
        if n not in parts:
            bad.append(f"{name}: no part called {n}"); continue
        bad.extend(f"{name}: {n} has no option {k}" for k in kw if k not in parts[n])
        if n == "actors":
            for w in kw["who"]:
                used.setdefault(w["m"], []).append(name)
                bad.extend(f"{name}: {w['m']} has no option {k}" for k in w if k not in OK)
                if w["m"] not in cast:
                    bad.append(f"{name}: nobody called {w['m']}")
                for p in [w["p"]] if isinstance(w["p"], (str, dict)) else [b for _, b in w["p"]]:
                    p = p.get("like", "stand") if isinstance(p, dict) else p
                    if p not in poses:
                        bad.append(f"{name}: no pose called {p}")
                if isinstance(w.get("look"), int) and w["look"] >= len(kw["who"]):
                    bad.append(f"{name}: {w['m']} looks at nobody")
        if n == "crowd":
            for m in kw["models"]:
                used.setdefault(m, []).append(name)
                if m not in cast:
                    bad.append(f"{name}: nobody called {m}")
            bad.extend(f"{name}: no pose called {p}" for p in kw.get("p", ()) if isinstance(p, str) and p not in poses)
        if n == "moving":
            look(name, kw["parts"])


words = [(c[0], s[0]) for c in CHAPTERS for s in c[-1]]
for _, name in words:
    if name in saga.PICTURES:
        look(name, saga.PICTURES[name]["parts"])
    elif name not in saga.SAME:
        bad.append(f"{name}: no picture")
bad += [f"{p}: a picture without words" for p in saga.PICTURES if p not in {n for _, n in words}]
print("\n".join(bad) or f"all {len(words)} pictures are planned")
print("on screen:", ", ".join(f"{k} {len(set(v))}" for k, v in sorted(used.items(), key=lambda q: -len(set(q[1])))))
sys.exit(bool(bad))
