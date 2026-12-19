"""Atom views of the public item projection. Keep separate from paper feed cleanup."""
import hashlib
import json
import re

import feeds


def revision(row):
    # Same-day edits and counts can change without advancing the calendar date.
    return hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:16]


def eligible(row):
    return not any(re.search(r'\bwlf\b', text, re.I) for text in
                   (row['url'], row['title'], row.get('title_fa') or '', *row['project']))


def item_name(row):
    return 'items/' + row['kind'] + 's/item/' + row['url'].split('/',3)[3].rstrip('/')


def write_views(dist, lang, name, views, headings, title, href):
    generated = set()

    def emit(path, heading, target, events):
        feeds.write(dist, lang, path, (heading, heading), target, events, feeds.stamp('1970-01-01'))
        generated.add(path+'.atom')

    events = {}
    folder = 'items/'+name
    for row in views['all']:
        if not re.fullmatch('/en/'+name+r'/(?:[a-z0-9-]+/)+', row['url']):
            raise ValueError('Unsafe item feed route')
        if not eligible(row):
            continue
        text = title(row).replace('/', '∕')
        dest = href(row)
        when = feeds.stamp(row['updated'] or row['created'] or '1970-01-01')
        event = (row['url'], when, (text, text), dest)
        events[row['url']] = event
        emit(item_name(row), text, dest, [event])
    for tab, rows in views.items():
        target = name+'/' + ('' if tab in ('all','open') else 'browse/tab/'+tab+'/')
        emit(folder+'/'+tab, headings[tab], target, [events[r['url']] for r in rows if r['url'] in events])
    root = dist/lang/'feeds'
    for old in (root/folder).rglob('*.atom'):
        if old.relative_to(root).as_posix() not in generated:
            old.unlink()
