#!/usr/bin/env python3
"""Run inside osos-tts. Short Persian phrases (names, numbers) with one Piper-format voice -> WAV per phrase.
Usage: phrases_fa.py <phrases.json> <outdir> <voice-stem> [speaker-id]   phrases.json = [{"id":..,"text":..}]; digits become words, names respelled like the video."""
import json, sys, os, wave
sys.path.insert(0, os.path.dirname(__file__))
import fa_text
from piper import PiperVoice, SynthesisConfig
ph, outdir, voice = sys.argv[1:4]; spk = int(sys.argv[4]) if len(sys.argv) > 4 else None
pron = json.load(open(os.path.join(os.path.dirname(__file__), "pronounce-fa.json"), encoding="utf-8"))
os.makedirs(outdir, exist_ok=True)
v = PiperVoice.load(f"/cache/models/{voice}.onnx"); cfg = SynthesisConfig(speaker_id=spk) if spk is not None else None
for p in json.load(open(ph, encoding="utf-8")):
    t = fa_text.speech(p["text"].replace("_", "‌"), pron).replace("‌", " ")
    with wave.open(f"{outdir}/{p['id']}.wav", "wb") as w: v.synthesize_wav(t, w, syn_config=cfg)
print(voice, spk, "ok")
