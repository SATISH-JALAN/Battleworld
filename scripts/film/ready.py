"""Shows a short film in the app once all of its pictures are filmed and its voice is recorded. python scripts/film/ready.py story ... (look at the clips first)"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "scripts/voice")); import google as voice  # noqa: E402

for s in sys.argv[1:]:
    f, c = ROOT / f"stories/{s}.json", ROOT / f"public/assets/film/{s}/clips.json"
    d = json.loads(f.read_text(encoding="utf8")); clips = json.loads(c.read_text(encoding="utf8")) if c.exists() else {}
    gone = [f"{h['moment']}/{x['id']}" for h in d["chapters"] for x in h["shots"] if f"{h['moment']}/{x['id']}" not in clips]
    mute = [x["say"] for x in voice.lines(s) if not (voice.OUT / voice.name(x["say"])).exists()]
    if not gone and not mute:
        d["ready"] = True; f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(s, "is in the app" if not gone and not mute else f"waits for pictures {gone} voice {mute}")
