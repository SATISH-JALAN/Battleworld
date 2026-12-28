"""Regenerates docs/03-domains.md from data/domains.json. Run from anywhere."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
D = json.loads((root / "data/domains.json").read_text(encoding="utf-8"))["domains"]
S = json.loads((root / "data/sources.json").read_text(encoding="utf-8"))
out = [
    "# 03. The 41 domains", "",
    "Generated from `data/domains.json`. Edit the JSON, not this file.", "",
    "Everything here is from the comics, in our own words. Numbers and names follow the map in *Secret Wars* #2. "
    "**Story** sections contain spoilers. \"Not recorded\" means the sources used don't say, so don't fill it in.", "",
    "## Index", "", "| No. | Domain | Ruler at the start | Echoes | Checked in |", "| --- | --- | --- | --- | --- |",
]
out += [f"| {d['number']} | {d['name']} | {d['ruler']} | {d['echoes']} | {d['checked']} |" for d in D] + [""]
for d in D:
    out += [f"## {d['number']}. {d['name']}", "", d["what_it_is"], "",
            f"- **Ruler:** {d['ruler']}", f"- **Later:** {d['ruler_later'] or 'not recorded'}",
            f"- **Echoes:** {d['echoes']}", f"- **Read:** {', '.join(d['series'])}",
            f"- **Places:** {'; '.join(d['places']) or 'none named in the sources used'}",
            f"- **People:** {'; '.join(d['people']) or 'not recorded'}", "",
            f"**Story:** {d['story']}", ""]
    if d["sources_disagree"]:
        out += [f"**Sources disagree:** {d['sources_disagree']}", ""]
    out += ["*Sources: " + "; ".join(S[k]["title"] for k in d["sources"]) + "*", ""]
(root / "docs/03-domains.md").write_text("\n".join(out), encoding="utf-8")
print(len(D), "domains written")
