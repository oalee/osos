"""Public list regressions, entirely in memory. Run python3 -B tests/test_people_fix.py."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import yaml
from items_fixture import generate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import items_index as items
import people_index
import people_pages


def fixture():
    pages = {}
    members = [dict(id=f'pen-{i}', display_name=f'Reader {i}', languages=['en'],
                    role='Reviewer' if i % 2 else 'Contributor', about='Studies rivers',
                    active='2020-01-01') for i in range(103)]
    science = people_pages.pos.load()
    people_index.directory(pages.__setitem__, 'en', members, science, people_pages.timeline('en', science))
    totals = dict.fromkeys(items.LISTS, 8)
    with patch.object(items, 'write', lambda dist, url, text: pages.update({url: text})), \
            patch.object(items.item_feeds, 'write_views'):
        for name, kind in items.LISTS.items():
            items.lists(ROOT / 'fixture', list(generate(totals[name], kind)), 'en', name, totals)
    return pages


def navigation():
    views = yaml.safe_load((ROOT / 'site/map/views.yml').read_text())
    return dict(doors=views['doors'], contribute=views['contribute'])


class PeopleFix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = fixture()

    def doc(self, path):
        return BeautifulSoup(self.pages[path], 'html.parser')

    def test_navigation(self):
        for path in ('/en/people/', '/en/people/ibn-sina/'):
            active = [d for d in navigation()['doors'] if path.startswith(tuple(d['match']))]
            self.assertEqual([(d['id'], d['target']) for d in active], [('people', '/en/people/')])

    def test_list_theme_and_secondary_feeds(self):
        for name in (*items.LISTS, 'people'):
            page = self.doc(f'/en/{name}/')
            self.assertEqual(page.html['dir'], 'ltr')
            self.assertTrue(page.select_one('main.items h1.ol-h1'))
            for css in ('/en/_app/shell.css', '/assets/osos-topbar.css', '/en/_app/items.css'):
                self.assertEqual(len(page.find_all('link', href=css)), 1)
            if name != 'people':
                self.assertFalse(page.select('.actions a[href$=".atom"]'))
                feeds = page.select('.item-feeds a')
                self.assertEqual([a['href'] for a in feeds],
                                 [f'/en/feeds/items/{name}/{t}.atom' for t in ('all', 'open')])
                self.assertIn('tab-feed', feeds[1]['class'])

    def test_chronology_and_fallback(self):
        page = self.doc('/en/people/')
        science = people_pages.pos.load()
        self.assertEqual(len(page.select('.people-one ol li')), 20)
        self.assertFalse(page.select('#science,.prow,main img'))
        self.assertEqual(len(page.select('[type=search]')), 1)
        self.assertGreater(len(page.select('[name=period] option')), 8)
        self.assertEqual(page.select_one('nav a')['href'], '/en/people/page/2/')
        self.assertEqual(len(self.doc('/en/people/page/3/').select('ol li')), 20)
        rows = json.loads(self.pages['/en/people/rows.json'])
        self.assertEqual(len(rows), 103+len(science['people']))

    def test_science_profile_links_and_dates(self):
        data = people_pages.pos.load()
        people = sorted(data['people'], key=lambda p: (p['year'], p['id']))
        order = [p['id'] for p in people]
        problems = people_pages.problems()
        profiles = {}
        for person in people:
            html = people_pages.profile('en', data, '/fixture', person, order, problems)
            page = BeautifulSoup(html, 'html.parser')
            self.assertFalse(page.select('main img, main picture, main a[href^="http:"]'))
            profiles[person['id']] = page
        rows = json.loads(self.pages['/en/people/rows.json'])
        self.assertEqual({r['url'] for r in rows if 'history' in r['facets']['when']}, {f'/en/people/{slug}/' for slug in profiles})
        self.assertIn('about 980', profiles['ibn-sina'].select_one('.pfacts').text)
        self.assertTrue(profiles['ibn-sina'].select_one('.pfacts .pnote'))
        self.assertTrue(profiles['robert-grosseteste'].select_one('.pdis'))
        self.assertFalse(profiles['galileo'].select_one('.pdis'))
        self.assertEqual(len(profiles['brian-nosek'].select('.pliving')), 1)
        self.assertTrue(profiles['edward-bernays'].select_one('a[href*="/problems/propaganda/"]'))

    def test_member_query(self):
        node = os.environ.get('NODE') or shutil.which('node')
        if not node:
            self.skipTest('Set NODE for JavaScript checks')
        data = json.loads(self.pages['/en/people/rows.json'])
        subprocess.run([node, '-e', """
const {select,legacy}=require('./shell/people-directory.js')
const rows=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
const assert=require('node:assert/strict')
assert.equal(select(rows,{does:'Reviews',q:'rivers'}).total,51)
assert.equal(select(rows,{q:'reader 102'}).rows[0].url,'/en/people/pen-102/')
assert.equal(select(rows,{q:'missing'}).total,0)
assert.equal(legacy('#science'),'when=history')
assert.equal(legacy('#members'),'when=now&type=people')
assert.equal(legacy('#p-m500'),'when=history&period=p-m500')
assert.equal(legacy('#names'),'when=history&sort=name')
"""], cwd=ROOT, input=json.dumps(data), text=True, check=True)


if __name__ == '__main__':
    unittest.main()
