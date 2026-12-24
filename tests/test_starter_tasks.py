"""Offline build fixtures. Run python3 -B tests/test_starter_tasks.py."""
import io
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import zipfile

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT)]
import tasks
import starter_tasks
import papers


def fixture(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        for path, body in files.items():
            archive.writestr(path, body if isinstance(body, str) else json.dumps(body))
    return zipfile.Path(stream)


def item(kind, title, url):
    return dict(kind=kind, title=title, url=url, project=[], counts=dict(answers=0),
                status='open', state='open')


class FirstTasks(unittest.TestCase):
    def setUp(self):
        self.question = item('question', 'How can we compare results?', '/en/questions/results/')
        self.problem = item('problem', 'Research behind paywalls', '/en/problems/paywalls/')
        self.files = {
            'api/items.json': [self.question, self.problem],
            'api/papers.json': {'papers': {'study': {'title': 'A study', 'url': '/en/papers/study/'}}},
            'api/qa.json': {'questions': [dict(title='Who checks?', slug='check', asks_about=[],
                                               claims=[dict(sources=[])])]},
            'en/questions/check/index.html': '<h3 id="p-claim-1">Claim</h3>',
            'en/questions/results/index.html': '<main>Question</main>',
            'en/problems/paywalls/index.html': '<main>Problem</main>',
            'en/papers/study/index.html': '''<article id="reading"><figure id="chart"><img alt=""></figure>
              <p id="here"><a class="xref" href="#gone">See above</a></p>
              <p class="rp-ref" id="ref-1">An article. DOI to fill</p></article>''',
            'site/map/history.yml': {'moments': [dict(id='early', short=dict(en='Early writing'), src=['one'])]},
            'en/science-through-time/index.html': '<li id="m-early"></li>',
        }

    def generated(self, enabled='1'):
        dist = fixture(self.files)
        words = tasks.status_page.words()['en']['first_tasks']
        with patch.dict(os.environ, OSOS_TIME_VIEW=enabled):
            rows = list(starter_tasks.generate(dist, dist, words))
        for _, _, url in rows:
            path, _, anchor = url.partition('#')
            target = starter_tasks.page(dist, path)
            self.assertIsNotNone(target, path)
            if anchor:
                self.assertIsNotNone(target.find(id=anchor), anchor)
        return rows

    def test_copy_only_and_cap(self):
        from tools import paper_workspace
        from urllib.parse import parse_qs, urlsplit
        slug = 'open-science-civic-tech'
        url = tasks.notes.PAPER
        self.files['editor/config.json'] = json.loads((ROOT / 'editor/config.json').read_text())
        self.files['api/papers.json']['papers'][slug] = dict(title='Open science', url=url)
        paragraphs = ''.join(f'<p id="p-test-{n}"><a href="#gone">Missing</a></p>' for n in range(1, 10))
        path = url.strip('/') + '/index.html'
        html = f'<div id="paper-bar" data-paper="{slug}"></div><article id="reading">{paragraphs}</article>'
        self.files[path] = html

        def build():
            dist = fixture(self.files)
            return BeautifulSoup(tasks.starter_cards(dist, dist), 'html.parser')

        self.assertFalse(build().select('li'))
        self.files[path] = paper_workspace.copy_links(html, slug, 'en')
        doc = build()
        self.assertEqual(len(doc.select('li')), 4)
        self.assertNotRegex(doc.text, 'DOI|jot down|Keep your notes|Withheld')
        for li in doc.select('li'):
            read, copy = li.select('a')
            anchor = copy['data-copy']
            self.assertEqual(read['href'], url + '#' + anchor)
            self.assertEqual(parse_qs(urlsplit(copy['href']).query)['next'],
                             [f'/edit/?do=copy&paper={slug}&lang=en#{anchor}'])
        self.files['editor/config.json']['features']['open_copies'] = False
        self.assertFalse(build().select('li'))

    def test_release_shortlist_reaches_the_tasks_page(self):
        import test_first_contributions as first
        dist = first.build()
        cards = tasks.starter_cards(dist, ROOT)
        tasks.render(dist, '', [], starters=cards)
        doc = dist.html('/en/contribute/tasks/')
        self.assertEqual(len(doc.select('li')), 4)
        self.assertFalse(doc.select('a[href*="/tasks/send/"], a[href*="/contribute/code/"]'))
        for li in doc.select('li'):
            read, copy = li.select('a')
            anchor = copy['data-copy']
            self.assertEqual(read['href'], tasks.notes.PAPER + '#' + anchor)
            self.assertEqual(copy['href'], dist.html(tasks.notes.PAPER).select_one(
                f'#reading [data-copy="{anchor}"]')['href'])
        guide = dist.html(first.GUIDE)
        self.assertEqual(guide.select_one('#growth > summary').text, 'More ways to contribute')
        self.assertFalse(guide.select('#growth[open], #growth .starters, #growth .paper-copy'))
        self.assertEqual(len(guide.select('#growth [data-tile]')), 6)
        self.assertEqual(guide.select_one('header .starters')['href'], '/en/contribute/tasks/')

    def test_links_and_resolution(self):
        doc = self.generated()
        self.assertEqual(len(doc), 7)
        self.assertEqual({row[0] for row in doc}, {'question', 'problem', 'claim', 'moment', 'figure', 'citation', 'link'})
        self.question['counts']['answers'] = 1
        self.problem['project'] = ['study']
        self.files['api/qa.json']['questions'][0]['claims'][0]['sources'].append('book')
        self.files['site/map/history.yml']['moments'][0]['src'].append('two')
        key = 'en/papers/study/index.html'
        self.files[key] = (self.files[key].replace('alt=""', 'alt="Growth"').replace('#gone', '#chart')
                           .replace('DOI to fill', '10.1234/abc'))
        self.assertFalse(self.generated())

    def test_late_hook(self):
        hooks = sorted(p.name for p in (ROOT / 'tools/build_hooks').glob('*.sh'))
        late = next(h for h in hooks if h.endswith('-starter-tasks.sh'))
        for suffix in ('-items.sh', '-time-view.sh', '-papers.sh'):
            self.assertLess(next(h for h in hooks if h.endswith(suffix)), late)
        dist = fixture(self.files)
        output = {}
        with patch.object(tasks, 'write_page', side_effect=lambda d, lang, skill, title, body:
                          output.update({lang: body})):
            tasks.render(dist, '', [], starters=tasks.starter_cards(dist, dist))
        self.assertIn('No starter edits', output['en'])
        self.assertNotIn('first-tasks', output['fa'])
        self.question['status'] = 'answered'
        self.files['en/contribute/tasks/index.html'] = output['en']
        updated = fixture(self.files)
        with patch.object(zipfile.Path, 'write_text', create=True) as write:
            tasks.refresh(updated, updated)
        self.assertNotIn(self.question['title'], write.call_args.args[0])
        self.assertNotIn(self.problem['title'], write.call_args.args[0])

    def test_public_only(self):
        self.files['api/items.json'] += [
            dict(self.question, project=['wlf-propaganda'], title='Withheld'),
            dict(self.question, title='P-003'), dict(self.question, title='/home/name'),
            dict(self.question, url='/en/questions/missing/', title='Missing')]
        self.files['en/print/index.html'] = '''<img id="place-2-image-1" src="/private" alt="">
            <img id="place-2-image-2" alt=""><figcaption>@someone</figcaption><span id="place-3-link-2">Withheld</span>
            <li><span id="place-A-reference-3"></span>Withheld</li>'''
        doc = self.generated('0')
        self.assertEqual(sum(url.startswith("/en/print/#place-") for _, _, url in doc), 4)
        self.assertNotRegex(str(doc), 'Withheld|Missing|P-003|/home|@|private|Early writing|editor')
        self.assertNotIn('Woman Life Freedom', tasks.starter_cards(fixture(self.files), ROOT))

    def test_real_manuscript_and_claim(self):
        slug = 'open-science-civic-tech'
        text = (ROOT / 'site/projects' / slug / (slug + '-paper.md')).read_text()
        html = '<article id="reading">' + papers.manuscript(text) + '</article>'
        self.files['api/papers.json']['papers'][slug] = dict(title='Open science', url='/en/papers/open/')
        path = 'en/papers/open/index.html'
        self.files[path] = html
        url = '/en/papers/open/#p-3-17'
        self.assertNotIn(url, str(self.generated()))
        self.files[path] = html.replace('href="#ref-12"', 'href="https://example.org"')
        self.assertIn(url, str(self.generated()))


if __name__ == '__main__':
    unittest.main()
