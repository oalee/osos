#!/usr/bin/env python3
"""Assemble scenes + narration into one MP4 with captions (host ffmpeg).
Usage: assemble.py <scenes.json> <voicedir> <visualdir> <png|webm|mp4> <out.mp4> [--no-burn]   (webm or mp4: clip{n}.<kind> plus clip{n}.json with "lead")
Writes <out>.vtt next to the video (WebVTT timed from audio lengths)."""
import json, subprocess, sys, re, os
sc, vd, vis, kind, out = sys.argv[1:6]
burn = "--no-burn" not in sys.argv
WORDS = json.load(open(vd + "/words.json"))["scenes"] if "--words" in sys.argv else None
_d = json.load(open(sc, encoding="utf-8")); scenes = _d["scenes"]; FA = _d.get("lang") == "fa"
if FA:   # Farsi: word counts for the timing map come from the spoken text (digits are several spoken words)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fa_text
    PRON = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pronounce-fa.json"), encoding="utf-8"))
nwords = (lambda x: len(fa_text.speech(x, PRON).split())) if FA else (lambda x: len(x.split()))
dur = json.load(open(f"{vd}/durations.json"))["durations"]
PAD = float(os.environ.get("VIDEO_PAD", 0.8))   # pause after the voice of each scene (browser.py records with the same value)
tmp = os.path.dirname(out) + "/.tmp_" + os.path.basename(out)[:-4]; os.makedirs(tmp, exist_ok=True)
def run(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)
def ts(t): return "%02d:%02d:%02d.%03d" % (t // 3600, t % 3600 // 60, t % 60, int(t * 1000) % 1000)
def srt(t): return ts(t).replace(".", ",")
vtt, sub, t = ["WEBVTT" + ("\nLanguage: fa\n\nNOTE AI draft translation, needs a native speaker's review. Cue text is right-to-left (Unicode bidi handles it).\n" if FA else "\n")], [], 0.0
parts = []
for s in scenes:
    n = s["n"]; a = dur[str(n)]; d = a + PAD
    clip = f"{tmp}/s{n}.mp4"
    if kind == "png":
        run("-loop", "1", "-framerate", "25", "-t", f"{d:.2f}", "-i", f"{vis}/slide{n}.png", "-i", f"{vd}/scene{n}.wav",
            "-vf", "scale=1920:1080,format=yuv420p", "-af", "apad", "-t", f"{d:.2f}", "-c:v", "libx264", "-preset", "fast", "-c:a", "aac", "-ar", "44100", clip)
    else:
        lead = json.load(open(f"{vis}/clip{n}.json"))["lead"]
        run("-ss", f"{lead:.2f}", "-i", f"{vis}/clip{n}.{kind}", "-i", f"{vd}/scene{n}.wav", "-vf", "scale=1920:1080,fps=25,format=yuv420p",
            "-af", "apad", "-t", f"{d:.2f}", "-c:v", "libx264", "-preset", "fast", "-crf", os.environ.get("VIDEO_CRF", "23"), "-c:a", "aac", "-ar", "44100", clip)
    parts.append(clip)
    sents = [x for x in re.split(r"(?<=[.?!؟])\s+", s["narration"]) if x]
    tot = sum(len(x) for x in sents); u = t
    if WORDS:   # timing from speech recognition: map script word i to recognised word j
        ww = WORDS[str(n)]["words"]; k = 0; nw = nwords(s["narration"])
        for x in sents:
            c = nwords(x); i0, i1 = k, k + c - 1; k += c
            j = lambda i: min(len(ww) - 1, round(i * (len(ww) - 1) / max(1, nw - 1)))
            u, e = t + ww[j(i0)]["s"], t + ww[j(i1)]["e"] + 0.1
            if sub and sub[-1][1] > u: sub[-1] = (sub[-1][0], u - 0.02, sub[-1][2])  # no overlapping captions
            sub.append((u, e, x))
    else:
      for x in sents:
        e = u + a * len(x) / tot
        sub.append((u, e, x)); u = e
    t += d
open(f"{tmp}/list.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
vtt += [f"{ts(u)} --> {ts(e)}\n{x}\n" for u, e, x in sub]
open(out[:-4] + ".vtt", "w", encoding="utf-8").write("\n".join(vtt))
with open(f"{tmp}/c.srt", "w", encoding="utf-8") as f:
    for i, (u, e, x) in enumerate(sub, 1): f.write(f"{i}\n{srt(u)} --> {srt(e)}\n{x}\n\n")
run("-f", "concat", "-safe", "0", "-i", f"{tmp}/list.txt", "-c", "copy", f"{tmp}/all.mp4")
if burn:
    FD = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../fonts")
    style = ("FontName=Vazirmatn,FontSize=19,Outline=1,BorderStyle=3,BackColour=&H99000000,PrimaryColour=&HFFFFFF,MarginV=34,MarginL=40,MarginR=40"
             if FA else "FontName=DejaVu Sans,FontSize=17,Outline=1,BorderStyle=3,BackColour=&H99000000,PrimaryColour=&HFFFFFF,MarginV=40")
    run("-i", f"{tmp}/all.mp4", "-vf", f"subtitles={tmp}/c.srt:fontsdir={FD}:force_style='{style}'", "-c:v", "libx264", "-preset", "fast", "-c:a", "copy", "-movflags", "+faststart", out)
else:
    run("-i", f"{tmp}/all.mp4", "-c", "copy", "-movflags", "+faststart", out)
subprocess.run(["rm", "-rf", tmp])
print("wrote", out)
