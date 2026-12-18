"""Public item projection. Run after the graph, problems and papers hooks."""
from collections import defaultdict
from datetime import date
from functools import lru_cache
from html import escape as esc
import json
from pathlib import Path
import re
import subprocess
import sys

import yaml
import translate

ROOT = Path(__file__).resolve().parents[1]
PO = ROOT / 'locales/fa/LC_MESSAGES'
LISTS = {'ideas': ('idea', 'decision', 'proposal'), 'questions': ('question',), 'problems': ('problem',)}
FACETS = dict(kind='kind', status='status', project='projects', topic='topics',
              language='languages', reviewed='review')
SORTS = ('recent', 'newest', 'linked', 'help')
SIZE = 50
READER_QUESTIONS = ROOT/'site/reader-questions.yml'


def read(path):
    return yaml.safe_load((ROOT / path).read_text())


def persian(value):
    # Keep suffixes separated even in older translations.
    value = re.sub(r'\b(پیشنهاد|ادعا|خطا|ابزار|کار|مرکز|تصویر|نیاز|ویدیو|نظر|دستیار|ویرایشگر|رکورد|پیوند|مستند|نمودار|نقد|الگو|کاربرد|نما)ها', r'\1‌ها', value)
    return value.translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))


def number(value, lang):
    return persian(str(value)) if lang == 'fa' else str(value)


@lru_cache(None)
def catalog(name):
    path = PO / (name + '.po')
    if not path.exists():
        return {}
    return {b['msgid'].strip().strip('*'): persian(b['msgstr'].strip().strip('*'))
            for b in translate.parse_blocks(path.read_text())
            if b['msgid'] and b['msgstr'] and not b['obsolete'] and 'fuzzy' not in b['flags']}


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True)


def dates(paths):
    """Batch single-file records. Compare sections across revisions of the shared ledgers."""
    days = defaultdict(list)
    for line in git('log', '--format=@%cs', '--name-only', '--', *sorted(paths)).splitlines():
        if line.startswith('@'):
            day = line[1:]
        elif line:
            days[line].append(day)
    for path in ('site/decisions.md', 'site/explorations.md'):
        previous = {}
        for line in git('log', '--reverse', '--format=%cs %H', '--', path).splitlines():
            day, rev = line.split()
            current = {}
            scope = 'osos'
            for part in re.split(r'(?m)(?=^#{2,3} )', git('show', rev + ':' + path)):
                heading = re.match(r'## ([a-z][a-z0-9-]*):', part)
                if heading:
                    scope = heading[1]
                record = re.match(r'### ([IDQEP]-\d+)', part)
                if record:
                    key = scope + '/' + record[1]
                    current[key] = part.strip()
                    if previous.get(key) != current[key]:
                        days[key].append(day)
            previous = current
    # The idea bank stores one wording override per line.
    for line in git('log','--format=@%cs','-p','-U0','--','site/map/ideas.yml').splitlines():
        if line.startswith('@') and not line.startswith('@@'):
            day = line[1:]
        match = re.match(r'^[+-]  (I-\d+):',line)
        if match:
            days['osos/'+match[1]].append(day)
    return days


def plain(value):
    value = ' '.join(value.split())
    value = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', value)
    value = re.sub(r'\b(?:[a-z-]+/)?[A-Z]{1,3}-\d+\b|\S*(?:/home/|/tmp/|/var/|site/|tools/|docs/)\S*', '', value)
    return ' '.join(value.replace('**', '').replace('`', '').split())


def short(value):
    value = plain(value)
    return value if len(value) <= 165 else value[:164].rsplit(' ', 1)[0] + '…'


def proposal_questions(path):
    """Structured proposals own their questions. Older proposals only have a Markdown list."""
    if path.suffix == '.yml':
        for q in read(path).get('questions', []):
            yield q['text'], path
        return
    explanation = path.with_name(path.stem+'-explanation.md')
    if (ROOT/explanation).exists():
        section = (ROOT/explanation).read_text().partition('## Research questions\n')[2].split('\n## ')[0]
        for question in re.findall(r'^- (?:\*\*.*?\*\* )?(.+)',section,re.M):
            yield plain(question), explanation


def slugify(title):
    return re.sub('[^a-z0-9]+','-',plain(title).lower()).strip('-')[:112].rstrip('-')


