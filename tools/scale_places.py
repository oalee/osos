"""English SCALE-LIVE placement projection. Only screened release cards supply public text and URLs."""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from html import escape
from heapq import nsmallest
import json
import re
from urllib.parse import urlencode

import idea_map
import items_index as items
import problems
from scale_live import ITEM_KINDS, LEVELS, facet, fingerprint


FIELDS = {'idea': 'addresses', 'question': 'asked_about', 'project': 'works_on'}


def subjects(graph, cards, key):
    """Return direct public subjects and the groups that count this item.

    Only a problem target rolls up to wider problems. Stop at a hidden
    parent. Never follow another item's addresses, works_on or reports_on.
    """
    row = graph[key]
    field = FIELDS[row['kind']]
    direct = {k for k in row.get(field, ()) if k in cards}
    groups = set()
    for target in direct:
        while target in cards and target not in groups:
            groups.add(target)
            if graph[target]['kind'] != 'problem':
                break
            target = graph[target].get('parent')
    return direct, groups


def load(dist):
    errors = []
    graph = idea_map.placement_graph(idea_map.load_graph(), errors)
    if errors:
        raise ValueError('\n'.join(errors))
    nodes = json.loads((dist/'api/graph-views.json').read_text())['nodes']
    return Places(graph, {n['id']: n['area'] for n in nodes
                          if n['kind'] in ('idea', 'project') and n.get('area')})


@dataclass(slots=True)
class Card:
    pos: int
    url: str
    title: str
    state: str


@dataclass(slots=True)
class Group:
    count: int = 0
    opened: int = 0
    examples: list = field(default_factory=list)
    questions: list = field(default_factory=list)

    def add(self, key, state):
        self.count += 1
        if len(self.examples) < 3:
            self.examples.append(key)
        if state == 'open':
            self.opened += 1
            if len(self.questions) < 3:
                self.questions.append(key)


def route(kind, **params):
    # The paper reader owns /papers/. Its records can also be found from Projects.
    base = 'project' if kind == 'paper' else kind
    return '/en/' + base + 's/?' + urlencode(dict(kind=kind, **params))


def group_label(kind, name, other, via):
    if name == 'linked':
        if other == 'project' and kind != 'paper':
            return 'In a project'
        if kind in ('project', 'question'):
            return ('Works on ' if kind == 'project' else 'Asks about ') + other + 's'
        return {'idea': 'Problems addressed', 'paper': 'Reports on', 'problem': 'Serves'}[kind]
    if via == 'serves':
        return 'Project problems serving this one'
    if other == kind:
        return 'Narrower ' + other + 's'
    if kind == 'project':
        return 'Papers reporting on this work' if other == 'paper' else other.capitalize() + 's in this project'
    return {'idea': 'Ideas addressing this problem', 'project': 'Projects working on this',
            'question': 'Questions about this'}[other]


