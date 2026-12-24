"""Public item projection. Run after the graph, problems and papers hooks."""
import brand
from collections import Counter, defaultdict
from datetime import date, timedelta
from functools import lru_cache
from html import escape as esc
import json
from pathlib import Path
import re
import subprocess
import sys

from urllib.parse import urlencode

import yaml
import item_feeds
import problems
import translate
from contribution_door import context as contribution_link, live_kinds, status_page
from say import discussion, project_lineage

ROOT = Path(__file__).resolve().parents[1]
PO = ROOT / 'locales/fa/LC_MESSAGES'
LISTS = {'problems':'problem', 'questions':'question', 'ideas':'idea'}
FACETS = dict(area='area', status='status', needs='needs', project='project', topic='topic',
              lang='languages', checked='review', origin='origin')
TABS = ('open','help','new','active','closed')
SIZE = 50
READER_QUESTIONS = ROOT/'site/reader-questions.yml'


def read(path):
    return brand.expand(yaml.safe_load((ROOT / path).read_text()))


def persian(value):
    # Keep suffixes separated even in older translations.
    value = re.sub(r'\b(پیشنهاد|ادعا|خطا|ابزار|کار|مرکز|تصویر|نیاز|ویدیو|نظر|دستیار|ویرایشگر|رکورد|پیوند|مستند|نمودار|نقد|الگو|کاربرد|نما)ها', r'\1‌ها', value)
    return value.translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))


def number(value, lang):
    text = f'{value:,}' if isinstance(value,int) else str(value)
    return persian(text.replace(',', '٬')) if lang == 'fa' else text


@lru_cache(None)
def catalog(name):
    path = PO / (name + '.po')
    if not path.exists():
        return {}
    out = {b['msgid'].strip().strip('*'): persian(b['msgstr'].strip().strip('*'))
           for b in translate.parse_blocks(path.read_text())
           if b['msgid'] and b['msgstr'] and not b['obsolete'] and 'fuzzy' not in b['flags']}
    # Titles follow site/brand.yml; keep their translations when the public name changes.
    names = [('OSOS', 'اوسوس'), (brand.PREVIOUS['en'], brand.PREVIOUS['fa'])]
    for msgid, msgstr in list(out.items()):
        for old_en, old_fa in names:
            if old_en in msgid:
                out.setdefault(msgid.replace(old_en, brand.EN), msgstr.replace(old_fa, brand.FA))
    return out


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True)


def dates(paths):
    """Batch single-file records. Compare sections across revisions of the shared ledgers."""
    days = defaultdict(list)
    # Reparenting for the comparison page is not activity on the live list.
    # Preserve the last content dates at the two former addresses as well.
    live = {p for p in paths if p.startswith('site/problems/')}
    for batch, opts in ((paths - live, ()), (live, ('--no-renames', '--diff-filter=AM', '-G',
                        '^(title|summary|plain|  |facts|layman|stage|owner|answer|knowledge|unknown|proposals|statements)'))):
        if not batch:
            continue
        for line in git('log', '--format=@%cs', '--name-only', *opts, '--', *sorted(batch)).splitlines():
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
            yield q['id'], q, path
        return
    explanation = path.with_name(path.stem+'-explanation.md')
    if (ROOT/explanation).exists():
        section = (ROOT/explanation).read_text().partition('## Research questions\n')[2].split('\n## ')[0]
        for i,question in enumerate(re.findall(r'^- (?:\*\*.*?\*\* )?(.+)',section,re.M),1):
            yield str(i), {'text':plain(question)}, explanation


def slugify(title):
    return re.sub('[^a-z0-9]+','-',plain(title).lower()).strip('-')[:112].rstrip('-')


CONFIG = read('site/items.yml')
AREAS = {a['id']:a for a in read('site/map/areas.yml')['areas']}


def public_id(key):
    # Source namespaces keep otherwise identical local keys distinct.
    value = re.sub(r'^(?:osos|problem)/', '', key).replace('/', '-').lower()
    if not re.fullmatch('[a-z0-9][a-z0-9-]*', value):
        raise ValueError('Unsafe item id')
    return value


def needs(record, kind, marks=None, required_fa=False):
    """Only explicit gaps and published station marks are evidence."""
    marks = marks or {}
    answers = [a for a in record.get('answers') or [] if isinstance(a,dict)]
    facts = [f for f in record.get('facts') or [] if isinstance(f,dict)]
    if isinstance(record.get('answer'),dict):
        answers.append(record['answer'])
    result = []
    if (marks.get('known') == 'part' or
            any(k in f and not f[k] for f in facts+answers for k in ('source','sources'))):
        result.append('sources')
    if kind == 'problem':
        if record.get('stage') == 'reactions' and marks.get('views') == 'empty':
            result.append('view')
        if record.get('stage') in ('synthesis','answer') and record.get('proposals') == []:
            result.append('proposal')
    if kind == 'question' and record.get('status') == 'open':
        result.append('proposal')
    if (any(k in record and not record[k] for k in ('fa','title_fa','summary_fa'))
            or required_fa and not (record.get('title_fa') or record.get('fa'))):
        result.append('fa')
    if record.get('owner') == 'not set yet':
        result.append('owner')
    if record.get('human_reviewed') is False or any(a.get('status') in ('draft','ai-draft') for a in answers):
        result.append('check')
    return result


def state(status):
    if status in ('aside','dropped','rejected','set-aside','duplicate'):
        return 'aside'
    if status in ('done','answered','resolved','closed','accepted','checked','decided','complete'):
        return 'done'
    if status in ('active','in-progress','building','planned','draft','drafted','reactions','synthesis','answer'):
        return 'active'
    return 'open'


def duplicates(rows, detail):
    by_id = {r['id']:r for r in rows}
    for r in rows:
        other = detail[r['url']].get('same_as')
        if not other:
            continue
        target = by_id.get(other)
        if not target or target is r or target['kind'] != r['kind'] or detail[target['url']].get('same_as'):
            raise ValueError('Duplicate must identify an original item of the same kind')
        r.update(state='aside',status='duplicate',needs=[])
        target.setdefault('aliases',[]).append([r['title'],r['title_fa']])
        target.setdefault('alias_urls',[]).append(r['url'])
        for counter in ('metoo','replies'):
            target['counts'][counter] += r['counts'][counter]
        detail[r['url']]['canonical'] = target
        source = detail[r['url']]
        destination = detail[target['url']]
        if source.get('merged_record'):
            destination.setdefault('merged_links', set()).update(x['url'] for x in source['links'])
        destination['links'].extend(source['links'])
        if source.get('proposed'):
            destination.setdefault('proposed',set()).update(source['proposed'])
    # Resolve incoming links too. The canonical page must never refer to itself
    # through an alias, and a suggested relationship must keep its warning.
    for r in by_id.values():
        d = detail[r['url']]
        if 'canonical' in d:
            d['links'] = [d['canonical']]
        else:
            distinct = {}
            for linked in d['links']:
                original = detail.get(linked['url'],{}).get('canonical',linked)
                if original is r:
                    continue
                if linked['url'] in d.get('proposed',()):
                    d['proposed'].add(original['url'])
                distinct[original['url']] = original
            d['links'] = list(distinct.values())
        r['counts']['linked'] = len(d['links'])


