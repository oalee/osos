#!/usr/bin/env python3
"""Run inside osos-tts. Farsi: faster-whisper word times per scene (for caption timing) + WER/CER against the spoken text.
Usage: align_fa.py <scenes.json> <voicedir> [model=medium]   -> <voicedir>/words.json"""
import json, sys, os, time
sys.path.insert(0, os.path.dirname(__file__))
import soundfile as sf, numpy as np, fa_text
from fa_text import norm, ed
from faster_whisper import WhisperModel
sc, d = sys.argv[1:3]; mod = sys.argv[3] if len(sys.argv) > 3 else "medium"
pron = json.load(open(os.path.join(os.path.dirname(__file__), "pronounce-fa.json"), encoding="utf-8"))
data = json.load(open(sc, encoding="utf-8"))
m = WhisperModel(mod, device="cpu", compute_type="int8", download_root="/cache/hf" if mod == "small" else "/cache/hf2")
t0 = time.time(); out = {}; ew = nw = ec = nc = 0
for s in data["scenes"]:
    a, sr = sf.read(f"{d}/scene{s['n']}.wav", dtype="float32")
    if a.ndim > 1: a = a.mean(1)
    a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * 16000 / sr)), np.arange(len(a)), a).astype("float32")
    segs, _ = m.transcribe(a, language="fa", word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for g in segs for w in g.words]
    R, H = norm(fa_text.speech(s["narration"], pron)), norm(" ".join(w["w"] for w in words))
    rc, hc = list("".join(R)), list("".join(H)); a_, b_ = ed(R, H), ed(rc, hc)
    ew += a_; nw += len(R); ec += b_; nc += len(rc)
    out[s["n"]] = {"words": words, "wer": round(a_ / max(1, len(R)), 3), "cer": round(b_ / max(1, len(rc)), 3), "heard": " ".join(w["w"] for w in words)}
json.dump({"model": mod, "scenes": out, "wer_total": round(ew / nw, 3), "cer_total": round(ec / nc, 3), "seconds": round(time.time() - t0, 1)},
          open(f"{d}/words.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(d, mod, "WER %.1f%% CER %.1f%%" % (100 * ew / nw, 100 * ec / nc), "%.0fs" % (time.time() - t0))
