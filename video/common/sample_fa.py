#!/usr/bin/env python3
"""Make a short sample video for one Persian voice: slide of scene 1 (RTL) + the voice, caption burned in.
Usage: sample_fa.py <sample.wav> <sample.txt> <slide.png> <out.mp4>   (also copies the wav next to the mp4)"""
import sys, re, subprocess, os, shutil, wave
wav, txt, png, out = sys.argv[1:5]
with wave.open(wav) as w: d = w.getnframes() / w.getframerate()
sents = [x for x in re.split(r"(?<=[.؟!])\s+", open(txt, encoding="utf-8").read().strip()) if x]
tot = sum(len(x) for x in sents); u = 0.0; rows = []
def ts(t): return "%02d:%02d:%02d,%03d" % (t // 3600, t % 3600 // 60, t % 60, int(t * 1000) % 1000)
for i, x in enumerate(sents, 1):
    e = u + d * len(x) / tot; rows.append(f"{i}\n{ts(u)} --> {ts(e)}\n{x}\n"); u = e
srt = out[:-4] + ".tmp.srt"; open(srt, "w", encoding="utf-8").write("\n".join(rows))
FD = os.path.abspath(os.path.dirname(__file__) + "/../fonts")
style = "FontName=Vazirmatn,FontSize=19,Outline=1,BorderStyle=3,BackColour=&H99000000,PrimaryColour=&HFFFFFF,MarginV=34,MarginL=40,MarginR=40"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "25", "-i", png, "-i", wav, "-t", f"{d:.2f}",
                "-vf", f"scale=1920:1080,subtitles={srt}:fontsdir={FD}:force_style='{style}',format=yuv420p", "-c:v", "libx264", "-preset", "fast",
                "-c:a", "aac", "-ar", "44100", "-movflags", "+faststart", out], check=True)
os.remove(srt); shutil.copy(wav, out[:-4] + ".wav"); print("wrote", out, "%.1fs" % d)
