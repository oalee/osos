"""Build the private browsing index from public list projections."""
from datetime import date
from html import escape as esc
from pathlib import Path
import json
import re

import items_index as items
from site_search import UNSAFE, BLOCKED
from say.request_guard import public_record
from scale_live import ITEM_KINDS, PERSON_FACETS, person_keys, SORTS, STATES, words, fingerprint, facet


def project_rows(data, doors, dates):
    for p in data['rows']:
        if p['k'] != 'project' or not public_record(p):
            continue
        slug = p['s']
        door = doors.get(slug)
        if not door or not public_record(door) or door.get('home') != p['u']:
            continue
        status = p['st'].split(',')[0]
        state = {'Done':'done', 'Paused':'aside', 'Idea':'open', 'Proposal':'open'}.get(status, 'active')
        yield dict(kind='project', id=slug, url=p['u'], title=p['t'], summary=p.get('g', ''),
                   topics=[data['topics'][key] for key in p['tp'] if key in data['topics']],
                   languages=['en'], state=state, needs=[need['k'] for need in p['n']],
                   updated=p['d'], created=dates.get(slug, ''))


def paper_rows(dist, doors):
    for slug, paper in json.loads((dist/'api/papers.json').read_text())['papers'].items():
        door = doors.get(slug)
        # On the public paper reader 'draft' can repeat the visible status
        # sentence. A flag, private status or unpublished route still excludes it.
        if (isinstance(paper.get('draft'), str) and paper['draft'].rstrip('.') == paper.get('status')
                and paper['draft'].startswith('Draft, ')):
            paper = dict(paper, draft=False)
        if (not door or not public_record(door) or not public_record(paper)
                or paper['project'] != door['home'] or 'wlf' in slug.lower()):
            continue
        if paper['url'] != f'/en/papers/{slug}/' and (slug, paper['url']) != ('osos', '/en/osos-paper/'):
            continue
        if not (dist/paper['url'].strip('/')/'index.html').is_file():
            continue
        yield dict(kind='paper', id='paper-'+slug, url=paper['url'], title=paper['title'],
                   summary=paper['summary'], topics=[], languages=['en'], needs=[],
                   state='active', project=[slug], created=paper.get('date'), updated=paper.get('date'))


def iso_day(day):
    return date.fromisoformat(day).isoformat() if day else ''


def project(row, papers=False):
    """Positive field list. Never serialize source objects, people or file names."""
    kind = row.get('kind')
    if (kind not in ITEM_KINDS and not (papers and kind == 'paper')) or not public_record(row):
        return
    url = row['url']
    pattern = '/en/' + kind + r's/(?:[a-z0-9][a-z0-9-]*/)+'
    if kind == 'paper':
        pattern = r'/en/(?:papers/[a-z0-9-]+|osos-paper)/'
    if (not re.fullmatch(pattern, url)
            or BLOCKED.search(url) or UNSAFE.search(url)):
        return
    state = row['state']
    if state not in STATES or 'en' not in row['languages']:
        return
    def safe(text):
        return not (UNSAFE.search(text) or '@' in text or re.search(r'\bWLF\b', text, re.I))
    if not row['title'].strip() or not safe(row['title']):
        return
    related = ' '.join(row.get('project', ()))
    summary = row.get('summary', '')
    if 'wlf' in related.lower():
        return
    if not safe(summary):
        summary = ''
    topics = [t for t in row['topics'] if t and safe(t) and len(t) <= 160][:32]
    help_needed = bool(row['needs']) and state in ('open', 'active')
    item = dict(title=row['title'][:240], url=url, summary=summary[:360], state=state,
                topics=topics, needs=help_needed, created=iso_day(row.get('created')),
                updated=iso_day(row.get('updated')))
    if row.get('review') == 'reviewed':
        item['reviewed'] = True
    return item


def person_posting(row):
    """Only store the directory card. Facets and aliases are search terms only."""
    if (not public_record(row) or row.get("former") or not row.get("title")
            or not re.fullmatch(r"/en/people/[a-z0-9-]+/", row["url"]) or BLOCKED.search(row["url"])
            or UNSAFE.search(row["url"]) or "@" in row["title"]):
        return
    card = {k: row[k] for k in ("url", "title", "summary", "meta", "ai", "builds")}
    facets = row["facets"]
    card["when"] = facets["when"][0]
    if (facets["type"] != ["agents" if card["ai"] else "people"]
            or (card["ai"] and "Run by " not in card["meta"])):
        return
    text = [card["title"], card["summary"], card["meta"], row["search"]]
    terms = ["kperson"]
    for field in PERSON_FACETS:
        for value in facets[field]:
            terms.append(facet(field, value))
            text.append(value)
    content = " ".join(text)
    if UNSAFE.search(content):
        return
    terms.extend("w" + token for token in words(content))
    name, recent = person_keys(row)
    return card, (" ".join(terms), name, recent, recent)


