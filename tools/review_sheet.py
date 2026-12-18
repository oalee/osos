#!/usr/bin/env python3
"""Review sheet: one static page per case, the case sentence next to the sentence it links to (docs/PLAN-2026-12-11-AFTERNOON.md, item 3).
Usage: python3 tools/review_sheet.py <project> [--json]      writes dev/review/<project>.html (local only, never in the served build)
Reads the case.yml and the paper Markdown / project pages from source, not from staging.
It does not judge any fact and never sets human_reviewed: a person reads the two sentences and answers.
Paper paragraph numbers are counted from the Markdown the way tools/shell_docs.mjs counts them on /en/print/ (body paragraphs and list
items in reading order; not headings, display maths, tables, directives); a check against the built print page is made when it exists."""
import sys, re, io, os, json, html, pathlib, contextlib, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
_argv = sys.argv
sys.argv = [_argv[0], str(ROOT / 'site/projects/taiwan-join/../taiwan-digital-democracy/case.yml')]   # check_case runs its checks on import; keep it to one file
try:
    with contextlib.redirect_stdout(io.StringIO()):
        import check_case as cc
except SystemExit:
    import check_case as cc
finally:
    sys.argv = _argv
LINK, versions, plain = cc.LINK, cc.versions, cc.plain

PAPER_CASES = {'wlf-propaganda': pathlib.Path('/home/al/claude/osos-projects/wlf-propaganda/paper')}
CH = {'1': 'wlf-paper-1-introduction.md', '2': 'wlf-paper-2-computational-propaganda.md', '3': 'wlf-paper-3-digital-dissidence.md',
      '4': 'wlf-paper-4-dataset.md', '5': 'wlf-paper-5-propaganda-analysis.md', '6': 'wlf-paper-6-explaining-persuasion.md',
      '7': 'wlf-paper-7-discussion.md', 'A': 'wlf-paper-8-appendices.md'}
LI = re.compile(r'^(\s*)([-*+]|\d+[.)])\s+(.*)')
STOP = set('the a an of to and in on is are was were be by for with as at it its that this these those from or not no but their they them his her which who what how than then so into out up over more most one only also can could would may might has have had'.split())
NUMW = {'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10', 'twenty': '20'}

# ---------------------------------------------------------------- source texts
def md_paras(path):
    t = pathlib.Path(path).read_text(encoding='utf8')
    t = re.sub(r'\A---\n.*?\n---\n', '', t, flags=re.S)
    out, buf, fence, dm = [], [], None, False
    def flush():
        nonlocal buf
        if buf: out.append(' '.join(buf))
        buf = []
    for line in t.split('\n') + ['']:
        s = line.strip()
        if fence:
            if s == fence: fence = None
            continue
        if dm:
            if '$$' in s: dm = False
            continue
        m = re.match(r'(`{3,}|:{3,})', s)
        if m:
            flush()
            if s != m.group(1) or m.group(1)[0] == '`' or True: fence = m.group(1)
            continue
        if s.startswith('$$'):
            flush()
            if s.count('$$') < 2: dm = True
            continue
        if not s: flush(); continue
        if re.match(r'#{1,6} |\(.+\)=\s*$|\||-{3,}$|\[\^', s): flush(); continue
        if LI.match(line): flush(); buf.append(LI.match(line).group(3).strip()); continue
        buf.append(s)
    flush()
    return out

def md_clean(t):
    t = re.sub(r'\[\]\(#fig:[^)]*\)', 'Figure', t)
    t = re.sub(r'\[\]\(#tab:[^)]*\)', 'Table', t)
    t = re.sub(r'\[@[^\]]*\]', '(citation)', t)
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    t = re.sub(r'(\*\*|__|\*|_)(?=\S)(.+?)(?<=\S)\1', r'\2', t)
    t = re.sub(r'\{[a-z]+\}`[^`]*`', '', t)
    return re.sub(r'\s+', ' ', t).strip()