def collect(dist):
    graph = json.loads((dist/'api/graph-views.json').read_text())
    papers = json.loads((dist/'api/papers.json').read_text())
    source = read('site/map/graph.yml')
    records = {r['scope']+'/'+r['id']: r for r in source['records'] + source['explorations']}
    projects = {p['slug']: p for p in source['projects'] if not p.get('blind')}
    nodes = {n['id']: n for n in graph['nodes']}
    edges = defaultdict(set)
    answers = defaultdict(set)
    for a, rel, b in graph['edges']:
        edges[a].add(b)
        edges[b].add(a)
        if rel == 'answers' and nodes.get(a, {}).get('kind') == 'decision':
            answers[b].add(a)
    rows, detail = {}, {}

    def add(key, kind, obj, url, path, status, summary, title_fa='', summary_fa='',
            project=(), topics=(), count=0, reviewed=False, credits=(), legacy=()):
        related = edges[key]
        names = {nodes[k]['title'] for k in related if k in nodes and nodes[k]['kind'] == 'person'
                 and not re.search(r'[/@\\]|\b[A-Z]-\d+',nodes[k]['title'])}
        names.update(credits)
        labels = {nodes[k]['title'] for k in related if k.startswith('topic/') and k in nodes}
        labels.update(nodes.get('topic/'+t, {}).get('title', t.replace('-', ' ')) for t in topics)
        pr = sorted({projects[p]['title'] for p in set(project) | related if p in projects})
        title_fa = plain(title_fa or obj.get('title_fa') or '')
        translated = catalog('items')
        summary_fa = summary_fa or obj.get('summary_fa') or translated.get(short(summary))
        available = bool(title_fa) or ("/entry/" in url and bool(translated.get(plain(obj["title"]))))
        title_fa = title_fa or translated.get(plain(obj['title']))
        if not re.fullmatch(r'/en/(?:[a-z0-9][a-z0-9-]*/)+',url):
            raise ValueError('Unsafe item route')
        rows[key] = dict(kind=kind, title=plain(obj['title']), title_fa=persian(title_fa or "") or None,
                         summary=short(summary), summary_fa=persian(short(summary_fa or '')) or None,
                         status=status, projects=pr, topics=sorted(labels), url=url,
                         review='reviewed' if reviewed else 'draft', languages=['en','fa'] if available else ['en'],
                         counts=dict(answers=count, facts=len(obj.get('facts') or []),
                                     positions=len(obj.get('statements') or []), contributors=len(names)))
        detail[key] = dict(path=path, people=sorted(names), legacy=legacy, body=plain(summary))

    titles = catalog('decisions')
    tried = catalog('explorations')
    bank = read('site/map/ideas.yml')
    hidden = set(bank['hidden'])
    for key, n in nodes.items():
        kind = n['kind']
        if key.startswith('open/') and kind in ('idea','question','problem'):
            title = n.get('title') or short(n['sentence'])
            url = f'/en/{kind}s/entry/{slugify(title)}/'
            add(key,kind,dict(n,title=title),url,'site/map/contributions.yml',
                n.get('stage','proposed'),n['sentence'],legacy=())
        elif kind == 'proposal':
            slug = key.split('/')[1]
            path = Path(n['file'])
            structured = Path('site/proposals')/(slug+'.yml')
            record = read(structured) if (ROOT/structured).exists() else {}
            heading = re.search(r'^# (.+)', (ROOT/path).read_text(), re.M)
            fa = catalog(str(path.with_suffix(''))[5:]).get(heading[1]) if heading else None
            if record:
                path = structured
            add(key,kind,n,f'/en/{slug}/',str(path),n['status'],n['sentence'],fa,
                reviewed=record.get('reviewed_by_person') is True,project=record.get('related_projects',[]))
            for question, file in proposal_questions(path):
                qkey = key+'/'+question
                edges[key].add(qkey)
                edges[qkey].update({key} | {k for k in edges[key] if k in projects or k.startswith('topic/')})
                url = '/en/questions/entry/'+slugify(question)+'/'
                add(qkey,'question',{'title':question},url,str(file),'open',n['title'],
                    summary_fa=fa)
        elif key in records:
            r = records[key]
            if r.get('kind') == 'issue' or r['id'] in hidden:
                continue
            scope = r['scope']
            explore = kind == 'exploration'
            fa = titles.get(r['title'])
            if explore:
                kind = 'idea'
                fa = next((v.split('·')[-1].strip() for t,v in tried.items()
                           if t.startswith(r['id']+' ·')), None)
            slug = slugify(n['title'])
            section = 'ideas' if kind == 'decision' else kind+'s'
            legacy = [f'/en/records/{key}/', '/en/record/'+key.lower().replace('/', '-')+'/']
            if kind == 'question' and answers[key]:
                legacy.append('/en/questions/'+key.lower().replace('/', '-')+'/')
            add(key, kind, n, f'/en/{section}/entry/{slug}/', n.get('file') or 'site/decisions.md',
                r.get('status') or r['outcome'], n.get('sentence') or r['title'], fa,
                project=[scope], count=len(answers[key]), legacy=legacy,
                reviewed=r.get('human_reviewed') is True or r.get('reviewed_by_person') is True)
            if scope == 'osos' and r['id'] in bank['ideas']:
                detail[key]['files'] = [detail[key]['path'],'site/map/ideas.yml']
            detail[key]['why'] = [plain(x) for x in n.get('why', []) if not re.search(r'[/@]|\b[A-Z]-\d', x)]
    for file in sorted((ROOT/'site/problems').glob('*.yml')):
        p = read(file)
        key = 'problem/'+p['id']
        for target in ['proposal/'+x['slug'] for x in p.get('proposals', [])] + ['problem/'+p.get('parent','')]:
            edges[key].add(target)
            edges[target].add(key)
        add(key, 'problem', p, '/en/problems/'+file.stem+'/', str(file.relative_to(ROOT)),
            p['stage'], p['summary'], project=[p.get('case')], topics=p.get('knowledge', []),
            reviewed=p.get('human_reviewed') is True,
            credits=['The author'] if p.get('raised_by','').startswith('The author') else [])
    for link in read('site/map/idea-problem-links.yml')['links']:
        if link['state'] == 'accepted':
            a, b = 'osos/'+link['idea'], 'problem/'+link['problem']
            edges[a].add(b)
            edges[b].add(a)
    for file in sorted((ROOT/'site/qa/qa').glob('*.yml')):
        q = read(file)
        key = 'qa/'+file.stem
        for target in q['asks_about']:
            edges[key].add(target)
            edges[target].add(key)
        aa = q.get('answers') or []
        fa = q.get('fa') or {}
        add(key, 'question', q, '/en/questions/'+file.stem+'/', str(file.relative_to(ROOT)),
            q['status'], aa[0]['short'] if aa else '', fa.get('title'), fa.get('short'),
            project=['qa'], count=len(aa), reviewed=bool(aa) and all(
                a['status'] in ('checked','accepted') and a.get('checked_by') for a in aa))
    for file in sorted((ROOT/'site/projects').glob('*/case.yml')):
        project = file.parent.name
        if project not in projects or project == 'wlf-propaganda':
            continue
        case = read(file)
        if case.get('question'):
            question = case['question']
            key = 'case/'+project
            add(key,'question',dict(title=question),'/en/questions/entry/'+slugify(question)+'/',
                str(file.relative_to(ROOT)),'answered',case['parts'][0]['text'],project=[project],
                topics=projects[project]['topics'],count=1,reviewed=case.get('human_reviewed') is True)
            detail[key]['case'] = project
    for slug, q in papers['questions'].items():
        pairs = q['papers']
        ids = [p for p, item in pairs]
        files = [f'site/projects/{p}/paper.yml' if (ROOT/f'site/projects/{p}/paper.yml').exists()
                 else 'site/map/papers.yml' for p in ids]
        actual = [a['answer'] for p,a in pairs if not a.get('open')]
        key = 'research/'+slug
        add(key, 'question', q, q['url'], files[0], 'open' if len(actual)<len(ids) else 'answered',
            (actual or [pairs[0][1]['answer']])[0], project=ids, count=len(actual),
            topics={t for p in ids for t in projects[p]['topics']})
        detail[key]['files'] = files
    # Newer readers also publish plain-language answers, distinct from the
    # research questions. Only index entries the reader actually renders.
    if READER_QUESTIONS.is_file():
        public = read(READER_QUESTIONS)

        def reader_entry(entry, project, source, research=None):
            title, answer = entry['en'][:2]
            fa_title, fa_answer = entry['fa'][:2]
            slug = slugify(title)
            key = 'reader/'+slug
            if research:
                edges[key].add(research)
                edges[research].add(key)
            add(key, 'question', dict(title=title), '/en/questions/entry/'+slug+'/',
                'site/reader-questions.yml', 'answered', answer, fa_title, fa_answer,
                project=[project], topics=projects[project]['topics'], count=1)
            detail[key].update(body_fa=persian(plain(fa_answer)), source=source)

        for entry in public['faq']:
            reader_entry(entry, 'osos', 'faq/')
        for research, question in papers['questions'].items():
            for project, _ in question['papers']:
                entry = public['papers'].get(project, {}).get(research)
                if entry and project in projects:
                    reader_entry(entry, project, f'papers/{project}/questions/', 'research/'+research)

    history = dates({p for d in detail.values() for p in d.get('files',[d['path']])})
    for key, row in rows.items():
        d = detail[key]
        days = history[key] or [day for p in d.get('files',[d['path']]) for day in history[p]]
        d['links'] = sorted((rows[k] for k in edges[key] if k in rows and k != key),
                            key=lambda x:(x['kind'], x['title']))
        row['counts']['linked'] = len(d['links'])
        row.update(created=min(days, default=None), updated=max(days, default=None))
    if len({r['url'] for r in rows.values()}) != len(rows):
        raise ValueError('Duplicate public item route')
    return list(rows.values()), {r['url']:detail[k] for k,r in rows.items()}