class Places:
    def __init__(self, graph, areas):
        self.graph = graph
        self.unplaced = {r['id'] for r in idea_map.unplaced(graph)}
        self.keys = {(r['kind'], items.public_id(k)): k for k,r in graph.items()}
        self.areas = areas
        self.cards = {}
        self.groups = defaultdict(dict)
        self.totals = Counter()

    def prepare(self, db):
        # Stage each edge once. Appending a token at a time to a popular
        # target's posting would repeatedly copy all its incoming links.
        db.execute('CREATE TEMP TABLE placement_terms(pos INTEGER, term TEXT)')

    def add(self, db, pos, row, card):
        kind = row['kind']
        key = self.keys.get((kind, row.get('id')))
        area = self.areas.get(key) or row.get('area')
        if kind == 'paper' and key:
            area = self.areas.get(self.graph[key].get('project'))
        if area in items.AREAS:
            self.totals[kind, area] += 1
            card['area'] = items.AREAS[area]['title']
            db.execute('INSERT INTO placement_terms VALUES (?,?)', (pos, facet('area', area)))
        if key is not None:
            level = self.graph[key]['level']
            card['level'] = level
            self.cards[key] = Card(pos, card['url'], card['title'], card['state'])
            if level == 'world':
                self.totals['world', kind, area] += 1
            db.execute('INSERT INTO placement_terms VALUES (?,?)', (pos, facet('level', level)))

    def ancestors(self, key):
        while (key := self.graph[key].get('parent')) in self.cards:
            yield key

    def index(self, db):
        db.executescript("""
            CREATE TABLE areas(name TEXT PRIMARY KEY) WITHOUT ROWID;
            CREATE TABLE branches(kind TEXT, field TEXT, url TEXT, via TEXT,
                label TEXT COLLATE NOCASE, n INTEGER, opened INTEGER,
                PRIMARY KEY(kind,field,url,via)) WITHOUT ROWID;
            CREATE INDEX titles ON branches(kind,field,via,label);
            CREATE INDEX subjects ON branches(field,url);
        """)
        db.executemany('INSERT INTO areas VALUES (?)', ((a,) for a in items.AREAS))

        def include(owner, member, name, via=''):
            kind = self.graph[member]['kind']
            card = self.cards[member]
            groups = self.groups[owner]
            index = name, kind, via
            if index not in groups:
                groups[index] = Group()
            groups[index].add(member, card.state)
            term = name + via + fingerprint(self.cards[owner].url)
            db.execute('INSERT INTO placement_terms VALUES (?,?)', (card.pos, term))

        unlinked = defaultdict(Group)
        for key, card in self.cards.items():
            row = self.graph[key]
            kind = row['kind']
            parents = set(self.ancestors(key))
            if kind in FIELDS:
                targets, linked = subjects(self.graph, self.cards, key)
                if not targets:
                    unlinked[kind].add(key, card.state)
                    db.execute('INSERT INTO placement_terms VALUES (?,?)',
                               (card.pos, 'part' + fingerprint('unlinked')))
            else:
                field = 'reports_on' if kind == 'paper' else 'serves'
                targets = {k for k in row.get(field, ()) if k in self.cards}
                linked = targets.copy()
                for target in targets:
                    linked.update(self.ancestors(target))
            # Project containment and same-kind breadcrumbs are independent
            # of the subject. Neither can supply a missing subject.
            project = row.get('project')
            if project in self.cards:
                targets.add(project)
                linked.add(project)
                linked.update(self.ancestors(project))
            for target in sorted(targets):
                include(key, target, 'linked')
            for owner in (parents | linked) - {key}:
                include(owner, key, 'part')
                if self.graph[owner]['kind'] == self.graph[key]['kind'] == 'problem':
                    if owner in parents:
                        include(owner, key, 'part', 'parent')
                    if owner in linked:
                        include(owner, key, 'part', 'serves')
        db.executescript('''
            CREATE INDEX placement_positions ON placement_terms(pos);
            UPDATE postings SET terms = terms || ' ' || (
                SELECT group_concat(term, ' ') FROM placement_terms WHERE pos=postings.rowid
            ) WHERE rowid IN (SELECT pos FROM placement_terms);
            DROP TABLE placement_terms;
        ''')
        db.executemany('INSERT INTO branches VALUES (?,?,?,?,?,?,?)', (
            (kind, 'part', 'unlinked', '', 'No link yet', g.count, g.opened)
            for kind, g in unlinked.items()))
        db.executemany('INSERT INTO branches VALUES (?,?,?,?,?,?,?)', (
            (kind, name, self.cards[k].url, via, self.cards[k].title, g.count, g.opened)
            for k, groups in self.groups.items() for (name, kind, via), g in groups.items()))

    def link(self, key):
        return items.anchor(self.cards[key].url, self.cards[key].title)

    def detail(self, key):
        kind = self.graph[key]['kind']
        card = self.cards[key]
        trail = [items.anchor('/en/'+kind+'s/', kind.capitalize()+'s')]
        trail.extend(self.link(k) for k in reversed(list(self.ancestors(key))))
        trail.append(escape(card.title))
        level = LEVELS[self.graph[key]['level']]
        note = 'No wider item or subject has been proposed yet.' if key in self.unplaced else ''
        out = ['<section class="scale-place" data-search-ignore>',
               '<nav aria-label="Breadcrumb">' + ' › '.join(trail) + '</nav>',
               f'<p>{level} · Proposed placement · AI draft, not reviewed by a person. {note}</p>']
        groups = self.groups.get(key, {})
        for (name, other, via), group in sorted(groups.items()):
            if (name, other, via) == ('part','problem','') and kind == 'problem':
                continue  # Show narrower problems and project problems serving this one separately.
            label = group_label(kind, name, other, via)
            options = {name: card.url}
            if via:
                options['via'] = via
            count, examples = group.count, group.examples
            more = ''
            if other == 'question' and name == 'part':
                if group.opened:
                    if group.opened < count:
                        more = ' · ' + items.anchor(route(other, **options), f'All {count} questions')
                    count, examples = group.opened, group.questions
                    label = 'Open questions'
                    options['state'] = 'open'
                else:
                    more = ' · None open'
            all_link = items.anchor(route(other, **options), f'All {count}')
            out.append(f'<details><summary>{label} ({count})</summary><ul>' +
                       ''.join('<li>'+self.link(k)+'</li>' for k in examples) + f'</ul>{all_link}{more}</details>')
        if not groups:
            out.append('<p>No narrower or linked items yet.</p>')
        return ''.join(out) + '</section>'

    def enhance(self, dist):
        for key, card in self.cards.items():
            path = dist/card.url.strip('/')/'index.html'
            if not path.is_file():
                continue
            html = path.read_text()
            if 'http-equiv="refresh"' in html:
                continue
            if self.graph[key]['kind'] in ('problem', 'project'):
                # Replace the template's shorter trail with the full parent chain.
                html = re.sub(r'<p class="crumb">.*?</p>', '', html, count=1)
            block = '<!--scale-place-->' + self.detail(key) + '<!--/scale-place-->'
            html = re.sub('<!--scale-place-->.*?<!--/scale-place-->', '', html, flags=re.S)
            html = re.sub(r'<main\b[^>]*>', lambda m:m[0]+block, html, count=1)
            css = '<link rel="stylesheet" href="/en/_app/scale-live.css">'
            if css not in html:
                html = html.replace('</head>', css+'</head>', 1)
            path.write_text(html)

    def overview(self, kind):
        out = ['<div data-branches>']
        if kind == 'problem':
            out.append('<h2>Why science is not open yet</h2><div class="scale-roots">')
            for slug, (label, _) in zip(problems.ROOTS, problems.CARDS):
                key = 'problem/' + slug
                if key not in self.cards:
                    continue
                url = self.cards[key].url
                links = []
                for other in ('problem','idea','project'):
                    group = self.groups.get(key, {}).get(('part',other,''))
                    n = group.count if group else 0
                    text = f'{n} narrower' if other == 'problem' else f'{n} {other}' + ('s' if n != 1 else '')
                    links.append(items.anchor(route(other, part=url), text) if n else text)
                out.append('<div><h3>'+items.anchor(url, label)+'</h3>'+' · '.join(links)+'</div>')
            out.append('</div><h2>Problems research works on, by area</h2>')
        else:
            title, types = {
                'idea': ('By the problem they address', ('problem',)),
                'question': ('By what they ask about', ('problem','idea','paper')),
                'project': ('By what they work on', ('problem','idea')),
            }[kind]
            out.append(f'<h2>{title}</h2>')
            branches = nsmallest(21, (
                (-groups['part', kind, ''].count, self.cards[key].title, self.cards[key].url)
                for key, groups in self.groups.items()
                if ('part', kind, '') in groups and self.graph[key]['kind'] in types))
            out.append(' · '.join(items.anchor(route(kind, part=url), f'{label} ({-n})')
                                  for n,label,url in branches[:20]))
            if len(branches) > 20:
                out.append('<p>Use Part of to find more.</p>')
            out.append('<h2>By area</h2>')
        areas = []
        for area, data in items.AREAS.items():
            filters = dict(area=area)
            if kind == 'problem':
                if area == 'science':
                    continue
                filters['level'] = 'world'
                n = self.totals['world', kind, area]
            else:
                n = self.totals[kind, area]
            areas.append(items.anchor(route(kind, **filters), f'{data["title"]} ({n})'))
        out.append(' · '.join(areas))
        if kind == 'problem':
            out.append('<p>Problems inside projects are on each project’s page.</p>')
        return ''.join(out) + '</div>'

    def filters(self, db, kind):
        def select(name, label, options):
            return f'<label>{label}<select name="{name}">' + ''.join(
                f'<option value="{escape(k)}"'+(' selected' if name == 'kind' and k == kind else '')+
                f'>{escape(v)}</option>' for k,v in options) + '</select></label>'
        parts = db.execute("""SELECT url,label,n FROM branches
                              WHERE kind=? AND field='part' AND via='' ORDER BY n DESC,label LIMIT 20""", (kind,))
        return (select('kind', 'Kind', [(k,k.capitalize()+'s') for k in (*ITEM_KINDS, 'paper')]) +
                select('level','Level',[('', 'Any'), *LEVELS.items()]) +
                '<label>Find a wider item<input type="search" data-find-part maxlength="160" placeholder="Start of title"></label>' +
                select('part', 'Part of', [('', 'Any')] + [(u,f'{t} ({n})') for u,t,n in parts]) +
                select('area','Area',[('', 'Any')] + [(k,a['title']) for k,a in items.AREAS.items()]) +
                '<input type="hidden" name="linked"><input type="hidden" name="via">')
