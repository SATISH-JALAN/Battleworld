"""Records the narrator with Google's Gemini voices: one long take for each story, so it sounds like one person telling it,
then listens to it, checks every word, and cuts it into one small file for each line. The app plays a recording only when its words match exactly.

python scripts/voice/google.py                      what is missing. Sends nothing
python scripts/voice/google.py record [story ...]   records what is missing (again=1 records everything again)
python scripts/voice/google.py cut    [take=name]   cuts the saved takes once more. Sends nothing
python scripts/voice/google.py fit                  how the voice fits the filmed pictures. Sends nothing

The key is read from the file named in GEMINI_KEY_FILE, which must lie outside this project. It is sent only to Google and never printed.
How the voice should sound is in style.json. Only our own story lines are sent.
"""
import base64, difflib, hashlib, http.client, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "public/assets/voice"; LIST = OUT / "voices.json"; TAKES = ROOT / "scripts/voice/takes"
EAR = os.environ.get("EAR", "gemini-3.5-transcribe"); STYLE = json.loads((ROOT / "scripts/voice/style.json").read_text(encoding="utf8")); VOICE, MODEL, SR, MOST = os.environ.get("VOICE") or STYLE["voice"], os.environ.get("MODEL") or STYLE["model"], 24000, 45


def key(say):  # the same as lineKey in src/story/script.ts
    a = 0x811C9DC5
    for c in say: a = ((a ^ ord(c)) * 0x01000193) & 0xFFFFFFFF
    return f"{a:08x}"


def name(say): return hashlib.sha1(f"{MODEL}|{VOICE}|{say}".encode()).hexdigest()[:12] + ".mp3"


def stories(words): return words or [*sorted(f.stem for f in (ROOT / "stories").glob("*.json")), "path"]


def lines(story):
    if story == "path":  # the sentences that lead from one story to the next
        steps = json.loads((ROOT / "stories/path/path.json").read_text(encoding="utf8"))["steps"]
        return [dict(say=x["say"], style=STYLE["way"], shot=f"way/{s['id']}") for s in steps for x in (s, s.get("after")) if x]
    d = json.loads((ROOT / f"stories/{story}.json").read_text(encoding="utf8")); out = []
    for c in d["chapters"]:
        mood = STYLE["moods"].get(f"{story}/{c.get('moment')}") or STYLE["moods"].get(f"{story}/{c.get('title')}") or STYLE["ending" if c.get("ending") else "teller"]
        out += [dict(say=l["say"], style=STYLE.get(l.get("voice")) or STYLE["moods"].get(f"{story}/{c.get('moment')}/{s['id']}", mood), shot=f"{c.get('moment')}/{s['id']}") for s in c["shots"] for l in s["lines"]]
    return out


def call(path, body):
    k = Path(os.environ["GEMINI_KEY_FILE"]).read_text(encoding="utf-8-sig").strip()
    q = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/" + path, data=json.dumps(body).encode(), headers={"x-goog-api-key": k, "Content-Type": "application/json"})
    for turn in range(3):
        try: return json.loads(urllib.request.urlopen(q, timeout=110).read())
        except urllib.error.HTTPError as e:
            if e.code >= 500 and turn < 2: time.sleep(4); continue
            sys.exit(f"Google said {e.code}: " + e.read().decode("utf8", "replace").replace(k, "[key]")[:600])
        except (OSError, http.client.HTTPException) as e:
            if turn == 2: sys.exit(f"No answer from Google: {type(e).__name__}")
            time.sleep(4)


def sound(f, rate=SR): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "1", "-ar", str(rate), "-"], capture_output=True, check=True).stdout, "<f4").astype(np.float64)


def save(f, x, *how): subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", *how, str(f)], input=x.astype("<f4").tobytes(), check=True)


def blobs(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "data" and isinstance(v, str) and len(v) > 2000: yield v
            else: yield from blobs(v)
    elif isinstance(o, list):
        for v in o: yield from blobs(v)


plain = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower().replace("-", " ")).split()


