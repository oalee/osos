#!/usr/bin/env python3
"""Add the version-bar script to every HTML page of a built site folder (idempotent).
Usage: inject_bar.py DIST. The script itself (/osos-version-bar.js) is always served from the current build, so a
frozen old build shows the same bar and 'back to today' link."""
import os, sys
TAG = '<script src="/osos-version-bar.js" defer></script>'
n = 0
for d, _, fs in os.walk(sys.argv[1]):
    for f in fs:
        if not f.endswith(".html"):
            continue
        p = os.path.join(d, f)
        s = open(p, encoding="utf-8", errors="surrogateescape").read()
        if TAG in s:
            continue
        i = s.rfind("</body>")
        s = s[:i] + TAG + s[i:] if i >= 0 else s + TAG
        open(p, "w", encoding="utf-8", errors="surrogateescape").write(s)
        n += 1
print(f"inject_bar: {n} pages")
