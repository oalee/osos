#!/usr/bin/env python3
"""Run inside osos-tts. Piper variants of the audition text, one sentence at a time with a pause between sentences.
make_piper.py <workdir> ; reads <workdir>/sentences.json and variants below; writes <workdir>/<id>/scene1.wav
noise_scale = how much the melody varies from take to take (Piper default for these voices 0.667); noise_w_scale = how much the length of
each sound varies (default 0.8); length_scale = pace (below 1 is faster); pause = silence between sentences in seconds."""
import json, sys, os, wave, io
import numpy as np, soundfile as sf
sys.path.insert(0, "/work/common")
import fa_text
from piper import PiperVoice, SynthesisConfig
W = sys.argv[1]
pron = json.load(open("/work/common/pronounce-fa.json", encoding="utf-8"))
sents = [fa_text.speech(s, pron).replace("‌", " ") for s in json.load(open(W + "/sentences.json", encoding="utf-8"))]
V = [  # id, model, speaker, length_scale, noise_scale, noise_w_scale, pause
 ("piper-ganji_adabi-now",     "fa_IR-ganji_adabi-medium", None, 0.80, None, None, 0.0),   # what the video uses today (whole scene in one call, no pauses)
 ("piper-ganji_adabi-lively",  "fa_IR-ganji_adabi-medium", None, 0.85, 0.90, 1.00, 0.40),
 ("piper-ganji_adabi-livelier","fa_IR-ganji_adabi-medium", None, 0.82, 1.10, 1.10, 0.40),
 ("piper-ganji_adabi-pauses",  "fa_IR-ganji_adabi-medium", None, 0.80, None, None, 0.40),   # today's settings, only the pauses added
 ("piper-ganji-pauses",        "fa_IR-ganji-medium",       None, 0.85, None, None, 0.40),
 ("piper-alifthi2-pauses",     "fa_IR-alifthi-medium",     2,    0.90, None, None, 0.40),
 ("piper-ganji-lively",        "fa_IR-ganji-medium",       None, 0.90, 0.90, 1.00, 0.40),
 ("piper-alifthi2-lively",     "fa_IR-alifthi-medium",     2,    0.95, 0.90, 1.00, 0.40),
]
only = sys.argv[2:]
for vid, model, spk, ls, ns, nw, pause in V:
    if only and vid not in only: continue
    v = PiperVoice.load(f"/cache/models/{model}.onnx"); sr = v.config.sample_rate
    cfg = SynthesisConfig(speaker_id=spk, length_scale=ls, noise_scale=ns, noise_w_scale=nw)
    def one(text):
        b = io.BytesIO()
        with wave.open(b, "wb") as w: v.synthesize_wav(text, w, syn_config=cfg)
        b.seek(0); return sf.read(b, dtype="float32")[0]
    np.random.seed(7)
    parts = [one(" ".join(sents))] if pause == 0 else [x for s in sents for x in (one(s), np.zeros(int(sr * pause), "float32"))][:-1]
    a = np.concatenate(parts); os.makedirs(f"{W}/{vid}", exist_ok=True); sf.write(f"{W}/{vid}/scene1.wav", a, sr)
    json.dump({"model": model, "speaker": spk, "length_scale": ls, "noise_scale": ns, "noise_w_scale": nw, "pause": pause, "audio_s": round(len(a) / sr, 1)}, open(f"{W}/{vid}/meta.json", "w"))
    print(vid, "%.1f s" % (len(a) / sr))