def collect(dist, scale_rows=None):
    graph = json.loads((dist/'api/graph-views.json').read_text())
    papers = json.loads((dist/'api/papers.json').read_text())
    source = read('site/map/graph.yml')
    records = {r['scope']+'/'+r['id']: r for r in source['records'] + source['explorations']}
    projects = {p['slug']: p for p in source['projects'] if not p.get('blind')}
    nodes = {n['id']: n for n in graph['nodes']}
    edges = defaultdict(set)
    proposed = defaultdict(set)
    answers = defaultdict(set)
    for a, rel, b in graph['edges']:
        edges[a].add(b)
        edges[b].add(a)
        if rel == 'answers' and nodes.get(a, {}).get('kind') == 'decision':
            answers[b].add(a)
    rows, detail = {}, {}
    public = ROOT / "site/map/contributions.yml"
    approved = (read(public) or {}) if public.is_file() else {}
    raised = {**approved.get("merged", {}), **{"open/" + str(row["id"]): row
              for row in approved.get("records", [])}}
    aliases = read('site/item-redirects.yml')
    ds = [read(f) for f in sorted((ROOT/'site/problems').glob('*.yml'))]
    # The preview owns the new hierarchy. Keep the existing browser on its
    # original seven rows, including the two addresses that now redirect.
    canonical = ds
    ds = problems.live_list(ds)
    problem_records = {p['id']: p for p in canonical}
    problem_areas = {p['id']:p.get('area') for p in ds}

    def add(key, kind, obj, url, path, status, summary, title_fa='', summary_fa='',
            project=(), topics=(), count=0, reviewed=False, credits=(), record=None):
        uid = public_id(key)
        if not url:
            url = f'/en/{kind}s/{uid}/'
        if key in rows:
            raise ValueError('Repeated item key')
        raw = record if record is not None else obj
        related = edges[key]
        author = obj.get('by') if isinstance(obj.get('by'),str) else None
        # Only the people who brought an idea belong in its byline. An AI
        # origin in the published history takes precedence over a person edge.
        brought = [item for step in obj.get('life', {}).get('steps', []) if step['id']=='brought'
                   for item in step['items'] if item['rel'] in ('raised_by', 'raised_ai')] if kind=='idea' else []
        authors = {item.get('id') for item in brought} if brought else related | {author}
        names = {nodes[k]['title'] for k in authors if k in nodes and nodes[k]['kind'] == 'person'
                 and not re.search(r'[/@\\]|\b[A-Z]-\d+',nodes[k]['title'])}
        names.update(credits)
        names.update(n for n in raised.get(key, {}).get("raised_by", []) if status_page.public_text(n))
        topic_ids = {k[6:] for k in related if k.startswith('topic/') and k in nodes} | set(topics)
        project_ids = sorted((set(project) | related) & projects.keys())
        pr = [projects[p]['title'] for p in project_ids]
        title_fa = plain(title_fa or obj.get('title_fa') or '')
        translated = catalog('items')
        summary_fa = summary_fa or obj.get('summary_fa') or translated.get(short(summary))
        # A research summary can be translated even when the full answer is English.
        available = bool(title_fa) or (not key.startswith('research/') and bool(translated.get(plain(obj['title']))))
        title_fa = title_fa or translated.get(plain(obj['title']))
        if not re.fullmatch(r'/en/(?:[a-z0-9][a-z0-9-]*/)+',url):
            raise ValueError('Unsafe item route')
        original = plain(obj['title'])
        titles = CONFIG['titles'].get(uid, [original])
        title_fa = persian((titles[1] if len(titles)>1 else title_fa) or '')
        if kind in LISTS.values() and max(len(titles[0]),len(title_fa)) > 90:
            raise ValueError(f'Provide a reader title of at most 90 characters for {uid}')
        nearby = Counter(nodes.get('topic/'+t,{}).get('area') for t in sorted(topic_ids))
        nearby.pop(None,None)
        local_area = nearby.most_common(1)[0][0] if nearby else None
        area = obj.get('area') or problem_areas.get(obj.get('parent')) or local_area or next(
            (nodes.get(p,{}).get('area') for p in project_ids if nodes.get(p,{}).get('area')), 'platform')
        # Keep the graph intact. A topic that only repeats its parent adds no branch.
        area_title = AREAS[area]['title'].casefold().removeprefix('the ')
        topic_ids = {t for t in topic_ids if nodes.get('topic/'+t,{}).get(
            'title',t.replace('-',' ')).casefold().removeprefix('the ') != area_title}
        marks = {}
        if kind == 'problem' and 'stage' in raw and 'id' in raw and key.startswith('problem/'):
            marks = {k:v[0] for k,v in problems.marks(raw,ds).items()}
        gaps = needs(raw, kind, marks, required_fa=key.startswith(('qa/','problem/')))
        ai = obj.get('made_by') or next((a['made_by'] for a in obj.get('answers',[]) if isinstance(a,dict) and 'made_by' in a), '')
        writer = re.fullmatch(r'AI: ([a-z0-9.-]+)', ai)
        who = writer[1] if writer and writer[1] != 'unknown' else ''
        # Fall back after translation lookup so English text cannot enable a language route.
        summary_en = short(summary)
        rows[key] = dict(id=uid, kind=kind, title=titles[0], title_fa=title_fa or titles[0],
                         area=area, state=state(status), needs=gaps, pinned=uid in CONFIG['pinned'],
                         project=project_ids, topic=sorted(topic_ids), people=sorted(slugify(n) for n in names),
                         writer=who, origin=('paper' if key.startswith(('research/','reader/paper/')) else 'general') if kind=='question' else '',
                         summary=summary_en, summary_fa=persian(short(summary_fa or '')) or summary_en,
                         status=status, projects=pr, topics=[nodes.get('topic/'+t,{}).get('title', t.replace('-', ' ')) for t in sorted(topic_ids)], url=url,
                         review='reviewed' if reviewed else 'draft', languages=['en','fa'] if available else ['en'],
                         counts=dict(replies=nodes.get(key, {}).get('replies') or 0, metoo=0, answers=count, facts=len(obj.get('facts') or []),
                                     positions=len(obj.get('statements') or []), contributors=len(names)))
        # No author emails, internal file names or commit subjects in the projection.
        detail[key] = dict(path=path, people=sorted(names), body=plain(summary),
                           original=original, original_fa=translated.get(original), marks=marks,
                           record=raw, same_as=raw.get('same_as'), redirect=aliases.get(uid))
        if any(item['rel']=='raised_ai' for item in brought):
            detail[key]['raised_ai'] = True
        if any('wlf' in str(value).lower() for value in (key, path, *project, *related)):
            detail[key]['discussion_excluded'] = True
            rows[key]['discussion_excluded'] = True
        if marks:
            detail[key]['steps'] = {lang:problems.marks(raw,ds,lang=lang) for lang in ('en','fa')}
            messages = problems.messages(uid,False)
            rows[key]['counts']['metoo'] = sum(m['kind']=='metoo' for m in messages)
            rows[key]['counts']['replies'] = sum(m['kind']=='view' for m in messages)
            if marks['known'] != 'empty' and rows[key]['state']=='open':
                rows[key]['state'] = 'active'
            if raw.get('answer'):
                rows[key]['state'] = 'done'

    titles = catalog('decisions')
    tried = catalog('explorations')
    bank = read('site/map/ideas.yml')
    hidden = set(bank['hidden'])
    answers_by_idea = defaultdict(list)
    for link in problems.idea_matches(bank):
        if link['problem'] in problem_records:
            answers_by_idea['osos/'+link['idea']].append((problem_records[link['problem']], link['state']))
    work = defaultdict(list)
    for slug, project in projects.items():
        for target in project.get('works_on', []):
            work[target].append(dict(url=f'/en/projects/{slug}/', title=project['title'], title_fa='', languages=['en']))
    for key, n in nodes.items():
        kind = n['kind']
        if key.startswith('open/') and kind in ('idea','question','problem'):
            title = n.get('title') or short(n['sentence'])
            add(key,kind,dict(n,title=title),None,'site/map/contributions.yml',
                n.get('stage','proposed'),n['sentence'])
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
            for qid, question, file in proposal_questions(path):
                qkey = key+'/'+qid
                edges[key].add(qkey)
                edges[qkey].update({key} | {k for k in edges[key] if k in projects or k.startswith('topic/')})
                # The display default for unclassified questions is not evidence of a need.
                add(qkey,'question',{'title':question['text'],'area':n.get('area')},None,str(file),
                    question.get('status','open'),n['title'],summary_fa=fa,record=question)
        elif key in records:
            r = records[key]
            if r.get('kind') == 'issue' or r['id'] in hidden:
                continue
            scope = r['scope']
            if scope == 'osos' and kind == 'idea':
                r = {**bank['ideas'].get(r['id'], {}), **r}
            explore = kind == 'exploration'
            fa = r.get('title_fa') or titles.get(r['title'])
            if explore:
                fa = next((v.split('·')[-1].strip() for t,v in tried.items()
                           if t.startswith(r['id']+' ·')), None)
            add(key, kind, n, None, n.get('file') or 'site/decisions.md',
                r.get('status') or r['outcome'], n.get('sentence') or r['title'], fa, r.get('sentence_fa'),
                project=[scope], count=len(answers[key]), record=r,
                reviewed=r.get('human_reviewed') is True or r.get('reviewed_by_person') is True)
            if scope == 'osos' and r['id'] in bank['ideas']:
                detail[key]['files'] = [detail[key]['path'],'site/map/ideas.yml']
            # Explorer notes can contain wiki markup. Use paired plain readings on bilingual idea pages.
            if kind == 'idea' and r.get('body') and r.get('body_fa'):
                detail[key].update(body=plain(r['body']), body_fa=persian(plain(r['body_fa'])))
            if kind == 'idea':
                detail[key].update(problems=answers_by_idea[key], work=work[key])
            # Internal rationale can quote old problem ids and design notes.
            # The reader gets the canonical problem link instead.
            detail[key]['why'] = [plain(x) for x in n.get('why', []) if not re.search(r'[/@]|\b[A-Z]-\d', x)
                                  and not (kind == 'idea' and re.search(
                                      r'\(problem |design document|gave no further reason|\[|\*', x, re.I))]

    def add_problem(p):
        file = ROOT/'site/problems'/(p['id']+'.yml')
        key = 'problem/'+p['id']
        for target in ['proposal/'+x['slug'] for x in p.get('proposals', [])] + ['problem/'+p.get('parent','')]:
            edges[key].add(target)
            edges[target].add(key)
        add(key, 'problem', p, '/en/problems/'+file.stem+'/', str(file.relative_to(ROOT)),
            p['stage'], p['summary'], project=[p.get('case')], topics=[problems.topic_id(x) for x in p.get('knowledge', [])],
            reviewed=p.get('human_reviewed') is True,
            credits=['The author'] if p.get('raised_by','').startswith('The author') else [])

    for p in ds:
        add_problem(p)
    # ideas.py projects the public idea_links.by_idea() results separately
    # from graph edges. Preserve the distinction between suggestions and decisions.
    for a, node in nodes.items():
        for link in node.get('answers_proposed', []):
            if link['state'] not in ('accepted','proposed'):
                continue
            b = 'problem/'+problems.live_target(a, link['problem'])
            edges[a].add(b)
            edges[b].add(a)
            if link['state'] == 'proposed':
                proposed[a].add(b)
                proposed[b].add(a)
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
            add(key,'question',dict(case,title=question),None,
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
        status = 'open' if any(a.get('open') is True for _,a in pairs) else 'answered'
        add(key, 'question', dict(q,status=status), q['url'], files[0], status,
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
            key = ('reader/paper/'+project+'/'+research.split('/')[1] if research else
                   'reader/faq/'+entry.get('id',entry.get('source',str(i))))
            if research:
                edges[key].add(research)
                edges[research].add(key)
            add(key, 'question', dict(title=title), None,
                'site/reader-questions.yml', 'answered', answer, fa_title, fa_answer,
                project=[project], topics=projects[project]['topics'], count=1)
            detail[key].update(body_fa=persian(plain(fa_answer)), source=source)

        for i,entry in enumerate(public['faq'],1):
            reader_entry(entry, 'osos', 'faq/')
        for research, question in papers['questions'].items():
            for project, _ in question['papers']:
                entry = public['papers'].get(project, {}).get(research)
                if entry and project in projects:
                    reader_entry(entry, project, f'papers/{project}/questions/', 'research/'+research)

    # Collect canonical problem cards separately. Their pages already exist,
    # but the classic lists and feeds still use the comparison membership.
    extra = {}
    if scale_rows is not None:
        ds = canonical
        for p in ds:
            key = 'problem/'+p['id']
            if key not in rows:
                add_problem(p)
                extra[key] = rows.pop(key)
    # The graph's objective has a bilingual reader page outside the item lists.
    targets = rows.copy()
    vision = read('site/vision.yml')
    if 'goal/accessible-knowledge' in nodes:
        targets['goal/accessible-knowledge'] = dict(kind='goal', url='/en/vision/',
            title=vision['en']['h1'], title_fa=vision['fa']['h1'], languages=['en','fa'])
    history = dates({p for d in detail.values() for p in d.get('files',[d['path']])})
    for key, row in rows.items():
        d = detail[key]
        days = history[key] or [day for p in d.get('files',[d['path']]) for day in history[p]]
        d['proposed'] = {rows[k]['url'] for k in proposed[key] if k in rows}
        d['links'] = sorted((targets[k] for k in edges[key] if k in targets and k != key),
                            key=lambda x:(x['kind'], x['title']))
        d['days'] = sorted(set(days), reverse=True)
        row['counts']['linked'] = len(d['links'])
        row.update(created=min(days, default=None), updated=max(days, default=None))
    if any(len({r[k] for r in rows.values()}) != len(rows) for k in ('url','id')):
        raise ValueError('Duplicate public item route')
    from say import record_structure
    record_structure.items(rows, detail)
    data = {r['url']:detail[k] for k,r in rows.items()}
    duplicates(rows.values(),data)
    if scale_rows is not None:
        for key, row in extra.items():
            days = history[detail[key]['path']]
            row.update(created=min(days, default=None), updated=max(days, default=None))
        current = {'problem/'+p['id'] for p in canonical}
        scale_rows.extend(r for k,r in rows.items() if not k.startswith('problem/') or k in current)
        scale_rows.extend(extra.values())
    return list(rows.values()), data


def write(dist, url, text):
    path = dist/url.strip('/')
    if url.endswith('/'):
        path = path/'index.html'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')


LABELS = {'faq':'FAQ', 'recent':'Recently active', 'linked':'Most linked', 'help':'Needs help',
          'draft':'AI draft', 'reviewed':'Checked by a person', 'en':'English', 'fa':'Persian'}


def label(lang, value):
    if value in AREAS:
        return local(AREAS[value],'title',lang)
    word = LABELS.get(value, value.replace('-', ' ').capitalize() if value.islower() else value)
    if lang != 'fa':
        return {'Pinned by the steward': 'Pinned by the founder',
                'On this device': 'Bookmarks in this browser',
                'Browse by area': 'Areas'}.get(word, word)
    translations = catalog('items')
    if word in translations:
        return translations[word]
    if word in (NO_REPLIES,NO_NEEDS):
        return ''
    return translations.get(PREVIOUS_LABELS.get(word,word),word)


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


THEME = ('<script>try{var theme=localStorage.getItem("osos.theme");'
         'if(theme==="dark"||theme==="light")document.documentElement.dataset.theme=theme}catch(e){}</script>')
SHELL = '<link rel="stylesheet" href="/en/_app/shell.css">'
BAR = '<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js" defer></script>'
ASSETS = ('<link rel="stylesheet" href="/en/_app/items.css">'
          '<script defer src="/en/_app/items.js"></script><script defer src="/en/_app/item-browse.js"></script>')


DS = '<link rel="stylesheet" href="/en/_app/ds.css">'


def document(lang, title, body, mirror=None, styles=''):
    direction = 'rtl' if lang == 'fa' else 'ltr'
    alternate = f'<link rel="alternate" hreflang="{mirror[1:3]}" href="{esc(mirror)}">' if mirror else ''
    return f'''<!doctype html><html lang="{lang}" dir="{direction}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{alternate}<title>{esc(title)} · {esc(brand.name(lang))}</title>{THEME}{SHELL}{BAR}{styles}{ASSETS}</head><body>
<main id="main" class="items">{body}</main></body></html>'''


NEEDS = dict(sources='Sources', view='A view', proposal='A proposal', check='A check by a person',
             fa='A Farsi text', owner='An owner')
ANSWERS = dict(draft='Draft answer',reviewed='Checked by a person',none='No answer yet')
SORT_WORDS = dict(active='Recent', discussed='Most discussed', help='Needs help',
                  new='Newest', old='Oldest', linked='Most linked')
SORTS = tuple(SORT_WORDS)
NO_REPLIES = 'No public replies yet. Showing recent changes first.'
NO_NEEDS = 'No open requests for help in this selection.'
STATES = dict(open='Open',active='Being worked on',done='Done',aside='Set aside')
EMPTY = dict(open='Nothing open yet.',closed='Nothing closed yet.',
             help='Nothing is waiting for help right now. Every open item has what it needs for its next step.',
             new='Nothing new in the last 14 days. See what is active, or all.',
             active='Nothing active in the last 14 days.')
LEADS = dict(problems='Problems and possible solutions.',
             questions='Research questions and answers.',
             ideas='Proposals and work in progress.')
# Prefer existing translations while the shorter English copy awaits review.
PREVIOUS_LABELS = {
    LEADS['problems']:'What is wrong or unknown, and what answers it.',
    LEADS['questions']:'Questions from papers and readers, with the answers so far.',
    LEADS['ideas']:'What people propose and what is being built.',
    'Recent':'Recently active', 'Most discussed':'Replies', 'Map':'Map of this selection',
    **{'Search '+name:'Search these '+name for name in LISTS},
}
DRAFT = 'Every row is an AI draft unless it says “Checked by a person”.'
LABELS.update(lang='Language', origin='From', paper='A paper', duplicate='Set aside',
              ai='AI', **{'in-progress':'Being built'})


def standing(r, lang):
    if r['state']=='aside':
        return label(lang,'Set aside')
    if r['kind']=='problem':
        step = {'raised':2 if r['counts']['facts'] else 1,'reactions':3,'synthesis':4,'answer':5}.get(r['status'],1)
        name = list(problems.words(lang)['stations'].values())[step-1]['name']
        return label(lang,'Step {a} of 5').format(a=number(step,lang))+' · '+name
    if r['kind']=='question':
        return label(lang,{'open':'Open','active':'Draft answer','done':'Answered'}[r['state']])
    if r['kind']=='idea':
        return label(lang,'Planned' if r['status']=='planned' else
                     {'open':'Proposed','active':'Being built','done':'Done'}[r['state']])
    return label(lang,r['status'])


def mark(r, lang):
    state = r['state']
    return f'<span class="item-mark {state}" role="img" aria-label="{esc(label(lang,STATES[state]))}"></span>'


def byline(r, lang):
    return r['writer']+' ('+label(lang,'AI')+')' if r['writer'] else ''


def eligibility(gap):
    if gap == 'sources' and 'source' in live_kinds():
        return 'Open'
    if gap in ('check','fa'):
        return 'By invitation'
    return 'Not open yet'


def need_label(gap, lang):
    if gap=='check' and lang=='en':
        return label(lang,'Needs review')
    return label(lang,'Needs')+' '+label(lang,NEEDS[gap]).lower()


def item_link(r, lang):
    title = esc(local(r,'title',lang))
    if lang == 'fa' and 'fa' not in r['languages']:
        marker = esc(label(lang,'(in English)'))
        if not r['title_fa'] or r['title_fa'] == r['title']:
            title = f'{marker} <bdi lang="en">{title}</bdi>'
        else:
            title += ' '+marker
    return f'<a href="{esc(href(r,lang))}" dir="auto">{title}</a>'


def render_row(r, lang, pinned=False):
    def tr(word):
        return esc(label(lang,word))
    fa = lang=='fa'
    summary = esc(local(r,'summary',lang))
    if fa and summary and (not r['summary_fa'] or r['summary_fa'] == r['summary']):
        summary = tr('(in English)')+f' <bdi lang="en">{summary}</bdi>'
    meta = []
    if r['counts']['replies']:
        meta.append(f'{tr("Replies")} {number(r["counts"]["replies"],lang)}')
    info = ''
    if r['kind']=='question' and not fa:
        answer = tr(ANSWERS[r['review'] if r['counts']['answers'] else 'none'])
        info = f'<p class="answer-state">{answer}</p>'
    if r['kind']=='problem' and not fa and r['state'] in ('open','active') and r['needs']:
        info = '<ul class="row-needs">'+''.join(
            f'<li><strong>{esc(need_label(gap,lang))}</strong> · {tr(eligibility(gap))}</li>'
            for gap in r['needs'])+'</ul>'
    elif r['state'] in ('open','active') and r['needs']:
        first = r['needs'][0]
        need = esc(need_label(first,lang))
        if len(r['needs'])>1:
            more = ('، ' if fa else ', ')+tr(NEEDS[r['needs'][1]]).lower()
            need += f'<span class="extra-need">{more}</span>'
        meta.append(f'<strong>{need}</strong>')
    meta.append(f'<span class="row-area">{tr(r["area"])}</span>')
    if r['updated']:
        meta.append(f'<span class="changed">{tr("Changed")} </span><time datetime="{r["updated"]}">{display_day(r["updated"],lang)}</time>')
    if not fa and r.get('split_into'):
        info += '<p>'+tr('Split into')+' · '+' · '.join(anchor(u, title) for u, title in r['split_into'])+'</p>'
    pin = '<small>'+tr('Pinned by the steward')+'</small>' if pinned else ''
    return (f'<li class="item-row">{mark(r,lang)}<div>{pin}<h2>{item_link(r,lang)}</h2>'
            f'<p class="item-summary" dir="auto">{summary}</p>'
            f'{info}<div class="item-meta">{" · ".join(meta)}</div></div></li>')


def list_tabs(kind):
    if kind=='question':
        return ('open','answered',*TABS[1:])
    return TABS


def tabs_for(r, cutoff, today):
    opened = r['state'] in ('open','active')
    yield 'open' if opened else 'closed'
    if r['kind']=='question' and r['counts']['answers']:
        yield 'answered'
    if opened and r['needs']:
        yield 'help'
    if opened and cutoff <= (r['created'] or '') <= today:
        yield 'new'
    if opened and cutoff <= (r['updated'] or '') <= today:
        yield 'active'


def show_tab(key,counts):
    return counts[key] and (key not in ('active','new','help') or counts[key]!=counts['open'])


def help_rank(row):
    if row['state'] not in ('open','active') or not row['needs']:
        return 2
    return int(row['needs']==['check'])


def order(rows, sort, tab='open', pin=False):
    # Stable ties retain the release's update order.
    if sort=='discussed':
        rows = sorted(rows,key=lambda r:-r['counts']['replies'])
    if sort=='linked':
        rows = sorted(rows,key=lambda r:-r['counts']['linked'])
    if sort in ('new','old'):
        rows = sorted(rows,key=lambda r:r['created'] or ('9999' if sort=='old' else ''),reverse=sort=='new')
    if sort=='help' or tab=='help' and sort=='active':
        rows = sorted(rows,key=help_rank)
    if pin:
        rows = sorted(rows,key=lambda r:not r['pinned'])
    return rows


def pages_nav(n, total, page, lang):
    if total<=1:
        return ''
    links = []
    if n>1:
        links.append(anchor(page(n-1),label(lang,'Previous')))
    last = 0
    for i in sorted({1,n-1,n,n+1,total}):
        if not 1<=i<=total:
            continue
        if i>last+1:
            links.append('…')
        links.append(anchor(page(i),number(i,lang)).replace('<a ', '<a aria-current="page" ' if n==i else '<a '))
        last = i
    if n<total:
        links.append(anchor(page(n+1),label(lang,'Next')))
    return f'<nav class="item-pages" aria-label="{esc(label(lang,"Previous"))} · {esc(label(lang,"Next"))}">'+' '.join(links)+'</nav>'


def options(rows,lang):
    choices = {k:{} for k in FACETS}
    for r in rows:
        for key,field in FACETS.items():
            value = r[field]
            for i,v in enumerate(value if isinstance(value,list) else [value]):
                if not v or v in choices[key]:
                    continue
                if not re.fullmatch('[a-z0-9][a-z0-9_-]*',v):
                    raise ValueError(f'Unsafe filter key: {key}')
                text = ('Unchecked' if key=='checked' and v=='draft' else
                        r[key+'s'][i] if key in ('project','topic') else
                        NEEDS[v] if key=='needs' else v)
                choices[key][v] = label(lang,text)
    return {k:v for k,v in choices.items() if v}


def filter_controls(search,directory,tr,lang):
    return (f'<div hidden class="item-filter"><input name="q" type="search" placeholder="{search}" aria-label="{search}">'
            f'<button class="mobile" id="filter">{tr("Filter")}</button><div id="options"></div></div>'
            f'<dialog aria-label="{tr("Filter")}"><button id="apply">{tr("Show results")}</button></dialog>'
            f'<div id="chips"></div><a class="browse" href="{directory}">{tr("All filters" if lang == "en" else "Browse by")}</a>')


def lists(dist, rows, lang, name, totals, preview=False):
    base = f'/{lang}/{name}/'
    directory = base+'browse/'
    def tr(s):
        return label(lang,s)
    title = tr(name)
    import item_browse as browse_ui
    has_rows = bool(rows)
    today = date.today()
    cutoff = str(today-timedelta(days=CONFIG['recent_days']-1))
    choices = options(rows,lang)
    sort = {k:tr(v) for k,v in SORT_WORDS.items()}
    view_tabs = list_tabs(LISTS[name])
    tab_words = {k:browse_ui.tab_label(lang,name,k) for k in view_tabs}
    tab_urls = {k:base if k=='open' else directory+'tab/'+k+'/' for k in view_tabs}
    header = browse_ui.heading(lang,name,totals)
    example = ''
    if name=='ideas':
        idea = next((r for r in rows if r['url']==browse_ui.EXAMPLE_IDEA),None)
        example = browse_ui.example(lang,idea)
    filters = browse_ui.show_filters(lang,name,len(rows))
    intro = browse_ui.static_guide(lang,name,rows,choices,has_example=bool(example))
    finder = browse_ui.finder(lang,name) if has_rows else ''
    footer = ''
    words = problems.words(lang)['list']
    if name=='problems':
        footer = '<p id="area-platform">'+anchor(words['platform_url'],words['platform_go'])+'</p>'
    old_preview = dist/(base+'raise/').strip('/')/'index.html'
    if not preview and old_preview.is_file() and 'id="raise-title"' in old_preview.read_text():
        write(dist,base+'raise/',document(lang,title,anchor(base,title)))
    if preview:
        action = tr(dict(problems='Raise a problem', questions='Ask a question', ideas='Suggest an idea')[name])
        header += anchor(base+'raise/',action)
        form = (f'<h1>{action}</h1><p>{tr("Preview only. Nothing is sent.")}</p>'
                f'<label>{tr("Title")} <input id="raise-title" data-kind="{LISTS[name]}" maxlength="90" autocomplete="off"></label>'
                f'<section hidden id="matches" aria-live="polite"><h2>{tr("Is it one of these?")}</h2><ol class="item-list"></ol></section>'
                f'<p>{anchor(directory,tr("Browse by"))}</p>'
                f'<form onsubmit="return false"><label>{tr("Description")} <textarea></textarea></label></form>')
        write(dist,base+'raise/',document(lang,title,form))
    closed = {'ideas':tr('Adding an idea is not open yet.'),'questions':tr('Asking a question is not open yet.'),
              'problems':words['raise_closed']}[name]
    if not preview:
        footer += '<p>'+closed+' '+anchor(f'/{lang}/decisions/#opening-writing',words['raise_why'])+'</p>'
    ui = ['Search the site','People','Filter','More filters','Show results','Sort','Search','Clear filters','See all','Copied',
          'Nothing matches these filters.','{n} matches in {tab}','{a} to {b} of {n}','Previous','Next',
          'Changed','Needs','Replies','Me too','Links','By','AI','Pinned by the steward','reviewed','(in English)','Map',
          '(not translated yet)','{a} of {n} shown','List','Map of this selection','Explorer','Try browsing without search.']
    phrases = {k:tr(k) for k in [*ui,*FACETS]}
    phrases.update(noReplies=tr(NO_REPLIES),noNeeds=tr(NO_NEEDS),needsReview=tr('Needs review'))
    cfg = dict(words=phrases,tabs=tab_words,empty={k:tr(v) for k,v in EMPTY.items()},sort=sort,
               choices=choices,states={k:tr(v) for k,v in STATES.items()},cutoff=cutoff,today=str(today))
    if name=='questions':
        cfg['answers'] = {key:tr(text) for key,text in ANSWERS.items()}
        cfg['empty']['answered'] = tr('Nothing matches these filters.')
    if name=='problems':
        cfg['requests'] = {gap:dict(need=need_label(gap,lang),access=tr(eligibility(gap))) for gap in NEEDS}
    cfg['counts'] = {}
    tools = '<div id="chips"></div>' if has_rows else ''
    if has_rows and filters:
        tools = browse_ui.filters(lang,choices,base,base+'?map=1')
        tools += f'<a class="browse" href="{directory}">{tr("All filters" if lang == "en" else "Browse by")}</a>'
    by_tab = {k:[] for k in view_tabs}
    buckets = defaultdict(list)
    for r in rows:
        for t in tabs_for(r,cutoff,str(today)):
            by_tab[t].append(r)
        for k,field in FACETS.items():
            value = r[field]
            for v in value if isinstance(value,list) else [value]:
                if v:
                    buckets[k,v].append(r)
    cfg['people'] = {v:label(lang,v.replace('-',' ').title()) for r in rows for v in r['people'] if v}
    # Keep both languages searchable, irrespective of the selected interface.
    cfg['names'] = {key:{v:[label('en',text),label('fa',text)] for v,text in labels.items()}
                    for key,labels in options(rows,'en').items() if key in ('area','topic','project')}
    cfg['names']['person'] = {v:[v.replace('-',' ').title(),text] for v,text in cfg['people'].items()}
    cfg['kind'] = title
    headings = {k:title+' · '+v for k,v in tab_words.items()}
    item_feeds.write_views(dist,lang,name,dict(all=rows,**by_tab),dict(all=title,**headings),
                           lambda r:local(r,'title',lang),lambda r:href(r,lang))
    cfg['total'] = len(by_tab['open'])
    for k,field in FACETS.items():
        c = defaultdict(int)
        for r in by_tab['open']:
            for v in r[field] if isinstance(r[field],list) else [r[field]]:
                c[v] += 1
        cfg['counts'][k] = c
    write(dist,base+'labels.json',dump(cfg))
    markup = {r['id']:render_row(r,lang) for r in rows}
    counts = {k:len(v) for k,v in by_tab.items()}
    popular = sorted(choices.get('topic',{}),key=lambda v:(-len(buckets['topic',v]),v))[:browse_ui.TOPICS]
    shortcuts = browse_ui.topic_links(lang,name,(
        (v,choices['topic'][v],len(buckets['topic',v]),cfg['counts']['topic'].get(v)) for v in popular))

    def pages(group,url,tab='open',params=None,caption='',tab_counts=None,links=None):
        current_counts = tab_counts or counts
        links = links or tab_urls
        total = len(group)
        current = params or ({} if tab=='open' else {'tab':tab})
        tabs = ''.join(f'<a data-tab="{k}" href="{links[k]}"'+(' aria-current="page"' if k==tab else '')+
                       ('' if show_tab(k,current_counts) else ' hidden')+f'>{tab_words[k]} <span>{number(current_counts[k],lang)}</span></a>' for k in view_tabs)
        guide = intro if filters and not current else ''
        area,topic = current.get('area',''),current.get('topic','')
        place = choices.get('topic',{}).get(topic,'')
        page_header = header
        if area or place:
            page_header = browse_ui.heading(lang,name,totals,area,place)
            caption = ''
        if area or topic:
            scope = buckets['area',area] if area else rows
            guide = browse_ui.static_guide(lang,name,scope,choices,area,topic)
        controls = f'<div id="matches-list"><nav class="item-tabs" aria-label="{esc(title)}">{tabs}</nav>'+tools+'</div>'
        feeds = f'/{lang}/feeds/items/{name}/'
        subscriptions = (f'<div class="item-feeds" data-search-ignore>{anchor(feeds+"all.atom",tr("By feed")+" · "+title)}'
                f'<a class="tab-feed" href="{feeds}{tab}.atom">{tr("By feed")} · {tab_words[tab]}</a></div>')
        if caption:
            controls += '<p class="selection">'+esc(caption)+' '+anchor(base,tr('Clear filters'))+'</p>'
        def page(i):
            return url if i==1 else url+f'page/{i}/'
        for start in range(0,max(total,1),SIZE):
            n = start//SIZE+1
            query = urlencode(dict(current,**({'page':n} if n>1 else {})))
            chunk = ''.join(render_row(r,lang,True) if r['pinned'] and not current else
                            markup[r['id']]
                            for r in group[start:start+SIZE])
            shown = tr('{a} to {b} of {n}').format(a=number(start+1,lang),b=number(min(start+SIZE,total),lang),
                                                    n=number(total,lang)) if total else cfg['empty'][tab]
            if not start and group:
                shown += browse_ui.order_note(lang,current.get('sort'),group[0])
            bar = browse_ui.result_bar(lang,shown,page(n-1) if start else '',
                                       page(n+1) if start+SIZE<total else '',has_rows)
            results = (controls+bar+f'<p class="ol-ai draft">{tr(DRAFT)}</p>'
                       f'<ol class="item-list" start="{start+1}">{chunk}</ol><div id="paging">'+
                       pages_nav(n,(total+SIZE-1)//SIZE,page,lang)+'</div>'+subscriptions+footer)
            layout = browse_ui.layout(lang,results,guide if not start or topic else '',
                                      shortcuts if filters and not current and not start else '',bool(area or topic),
                                      example if not current and not start else '')
            body = f'<div data-base="{base}" data-query="{esc(query)}">{page_header}{finder}{layout}</div>'
            mirror = page(n).replace(base,'/'+('en' if lang=='fa' else 'fa')+'/'+name+'/')
            write(dist,page(n),document(lang,title,body,mirror))

    for t,group in by_tab.items():
        pages(order(group,'active',t,t=='open'),tab_urls[t],t)
    browse = ''
    for key in view_tabs:
        if key not in ('open','answered','closed'):
            continue
        pages_count = (counts[key]+SIZE-1)//SIZE
        browse += '<h2>'+tab_words[key]+'</h2>'+anchor(tab_urls[key],tab_words[key])
        browse += ' '.join(anchor(tab_urls[key]+f'page/{i}/',number(i,lang)) for i in range(2,pages_count+1))
    for key,opts in {**choices,'sort':sort}.items():
        browse += f'<h2>{esc(tr(key))}</h2>'
        for value,text in opts.items():
            url = directory+key+'/'+value+'/'
            subset = rows if key=='sort' else buckets[key,value]
            if key=='area':
                browse += anchor(url,text+' ('+number(len(subset),lang)+')')+' '
                continue
            tab_counts = Counter(t for r in subset for t in tabs_for(r,cutoff,str(today)))
            group = (order(by_tab['open'],value) if key=='sort' else
                     [r for r in subset if r['state'] in ('open','active')])
            browse += anchor(url,text+' ('+number(len(group),lang)+')')+' '
            selected = {key:value}
            links = dict(tab_urls,open=url)
            if tab_counts['closed']:
                links['closed'] = url+'closed/'
            if tab_counts['answered']:
                links['answered'] = url+'tab/answered/'
                answered = [r for r in subset if r['counts']['answers']]
                if key=='sort':
                    answered = order(answered,value)
                pages(answered,links['answered'],'answered',dict(selected,tab='answered'),
                      tr(key)+' · '+text,tab_counts,links)
            if tab_counts['closed']:
                closed = [r for r in subset if r['state'] in ('done','aside')]
                if key=='sort':
                    closed = order(closed,value)
                pages(closed,links['closed'],'closed',dict(selected,tab='closed'),
                      tr(key)+' · '+text,tab_counts,links)
            pages(group,url,params=selected,caption=tr(key)+' · '+text,tab_counts=tab_counts,links=links)
    # Static deep links for the area/topic intersections and area help routes.
    for area in choices.get('area',{}):
        group = buckets['area',area]
        root = directory+'area/'+area+'/'
        topics = defaultdict(list)
        for r in group:
            for topic in r['topic']:
                topics[topic].append(r)
        for topic,subset in [('',group),*topics.items()]:
            params = {'area':area}
            caption = tr(area)
            path = root
            if topic:
                params['topic'] = topic
                caption += ' / '+choices['topic'][topic]
                path += 'topic/'+topic+'/'
            groups = {t:[] for t in view_tabs}
            for r in subset:
                for t in tabs_for(r,cutoff,str(today)):
                    groups[t].append(r)
            tab_counts = {k:len(v) for k,v in groups.items()}
            links = {k:path+('' if k=='open' else 'closed/' if k=='closed' else 'tab/'+k+'/') for k in view_tabs}
            for t,part in groups.items():
                pages(order(part,'active',t),links[t],t,params if t=='open' else dict(params,tab=t),
                      caption,tab_counts,links)
    write(dist,directory,document(lang,title,header+anchor(base,title)+browse))
DISCUSSION = ('Discussion is not open yet. When it opens, a person reads every message before '
              'it is shown, and every thread ends with an outcome.')
GROUPS = dict(goal='Vision',problem='Related problems',idea='Related ideas',question='Related questions',
              decision='Decisions',exploration='Explorations',proposal='Proposals')


def discussion_part(r, closed, preview):
    if preview and discussion.eligible(r):
        return (f'<div {discussion.marker(r["url"])}>{closed}</div>'
                '<script defer src="/en/_app/discussion.js"></script>', None)
    return closed, r['counts']['replies']


def item_page(dist,r,d,lang,source,discuss=False):
    def tr(word):
        return esc(label(lang,word))
    problem_source = r['kind']=='problem' and '<!--problem-tools-->' in source
    def section(title, content, count=None, opened=False):
        suffix = ' ('+number(count,lang)+')' if count is not None else ''
        cls = 'item-fold' if problem_source or r['kind']=='idea' else 'part'
        return (f'<details class="{cls}"'+(' open' if opened else '')+'><summary>'+tr(title)+suffix+
                '</summary>'+content+'</details>')
    kind = r['kind']
    record_panel = ''
    parts = None
    if lang == 'en' and not d.get('discussion_excluded'):
        from say import record_pages
        parts, record_panel = record_pages.released(r['url'], kind, tr)
        if parts:
            r = dict(r, title=parts['title'], summary=parts['summary'])
    # Q&A and research templates own the heading and answer before the shared tools.
    slot = '<div id="question-tools">'
    reader_question = lang == 'en' and kind == 'question' and slot in source
    paper_question = reader_question and r['url'].startswith('/en/questions/research/')
    name = kind+'s' if kind in LISTS.values() else 'ideas'
    title = local(r,'title',lang)
    base = f'/{lang}/{name}/'
    url = r['url'].replace('/en/',f'/{lang}/')
    contribute = contribution_link(lang, 'unclear' if kind == 'question' else 'error', url)
    intents = dict(sources='source', view='discussion', proposal='project',
                   check='check', fa='translate', owner='maintain')
    area_url = base+'browse/area/'+r['area']+'/'
    back = '<nav class="item-back">'+anchor(area_url,label(lang,name)+' › '+label(lang,r['area']))+'</nav>'
    if lang == 'en':
        back = (f'<nav class="item-back"><a href="{base}" data-return="{tr("Back to results")}">'
                +tr(name)+'</a> · '+anchor(area_url,label(lang,r['area']))+'</nav>')
    people = [tr(x) for x in d['people']]
    credits = [tr('Raised by')+' '+p for p in people]
    if d.get('raised_ai'):
        credits.append(tr('Raised by')+' '+tr('AI'))
    ai = byline(r,lang)
    if ai:
        credits.append(tr('Written by')+' '+esc(ai))
    origin = ' · '.join(credits) if kind=='idea' else (credits[0] if credits else '')
    stamp = tr(r['review'])+(' · '+origin if origin else '')+' · '+tr('Changed')+' '+display_day(r['updated'],lang)
    summary = local(r,'summary',lang)
    lead = f'<p class="ol-lead" dir="auto">{esc(summary)}</p>'
    if kind=='idea' and summary==title:
        lead = ''
    head = (back+'<header>'+mark(r,lang)+' '+tr(kind)+' · '+esc(standing(r,lang))+
            f'<h1 class="ol-h1" dir="auto">{esc(title)}</h1>{lead}<p>{stamp}</p></header>')
    if kind == 'idea':
        for problem, state in d.get('problems', []):
            link = anchor(f'/{lang}/problems/{problem["id"]}/', local(problem,'title',lang))
            note = tr('problem')
            if state=='proposed':
                note += ' · '+tr('Link proposed by AI')
            head += f'<p class="idea-problem"><strong>{note}</strong> · {link}</p>'
    if lang == 'en' and d.get('start_project'):
        head += '<p>' + anchor('/account/projects/?from=' + d['start_project'], tr('Start a project from this')) + '</p>'
        if d.get('built_on'):
            head += '<h2>' + tr('Projects built on this') + '</h2><ul>' + ''.join(
                '<li>' + anchor(path, title) + ' · <bdi>' + esc(by) + '</bdi></li>'
                for path, title, by in d['built_on']) + '</ul>'
    needs = ''
    gaps = r['needs'] if r['state'] in ('open','active') else []
    for gap in gaps:
        mode = eligibility(gap)
        needs += '<li>'+anchor(contribution_link(lang, intents[gap], url),label(lang,NEEDS[gap]))+' · '+tr(mode)+'</li>'
    if needs:
        needs = f'<details id="needs" open><summary>{tr("Needs")}</summary><ul>{needs}</ul></details>'
    help_available = set(gaps)-{'owner','view'}
    actions = ('<div class="actions">'+anchor('#needs',label(lang,'Help with this '+kind)) if help_available
               else '<div class="actions">'+anchor(contribute,label(lang,'How to take part')))
    if help_available and (not reader_question or paper_question):
        action = 'unclear' if kind == 'question' else 'error'
        actions += ' ' + anchor(contribute, status_page.words()[lang]['forms']['note']['h'][action])
    listed = d.get('listed', True)
    if kind in LISTS.values():
        actions += f' <button hidden data-save-item="{url}" data-label="{esc(title)}"></button>'
    if kind in LISTS.values() and listed:
        feed = anchor(f'/{lang}/feeds/{item_feeds.item_name(r)}.atom',tr('By feed')) if item_feeds.eligible(r) else ''
        note = ''
        if lang == 'en':
            note = '<p class="follow-note">'+tr('Your choice is saved in this browser. Check Following on the list for changes.')+'</p>'
        actions += (f'<details data-search-ignore><summary>{tr("Follow")}</summary>{note}'
                    f'<button hidden data-follow="{r["url"]}" data-version="{item_feeds.revision(r)}"></button> '
                    +feed+' '+anchor(f'/{lang}/feeds/site.atom',tr('Follow site'))+'</details>')
    else:
        actions += ' '+anchor(f'/{lang}/feeds/site.atom',label(lang,'Follow site'))
    actions += f' <button class="copy" hidden>{tr("Copy link")}</button></div>'
    if parts:
        actions += record_panel
        if parts['needs']:
            needs = '<p><strong>'+tr('Needs')+'</strong> '+esc(parts['needs'])+'</p>'+needs
        if parts['body'] and (kind!='idea' or parts['body'].strip()!=parts['summary'].strip()):
            actions += '<p dir="auto">'+esc(parts['body']).replace('\n','<br>')+'</p>'
        if reader_question:
            source = re.sub(r'(<h1\b[^>]*>).*?</h1>', lambda m:m[1]+esc(title)+'</h1>', source, count=1, flags=re.S)
            actions = '<p>'+esc(parts['summary'])+'</p>'+actions
    if lang == 'en' and kind in ('idea', 'problem', 'question') and not r.get('blind'):
        from say import record_links
        if not d.get("discussion_excluded") and not r.get("discussion_excluded"):
            actions += record_links.more(url, tr)
        else:
            actions += record_links.record_maintenance.more(url, tr)
    overview = ''
    if r['counts']['metoo']:
        overview += '<p>'+tr('Me too')+' · '+number(r['counts']['metoo'],lang)+'</p>'
    if kind!='idea' and d['original']!=r['title']:
        overview += '<p>'+esc(d['original_fa'] if lang=='fa' and d['original_fa'] else d['original'])+'</p>'
    if d.get('steps') and not problem_source:
        words = problems.words(lang)
        overview += '<ol class="steps">'
        for key,(status,count) in d['steps'][lang].items():
            station = words['stations'][key]['name']
            heading = anchor('#'+key,station) if source and status!='empty' else esc(station)
            text = ' · '+words['mark'][status]
            # Empty stages can still have a count of suggested positions.
            if count and (status!='empty' or lang!='en' or (key=='views' and r['counts']['positions'])):
                text += ' · '+(number(count,lang).replace(',', '،') if lang=='fa' else count)
            for gap,step in [('sources','known'),('view','views'),('proposal','proposals')]:
                if gap in gaps and key==step:
                    text += ' · '+tr('Needs')+' '+tr(NEEDS[gap]).lower()
            overview += '<li>'+heading+esc(text)+'</li>'
        overview += '</ol>'
    elif not problem_source:
        text = d['body'] if lang=='en' else d.get('body_fa',local(r,'summary',lang))
        if kind=='idea' and short(text or '')==local(r,'summary',lang):
            text = ''
        if not parts and text and (not source or kind!='question'):
            overview += '<p>'+esc(text)+'</p>'
        for why in d.get('why',[]):
            if why and (lang=='en' or why in catalog('items')):
                if kind!='idea' or label(lang,why)!=local(r,'summary',lang):
                    overview += '<p>'+tr(why)+'</p>'
    if kind == 'idea' and d['record'].get('facts'):
        overview += section(problems.words(lang)['stations']['known']['name'],problems.idea_evidence(d['record'], lang))
    if d.get('case'):
        overview += anchor(f'/{lang}/projects/{d["case"]}/',label(lang,'Project'))
    if d.get('source'):
        overview += anchor(f'/{lang}/'+d['source'],label(lang,'FAQ' if d['source']=='faq/' else 'Questions'))
    if kind=='idea' and d.get('work'):
        overview += '<h3>'+('پروژه‌ها' if lang=='fa' else 'Projects working on this')+'</h3><ul>'
        overview += ''.join('<li>'+item_link(project,lang)+'</li>' for project in d['work'])+'</ul>'
    if not overview and kind!='idea':
        overview = esc(standing(r,lang))
    linked = ''
    groups = defaultdict(list)
    for o in d['links']:
        note = '' if o['kind']=='goal' else ' · '+esc(standing(o,lang))
        if o['url'] in d['proposed']:
            note += ' · '+tr('Link proposed by AI')
        if lang == 'en' and o['url'] in d.get('merged_links', ()):
            from say.record_structure import provenance
            note += ' · ' + provenance(tr)
        groups[o['kind']].append('<li>'+tr(o['kind'])+' · '+item_link(o,lang)+
                                 note+'</li>')
    full = ''
    for key,group in groups.items():
        heading = '<h3>'+tr(GROUPS[key])+'</h3>'
        linked += heading+'<ul>'+''.join(group[:3])+'</ul>'
        full += heading+'<ul>'+''.join(group)+'</ul>'
    n = len(d['links'])
    if any(len(group)>3 for group in groups.values()):
        address = url+'linked/'
        write(dist,address,document(lang,title,anchor(url,title)+'<h1>'+tr('Linked')+'</h1>'+full))
        linked += anchor(address,label(lang,'See all {n} linked items as a list').format(n=number(n,lang)))
    history = []
    for day in d['days']:
        history.append('<li>'+display_day(day,lang)+' · '+tr('Recorded' if day==r['created'] else 'Updated')+'</li>')
    changes = '<ol>'+''.join(history[:3])+'</ol>' if history else tr('Not recorded')
    if len(history)>3:
        changes += '<details><summary>'+tr('All changes')+'</summary><ol start="4">'+''.join(history[3:])+'</ol></details>'
    owner = d['record'].get('owner')
    role = (('The founder' if lang == 'en' else 'Maintainer') if isinstance(owner,dict) and owner.get('named')
            and 'maintainer' in owner.get('role','') else 'Not recorded')
    side = '<dl>'
    area = anchor(area_url, label(lang, r['area'])) if reader_question else tr(r['area'])
    citation = label(lang,'Link to this question') if paper_question else title
    if kind=='idea' and summary==title:
        citation = 'Link to this idea' if lang=='en' else 'پیوند این ایده'
    for key,value in [('Status',esc(standing(r,lang))),('Owner',tr(role)),('Area',area),
                      ('Topics',' · '.join(map(tr,r['topics']))),('Languages',' · '.join(map(tr,r['languages']))),
                      ('Cite as',anchor(url,citation))]:
        if value and not (kind=='idea' and key=='Owner' and role=='Not recorded'):
            side += f'<dt>{tr(key)}</dt><dd>{value}</dd>'
    side += '</dl>'
    # Keep the existing long reading, its anchors, styles and scripts in place.
    marker = ' data-member-discussion' if (lang == 'en' and not discuss and discussion.eligible(r)
            and not d.get('discussion_excluded')) else ''
    messages, count = discussion_part(r, '<p'+marker+'>'+tr(DISCUSSION)+'</p>', discuss and not d.get('discussion_excluded'))
    compact = problem_source or kind=='idea'
    people_panel = ''
    if people or not compact:
        names = people if compact else credits
        people_panel = section('People','<p>'+' · '.join(names)+'</p>' if names else tr('No public credits'),len(names))
    context = (section('Discussion',messages,None if compact and not count else count,not compact)+
               (section('Linked',linked or tr('No linked items'),n) if n or not compact else '')+
               people_panel+
               section('Earlier activity' if parts else 'History',changes,len(history)))
    if kind=='idea':
        reading = ('<section><h2>'+tr('Overview')+'</h2>'+overview+'</section>') if overview else ''
        start = ('<div class="items item-detail"><div class="ds idea-intro">'+head+'</div>'+actions+
                 needs+reading+section('Details',side)+'</div>')
    else:
        start = ('<div class="items item-detail">'+head+actions+'<div class="columns"><section><h2>'+tr('Overview')+
                 '</h2>'+overview+'</section><aside>'+needs+section('Details',side,opened=True)+'</aside></div></div>')
    import item_browse
    # Detail-only records have no topic intersections in the live browser.
    browse_row = r if listed else dict(r, topic=[])
    nearby = item_browse.sideways(lang,browse_row,d.get('siblings',[]),area_url)
    if problem_source:
        context = section('Details',side+nearby)+context
        nearby = ''
    end = '<div class="items item-parts">'+(context+nearby if compact else nearby+context)+'</div>'
    if source:
        # Astro emits canonical door links. Plain forms need the server URL
        # on enabled builds because a static page cannot read its query.
        if kind == 'question':
            for key in live_kinds():
                source = source.replace(esc(contribution_link(lang,key,url,())), esc(contribution_link(lang,key,url)))
        def block(content):
            return '<!--items-->'+content+'<!--/items-->'
        if problem_source:
            # Keep one native title and summary, including on shell-only rebuilds.
            tools = '<div class="items item-detail">'+actions+needs+'</div>'
            source = source.replace('<!--problem-tools-->', '<!--problem-tools-->'+block(tools), 1)
            if parts:
                source = re.sub(r'(<h1>).*?</h1>',lambda m:m[1]+esc(title)+'</h1>',source,count=1,flags=re.S)
                source = re.sub(r'(<p class="problem-intro">).*?</p>',
                                lambda m:m[1]+esc(parts['summary'])+'</p>',source,count=1,flags=re.S)
        elif reader_question:
            tools = '<div class="items item-detail">' + actions + needs + '</div>'
            source = source.replace(slot, slot + block(tools), 1)
            end = '<div class="items">' + section('Details','<p>'+stamp+'</p>'+side) + '</div>' + end
        else:
            # Other source pages use the item header and retain their station anchors.
            source = re.sub(r'<h1(\b[^>]*)>(.*?)</h1>',r'<h2\1>\2</h2>',source,count=1,flags=re.S)
        extra = (('' if 'osos.theme' in source else THEME)+('' if '/en/_app/shell.css' in source else SHELL)
                 +('' if '/assets/osos-topbar.css' in source else BAR)+ASSETS)
        if '</head>' in source:
            source = source.replace('</head>',block(extra)+'</head>',1)
        else:
            source = block(extra)+source
        html = source if reader_question or problem_source else re.sub(r'<main\b[^>]*>',lambda m:m[0]+block(start),source,count=1)
        return html.replace('</main>',block(end)+'</main>',1)
    other = 'en' if lang=='fa' else 'fa'
    return document(lang,title,start+end,href(r,other) if other in r['languages'] else None,
                    styles=DS if kind=='idea' else '')


def details(dist, rows, detail, discuss=False):
    from contribution_door import enabled
    if enabled('project_start'):
        sources = project_lineage.catalogue(rows, detail)
        links = project_lineage.backlinks(dist, sources)
        write(dist, '/api/project-sources.json', dump(sources))
        for key, source in sources.items():
            detail[source['url']].update(start_project=key, built_on=links.get(source['url']))
    if discuss:
        write(dist, '/en/_app/discussion.js', (ROOT/'shell/discussion.js').read_text())
    # The teacher has a canonical detail page even while its older problem
    # entry represents it in the live lists and feeds.
    live = problems.live_items(rows)
    listed = {r['url'] for r in live}
    nearby = defaultdict(list)
    for r in sorted(live,key=lambda r:r['updated'] or '',reverse=True):
        if r['status']!='duplicate':
            nearby[r['kind'],r['area']].append(r)
    for r in rows:
        d = detail[r['url']]
        d['listed'] = r['url'] in listed
        d['siblings'] = [s for s in nearby[r['kind'],r['area']][:4] if s is not r][:3]
        for lang in r['languages']:
            url = href(r,lang)
            path = dist/url.strip('/')/'index.html'
            source = ''
            if path.exists():
                source = re.sub(r'<!--items-->.*?<!--/items-->', '',path.read_text(),flags=re.S)
                if 'class="item-detail"' in source or 'class="items item-detail"' in source:
                    source = ''
            if r['kind'] == 'problem' and 'http-equiv="refresh"' in source:
                continue
            if r['kind']!='proposal':
                if d.get('same_as'):
                    target = d['canonical']
                    canonical = href(target,lang)
                    page = document(lang,local(r,'title',lang),anchor(canonical,local(target,'title',lang)))
                    page = page.replace('<head>',f'<head><link rel="canonical" href="{canonical}">'
                                        f'<meta http-equiv="refresh" content="0;url={canonical}">')
                else:
                    page = item_page(dist,r,d,lang,source,discuss)
                write(dist,url,page)
            if d.get('redirect'):
                folder = 'ideas' if r['kind'] in ('decision','exploration') else r['kind']+'s'
                old = f'/{lang}/{folder}/entry/{d["redirect"]}/'
                redirect = document(lang,local(r,'title',lang),anchor(url,local(r,'title',lang)))
                write(dist,old,redirect.replace('<head>',f'<head><meta http-equiv="refresh" content="0;url={url}">'))
    return live


def problem_doors(dist, rows):
    """Register routes generated after the early project doors check."""
    target = dist / 'api/doors.json'
    if not target.is_file():
        return
    data = json.loads(target.read_text())
    routes = {'/en/problems/browse/': 'osos'}
    for row in rows:
        url = row['url']
        if row['kind'] == 'problem' and url not in data['index'] and url.startswith('/en/problems/'):
            routes[url] = next((p for p in row['project'] if p in data['projects']), 'osos')
    for url, owner in routes.items():
        data['index'][url] = owner
        data['door_of'][url] = 'problems'
    write(dist, '/api/doors.json', dump(data))


def doors(dist):
    graph = json.loads((dist/'api/graph-views.json').read_text())
    for lang in ('en','fa'):
        base = f'/{lang}/'
        links = ' · '.join(anchor(base+k+'/',label(lang,k)) for k in LISTS)
        path = dist/lang/'idea-map/index.html'
        if path.exists() and 'class="item-door"' not in path.read_text():
            archive = base+'idea-map/archive/'
            html = path.read_text()
            write(dist,archive,html)
            door = ('<p class="item-door">'+links+' · '+anchor(archive,label(lang,'Everything on one page'))+'</p>')
            # The reader wraps its Markdown in an article. Keep its header and the Explorer link.
            if '<article id="reading"' in html:
                short = re.sub(r'(<article id="reading"[^>]*>).*?</article>',
                               lambda m:m[1]+anchor('/explore/#/map',label(lang,'Explorer'))+door+'</article>',
                               html,count=1,flags=re.S)
                short = re.sub(r'<details class="toc"[^>]*>.*?</details>', '', short, flags=re.S)
            else:
                short = re.sub(r'<h2\b.*?(?=</main>)',lambda m:door,html,count=1,flags=re.S)
            if short==html:
                short = html.replace('</main>',door+'</main>',1)
            path.write_text(short)
        for node in graph['nodes']:
            kind = node['kind']
            if kind not in ('topic','project','person'):
                continue
            value = node['id'].split('/')[-1]
            routes = []
            if kind=='person':
                routes.append('people/'+('maintainer' if node.get('author') else value))
                value = slugify(node['title'])
            elif kind=='topic':
                routes.append('wiki-'+value)
            else:
                routes.extend(['projects/'+value,'papers/'+value])
            for route in routes:
                path = dist/lang/route/'index.html'
                if not path.is_file():
                    continue
                html = path.read_text()
                if 'class="item-door"' in html:
                    continue
                nav = ' · '.join(anchor(base+k+'/?'+urlencode({kind:value}),label(lang,k)) for k in LISTS)
                path.write_text(html.replace('</main>',f'<nav class="item-door">{nav}</nav></main>',1))


def link_pages(dist):
    """Install the paper door and offline fallback after all English details exist."""
    from say import record_links as links
    cfg = links.pages.settings()
    live = cfg["features"].get("record_links") is True
    reviewed = json.loads((ROOT / "site/record-links.json").read_text())
    if not live and not reviewed:
        return
    if live:
        write(dist, "/en/_app/record-links.js", (ROOT / "shell/record-links.js").read_text())
    import paper_workspace
    allowed = {slug for slug, (root, _) in paper_workspace.allowed_papers(cfg=cfg).items()
               if cfg["proposals"]["papers"][root].get("released_version")
               and not cfg["proposals"]["papers"][root].get("wlf_text")}
    papers, panels = {}, {}
    t = lambda word: label("en", word)
    for slug, row in json.loads((dist / "api/papers.json").read_text())["papers"].items():
        item = links.paper(slug, row, allowed)
        if item:
            key, url, title = item
            papers[key] = (url, title)
            if live and cfg.get("follow_release_api"):
                panels[url] = links.panel(key, "paper", t)
    if not live:
        panels, routes = links.reviewed(reviewed, papers, t, anchor)
        for url, (title, body) in routes.items():
            write(dist, url, document("en", title, body))
    for url, panel in panels.items():
        path = dist / url.strip("/") / "index.html"
        html = path.read_text()
        if 'data-reviewed-links' not in html:
            path.write_text(html.replace("</main>", '<section data-reviewed-links>' + panel + '</section></main>', 1))


def build(dist, rows=None, preview=False, scale=False):
    scale_rows = None
    if scale:
        import idea_map
        if idea_map.placement_enabled():
            scale_rows = [] if rows is None else rows
    if rows is None:
        rows, detail = collect(dist, scale_rows)
        rows = details(dist,rows,detail,discussion.enabled())
        link_pages(dist)
        doors(dist)
        problem_doors(dist, rows)
    else:
        rows = problems.live_items(rows)
    rows = sorted((r for r in rows if r['status']!='duplicate'),key=lambda r:r['updated'] or '',reverse=True)
    write(dist,'/api/items.json',dump(rows))
    from say import record_pages, record_watch
    if record_watch.enabled(record_pages.settings()):
        write(dist, '/en/_app/record-watch.js', (ROOT/'shell/record-watch.js').read_text())
        write(dist, '/api/record-watch.json', dump(record_watch.histories(dist, record_watch.links(dist)[1])))
    limits = read('tools/perf_budgets.yml')
    totals = {name:sum(r['kind']==kind for r in rows) for name,kind in LISTS.items()}
    for kind in sorted(set(LISTS.values()) | {r['kind'] for r in rows}):
        subset = [r for r in rows if r['kind']==kind]
        compact = dump([dict({k:v for k,v in r.items() if k not in ('summary','summary_fa','projects','topics')},
                             version=item_feeds.revision(r))
                        for r in subset])
        write(dist,'/api/items/'+kind+'.json',compact)
        write(dist,'/api/items/'+kind+'-summaries.json',dump({r['id']:[r['summary'],r['summary_fa']] for r in subset}))
        if len(subset)>limits['item_index_rows'] or len(compact.encode())>limits['item_index_bytes']:
            print(f'items warning: {kind} {len(subset)} rows, {len(compact.encode())} bytes exceeds static query budget',file=sys.stderr)
        if kind in LISTS.values():
            if sum(bool(r['pinned']) for r in subset)>2:
                raise ValueError('At most two pinned items per kind')
            for lang in ('en','fa'):
                lists(dist,subset,lang,kind+'s',totals,preview)
    for asset in ('items.js','items.css','item-browse.js'):
        write(dist,'/en/_app/'+asset,(ROOT/'shell'/asset).read_text())
    if scale:
        import scale_build
        scale_build.build(dist, rows, scale_rows=scale_rows)


if __name__ == '__main__':
    if '--scale-live' not in sys.argv[2:] and (Path(sys.argv[1])/'en/_app/scale-live.js').is_file():
        import scale_build
        scale_build.guard_pages(Path(sys.argv[1]))
    build(Path(sys.argv[1]),preview='--preview-raise' in sys.argv[2:],
          scale='--scale-live' in sys.argv[2:])
