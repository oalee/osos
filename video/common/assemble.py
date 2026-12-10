#!/usr/bin/env python3
"""Assemble scenes + narration into one MP4 with captions (host ffmpeg).
Usage: assemble.py <scenes.json> <voicedir> <visualdir> <png|webm> <out.mp4> [--no-burn]
Writes <out>.vtt next to the video (WebVTT timed from audio lengths)."""
import json, subprocess, sys, re, os
sc, vd, vis, kind, out = sys.argv[1:6]
burn = "--no-burn" not in sys.argv
WORDS = json.load(open(vd + "/words.json"))["scenes"] if "--words" in sys.argv else None
scenes = json.load(open(sc, encoding="utf-8"))["scenes"]
dur = json.load(open(f"{vd}/durations.json"))["durations"]
PAD = 0.8
tmp = os.path.dirname(out) + "/.tmp_" + os.path.basename(out)[:-4]; os.makedirs(tmp, exist_ok=True)
def run(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)
def ts(t): return "%02d:%02d:%02d.%03d" % (t // 3600, t % 3600 // 60, t % 60, int(t * 1000) % 1000)
def srt(t): return ts(t).replace(".", ",")
vtt, sub, t = ["WEBVTT\n"], [], 0.0
parts = []
for s in scenes:
    n = s["n"]; a = dur[str(n)]; d = a + PAD
    clip = f"{tmp}/s{n}.mp4"
    if kind == "png":
        run("-loop", "1", "-framerate", "25", "-t", f"{d:.2f}", "-i", f"{vis}/slide{n}.png", "-i", f"{vd}/scene{n}.wav",
            "-vf", "scale=1920:1080,format=yuv420p", "-af", "apad", "-t", f"{d:.2f}", "-c:v", "libx264", "-preset", "fast", "-c:a", "aac", "-ar", "44100", clip)
    else:
        lead = json.load(open(f"{vis}/clip{n}.json"))["lead"]
        run("-ss", f"{lead:.2f}", "-i", f"{vis}/clip{n}.webm", "-i", f"{vd}/scene{n}.wav", "-vf", "scale=1920:1080,fps=25,format=yuv420p",
            "-af", "apad", "-t", f"{d:.2f}", "-c:v", "libx264", "-preset", "fast", "-c:a", "aac", "-ar", "44100", clip)
    parts.append(clip)
    sents = [x for x in re.split(r"(?<=[.?!])\s+", s["narration"]) if x]
    tot = sum(len(x) for x in sents); u = t
    if WORDS:   # timing from speech recognition: map script word i to recognised word j
        ww = WORDS[str(n)]["words"]; k = 0; nw = len(s["narration"].split())
        for x in sents:
            c = len(x.split()); i0, i1 = k, k + c - 1; k += c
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
    style = "FontName=DejaVu Sans,FontSize=17,Outline=1,BorderStyle=3,BackColour=&H99000000,PrimaryColour=&HFFFFFF,MarginV=40"
    run("-i", f"{tmp}/all.mp4", "-vf", f"subtitles={tmp}/c.srt:force_style='{style}'", "-c:v", "libx264", "-preset", "fast", "-c:a", "copy", "-movflags", "+faststart", out)
else:
    run("-i", f"{tmp}/all.mp4", "-c", "copy", "-movflags", "+faststart", out)
subprocess.run(["rm", "-rf", tmp])
print("wrote", out)
