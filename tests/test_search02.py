"""Offline release and browser fixtures. NODE=/path/to/node python3 -B tests/test_search02.py"""
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import papers
import search_shards as shards
import site_search as site
import time_view
import test_uxfix03 as reader


class Tree(reader.Fixture):
    def glob(self, pattern):
        return [p for p in self.files if p.parent == self and p.match(pattern)]

    def unlink(self):
        del self.files[self]


def fixture():
    Tree.files.clear()
    d = Tree('/public')

    def page(route, body):
        (d/route/'index.html').write_text(body)

    for name in ['ideas/fruit','problems/fruit','questions/fruit','people/fruit','learn/fruit','wiki-fruit']:
        page('en/'+name, '<main><h1>Apple '+name.split('/')[0]+'</h1><p>Orchard</p></main>')
    page('en/wiki-late', '<main><h1>Apple</h1><article id="reading">'+'word '*14000+
         'Orchard pippin &lt;img onerror=alert()&gt;</article></main>')
    page('en/science-through-time', '<meta name=robots content=noindex><main class=tv-page><h1>Time</h1>'
         '<section class=tv-list><li class=tv-m id=m-tree><h4>Apple tree</h4>Orchard</li></section></main>')
    page('en/records/osos/D-001', '<main><h1><span class=rid>D-001</span>Apple</h1>'
         '<p class=recmeta><span class=rbadge>Accepted</span></p>Orchard I-123 /home/example/file</main>')
    page('en/papers/fruit', '<main><h1>Research</h1><div id=reading><p id=p-method-1>Orchard apple</p>'
         '<p id=p-method-2>Oaks</p><p id=p-note-3 hidden>canary</p></div>'
         '<footer class=prov>AI draft (GPT-6)</footer></main>')
    page('en/osos-paper',papers.reading_anchors('<main><h1>Design</h1><article id="reading">'
         '<p data-history-key="paragraph-1">Pomegranates</p></article></main>'))
    page('fa/about','<main><h1>About</h1></main>')
    for route in ['papers/fruit/versions','papers/wlf','account','people/withdrawn',
                  'science-through-time/design/story','editor','ideas/secret','ideas/held']:
        page('en/'+route,'<main><h1>canary</h1></main>')
    page('en/people/unlisted','<meta name=robots content=noindex><main><h1>canary</h1></main>')
    page('en/records/osos/D-002','<main><h1>canary</h1><p class=recmeta><b class=rbadge>Draft</b></p></main>')
    (d/'api/items.json').write_text(json.dumps([
        dict(kind='idea',url='/en/ideas/'+name+'/',languages=['en'],title='canary',summary='',
             status=status) for name,status in [('secret','private'),('held','withdrawn')]]))
    (d/'en/search/data/r9999.js').write_text('canary')
    site.build(d)
    return d


def run_js(data, test):
    node = os.environ.get('NODE') or shutil.which('node')
    if not node:
        raise unittest.SkipTest('Set NODE for the offline JavaScript fixture')
    subprocess.run([node, ROOT/'tests/search02.mjs', test], input=json.dumps(data).encode(), check=True)


class Search(unittest.TestCase):
    def test_release(self):
        d = fixture()
        files = {p.name:s for p,s in d.files.items() if p.parent == d/'en/search/data'}
        self.assertIn('index.js',files)
        for text in files.values():
            self.assertLessEqual(len(text.encode()), 64*1024)
            self.assertNotRegex(text, 'canary|I-123|/home/')
        rows = [r for f,data in files.items() if f.startswith('r')
                for r in json.loads(data.removeprefix(shards.PREFIX.decode()))]
        self.assertTrue(set(['wiki','learn','ideas','problems','questions','people','papers',
                             'timeline','decisions']) <= {r['kind'] for r in rows})
        for row in rows:
            url, _, anchor = row['url'].partition('#')
            if anchor:
                self.assertIsNotNone(d.html(url).find(id=anchor))
        self.assertTrue(any(r['url'].endswith('#p-reading-1') for r in rows))
        self.assertIn('GPT-6',next(r['label'] for r in rows if r['url'].endswith('#p-method-1')))
        self.assertIn('search-page.js',(d/'en/search/index.html').read_text())
        self.assertNotIn('search-page.js',(d/'fa/search/index.html').read_text())
        run_js(files,'ui')

    def test_release_templates(self):
        sample = reader.Reader()
        sample.setUp()
        sample.build_papers()
        d = sample.dist
        (d/'en/science-through-time/index.html').write_text(time_view.page(time_view.load(),'en'))
        rows = list(site.records(d,'en'))
        first = next(r for r in rows if r['url'].endswith('#p-intro-1'))
        self.assertTrue(first['title'].endswith('Paragraph 1'))
        counts = Counter(site.kind_of(r) for r in rows)
        self.assertGreaterEqual(counts['timeline'],150)
        self.assertGreater(counts['papers'],100)
        self.assertEqual(len(set(r['url'] for r in rows)),len(rows))
        self.assertTrue(all('draft' in r['label'] for r in rows if r.get('kind')=='timeline'))

    def test_shard_budget(self):
        # Force deep dictionaries, prefix ranges straddling leaves and a
        # posting spanning multiple files, without needing a large fixture.
        files = {}
        def emit(name, data):
            self.assertLessEqual(len(data),1024)
            files[name] = data.decode()
        rows = (dict(kind='ideas', title=f'Orchard {i}', text='shared', url=f'/en/ideas/{i}/')
                for i in range(5000))
        shards.build(rows,{},emit,1024)
        self.assertGreater(json.loads(files['index.js'].removeprefix(shards.PREFIX.decode()))['depth'],1)
        run_js(files,'paging')

    @unittest.skipUnless(os.environ.get('SEARCH_MILLION'), 'Set SEARCH_MILLION=1 to run the scale fixture')
    def test_million(self):
        files = {}
        count = size = biggest = 0

        def emit(name,data):
            nonlocal count,size,biggest
            count += 1
            size += len(data)
            biggest = max(biggest,len(data))
            # Retain only the first and last display blocks and dictionary.
            if not name.startswith('r') or name in ('r0.js','r15624.js'):
                files[name] = data.decode()

        rows = (dict(kind='ideas',title='Orchard '+str(i%10000),text='shared' if i else 'shared rare',
                     url=f'/en/ideas/{i}/') for i in range(1_000_000))
        self.assertEqual(shards.build(rows,{},emit),1_000_000)
        self.assertLessEqual(biggest,64*1024)
        print(f'{count} shards, {size} total bytes, {biggest} max')
        run_js(files,'million')


if __name__ == '__main__':
    unittest.main()
