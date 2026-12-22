"""English priority 2 acceptance checks. Offline, with NODE on PATH or set explicitly."""
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import items_index as items
import item_query
import item_service
import page_versions
import people_index
import people_pages
import site_search
import topbar_nav
import versions_page as versions
import test_items05
import test_open_signup
import test_search02


def doc(html):
    return BeautifulSoup(html, 'html.parser')


def directory(members):
    data = people_pages.pos.load()
    pages = {}
    people_index.directory(pages.__setitem__, 'en', members, data, people_pages.timeline('en', data))
    return pages, data


def lists(size=32):
    pages = {}
    rows = {name: test_items05.fixture(name[:-1], size) for name in ('ideas', 'problems')}
    totals = dict(ideas=size, problems=size, questions=0)
    with patch.object(items, 'write', lambda _, url, html: pages.update({url: html})), \
            patch.object(items.item_feeds, 'write_views'):
        for name, group in rows.items():
            items.lists(Path('fixture'), group, 'en', name, totals)
            row = group[5]
            detail = dict(people=[], original=row['title'], body='', links=[], proposed=[], days=[], record={})
            pages[row['url']] = items.item_page(Path('fixture'), row, detail, 'en', '')
    return pages, rows


def node(test, data):
    executable = os.environ.get('NODE') or shutil.which('node')
    if not executable:
        raise unittest.SkipTest('Set NODE to run browser handlers')
    subprocess.run([executable, 'tests/site_ux_p2.cjs', test], cwd=ROOT, check=True,
                   text=True, input=json.dumps(data))


class Directory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.member = dict(id='reader', display_name='River Reader', role='Contributor')
        cls.people, cls.data = directory([cls.member, dict(id='trial', display_name='Sample Pen', test=True)])
        cls.pages, cls.rows = lists()

    def test_small_problem_lists(self):
        for size in (8, 11, 12):
            pages, rows = lists(size)
            db = sqlite3.connect(':memory:')
            self.addCleanup(db.close)
            test_items05.compile_index(db, rows['problems'])
            base = '/en/problems/'
            for html in (pages[base], item_service.Reader(db).get(base)[2]):
                page = doc(html)
                self.assertTrue(page.select_one('.item-list h2 a'))
                self.assertTrue(page.select_one('.finder'))
                for selector in ('.quick-topics', '.item-filter', '.item-explore'):
                    self.assertEqual(bool(page.select(selector)), size >= 12)

    def test_primary_indexes_and_old_comparisons(self):
        registry = versions.L.load('site/pages.yml')
        with patch.dict(os.environ, OSOS_STANDALONE_INDEXES='', OSOS_ACCOUNT_THEME=''):
            self.assertNotIn('standaloneIndexes', topbar_nav.nav('en'))
            self.assertNotIn('accountTheme', topbar_nav.nav('en'))
            self.assertEqual(versions.L.pages(), sorted(registry['pages'], key=lambda p:p.get('order',50)))
        registry['pages'] = [p for p in registry['pages'] if p['key'] in ('people','ideas')]
        for p in registry['pages']:
            self.assertEqual(p['addresses']['en'], ['/explore/#/'+p['key']])
        self.enterContext(patch.dict(os.environ, OSOS_STANDALONE_INDEXES='1', OSOS_ACCOUNT_THEME='1'))
        words = versions.L.words()
        releases = [dict(id=key, date='2026-01-01', created=i, commit='example')
                    for i,key in enumerate(('older','newer','latest'))]
        with patch.object(versions.L, 'load', return_value=deepcopy(registry)), \
                patch.object(versions.L, 'entries', return_value=[]), \
                patch.object(versions.L, 'releases', return_value=releases), \
                patch.object(versions, 'ladder', return_value=None), \
                patch.object(versions.os.path, 'isdir', return_value=True), \
                patch.object(versions.os.path, 'isfile', side_effect=lambda path: '/newer/en/' in path):
            model = versions.model(words)
        self.assertEqual({p['key'] for p in model}, {'ideas','people'})
        root = test_search02.Tree('/candidate')
        root.files.clear()
        for p in model:
            key = p['key']
            self.assertEqual(p['addresses']['fa'], ['/explore/#/'+key])
            route, fragment = '/en/'+key+'/', '/explore/#/'+key
            self.assertEqual(p['addresses']['en'], [route,fragment])
            urls = {i['id']:i['urls']['en'] for i in p['items']}
            self.assertEqual(urls, dict(live=route, older='/v/'+key+'/older'+fragment,
                                        newer='/v/'+key+'/newer'+route))
            markup = (self.pages | self.people)[route]
            (root/route.strip('/')/'index.html').write_text(markup)
            archive = page_versions.stored_html(dict(p, directory=route), 'newer', 'release', markup, words, set())
            self.assertNotIn('/_app/items.js', archive)
            self.assertIn(page_versions.BAR_TAG, archive)
            if key == 'people':
                self.assertIn('class="people-one"', archive)
        hits = list(site_search.records(root,'en',set()))
        self.assertEqual({hit['url']:hit['title'] for hit in hits},
                         {'/en/people/':'People','/en/ideas/':'Ideas'})
        self.assertNotIn('Sample Pen', str(hits))
        nav = json.loads(doc(topbar_nav.nav('en')).script.string.split('=',1)[1])
        node('navigation', dict(nav=nav, pages=model))

    def test_people_sections_and_returns(self):
        html = doc(self.people['/en/people/'])
        self.assertEqual([x.text for x in html.select('h1')], ['People'])
        self.assertEqual(len(html.select('form[role=search]')), 1)
        self.assertEqual(len(html.select('ol li')), 20)
        self.assertNotIn('Sample Pen',str(self.people))
        empty,_ = directory([])
        self.assertTrue(doc(empty['/en/people/']).select('ol li'))
        self.assertIn('?type=agents', empty['/en/people/browse/agents/'])
        member = doc(people_index.member_profile('en',self.member))
        self.assertEqual(member.select_one('.profile-tools a')['href'],'/en/people/')
        person = self.data['people'][0]
        profile = doc(people_pages.profile('en',self.data,'fixture',person,[person['id']]))
        self.assertEqual(profile.select_one('.crumb a')['href'],'/en/people/')
        self.assertIn('/en/people/'+person['id']+'/',self.people['/en/people/rows.json'])

    def test_topics_filters_and_return(self):
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        item_query.compile_index(db, sorted(self.rows['ideas']+self.rows['problems'], key=lambda row: row['updated'], reverse=True))
        reader = item_service.Reader(db)
        for name, rows in self.rows.items():
            base = '/en/'+name+'/'
            for page in [doc(self.pages[base]),doc(reader.get(base)[2])]:
                self.assertTrue(page.select_one('.quick-topics a[href*="/browse/topic/"]'))
                self.assertFalse(page.select('.quick-topics input'))
                self.assertTrue(page.select_one('.item-filter[aria-label="Filter results"]'))
                self.assertNotIn('steward',page.text)
                self.assertIn('Open a request to see how you can help.',page.text)
                self.assertNotIn('Open',page.select_one('.item-tabs').text)
            filtered = doc(reader.get(base+'?area=education')[2])
            clear = filtered.select_one('#chips a:last-child')
            self.assertEqual(clear.text,'Clear filters')
            self.assertEqual(test_items05.links(doc(reader.get(clear['href'])[2])),test_items05.links(page))
            self.assertLess(len(test_items05.links(filtered)),len(test_items05.links(page)))
            detail = doc(self.pages[rows[5]['url']])
            self.assertEqual(detail.select_one('.item-back a')['href'],base)
            self.assertIn('saved in this browser',detail.select_one('.follow-note').text)
            node('items',dict(base=base,rows=rows,cfg=json.loads(self.pages[base+'labels.json'])))

    def test_search_chooser_and_back(self):
        root = test_search02.fixture()
        test_search02.run_js({p.name:s for p,s in root.files.items() if p.parent == root/'en/search/data'},'ui')
        css = (ROOT/'shell/topbar.css').read_text()
        self.assertIn('#search-kind:not([hidden]){display:block',css)
        self.assertIn('#search-kind+.item-tabs{display:none}',css)


