#!/usr/bin/env python3
"""P3: make an ASS subtitle file with word-by-word highlighted narration (timings from speech
recognition on the generated audio) and a title per scene, and a concatenated narration WAV.
Usage: karaoke.py <scenes.json> <voicedir> <out_prefix>   -> <prefix>.ass, <prefix>.wav, <prefix>.vtt"""
import json, sys, wave, re
sc, vd, pre = sys.argv[1:4]
scenes = json.load(open(sc, encoding="utf-8"))["scenes"]
W = json.load(open(f"{vd}/words.json"))["scenes"]
dur = json.load(open(f"{vd}/durations.json"))["durations"]
PAD = 0.8
def ts(t): cs = int(round(t * 100)); return "%d:%02d:%02d.%02d" % (cs // 360000, cs // 6000 % 60, cs // 100 % 60, cs % 100)
def vt(t): return ts(t)[:-2].replace("0:", "00:", 1) + "%03d" % (int(t * 1000) % 1000)
ev = []; vtt = ["WEBVTT\n"]; off = 0.0; pcm = b""; params = None
for s in scenes:
    n = s["n"]; a = dur[str(n)]; d = a + PAD
    with wave.open(f"{vd}/scene{n}.wav") as w:
        params = w.getparams(); fr = w.readframes(w.getnframes())
    pcm += fr + b"\0" * int(params.framerate * PAD) * params.sampwidth * params.nchannels
    ev.append(f"Dialogue: 0,{ts(off)},{ts(off+d)},Title,,0,0,0,,{s['onscreen']}")
    script_words = s["narration"].split(); ww = W[str(n)]["words"]
    # map script word i to recognised word j (same order, near-equal counts)
    tm = []
    for i in range(len(script_words)):
        j = min(len(ww) - 1, round(i * (len(ww) - 1) / max(1, len(script_words) - 1)))
        tm.append((ww[j]["s"], ww[j]["e"]))
    for k in range(0, len(script_words), 9):          # chunks of 9 words
        ch = script_words[k:k + 9]; t0 = tm[k][0]; t1 = tm[min(k + 8, len(tm) - 1)][1]
        nxt = tm[k + 9][0] if k + 9 < len(tm) else a + PAD
        end = max(t1, nxt - 0.02)
        txt = ""
        for i, w_ in enumerate(ch):
            cs = int(round(((tm[k + i + 1][0] if k + i + 1 < len(tm) and i + 1 < len(ch) else t1) - tm[k + i][0]) * 100))
            txt += "{\\k%d}%s " % (max(cs, 1), w_)
        ev.append(f"Dialogue: 0,{ts(off+t0)},{ts(off+end)},Kara,,0,0,0,,{txt.strip()}")
        vtt.append(f"{vt(off+t0)} --> {vt(off+end)}\n{' '.join(ch)}\n")
    off += d
hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Title,DejaVu Sans,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,8,120,120,140,1
Style: Kara,DejaVu Sans,64,&H0060D8FF,&H00B0A090,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,200,200,60,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
open(pre + ".ass", "w", encoding="utf-8").write(hdr + "\n".join(ev) + "\n")
open(pre + ".vtt", "w", encoding="utf-8").write("\n".join(vtt))
with wave.open(pre + ".wav", "wb") as o:
    o.setparams(params); o.writeframes(pcm)
