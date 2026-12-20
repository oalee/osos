"""English first-visit regressions. Run python3 -B tests/test_ux_review_2.py offline."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from items_fixture import generate
import items_index
import doors
import project_pages
import contribute_page
import test_search02
import time_view

SLUG = 'open-science-civic-tech'


def parse(html):
    return BeautifulSoup(html, 'html.parser')


def paper_config():
    return dict(signup='open', features=dict(open_copies=True), roots=[dict(label='Paper')],
                proposals=dict(allow=['Paper'], papers=dict(Paper=dict(
                    slug=SLUG, doc='paper.md', released_version=2))))


class FirstVisit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.words = contribute_page.read('contribute.yml')

    def guide(self, config, selected=None):
        with patch.dict(os.environ, OSOS_SIGNUP=config['signup']), \
                patch.object(contribute_page.door, 'enabled', return_value=False):
            return parse(contribute_page.page(self.words, 'en', 7, True, True,
                                              editor=config, selected=selected))

    def test_paper_route_before_closed_choices(self):
        guide = self.guide(paper_config())
        fix = self.guide(paper_config(), 'fix')
        for area in (guide.select_one('#participation'), guide.select_one('#sheet-fix'), fix.main):
            self.assertEqual(area.select_one('.paper-copy')['href'], f'/en/papers/{SLUG}/#paper-bar')
        link = urlsplit(fix.select_one('.paper-copy')['href'])
        paper = f'<div id="paper-bar" data-paper="{SLUG}"></div>'
        page = parse(contribute_page.paper_workspace.copy_links(paper, SLUG, 'en'))
        account = urlsplit(page.find(id=link.fragment).select_one('a[data-copy]')['href'])
        self.assertEqual(account.path, '/account/')
        self.assertEqual(parse_qs(account.query)['next'], [f'/edit/?do=copy&paper={SLUG}&lang=en'])
        self.assertEqual(fix.select_one('.choices'), guide.select_one('#sheet-fix .choices'))
        self.assertTrue(all(x['data-state'] == 'off' for x in fix.select('[data-action]')))
        self.assertFalse(guide.select('[data-paper=wlf-propaganda] .paper-copy'))
        self.assertNotIn('/edit/', str(guide.select_one('#participation')))

    def test_private_or_ineligible_papers_never_advertised(self):
        for change in (dict(features={}), dict(signup='invite'), dict(blind_roots=['Paper']),
                       dict(private_roots=['Paper']), dict(roots=[])):
            self.assertFalse(self.guide(dict(paper_config(), **change)).select('.paper-copy'))
        for change in (dict(released_version=0), dict(wlf_text=True), dict(slug='wlf-propaganda')):
            cfg = paper_config()
            cfg['proposals']['papers']['Paper'].update(change)
            self.assertFalse(self.guide(cfg, 'fix').select('.paper-copy'))

    def test_answer_precedes_tools_and_owns_title(self):
        template = (ROOT / 'reader/src/components/QuestionPage.astro').read_text()
        self.assertLess(template.index('id="short-h"'), template.index('id="question-tools"'))
        self.assertLess(template.index('id="question-tools"'), template.index('id="full-answer"'))
        self.assertIn('data-return={T.backToResults}', template)
        row = next(generate(1, 'question'))
        row.update(state='active', needs=['check'])
        detail = dict(people=[], original=row['title'], body='', links=[], proposed=[], days=[], record={})
        source = f'''<html lang="en" dir="ltr"><head></head><body><main>
          <span class="item-back"><a href="/en/questions/">Questions</a></span>
          <h1>{row["title"]}</h1><p>AI draft</p><button data-len="short">Short</button>
          <section class="shortans"><p>{row["summary"]}</p><a href="#feedback">This was not clear</a></section>
          <div id="question-tools"></div><section id="full-answer">Long answer</section>
          <article id="claim-one">Evidence</article></main></body></html>'''
        with patch.object(items_index, 'live_kinds', return_value=()):
            page = items_index.item_page(Path('fixture'), row, detail, 'en', source)
            clean = re.sub(r'<!--items-->.*?<!--/items-->', '', page, flags=re.S)
            self.assertEqual(clean, source)
            doc = parse(page)
        self.assertEqual(doc.main.text.count(row['summary']), 1)
        self.assertEqual(doc.main.text.count('This was not clear'), 1)
        self.assertEqual([x.text for x in doc.select('h1,h2') if x.text == row['title']], [row['title']])
        self.assertLess(doc.main.text.index(row['summary']), doc.main.text.index('Follow'))
        for selector in ('.item-back a', '[data-len]', '#full-answer', '#claim-one',
                         '#question-tools [data-follow]', '#needs', '.item-parts', '.part a[href*="/area/"]'):
            self.assertTrue(doc.select_one(selector), selector)
        self.assertIn('example (AI)', doc.text)

    def test_test_profiles_are_absent_from_projects(self):
        test = dict(id='sample', display_name='Sample', role='Contributor (test account)',
                    test=True, projects=[dict(slug=SLUG)])
        with patch.object(doors, 'git_log', return_value=(0, None, None)), \
                patch.object(doors, 'exists', return_value=True), \
                patch.object(doors, 'jload', return_value=dict(people=[test])):
            entry = doors.build('/fixture')['projects'][SLUG]
        row = dict(src='', problems=[], n=[], st='In progress', f='research', q='Why?')
        def people():
            return parse(project_pages.overview(row, entry)).select_one('.summary-people')

        profiles = {'sample': ('Sample', '/example/')}
        self.assertEqual(project_pages.who_of(profiles, entry), (None, None))
        self.assertIn('No public credits', people().text)
        self.assertEqual(entry['who'], [])
        entry['who'].append(dict(id='sample', name='Sample', test=True))
        self.assertNotIn('Sample', str(people()))
        entry['who'].append(dict(id='river', name='River', role='Author'))
        self.assertEqual(project_pages.who_of(profiles, entry), ('River', None))
        self.assertIn('River', people().select_one('dd > a').text)
        entry['blind'] = True
        self.assertFalse(people().select('a,details'))
        self.assertEqual(project_pages.who_of(profiles, entry), (None, None))

    def test_search_during_typing(self):
        site = test_search02.fixture()
        test_search02.run_js({p.name: s for p, s in site.files.items() if p.parent == site/'en/search/data'}, 'ui')

    def test_story_all_dates(self):
        node = os.environ.get('NODE') or shutil.which('node')
        if not node:
            self.skipTest('Set NODE for the offline timeline fixture')
        data = time_view.load()
        with patch.dict(os.environ, OSOS_TIME_STORY='1', OSOS_TIME_VIEW='1'):
            story = parse(time_view.page(data, 'en', design='story'))
        self.assertEqual(story.select_one('.ts-dates')['href'], '/en/science-through-time/design/lanes/#list')
        lanes = parse(time_view.page(data, 'en'))
        self.assertTrue(lanes.select_one('#list .tv-era'))
        subprocess.run([node, ROOT/'tests/time_view.cjs'], text=True, check=True,
                       input=json.dumps({'data':json.loads(lanes.find(id='tv-data').string)}))


if __name__ == '__main__':
    unittest.main()
