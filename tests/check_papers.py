"""Check the rendered research routes. Run python3 tests/check_papers.py DIST."""
import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path
import runpy
import sys
from urllib.parse import urljoin, urlsplit

dist = Path(sys.argv[1])
api = json.loads((dist/'api/papers.json').read_text())
papers = api['papers']
questions = api['questions']


class Page(HTMLParser):
    def __init__(self, url):
        super().__init__()
        self.links, self.ids = set(), set()
        self.source = (dist/url.strip('/')/'index.html').read_text()
        for tabs in re.findall(r'<nav class="rp-tabs" aria-label="(?:Research|پژوهش)">(.*?)</nav>', self.source, re.S):
            assert '/papers/' not in tabs, url
        self.feed(self.source)
        assert self.source.count('<!-- research:start -->') <= 1

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if 'id' in values:
            self.ids.add(values['id'])
        if tag == 'a' and 'href' in values:
            self.links.add(values['href'])


for url in ('/en/projects/', '/en/papers/'):
    assert {'/en/questions/', '/en/projects/'} <= Page(url).links, url
question_links = Page('/en/questions/').links
if '/en/questions/browse/tab/closed/' in question_links:
    assert {'/en/problems/','/en/ideas/'} <= question_links
    question_links |= Page('/en/questions/browse/tab/closed/').links
assert '/en/questions/what-is-osos/' in question_links
assert len(questions['civic-technology']['papers']) >= 2
for slug, paper in papers.items():
    url = paper['url']
    assert url in Page('/en/papers/').links
    assert url in Page(paper['project']).links
    view = Page(url)
    assert paper['project'] in view.links
    fa_url = url.replace('/en/', '/fa/')
    fa = Page(fa_url)
    assert fa_url in Page('/fa/papers/').links and fa_url in view.links and url in fa.links
    assert 'dir="rtl"' in fa.source and paper['summary_fa'] in fa.source
    for route, edition in ((url, view), (fa_url, fa)):
        nav = re.findall(r'<nav class="pw-tabs" data-repo="[^"]+"[^>]*>(.*?)</nav>', edition.source)
        assert len(nav) == 1
        assert re.findall(r'data-tab="([^"]+)"', nav[0]) == [
            'read', 'issues', 'proposals', 'history', 'source', 'people']
        assert 'aria-current="page"' in nav[0] and nav[0].count('<bdi>') == 3
        assert 'research-questions' in edition.ids
        assert '/en/_app/papers.js' in edition.source
        block = edition.source.split('class="rp-hub"', 1)[1].split('</section>', 1)[0]
        assert 'id="paper-versions"' in block
        assert 'data-tab="questions"' in block
        result = f'/{"fa" if edition is fa else "en"}/papers/{slug}/results/'
        assert (result in edition.links) == (slug != 'wlf-propaganda')
        assert 'Git ' not in block
        if edition is fa:
            assert url+'#reading' in fa.links and 'متن مقاله (به انگلیسی)' in block
            assert 'پی‌دی‌اف (به انگلیسی)' in block
        else:
            if slug == 'open-science-civic-tech':
                assert 'PDF: coming later' not in block
                assert 'No fixed version to cite yet' in block or re.search(r'data-pdf="PDF".*?</a>', block)
            else:
                assert 'PDF: coming later' in block
        assert 'PDF' in block or 'پی‌دی‌اف' in block
        assert all(f'value="{level}"' in block and re.search(
            f'data-levels="[^"]*{level}', block) for level in ('new','background','expert'))
        for href in re.findall('href="([^"]+)"', block):
            target = urlsplit(urljoin(route, href))
            if target.path.startswith(('/git/', '/account/', '/edit/')):
                if slug == 'wlf-propaganda':
                    assert not re.search('wlf-data|/dataset|/raw-data', href)
                continue
            assert (dist/target.path.strip('/')).exists(), href
            if target.fragment:
                assert target.fragment in Page(target.path).ids, href
    if slug == 'wlf-propaganda':
        assert not {'date','pdf','dataset','data'} & paper.keys()
        assert paper['source'] == 'wlf-paper.md' and paper['history'] in view.links
        assert 'paper-bar' in view.ids and 'paper-bar' in fa.ids
        for route in (url, fa_url):
            for name in ('issues', 'proposals', 'history', 'source', 'people', 'issues/new'):
                assert 'data-repo="wlf-propaganda"' in Page(route + name + '/').source
        assert paper['status'] == 'Paper under revision'
        for page in (view, fa, Page(paper['project'])):
            injected = page.source.split('<!-- research:start -->')[1].split('<!-- research:end -->')[0]
            assert not re.search(r'/dataset|wlf-data-requests|\.pdf|thesis|20[0-9]{2}', injected, re.I)
        assert {'/en/video/wlf-propaganda/', '/en/case/wlf-propaganda/', '/en/wlf-data/'} <= view.links
        assert '/fa/case/wlf-propaganda/' in fa.links
        assert '/en/video/wlf-propaganda/' in fa.links and 'ویدیو: در دست تهیه' in fa.source
    else:
        assert paper['history'] in view.links
    if slug == 'osos':
        assert '/fa/video/osos-pilot-layman/' in fa.links
        assert '/en/video/osos-0-idea/' in view.links
    if slug == 'open-science-civic-tech':
        assert html.unescape(view.source).count(paper['status']) == 1
        assert html.unescape(fa.source).count(paper['draft_fa']) == 1
        assert url+'#reading' in fa.links and 'متن مقاله (به انگلیسی)' in fa.source
        assert 'p-1-1' in view.ids and '/en/wiki-open-science/' in view.links
    for item in paper['questions']:
        question = questions[item['slug']]['url']
        assert question in question_links and question in view.links
        answer = Page(question)
        target = url + (f'#s-{item["section"]}' if 'section' in item else '')
        assert target in answer.links and paper['project'] in answer.links
    if 'source' not in paper or slug == 'wlf-propaganda':
        continue
    for href in view.links:
        link = urlsplit(urljoin(url,href))
        if link.scheme or link.path.startswith(('/git/', '/explore/', '/add/', '/account/', '/edit/')):
            continue
        if link.path == url and link.fragment:
            assert link.fragment in view.ids, href
        if link.path.startswith('/en/'):
            assert (dist/link.path.strip('/')).exists(), href
    assert 'Not yet: the story, read' not in Page(paper['project']).source
    assert all(f'ref-{i}' in view.ids for i in range(1,12))
    assert 'revisions' in view.ids
