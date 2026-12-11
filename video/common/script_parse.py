#!/usr/bin/env python3
"""Parse a video script (markdown) into scenes.json.
Usage: script_parse.py <script.md> <out.json>"""
import json, re, sys
src, out = sys.argv[1:3]
t = open(src, encoding="utf-8").read()
fm = re.match(r"---\n(.*?)\n---\n", t, re.S)
lang = re.search(r"^lang:\s*(\w+)", fm.group(1), re.M).group(1) if fm else "en"
title = re.search(r"^# (.+)$", t, re.M).group(1)
scenes = []
for blk in re.split(r"^## Scene ", t, flags=re.M)[1:]:
    head, *rest = blk.split("\n", 1)
    n, name = head.split(":", 1)
    body = rest[0] if rest else ""
    def f(key):
        m = re.search(r"^- \*\*%s:\*\*\s*(.+)$" % key, body, re.M)
        return m.group(1).strip() if m else ""
    zw = (lambda x: x.replace("_", "\u200c")) if lang == "fa" else (lambda x: x)   # fa scripts write ZWNJ as "_"
    scenes.append({"lang": lang, "n": int(n), "name": name.strip(), "narration": zw(f("Narration")),
                   "onscreen": zw(f("On-screen")), "visual": zw(f("Visual idea")), "source": f("Source")})
for _s in scenes: _s["total"] = len(scenes)
json.dump({"lang": lang, "title": title, "scenes": scenes}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(scenes)} scenes, {sum(len(s['narration'].split()) for s in scenes)} words ({lang})")