def compile_index(db, rows, ranking=None, places=None):
    """Single pass over input. SQLite sorts on disk with bounded page caches."""
    db.executescript('''
        PRAGMA cache_size=-8192;
        CREATE TABLE doc(body TEXT);
        CREATE TEMP TABLE postings(terms TEXT, new TEXT, active TEXT, help TEXT);
        CREATE TABLE topics(kind TEXT, label TEXT COLLATE NOCASE, PRIMARY KEY(kind,label)) WITHOUT ROWID;
    ''')
    if places:
        places.prepare(db)
    for row in rows:
        if row.get("kind") == "person":
            if posting := person_posting(row):
                card, terms = posting
                db.execute("INSERT INTO doc VALUES (?)", (items.dump(card),))
                db.execute("INSERT INTO postings VALUES (?,?,?,?)", terms)
            continue
        item = project(row, papers=places is not None)
        if not item:
            continue
        kind = row['kind']
        if ranking and kind != 'paper':
            item['ranking'] = ranking(item)
        terms = ['k'+kind, 'state'+item['state'], 'needsyes' if item['needs'] else 'needsno',
                 facet('exact', item['title'])]
        terms.extend('lang'+v for v in row['languages'] if v in ('en', 'fa'))
        for label in item['topics']:
            db.execute('INSERT OR IGNORE INTO topics VALUES (?,?)', (kind, label))
            terms.append(facet('topic', label))
        terms.extend('t'+w for w in words(item['title']))
        text = ' '.join([item['title'], item['summary'], *item['topics']])
        terms.extend('w'+w for w in words(text))
        tie = fingerprint(item['url'])
        new, active = [f'{99999999-int(d.replace("-", "") or 0):08d}' + tie
                       for d in (item['created'], item['updated'])]
        tier = '2' if not item['needs'] else '1' if row['needs'] == ['check'] else '0'
        posting = db.execute('INSERT INTO postings VALUES (?,?,?,?)',
                             (' '.join(terms), '0'+new, '0'+active, tier+active))
        if places:
            places.add(db, posting.lastrowid, row, item)
        db.execute('INSERT INTO doc VALUES (?)',
                   (json.dumps(item, ensure_ascii=False, separators=(',', ':')),))
    if places:
        places.index(db)
    # Posting lists are already in display order. Even a match on every
    # document needs just one page of rowids, without a ranking sort.
    for order in SORTS:
        db.executescript(f'''
            CREATE TABLE rank_{order}(pos INTEGER PRIMARY KEY, key TEXT UNIQUE, ref INTEGER);
            INSERT INTO rank_{order}(key,ref) SELECT {order},rowid FROM postings ORDER BY {order};
            CREATE VIRTUAL TABLE search_{order} USING fts5(terms, content='', detail=none, columnsize=0);
            INSERT INTO search_{order}(rowid,terms)
              SELECT pos,terms FROM rank_{order} CROSS JOIN postings WHERE postings.rowid=ref ORDER BY pos;
        ''')
    db.execute('DROP TABLE postings')
    db.commit()


def project_dates():
    """First tracked appearance of each public project directory, in one Git pass."""
    dates = {}
    day = ''
    for line in items.git('log', '--format=@%cs', '--name-only', '--', 'site/projects/').splitlines():
        if line.startswith('@'):
            day = line[1:]
        elif line.startswith('site/projects/'):
            slug = line.split('/')[2]
            dates[slug] = min(day, dates.get(slug, day))
    return dates


# English additions awaiting the items catalogue when translation resumes.
WAITS_FOR_FARSI = json.loads((items.ROOT/'site/scale-live-waits-for-farsi.json').read_text())


def messages(lang='en'):
    return {key: items.label(lang, text) for key, text in WAITS_FOR_FARSI.items()}


