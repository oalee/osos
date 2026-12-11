#!/usr/bin/env python3
"""Put the one shared OSOS top bar (assets/osos-topbar.css and .js, source shell/topbar.*) on every English and Farsi page of a
built site: the shell, the reader pages, the history pages, the print page, the Explorer, the 404 page and the Farsi mirror
under /fa/ (H5). On the Farsi pages the project strip (assets/osos-doors.js/.css) is added too, to the same pages that get it in
English (the addresses in api/doors.json "index", with the same exceptions as tools/inject_doors.py), when the Farsi page exists.
Idempotent. Usage: inject_topbar.py DIST"""
import json, os, re, sys
DIST = sys.argv[1]
TAG = '<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>'
DOORS_TAG = '<link rel="stylesheet" href="/assets/osos-doors.css"><script src="/assets/osos-doors.js"></script>'


def pages(sub):
    out = []
    for d, dirs, fs in os.walk(os.path.join(DIST, sub)):
        dirs[:] = [x for x in dirs if x not in ("_app", "_reader")]
        out += [os.path.join(d, f) for f in fs if f.endswith(".html")]
    return out


def put(p, tag):
    s = open(p, encoding="utf-8", errors="surrogateescape").read()
    if tag in s:
        return False
    m = re.search(r"<body[^>]*>", s)
    if not m:
        return False
    s = s[:m.end()] + tag + s[m.end():]
    open(p, "w", encoding="utf-8", errors="surrogateescape").write(s)
    return True


# English (and the shared pages)
files = pages("en") + [os.path.join(DIST, "explore", "index.html"), os.path.join(DIST, "404.html")]
n = 0
for p in files:
    if os.path.exists(p) and put(p, TAG):
        n += 1
print(f"inject_topbar: {n} pages")

# Farsi: the same bar; the strip only where the English page has one
fa_strip = set()
DOORS_JSON = os.path.join(DIST, "api", "doors.json")
if os.path.exists(DOORS_JSON):
    d = json.load(open(DOORS_JSON, encoding="utf-8"))
    for q in d["index"]:
        if not q.startswith("/en/projects/"):
            fa_strip.add(q)
    fa_strip |= {"/en/finances/", "/en/print/", "/en/people/", "/en/problems/"}
    fa_strip_prefix = ("/en/history/", "/en/people/")
else:
    fa_strip_prefix = ()
nf = ns = 0
for p in pages("fa"):
    if put(p, TAG):
        nf += 1
    rel = os.path.relpath(os.path.dirname(p), os.path.join(DIST, "fa")).replace(os.sep, "/")
    url = "/en/" + ("" if rel == "." else rel + "/")
    if url in fa_strip or url.startswith(fa_strip_prefix):
        if put(p, DOORS_TAG):
            ns += 1
print(f"inject_topbar: {nf} Farsi pages, strip on {ns}")

# the printable paper: "Read online" goes to the Read door of the project (the paper's chapters in the case panel), not to the case top
PRINT = os.path.join(DIST, "en", "print", "index.html")
OLD_READ = 'href="/en/#/osos/wlf-propaganda">Read online'
NEW_READ = 'href="/en/case/wlf-propaganda/#doc:chapters">Read online'
if os.path.exists(PRINT):
    s = open(PRINT, encoding="utf-8", errors="surrogateescape").read()
    if OLD_READ in s:
        open(PRINT, "w", encoding="utf-8", errors="surrogateescape").write(s.replace(OLD_READ, NEW_READ))
        print("inject_topbar: print page Read online -> Read door")
