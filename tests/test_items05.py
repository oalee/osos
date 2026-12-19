"""Public list entry points and ordering. Run python3 -B tests/test_items05.py."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
from items_fixture import generate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import items_index as items
from item_query import compile_index
from item_service import Reader


def fixture(kind, size):
    rows = list(generate(size, kind))
    for i, row in enumerate(rows):
        # The two leading topics are beyond the first menu sample. One is closed.
        key = 'z-history' if i < 4 else 'z-learning' if i < 28 else f'field-{i}'
        row.update(topic=[key], topics=[key.replace('-', ' ').title()],
                   needs=[[], ['check'], ['sources', 'check']][i % 3])
        if i < 4:
            row.update(status='resolved', state='done')
        if kind != 'problem':
            row['counts']['replies'] = (i % 7) * 2
    rows[-1]['pinned'] = True
    return rows


def links(page):
    return [a['href'] for a in page.select('.item-list h2 a')]


class Lists(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {}
        cls.rows = {name:fixture(kind, 12 if name=='problems' else 133)
                    for name,kind in items.LISTS.items()}
        totals = {name:len(rows) for name,rows in cls.rows.items()}
        with patch.object(items,'write',lambda d,u,h:cls.pages.update({u:h})), \
                patch.object(items.item_feeds,'write_views'):
            for name,rows in cls.rows.items():
                items.lists(Path('fixture'), rows, 'en', name, totals)
        cls.db = sqlite3.connect(':memory:')
        all_rows = sorted(sum(cls.rows.values(),[]),key=lambda r:r['updated'],reverse=True)
        compile_index(cls.db,all_rows)
        cls.reader = Reader(cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def get(self, url, service):
        if service:
            code,_,body = self.reader.get(url)
            self.assertEqual(code,200,url)
        else:
            body = self.pages[url]
        return BeautifulSoup(body,'html.parser')

    def test_first_screen(self):
        for name,rows in self.rows.items():
            for service in (False,True):
                page = self.get('/en/'+name+'/',service)
                self.assertEqual(page.html['lang'],'en')
                self.assertEqual(page.html['dir'],'ltr')
                self.assertEqual(page.select_one('h1.ol-h1').text,name.title())
                self.assertEqual(page.select_one('.item-nav [aria-current] span').text,str(len(rows)))
                self.assertTrue(page.select_one('.item-heading + .finder + .quick-topics'))
                self.assertEqual(page.select_one('.finder input')['placeholder'],'Search '+name)
                self.assertEqual([o['value'] for o in page.select('#options > select[name=sort] option')][:3],
                                 ['active','discussed','help'])
                self.assertTrue(page.select_one('.item-layout > aside > .item-explore[open] .directory a'))
                self.assertTrue(page.select_one('.item-results > .item-total + .ol-ai + .item-list'))
                self.assertEqual(len(links(page)),min(len(rows)-4,50))
                self.assertEqual(links(page)[0],rows[-1]['url'])
                self.assertNotRegex(page.main.get_text(),r'/home/|/tmp/|\b[A-Z]-[0-9]{3}\b')
                if service:
                    self.assertFalse(page.select('.finder[hidden],.item-filter[hidden],[data-base]'))
                if name=='problems':
                    self.assertFalse(page.select('.item-pages,.item-jump a,.start'))

    def test_topics_include_closed_and_link_to_real_rows(self):
        for service in (False,True):
            page = self.get('/en/ideas/',service)
            topics = page.select('.quick-topics a')
            self.assertEqual(len(topics),4)
            self.assertEqual([a.span.text for a in topics],['24','4','1','1'])
            self.assertTrue(topics[1]['href'].endswith('/closed/'))
            for a in topics:
                topic = self.get(a['href'],service)
                self.assertEqual(topic.h1.text,a.bdi.text)
                self.assertEqual(len(links(topic)),int(a.span.text))

    def test_paged_order_and_previous(self):
        rows = self.rows['ideas'][4:]
        for sort,expected in [
                ('active',rows),
                ('discussed',sorted(rows,key=lambda r:-r['counts']['replies'])),
                ('help',sorted(rows,key=lambda r:(not r['needs'],r['needs']==['check'])))]:
            for service in (False,True):
                page = self.get('/en/ideas/browse/sort/'+sort+'/',service)
                seen = []
                for i in range(3):
                    self.assertIn(f'{50*i+1} to {min(50*i+50,len(rows))} of 129',page.select_one('[role=status]').text)
                    if i:
                        prev = page.select_one('.item-jump').find('a',string='Previous')
                        self.assertEqual(links(self.get(prev['href'],service)),seen[-50:])
                    seen.extend(links(page))
                    more = page.select_one('.item-jump').find('a',string='Next')
                    if i < 2:
                        self.assertEqual(more['href'],page.select_one('.item-pages').find('a',string='Next')['href'])
                        page = self.get(more['href'],service)
                    else:
                        self.assertIsNone(more)
                self.assertEqual(seen,[r['url'] for r in expected])

    def test_discussion_means_public_replies(self):
        for service in (False,True):
            page = self.get('/en/questions/browse/sort/discussed/',service)
            self.assertIn('Replies 12',page.select_one('.item-row .item-meta').text)
            empty = self.get('/en/problems/browse/sort/discussed/',service)
            self.assertIn('No public replies',empty.select_one('[role=status]').text)
            self.assertNotIn('Replies 0',empty.get_text())
            self.assertEqual(links(empty),[r['url'] for r in self.rows['problems'][4:]])
        for sort in ('discussed','help'):
            page = self.get('/en/questions/?q=learning&area=science&sort='+sort,True)
            self.assertTrue(links(page))
            url = page.select_one('.item-jump a')['href']
            self.assertTrue(all(k in url for k in ('q=learning','area=science','cursor=','sort='+sort)))
            self.assertFalse(set(links(page)) & set(links(self.get(url,True))))

    def test_client_order(self):
        node = os.environ.get('NODE') or shutil.which('node')
        if not node:
            self.skipTest('Set NODE for client-side ordering')
        rows = self.rows['questions']
        cfg = json.loads(self.pages['/en/questions/labels.json'])
        queries = ['sort='+s for s in ('active','discussed','help')]
        queries += ['tab=help&sort=discussed','area=science&sort=help','q=learning&sort=discussed']
        expected = {q:links(self.get('/en/questions/?'+q,True)) for q in queries}
        js = """
