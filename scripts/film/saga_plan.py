"""Writes the main story (stories/secret_wars.json) and the plan of each of its pictures.

python scripts/film/saga_plan.py [chapter or picture ...] [upto=sw4] [ready=1]

Words: saga_words.py. Pictures: saga.py. Facts: docs/research/secret-wars-scenes.md, by number. upto: only the chapters that are filmed go into the app.
Then: python scripts/film/make.py film sw1 story=secret_wars
"""
import json
import re
import shutil
import sys

import kit_plan
from kit_plan import ROOT
from saga_words import CHAPTERS

NOTES, STORY = ROOT / "docs/research/secret-wars-scenes.md", ROOT / "stories/secret_wars.json"


def notes():
    """Every numbered note: "1.4" -> (pages, text)."""
    out, issue = {}, None
    for line in NOTES.read_text(encoding="utf8").splitlines():
        if m := re.match(r"## Issue (\d+)", line):
            issue = m[1]
        elif (m := re.match(r"(\d+)\. \((pp?[\d, p-]+)\) (.+)", line)) and issue:
            out[f"{issue}.{m[1]}"] = (m[2], m[3])
    return out


def facts(refs):
    N = notes(); keys = refs.partition("=")[0].split()
    text = [N[k][1] for k in keys] + ([refs.partition("=")[2]] if "=" in refs else [])
    by = {}
    for k in keys:
        by.setdefault(k.split(".")[0], []).append(N[k][0].lstrip("p"))
    return text, "Secret Wars " + ", ".join(f"#{i} (page {'; '.join(p)})" for i, p in by.items())


def story(upto=None, ready=None):
    was = json.loads(STORY.read_text(encoding="utf8")).get("ready", False) if STORY.exists() else False
    ch = []
    for k, title, ending, shots in CHAPTERS:
        rows = []
        for name, lines in shots:
            L = []
            for say, refs in lines:
                f, source = facts(refs); L.append({"say": say, "facts": f, "source": source})
            rows.append({"id": name, "lines": L})
        ch.append({"moment": k, "title": title, **({"ending": True} if ending else {}), "shots": rows})
        if k == upto:
            break
    STORY.write_text(json.dumps({"id": "secret_wars", "title": "Secret Wars", "read": "Secret Wars #1-9 (2015)", "ready": was if ready is None else ready, "chapters": ch}, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    return ch


def same(words):
    """Pictures that another finished film already has: its clips are copied, not filmed again."""
    import saga
    to = ROOT / "public/assets/film/secret_wars"; to.mkdir(parents=True, exist_ok=True); book = to / "clips.json"; reel = json.loads(book.read_text(encoding="utf8")) if book.exists() else {}
    for k, _, _, shots in CHAPTERS:
        for name, _ in shots:
            if name in saga.SAME and (k in words or f"{k}_{name}" in words):
                film, old = saga.SAME[name]; was = ROOT / "public/assets/film" / film
                reel[f"{k}/{name}"] = json.loads((was / "clips.json").read_text(encoding="utf8"))[old.replace("_", "/", 1)]
                for kind in ("av1", "h264"):
                    shutil.copyfile(was / f"{old}.{kind}.mp4", to / f"{k}_{name}.{kind}.mp4")
    book.write_text(json.dumps(reel, indent=1) + "\n", encoding="utf8")


if __name__ == "__main__":
    opt = dict(w.split("=", 1) for w in sys.argv[1:] if "=" in w); words = [w for w in sys.argv[1:] if "=" not in w]
    story(opt.get("upto"), {"1": True, "0": False}.get(opt.get("ready")))
    if words:
        import saga
        same(words)
        for k, _, ending, shots in CHAPTERS:
            for name, lines in shots:
                if (k in words or f"{k}_{name}" in words) and name in saga.PICTURES:
                    kit_plan.plan("secret_wars", ending, dict(saga.PICTURES[name], name=name, say=[s for s, _ in lines]), k)
