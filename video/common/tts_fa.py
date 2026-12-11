#!/usr/bin/env python3
"""Run inside osos-tts. Persian narration with Piper-format voices -> one WAV per scene + durations.json.
Usage: tts_fa.py <scenes.json> <outdir> <voice-file-stem> [speaker-id]   (models in /cache/models)
Env: PRON=<json file in common/> (respelling and vowel marks for the voice only), LS=<length_scale, 0.8 = 25% faster>, ZW=keep|space|strip (what to do with ZWNJ in the TTS input, default space: marginally lower CER in the test), SAMPLE=<seconds> (only scene 1, whole
sentences until that many seconds, write sample.wav)."""
import json, sys, os, re, time, wave
sys.path.insert(0, os.path.dirname(__file__))
import fa_text
from piper import PiperVoice, SynthesisConfig
sc, outdir, voice = sys.argv[1:4]
spk = int(sys.argv[4]) if len(sys.argv) > 4 else None
ZW = os.environ.get("ZW", "space"); SAMPLE = float(os.environ.get("SAMPLE", 0))
pron = json.load(open(os.path.join(os.path.dirname(__file__), os.environ.get("PRON", "pronounce-fa.json")), encoding="utf-8"))
LS = float(os.environ.get("LS", 1.0))  # Piper length_scale: below 1 = faster speech
def speak(t):
    t = fa_text.speech(t, pron)
    return t.replace("‌", {"keep": "‌", "space": " ", "strip": ""}[ZW])
data = json.load(open(sc, encoding="utf-8"))
os.makedirs(outdir, exist_ok=True)
v = PiperVoice.load(f"/cache/models/{voice}.onnx")
cfg = SynthesisConfig(speaker_id=spk, length_scale=LS) if spk is not None else SynthesisConfig(length_scale=LS)
def synth(text, path):
    with wave.open(path, "wb") as w: v.synthesize_wav(text, w, syn_config=cfg)
def dur(p):
    with wave.open(p) as w: return w.getnframes() / w.getframerate()
t0 = time.time(); durs = {}
if SAMPLE:
    sents = [x for x in re.split(r"(?<=[.؟!])\s+", data["scenes"][0]["narration"]) if x]
    tot, parts = 0, []
    for i, x in enumerate(sents):
        p = f"{outdir}/_s{i}.wav"; synth(speak(x), p); tot += dur(p); parts.append(p)
        if tot >= SAMPLE: break
    import numpy as np, soundfile as sf
    a = np.concatenate([np.concatenate([sf.read(p, dtype="float32")[0], np.zeros(int(22050 * .25), "float32")]) for p in parts])
    sf.write(f"{outdir}/sample.wav", a, 22050)
    for p in parts: os.remove(p)
    open(f"{outdir}/sample.txt", "w", encoding="utf-8").write(" ".join(sents[:len(parts)]))
    print(voice, spk, "sample %.1fs (%d sentences), synth %.1fs" % (len(a) / 22050, len(parts), time.time() - t0)); sys.exit()
for s in data["scenes"]:
    p = f"{outdir}/scene{s['n']}.wav"; synth(speak(s["narration"]), p); durs[s["n"]] = dur(p)
open(f"{outdir}/ref.txt", "w", encoding="utf-8").write("\n".join(speak(s["narration"]) for s in data["scenes"]))
json.dump({"engine": "piper-fa", "voice": voice, "speaker": spk, "durations": durs, "synth_seconds": round(time.time() - t0, 1)},
          open(f"{outdir}/durations.json", "w"), indent=1)
print(voice, spk, "total audio %.1fs, synth %.1fs" % (sum(durs.values()), time.time() - t0))
