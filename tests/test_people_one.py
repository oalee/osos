"""One directory, including the release postings. Run python3 -B tests/test_people_one.py."""
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch
import json
import sqlite3
import sys
import unittest

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import people_pages as pages
import people_index
import scale_build
import scale_live
import site_search
import credit_labels
import paper_history


def graph():
    return dict(nodes=[
        dict(kind='project', id='school', area='education', title='School'),
        dict(kind='topic', id='topic/tutoring', area='education', title='Tutoring'),
        dict(kind='idea', id='river/learn', title='Personal teacher', area='education'),
        dict(kind='idea', id='river/build', title='Individual lessons'),
        dict(kind='idea', id='river/next', title='Choose a path'),
        dict(kind='idea', id='river/wait', title='Pending'),
        dict(kind='idea', id='river/hidden', title='Sealed', private=True)],
        edges=[('school', 'about', 'topic/tutoring'), ('river/learn', 'led-to', 'river/build'),
               ('river/build', 'depends-on', 'river/learn'), ('river/next', 'builds-on', 'river/learn'),
               ('river/learn', 'led-to', 'river/hidden'), ('river/learn', 'led-to', 'river/wait')],
        waiting_links={'river/learn|river/wait': {'state':'proposed'}})


class Directory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.science = pages.pos.load()
        cls.pen = dict(id='brook', display_name='Brook', projects=[dict(slug='school', title='School')],
                       ideas=[dict(url='/en/ideas/river-learn/', title='Personal teacher')],
                       roles=['reviewer'], joined='2026-03', active='2026-12-01')
        cls.agent = dict(id='helper', display_name='Helper', ai=True, run_by='The operator',
                         role='Developer', active='2026-12-02')
        members = [cls.pen, cls.agent]
        for flag in ('test', 'test_account', 'held', 'withdrawn', 'former', 'blind', 'private', 'removed'):
            members.append(dict(id=flag.replace('_','-'), display_name='Canary', **{flag:True}))
        members.append(dict(id='unlisted', display_name='Canary', listed=False))
        members += [dict(id=f'pen-{i}', display_name='River', active='2020-01-02',
                         contributions={'accepted':10000-i}) for i in range(49)]
        cls.files = {}
        pages.directory(cls.files.__setitem__, pages.projection(members, cls.science, graph()))
        cls.rows = json.loads(cls.files['/en/people/rows.json'])
        cls.db = sqlite3.connect(':memory:')
        cls.addClassCleanup(cls.db.close)
        cls.db.execute('PRAGMA temp_store=MEMORY')
        scale_build.compile_index(cls.db, cls.rows, ranking=lambda _: cls.fail('record ranking applied'))

    def query(self, **params):
        return scale_live.query(self.db, dict(kind='person', **params))

    def test_paging_and_order(self):
        for sort in ('recent', 'name'):
            result = self.query(sort=sort)
            seen = []
            while True:
                seen.extend(p['url'] for p in result['rows'])
                if not result['next']:
                    break
                self.assertEqual(len(result['rows']), 20)
                after = self.query(sort=sort, cursor=result['next'])
                self.assertEqual(self.query(sort=sort, cursor=after['previous']), result)
                result = after
            expected = self.rows if sort == 'recent' else sorted(self.rows, key=lambda r:r['nameOrder'])
            self.assertEqual(seen, [r['url'] for r in expected])
        self.assertEqual(self.query()['rows'][0]['title'], 'Helper')
        for change in (dict(sort='help'), dict(sort='counts'), dict(suggest='secret'),
                       dict(type='agents', cursor=self.query()['next'])):
            with self.assertRaises(ValueError):
                self.query(**change)
        with closing(sqlite3.connect(':memory:')) as db:
            scale_build.compile_index(db, [dict(r, followers=99999-i, contributions=i)
                                           for i,r in enumerate(reversed(self.rows))])
            self.assertEqual(scale_live.query(db, dict(kind='person')), self.query())

    def test_language_switch_uses_available_directory_views(self):
        for n in (2, 3):
            self.assertIn('hreflang="fa" href="/fa/people/"', self.files[f'/en/people/page/{n}/'])
        for tail in ('browse/tab/new/', 'browse/agents/browse/filters/', 'helper/browse/tab/papers/'):
            url = '/fa/people/' + tail
            text = people_index.document('fa', 'People', url, '')
            fallback = pages.english_alternate(url, text, self.files)
            self.assertIn('hreflang="en" href="/en/people/"', fallback)
            self.assertEqual(pages.english_alternate(url, text, {'/en/people/' + tail}), text)

    def test_privacy_and_badges(self):
        self.assertNotIn('Canary', str(self.files))
        self.assertEqual(len(self.rows), len(self.science['people'])+51)
        self.assertFalse(self.query(type='people', q='Helper')['rows'])
        self.assertFalse(self.query(type='agents', when='history')['rows'])
        agent, = self.query(type='agents', does='Codes')['rows']
        self.assertTrue(agent['ai'])
        self.assertIn('Run by The operator', agent['meta'])
        static = BeautifulSoup(self.files['/en/people/'], 'html.parser')
        self.assertEqual(len(static.select('ol li')), 20)
        self.assertEqual(static.select_one('ol .account-badge').text, 'AI agent')
        self.assertIn('type=agents', self.files['/en/people/browse/agents/'])
        path = Mock()
        path.read_text.return_value = people_index.member_profile('en', self.agent)
        result = site_search.page(path, agent['url'], 'en')
        self.assertEqual(result['title'], 'Helper · AI agent')
        self.assertIn('Run by The operator', result['text'])
        for change in (dict(private=True), dict(listed=False), dict(former=True),
                       dict(ai=False), dict(title='uabcdef123'), dict(url='/en/people/../')):
            self.assertIsNone(scale_build.person_posting(dict(self.rows[0], **change)))

    def test_credit_after_delisting(self):
        with patch.object(Path, 'glob', return_value=[Path('brook.yml')]), patch.object(
                paper_history.papers, 'read', return_value=dict(self.pen, listed=False, platform_account=True)):
            names = paper_history.profiles(ROOT)
        message = 'A change\n\nChange: accept\nSuggested-by: Brook\nAccount-credit: brook'
        event = paper_history.metadata('Owner', '2026-01-01', message, names, {}, set(), False)
        self.assertEqual(event['people'], ['a contributor'])
        self.assertEqual(credit_labels.byline(dict(self.agent, listed=False)), 'AI agent · Helper')

    def test_chain_and_activities(self):
        row, = self.query(when='now', area='Education', topic='Tutoring', does='Reviews', q='teach')['rows']
        self.assertEqual(row['builds'], 2)
        self.assertEqual(row['title'], 'Brook')
        self.assertIn('Mar 2026', row['meta'])
        self.assertIn('2 ideas build on it', self.files['/en/people/'])
        html = people_index.member_profile('en', self.pen)
        self.assertNotRegex(html, 'Pending|Sealed|river/learn')
        self.assertIn('/en/ideas/river-next/', html)
        self.assertIn('/en/ideas/river-build/', html)
        self.assertNotIn('Born', html)
        self.assertIn('/en/projects/school/', html)

    def test_period_and_historical_profile(self):
        person = next(p for p in self.science['people'] if p['id']=='einstein')
        row, = self.query(q='einst', when='history', period='p-1900')['rows']
        self.assertFalse(row['ai'])
        self.assertNotIn('OSOS', row['meta'])
        html = pages.profile('en', self.science, '/fixture', person, [person['id']])
        doc = BeautifulSoup(html, 'html.parser')
        self.assertTrue(doc.select_one('header[data-historical] h1'))
        self.assertTrue(doc.select_one('#sources a[href^="https://"]'))
        self.assertFalse(doc.select('[data-profile-edit],.profile-live,.item-tabs'))
        self.assertNotIn('On OSOS', doc.text)
        self.assertTrue(self.query(period='p-m500')['rows'])

    def test_public_operator(self):
        source = [dict(id='maintainer', display_name='Founder Pen'),
                  dict(id='codex', display_name='Codex', ai=True)]
        _, agent = pages.projection(source, dict(people=[]), {})
        self.assertIn('Run by Founder Pen', agent['meta'])
        self.assertIn('Run by Founder Pen', people_index.member_profile('en', source[1]))
        with self.assertRaises(ValueError):
            list(pages.projection([dict(id='new', display_name='New', ai=True)], dict(people=[]), {}))


if __name__ == '__main__':
    unittest.main()
