#!/usr/bin/env python3
"""Chatterbox Multilingual (ResembleAI, MIT) with the Persian T3 weights of amirzandi/Chatterbox-Persian-TTS (MIT), built-in default voice
(no reference clip, so nobody's voice is cloned). CPU. make_chatterbox.py <t3_persian_v1.safetensors> <workdir> <id> [exaggeration] [pause]
DID NOT WORK on 2026-12-12: with chatterbox-tts from PyPI the speech decoder stopped with "IndexError: index out of range in self"
(the Persian weights seem made for an older Chatterbox release). Kept as a starting point; no sample was made.
Settings from the model card: temperature 0.6, repetition_penalty 1.5. Needs chatterbox-tts and torch (about 1.5 GB of packages, 5 GB of models)."""
import sys, json, os, time, torch, numpy as np, soundfile as sf
from chatterbox.mtl_tts import ChatterboxMultilingualTTS, punc_norm
from safetensors.torch import load_file
t3, W, vid = sys.argv[1:4]; ex = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5; pause = float(sys.argv[5]) if len(sys.argv) > 5 else 0.4
torch.manual_seed(7); torch.set_num_threads(16); t0 = time.time()
m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
sd = load_file(t3); m.t3.load_state_dict({k[3:] if k.startswith("t3.") else k: v for k, v in sd.items()}, strict=False); m.t3.eval()
sents = json.load(open(W + "/sentences.json", encoding="utf-8")); parts = []
for s in sents:
    w = m.generate(punc_norm(s), language_id=None, temperature=0.6, repetition_penalty=1.5, exaggeration=ex).squeeze(0).cpu().numpy()
    print("%.1f s audio at %.0f s" % (len(w) / m.sr, time.time() - t0), flush=True); parts += [w.astype("float32"), np.zeros(int(m.sr * pause), "float32")]
a = np.concatenate(parts[:-1]); os.makedirs(f"{W}/{vid}", exist_ok=True); sf.write(f"{W}/{vid}/scene1.wav", a, m.sr)
json.dump({"model": "Chatterbox Multilingual + t3_persian_v1", "exaggeration": ex, "pause": pause, "audio_s": round(len(a) / m.sr, 1), "cpu_s": round(time.time() - t0)}, open(f"{W}/{vid}/meta.json", "w"))
print(vid, "%.1f s" % (len(a) / m.sr))