def words_in(f):
    """Every word Google hears in a take, with the second it starts and ends."""
    mp3 = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-b:a", "48k", "-f", "mp3", "-"], capture_output=True, check=True).stdout
    r = call(f"models/{EAR}:generateContent", {"contents": [{"parts": [{"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode(mp3).decode()}}]}], "generationConfig": {"audioTranscriptionConfig": {"wordTimestamp": True}}})
    found = []
    def look(o):
        if isinstance(o, dict):
            if "word" in o and "startOffset" in o: found.append((o["word"], float(o["startOffset"][:-1]), float(o["endOffset"][:-1])))
            else: [look(v) for v in o.values()]
        elif isinstance(o, list): [look(v) for v in o]
    look(r); return found


def cut(x, L, heard):
    """Cuts between the last word of a line and the first of the next, where it is quietest. Says which words were heard differently."""
    script = [(w, i) for i, l in enumerate(L) for w in plain(l["say"])]; ear = [(q, a, b) for w, a, b in heard for q in plain(w)]; first, last, hit = {}, {}, [0] * len(L)
    for a, b, n in difflib.SequenceMatcher(None, [w for w, _ in script], [w for w, *_ in ear], autojunk=False).get_matching_blocks():
        for k in range(n): i = script[a + k][1]; first.setdefault(i, ear[b + k][1]); last[i] = ear[b + k][2]; hit[i] += 1
    for i in range(1, len(L)): first[i] = max(first.get(i, 0), last.get(i - 1, 0))  # now and then a word comes back with no time, or with 0
    for i, l in enumerate(L):
        if hit[i] < len(plain(l["say"])): print(f"  heard {hit[i]} of {len(plain(l['say']))} words: {l['say']}\n    as: {' '.join(w for w, a, b in heard if first.get(i, 0) - .6 <= a <= last.get(i, 0) + .6)}")
    h = SR // 100; e = np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1)); e = np.convolve(e, np.ones(9) / 9, "same"); th = max(.003, np.percentile(e, 90) * .05); marks = [0]
    for i in range(1, len(L)):
        a, b = sorted((int((last[i - 1] - .15) * 100), int((first[i] + .15) * 100))); b = max(b, a + 12); marks.append(a + int(np.argmin(e[a:b])))
    marks.append(len(e))
    for a, b in zip(marks, marks[1:]):
        on = a + np.flatnonzero(e[a:b] > th); s, t = max(a, on[0] - 6), min(b, on[-1] + 18); y = x[s * h:t * h].copy(); r = int(.02 * SR); y[:r] *= np.linspace(0, 1, r); y[-r * 4:] *= np.linspace(1, 0, r * 4); yield y


def write():
    L = {l["say"] for s in stories([]) for l in lines(s)}; now = {key(s): name(s) for s in sorted(L) if (OUT / name(s)).exists()}
    LIST.write_text(json.dumps({"voice": VOICE, "lines": now}, indent=1) + "\n", encoding="utf8"); return now


def record(words, again, recut=False, only=""):
    """Short stories share a take, because Google counts takes, not words: the free level allowed 10 a day (27 December 2026)."""
    OUT.mkdir(parents=True, exist_ok=True); TAKES.mkdir(exist_ok=True)
    if recut: jobs = [(f, json.loads(f.with_suffix(".json").read_text(encoding="utf8"))) for f in sorted(TAKES.glob(f"{MODEL}_{VOICE}_{only}*.wav")) if f.with_suffix(".json").exists()]
    else:
        jobs, now = [], []
        for story in stories(words):
            L = [dict(l, story=story) for l in lines(story) if again or not (OUT / name(l["say"])).exists()]
            if now and len(now) + len(L) > MOST: jobs.append(now); now = []
            now += L
        jobs = [(TAKES / f"{MODEL}_{VOICE}_{key(''.join(l['say'] for l in L))}.wav", dict(lines=L)) for L in [*jobs, now] if L]
    for f, job in jobs:
        L = job["lines"]
        if not f.exists():
            r = call("interactions", {"model": MODEL, "input": [{"type": "user_input", "content": [{"type": "text", "text": l["say"], "annotations": [{"type": "speech_metadata", "style": l["style"]}]} for l in L]}], "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": VOICE}]}})
            f.write_bytes(b"".join(base64.b64decode(b) for b in blobs(r)))
        if "heard" not in job: job["heard"] = words_in(f); f.with_suffix(".json").write_text(json.dumps(job, ensure_ascii=False), encoding="utf8")
        even = TAKES / f"even_{f.stem}.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-af", "highpass=f=65,loudnorm=I=-17:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "1", str(even)], check=True); x = sound(even); even.unlink()
        for l, y in zip(L, cut(x, L, job["heard"])): save(OUT / name(l["say"]), y, "-c:a", "libmp3lame", "-b:a", "64k"); print(f"{l['story']} {len(y) / SR:5.2f} s {len(l['say'].split()) / (len(y) / SR):4.1f} words/s | {l['say'][:70]}", flush=True)
        write()


def fit():
    for story in stories([]):
        f = ROOT / f"public/assets/film/{story}/clips.json"
        if not f.exists(): continue
        clips, shots = json.loads(f.read_text(encoding="utf8")), {}
        for l in lines(story): shots.setdefault(l["shot"], []).append(l["say"])
        for s, L in shots.items():
            if s not in clips or not all((OUT / name(x)).exists() for x in L): continue
            need = sum(len(sound(OUT / name(x))) / SR for x in L) + .375 * (len(L) - 1) + .75; has = clips[s]["secs"]
            print(f"{story} {s:24s} voice {need:5.1f} s, picture {has:5.1f} s", "  LONGER" if need > has + 1 else "")


if __name__ == "__main__":
    what, words = (sys.argv[1:2] or ["list"])[0], [w for w in sys.argv[2:] if "=" not in w]
    if what == "record": record(words, "again=1" in sys.argv)
    elif what == "cut": record(words, False, True, next((w[5:] for w in sys.argv if w.startswith("take=")), ""))
    elif what == "fit": fit()
    else:
        for s in stories([]): L = lines(s); todo = [l["say"] for l in L if not (OUT / name(l["say"])).exists()]; print(f"{s}: {len(L)} lines, {len(todo)} to record, {sum(map(len, todo))} characters")
