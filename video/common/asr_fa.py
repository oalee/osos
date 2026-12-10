#!/usr/bin/env python3
"""Run inside osos-tts. Persian speech check: faster-whisper transcribes WAVs, report CER/WER against the spoken text.
Usage: asr_fa.py <model small|medium> <ref.txt> <wav> [<ref.txt> <wav> ...]     (text refs are the SPEECH text, digits already words)"""
import sys, re, time, os, json
sys.path.insert(0, os.path.dirname(__file__))
import soundfile as sf, numpy as np, fa_text
from faster_whisper import WhisperModel
from fa_text import norm, ed
m = WhisperModel(sys.argv[1], device="cpu", compute_type="int8", download_root="/cache/hf" if sys.argv[1] == "small" else "/cache/hf2")
a = sys.argv[2:]; res = []
for ref, wav in zip(a[0::2], a[1::2]):
    t0 = time.time(); x, sr = sf.read(wav, dtype="float32")
    if x.ndim > 1: x = x.mean(1)
    x = np.interp(np.linspace(0, len(x) - 1, int(len(x) * 16000 / sr)), np.arange(len(x)), x).astype("float32")
    segs, _ = m.transcribe(x, language="fa", beam_size=5, condition_on_previous_text=False)
    hyp_t = " ".join(g.text.strip() for g in segs)
    R, H = norm(open(ref, encoding="utf-8").read()), norm(hyp_t)
    wer = ed(R, H) / max(1, len(R)); rc, hc = list("".join(R)), list("".join(H)); cer = ed(rc, hc) / max(1, len(rc))
    r = {"wav": wav, "model": sys.argv[1], "WER": round(wer, 3), "CER": round(cer, 3), "asr_s": round(time.time() - t0, 1), "audio_s": round(len(x) / 16000, 1), "heard": hyp_t}
    print(json.dumps(r, ensure_ascii=False)); res.append(r)
