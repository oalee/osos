#!/usr/bin/env python3
"""Put the project strip (assets/osos-doors.css and .js; docs/CONNECTIONS.md K3) on the pages of a built site that belong to
a project or have a section: the old reader's project pages (every address in api/doors.json "index"), the ledger, the
people pages, the history pages, the print page, the Explorer and (when they exist) /versions/. The home of a project
(/en/projects/<slug>/) is skipped by the script itself. Idempotent. Problem pages and the problem list are NOT included (Fable V3: no project strip there).
Usage: inject_doors.py DIST [--case]    (--case also puts it on /en/case/*, H1)"""
import json, os, re, sys
DIST = sys.argv[1]
TAG = '<link rel="stylesheet" href="/assets/osos-doors.css"><script src="/assets/osos-doors.js"></script>'
d = json.load(open(os.path.join(DIST, "api/doors.json"), encoding="utf-8"))
paths = set(d["index"])
paths = {p for p in paths if not p.startswith("/en/projects/")}   # homes carry the strip themselves as their head
if "--case" not in sys.argv:
    paths = {p for p in paths if not p.startswith("/en/case/")}
paths |= {"/en/finances/", "/en/print/", "/explore/", "/versions/", "/en/people/"}
paths = {p for p in paths if not p.startswith("/en/problems/")}   # problem pages carry no project strip: the study is a case inside the problem (Fable V3)
files = [os.path.join(DIST, p.strip("/"), "index.html") for p in paths]
for sub in ("en/people", "en/history"):
    for r, ds, fs in os.walk(os.path.join(DIST, sub)):
        files += [os.path.join(r, f) for f in fs if f == "index.html"]
n = 0
for f in sorted(set(files)):
    if not os.path.exists(f):
        continue
    s = open(f, encoding="utf-8", errors="surrogateescape").read()
    if "osos-doors.js" in s:
        continue
    m = re.search(r"<body[^>]*>", s)
    if not m:
        continue
    s = s[:m.end()] + TAG + s[m.end():]
    open(f, "w", encoding="utf-8", errors="surrogateescape").write(s); n += 1
print("inject_doors: %d pages" % n)
