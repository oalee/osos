#!/usr/bin/env python3
"""The audition text: the first three sentences of scene 1 and the opening question of scene 2 of the Farsi layman script.
make_text.py <script-fa.md> <outdir>  ->  text.txt (caption spelling, with ZWNJ), sentences.json, scenes.json (one scene, for align_fa.py / check_fa.py)"""
import re, sys, json
src, out = sys.argv[1:3]
t = open(src, encoding="utf-8").read()
nar = [x.replace("_", "‌") for x in re.findall(r"\*\*Narration:\*\* (.*)", t)]
split = lambda s: [x for x in re.split(r"(?<=[.؟!])\s+", s) if x]
sents = split(nar[0])[:3] + split(nar[1])[:1]
open(out + "/text.txt", "w", encoding="utf-8").write(" ".join(sents) + "\n")
json.dump(sents, open(out + "/sentences.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump({"scenes": [{"n": 1, "narration": " ".join(sents)}]}, open(out + "/scenes.json", "w", encoding="utf-8"), ensure_ascii=False)
print(len(sents), "sentences,", len(" ".join(sents)), "characters")