const {select,prepare}=require('./shell/items.js')
const [rows,cfg,expected]=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
prepare(rows,Object.fromEntries(rows.map(r=>[r.id,[r.summary,r.summary_fa]])),cfg)
for(const [query,urls] of Object.entries(expected)) {
  const {matches}=select(rows,new URLSearchParams(query),cfg)
  require('node:assert/strict').deepEqual(matches.slice(0,50).map(r=>r.url),urls,query)
}
"""
        subprocess.run([node,'-e',js],cwd=ROOT,input=json.dumps([rows,cfg,expected]),text=True,check=True)

    def test_shared_theme(self):
        # The release concatenates these two scripts. Unsupported literal syntax
        # in either stops even the theme button from being created.
        bar = ''.join((ROOT/'shell'/f).read_text() for f in ('topbar.js','reader-help.js'))
        self.assertNotIn('/(?<!',bar)
        for name in self.rows:
            for service in (False,True):
                head = self.get('/en/'+name+'/',service).head
                self.assertLess(str(head).index('osos.theme'),str(head).index('shell.css'))
                self.assertEqual([t['href'] for t in head.select('link[rel=stylesheet]')],
                                 ['/en/_app/shell.css','/assets/osos-topbar.css','/en/_app/items.css'])


if __name__ == '__main__':
    unittest.main()