ABBR = ('al.', 'e.g.', 'i.e.', 'vs.', 'Dr.', 'Mr.', 'No.', 'Fig.', 'approx.', 'et')
def sentences(t):
    parts = re.split(r'(?<=[.!?])\s+(?=[A-Z“"(\[*؀-ۿ])', t)
    out = []
    for p in parts:
        if out and out[-1].endswith(ABBR[:-1]): out[-1] += ' ' + p
        else: out.append(p)
    return [s for s in out if s.strip()]

def toks(t):
    return {re.sub(r'(ies|es|s|ed|ing)$', '', w) if len(w) > 4 else w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in STOP and len(w) > 1}

def num_in(n, text):
    """whole-number match (4.1 is not found in 14.1; 3 is not found in 30); number words count for digits."""
    n = n.strip('.,')
    if re.search(r'(?<![\d.,])' + re.escape(n) + r'(?![\d]|[.,]\d)', text): return True
    w = [k for k, v in NUMW.items() if v == n]
    return bool(w and re.search(r'\b' + w[0] + r'\b', text, re.I))

def label_nums(label):
    ns = [n.rstrip('.,') for n in re.findall(r'\d[\d.,]*%?', label)]
    ns += [NUMW[w] for w in re.findall(r'\b(one|two|three|four|five|six|seven|eight|nine|ten|twenty)\b', label.lower()) if w in NUMW]
    return ns

# ---------------------------------------------------------------- the case
def case_rows(case):
    """-> rows keyed by (url, numbers or label): first sentence, levels, labels; and the unlinked sentences per level."""
    rows, order, unlinked = {}, [], []
    for p in case['parts']:
        for aud, text, findings in versions(p):
            for chunk in [text] + findings:
                held = []
                def hold(m): held.append((m.group(1), m.group(2))); return f'\x00{len(held)-1}\x00'
                marked = LINK.sub(hold, chunk)
                for sent in sentences(marked):
                    ids = [int(i) for i in re.findall(r'\x00(\d+)\x00', sent)]
                    for i in ids:
                        label, url = held[i]
                        shown = re.sub(r'\x00(\d+)\x00', lambda m: ('\x01' + held[int(m.group(1))][0] + '\x02') if int(m.group(1)) == i else held[int(m.group(1))][0], sent)
                        nums = label_nums(label)
                        key = (url, tuple(nums) if nums else label.lower())
                        r = rows.get(key)
                        if r is None:
                            r = rows[key] = dict(url=url, label=label, nums=nums, part=p['id'], title=p['title'], levels={}, labels=[])
                            order.append(key)
                        r['levels'].setdefault(aud, shown)
                        if label not in r['labels']: r['labels'].append(label)
                    if not ids:
                        unlinked.append(dict(part=p['id'], title=p['title'], level=aud, text=sent))
    return [rows[k] for k in order], unlinked

# ---------------------------------------------------------------- targets
_paper = {}
def paper_para(root, pn):
    ch, n = pn.split('.')
    if ch not in _paper: _paper[ch] = md_paras(root / CH[ch])
    ps = _paper[ch]
    return md_clean(ps[int(n) - 1]) if 0 < int(n) <= len(ps) else None

def best_sentence(cands, nums, context):
    ctx = toks(context)
    scored = []
    for s in cands:
        hit = sum(num_in(n, s) for n in nums)
        scored.append((hit, len(toks(s) & ctx), s))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    return scored[0][2] if scored else ''

