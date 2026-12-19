"""Offline item reader regressions. Run python3 -B tests/test_items04.py."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from items_fixture import generate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import items_index as items
from item_query import compile_index
from item_service import Reader


def static(rows):
    pages = {}
    def capture(dist,url,text):
        pages[url] = text
    with patch.object(items,'write',capture), patch.object(items.item_feeds,'write_views'):
        items.lists(Path('fixture'),rows,'en','ideas',dict(ideas=len(rows),problems=0,questions=0))
    return pages


def doc(text):
    return BeautifulSoup(text,'html.parser')


class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = list(generate(1200))
        for i,r in enumerate(rows):
            r.update(area='science',project=[f'school-{i%110}'],projects=[f'School {i%110}'])
            n = 0 if i<1000 else i-999
            r.update(topic=[f'region-{n}'],topics=[f'Region {n}'])
        rows[0].update(topic=['peer-review','preregistration'],
                       topics=['Peer review','Preregistration and Registered Reports'],
                       people=['jolly-ocelot'])
        rows[1].update(state='done',status='answered')
        cls.rows = sorted(rows,key=lambda r:r['updated'],reverse=True)
        cls.db = sqlite3.connect(':memory:')
        compile_index(cls.db,cls.rows)
        cls.reader = Reader(cls.db)
        cls.pages = static(cls.rows[:25])

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def get(self,query=''):
        status,_,body = self.reader.get('/en/ideas/?'+query)
        self.assertEqual(status,200)
        return doc(body)

    def test_enter_and_recovery(self):
        for text,category in [('peer','Topic'),('peer review','Topic'),('registered reports','Topic'),
                              ('Jolly Ocelot','People'),('School 98','Project'),('Open science','Area')]:
            page = self.get(urlencode(dict(q=text)))
            self.assertTrue(page.select('.item-row'),text)
            self.assertIn(category,page.select_one('.item-total a').text)
        empty = self.get('q=peeer+review')
        self.assertFalse(empty.select('.item-row'))
        self.assertIn('Peer review',empty.select_one('.item-total').text)
        self.assertTrue(empty.find('a',href='/en/search/#q=peeer+review'))

    def test_static_client_matches_labels(self):
        node = os.environ.get('NODE') or shutil.which('node')
        if not node:
            self.skipTest('Set NODE for the static JS checks')
        js = """
const {select,prepare,closestLabel}=require('./shell/items.js')
const assert=require('node:assert/strict')
const [rows,cfg]=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
prepare(rows,Object.fromEntries(rows.map(r=>[r.id,[r.summary,r.summary_fa]])),cfg)
for(const q of ['peer','peer review','registered reports','Jolly Ocelot','School 0','Open science']) {
  assert.ok(select(rows,new URLSearchParams({q})).matches.length,q)
}
assert.equal(closestLabel(cfg.names,'peeer review'),'Peer review')
assert.equal(select(rows,new URLSearchParams()).counts.new,rows.filter(r=>r.state==='open').length)
"""
        data = [self.rows[:25],json.loads(self.pages['/en/ideas/labels.json'])]
        subprocess.run([node,'-e',js],cwd=ROOT,input=json.dumps(data),text=True,check=True)

    def test_start_cutoff_and_distinct_titles(self):
        small = doc(static(self.rows[:24])['/en/ideas/'])
        self.assertFalse(small.select('.start'))
        self.assertTrue(small.select('.compact .directory a'))
        for page in [doc(self.pages['/en/ideas/']),self.get()]:
            first = {a['href'] for a in page.select('.item-row h2 a')[:3]}
            picks = {a['href'] for a in page.select('.start a')}
            self.assertTrue(picks)
            self.assertFalse(picks & first)

    def test_topic_context(self):
        for page in [doc(self.pages['/en/ideas/browse/area/science/topic/peer-review/']),
                     self.get('area=science&topic=peer-review')]:
            self.assertEqual(page.h1.text,'Peer review')
            self.assertEqual([a.text for a in page.select('.crumbs a')],['Ideas','Open science'])
            self.assertTrue(page.select('.directory a[href*="region-0"]'))
            self.assertTrue(page.select('[data-save-area]'))

    def test_open_only_tabs_and_row_facts(self):
        c = self.reader.catalog.query('idea',{})
        labels = json.loads(self.pages['/en/ideas/labels.json'])
        recent = sum(r['state']=='open' and r['created']>=labels['cutoff'] for r in self.rows)
        self.assertEqual(c['counts']['new'],recent)
        for page in [doc(self.pages['/en/ideas/']),self.get()]:
            visible = page.select('.item-tabs a:not([hidden])')
            self.assertFalse(any('Needs help' in a.text for a in visible))
            for row in page.select('.item-row'):
                self.assertNotIn('0 replies',row.text)
                self.assertNotIn('Step ',row.text)
                self.assertLessEqual(row.select_one('.item-meta').text.count(' · '),2)
                self.assertTrue(row.select_one('.item-summary'))

    def test_large_topic_directory_and_cursor(self):
        area = self.get('area=science')
        self.assertTrue(area.select_one('.topic-search input[name=term]'))
        group = area.select_one('.start details')
        self.assertEqual(len(group.select('a')),6)
        self.assertIn('See all 1,199 that need help',group.text)
        self.assertIn('1,199 ideas.',area.select_one('.narrow').text)
        topics = self.get('area=science&topics=1').select_one('.directory').text
        self.assertLess(topics.index('Region 0'),topics.index('Region 2 '))
        self.assertLess(topics.index('Region 2 '),topics.index('Region 10 '))
        self.assertIn('Region 197',self.get('area=science&topics=1&term=region+197').text)
        query = 'area=science&topic=region-0'
        page = self.get(query)
        self.assertTrue(page.select_one('.subgroups a[href*="needs="]'))
        for _ in range(3):
            page = self.get(page.find('a',string='Next')['href'].split('?')[1])
        self.assertIn('151 to 200 of 998',page.select_one('.item-pages').text)
        for label in ('First page','Previous','Next'):
            self.assertTrue(page.find('a',string=label))

    def test_shared_filters_and_remote_choices(self):
        for page in [doc(self.pages['/en/ideas/']),self.get()]:
            for key in ('topic','project'):
                self.assertTrue(page.select_one(f'.item-filter #options .menu input[data-find="{key}"]'))
            self.assertTrue(page.select_one('dialog #apply'))
            self.assertTrue(page.select_one('#options select[name=sort]'))
        self.assertTrue(self.get('project=school-98').select_one('#chips a'))
        for key,v in [('project','school-98'),('topic','region-197')]:
            data = self.reader.get('/en/ideas/?lookup='+key+'&term='+v)
            self.assertGreater(json.loads(data[2])[v][1],0)
        self.assertEqual(json.loads(self.reader.get('/en/ideas/?count=1&topic=region-0')[2]),998)


if __name__=='__main__':
    unittest.main()
