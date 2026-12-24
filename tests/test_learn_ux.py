"""Offline Learn walk. Run python3 -B tests/test_learn_ux.py with Node on PATH."""
import html
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import learn_pages as learn
import people_pages as people
import site_search
import video_pages as video


def soup(markup):
    return BeautifulSoup(markup, 'html.parser')


def payload(markup):
    return json.loads(re.search(r'window.OSOS_LEARN=(.*?)</script>', markup)[1])


class Preview:
    """Intercept the static builders' output. No media, server, staging tree or separate project checkout."""

    def __init__(self):
        self.files = {}
        self.exists = os.path.exists

    def has(self, path):
        return str(path) in self.files if str(path).startswith('fixture/') else self.exists(path)

    def open(self, path, mode='r', **kwargs):
        path = str(path)
        if not path.startswith('fixture/'):
            assert mode == 'r'
            return io.StringIO(Path(path).read_text(encoding='utf-8'))
        files = self.files

        class Output(io.StringIO):
            def close(self):
                if not self.closed:
                    files[path] = self.getvalue()
                super().close()

        if mode == 'r' and path not in files:
            raise FileNotFoundError(path)
        return Output() if mode == 'w' else io.StringIO(files[path])

    def page(self, route):
        return self.files['fixture/en/' + route + '/index.html']

    def build(self):
        data, checks = learn.data()
        pages = {'wiki', 'wlf-explainer', *(p.stem for p in (ROOT/'site/wiki').glob('wiki-*.md'))}
        pages.update(learn.sub_of(step) for path in data['paths'] for step in path['steps'] if 'video' not in step)
        for sub in pages:
            src = learn.source_md(sub)
            title = sub.replace('-', ' ').title()
            if src:
                title = yaml.safe_load(Path(src).read_text().split('---', 2)[1]).get('title', title)
            text = html.escape(title)
            anchors = ''.join(f'<h2 id="{q["anchor"]}">Example</h2>' for q in checks.get(sub, []))
            self.files[f'fixture/en/{sub}/index.html'] = (
                f'<html lang="en" dir="ltr"><title>{text} · OSOS</title><body>'
                f'<main id="main"><h1>{text}</h1><article id="reading" data-diff="plain">{anchors}</article>'
                '<section id="connections"><h3 id="open-problems">Problems</h3><a href="/en/problems/example/">Problem</a></section></main></body></html>')
        self.files['fixture/en/case/wlf-propaganda/index.html'] = (ROOT/'shell/case.html').read_text()

        old_source = learn.source_of

        def source(step):
            if 'case' in step or 'project' in step:
                return 'fixture/study'
            return old_source(step)

        with patch.object(learn, 'open', self.open, create=True), patch.object(video, 'open', self.open, create=True), \
                patch.object(os.path, 'exists', self.has), patch.object(os.path, 'isfile', self.has), \
                patch.object(os, 'makedirs'), patch.object(shutil, 'copy'), patch.object(learn, 'source_of', source), \
                patch.object(video, 'git', return_value=''), patch.object(video.glob, 'glob', return_value=[]), \
                patch.object(learn.history_timeline, 'inject', return_value=0), patch.dict(os.environ, OSOS_CONTRIBUTION_METER=''):
            site = video.Site('fixture')
            site.vid = 'fixture/media'
            site.nodes['osos/I-034'] = {'kind': 'idea', 'title': 'A public idea', 'url': '/en/ideas/example/'}
            rows = []
            for v in site.d['videos']:
                script = video.read_script(ROOT / site.script_path(v['scripts']['en']))
                stem = v.get('stems', {}).get('en')
                if stem:
                    self.files[f'fixture/media/{stem}.mp4'] = ''
                with patch.object(site, 'frames', return_value=set()):
                    rows.append(site.page(v, 'en', {'en': script}))
            site.index(rows, 'en')
            self.files['fixture/api/videos.json'] = json.dumps({'videos': rows}, default=str)
            learn.build('fixture')
            before = self.page('wiki-peer-review')
            learn.build('fixture')
            assert self.page('wiki-peer-review') == before


