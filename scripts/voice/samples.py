"""The same six lines by several of Google's voices, to choose by ear. python scripts/voice/samples.py FOLDER voice ..."""
import base64, subprocess, sys
from pathlib import Path
import google as g
W = Path(sys.argv[1]); W.mkdir(parents=True, exist_ok=True)
L = [l for l in g.lines("greenland") if l["say"].startswith(("This is Greenland", "Everything here", "Doom has a task", "Kill the Red King", "The Red King laughs", "The king killed him"))]
for v in sys.argv[2:]:
    r = g.call("interactions", {"model": "gemini-3.8-flash-tts", "input": [{"type": "user_input", "content": [{"type": "text", "text": l["say"], "annotations": [{"type": "speech_metadata", "style": l["style"]}]} for l in L]}], "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": v}]}})
    f = W / "raw.wav"; f.write_bytes(b"".join(base64.b64decode(b) for b in g.blobs(r)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-af", "highpass=f=65,loudnorm=I=-17:TP=-1.5:LRA=11", "-ar", "24000", "-ac", "1", "-b:a", "96k", str(W / f"{v}.mp3")], check=True); print(v, round(len(g.sound(W / f"{v}.mp3")) / g.SR, 1), "s", flush=True)
