#!/usr/bin/env python3
"""Map each numbered paper paragraph (5.86) to its block number in the chapter's Markdown file, for the editor link
"#<file>&p=<block>" (editor/src/main.js scrolls to that top-level block). Writes <out>/paper-blocks.json.
Usage: tools/paper_blocks.py <paper dir> <doc dir (en/_app/doc)> <out dir>"""
import sys, re, json, html, pathlib
paper, docs, out = map(pathlib.Path, sys.argv[1:4])
def norm(t):
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    t = re.sub(r'\{[a-z]+\}`[^`]*`', '', t)
    return re.sub(r'[^a-z0-9]', '', t.lower())
res, miss = {}, 0
for f in sorted(paper.glob('wlf-paper-*.md')):
    ch = re.match(r'wlf-paper-(\d)', f.name).group(1)
    d = docs / f'wlf-paper-{ch}.html'
    if not d.exists(): continue
    s = re.sub(r'\A---.*?\n---\n', '', f.read_text(encoding='utf8'), flags=re.S)
    blocks = [norm(b) for b in re.split(r'\n\s*\n', s) if b.strip()]
    pos = 0
    for m in re.finditer(r'<p[^>]*data-pn="([A\d]+\.\d+)"[^>]*>(.*?)</p>', d.read_text(encoding='utf8'), re.S):
        full = norm(html.unescape(re.sub(r'<[^>]+>', '', m.group(2))))
        if len(full) < 12: miss += 1; continue
        done = False
        for key in (full[:30], full[60:90], full[-30:]):   # the start can differ (figure references); then try the middle and the end
            if len(key) < 12: continue
            for i in range(pos, len(blocks)):
                if key in blocks[i]: res[m.group(1)] = i; pos = i + 1; done = True; break
            if done: break
        if not done: miss += 1
(out / 'paper-blocks.json').write_text(json.dumps(res))
print(f'paper blocks: {len(res)} mapped, {miss} not')
