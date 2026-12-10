#!/usr/bin/env python3
"""Check site/projects/wlf-propaganda/case.yml (docs/CORE-EXPERIENCE.md, task T1).
Rules: at most 450 words in total and 70 per part; seven parts; every number written with digits sits inside a link to
an anchor that exists ([4.1%](#5.86) = paper paragraph 5.86 as numbered on /en/print/; finances:<project> = the ledger
total); a linked number must appear in the paragraph it points to; no part's text starts with its title.
Usage: python3 tools/check_case.py [case.yml]"""
import sys, re, json, html, pathlib, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
CASE = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'site/projects/wlf-propaganda/case.yml'
PRINT = ROOT / 'site/_build/html/en/print/index.html'
FIN = ROOT / 'site/_build/html/api/finances.json'
MAX_TOTAL, MAX_PART, PARTS = 450, 70, 7
LINK = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')
errors = []

def err(m): errors.append(m)

def plain(t): return LINK.sub(r'\1', t)
def words(t): return len(plain(t).split())

paras = {}
if PRINT.exists():
    s = PRINT.read_text(encoding='utf8')
    for m in re.finditer(r'<p[^>]*data-pn="([A\d]+\.\d+)"[^>]*>(.*?)</p>', s, re.S):
        paras[m.group(1)] = html.unescape(re.sub(r'<[^>]+>', '', m.group(2)))
else:
    err(f'{PRINT} missing: cannot check paper anchors (build the site first)')

fin = json.loads(FIN.read_text()) if FIN.exists() else {}
data = yaml.safe_load(CASE.read_text(encoding='utf8'))
parts = data['parts']
if len(parts) != PARTS: err(f'{len(parts)} parts, expected {PARTS}')

total = 0
for p in parts:
    t = p['text']
    fl = p.get('findings', [])
    # all counted text of the part: text, door and "more" labels
    extra = [d['label'] for d in p.get('doors', []) + p.get('more', [])]
    n = words(t) + sum(words(f) for f in fl) + sum(len(x.split()) for x in extra)
    total += n
    if n > MAX_PART: err(f"part {p['id']}: {n} words, max {MAX_PART}")
    norm = lambda x: re.sub(r'[^a-z0-9 ]', '', plain(x).lower()).strip()
    if norm(t).startswith(norm(p['title'])): err(f"part {p['id']}: text starts with its title")
    # every digit-containing number must be inside a link
    t = ' '.join([t] + fl)   # the findings list (part 2) is checked like the text
    stripped = LINK.sub(' ', t)
    for m in re.finditer(r'\S*\d\S*', stripped):
        err(f"part {p['id']}: number '{m.group(0)}' has no anchor")
    for label in extra:
        if re.search(r'\d', label): err(f"part {p['id']}: number in label '{label}' has no anchor")
    for text, url in LINK.findall(t):
        if url.startswith('#'):
            a = url[1:]
            if a not in paras: err(f"part {p['id']}: anchor {a} not found in the paper"); continue
            for num in re.findall(r'\d[\d.,]*%?', text):
                if num.rstrip('.,') not in paras[a]: err(f"part {p['id']}: '{num}' not in paragraph {a}")
        elif url.startswith('finances:'):
            proj = url.split(':', 1)[1]
            tot = next((x['total']['amount'] for x in fin.get('projects', []) if x['slug'] == proj), None)
            if tot is None: err(f"part {p['id']}: no ledger for {proj}")
            else:
                for num in re.findall(r'\d+', text):
                    if abs(int(num) - tot) > 1: err(f"part {p['id']}: '{num}' differs from ledger total {tot}")
        else:
            err(f"part {p['id']}: unknown link kind {url}")
    print(f"  {p['id']:8} {n:3} words")
print(f'total {total} words (max {MAX_TOTAL}), {len(parts)} parts')
if total > MAX_TOTAL: err(f'{total} words in total, max {MAX_TOTAL}')
if 'pass' + 'word' in CASE.read_text().lower(): err('forbidden word found')
if errors:
    print('FAIL'); [print(' -', e) for e in errors]; sys.exit(1)
print('PASS')