def project_page_cells(text):
    """sentences of a project page, table rows split into cells, markdown stripped, with the raw line kept for the address."""
    out = []
    lines = text.split('\n'); sec = {}; start = 0
    for i, line in enumerate(lines + ['## end']):
        if line.startswith('#'):
            u = next((URL.findall(l)[0].rstrip('.,;') for l in lines[start:i] if URL.search(l) and not l.startswith('|') and 'OSOS' not in l[:0]), None)
            for j in range(start, i): sec[j] = u
            start = i
    for i, line in enumerate(lines):
        if not line.strip() or line.startswith(('#', '---', '<!--', ':::', 'title:', '|-', '| -')): continue
        raw = line
        body = re.sub(r'^\s*[-*]\s+', '', line)
        cells = [c for c in body.split('|')] if body.lstrip().startswith('|') else [body]
        for c in cells:
            c = c.strip()
            if not c: continue
            for s in sentences(md_clean(c)):
                out.append((s, raw, sec.get(i)))
    return out

URL = re.compile(r'https?://[^\s)>\]]+')
def source_address(slug, page, raw_line, sec_url=None):
    """the address of the original source where our page names one: a link in the same line, else the link of the named citation."""
    urls = [u.rstrip('.,;') for u in URL.findall(raw_line)]
    if urls: return urls[0], 'this line'
    cites = re.findall(r'[A-Z][\w-]+(?: et al\.)?,? (?:19|20)\d\d', raw_line) + re.findall(r'\(([^()]*(?:site|summary)[^()]*)\)', raw_line)
    for c in cites:
        c = c.split(',')[0] if re.search(r'\d{4}', c) else c
        for line in page.split('\n'):
            m = re.search(r'\[[^\]]*' + re.escape(c.split(' summarised')[0].strip()) + r'[^\]]*\]\((https?://[^)]+)\)', line)
            if m: return m.group(1), 'the citation named in the line'
        for line in page.split('\n'):
            if c in line and URL.search(line) and not line.startswith('|'): return URL.findall(line)[0].rstrip('.,;'), 'the citation named in the line'
    return (sec_url, 'first link of the same section') if sec_url else (None, None)

_srcpage = {}
def src_page(slug):
    if slug not in _srcpage:
        f = ROOT / f'site/projects/{slug}/{slug}.md'
        _srcpage[slug] = f.read_text(encoding='utf8') if f.exists() else None
    return _srcpage[slug]

def locate(project, row):
    """-> dict(kind, where, sentence, full, address, found, missing, note)"""
    url, nums = row['url'], row['nums']
    first = next(iter(row['levels'].values()))
    ctx = plain_marked(first) + ' ' + row['label']
    if url.startswith('#'):
        pn = url[1:]
        para = paper_para(PAPER_CASES[project], pn)
        if para is None: return dict(kind='paper', where=f'Paper paragraph {pn}', sentence=None, full=None, found=False, missing=nums, address=None)
        ss = sentences(para)
        s = best_sentence(ss, nums, ctx)
        miss = [n for n in nums if not num_in(n, para)]
        return dict(kind='paper', where=f'Paper paragraph {pn}', sentence=s, full=para, found=not miss, missing=miss, address=None, loose=[n for n in nums if n in para and not num_in(n, para)])
    if url.startswith('src:'):
        slug = url[4:]; page = src_page(slug)
        if page is None: return dict(kind='page', where=f'Page {slug}', sentence=None, full=None, found=False, missing=nums, address=None)
        cells = project_page_cells(page)
        cand = [c for c in cells if all(num_in(n, c[0]) for n in nums)] or cells
        best = best_sentence([c[0] for c in cand], nums, ctx)
        raw, sec_url = next((c[1], c[2]) for c in cand if c[0] == best)
        miss = [n for n in nums if not any(num_in(n, c[0]) for c in cells)]
        others = [c[0] for c in cand if c[0] != best and nums and all(num_in(n, c[0]) for n in nums)][:4]
        addr, addr_how = source_address(slug, page, raw, sec_url)
        return dict(kind='page', where=f'Our page {slug}', slug=slug, sentence=best, full=md_clean(re.sub(r'^\s*[-*]\s+', '', raw)) if not raw.lstrip().startswith('|') else None,
                    found=not miss, missing=miss, others=others, address=addr, address_how=addr_how, loose=[n for n in nums if n in page and n in miss])
    if url.startswith('finances:'):
        return dict(kind='ledger', where='The finances ledger (not a text)', sentence=None, full=None, found=True, missing=[], address=None)
    return dict(kind='?', where=url, sentence=None, full=None, found=False, missing=nums, address=None)