def write(dist, url, text):
    path = dist/url.strip('/')
    if url.endswith('/'):
        path = path/'index.html'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')


LABELS = {'faq':'FAQ', 'recent':'Recently active', 'linked':'Most linked', 'help':'Needs help',
          'draft':'AI draft', 'reviewed':'Reviewed by a person', 'en':'English', 'fa':'Persian'}


def label(lang, value):
    word = LABELS.get(value, value.replace('-', ' ').capitalize() if value.islower() else value)
    return catalog('items').get(word, word) if lang == 'fa' else word


def local(row, field, lang):
    return row.get(field+'_fa') if lang == 'fa' and row.get(field+'_fa') else row[field]


def href(row, lang):
    return row['url'].replace('/en/', '/fa/', 1) if lang == 'fa' and 'fa' in row['languages'] else row['url']


def anchor(url, title):
    return f'<a href="{esc(url)}">{esc(title)}</a>'


@lru_cache(None)
def display_day(day, lang):
    if lang == 'en' or not day:
        return day or '—'
    # Solar Hijri conversion via 33-year cycles from Gregorian 1600-01-01.
    days = (date.fromisoformat(day) - date(1600, 1, 1)).days - 79
    cycles, days = divmod(days, 12053)
    blocks, days = divmod(days, 1461)
    year = 979 + cycles*33 + blocks*4
    if days >= 366:
        years, days = divmod(days-1, 365)
        year += years
    month, day = divmod(days, 31) if days < 186 else divmod(days-186, 30)
    month += 1 if days < 186 else 7
    return f'{year}/{month:02}/{day+1:02}'.translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))


