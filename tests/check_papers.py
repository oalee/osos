"""Check the rendered research routes. Run python3 tests/check_papers.py DIST."""
import json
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
        self.feed(self.source)
        assert self.source.count('<!-- research:start -->') <= 1

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if 'id' in values:
            self.ids.add(values['id'])
        if tag == 'a' and 'href' in values:
            self.links.add(values['href'])


for url in ('/en/questions/', '/en/projects/', '/en/papers/'):
    assert {'/en/papers/', '/en/questions/', '/en/projects/'} <= Page(url).links, url
assert '/en/questions/what-is-osos/' in Page('/en/questions/').links
assert len(questions['civic-technology']['papers']) >= 2
for slug, paper in papers.items():
    url = paper['url']
    assert url in Page('/en/papers/').links
    assert url in Page(paper['project']).links
    view = Page(url)
    assert paper['project'] in view.links and paper['history'] in view.links
    for item in paper['questions']:
        question = questions[item['slug']]['url']
        assert question in Page('/en/questions/').links and question in view.links
        answer = Page(question)
        target = url + (f'#s-{item["section"]}' if 'section' in item else '')
        assert target in answer.links and paper['project'] in answer.links
    if 'source' not in paper:
        continue
    for href in view.links:
        link = urlsplit(urljoin(url,href))
        if link.scheme or link.path.startswith(('/git/', '/explore/', '/add/')):
            continue
        if link.path == url and link.fragment:
            assert link.fragment in view.ids, href
        if link.path.startswith('/en/'):
            assert (dist/link.path.strip('/')).exists(), href
    assert 'Not yet: the story, read' not in Page(paper['project']).source
    assert all(f'ref-{i}' in view.ids for i in range(1,12))
    assert 'revisions' in view.ids
example = runpy.run_path(str(Path(__file__).resolve().parents[1]/'site/projects/open-science-civic-tech/heat_map.py'))
a, midpoint, b = example['example']()
assert (a['degrees_C']+b['degrees_C'])/2 == midpoint['degrees_C'] == 32
assert midpoint['origin'] == 'estimate' and 'sensor' not in midpoint
print('Paper, question, project, section, source and example checks passed.')
