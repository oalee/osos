"""Run offline with python3 -B tests/test_items_index.py."""
import os
import shutil
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from items_fixture import generate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import fa_check
import items_index as items


def paper_fixture(dist):
    questions = {}
    records = items.read('site/map/papers.yml')
    for file in sorted((ROOT/'site/projects').glob('*/paper.yml')):
        records[file.parent.name] = items.read(file)
    for project, paper in records.items():
        for answer in paper['questions']:
            slug = answer['slug']
            url = f'/en/questions/research/{slug}/'
            q = questions.setdefault(slug,dict(papers=[],url=url))
            q['papers'].append((project,answer))
            if 'title' in answer:
                q['title'] = answer['title']
            items.write(dist,url,'<main><h1>Research</h1><p>Paper answer</p></main>')
    items.write(dist,'/api/papers.json',json.dumps(dict(questions=questions)))


class Items(unittest.TestCase):
    def test_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            subprocess.run([sys.executable,'-B',ROOT/'tools/ideas.py',dist],check=True)
            paper_fixture(dist)
            qa = '/en/questions/what-is-osos/'
            items.write(dist,qa,'<main id="main"><h1>Existing Q&amp;A</h1></main>')
            items.build(dist)
            rows = json.loads((dist/'api/items.json').read_text())
            self.assertEqual(len(rows), len({r['url'] for r in rows}))
            self.assertGreater(len(rows),160)
            by_url = {r['url']:r for r in rows}
            self.assertEqual(by_url[qa]['counts']['answers'],1)
            self.assertGreaterEqual(by_url['/en/questions/research/civic-technology/']['counts']['answers'],2)
            problem = by_url['/en/problems/propaganda/']
            self.assertEqual(problem['counts']['positions'],6)
            self.assertGreater(problem['counts']['facts'],0)
            self.assertIn('fa',problem['languages'])
            self.assertNotRegex(json.dumps(rows),r'\b[A-Z]-\d{3}|/home/|/tmp/|@')
            self.assertGreater(len({r['created'] for r in rows if r['kind']=='idea'}),1)
            for r in rows:
                self.assertTrue(r['created'] <= r['updated'])
                self.assertNotIn('\n',r['summary'])
                self.assertTrue(r['title_fa'] and r['summary_fa'])
            for kind in ('decision','proposal','question','problem','idea'):
                part = json.loads((dist/f'api/items/{kind}.json').read_text())
                self.assertEqual(part,[r for r in rows if r['kind']==kind])
            for file in (dist/'fa').rglob('index.html'):
                self.assertFalse(fa_check.check(file.read_text())['counts'],file)
            for lang in ('en','fa'):
                page = (dist/lang/'questions/index.html').read_text()
                self.assertIn('questions/what-is-osos/',page)
                self.assertIn('/en/questions/research/civic-technology/',page)
                self.assertNotIn('Draft, written with AI',page)
                self.assertIn('name="reviewed"',page)
            curated = dist/'reader.yml'
            curated.write_text('''faq:
  - en: ["How does this work?", "Read the article.", "Article"]
    fa: ["چگونه کار می‌کند؟", "مقاله را بخوانید.", "مقاله"]
papers:
  osos:
    civic-technology:
      en: ["Can I inspect a study?", "Yes, read the study."]
      fa: ["می‌توانم پژوهش را بررسی کنم؟", "بله، پژوهش را بخوانید."]
''')
            with patch.object(items,'READER_QUESTIONS',curated):
                items.build(dist)
            reader = (dist/'fa/questions/entry/can-i-inspect-a-study/index.html').read_text()
            self.assertIn('پژوهش را بخوانید',reader)
            self.assertIn('/fa/papers/osos/questions/',reader)
            self.assertIn('/en/questions/research/civic-technology/',reader)
            detail = (dist/qa.strip('/')/'index.html').read_text()
            self.assertIn('Existing Q&amp;A',detail)
            self.assertEqual(detail.count('item-back'),1)
            self.assertIn('/en/feeds/site.atom',detail)
            self.assertIn('Who worked on this',detail)
            self.assertIn('Paper answer',(dist/'en/questions/research/civic-technology/index.html').read_text())
            sample = next(r for r in rows if r['kind']=='idea' and r['counts']['linked'])
            self.assertIn('<h3>',(dist/sample['url'].strip('/')/'index.html').read_text())

    def test_scale(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            start = time.monotonic()
            items.build(dist,list(generate()))
            elapsed = time.monotonic()-start
            page = (dist/'en/ideas/index.html').read_bytes()
            print(f'5000 items, both languages and static facets: {elapsed:.2f}s, first page {len(page)} bytes, gzip {len(gzip.compress(page))}')
            self.assertLess(elapsed,15)
            self.assertLess(len(page),100000)
            self.assertLess(len(gzip.compress(page)),15000)
            self.assertEqual(page.count(b'class="item-row"'),50)
            self.assertIn(b'/en/ideas/page/2/',page)
            self.assertTrue((dist/'fa/ideas/page/100/index.html').exists())
            self.assertFalse((dist/'en/ideas/page/101').exists())
            self.assertIn(b'Open (2500)',page)
            facet = (dist/'en/ideas/browse/status/open/index.html').read_text()
            self.assertNotIn('>Proposed<',facet)
            linked = (dist/'en/ideas/browse/sort/linked/index.html').read_text()
            self.assertEqual(linked.count('Links 28'),50)
            node = os.environ.get('NODE') or shutil.which('node')
            if node:
                subprocess.run([node,ROOT/'tests/items_client.cjs',dist],check=True)
            else:
                print('Node unavailable, client test skipped')


if __name__ == '__main__':
    unittest.main()
