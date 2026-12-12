#!/usr/bin/env python3
"""Ava-82M v0.2 (xmanii/Ava-82M, Apache-2.0; a Persian fine-tune of Kokoro-82M on Mana-TTS, CC0). CPU.
make_ava.py <workdir> <id> [speed] [pause]   Needs the ava_tts wheel from the model repo (torch 2.6, a pinned Kokoro fork)."""
import sys, json, os
import numpy as np, soundfile as sf
from ava_tts import Ava
W, vid = sys.argv[1:3]; speed = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0; pause = float(sys.argv[4]) if len(sys.argv) > 4 else 0.4
tts = Ava.from_pretrained(os.environ.get("AVA_REPO", "xmanii/Ava-82M"))
sents = json.load(open(W + "/sentences.json", encoding="utf-8")); parts = []; os.makedirs(f"{W}/{vid}", exist_ok=True)
for i, s in enumerate(sents):
    p = f"{W}/{vid}/_s{i}.wav"; tts.save(s, p, speed=speed); a, sr = sf.read(p, dtype="float32"); os.remove(p)
    parts += [a, np.zeros(int(sr * pause), "float32")]
a = np.concatenate(parts[:-1]); sf.write(f"{W}/{vid}/scene1.wav", a, sr)
json.dump({"model": "Ava-82M v0.2", "speed": speed, "pause": pause, "audio_s": round(len(a) / sr, 1)}, open(f"{W}/{vid}/meta.json", "w"))
print(vid, "%.1f s" % (len(a) / sr))
