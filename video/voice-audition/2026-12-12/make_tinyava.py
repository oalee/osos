#!/usr/bin/env python3
"""tiny-ava v2, voice "mana" (CC-BY-4.0; trained on Mana-TTS, CC0), with the persian-g2p-tiny front end (MIT), as packaged in
karim23657/persian-g2p-tts (code Apache-2.0; its G2P files need transformers 5). CPU. make_tinyava.py <repo dir of karim23657/persian-g2p-tts> <workdir> <id> [speed] [pitch_range] [pause]
Needs torch, transformers, onnxruntime, soundfile (not in osos-tts: installed with pip --target for the audition)."""
import sys, json, os, re
from unittest import mock
import numpy as np, soundfile as sf
repo, W, vid = sys.argv[1:4]
speed = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0; prange = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0; pause = float(sys.argv[6]) if len(sys.argv) > 6 else 0.4
sys.modules["gradio"] = mock.MagicMock()                   # the demo builds a gradio page on import; only its synthesize path is used here
sys.path.insert(0, repo); sys.path.insert(0, repo + "/src")
from demo import app
from transformers import AutoTokenizer, T5ForConditionalGeneration
# the tokenizer config was written by a newer transformers (extra_special_tokens as a list); override it so 4.5x can load it
app._g2p_tok = AutoTokenizer.from_pretrained(str(app.TINY_DIR), extra_special_tokens={})
app._g2p_model = T5ForConditionalGeneration.from_pretrained(str(app.TINY_DIR)).eval()
app._ensure_models("CPU")
sents = [s.replace("‌", " ") if os.environ.get("ZW") == "space" else s for s in json.load(open(W + "/sentences.json", encoding="utf-8"))]
parts = []
for s in sents:
    # the G2P drops punctuation and can repeat a phrase in a long sentence: phonemize clause by clause and put the marks back
    bits = re.split(r"([،:؛.؟!])", s)
    ph = " ".join(app._phonemize(c.strip(), "cpu") + m for c, m in zip(bits[0::2], bits[1::2] + [""]) if c.strip())
    ids, stress, _ = app._ava_fe.build(ph); print(s, "->", ph)
    audio, _ = app._ava_sess.run(None, {"tokens": np.array([ids], dtype=np.int64), "stress": np.array([stress], dtype=np.int64),
        "voice": np.array([app.VOICE_IDS["mana"]], dtype=np.int64), "speed": np.array([speed], dtype=np.float32),
        "pitch_shift": np.array([0.0], dtype=np.float32), "pitch_range": np.array([prange], dtype=np.float32)})
    parts += [np.asarray(audio[0], dtype=np.float32), np.zeros(int(24000 * pause), "float32")]
a = np.concatenate(parts[:-1]); a = a * min(1.0, 0.95 / max(1e-6, float(np.abs(a).max())))
os.makedirs(f"{W}/{vid}", exist_ok=True); sf.write(f"{W}/{vid}/scene1.wav", a, 24000)
json.dump({"model": "tiny-ava v2, voice mana", "speed": speed, "pitch_range": prange, "pause": pause, "audio_s": round(len(a) / 24000, 1)}, open(f"{W}/{vid}/meta.json", "w"))
print(vid, "%.1f s" % (len(a) / 24000))
