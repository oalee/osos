"""Optional English reader projection. Only consume public build outputs."""
from html import escape
import json
import os
from pathlib import Path
import re
import sys
from typing import NamedTuple

from bs4 import BeautifulSoup
import papers
from say.request_guard import PRIVATE_DETAIL, public_record
from say.status_page import public_text

WORDS = papers.CONTRIBUTE['en']['logic_map']
STAGES = ('problem', 'contributions', 'method', 'evidence', 'claims', 'open')
# Select existing passages by anchor and opening words. A changed passage
# drops out instead of silently assigning its role to the next paragraph.
PASSAGES = {
    'open-science-civic-tech': [
        ('problem', 'p-1-1', 'A reader who doubts'),
        ('contributions', 'p-1-3', 'A view.'),
        ('contributions', 'p-1-4', 'An implementation.'),
        ('method', 'p-2-1', 'This is a conceptual paper'),
        ('claims', 'p-3-17', 'Doubts are lost at the decision.'),
        ('claims', 'p-3-18', 'Negative results are lost before publication.'),
        ('evidence', 's-6', '6. A design case'),
        ('evidence', 's-appendix-a', 'Appendix A. Sources'),
        ('open', 's-7', '7. Limits'),
    ],
}
HEADINGS = {'contributions': ['Architecture', 'Contributions'],
            'problem': ['Problem', 'Problem statement'],
            'method': ['Method', 'Methods', 'MVP and test plan'],
            'evidence': ['Results', 'Sources', 'References'],
            'open': ['Open questions']}


class Node(NamedTuple):
    url: str
    title: str
    gap: bool
    source: str


def public_paper(paper):
    # The paper catalogue also uses draft for the visible provenance sentence.
    label = paper.get('draft')
    if isinstance(label, str) and label.rstrip('.') == paper.get('status', '').rstrip('.'):
        paper = dict(paper, draft=False)
    return public_record(paper)


def extract(slug, paper, questions, html, results, items):
    groups = {key: [] for key in (*STAGES, 'related')}

    if not public_paper(paper):
        return groups

    def add(group, url, title, *, gap=False, source=''):
        if not public_text(title) or PRIVATE_DETAIL.search(url) or PRIVATE_DETAIL.search(title):
            return
        if re.fullmatch(r'(?:/en/(?:[a-z0-9-]+/)+)?(?:#[a-zA-Z0-9_-]+)?', url) and url:
            groups[group].append(Node(url, title, gap, source))

    # Never inspect the protected manuscript, project records or study data.
    protected = slug == 'wlf-propaganda'
    for ref in paper.get('questions', []):
        if not public_record(ref):
            continue
        q = questions.get(ref['slug'])
        if not q or not public_record(q):
            continue
        if protected and (ref['slug'] != 'propaganda-and-conversation'
                          or q['title'] != 'What patterns of propaganda appeared during Woman Life Freedom?'):
            continue
        add('open' if ref.get('open') else 'problem', q['url'], q['title'])
    for artifact in paper.get('artifacts', []):
        if not public_record(artifact):
            continue
        kind = artifact['kind']
        if kind in ('method', 'data') and 'en' in artifact['languages']:
            if not protected or artifact['id'] == 'wlf-' + kind:
                add('method' if kind == 'method' else 'evidence',
                    '/en/' + artifact['id'] + '/', WORDS[kind])
    if protected:
        return groups

    soup = BeautifulSoup(html, 'html.parser')
    reader = soup.find(id='reading')
    if reader:
        for group, anchor, prefix in PASSAGES.get(slug, []):
            node = reader.find(id=anchor)
            if node:
                text = ' '.join(node.stripped_strings)
                if text.startswith(prefix):
                    if group == 'claims':
                        citation = node.find('a', href=re.compile(r'^#ref-[0-9]+$'))
                        ref = reader.find(id=citation['href'][1:]) if citation else None
                        source = ''
                        if ref:
                            author = re.search(r'^\[\d+\] (.+?) \(\d{4}\)', ref.get_text())
                            if author and public_text(author[1]):
                                add('evidence', citation['href'], author[1])
                            source = citation['href']
                        add(group, '#' + anchor, prefix, gap=not source, source=source)
                        continue
                    # Keep the lead sentence, including a bold introductory label.
                    end = text.find('. ', len(prefix))
                    lead = text if end < 0 else text[:end+1]
                    if len(lead) > 160:
                        lead = lead[:157].rsplit(' ', 1)[0] + '…'
                    add(group, '#' + anchor, lead)
        groups['problem'].sort(key=lambda row: not row.url.startswith('#'))
        for node in reader.select('h2, h3'):
            target = node if node.has_attr('id') else node.find_parent('section', id=True)
            title = re.sub(r'^\d+\.\s*', '', node.get_text(' ', strip=True)).rstrip(' ¶')
            for group, names in HEADINGS.items():
                if target and title in names and not groups[group]:
                    add(group, '#' + target['id'], title)

    base = f'/en/papers/{slug}/results/#'
    for group in ('findings', 'claims', 'doubts'):
        for number, row in enumerate(results.get(group, []), 1):
            if not public_record(results) or not public_record(row):
                continue
            url = base + group + '-' + str(number)
            if group == 'findings':
                add('evidence', url, row['statement'])
                continue
            source = row.get('finding') or row.get('source') or (
                WORDS['source'] if row.get('source_url') else '')
            if source:
                add('evidence', url, source)
            add('claims', url, row['statement'], gap=not source,
                source=url if source else '')
    groups['claims'].sort(key=lambda row: not row.gap)
    # Project associations alone never establish support for a paper's claims.
    for item in items:
        if (public_record(item) and item['kind'] in ('problem', 'idea') and slug in item['project']
                and 'wlf-propaganda' not in item['project']):
            add('related', item['url'], item['title'])
    return groups


