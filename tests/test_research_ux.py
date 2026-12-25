"""Offline project and problem pages. Run python3 -B tests/test_research_ux.py."""
from pathlib import Path
import io
import json
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import doors
import problems
import project_pages as pp
import study_html
import variant_data
import test_uxfix03 as reader

STUDY = 'wlf-propaganda'
PAPER = 'open-science-civic-tech'


def soup(page):
    return BeautifulSoup(page, 'html.parser')


class Research(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(doors, 'git_log', return_value=(0, None, None)), patch.object(doors, 'exists', return_value=True):
            cls.entries = doors.build('/fixture')['projects']
        cls.rows, cls.titles, _ = pp.build_rows(doors=cls.entries)
        cls.projects = {r['s']: r for r in cls.rows if r['k'] == 'project'}
        cls.lead = pp.lead_card(cls.rows)

    def home(self, slug):
        return pp.home_body(slug, self.entries[slug], self.entries, '/fixture', self.projects[slug])

    def test_every_project_uses_the_same_fields(self):
        for slug, r in self.projects.items():
            with self.subTest(slug=slug):
                doc = soup(self.home(slug))
                self.assertEqual(len(doc.find_all('h1')), 1)
                header = doc.select_one('header.project-summary')
                self.assertEqual(header.h1.text, r['t'])
                self.assertTrue(header.select_one('.project-question').text.endswith('?'))
                self.assertIn(r['q'].lower(), r['y'])
                fields = [x.text for x in header.select('dt')]
                order = ['Status', 'People', 'Help needed', 'Papers', 'Problems', 'Repository']
                self.assertEqual(fields, [f for f in order if f in fields])
                self.assertEqual(fields[0], 'Status')
                self.assertEqual('Papers' in fields, bool(r.get('paper')))
                self.assertEqual('Problems' in fields, bool(r['problems']))
                self.assertLessEqual(len(header.select('.summary-help a')), 1)
                self.assertNotRegex(doc.text, 'No public credits|No paper listed|No problem linked|No current request|Not yet:')
                self.assertTrue(all(x.text.strip() for x in header.select('dd')))
                self.assertTrue(header.select_one('.summary-repo a[href^="/git/"]'))
                self.assertNotRegex(header.text, r'\b[A-Z]+-\d+|/home/|/tmp/|localhost|127\.0\.0\.1|requirement/')
                for a in header.select('a[href^="#"]'):
                    self.assertTrue(doc.find(id=a['href'][1:]))
        self.assertNotIn('People', soup(self.home('taiwan-join')).header.text)
        self.assertNotIn('Papers', soup(self.home('taiwan-join')).header.text)
        self.assertIn('The ladder on the landing page', self.home('levels-of-depth'))
        self.assertEqual(pp.state_of('done', False, [], False), 'Done')

    def test_public_roles_and_blind_review(self):
        people = [dict(id='pen', name='A < B', role='Researcher'), dict(id='two', name='Coauthor'),
                  dict(id='hidden-item', name=None)]
        entry = dict(self.entries[PAPER], who=people)
        header = soup(pp.overview(self.projects[PAPER], entry))
        self.assertEqual([a.text for a in header.select('.summary-people a')], ['A < B', 'Coauthor'])
        self.assertNotIn('hidden-item', str(header))
        entry['blind'] = True
        blind = pp.overview(self.projects[PAPER], entry)
        self.assertIn('Hidden during blind review', blind)
        self.assertNotRegex(blind, 'Coauthor|/people/|/git/|/papers/')
        row = dict(self.projects[PAPER], by='Hidden', bu='/private/')
        pp.project_details(PAPER, {}, {}, {}, entry, row)
        self.assertFalse(row['by'] or row['bu'] or row['src'])

    def test_finished_study_open_revision_and_no_editing(self):
        write = next(d for d in self.entries[STUDY]['doors'] if d['id'] == 'write')
        self.assertEqual(write['state'], 'grey')
        self.assertNotIn('url', write)
        chapter = dict(n=1, title='Introduction', state='as_converted', page='wlf-paper-1-introduction')
        hidden = dict(chapter, n=2, title='Appendices', page='withheld', linked=False)
        fixture = {'paper': {'chapters': [chapter, hidden]}, 'journey': {}}
        with patch.object(pp.study, 'load', return_value=fixture), patch.multiple(
                study_html, **{name: (lambda *args: '') for name in
                               ('journey', 'dataset', 'pipeline', 'runs', 'explained', 'checks', 'money', 'sources')},
                findings=lambda *args: '<section id="answer"></section>',
                help_=lambda *args: '<section id="help"></section>'):
            doc = soup(self.home(STUDY))
        self.assertTrue(doc.find('a', href='/en/wlf-paper-1-introduction/'))
        self.assertFalse(doc.find('a', href='/en/withheld/'))
        self.assertNotIn('/edit/', (ROOT/'shell/case.js').read_text())
        self.assertEqual(len(doc.find_all('h1')), 1)
        self.assertIn('Initial study finished', doc.header.text)
        self.assertIn('Paper under revision', doc.header.text)
        for url in ('#help', '#answer', '/en/wlf-paper/', '/en/case/wlf-propaganda/'):
            self.assertTrue(doc.header.find('a', href=url), url)
        self.assertFalse(doc.select('a[href*="/edit/"]'))
        self.assertTrue(doc.select_one('#help'))
        self.assertTrue(doc.select_one('#answer'))

    def test_project_list_and_overview_agree_for_every_project(self):
        import idea_map
        from scale_places import subjects
        errors = []
        graph = idea_map.placement_graph(idea_map.load_graph(), errors)
        self.assertFalse(errors)
        self.assertEqual(set(self.projects), {k for k, v in graph.items() if v['kind']=='project'})
        for slug, row in self.projects.items():
            with self.subTest(slug=slug):
                direct, _ = subjects(graph, graph, slug)
                expected = {'/en/problems/'+ref.split('/')[1]+'/':graph[ref]['title']
                            for ref in direct if ref.startswith('problem/')}
                nav = pp.tabs(slug, '/git/osos/' + slug, '/git/osos/' + slug + '/commits/branch/main')
                header = soup(pp.home_body(slug, self.entries[slug], self.entries,
                                           '/fixture', row, nav)).select_one('.project-summary')
                card = soup(pp.card_html(row, pp.STR['en']))
                for doc, selector in [(header,'.summary-problems a'),(card,'.pc-ans')]:
                    links = doc.select(selector)
                    self.assertEqual(len(links), len(expected))
                    self.assertEqual({a['href']:a.text for a in links}, expected)
                self.assertEqual(len(header.select('.summary-help a')), 1)
        self.assertEqual(len(self.projects['osos']['problems']), 2)
        self.assertNotIn('P-005', pp.ladder.inline('It matters ([P-005](../../decisions.md#p-005)).'))

    def test_bidirectional_links_only_for_registered_problems(self):
        ds = [d for _, d in problems.problems()]
        with patch.object(problems, 'messages', return_value=[]):
            graph = problems.graph()
            for d in ds:
                doc = soup(problems.page(d, *graph, self.rows, ds))
                url = f'/en/problems/{d["id"]}/'
                expected = {r['u'] for r in self.projects.values() if r['s']==d.get('case')
                            or url in {x['url'] for x in r['problems']}}
                for selector in ('.problem-projects a', '#results .pc-t a'):
                    self.assertEqual({a['href'] for a in doc.select(selector)}, expected)
        self.assertGreaterEqual(len(self.projects[STUDY]['problems']), 2)

    def test_all_static_views_filter_individual_matches(self):
        for group in pp.GROUPS:
            for need in ('',) + pp.NEEDS_KINDS:
                page = soup(pp.index_page(self.rows, self.lead, group, need, ptitle=self.titles))
                self.assertEqual(page.select_one('.pj-sw [aria-current]')['data-g'], group)
                self.assertEqual(page.select_one('.pj-chips [aria-current]')['data-n'], need)
                found = {a['href'] for a in page.select('#pj-groups a[href^="/en/projects/"]')}
                expected = {r['u'] for r in self.projects.values() if not need or any(n['k'] == need for n in r['n'])}
                self.assertEqual(found, expected, (group, need))
                self.assertEqual(len(page.select('#pl-h')), int(self.projects[STUDY]['u'] in expected))
                if group == 'problem':
                    self.assertFalse(page.select('.pg-parts'))
                    for a in page.select('.pgrp > h2 a'):
                        self.assertTrue(a['href'].startswith('/en/problems/'))
        self.assertIn('check', [n['k'] for n in self.projects[STUDY]['n']])
        self.assertIn('funding', [n['k'] for n in self.projects['human-knowledge-tree']['n']])
        self.assertNotIn('funding', [n['k'] for n in self.projects['explaining-propaganda']['n']])

    def test_late_paper_build_preserves_summary_and_question_links(self):
        f = reader.Reader()
        f.setUp()
        original = reader.papers.page
        def page(dist, url, title, contents):
            if url.startswith('/en/projects/') and url != '/en/projects/':
                contents = self.home(url.strip('/').split('/')[-1])
            original(dist, url, title, contents)
        with patch.object(reader.papers, 'page', side_effect=page):
            api = f.build_papers()
        for slug, record in api['papers'].items():
            doc = f.dist.html(record['project'])
            self.assertEqual(len(doc.select('header.project-summary')), 1)
            self.assertTrue(doc.header.find('a', href=record['url']))
            self.assertTrue(doc.header.find('a', href=record['url']+'#research-questions'))
            self.assertTrue(doc.select_one('.project-summary + nav'))
            self.assertTrue(doc.find('a', href=record['code_url']))
            self.assertTrue(f.dist.html(record['url']).select_one('#research-questions'))

    def test_cases_link_to_their_own_project_without_scripts(self):
        cases = [dict(project=slug, question='Which evidence?', parts=[])
                 for slug in (STUDY, 'taiwan-digital-democracy')]
        output = {}

        class Capture(io.StringIO):
            def close(self):
                output[self.name] = self.getvalue()
                super().close()

        def fixture(path, mode='r', **kwargs):
            if path == '/fixture/en/_app/content.json':
                return io.StringIO(json.dumps(dict(cases=cases, items=[])))
            if mode == 'w':
                self.assertTrue(path.startswith('/fixture/'))
                file = Capture()
                file.name = path
                return file
            return open(path, mode, **kwargs)

        with patch.object(variant_data, 'open', fixture, create=True), patch.object(variant_data.os, 'makedirs'):
            variant_data.write_case_pages('/fixture')
        for slug in ('', STUDY+'/', 'taiwan-digital-democracy/'):
            doc = soup(output[f'/fixture/en/case/{slug}index.html'])
            self.assertEqual(doc.noscript.a['href'], '/en/projects/'+slug)

    @unittest.skipUnless(shutil.which('node'), 'requires Node for interaction test')
    def test_search_respects_active_request(self):
        subprocess.run(['node', 'tests/research_ux.cjs'], cwd=ROOT, check=True, text=True,
                       input=json.dumps(self.rows))


if __name__ == '__main__':
    unittest.main()
