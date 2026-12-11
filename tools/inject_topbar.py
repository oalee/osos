#!/usr/bin/env python3
"""Put the one shared OSOS top bar (assets/osos-topbar.css and .js, source shell/topbar.*) on every English page of a built site:
the shell, the reader pages, the history pages, the print page, the Explorer and the 404 page. Idempotent.
Usage: inject_topbar.py DIST"""
import os, re, sys
DIST = sys.argv[1]
TAG = '<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>'
files = []
for d, dirs, fs in os.walk(os.path.join(DIST, "en")):
    dirs[:] = [x for x in dirs if x not in ("_app", "_reader")]
    files += [os.path.join(d, f) for f in fs if f.endswith(".html")]
files += [os.path.join(DIST, "explore", "index.html"), os.path.join(DIST, "404.html")]
n = 0
for p in files:
    if not os.path.exists(p):
        continue
    s = open(p, encoding="utf-8", errors="surrogateescape").read()
    if "osos-topbar.js" in s:
        continue
    m = re.search(r"<body[^>]*>", s)
    if not m:
        continue
    s = s[:m.end()] + TAG + s[m.end():]
    open(p, "w", encoding="utf-8", errors="surrogateescape").write(s); n += 1
print(f"inject_topbar: {n} pages")

# the printable paper: "Read online" goes to the Read door of the project (the paper's chapters in the case panel), not to the case top
PRINT = os.path.join(DIST, "en", "print", "index.html")
OLD_READ = 'href="/en/#/osos/wlf-propaganda">Read online'
NEW_READ = 'href="/en/case/wlf-propaganda/#doc:chapters">Read online'
if os.path.exists(PRINT):
    s = open(PRINT, encoding="utf-8", errors="surrogateescape").read()
    if OLD_READ in s:
        open(PRINT, "w", encoding="utf-8", errors="surrogateescape").write(s.replace(OLD_READ, NEW_READ))
        print("inject_topbar: print page Read online -> Read door")
