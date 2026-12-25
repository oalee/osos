"""Offline fixtures. Run with python3 -B tests/test_site_search.py."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import site_search


class Search(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for lang in ('en', 'fa'):
            for route in ['about', 'learn/science', 'questions/research/test', 'problems/test',
                          'papers/test', 'wiki-test', 'people/einstein']:
                self.write(f'{lang}/{route}/index.html', f"""
                    <main><h1>{'آلبرت اینشتین' if route == 'people/einstein' else route}</h1>
                    <p>کیهان می‌شود ۱۲۳</p><p>AI draft (GPT-6), not reviewed by a person</p>
                    <script>canary</script><div hidden>canary</div><span data-private>canary</span>
                    <p>I-123 /home/example/file site/notes.md</p></main>""")
        self.write('explore/index.html', '')
        idea = dict(kind='idea', stage='proposed', id='osos/I-111', title='A proposal',
                    sentence='Study design', body='canary')
        self.write('api/graph-views.json', json.dumps(dict(nodes=[
            idea, dict(idea, private=True, title='canary'), dict(idea, stage='draft', title='canary'),
            dict(idea, id='wlf/I-001', title='canary')])))
        self.write('api/people-of-science.json', json.dumps(dict(people=[
            dict(id='einstein', name=dict(en='Albert Einstein', fa='آلبرت اینشتین'),
                 url={l: f'/{l}/people/einstein/' for l in ('en', 'fa')})])))

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def test_public_only(self):
        bad = '<main><h1>canary</h1></main>'
        for route in ['private', 'editor', 'papers/draft', 'papers/wlf', 'wlf-data',
                      'papers/test/versions', 'learn/raw', 'workspace-draft', '_app']:
            self.write(f'en/{route}/index.html', bad)
        for i, meta in enumerate(['name=robots content=noindex', 'name=status content=draft',
                                  'name=visibility content=private']):
            self.write(f'en/learn/test{i}/index.html', '<meta ' + meta + '>' + bad)
        (self.root / 'en/wiki-link').symlink_to(self.root / 'en/private')
        site_search.build(self.root)
        for lang in ('en', 'fa'):
            data = (self.root / lang / 'search.json').read_text()
            for word in ('canary', '/home/', 'I-123', 'site/notes.md'):
                self.assertNotIn(word, data)
            directory = (self.root / lang / 'search/index.html').read_text()
            start = BeautifulSoup(directory, 'html.parser').select_one('#search-start')
            self.assertEqual([link['href'] for link in start.select('a')], [f'/{lang}/papers/test/'])
            rows = json.loads(data)
            self.assertEqual(len(rows), 8)
            self.assertTrue(all(x['label'] for x in rows))
            self.assertIn('GPT-6', rows[0]['label'])

    def test_start_links_and_recency(self):
        for lang in ('en', 'fa'):
            recent = {f'/{lang}/ideas/{day}/': {'updated': f'2026-12-0{day}'} for day in (3, 5, 1, 4)}
            starts = site_search.Suggestions(lang, recent)
            paper = f'/{lang}/papers/test/'
            problem = f'/{lang}/problems/ideas-get-lost/'
            for url in (paper, paper + '#p-first-1', problem, *recent):
                starts.add({'url': url, 'title': 'A & B <test>'})
            doc = BeautifulSoup(starts.html([]), 'html.parser')
            self.assertEqual(len(doc.select('section')), 3)
            self.assertEqual([a['href'] for a in doc.select('a')],
                             [paper, problem] + [f'/{lang}/ideas/{i}/' for i in (5, 4, 3)])
            self.assertEqual(doc.a.get_text(), 'A & B <test>')

    def test_reader(self):
        self.write('en/wiki-test/index.html', '<meta name=robots content="noindex, nofollow">'
                   '<main data-pagefind-body><h1>Physics</h1><article id=reading>Motion</article></main>')
        row = next(r for r in site_search.records(self.root, 'en') if r['title'] == 'Physics')
        self.assertEqual(row['text'], 'Motion')

    def test_size(self):
        self.assertLessEqual(site_search.BUDGET, 1024 * 1024)
        with self.assertRaisesRegex(ValueError, 'budget'):
            site_search.build(self.root, budget=100)

    def test_actual_matcher(self):
        js = (ROOT / 'shell/topbar.js').read_text()
        start = js.index('  function normalize(')
        engine = js[start:js.index('  var fa = ROOT', start)]
        rows = list(site_search.records(self.root, 'fa'))
        script = self.root / 'match.js'
        script.write_text(engine + 'const index = ' + json.dumps(rows) + """.map(prepare);
        for (const q of ['انیشتین','اینشتین','اينشتاين','Albert Einstein','كيهان','می شود',
                         'ميشود','می‌شود','١٢٣','۱۲۳','123','Study design']) {
          if (!matches(index, q).length) throw Error(q);
        }
        if (matches(index, 'آلبرت اینشتین')[0].row.url !== '/fa/people/einstein/') throw Error('rank');
        if (matches(index, 'canary').length) throw Error('private');
        """)
        subprocess.run([shutil.which('node') or 'gjs', script], check=True)


if __name__ == '__main__':
    unittest.main()
