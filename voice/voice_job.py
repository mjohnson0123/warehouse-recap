"""Runs inside GitHub Actions: turns each voice/requests/<id>.json into WAV clips
under voice/out/<id>/ using OpenAI text-to-speech. Needs the OPENAI_API_KEY secret."""
import json, os, sys, time, wave, glob, urllib.request, urllib.error

KEY = os.environ.get("OPENAI_API_KEY")
if not KEY:
    sys.exit("OPENAI_API_KEY secret is not set")

def speak(text, cfg):
    body = json.dumps({"model": cfg["model"], "voice": cfg["voice"], "input": text,
                       "instructions": cfg["instructions"], "response_format": "pcm"}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/audio/speech", data=body,
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}"
        except Exception as e:  # network hiccup
            err = repr(e)
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(err)

for path in sorted(glob.glob("voice/requests/*.json")):
    rid = os.path.splitext(os.path.basename(path))[0]
    out = f"voice/out/{rid}"
    if os.path.exists(f"{out}/manifest.json"):
        continue
    os.makedirs(out, exist_ok=True)
    cfg = json.load(open(path))
    clips, status = [], "ok"
    try:
        for i, line in enumerate(cfg["lines"]):
            pcm = speak(line, cfg)
            name = f"line_{i:02d}.wav"
            with wave.open(f"{out}/{name}", "wb") as w:  # PCM: 24 kHz, 16-bit, mono
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
            clips.append({"index": i, "file": name, "seconds": round(len(pcm) / 48000, 3)})
            print(f"{rid}: line {i} done ({clips[-1]['seconds']}s)")
    except Exception as e:
        status = f"error: {e}"
        print(status)
    json.dump({"id": rid, "status": status, "voice": cfg["voice"], "model": cfg["model"], "clips": clips},
              open(f"{out}/manifest.json", "w"), indent=2)