def order(rows, sort):
    if sort == 'linked':
        return sorted(rows, key=lambda r:-r['counts']['linked'])
    if sort == 'help':
        return sorted(rows, key=lambda r:(r['review']=='reviewed', r['counts']['answers']>0,
                                          r['counts']['contributors']))
    field = 'created' if sort == 'newest' else 'updated'
    return sorted(rows, key=lambda r:r[field] or '', reverse=True)


def values(row, facet):
    value = row[FACETS[facet]]
    return value if isinstance(value, list) else [value]


def document(lang, title, body):
    direction = 'rtl' if lang == 'fa' else 'ltr'
    return f'''<!doctype html><html lang="{lang}" dir="{direction}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · OSOS</title><link rel="stylesheet" href="/en/_app/items.css">
<script defer src="/en/_app/items.js"></script></head><body>
<main id="main" class="items">{body}</main></body></html>'''


def render_row(r, lang):
    def tr(word):
        return esc(label(lang, word))
    chips = ''.join(f'<span class="item-{k}">{tr(r[k])}</span>' for k in ('kind','status','review'))
    counts = ' · '.join(f'{tr("Links" if k=="linked" else k)} {number(n,lang)}' for k,n in r['counts'].items())
    projects = ' · '.join(map(tr, r['projects']))
    only = tr('Only in English') if lang == 'fa' and 'fa' not in r['languages'] else ''
    def direction(field):
        return ' lang="en" dir="ltr"' if lang == 'fa' and not r[field+'_fa'] else ''
    return (f'<li class="item-row"><h2{direction("title")}>{anchor(href(r,lang),local(r,"title",lang))}</h2>'
            f'<p class="item-summary"{direction("summary")}>{esc(local(r,"summary",lang))}</p>'
            f'<div class="item-meta">{chips}<span class="item-project">{projects}</span>'
            f'<span class="item-counts">{counts}</span> <time datetime="{r["updated"] or ""}">'
            f'{tr("Updated")} {display_day(r["updated"],lang)}</time><span>{only}</span></div></li>')