def plain_marked(s): return s.replace('\x01', '').replace('\x02', '')


# ---------------------------------------------------------------- reading aids written by hand (AI), per row: what the two sentences cannot settle
# kind 'cannot': an honest reader cannot judge the row from the two sentences; 'hint': judgeable, but one thing to keep in mind.
# They judge no fact; they say what is missing from the page. Keyed by (url, first number or label).
NOTES = {
 'wlf-propaganda': {
  ('#5.86', '4.1%'): ('cannot', 'The paper says "of the dataset"; the case says "of users". Whether the dataset counts users or tweets is not in either sentence (open question A-020).'),
  ('#5.86', '3.5%'): ('cannot', 'Same as the 4.1% row: "of the dataset" against "of users".'),
  ('#5.86', '0.2%'): ('cannot', 'Same as the 4.1% row: "of the dataset" against "of users".'),
  ('#5.127', '75%'): ('cannot', 'The paragraph carries a hand correction of 2026-12-09 (from "0.75%", justified by the thesis conclusion). The sentence shows 75%, but only the thesis conclusion, which is not on this sheet, can show the correction is right.'),
  ('#5.135', '7'): ('cannot', 'The paper dates the surge 18 January and says "seven weeks", but the figure it points to covers 15 to 29 January. The figure is not on this sheet, so the seven weeks cannot be read off. The case says "after a petition"; the paper says "correlates to a petition".'),
  ('#5.135', '18'): ('hint', 'The paper says "correlates to a petition". Check that the case does not say more than a correlation.'),
  ('#5.138', 'travel furthest'): ('cannot', 'The paper says these strategies "exerted the most significant influence on public discourse" and "seemed to be" the Monarchy\'s. Whether "travel furthest" means the same, and whether the paper measured reach or only that the terms appeared together, is not in the sentence.'),
  ('#5.138', 'shift what those users talked about'): ('cannot', 'Stronger than "seemed to be ... influence"? The words can be compared; whether the paper measured a shift or saw terms side by side needs the method chapter.'),
  ('#5.120', 'their own cause'): ('hint', 'The paragraph gives one worked example (Islamic Republic). Whether it holds for all three groups is a reading of the paragraph, not of one sentence.'),
  ('#5.120', 'its own agenda'): ('hint', 'Same as the other 5.120 row: one worked example in the paragraph.'),
  ('#7.8', 'appeared to have little influence'): ('hint', 'The paper gives no evidence for "minimal influence" in this paragraph; the row can only confirm that the case repeats the paper\'s hedge ("appears to").'),
  ('finances:wlf-propaganda', '191'): ('cannot', 'This is a ledger figure, not a paper sentence. The number in the case file is a placeholder that the build replaces with the ledger total; this sheet does not read the ledger.'),
 },
 'taiwan-digital-democracy': {
  ('src:taiwan-vtaiwan', '80%'): ('hint', '"No outside count was found" is a statement about what is absent; no sentence can show it.'),
  ('src:taiwan-vtaiwan', '2016'): ('hint', 'The page gives 23 May 2016 (pledge) and 25 October 2016 (regulation in force), in its table. "Made what citizens agreed on into a rule" is a reading of that row.'),
 },
}
PAGE_NOTE = 'The right-hand sentence is from our own earlier page, itself an AI draft. It shows that the case repeats the page. Whether the page repeats its original is checked at the address under it.'

def note_for(project, row):
    k1 = row['nums'][0] if row['nums'] else row['label']
    k2 = row['label']
    n = NOTES.get(project, {})
    return n.get((row['url'], k1)) or n.get((row['url'], k2))

def wc(t): return len(re.sub(r'[\x01\x02]', '', t).split()) if t else 0