def panel(db, kind, places=None):
    tr = messages()
    base = '/en/'+kind+'s/'
    def select(name, choices, any_value=True):
        opts = f'<option value="">{tr["any"]}</option>' if any_value else ''
        for key in choices:
            word = tr['state_'+key] if name == 'state' else tr.get(key, items.label('en', key))
            opts += f'<option value="{key}">{esc(word)}</option>'
        return f'<label>{tr[name]}<select name="{name}">{opts}</select></label>'
    options = ''.join(f'<option value="{esc(label)}"></option>' for label, in db.execute(
        'SELECT label FROM topics WHERE kind=? ORDER BY label LIMIT 40', (kind,)))
    links = ''.join(items.anchor('/en/'+k+'s/', items.label('en', k+'s')) for k in ITEM_KINDS if k != kind)
    links += items.anchor('/en/people/', 'People')
    check = (items.anchor('/en/start-a-project/', tr['start']) if kind == 'project' else
             f'<details><summary>{tr["check"]}</summary><p>{tr["hint"]}</p>'
             f'<label>{tr["title"]}<input data-similar="{kind}" dir="auto" maxlength="140" autocomplete="off"></label></details>')
    filters = places.filters(db, kind) if places else ''
    overview = places.overview(kind) if places else ''
    state = select('state', STATES)
    return f'''<section hidden id="live-list" data-live-list="{kind}" lang="en" dir="ltr" data-search-ignore>
<nav aria-label="{items.label('en', 'Browse')}">{links}</nav>
<h1>{items.label('en',kind+'s')}</h1>
<form role="search" action="{base}" autocomplete="off">
<label>{tr['search']}<input name="q" type="search" dir="auto" maxlength="160"></label>
{filters}{state if places else ''}{select('sort', SORTS, False)}
<details><summary>{tr['filter'].format(n=0)}</summary><div>
<label>{tr['topic']}<input name="topic" list="live-topics" maxlength="160" dir="auto"></label>
<datalist id="live-topics">{options}</datalist>
{'' if places else state}{select('needs', ('yes', 'no'))}
{select('lang', ('en', 'fa'))}
</div></details>
<button>{tr['search']}</button><a href="{base}">{tr['reset']}</a></form>
<p data-order hidden>{tr['activity']}</p>{check}
<p>{items.label('en', items.DRAFT)}</p>
{overview}<p role="status" tabindex="-1" aria-atomic="true"></p>
<ol aria-label="{tr['page']}"></ol><nav aria-label="{tr['more']}"></nav>
<a href="{base}?classic=1">{tr['classic']}</a></section>'''


def enhance(dist, db, places=None):
    for name in ('scale-live.css', 'scale-live.js'):
        items.write(dist, '/en/_app/'+name, (items.ROOT/'shell'/name).read_text())
    tag = ('<link rel="stylesheet" href="/en/_app/scale-live.css">'
           f'<script defer data-live-words="{esc(items.dump(messages()))}" src="/en/_app/scale-live.js"></script>')
    people = dist/'en/people/index.html'
    if people.is_file():
        people.write_text(people.read_text().replace('class="people-one"', 'class="people-one" data-live-list="person"'))
    for kind in ITEM_KINDS:
        target = dist/'en'/(kind+'s')/'index.html'
        html = target.read_text()
        # The classic page remains the no-script view and handles older URLs.
        html, count = re.subn(r'(<main\b[^>]*>)', lambda m: m[1]+panel(db, kind, places)+'<div data-original>',
                              html, count=1)
        if count != 1 or '</main>' not in html:
            raise ValueError('Missing static list')
        html = html.replace('</main>', '</div></main>', 1).replace('</title>', '</title>'+tag, 1)
        html = html.replace('<script src="/en/_app/projects.js"', '<script defer src="/en/_app/projects.js"')
        target.write_text(html)
    if places:
        places.enhance(dist)
    guard_pages(dist, tag)


def guard_pages(dist, tag=''):
    extras = [dist/'explore/index.html', dist/'en/faq/index.html']
    extras.extend((dist/'en/papers').glob('*/questions/index.html'))
    extras.extend(dist/'en'/(k+'s')/'raise/index.html' for k in ITEM_KINDS[:3])
    for target in extras:
        if target.is_file() and 'wlf' not in str(target.relative_to(dist)):
            html = target.read_text()
            # The shell-only path can reuse Explorer from an earlier build.
            cleaned = re.sub(r'<!--scale-guard-->.*?<!--/scale-guard-->', '', html, flags=re.S)
            if tag and ('data-question=' in cleaned or 'raise-title' in cleaned or target.parent.name == 'explore'):
                guard = '<!--scale-guard-->'+tag+'<!--/scale-guard-->'
                cleaned = cleaned.replace('</title>', '</title>'+guard, 1)
            if cleaned != html:
                target.write_text(cleaned)


def build(dist, rows, *, scale_rows=None):
    import sqlite3
    from contextlib import closing
    from itertools import chain
    from tempfile import TemporaryDirectory
    data = json.loads((dist/'api/projects-rows.json').read_text())
    doors = json.loads((dist/'api/doors.json').read_text())['projects']
    projects = project_rows(data, doors, project_dates())
    directory = dist/'en/people/rows.json'
    people = json.loads(directory.read_text()) if directory.is_file() else []
    with TemporaryDirectory(dir=dist.parent) as work:
        path = Path(work)/'browse.sqlite'
        with closing(sqlite3.connect(path)) as db:
            from say import record_pages, record_watch
            places, papers = None, ()
            if scale_rows is not None:
                rows = scale_rows
                import scale_places
                places = scale_places.load(dist)
                papers = paper_rows(dist, doors)
            compile_index(db, chain(rows, projects, papers, people),
                          record_watch.ranking(record_pages.settings(), dist), places)
            enhance(dist, db, places)
        path.replace(dist.parent/'browse.sqlite')