def lists(dist, rows, lang, name):
    def tr(word):
        return esc(label(lang, word))
    base = f'/{lang}/{name}/'
    title = label(lang,name)
    nav = [*LISTS,'projects','papers','faq','ask','idea-map']
    header = '<nav class="item-nav">'+' · '.join(anchor(f'/{lang}/{k}/', label(lang,k)) for k in nav)+'</nav>'
    header += f'<h1>{esc(title)}</h1><p>{tr("AI drafts have not been reviewed by a person.")}</p>'
    if name == 'problems':
        header += '<p id="area-platform">'+anchor('/explore/#/osos/open-problems',label(lang,'Platform'))+'</p>'
    markup = {r['url']:render_row(r,lang) for r in rows}
    directory = base+'browse/'
    browse = anchor(directory,label(lang,'Browse by'))
    reset = anchor(base,label(lang,'Reset'))

    def pages(group, url, caption, controls=''):
        total = len(group)
        def page(number):
            return url if number == 1 else url+f'page/{number}/'
        for start in range(0,max(total,1),SIZE):
            n = start//SIZE+1
            prev = anchor(page(n-1),label(lang,'Previous')) if n>1 else ''
            nxt = anchor(page(n+1),label(lang,'Next')) if start+SIZE<total else ''
            chunk = ''.join(markup[r['url']] for r in group[start:start+SIZE])
            top = controls if n==1 and controls else f'<p>{esc(caption)} {reset} · {browse}</p>'
            body = (header+top+f'<p class="item-total" role="status">{tr("Results")} {number(total,lang)} · {tr("Page")} {number(n,lang)}</p>'
                    f'<ol class="item-list" start="{start+1}">{chunk}</ol><nav class="item-pages">{prev} {nxt}</nav>')
            write(dist,page(n),document(lang,title,body))

    choices = ''
    selects = ''
    for key in [*FACETS,'sort']:
        buckets = defaultdict(list)
        if key == 'sort':
            for value in SORTS:
                buckets[value] = order(rows,value)
        else:
            for r in rows:
                for value in values(r,key):
                    buckets[value].append(r)
        heading = label(lang,key.capitalize())
        choices += f'<h2>{esc(heading)}</h2>'
        options = '' if key=='sort' else f'<option value="">{tr("All")} ({number(len(rows),lang)})</option>'
        seen = set()
        for value in (SORTS if key=='sort' else sorted(buckets)):
            group = buckets[value]
            slug = slugify(value) or 'other'
            if slug in seen:
                suffix = 2
                while f'{slug}-{suffix}' in seen:
                    suffix += 1
                slug += f'-{suffix}'
            seen.add(slug)
            url = directory+key+'/'+slug+'/'
            caption = label(lang,value)
            text = caption + ('' if key=='sort' else f' ({number(len(group),lang)})')
            choices += anchor(url,text)+' '
            options += f'<option value="{esc(value)}">{esc(text)}</option>'
            pages(group,url,heading+' · '+caption)
        selects += f'<label>{esc(heading)}<select name="{key}">{options}</select></label>'
    write(dist,directory,document(lang,title,header+reset+choices))
    words = {k:label(lang,k) for k in ['Results','Page','Previous','Next','Updated','Only in English','All',
                                       'answers','facts','positions','contributors','linked']}
    words['linked'] = label(lang,'Links')
    controls = (f'<form hidden class="item-filter" action="{base}"><label>{tr("Search")}'
                f'<input type="search" name="q"></label>{selects}<button>{tr("Search")}</button> {reset}</form>'
                f'{browse}<script type="application/json" id="item-labels">{dump(words)}</script>')
    pages(rows,base,'',controls)