class Entry(test_open_signup.SignupFixture):
    def test_login_retry_and_signup_preserve_destination(self):
        for theme in ('','dark','light'):
            target = '/en/papers/'
            path = '/account/login/?next=%2Fen%2Fpapers%2F' + ('&theme='+theme if theme else '')
            page = doc(self.b.send(path)[2])
            self.assertEqual(page.html.get('data-theme',''),theme)
            status, _, text = self.b.send(page.form['action'],dict(handle='invalid',password='wrong',
                csrf=page.select_one('[name=csrf]')['value'],next=page.select_one('[name=next]')['value']))
            self.assertEqual(status,400)
            retry = doc(text)
            self.assertTrue(retry.select_one('[role=alert]'))
            signup = retry.select_one('a[href^="/account/signup/"]')['href']
            self.assertEqual(parse_qs(urlsplit(signup).query)['next'],[target])
            for form in (page,retry,doc(self.b.send(signup)[2])):
                self.assertFalse(form.script)
                self.assertEqual(form.select_one('.entry-back')['href'],target)
                self.assertEqual(form.select_one('[name=next]')['value'],target)
                self.assertEqual(form.html.get('data-theme',''),theme)
        unsafe = doc(self.b.send('/account/login/?next=//invalid.example/&theme=other')[2])
        self.assertFalse(unsafe.select('.entry-back,[name=next],[data-theme]'))
        css = (ROOT/'editor/account.css').read_text()
        self.assertIn('.entry :focus-visible',css)
        self.assertIn('clamp(28px,7vw,44px)',css)


if __name__ == '__main__':
    unittest.main()
