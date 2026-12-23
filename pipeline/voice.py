"""Records every story on the site in a newsreader's voice, for the Listen buttons (site/listen.js).

    python pipeline/voice.py record --minutes 40   # records stories that have no audio yet, newest first, into audio/
    python pipeline/voice.py index                 # copies the audio of the stories now on the site to site/audio/ with index.json

.github/workflows/voice.yml runs "record" after each publish; hourly.yml runs "index" just before the site goes live. The audio is
never committed: it is kept in the GitHub Actions cache, and if that is lost it is simply recorded again. A story without audio, or
in a language the voice does not speak, is read by the reader's own phone instead.

The voice is Supertonic 3 (Supertone Inc.; code MIT, model OpenRAIL-M, commercial use allowed), run on the GitHub runner through
sherpa-onnx, so there is no key and no cost per story. spoken.py writes out numbers, times and short forms first.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spoken import spoken

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "audio")
OUT = os.path.join(ROOT, "site", "audio")
MODELS = os.path.join(ROOT, ".voice-model")
MODEL = "sherpa-onnx-supertonic-3-tts-int8-2026-05-11"
MODEL_URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/{MODEL}.tar.bz2"
MODEL_SHA256 = "82fa96f91c4ef8abaae3a14a3f4153facf88bed821d1f7331cec2700f432c427"

# Changing any of these records every story again. Speakers 0-4 are women, 5-9 men.
SPEAKER = 0
SPEED = 1.0
STEPS = 8      # more is smoother and slower
PAUSE = {"title": 0.7, "para": 0.55, "line": 0.28}  # seconds of silence after each
RATE = 44100
SITE_LIMIT_MB = 900  # GitHub Pages allows 1 GB for the whole site; the oldest stories go without a recording rather than pass this


def story_text(s, lang):
    v = s.get("hi") if lang == "hi" else s
    return [v["h"], v["d"], *v["b"]] if v and v.get("h") and v.get("b") else None


def lines(paras, lang):
    """[(line to say, pause after it, belongs to headline or summary)]"""
    out = []
    for i, p in enumerate(paras):
        said = [x.strip() for x in re.split(r"(?<=[।!?])\s+|(?<=[^\s.]{2}\.)\s+", spoken(p, lang)) if re.search(r"\w", x)]
        for j, x in enumerate(said):
            if x[-1] not in "।.!?":
                x = x.rstrip(",;:") + ("।" if lang == "hi" else ".")
            out.append((x, PAUSE["line"] if j < len(said) - 1 else PAUSE["title" if i < 2 else "para"], i < 2))
    return out


def jobs(stories):
    """Every recording the site should have, newest story first, Hindi before English: (file name, id, language, lines)."""
    out = []
    for lang in ("hi", "en"):
        for s in sorted(stories, key=lambda s: s["ts"], reverse=True):
            paras = story_text(s, lang)
            if paras:
                said = lines(paras, lang)
                tag = hashlib.md5(json.dumps([said, SPEAKER, SPEED, STEPS, MODEL], ensure_ascii=False).encode()).hexdigest()[:8]
                out.append((f"{s['id']}.{lang}.{tag}.mp3", s["id"], lang, said))
    return out


def load_meta():
    """file name -> [seconds of headline and summary, seconds in all], for files that are really there"""
    path = os.path.join(AUDIO, "meta.json")
    meta = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    return {f: m for f, m in meta.items() if os.path.exists(os.path.join(AUDIO, f))}


def get_model():
    path = os.path.join(MODELS, MODEL)
    if os.path.exists(os.path.join(path, "voice.bin")):
        return
    os.makedirs(MODELS, exist_ok=True)
    pack = path + ".tar.bz2"
    urllib.request.urlretrieve(MODEL_URL, pack)
    if hashlib.sha256(open(pack, "rb").read()).hexdigest() != MODEL_SHA256:
        os.remove(pack)
        raise RuntimeError("The voice model's checksum does not match")
    with tarfile.open(pack) as t:
        t.extractall(MODELS, filter="data")
    os.remove(pack)


_tts = None


def say(text):
    global _tts
    import numpy as np
    import sherpa_onnx as so
    if _tts is None:
        d = os.path.join(MODELS, MODEL)
        p = lambda n: os.path.join(d, n)
        _tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(num_threads=1, supertonic=so.OfflineTtsSupertonicModelConfig(
            p("duration_predictor.int8.onnx"), p("text_encoder.int8.onnx"), p("vector_estimator.int8.onnx"), p("vocoder.int8.onnx"),
            p("tts.json"), p("unicode_indexer.bin"), p("voice.bin")))))
        if _tts.sample_rate != RATE:
            raise RuntimeError(f"Voice model speaks at {_tts.sample_rate} Hz, not {RATE}")
    g = so.GenerationConfig()
    # English is also read with the Hindi setting: it says Indian names properly ("Prayagraj", "Akhilesh").
    g.sid, g.speed, g.num_steps, g.extra = SPEAKER, SPEED, STEPS, {"lang": "hi"}
    a = np.asarray(_tts.generate(text, g).samples, dtype=np.float32)
    if len(a) < RATE * 0.02 * len(text) or np.abs(a).max() < 0.02:
        raise RuntimeError(f"No proper sound for: {text[:80]}")
    loud = np.flatnonzero(np.abs(a) > 0.01)
    return a[max(0, loud[0] - RATE // 50): loud[-1] + RATE // 12]


def record(name, said):
    import numpy as np
    parts, intro = [], 0
    for text, pause, top in said:
        parts += [say(text), np.zeros(int(RATE * pause), np.float32)]
        if top:
            intro += len(parts[-1]) + len(parts[-2])
    a = np.concatenate(parts)
    tmp = os.path.join(AUDIO, name + ".part")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-af", "loudnorm=I=-17:TP=-1.5",
                    "-ar", "24000", "-c:a", "libmp3lame", "-b:a", "32k", "-f", "mp3", tmp], input=a.tobytes(), check=True)
    os.replace(tmp, os.path.join(AUDIO, name))
    return [round(intro / RATE, 1), round(len(a) / RATE, 1)]


def save_meta(meta):
    json.dump(meta, open(os.path.join(AUDIO, "meta.json"), "w", encoding="utf-8"))


def cmd_record(stories, minutes, limit):
    start = time.time()
    os.makedirs(AUDIO, exist_ok=True)
    wanted = jobs(stories)
    meta = load_meta()
    todo = [j for j in wanted if j[0] not in meta]
    keep = {j[0] for j in wanted}
    for f in os.listdir(AUDIO):  # audio of stories that left the site or were rewritten
        if f != "meta.json" and f not in keep:
            os.remove(os.path.join(AUDIO, f))
    meta = {f: m for f, m in meta.items() if f in keep}
    done = failed = 0
    if todo:
        get_model()
        queue, running = iter(todo[:limit] if limit else todo), {}
        with ProcessPoolExecutor(os.cpu_count()) as pool:
            while True:
                while len(running) < os.cpu_count() and time.time() - start < minutes * 60 and (j := next(queue, None)):
                    running[pool.submit(record, j[0], j[3])] = j
                if not running:
                    break
                f = next(as_completed(running))
                j = running.pop(f)
                try:
                    meta[j[0]] = f.result()
                    done += 1
                    save_meta(meta)
                except Exception as e:
                    failed += 1
                    print(f"::warning::No audio for {j[1]} ({j[2]}): {e}")
    save_meta(meta)
    print(f"Recorded {done}, failed {failed}, still to do {len(todo) - done - failed}, kept {len(meta)}, {time.time() - start:.0f}s")
    if os.environ.get("GITHUB_OUTPUT"):
        open(os.environ["GITHUB_OUTPUT"], "a").write(f"new={done}\n")
    if failed and not done:
        sys.exit(1)


def cmd_index(stories):
    meta = load_meta()
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    index, skipped = {}, 0
    room = SITE_LIMIT_MB * 10**6 - sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(os.path.dirname(OUT)) for f in fs)
    for name, sid, lang, _ in jobs(stories):
        if name in meta:
            room -= os.path.getsize(os.path.join(AUDIO, name))
            if room < 0:
                skipped += 1
                continue
            shutil.copy(os.path.join(AUDIO, name), OUT)
            index.setdefault(sid, {})[lang] = [name, *meta[name]]
    json.dump(index, open(os.path.join(OUT, "index.json"), "w", encoding="utf-8"), separators=(",", ":"))
    print(f"{sum(map(len, index.values()))} recordings for {len(index)} of {len(stories)} stories")
    if skipped:
        print(f"::warning::The site is close to GitHub Pages' 1 GB limit: {skipped} recordings left out")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["record", "index"])
    ap.add_argument("--minutes", type=float, default=40, help="start no new recording after this long")
    ap.add_argument("--limit", type=int, default=0, help="record at most this many")
    a = ap.parse_args()
    stories = json.load(open(os.path.join(ROOT, "data", "stories.json"), encoding="utf-8"))
    cmd_record(stories, a.minutes, a.limit) if a.what == "record" else cmd_index(stories)