def details(dist, rows, detail):
    for r in rows:
        d = detail[r['url']]
        name = next(k for k,v in LISTS.items() if r['kind'] in v)
        for lang in ('en','fa'):
            def tr(word):
                return esc(label(lang, word))
            title = local(r,'title',lang)
            back = f'<nav class="item-back">{anchor(f"/{lang}/{name}/",label(lang,name))}</nav>'
            people = ' · '.join(map(tr,d['people'])) or tr('No public credits')
            block = f'<aside class="item-context"><h2>{tr("Who worked on this")}</h2><p>{people}</p>'
            block += f'<h2>{tr("Linked items")}</h2>'
            if not d['links']:
                block += f'<p>{tr("No linked items")}</p>'
            for kind in sorted({x['kind'] for x in d['links']}):
                block += f'<h3>{tr(kind)}</h3><ul>'
                for other in d['links']:
                    if other['kind']==kind:
                        block += '<li>'+anchor(href(other,lang),local(other,'title',lang))+'</li>'
                block += '</ul>'
            history = '/git/osos/osos/commits/branch/main/'
            files = list(dict.fromkeys(d.get('files',[d['path']])))
            for i, path in enumerate(files,1):
                suffix = ' '+number(i,lang) if len(files)>1 else ''
                block += (' · ' if i>1 else '')+anchor(history+path, label(lang,'History')+suffix)
            block += ' · '+anchor(f'/{lang}/feeds/site.atom', label(lang,'Follow site'))+'</aside>'
            for orig in [r['url'], *d['legacy']]:
                url = orig.replace('/en/',f'/{lang}/')
                path = dist/url.strip('/')/'index.html'
                if '/entry/' in orig:
                    if lang not in r['languages']:
                        continue
                    body = f'<h1>{esc(title)}</h1><p>{tr(r["status"])} · {tr(r["review"])}</p>'
                    text = d['body'] if lang=='en' else d.get('body_fa',local(r,'summary',lang))
                    body += f'<p>{esc(text)}</p>'
                    if d.get('source'):
                        body += anchor(f'/{lang}/'+d['source'],tr('FAQ') if d['source']=='faq/' else tr('Questions'))
                    if d.get('case'):
                        body += anchor(f'/{lang}/projects/{d["case"]}/',tr('Project'))
                    if lang == 'en':
                        body += ''.join('<p>'+esc(x)+'</p>' for x in d.get('why',[]) if x)
                    write(dist,url,document(lang,title,back+body+block))
                elif path.is_file():
                    html = re.sub(r'<!--items-->.*?<!--/items-->', '', path.read_text(), flags=re.S)
                    html = re.sub(r'<main\b[^>]*>',lambda m:m[0]+'<!--items-->'+back+'<!--/items-->',html,count=1)
                    extra = '<script defer src="/en/_app/items.js"></script>'
                    html = html.replace('</main>','<!--items-->'+block+extra+'<!--/items--></main>',1)
                    path.write_text(html)


def build(dist, rows=None):
    if rows is None:
        rows, detail = collect(dist)
        details(dist,rows,detail)
    rows = order(rows,'recent')
    write(dist,'/api/items.json',dump(rows))
    for name,kinds in LISTS.items():
        subset = [r for r in rows if r['kind'] in kinds]
        for kind in kinds:
            write(dist,'/api/items/'+kind+'.json',dump([r for r in subset if r['kind']==kind]))
        for lang in ('en','fa'):
            lists(dist,subset,lang,name)
    for lang in ('en','fa'):
        path = dist/lang/'idea-map/index.html'
        if path.exists() and 'class="item-door"' not in path.read_text():
            door = '<p class="item-door">'+anchor(f'/{lang}/ideas/',label(lang,'Ideas'))+'</p>'
            path.write_text(re.sub(r'<main\b[^>]*>',lambda m:m[0]+door,path.read_text(),count=1))
    for asset in ('items.js','items.css'):
        write(dist,'/en/_app/'+asset,(ROOT/'shell'/asset).read_text())


if __name__ == '__main__':
    build(Path(sys.argv[1]))
