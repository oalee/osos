#!/usr/bin/env python3
"""Run inside osos-tts. Transcribe each scene WAV with faster-whisper (word timestamps),
write words.json (for karaoke captions) and a word-error-rate check against the script.
Usage: align_qa.py <scenes.json> <voicedir> <lang>"""
import json, sys, re, time
import soundfile as sf, numpy as np
from faster_whisper import WhisperModel
sc, d, lang = sys.argv[1:4]
data = json.load(open(sc, encoding="utf-8"))
m = WhisperModel("small", device="cpu", compute_type="int8", download_root="/cache/hf")
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
def say(n):
    """an English cardinal as the scripts write it ("three hundred and fourteen thousand"); years 1100-1999 as years"""
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " and " + say(n % 100))
    for big, name in ((10**9, "billion"), (10**6, "million"), (1000, "thousand")):
        if n >= big: return say(n // big) + " " + name + ("" if n % big == 0 else (" and " if n % big < 100 else " ") + say(n % big))
def spoken(m):
    t = m.group(0).replace(",", ""); n = int(t)
    if lang == "en" and len(t) == 4 and (1100 <= n <= 1999 or 2010 <= n <= 2099) and n % 100:
        return say(n // 100) + " " + say(n % 100)        # 1995 -> nineteen ninety five, 2022 -> twenty twenty two (how a year is read)
    return say(n) if lang == "en" else t
def norm(s):
    s = s.lower().replace("\u200c", " ")
    s = re.sub(r"\d{1,3}(?:,\d{3})+|\d+", spoken, s)   # Whisper writes digits where the script spells the number out
    s = re.sub(r"[^\w\s]", " ", s)
    return s.split()
def wer(ref, hyp):
    r, h = ref, hyp
    D = [[0]*(len(h)+1) for _ in range(len(r)+1)]
    for i in range(len(r)+1): D[i][0] = i
    for j in range(len(h)+1): D[0][j] = j
    for i in range(1, len(r)+1):
        for j in range(1, len(h)+1):
            D[i][j] = min(D[i-1][j]+1, D[i][j-1]+1, D[i-1][j-1]+(r[i-1] != h[j-1]))
    return D[-1][-1] / max(1, len(r))
t0 = time.time(); out = {}; tot_e = tot_n = 0; heard = []
for s in data["scenes"]:
    a, sr = sf.read(f"{d}/scene{s['n']}.wav", dtype="float32")
    if a.ndim > 1: a = a.mean(1)
    n_ = int(len(a) * 16000 / sr); a = np.interp(np.linspace(0, len(a) - 1, n_), np.arange(len(a)), a).astype("float32")
    segs, _ = m.transcribe(a, language=lang, word_timestamps=True, beam_size=5, vad_filter=True)   # skip silence: Whisper invents repeated words there
    words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for g in segs for w in g.words]
    hyp = norm(" ".join(w["w"] for w in words)); ref = norm(s["narration"])
    w_ = wer(ref, hyp); tot_e += w_ * len(ref); tot_n += len(ref)
    out[s["n"]] = {"words": words, "wer": round(w_, 3), "heard": " ".join(w["w"] for w in words)}
names = {}
# Whisper spells names its own way: accept the usual spellings of the same sound
ACCEPT = {"Lippmann": ["lippmann", "lippman", "lipman"], "Bernays": ["bernays"], "Mahsa Amini": ["mahsa amini", "masa amini"], "MEK": ["mek", "m.e.k", "m e k"]}
heard = " ".join(o["heard"] for o in out.values()).lower().replace(",", " ")
for nm, alts in ACCEPT.items():
    names[nm] = "ok" if any(a in heard for a in alts) else "NOT heard as spelled"
json.dump({"names": names, "scenes": out, "wer_total": round(tot_e / tot_n, 3), "seconds": round(time.time() - t0, 1)},
          open(f"{d}/words.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(d, "WER %.1f%%" % (100 * tot_e / tot_n), "%.0fs" % (time.time() - t0))
