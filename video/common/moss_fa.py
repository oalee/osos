#!/usr/bin/env python3
"""Test only: MOSS-TTS-Nano-Persian (Apache-2.0) on CPU, voice-cloned from a reference clip (we use our own CC0 Piper voice as reference).
Needs torch 2.7 + transformers 4.57 (not in osos-tts; installed with pip --target) and a clone of github.com/OpenMOSS/MOSS-TTS-Nano on PYTHONPATH.
Usage: moss_fa.py <ref.wav> <texts.json [{"id","text"}]> <outdir> ; HF cache from HF_HOME. Writes <id>.wav and times.json."""
import sys, json, time, os, torch
from transformers import AutoModelForCausalLM
ref, texts, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
torch.manual_seed(42); torch.set_num_threads(16)
t0 = time.time()
m = AutoModelForCausalLM.from_pretrained("nimaaaAI/MOSS-TTS-Nano-Persian", trust_remote_code=True).to("cpu", torch.float32)
if hasattr(m, "_set_attention_implementation"): m._set_attention_implementation("eager")
m.eval(); load = time.time() - t0; times = {"load_s": round(load, 1)}
import soundfile as sf
for it in json.load(open(texts, encoding="utf-8")):
    t1 = time.time(); p = f"{out}/{it['id']}.wav"
    r = m.inference(text=it["text"], output_audio_path=p, mode="voice_clone", prompt_text=None, prompt_audio_path=ref, reference_audio_path=None,
                    text_tokenizer_path="nimaaaAI/MOSS-TTS-Nano-Persian", audio_tokenizer_type="moss-audio-tokenizer-nano",
                    audio_tokenizer_pretrained_name_or_path="OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano", device=torch.device("cpu"), nq=None,
                    max_new_frames=375, do_sample=True, use_kv_cache=True)
    a, sr = sf.read(p); times[it["id"]] = {"audio_s": round(len(a) / sr, 1), "cpu_s": round(time.time() - t1, 1)}; print(it["id"], times[it["id"]], flush=True)
json.dump(times, open(f"{out}/times.json", "w"))