class Learn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = Preview()
        cls.site.build()

    def test_directories_and_start(self):
        home = soup(self.site.page('learn'))
        self.assertEqual(len(home.select('#courses .lcard')), 4)
        self.assertEqual(home.select_one('.lbegin')['href'], '/en/what-is-science/?path=how-science-works')
        self.assertEqual(home.select_one('#courses .lcard')['href'], '/en/learn/how-science-works/')
        self.assertEqual([a['href'] for a in home.select('.lsections a')],
                         ['/en/learn/#courses', '/en/wiki/', '/en/people/#science', '/en/video/'])
        for slug in ['wiki', 'learn', 'video', 'learn/subject/physics', 'learn/level/everyone', 'learn/progress']:
            doc = soup(self.site.page(slug))
            self.assertEqual(len(doc.select('main h1')), 1)
            self.assertEqual(doc.html['dir'], 'ltr')
            self.assertEqual(doc.html['lang'], 'en')
            self.assertTrue(doc.select_one('a[href^="/en/learn/"]'))
            for a in doc.select('a[href^="#"]'):
                self.assertIsNotNone(doc.find(id=a['href'][1:]), a)
        for slug in ['learn', 'wiki']:
            doc = soup(self.site.page(slug))
            self.assertTrue(doc.select_one('form[action="/en/search/"] label[for=lq]'))
            self.assertTrue(doc.select_one('#lcount[role=status]'))
            self.assertTrue(doc.select_one('#lhits[hidden]'))
        self.assertIn('Not started', soup(self.site.page('learn/subject/physics')).get_text())

    def test_all_steps_and_direct_entry(self):
        for path in learn.data()[0]['paths']:
            course = soup(self.site.page('learn/'+path['id']))
            rows = course.select('.ladder li a')
            self.assertEqual(len(rows), len(path['steps']))
            self.assertEqual(rows[0]['href'], course.select_one('.lbegin')['href'])
            self.assertIn('not reviewed', course.select_one('.ol-ai').text)
            self.assertFalse(course.select('.lg-missing a'))
            for n, (link, raw) in enumerate(zip(rows, path['steps'])):
                sub = learn.sub_of(raw)
                self.assertEqual(link['href'], f'/en/{sub}/?path={path["id"]}')
                page = self.site.page(sub)
                doc = soup(page)
                self.assertEqual(len(doc.select('link[href="/assets/osos-learn.css"]')), 1, sub)
                self.assertEqual(len(doc.select('script[src="/assets/osos-learn.js"]')), 1, sub)
                self.assertTrue(doc.select_one(f'.ljoins a[href="{link["href"]}"]'), sub)
                self.assertFalse(doc.select('a[href^="/edit/"]'))
                data = payload(page)
                steps = next(p['steps'] for p in data['paths'] if p['id'] == path['id'])
                self.assertEqual(steps[n]['key'], data['key'])
                self.assertEqual([s['url'] for s in steps], [urlsplit(a['href']).path for a in rows])

    def test_topic_and_open_work(self):
        doc = soup(self.site.page('wiki-peer-review'))
        self.assertIn('Open problems', doc.select_one('a[href="#open-problems"]').text)
        self.assertTrue(doc.select_one('a[href="#connections"]'))
        self.assertIn('5 of 7', doc.select_one('.ljoins').text)
        self.assertIn('What open science is', doc.select_one('.ljoins').text)
        self.assertTrue(doc.select_one('.lg-gaps .lg-missing li'))
        for slug in ('learn', 'learn/what-open-science-is'):
            doc = soup(self.site.page(slug))
            if slug == 'learn':
                self.assertEqual([a['href'] for a in doc.select('main a[href^="/en/problems/"]')], ['/en/problems/'])
                self.assertFalse(doc.select('.lnoth'))
            else:
                self.assertTrue(doc.select_one('a[href="#open-problems"]'))
            self.assertTrue(doc.select_one('#open-problems a[href^="/en/problems/"]'))
            group = doc.select_one('[data-topic="what-open-science-is"]')
            self.assertIn('?path=what-open-science-is', group.select_one('ol a')['href'])
            self.assertEqual(len(group.select('li')), 5)
        self.assertIn('Self-check', soup(self.site.page('learn/how-science-works')).select_one('.ladder').text)
        self.assertNotIn('Self-check', soup(self.site.page('learn/how-propaganda-works')).select_one('.ladder').text)
        self.assertIn('1 of 2', learn.review_count('en', payload(self.site.page('learn'))['words'], [{}, {'reviewed': True}]))

    def test_science_and_source_links(self):
        d = people.pos.load()
        order = [p['id'] for p in d['people']]
        for p in d['people']:
            doc = soup(people.profile('en', d, 'fixture', p, order))
            self.assertEqual(doc.h1.get_text(), p['name']['en'])
            self.assertEqual(doc.select_one('.lead').text, p['added']['en'])
            self.assertEqual(doc.select_one('.crumb a')['href'], '/en/people/')
            self.assertIn('AI draft', doc.select_one('.lead + .pnote').get_text())
            self.assertTrue(doc.select_one('.pquick a[href="/en/learn/"]'))
            self.assertTrue(doc.select_one('#sources a[href^="https://"]'))
        self.assertIn('/en/learn/', people.timeline('en', d))

    def test_video_states_and_privacy(self):
        doc = soup(self.site.page('video'))
        groups = doc.select('.vp-group')
        self.assertEqual(len(groups), 3)
        self.assertIn('Watch now', groups[0].h2.text)
        self.assertEqual(len(groups[0].select('.vp-item')), 2)
        self.assertNotIn('withdrawn', groups[0].text)
        self.assertNotIn('not rendered', doc.text)
        self.assertIn('Script only', groups[-1].text)
        for a in doc.select('.vp-item h2 a'):
            page = soup(self.site.page(a['href'][4:-1]))
            self.assertFalse(site_search.UNSAFE.search(page.main.get_text(' ', strip=True)), a)
            self.assertTrue(page.select_one('#script .vp-narr'))
            if page.video:
                self.assertNotIn('captions', page.video['aria-label'])
            else:
                self.assertTrue(page.select_one('.vp-novideo'))
        self.assertEqual(len(soup(self.site.page('video/wlf-propaganda')).select('.ljoins a')), 2)

    def test_local_search_scope(self):
        home = payload(self.site.page('learn'))
        wiki = payload(self.site.page('wiki'))
        self.assertEqual(len(wiki['library']), len(list((ROOT/'site/wiki').glob('wiki-*.md'))))
        self.assertTrue(all(r['kind'] == 'Wiki' for r in wiki['library']))
        self.assertEqual(sum(r['kind']=='People of science' for r in home['library']), len(people.pos.load()['people']))
        self.assertEqual(sum(r['kind']=='Video' for r in home['library']), 2)
        hidden = [{'id':'hidden', 'name':{'en':'Canary'}, **x} for x in
                  [{'private':True}, {'visibility':'private'}, {'listed':False}, {'status':'withdrawn'}]]
        with patch.object(people.pos, 'load', return_value={'people': hidden}):
            self.assertEqual(learn.library('en', dict(guide={'words':{'en':home['words']}}, films={}, wiki_titles={})), [])

    def test_handlers(self):
        node = os.environ.get('NODE') or shutil.which('node')
        if not node:
            self.skipTest('Set NODE to run the offline browser handlers')
        data = {slug:payload(self.site.page(slug)) for slug in
                ('learn', 'wiki', 'video/wlf-propaganda', 'what-is-science', 'case/wlf-propaganda')}
        subprocess.run([node, 'tests/learn_ux.cjs'], cwd=ROOT, input=json.dumps(data), text=True, check=True,
                       env=dict(os.environ, TEST_BRAND=learn.brand.EN))


if __name__ == '__main__':
    unittest.main()
