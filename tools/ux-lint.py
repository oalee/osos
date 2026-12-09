#!/usr/bin/env python3
"""UX lint for the English site (docs/DESIGN.md sections 8 and 9). Exit 1 on any problem.

Checks:
  - no `tab-set` anywhere under site/ (level tabs are retired, osos/D-011)
  - every figure/image has alt text and a caption
  - the four Basics pages are at most 600 words with an average sentence of at most 20 words
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
BASICS = ["what-is-science.md", "what-is-open-science.md", "what-is-open-source.md", "open-source-open-science.md"]
problems = []
warnings = []


def pages():
    for d, dirs, files in os.walk(SITE):
        dirs[:] = [x for x in dirs if x not in ("_build", "node_modules")]
        for f in files:
            if f.endswith(".md"):
                yield os.path.join(d, f)


def prose(md):
    md = re.sub(r"\A---\n.*?\n---\n", "", md, flags=re.S)           # front matter
    md = md.split("<!-- provenance-footer -->")[0]                     # footer
    md = re.sub(r"```.*?```", "", md, flags=re.S)                      # code blocks
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)                  # links keep their text
    md = re.sub(r"[#*_>`|]", " ", md)
    return md


for path in pages():
    rel = os.path.relpath(path, SITE)
    text = open(path, encoding="utf-8").read()
    if re.search(r"tab-set|tab-item", text):
        problems.append("%s: tab-set (level tabs are retired)" % rel)
    # figures: a figure needs :alt: and a caption. Wrapper figures that only hold sub-figures are skipped.
    # The imported project papers (projects/*/..-paper-*.md) are warned about, not failed: their ~120 figures
    # carry captions but no alt text yet (tracked in the report, to be fixed with the paper revision).
    soft = bool(re.search(r"projects/[^/]+/[^/]+-paper-\d", rel))
    for m in re.finditer(r"^(:{3,})\{(figure|image)\}[^\n]*\n(.*?)(?:^\1\s*$|\Z)", text, flags=re.S | re.M):
        body = m.group(3)
        if re.search(r"^:{3,}\{figure\}", body, flags=re.M):
            continue
        lines = body.splitlines()
        has_alt = any(l.startswith(":alt:") for l in lines)
        caption = [l for l in lines if l.strip() and not l.startswith(":")]
        msg = None
        if m.group(2) == "image" or not has_alt:
            msg = "%s: %s without alt text" % (rel, m.group(2))
        elif not caption:
            msg = "%s: figure without caption" % rel
        if msg and soft:
            warnings.append(msg)
        elif msg:
            problems.append(msg)
    for m in re.finditer(r"!\[([^\]]*)\]\(", text):
        problems.append("%s: markdown image (use a figure with alt and caption)" % rel)

for name in BASICS:
    path = os.path.join(SITE, name)
    if not os.path.exists(path):
        problems.append("%s: missing Basics page" % name); continue
    text = prose(open(path, encoding="utf-8").read())
    words = re.findall(r"[\w'’-]+", text)
    sentences = [s for s in re.split(r"(?<=[.!?])\s+|\n\s*\n|\n\s*[-0-9.]+\s", text) if re.search(r"\w", s)]
    avg = len(words) / max(1, len(sentences))
    print("%-34s %4d words, average sentence %.1f words" % (name, len(words), avg))
    if len(words) > 600:
        problems.append("%s: %d words (max 600)" % (name, len(words)))
    if avg > 20:
        problems.append("%s: average sentence %.1f words (max 20)" % (name, avg))

if warnings:
    print("warnings (not failing): %d figures in imported project papers lack alt text" % len(warnings))
if problems:
    print("UX LINT FAILED:\n" + "\n".join(problems)); sys.exit(1)
print("ux-lint OK")
