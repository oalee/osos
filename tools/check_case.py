#!/usr/bin/env python3
"""Check every site/projects/*/case.yml (docs/CORE-EXPERIENCE.md T1, docs/PLAN-2026-12-11.md stream A).
Rules, per case and per audience version (plain = the part's own text; standard and expert = the part's "standard:" and "expert:"):
- 3 to 7 parts, ids unique; the first plain version has at most 450 words in total;
- words per part (text, findings, door labels for plain): plain <= 70, standard <= 110, expert <= 160;
- every number written with digits sits inside a link to an anchor that exists (bare years 1900-2099 are allowed):
    [4.1%](#5.86)            paper paragraph 5.86 as numbered on /en/print/; the number must appear in that paragraph
    [262](src:taiwan-join)   project page site/projects/taiwan-join/taiwan-join.md; the number must appear on that page
    [135](finances:<project>) the ledger total
- an optional "invite:" (a part, or its standard/expert version) is the sentence that invites a message; it shows only while the
  message box is open, is not counted in the word limits, may hold at most 40 words, and its numbers must be anchored too;
- with a study/findings.yml beside the case (docs/DESIGN-2026-12-12-PROJECTS.md P6): a number linked to a paper paragraph must be at a paragraph
  of a finding the part lists in `uses_findings`; an id that is not in findings.yml fails
- no part's text starts with its title; forbidden word absent.
case.fa.yml (Farsi): same parts as the English case, same links, the Latin-digit numbers anchored; no word limits.
Usage: python3 tools/check_case.py [case.yml ...]   (no argument: every case)"""
import sys, re, json, html, pathlib, glob, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
import os
DIST = pathlib.Path(os.environ.get('OSOS_DIST') or ROOT / 'site/_build/staging/html')   # the running build's target, else the staging preview
PRINT = pathlib.Path(os.environ.get('CHECK_PRINT') or DIST / 'en/print/index.html')
FIN = DIST / 'api/finances.json'
MAX_TOTAL, PARTS_MIN, PARTS_MAX = 450, 3, 7
LIMIT = {'plain': 70, 'standard': 110, 'expert': 160}
LINK = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')
YEAR = re.compile(r'^(19|20)\d\d$')
errors = []

def err(m): errors.append(m)
def plain(t): return LINK.sub(r'\1', t)
def words(t): return len(plain(t).split())

paras = {}
if PRINT.exists():
    s = PRINT.read_text(encoding='utf8')
    for m in re.finditer(r'<p[^>]*data-pn="([A\d]+\.\d+)"[^>]*>(.*?)</p>', s, re.S):
        paras[m.group(1)] = html.unescape(re.sub(r'<[^>]+>', '', m.group(2)))
fin = json.loads(FIN.read_text()) if FIN.exists() else {}
_src = {}
def src_text(slug):
    if slug not in _src:
        f = ROOT / f'site/projects/{slug}/{slug}.md'
        _src[slug] = f.read_text(encoding='utf8') if f.exists() else None
    return _src[slug]

def versions(p):
    """(audience, text, findings) of a part: plain always, then standard and expert when present."""
    out = [('plain', p['text'], p.get('findings', []) or [])]
    for a in ('standard', 'expert'):
        v = p.get(a)
        if v: out.append((a, v.get('text', ''), v.get('findings', []) or []))
    return out

def check_links(tag, text, allowed=None):
    stripped = LINK.sub(' ', text)
    for m in re.finditer(r'\S*\d\S*', stripped):
        tok = m.group(0).strip('.,;:()"\'')
        if not YEAR.match(tok) and not re.search(r'[A-Za-z]\d|\d[A-Za-z]{2,}', tok): err(f"{tag}: number '{m.group(0)}' has no anchor")
    for label, url in LINK.findall(text):
        nums = [n.rstrip('.,') for n in re.findall(r'\d[\d.,]*%?', label)]
        if url.startswith('#'):
            a = url[1:]
            if allowed is not None and nums and a not in allowed: err(f"{tag}: number '{label}' links to paragraph {a}, which no finding the part lists (uses_findings) rests on")
            if not paras: err(f'{tag}: {PRINT} missing, cannot check paper anchor {a} (build the site first)'); continue
            if a not in paras: err(f"{tag}: anchor {a} not found in the paper"); continue
            for n in nums:
                if n not in paras[a]: err(f"{tag}: '{n}' not in paragraph {a}")
        elif url.startswith('src:'):
            slug = url[4:]; t = src_text(slug)
            if t is None: err(f"{tag}: source page {slug} does not exist"); continue
            for n in nums:
                if n not in t: err(f"{tag}: '{n}' not on source page {slug}")
        elif url.startswith('finances:'):
            proj = url.split(':', 1)[1]
            tot = next((x['total']['amount'] for x in fin.get('projects', []) if x['slug'] == proj), None)
            if tot is None: err(f"{tag}: no ledger for {proj}")
            else:
                pass   # the number is a placeholder: tools/variant_data.py live_costs() fills in the ledger total at build
        else:
            err(f"{tag}: unknown link kind {url}")

