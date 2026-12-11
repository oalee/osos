#!/usr/bin/env python3
"""Run inside the osos-tts image. Make one WAV per scene and durations.json.
Usage: tts.py <scenes.json> <outdir> <engine:piper|kokoro> <voice>
Models are read from /cache/models (mount osos-video-cache)."""
import json, sys, time, wave, os
sc, outdir, engine, voice = sys.argv[1:5]
# optional 5th arg: JSON {written: spoken} respellings, applied to the TTS input only (script and captions stay correct)
PR = json.load(open(sys.argv[5], encoding='utf-8')) if len(sys.argv) > 5 else {}
def speak(t):
    for a, b in PR.items(): t = t.replace(a, b)
    return t
data = json.load(open(sc, encoding="utf-8"))
os.makedirs(outdir, exist_ok=True)
M = "/cache/models"
t0 = time.time()
durs = {}
if engine == "piper":
    from piper import PiperVoice
    v = PiperVoice.load(f"{M}/{voice}.onnx")
    def synth(text, path):
        with wave.open(path, "wb") as w:
            v.synthesize_wav(text, w)
else:
    import soundfile as sf
    from kokoro_onnx import Kokoro
    k = Kokoro(f"{M}/kokoro-v1.0.onnx", f"{M}/voices-v1.0.bin")
    def synth(text, path):
        s, sr = k.create(text, voice=voice, speed=float(os.environ.get("SPEED", 1.0)), lang="en-us" if not voice.startswith("b") else "en-gb")
        sf.write(path, s, sr)
for s in data["scenes"]:
    p = f"{outdir}/scene{s['n']}.wav"
    synth(speak(s["narration"]), p)
    with wave.open(p) as w:
        durs[s["n"]] = w.getnframes() / w.getframerate()
json.dump({"engine": engine, "voice": voice, "durations": durs, "synth_seconds": round(time.time() - t0, 1)},
          open(f"{outdir}/durations.json", "w"), indent=1)
print(engine, voice, "total audio %.1fs, synth %.1fs" % (sum(durs.values()), time.time() - t0))