OWN = 'Draft, written with AI from the author'
for slug, paper in papers.items():
    en, fa = Page(paper['url']), Page(paper['url'].replace('/en/', '/fa/'))
    for route, label in (('/en/papers/', paper.get('draft')), ('/fa/papers/', paper.get('draft_fa'))):
        if label:
            assert label.rstrip('.') in html.unescape(Page(route).source), (route, slug)
    if paper.get('draft'):
        for item in paper['questions']:
            q = Page(questions[item['slug']]['url']).source
            if len(questions[item['slug']]['papers']) == 1:
                q = html.unescape(q); assert paper['draft'] in q and 'AI draft, not reviewed by a person' not in q, item['slug']
# English cards show available links only. The existing translation keeps its pending items.
assert 'coming later' not in Page('/en/papers/').source
fa_src = Page('/fa/papers/').source
assert 'class="rp-later"' in fa_src and 'در دست تهیه' in fa_src
assert re.search(r'<span>پی‌دی‌اف \(به انگلیسی\)</span>', fa_src) and 'پی‌دی‌اف (به انگلیسی): ' not in fa_src
example = runpy.run_path(str(Path(__file__).resolve().parents[1]/'site/projects/open-science-civic-tech/heat_map.py'))
a, midpoint, b = example['example']()
assert (a['degrees_C']+b['degrees_C'])/2 == midpoint['degrees_C'] == 32
assert midpoint['origin'] == 'estimate' and 'sensor' not in midpoint
print('Paper, question, project, section, source and example checks passed.')
