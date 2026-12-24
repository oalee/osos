"""Static Atom projection of public paper records and the whole-site snapshot index."""
import brand
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import uuid
import xml.etree.ElementTree as ET

import yaml
from osos_records.loader import Loader

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://ososcience.duckdns.org'
ATOM = 'http://www.w3.org/2005/Atom'
BLOCKED = re.compile(r'@|[/\\<>]|\b(?:[A-Z]-\d+|wlf|[0-9a-f]{12,})\b|[\x00-\x1f]', re.I)


def public(text):
    if not text.strip() or BLOCKED.search(text):
        raise ValueError('Unsafe feed label')
    return text


def stamp(day):
    return date.fromisoformat(str(day)).isoformat() + 'T00:00:00Z'


def history(root, path, *args):
    return subprocess.check_output(['git', 'log', *args, '--', path], cwd=root, text=True).strip()


def added(root, path, key):
    # Existing public checks and claims have identifiers but no publication date.
    days = history(root, path, '--format=%cs', '-S' + key).splitlines()
    if not days:
        raise ValueError('Missing public record history')
    return stamp(days[-1])


def changes(root, path):
    # Read only selected trailers, never author identity, subject or review text.
    fmt = '%H%n%cI%n%(trailers:key=Change,valueonly)%n%(trailers:key=Suggested-by,valueonly)'
    log = history(root, path, '-z', '--grep=^Change-request: ', '--format=' + fmt)
    for block in filter(None, log.split('\0')):
        commit, when, change, *names = block.splitlines()
        if change != 'accept':
            continue
        pens = [n for n in names if re.fullmatch(r"[\w .’'\-\u200c]{1,60}", n)
                and n.strip() and not BLOCKED.search(n)
                and not re.search(r'^(?:acct|account|user|thread|cr)[_-]', n, re.I)]
        yield commit, datetime.fromisoformat(when).astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), pens


def paper_events(root, folder, slug, paper, graph):
    """Yield identity, timestamp, bilingual title and language-relative destination."""
    reader = paper['url'][4:]
    base = f'papers/{slug}/'
    versions = folder/'versions.json'
    if versions.exists():
        for row in json.loads(versions.read_text())['versions']:
            n = int(row['number'])
            yield f'version/{n}', stamp(row['day']), (f'Version {n}', f'نسخهٔ {n}'), base+'versions/'
    project = Path('site/projects')/slug
    if 'source' in paper:
        if not re.fullmatch(r'[\w.-]+\.md', paper['source']):
            raise ValueError('Unexpected manuscript')
        for commit, when, pens in changes(root, project/paper['source']):
            credit = ' · ' + ', '.join(pens) if pens else ''
            yield 'change/'+commit, when, ('Change accepted'+credit, 'تغییر پذیرفته شد'+credit), reader
    checks = project/'checks.yml'
    if (root/checks).exists():
        for row in yaml.safe_load((root/checks).read_text())['checks'] or []:
            if row['kind'] in ('possible-error', 'error') and row['state'] in ('open', 'settled'):
                key = row['id']
                yield 'error/'+key, added(root, checks, key), (
                    'Error report made public', 'گزارش خطا منتشر شد'), reader
    # Match the public results hook. Do not copy anchors, citations or review data.
    results = json.loads((folder/'results.json').read_text())
    if results['slug'] != slug:
        raise ValueError('Wrong results feed')
    if results['findings']:
        findings = project/'study/findings.yml'
        visible = {f['statement'] for f in results['findings']}
        for row in yaml.safe_load((root/findings).read_text()):
            if row['statement'] in visible:
                key = row['id']
                yield 'finding/'+key, added(root, findings, key), (
                    'Finding published', 'یافته منتشر شد'), base+'results/'
    statements = {c['statement'] for c in results['claims']}
    for claim in graph['claims']:
        if (claim.get('paper') == slug and claim.get('status') == 'accepted'
                and claim['statement'] in statements):
            key = claim['id']
            yield 'result/'+key, added(root, 'site/map/graph.yml', key), (
                'Result added', 'نتیجه افزوده شد'), base+'results/'