def check(path):
    path = pathlib.Path(path); name = path.parent.name + '/' + path.name
    fa = path.name == 'case.fa.yml'
    raw = path.read_text(encoding='utf8')
    data = yaml.safe_load(raw); parts = data['parts']
    fnd = {f['id']: f for f in (yaml.safe_load((path.parent / 'study' / 'findings.yml').read_text(encoding='utf8')) if (path.parent / 'study' / 'findings.yml').exists() else None) or []}   # study/findings.yml (P6)
    def allowed_of(p):
        if not fnd or fa: return None   # no study folder: the old rule only; the Farsi case repeats the English links
        for u in p.get('uses_findings') or []:
            if u not in fnd: err(f"{name} part {p['id']}: uses_findings names {u}, which is not in study/findings.yml")
        return {str(x) for u in p.get('uses_findings') or [] if u in fnd for x in [fnd[u].get('paper'), *(fnd[u].get('also_paper') or [])]}
    print(name)
    if not PARTS_MIN <= len(parts) <= PARTS_MAX: err(f'{name}: {len(parts)} parts, expected {PARTS_MIN} to {PARTS_MAX}')
    ids = [p['id'] for p in parts]
    if len(set(ids)) != len(ids): err(f'{name}: part ids not unique')
    if fa:
        en = yaml.safe_load((path.parent / 'case.yml').read_text(encoding='utf8'))
        if ids != [p['id'] for p in en['parts']]: err(f'{name}: parts differ from case.yml')
    total = 0
    for p in parts:
        for aud, t, fl in versions(p):
            tag = f"{name} part {p['id']} [{aud}]"
            extra = [d['label'] for d in p.get('doors', []) + p.get('more', [])] if aud == 'plain' else []
            n = words(t) + sum(words(f) for f in fl) + sum(len(x.split()) for x in extra)
            if aud == 'plain': total += n
            if not fa and n > LIMIT[aud]: err(f"{tag}: {n} words, max {LIMIT[aud]}")
            norm = lambda x: re.sub(r'[^a-z0-9 ]', '', plain(x).lower()).strip()
            if not fa and norm(t).startswith(norm(p['title'])): err(f"{tag}: text starts with its title")
            check_links(tag, ' '.join([t] + fl), allowed_of(p))
            for label in extra:
                if re.search(r'(?<![A-Za-z])\d', label): err(f"{tag}: number in label '{label}' has no anchor")
            if aud == 'plain' or True: print(f"  {p['id']:8} {aud:8} {n:3} words")
    for p in parts:   # "invite": shown only while the message box is open (shell/case.js); not part of the word limits
        for aud in ('plain', 'standard', 'expert'):
            v = p if aud == 'plain' else p.get(aud)
            inv = (v or {}).get('invite')
            if inv is None: continue
            tag = f"{name} part {p['id']} [{aud}] invite"
            if not isinstance(inv, str) or not inv.strip(): err(f'{tag}: must be a sentence'); continue
            if words(inv) > 40: err(f'{tag}: {words(inv)} words, max 40')
            check_links(tag, inv)
    print(f'  total {total} words in the plain version (max {MAX_TOTAL}), {len(parts)} parts')
    if not fa and total > MAX_TOTAL: err(f'{name}: {total} words in total, max {MAX_TOTAL}')
    if 'pass' + 'word' in raw.lower(): err(f'{name}: forbidden word found')

files = sys.argv[1:] or sorted(glob.glob(str(ROOT / 'site/projects/*/case.yml')) + glob.glob(str(ROOT / 'site/projects/*/case.fa.yml')))
if not files: err('no case.yml found')
for f in files: check(f)
if errors:
    print('FAIL'); [print(' -', e) for e in errors]; sys.exit(1)
print('PASS')
