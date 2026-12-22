"""Small first steps from the current public build. No editor or submission access."""
from collections import defaultdict
from html import escape
import json
import os
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
import yaml

from say.request_guard import PRIVATE_DETAIL, public_record
from say.status_page import public_text

# Time and skill indices refer to the lists in contribute.yml.
GROUP = {'question': (0, 0), 'citation': (0, 1), 'claim': (1, 1),
         'moment': (1, 1), 'figure': (1, 2), 'link': (1, 3),
         'practice': (1, 3), 'problem': (2, 1)}
ROUTE = re.compile(r'/en/(?:[a-z0-9][a-z0-9-]*/)+')
UNSAFE = re.compile(r'[@<>]|\b(?:wlf|localhost|tweet|twitter|[a-z]+-\d+)\b', re.I)
DOI = re.compile(r'10\.\d{4,9}/[^\s<>"]+')


def safe(title):
    return public_text(title) and not UNSAFE.search(title) and not PRIVATE_DETAIL.search(title)


def page(dist, url):
    if ROUTE.fullmatch(url) and not PRIVATE_DETAIL.search(url) and not re.search(
            r'/(?:wlf(?:-[^/]*)?|[a-z]-[0-9]+)/', url):
        path = dist / url.strip('/') / 'index.html'
        if path.is_file():
            return BeautifulSoup(path.read_text(), 'html.parser')
    return None


def incomplete(ref):
    text = ref.get_text(' ', strip=True)
    if DOI.search(text) or ref.find('a', href=DOI):
        return False
    # A linked web page need not have a DOI.
    return bool(re.search(r'\bdoi\b.{0,12}(?:missing|fill|todo|needed|pending|\?)', text, re.I)
                or not ref.find('a', href=True) and 'http' not in text)


def broken(dist, url, doc, href):
    target = urlsplit(urljoin(url, href))
    if target.netloc or target.scheme or not ROUTE.fullmatch(target.path):
        return False
    dest = doc if target.path == url else page(dist, target.path)
    return dest is None or bool(target.fragment and not dest.find(id=target.fragment))


def manuscript(dist, url, doc, title, words):
    reader = doc.find(id='reading')
    if not reader:
        return
    for kind, selector in [('figure', 'figure img'), ('citation', '.rp-ref, .refs > li'),
                           ('link', 'a.xref[href], a[href^="#"]')]:
        for number, node in enumerate(reader.select(selector), 1):
            if kind == 'figure' and node.get('alt', '').strip():
                continue
            if kind == 'citation' and not incomplete(node):
                continue
            if kind == 'link' and not broken(dist, url, doc, node['href']):
                continue
            target = node if node.has_attr('id') else node.find_parent(id=True)
            anchor = target['id']
            if (re.fullmatch('[a-zA-Z0-9_-]+', anchor) and not PRIVATE_DETAIL.search(anchor)
                    and not re.fullmatch(r'[A-Z]-[0-9]+', anchor)):
                yield kind, words['location'].format(title=title, kind=words['labels'][kind],
                                                     number=number), url + '#' + anchor


def print_tasks(doc, words):
    # Only public, numbered print locations. Never copy a caption, label, file,
    # account, statement or link target from the protected paper.
    for node in doc.select('[id^="place-"]'):
        match = re.fullmatch(r'place-([1-7A])-(image|reference|link)-(\d+)', node['id'])
        if not match:
            continue
        chapter, label, number = match.groups()
        if label == 'image' and (node.name != 'img' or node.get('alt', '').strip()):
            continue
        if label == 'reference' and not incomplete(node.parent):
            continue
        kind = {'image': 'figure', 'reference': 'citation', 'link': 'link'}[label]
        title = words['print'].format(chapter=chapter)
        yield kind, words['location'].format(title=title, kind=words['labels'][kind],
                                             number=number), '/en/print/#' + node['id']