def render(groups):
    def entry(row):
        url, title, gap, source = row
        body = papers.link(url, title)
        def action(target, label):
            name = escape(label + ' — ' + title)
            return f'<a href="{escape(target)}" aria-label="{name}">{escape(label)}</a>'

        if gap:
            body += ' · <strong>' + escape(WORDS['gap']) + '</strong> · ' + action(
                papers.CONTRIBUTE['links']['en_page'], WORDS['help'])
        elif source:
            body += ' · ' + action(source, WORDS['source'])
        return '<li>' + body + '</li>'

    def listing(rows):
        if not rows:
            return '<em>' + escape(WORDS['missing']) + '</em>'
        return '<ul>' + ''.join(map(entry, rows)) + '</ul>'

    out = ['<section id="logic-map" lang="en" dir="ltr" aria-labelledby="logic-title" data-pagefind-ignore>',
           '<h2 id="logic-title">' + escape(WORDS['title']) + '</h2>',
           '<p>' + escape(WORDS['guide']) + '</p><ol>']
    for group, title in zip(STAGES, WORDS['stages']):
        rows = groups[group]
        out.append('<li><h3>' + escape(title) + '</h3>' + listing(rows[:2]))
        if len(rows) > 2:
            more = escape(WORDS['more']) + f' ({len(rows)-2})'
            out.append(f'<details><summary aria-label="{more} — {escape(title)}">{more}</summary>'
                       + listing(rows[2:]) + '</details>')
        out.append('</li>')
    out.append('</ol>')
    if groups['related']:
        out.append('<details><summary>' + escape(WORDS['related']) + '</summary>'
                   + listing(groups['related']) + '</details>')
    return ''.join(out) + '</section>'


def build(dist):
    if os.environ.get('OSOS_LOGIC_MAP') != '1':
        return
    api = dist / 'api'
    catalog = json.loads((api / 'papers.json').read_text())
    items = json.loads((api / 'items.json').read_text())
    css = 'logic-map.css'
    (dist / 'en/_app' / css).write_text((papers.ROOT / 'shell' / css).read_text())
    for slug, paper in catalog['papers'].items():
        if not public_paper(paper):
            continue
        page = papers.path(dist, paper['url'])
        html = page.read_text()
        if 'id="logic-map"' in html:
            continue
        results = {} if slug == 'wlf-propaganda' else json.loads(
            (api / 'papers' / slug / 'results.json').read_text())
        groups = extract(slug, paper, catalog['questions'], html, results, items)
        marker = '<div id="paper-summary">'
        if html.count(marker) != 1:
            raise ValueError('Missing or ambiguous paper summary')
        html = html.replace('</head>', f'<link rel="stylesheet" href="/en/_app/{css}"></head>', 1)
        if '<!--paper-context-->' in html:
            page.write_text(html.replace('<!--paper-context-->', render(groups), 1))
            continue
        summary_end = html.index('</div>', html.index(marker))
        jump = papers.link('#logic-map', WORDS['title'])
        html = html[:summary_end] + jump + html[summary_end:]
        end = html.index('</section>', html.index(marker)) + len('</section>')
        page.write_text(html[:end] + render(groups) + html[end:])


if __name__ == '__main__':
    build(Path(sys.argv[1]))
