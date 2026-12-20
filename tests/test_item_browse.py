"""Both readers, with no network, disk database, editor, or production inputs."""
from html import unescape
import io
import json
from pathlib import Path
import re
import shutil
import os
import subprocess
import sqlite3
import sys
import unittest
from unittest.mock import patch

from items_fixture import generate
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import items_index as items
from item_query import compile_index
from item_service import Handler, Reader


def fixture():
    rows = []
    for kind in items.LISTS.values():
        group = list(generate(345,kind))
        group[-1].update(state='done',status='answered',title='An old answer')
        group[3].update(people=['example-reader'],title_fa='يادگيری كودکان در مدرسه‌ها')
        group[124]['pinned'] = True
        rows.extend(group)
    return sorted(rows,key=lambda r:r['updated'],reverse=True)


def links(html):
    return re.findall(r'<h2><a href="([^"]+)"',html)


class Browse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = fixture()
        cls.db = sqlite3.connect(':memory:')
        compile_index(cls.db,cls.rows)
        cls.reader = Reader(cls.db)
        cls.static = {}
        def put(dist,url,text):
            cls.static[url] = text
        with patch.object(items,'write',put), patch.object(items.item_feeds,'write_views'):
            items.build(Path('fixture'),cls.rows,preview=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def get(self,url):
        status,_,text = self.reader.get(url)
        self.assertEqual(status,200,url)
        return text

    def test_theme_and_no_script(self):
        for url,html in self.static.items():
            if not url.endswith('/'):
                continue
            self.assertIn('osos.theme',html,url)
            for css in ('/en/_app/shell.css','/assets/osos-topbar.css','/en/_app/items.css'):
                self.assertEqual(html.count(css),1,url)
        self.assertIn('.ol-h1',self.get('/assets/osos-topbar.css'))
        self.assertIn('prefers-color-scheme:dark',self.get('/en/_app/shell.css'))
        self.assertNotIn('background:white',self.get('/en/_app/items.css'))
        for lang in ('en','fa'):
            for name in items.LISTS:
                base = f'/{lang}/{name}/'
                for source in (self.get,self.static.__getitem__):
                    first = source(base)
                    self.assertIn('class="ol-h1"',first)
                    self.assertTrue('class="ol-lead"' in first or 'class="list-help"' in first)
                    area = unescape(re.search(r'class="directory"><a href="([^"]+)"',first)[1])
                    area_page = source(area)
                    topic = unescape(re.search(r'class="directory">.*?<a href="([^"]+)"',area_page)[1])
                    self.assertIn('topic',topic)
                    self.assertTrue(links(source(topic)))
                    self.assertIn('data-save-area',area_page)
                for suffix in ('','page/2/','browse/area/science/','browse/tab/closed/',
                               'browse/area/science/topic/topic-3/','browse/tab/help/'):
                    self.assertEqual(links(self.static[base+suffix]),links(self.get(base+suffix)),suffix)
                self.assertNotIn('data-base=',self.get(base))
                self.assertNotIn('/api/items/',self.get(base))

    def test_forward_keyset_matches_static_order(self):
        cat = self.reader.catalog
        for sort in items.SORTS:
            for tab in ('help','open'):
                params = {'tab':[tab],'sort':[sort],'area':['education','science']}
                rows = [r for r in self.rows if r['kind']=='idea' and r['state']=='open']
                expected = items.order(rows,sort,tab)
                seen = []
                while True:
                    data = cat.query('idea',params)
                    self.assertEqual(data['start'],len(seen))
                    self.assertEqual(data['counts'][tab],len(expected))
                    if seen:
                        back = cat.query('idea',dict(params,cursor=[data['previous']]))
                        self.assertEqual(back['rows'],seen[-items.SIZE:])
                    seen.extend(data['rows'])
                    if not data['cursor']:
                        break
                    params['cursor'] = [data['cursor']]
                    with self.assertRaises(ValueError):
                        cat.query('idea',dict(params,needs=['sources']))
                self.assertEqual(seen,expected)
        self.assertEqual(self.reader.get('/en/ideas/?cursor=broken')[0],400)

    def test_facets_suggestions_and_search(self):
        c = self.reader.catalog
        params = dict(area=['science'],needs=['sources'])
        data = c.query('idea',params)
        rows = [r for r in self.rows if r['kind']=='idea' and r['state']=='open']
        expected = sum(r['area']=='education' and r['needs']==['sources'] for r in rows)
        self.assertEqual(data['facets']['area']['education'][1],expected)
        self.assertTrue(all(r['area']=='science' and 'sources' in r['needs'] for r in data['rows']))
        for query in ('يادگيري كودكان','یادگیری کودکان','مدرسه ها','مدرسه‌ها'):
            self.assertEqual(c.query('idea',{'q':[query]})['counts']['open'],1)
        for q,part in [('exam','person='),('Educ','area='),('Learning','/ideas/idea-'),('Topic','topic=')]:
            hints = json.loads(self.get('/en/ideas/?suggest='+q))
            self.assertTrue(any(part in h['url'] for h in hints))
            self.assertLessEqual(len(hints),9)
        self.assertIn('tab=closed',self.get('/en/ideas/?q=old+answer'))
        self.assertIn('An old answer',self.get('/en/ideas/?tab=closed&q=old+answer'))
        self.assertIn('dir="rtl"',self.get('/fa/ideas/'))
        self.assertNotIn('<script>x',self.get('/en/ideas/?q=%3Cscript%3Ex'))
        self.assertEqual(self.reader.get('/en/ideas/?q='+'x'*130)[0],400)
        self.assertEqual(self.reader.get('/en/ideas/../../secret/')[0],404)
        self.assertEqual(self.reader.get('/api/me')[0],404)
        self.assertEqual(self.reader.get('/en/ideas/?sort=unknown')[0],400)
        self.get('/en/ideas/')
        before = self.reader.get.cache_info().hits
        self.get('/en/ideas/')
        self.assertGreater(self.reader.get.cache_info().hits,before)
        with self.assertRaises(sqlite3.OperationalError):
            self.db.execute('DELETE FROM item')

    def test_duplicate_and_sideways(self):
        a,b,c = list(generate(3,'question'))
        b.update(title='A different wording',title_fa='پرسش دیگر')
        details = {r['url']:dict(links=[],people=[],record={},original=r['title'],days=[],body=r['summary'],proposed=set())
                   for r in (a,b,c)}
        details[b['url']]['same_as'] = a['id']
        items.duplicates([a,b,c],details)
        pages = {}
        with patch.object(items,'write',lambda d,u,h:pages.update({u:h})), patch.object(items.item_feeds,'write_views'):
            items.details(Path('fixture'),[a,b,c],details)
            items.build(Path('fixture'),[a,b,c])
        self.assertIn('Also asked as',pages[a['url']])
        self.assertIn('More in this area',pages[a['url']])
        self.assertIn('rel="canonical"',pages[b['url']])
        self.assertIn('پرسش دیگر',pages[items.href(a,'fa')])
        self.assertEqual(len(json.loads(pages['/api/items/question.json'])),2)
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        compile_index(db,[a,b,c])
        reader = Reader(db)
        self.assertEqual(links(reader.get('/en/questions/?q=different')[2]),[a['url']])
        self.assertIn('Also asked as',reader.get(a['url'])[2])
        self.assertEqual(reader.get(b['url']),(301,'text/plain',a['url']))

    def test_collections_opt_in(self):
        self.assertNotIn('class="sets"',self.get('/en/ideas/'))
        selection = dict(enabled=True,kind='idea',en='Start here',fa='شروع',items=['/en/ideas/idea-1/'])
        with patch.dict(items.CONFIG,collections=[selection]):
            self.assertIn('Start here',Reader(self.db).get('/en/ideas/')[2])
            self.assertIn('شروع',Reader(self.db).get('/fa/ideas/')[2])

    def test_keyboard(self):
        node = os.environ.get('NODE') or shutil.which('node')
        if not node:
            self.skipTest('Set NODE for the client simulation')
        subprocess.run([node,Path(__file__).with_name('item_browse.cjs')],check=True)

    def test_topic_directory(self):
        page = self.get('/en/ideas/?area=science&topics=1')
        more = unescape(re.search(r'href="([^"]+after=[^"]+)"',page)[1])
        self.assertIn('topic=',self.get(more))
        self.assertIn('class="item-list map"',self.get('/en/ideas/?map=1'))
        self.assertIn('window.OSOS_NAV=',page)

    def test_http_without_a_listener(self):
        class Connection:
            def makefile(self,*args):
                return io.BytesIO(self.request)
            def sendall(self,data):
                self.body.extend(data)
        for verb,code in (('GET',200),('POST',501)):
            conn = Connection()
            conn.request = f'{verb} /fa/questions/ HTTP/1.0\r\n\r\n'.encode()
            conn.body = bytearray()
            Handler(conn,('localhost',0),self)
            self.assertIn(str(code).encode(),conn.body[:16])
            if code==200:
                self.assertIn(b'charset=utf-8',conn.body)
                self.assertIn(b'dir="rtl"',conn.body)


if __name__=='__main__':
    unittest.main()
