"""Offline SEARCH-01 acceptance fixtures. Run python3 -B tests/test_search01.py."""
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
from items_fixture import generate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import item_feeds
import items_index as items
import site_search


def detail(row, **extra):
    return dict(links=[], original=row['title'], body=row['summary'], record={}, days=[],
                people=[], **extra)


class Discovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_follow_and_duplicates(self):
        rows = []
        data = {}
        for kind in items.LISTS.values():
            a,b = generate(2,kind)
            a['counts']['metoo'] = 5
            data[a['url']] = detail(a)
            data[b['url']] = detail(b,same_as=a['id'])
            rows.extend([a,b])
        items.duplicates(rows,data)
        items.details(self.root,rows,data)
        items.build(self.root,rows,preview=True)
        site_search.build(self.root)
        for lang in ('en','fa'):
            def doc(url):
                return BeautifulSoup((self.root/lang/url/'index.html').read_text(),'html.parser')
            directory = doc('search')
            # Duplicates are redirect stubs now, so only the canonical item is listed.
            self.assertEqual(len(directory.select('.item-row .item-mark')),3)
            query = directory.select_one('form[role=search] input[type=search]#all-query')
            self.assertTrue(query and query['aria-label'])
            self.assertFalse(query.has_attr('hidden') or query.find_parent(hidden=True))
            self.assertTrue(directory.noscript.get_text(strip=True))
            for name,kind in items.LISTS.items():
                a,b = [r for r in rows if r['kind']==kind]
                self.assertEqual((a['counts']['metoo'],b['state']),(6,'aside'))
                self.assertEqual(len(directory.select(f'[data-kind="{name}"] .item-row .item-mark')),1)
                form = doc(name+'/raise')
                self.assertEqual(form.select_one('#raise-title')['data-kind'],kind)
                self.assertTrue(form.select_one('#matches + p + form'))
                # ITEMS-03 collapses declared duplicates into a single follow and feed.
                page = doc(a['url'][4:])
                alias = doc(b['url'][4:])
                self.assertEqual(alias.select_one('link[rel=canonical]')['href'],items.href(a,lang))
                self.assertTrue(alias.find('a',href=items.href(a,lang)))
                self.assertTrue(alias.select_one('meta[http-equiv=refresh]'))
                self.assertFalse(alias.select_one('[data-follow]'))
                self.assertIn(items.local(b,'title',lang),page.get_text())
                button = page.select_one('[data-follow]')
                self.assertEqual(button['data-version'],item_feeds.revision(a))
                self.assertTrue(button.has_attr('hidden'))
                self.assertTrue(page.find('a',href=f'/{lang}/feeds/{item_feeds.item_name(a)}.atom'))
                for tab,n in dict(all=1,open=1,closed=0,help=1).items():
                    atom = ET.parse(self.root/lang/'feeds/items'/name/(tab+'.atom'))
                    self.assertEqual(len(atom.findall('{*}entry')),n)
        for path in self.root.rglob('*.atom'):
            feed = ET.parse(path).getroot()
            self.assertEqual(feed.tag,'{http://www.w3.org/2005/Atom}feed')
            self.assertTrue(feed.findtext('{*}author/{*}name'))
            self.assertTrue(feed.find('{*}link[@rel="self"]').get('href').endswith(str(path.relative_to(self.root))))
            entries = feed.findall('{*}entry')
            self.assertEqual(len(entries),len({e.findtext('{*}id') for e in entries}))
            for node in [feed,*entries]:
                self.assertTrue(node.findtext('{*}title'))
                self.assertTrue(datetime.fromisoformat(node.findtext('{*}updated')).tzinfo)
                self.assertTrue(node.find('{*}link[@rel="alternate"]').get('href').startswith('https://'))
        items.build(self.root,rows)
        for lang in ('en','fa'):
            for name in items.LISTS:
                self.assertNotIn('<form',(self.root/lang/name/'raise/index.html').read_text())

    def test_navigation(self):
        node = os.environ.get('NODE') or shutil.which('node')
        if not node:
            self.skipTest('Set NODE to run browser history fixture')
        items.build(self.root,[r for kind in items.LISTS.values() for r in generate(8,kind)],preview=True)
        subprocess.run([node,ROOT/'tests/search_navigation.cjs',self.root],check=True)

    def test_client(self):
        row = next(generate(1))
        old = item_feeds.revision(row)
        row['summary'] += ' More.'
        row['version'] = item_feeds.revision(row)
        self.assertNotEqual(row['version'],old)
        top = (ROOT/'shell/topbar.js').read_text()
        engine = top[top.index('  function normalize('):top.index('  var fa = ROOT',top.index('  function normalize('))]
        script = self.root/'test.js'
        script.write_text('var module={};\n'+(ROOT/'shell/items.js').read_text()+
            '\n;const client=module.exports;\n'+(ROOT/'shell/results.js').read_text()+
            '\n;const {groupHits,paginate}=module.exports;\n'+engine+
            'const row='+json.dumps(row)+', old='+json.dumps(old)+""";
            function check(ok,msg) { if (!ok) throw Error(msg) }
            client.prepare([row],{[row.id]:[row.summary,row.summary_fa]}, {})
            const saved=new Map([[row.url,old]])
            client.markFollowing([row],saved)
            const filters=new Map([['tab','following']])
            check(client.select([row],filters).matches[0].unread,'change')
            saved.set(row.url,row.version)
            client.markFollowing([row],saved)
            check(!row.unread && row.tabs.filter(t=>t==='following').length===1,'seen')
            client.markFollowing([row],new Map())
            check(!client.select([row],filters).matches.length,'unfollow')
            const rows=Array.from({length:10000},(_,i)=>({
              url:'/fa/questions/test-'+i+'/', title:i%2?'کی می‌شود':'كي مي شود',text:''
            }))
            check(client.nearest(rows,'كي ميشود').length===5,'suggestions')
            const index=rows.map(prepare)
            const hits=matches(index,'كي ميشود')
            const kinds=new Map(rows.map(r=>[r.url,'questions']))
            const groups=groupHits([...hits,hits[0]],kinds)
            const all=[]
            for (let n=1;n<=200;n++) all.push(...paginate(groups,'questions',n).urls)
            check(all.length===10000 && rows.every((r,i)=>all[i]===r.url),'missing or repeated row')
            check(paginate(groups,'',1).urls[12]===rows[12].url,'13th')
            """)
        subprocess.run([shutil.which('node') or 'gjs',script],check=True)


if __name__ == '__main__':
    unittest.main()
