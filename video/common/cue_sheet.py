#!/usr/bin/env python3
"""Review tool for the OSOS pilot: one picture per scene with a frame shortly after every cue (the moment a part of the diagram should
have appeared) and the last frame. Use it to check the animation against the voice. Central square only, the part a vertical cut keeps.
Usage: cue_sheet.py <en|fa> [outdir]   reads video/out/work/<lang>/osos-pilot-layman-<lang>/ and video/out/osos-pilot-layman-<lang>.mp4"""
import json, os, subprocess, sys
V = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = sys.argv[1]; N = f"osos-pilot-layman-{L}"; W = f"{V}/out/work/{L}/{N}"
out = sys.argv[2] if len(sys.argv) > 2 else f"{W}/review"; os.makedirs(out, exist_ok=True)
sys.argv = [sys.argv[0], "", "", f"{W}/voice/durations.json"]; sys.path.insert(0, f"{V}/common")
import visuals4_osos as vz
vz.LANG = L; PAD = float(os.environ.get("VIDEO_PAD", 1.6))
d = json.load(open(f"{W}/voice/durations.json"))["durations"]; scenes = json.load(open(f"{W}/scenes.json", encoding="utf-8"))["scenes"]
t0 = 0.0
for s in scenes:
    a = d[str(s["n"])]; c = vz.cues(s, a + PAD)
    shots = [(k, min(v + 1.3, a + PAD - .1)) for k, v in sorted(c.items(), key=lambda x: x[1])] + [("voice ends", a), ("end", a + PAD - .1)]
    ins, f = [], ""
    for i, (k, v) in enumerate(shots):
        ins += ["-ss", "%.2f" % (t0 + v), "-i", f"{V}/out/{N}.mp4"]
        f += "[%d:v]crop=1080:1080:420:0,scale=400:400,drawtext=text='%s %.1fs':x=6:y=6:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.6[v%d];" % (i, k, v, i)
    n = len(shots); f += "".join("[v%d]" % i for i in range(n)) + ("hstack=inputs=%d" % n if n > 1 else "null")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", f, "-frames:v", "1", "-q:v", "4", f"{out}/scene{s['n']:02d}.jpg"], check=True)
    print("scene %d: %.1f s voice, %.2f words/s, cues %s" % (s["n"], a, len(s["narration"].split()) / a, c)); t0 += a + PAD