SKIP_PARTS = {'turn'}
def claim_like(u):
    t = plain_marked(u['text']).strip()
    return not (u['part'] in SKIP_PARTS or t.endswith('?') or len(t.split()) < 4 or t.startswith('"I '))


# ---------------------------------------------------------------- the page
LV = {'plain': 'Simple', 'standard': 'Standard', 'expert': 'Expert'}
esc = html.escape
def mark_case(t):
    return esc(t).replace('\x01', '<mark>').replace('\x02', '</mark>')
def mark_nums(t, nums, label):
    t = esc(t)
    for n in sorted(set(nums), key=len, reverse=True):
        t = re.sub(r'(?<![\d.,])(' + re.escape(esc(n)) + r')(?![\d]|[.,]\d)', r'<mark>\1</mark>', t, count=3)
    for w, d in NUMW.items():
        if d in nums: t = re.sub(r'\b(' + w + r')\b', r'<mark>\1</mark>', t, flags=re.I)
    return t

CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1b;--mut:#5d5d58;--line:#d9d6cc;--card:#fff;--mark:#ffe58a;--warn:#fff1e0;--warnb:#c4660a;--ok:#eaf3ea;--acc:#17508a}
@media (prefers-color-scheme:dark){:root{--bg:#16181b;--fg:#ececea;--mut:#a3a39e;--line:#34373b;--card:#1e2125;--mark:#6b5a12;--warn:#3a2a14;--warnb:#e0913a;--ok:#1d2d20;--acc:#7db6f0}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
main{max-width:1100px;margin:0 auto;padding:16px 14px 60px}
h1{font-size:1.45rem;line-height:1.25;margin:.2em 0 .3em}h2{font-size:1.15rem;margin:1.6em 0 .4em;padding-top:.6em;border-top:2px solid var(--line)}
.lede{color:var(--mut);margin:.2em 0}.box{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin:10px 0}
.nums{display:flex;flex-wrap:wrap;gap:6px 18px;margin:10px 0;font-variant-numeric:tabular-nums}.nums b{font-size:1.1rem}
mark{background:var(--mark);color:inherit;padding:0 2px;border-radius:3px}
.row{background:var(--card);border:1px solid var(--line);border-radius:8px;margin:12px 0;overflow:hidden}
.row>header{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline;padding:8px 12px;border-bottom:1px solid var(--line);font-size:.9rem;color:var(--mut)}
.n{font:700 1.15rem/1 ui-monospace,Menlo,Consolas,monospace;color:var(--acc);min-width:2.2em}
.chip{border:1px solid var(--line);border-radius:10px;padding:0 7px;font-size:.78rem}
.cols{display:grid;grid-template-columns:1fr}@media(min-width:760px){.cols{grid-template-columns:1fr 1fr}.cols>div+div{border-left:1px solid var(--line)}}
.cols>div{padding:10px 12px}.cols>div+div{border-top:1px solid var(--line)}@media(min-width:760px){.cols>div+div{border-top:0}}
.lab{font-size:.78rem;text-transform:uppercase;letter-spacing:.04em;color:var(--mut);margin-bottom:3px}
.t{margin:0}.addr{margin:.5em 0 0;font-size:.86rem;word-break:break-all}.addr a{color:var(--acc)}
.aid{padding:8px 12px;border-top:1px solid var(--line);font-size:.92rem}.aid.cannot{background:var(--warn);border-left:4px solid var(--warnb)}.aid.hint{background:var(--ok)}
details{margin-top:.5em;font-size:.9rem}summary{cursor:pointer;color:var(--acc)}details p{margin:.4em 0}
.u{display:flex;gap:10px;padding:8px 0;border-bottom:1px solid var(--line)}.u .n{font-size:.95rem}.u p{margin:0}.u small{color:var(--mut)}
.reply{font:600 1rem ui-monospace,Menlo,Consolas,monospace;background:var(--card);border:1px dashed var(--line);padding:10px;border-radius:8px}
footer{color:var(--mut);font-size:.85rem;margin-top:30px}
"""

def build(project):
    src = (PAPER_CASES[project] / 'case.yml') if project in PAPER_CASES else ROOT / f'site/projects/{project}/case.yml'
    case = yaml.safe_load(src.read_text(encoding='utf8'))
    rows, unl = case_rows(case)
    for r in rows:
        r['t'] = locate(project, r); r['note'] = note_for(project, r)
    flagged = [r for r in rows if not r['t']['found']]
    rest = [r for r in rows if r['t']['found']]
    ordered = flagged + rest
    for i, r in enumerate(ordered, 1): r['no'] = i
    claims = [u for u in unl if claim_like(u)]
    seen = set(); simple_u, other_u = [], []
    for u in claims:
        key = re.sub(r'\W+', '', plain_marked(u['text']).lower())
        if key in seen: continue
        seen.add(key); (simple_u if u['level'] == 'plain' else other_u).append(u)
    # words to read, as laid out: each row's case sentence plus its target sentence
    for r in ordered:
        first = next(iter(r['levels'].values()))
        r['words'] = wc(first) + wc(r['t']['sentence'] or '')
    row_words = sum(r['words'] for r in ordered)
    distinct = {re.sub(r'\W', '', plain_marked(next(iter(r['levels'].values()))).lower()): wc(next(iter(r['levels'].values()))) for r in ordered}
    stats = dict(project=project, rows=len(ordered), flagged=len(flagged), rows_words=row_words, distinct_case_words=sum(distinct.values()),
                 unlinked_simple=len(simple_u), unlinked_other=len(other_u), unlinked_simple_words=sum(wc(u['text']) for u in simple_u),
                 unlinked_other_words=sum(wc(u['text']) for u in other_u),
                 cannot=[r['no'] for r in ordered if r['note'] and r['note'][0] == 'cannot'], hint=[r['no'] for r in ordered if r['note'] and r['note'][0] == 'hint'],
                 simple_rows=sum('plain' in r['levels'] for r in ordered), simple_rows_words=sum(r['words'] for r in ordered if 'plain' in r['levels']))
    stats['total_words'] = row_words + stats['unlinked_simple_words']
    h = []
    A = h.append
    A(f'<!doctype html><html lang="en" dir="ltr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Review sheet: {esc(project)}</title><style>{CSS}</style></head><body><main>')
    A(f'<p class="lede">Review sheet, local only. Made by tools/review_sheet.py from the case file and its sources. It judges nothing.</p>')
    A(f'<h1>{esc(case["question"])}</h1>')
    A(f'<p class="lede">Case: {esc(project)} · made by {esc(case.get("made_by",""))} · reviewed by a person: <b>{"yes" if case.get("human_reviewed") else "no"}</b></p>')
    A('<div class="box"><b>What to do.</b> Read each row: left, what the case says; right, the sentence it points to. Rows that do not hold: write their numbers. '
      'Answer in one line, for example <i>all right except 4 and 9</i>. A row you cannot judge from the two sentences is marked; say so rather than guess.</div>')
    A(f'<div class="nums"><span><b>{stats["rows"]}</b> linked rows</span><span><b>{stats["unlinked_simple"]}</b> sentences with no link</span>'
      f'<span><b>{stats["total_words"]:,}</b> words to read</span><span><b>{len(stats["cannot"])}</b> rows cannot be judged from the two sentences</span></div>')
    # 1 unlinked
    A(f'<h2 id="unlinked">1. Said, but no link ({len(simple_u)})</h2><p class="lede">Sentences of the Simple level that state something and point nowhere. A person decides whether each needs a source.</p>')
    for i, u in enumerate(simple_u, 1):
        A(f'<div class="u"><span class="n">U{i}</span><p>{esc(plain_marked(u["text"]))}<br><small>part: {esc(u["title"])}</small></p></div>')
    if other_u:
        A(f'<details><summary>{len(other_u)} more at Standard and Expert level ({stats["unlinked_other_words"]} words)</summary>')
        for i, u in enumerate(other_u, len(simple_u) + 1):
            A(f'<div class="u"><span class="n">U{i}</span><p>{esc(plain_marked(u["text"]))}<br><small>{LV[u["level"]]} · part: {esc(u["title"])}</small></p></div>')
        A('</details>')
    # 2 not found
    A(f'<h2 id="notfound">2. Number not found in the target ({len(flagged)})</h2>')
    if not flagged: A('<p class="lede">None. Every number written in the case is found as a whole number in the paragraph or page it links to. That is a text match, not a judgement that the number means the same thing.</p>')
    # 3 rows
    def card(r):
        t = r['t']; first_lv = next(iter(r['levels'])); sent = r['levels'][first_lv]
        chips = ''.join(f'<span class="chip">{LV[l]}</span>' for l in r['levels'])
        cls = r['note'][0] if r['note'] else ''
        o = [f'<section class="row" id="r{r["no"]}"><header><span class="n">{r["no"]}</span><span>part: {esc(r["title"])}</span>{chips}</header><div class="cols">']
        o.append(f'<div><div class="lab">The case says ({LV[first_lv]})</div><p class="t">{mark_case(sent)}</p>')
        others = [l for l in r['levels'] if l != first_lv]
        o.append('</div>')
        o.append(f'<div><div class="lab">{esc(t["where"])}</div>')
        if t['sentence']:
            o.append(f'<p class="t">{mark_nums(t["sentence"], r["nums"], r["label"])}</p>')
        else:
            o.append('<p class="t"><i>No sentence to show.</i></p>')
        if t.get('address'):
            o.append(f'<p class="addr">Original source named on our page ({esc(t["address_how"])}): <a href="{esc(t["address"])}" rel="noreferrer">{esc(t["address"])}</a></p>')
        elif t['kind'] == 'page':
            o.append('<p class="addr">Our page names no address for this line.</p>')
        if t.get('full') and t['full'] != t['sentence']:
            o.append(f'<details><summary>whole {"paragraph" if t["kind"]=="paper" else "line"}</summary><p>{mark_nums(t["full"], r["nums"], r["label"])}</p></details>')
        if t.get('others'):
            o.append('<details><summary>other places on the page with the number</summary>' + ''.join(f'<p>{mark_nums(x, r["nums"], r["label"])}</p>' for x in t['others']) + '</details>')
        o.append('</div></div>')
        if r['note']: o.append(f'<div class="aid {cls}"><b>{"Cannot be judged from these two sentences." if cls=="cannot" else "Keep in mind."}</b> {esc(r["note"][1])}</div>')
        elif t['kind'] == 'page': o.append(f'<div class="aid hint">{esc(PAGE_NOTE)}</div>')
        o.append('</section>')
        return ''.join(o)
    for r in flagged: A(card(r))
    A(f'<h2 id="rows">3. Linked claims ({len(rest)})</h2><p class="lede">In the order of the case. Standard and Expert wording is shown only where it links something the Simple level does not; the chips say where a row occurs.</p>')
    for r in rest: A(card(r))
    A('<h2 id="reply">Your answer</h2><div class="reply">I read the case against its sources: all right / wrong rows: ______ ; could not judge: ______ ; sentences with no link that need one: U__</div>')
    A('<footer>Paragraph numbers are those of the paper on /en/print/. Words counted as laid out: each row\'s two sentences, whole paragraphs not counted.</footer></main></body></html>')
    return ''.join(h), stats

if __name__ == '__main__':
    project = sys.argv[1]
    page, stats = build(project)
    out = ROOT / 'dev/review'; out.mkdir(parents=True, exist_ok=True)
    (out / f'{project}.html').write_text(page, encoding='utf8')
    print(json.dumps(stats, indent=1)); print('wrote', out / f'{project}.html')