def generate(dist, root, words):
    def data(name, default):
        path = dist / 'api' / (name + '.json')
        return json.loads(path.read_text()) if path.is_file() else default

    guide = '/en/contribute/tasks/send/'
    infra = root / 'docs/system/02-infrastructure.md'
    if (infra.is_file() and re.search(r'^\| *\d+ *\| Recovery,', infra.read_text(), re.M)
            and page(dist, guide)):
        yield 'practice', words['sample'], guide

    from logic_map import extract, public_paper
    catalog = data('papers', {})
    papers = catalog.get('papers', {})
    urls = {paper['url'] for paper in papers.values()}
    for slug, paper in papers.items():
        if not public_paper(paper) or slug == 'wlf-propaganda' or not safe(paper['title']):
            continue
        url = paper['url']
        doc = page(dist, url)
        if doc:
            yield from manuscript(dist, url, doc, paper['title'], words)
            # Use the same passage checks as the optional logic map.
            groups = extract(slug, paper, catalog.get('questions', {}), str(doc), {}, [])
            for claim in groups['claims']:
                if claim.gap and safe(claim.title):
                    yield 'claim', claim.title, url + claim.url
    printed = page(dist, '/en/print/')
    if printed:
        yield from print_tasks(printed, words)

    for item in data('items', []):
        kind, url = item['kind'], item['url']
        if not public_record(item) or kind not in ('problem', 'question') or 'wlf-propaganda' in item['project']:
            continue
        if not safe(item['title']) or item['state'] in ('done', 'aside'):
            continue
        if kind == 'question' and (item['status'] != 'open' or item['counts']['answers']):
            continue
        if kind == 'problem' and papers.keys() & set(item['project']):
            continue
        doc = page(dist, url)
        if not doc:
            continue
        if kind == 'problem' and any(a['href'].split('#')[0] in urls for a in doc.select('main a[href]')):
            continue
        yield kind, item['title'], url

    for q in data('qa', {}).get('questions', []):
        if not public_record(q) or not safe(q['title']) or any('wlf' in key for key in q['asks_about']):
            continue
        url = '/en/questions/' + q['slug'] + '/'
        doc = page(dist, url)
        if doc:
            for n, claim in enumerate(q['claims'], 1):
                anchor = f'p-claim-{n}'
                if public_record(claim) and not claim['sources'] and not claim.get('ref') and doc.find(id=anchor):
                    yield 'claim', words['location'].format(title=q['title'], kind=words['labels']['claim'],
                                                           number=n), url + '#' + anchor

    url = '/en/science-through-time/'
    timeline = page(dist, url) if os.getenv('OSOS_TIME_VIEW') == '1' else None
    if timeline:
        history = yaml.safe_load((root / 'site/map/history.yml').read_text())
        for moment in history['moments']:
            anchor = 'm-' + moment['id']
            title = moment['short']['en']
            if (public_record(moment) and len(set(moment['src'])) == 1 and safe(title) and re.fullmatch('[a-z0-9-]+', anchor)
                    and not PRIVATE_DETAIL.search(anchor) and timeline.find(id=anchor)):
                yield 'moment', title, url + '#' + anchor


def cards(dist, root, words):
    from say.notes import PAPER
    from tools import paper_workspace

    settings = root / 'editor/config.json'
    cfg = yaml.safe_load(settings.read_text()) if settings.is_file() else {}
    slug = PAPER.strip('/').split('/')[-1]
    empty = f'<p>{escape(words["empty"])}</p>'
    if (os.getenv('OSOS_SIGNUP', cfg.get('signup')) != 'open'
            or slug not in paper_workspace.allowed_papers(copies=True, cfg=cfg)):
        return empty
    reader = page(dist, PAPER)
    if not reader:
        return empty

    groups = defaultdict(list)
    seen = set()

    def add(group, title, anchor):
        if anchor in seen or len(groups.get(group, ())) >= 4:
            return
        if not re.fullmatch(r'p-[a-z0-9-]+-[1-9][0-9]*', anchor):
            return
        copy = paper_workspace.copy_url(slug, 'en', anchor)
        if not reader.select_one(f'#reading p[id="{anchor}"]') or not reader.find(
                'a', attrs={'data-copy': anchor, 'href': copy}):
            return
        seen.add(anchor)
        groups[group].append(
            f'<li><a href="{PAPER}#{anchor}">{escape(title)}</a> '
            f'<a href="{escape(copy)}" data-copy="{anchor}">{escape(words["action"])}</a></li>')

    # Reuse the release-checked suggestions already filtered by public history.
    for row in reader.select('#first-contributions li'):
        add(words['edits'], row.a.get_text(strip=True), row.a['href'].removeprefix('#'))
    for kind, title, url in generate(dist, root, words):
        path, _, anchor = url.partition('#')
        if path == PAPER and kind in ('claim', 'link'):
            time, skill = GROUP[kind]
            group = words['times'][time] + ' · ' + words['skills'][skill]
            add(group, words[kind] + ' · ' + title, anchor)
    if not groups:
        return empty
    out = [f'<section class="hw-sec first-tasks"><h2>{escape(words["heading"])}</h2>'
           f'<p>{escape(words["intro"])}</p>']
    for group, rows in groups.items():
        out.append(f'<h3>{escape(group)}</h3><ul>{"".join(rows)}</ul>')
    return ''.join(out) + '</section>'