def site_events(root, snapshots):
    for row in snapshots:
        when = datetime.fromtimestamp(row['created'], timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        day = when[:10]
        yield 'release/'+row['name'], when, (
            'Site release · '+day, 'انتشار نسخهٔ سایت · '+day), 'versions/#p-site'
    for key, row in Loader(root).read_decisions().items():
        if (row['scope'] == 'osos' and row['kind'] == 'decision'
                and row['status_text'].startswith('accepted')):
            title = public(re.sub(r'/(en|fa)\b', r'\1', row['title']))
            yield 'decision/'+key, stamp(row['head_date']), (
                'Decision · '+title, 'تصمیم (به انگلیسی) · '+title), '/en/decisions/'


def write(dist, lang, name, titles, target, events, since):
    i = int(lang == 'fa')
    path = f'/{lang}/feeds/{name}.atom'
    url = ORIGIN+path
    feed = ET.Element('feed', xmlns=ATOM, attrib={'xml:lang': lang})
    ET.SubElement(feed, 'id').text = url
    ET.SubElement(feed, 'title').text = public(titles[i])
    ET.SubElement(feed, 'updated').text = max([since]+[e[1] for e in events])
    ET.SubElement(ET.SubElement(feed, 'author'), 'name').text = brand.name(lang)
    ET.SubElement(feed, 'link', rel='self', href=url, type='application/atom+xml')
    ET.SubElement(feed, 'link', rel='alternate', href=ORIGIN+(target if target.startswith('/') else f'/{lang}/'+target))
    seen = set()
    for key, when, labels, dest in sorted(events, key=lambda e: (e[1], e[0]), reverse=True):
        if key in seen:
            raise ValueError('Duplicate Atom entry')
        seen.add(key)
        entry = ET.SubElement(feed, 'entry')
        ET.SubElement(entry, 'id').text = uuid.uuid5(uuid.NAMESPACE_URL, url+'#'+key).urn
        ET.SubElement(entry, 'title').text = public(labels[i])
        ET.SubElement(entry, 'updated').text = when
        if dest == 'versions/#p-site' and not i:
            dest = '/'+dest
        href = dest if dest.startswith('/') else f'/{lang}/'+dest
        ET.SubElement(entry, 'link', rel='alternate', href=ORIGIN+href)
    raw = ET.tostring(feed, encoding='utf-8', xml_declaration=True)
    ET.fromstring(raw)
    file = dist/path[1:]
    file.parent.mkdir(parents=True, exist_ok=True)
    # Snapshot files can be hard-linked.
    tmp = file.with_suffix('.tmp')
    tmp.write_bytes(raw)
    tmp.replace(file)


def build(dist, snapshots, root=ROOT):
    dist = Path(dist)
    graph = yaml.safe_load((root/'site/map/graph.yml').read_text())
    projects = {p['slug']: p for p in graph['projects']}
    site = list(site_events(root, snapshots))
    papers = json.loads((dist/'api/papers.json').read_text())['papers']
    generated = {'site'}
    for slug, paper in papers.items():
        if slug == 'wlf-propaganda' or projects[slug].get('blind'):
            continue
        if slug == 'site' or not re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*', slug) or paper['url'] not in (
                f'/en/papers/{slug}/', f'/en/{slug}-paper/'):
            raise ValueError('Unexpected paper route')
        generated.add(slug)
        titles = public(paper['title']), public(paper['title_fa'])
        path = Path('site/projects')/slug/'paper.yml'
        since = (added(root, path, 'title:') if (root/path).exists()
                 else added(root, 'site/map/papers.yml', slug+':'))
        target = paper['url'][4:]
        site.append(('paper/'+slug, since, ('New paper · '+titles[0], 'مقالهٔ تازه · '+titles[1]), target))
        events = list(paper_events(root, dist/'api/papers'/slug, slug, paper, graph))
        for lang in ('en', 'fa'):
            write(dist, lang, slug, titles, target, events, since)
    for lang in ('en', 'fa'):
        write(dist, lang, 'site', (f'{brand.EN} updates', f'تازه‌های {brand.FA}'), '', site,
              max((e[1] for e in site), default=stamp('1970-01-01')))
        # A partial shell build can reuse a previous staging directory.
        for file in (dist/lang/'feeds').glob('*.atom'):
            if file.stem not in generated:
                file.unlink()
