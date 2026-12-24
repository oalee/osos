"""Read-only queries on a release. No editor, account or queue dependencies."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import threading
import time
import unicodedata

ITEM_KINDS = ('idea', 'problem', 'question', 'project')
KINDS = ITEM_KINDS + ('person',)
PERSON_FACETS = ('when', 'type', 'period', 'area', 'topic', 'does')
PERSON_LIMIT = 20
SORTS = ('new', 'active', 'help')
LEVELS = {'open-science': 'Open science', 'world': 'In the world', 'project': 'In a project'}
PLACE_FILTERS = {'level', 'area', 'part', 'parts', 'linked', 'via'}
STATES = ('open', 'active', 'done', 'aside')
LIMIT = 25
LIVE = Path(__file__).resolve().parents[1] / 'site/_build/live/browse.sqlite'
READERS = threading.BoundedSemaphore(4)


def words(text):
    return re.findall(r'[^\W_]+', unicodedata.normalize('NFKC', text).casefold())


def fingerprint(text):
    return sha256(text.encode()).hexdigest()[:20]


def facet(field, value):
    return field + fingerprint(' '.join(words(value)))


def person_keys(row):
    # Keep seek keys stable across insertions. Reserve a separate prefix for people.
    name = row['title'].casefold().encode().hex()[:79].ljust(79, '0')
    # Keep both paging orders within the active and historical sections.
    group = '1' if row['facets']['when'] == ['history'] else '0'
    tail = name + fingerprint(row['url'])
    day = row['recent']
    recent = 99999999 if day is None else 90000000 - day
    return 'f' + group + tail, f'f{group}{recent:08d}' + tail


def page(db, order, match, signature, cursor='', limit=LIMIT):
    """Seek in the chosen posting order. Only hydrate one page of matches."""
    backward = False
    boundary = 0
    if cursor:
        parsed = re.fullmatch(r'([pn])([0-9a-f]{29}|f[0-9a-f]{100,108})([0-9a-f]{20})', cursor)
        if not parsed or fingerprint(signature + cursor[:-20]) != parsed[3]:
            raise ValueError
        backward = parsed[1] == 'p'
        # Resolve against this release even if the boundary item was removed.
        op, direction = ('<', 'DESC') if backward else ('>', 'ASC')
        row = db.execute(f'SELECT pos FROM rank_{order} WHERE key {op} ? ORDER BY key {direction} LIMIT 1',
                         (parsed[2],)).fetchone()
        if not row:
            return dict(rows=[], previous='', next='')
        boundary = row[0]
    op, direction = ('<=', 'DESC') if backward else ('>=', 'ASC')
    table = 'search_' + order
    hits = db.execute(f'''SELECT rowid FROM {table} WHERE {table} MATCH ?
                          AND rowid {op} ? ORDER BY rowid {direction} LIMIT ?''',
                      (match, boundary, limit + 1)).fetchall()
    result = []
    for pos in hits[:limit]:
        key, body = db.execute(f'''SELECT key, body FROM rank_{order} JOIN doc ON doc.rowid=ref
                                    WHERE pos=?''', pos).fetchone()
        result.append((key, json.loads(body)))
    if backward:
        result.reverse()

    def link(side, index):
        prefix = side + result[index][0]
        return prefix + fingerprint(signature + prefix)

    more = len(hits) > limit
    return dict(rows=[body for _, body in result],
                previous=link('p', 0) if result and (more if backward else cursor) else '',
                next=link('n', -1) if result and (cursor if backward else more) else '')


def similar(db, kind, query):
    """Prefer a whole title, then shared title words, including partial drafts."""
    if kind in ('project', 'person', 'paper'):
        raise ValueError
    tokens = words(query)
    if not tokens:
        return dict(rows=[])
    scope = 'k' + kind + ' '
    exact = page(db, 'active', scope + facet('exact', query), '', limit=3)['rows']
    stop = {'the', 'and', 'can', 'for', 'with', 'how', 'are', 'what', 'from', 'this'}
    terms = list(dict.fromkeys('t' + w for w in tokens if len(w) > 2 and w not in stop))[:8]
    candidates = {}
    if terms and len(exact) < 3:
        for joiner in (' AND ', ' OR '):
            match = scope + 'AND (' + joiner.join(terms) + ')'
            for item in page(db, 'active', match, '', limit=16)['rows']:
                candidates[item['url']] = item
            if len(candidates) >= 3 or len(terms) == 1:
                break
    def overlap(item):
        return len(set(tokens).intersection(words(item['title'])))
    ranked = exact + sorted(candidates.values(), key=overlap, reverse=True)
    unique = {item['url']: item['title'] for item in ranked}
    return dict(rows=[dict(url=u, title=t) for u, t in list(unique.items())[:3]])


def place_terms(db, params, terms):
    """Look up only precomputed groups. Counts never require scanning a result set."""
    kind = params['kind']
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='branches' AND type='table'").fetchone():
        raise ValueError
    if 'parts' in params:
        if len(params) != 2:
            raise ValueError
        prefix = params['parts'].strip()
        rows = db.execute("""SELECT url,label,n FROM branches
                             WHERE kind=? AND field='part' AND via='' AND label>=?
                             ORDER BY label LIMIT 20""", (kind, prefix))
        return dict(parts=[dict(url=u, title=t, count=n) for u, t, n in rows
                           if t.casefold().startswith(prefix.casefold())])
    if level := params.get('level'):
        if level not in LEVELS:
            raise ValueError
        terms.append(facet('level', level))
    if area := params.get('area'):
        if not db.execute('SELECT 1 FROM areas WHERE name=?', (area,)).fetchone():
            raise ValueError
        terms.append(facet('area', area))
    field = 'linked' if params.get('linked') else 'part'
    via = params.get('via', '')
    if (via and (not params.get('part') or via not in ('serves', 'parent'))) or (
            field == 'linked' and params.get('part')):
        raise ValueError
    if url := params.get(field):
        row = db.execute("""SELECT label,n,opened FROM branches
                            WHERE kind=? AND field=? AND url=? AND via=?""",
                         (kind, field, url, via)).fetchone()
        if not row and field == 'part' and not via:
            # Switching Kind can leave a valid branch with zero matches.
            row = db.execute("SELECT label,0,0 FROM branches WHERE field='part' AND url=? LIMIT 1",
                             (url,)).fetchone()
        if not row:
            raise ValueError
        terms.append(field + via + fingerprint(url))
        info = dict(title=row[0])
        if not any(params.get(k) for k in ('q','topic','needs','level','area','lang')):
            if not params.get('state'):
                info['total'] = row[1]
            elif params['state'] == 'open':
                info['total'] = row[2]
        return info
    return {}


def query(db, params):
    if not isinstance(params, dict):
        raise ValueError
    person = params.get("kind") == "person"
    allowed = {"kind", "q", "sort", "cursor", *PERSON_FACETS} if person else {
            'kind', 'q', 'topic', 'state', 'needs', 'lang', 'sort', 'cursor', 'suggest', 'topics', *PLACE_FILTERS}
    if (set(params) - allowed or any(not isinstance(v, str) or len(v) > 160 for v in params.values())):
        raise ValueError
    kind = params.get('kind')
    if kind not in KINDS and kind != 'paper':
        raise ValueError
    terms = ['k' + kind]
    info = {}
    if not person and (kind == 'paper' or PLACE_FILTERS.intersection(params)):
        info = place_terms(db, params, terms)
        if 'parts' in info:
            return info
    if 'topics' in params:
        if len(params) != 2:
            raise ValueError
        prefix = params['topics'].strip()
        # NOCASE range scan, bounded even when every item has its own topic.
        rows = db.execute('SELECT label FROM topics WHERE kind=? AND label>=? ORDER BY label LIMIT 40',
                          (kind, prefix))
        return dict(topics=[t for t, in rows if t.casefold().startswith(prefix.casefold())])
    if 'suggest' in params:
        if len(params) != 2:
            raise ValueError
        return similar(db, kind, params['suggest'])
    if person:
        order = {'recent':'active', 'name':'new'}.get(params.get('sort', 'recent'))
        if not order:
            raise ValueError
        for key in PERSON_FACETS:
            if value := params.get(key):
                terms.append(facet(key, value))
    else:
        order = params.get('sort', 'new')
        if order not in SORTS:
            raise ValueError
        for key, choices in [('state', STATES), ('needs', ('yes', 'no')), ('lang', ('en', 'fa'))]:
            if value := params.get(key):
                if value not in choices:
                    raise ValueError
                terms.append(key + value)
        if topic := params.get('topic'):
            terms.append(facet('topic', topic))
    tokens = words(params.get('q', ''))
    if len(tokens) > 16 or (not tokens and params.get('q', '').strip()):
        raise ValueError
    terms.extend('w' + token + ('*' if person else '') for token in tokens)
    match = ' '.join(terms)
    result = page(db, order, match, order + match, params.get('cursor', ''), PERSON_LIMIT if person else LIMIT)
    return {**result, **info}


def respond(request):
    if not LIVE.is_file():
        return request.send(404, {})
    params = request.json_body(4096)
    if not READERS.acquire(blocking=False):
        return request.send(429, {})
    try:
        # Pin the symlink target for one request. Never retain a withdrawn release.
        uri = LIVE.resolve(strict=True).as_uri() + '?mode=ro&immutable=1'
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.execute('PRAGMA query_only=ON')
            db.execute('PRAGMA cache_size=-2048')
            deadline = time.monotonic() + 0.3
            db.set_progress_handler(lambda: time.monotonic() > deadline, 1000)
            result = query(db, params)
    except ValueError:
        return request.send(400, {})
    except (OSError, sqlite3.Error):
        return request.send(503, {})
    finally:
        READERS.release()
    return request.send(200, result)
