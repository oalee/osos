#!/usr/bin/env python3
"""Keep the newest N snapshot folders plus every one whose .json says "keep": true; remove the other folders.
The .json files stay (a record; the version can be rebuilt with tools/build_version.sh). Usage: snapshot_prune.py DIR [N]"""
import json, os, shutil, sys
d = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
vs = []
for f in os.listdir(d):
    if f.endswith(".json") and os.path.isdir(os.path.join(d, f[:-5])):
        vs.append(json.load(open(os.path.join(d, f))))
vs.sort(key=lambda v: (v.get("created", 0), v["date"]), reverse=True)
removed = 0
for i, v in enumerate(vs):
    if i < n or v.get("keep"):
        continue
    shutil.rmtree(os.path.join(d, v["name"])); removed += 1
print(f"snapshot prune: kept {len(vs) - removed} full copies (newest {n} + marked keep), removed {removed} folders (records stay)")
