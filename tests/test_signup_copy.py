"""Offline checks for English account and paper access copy."""
import json
from pathlib import Path
import sys
import unittest

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import how_page
import vision_page


class SignupCopy(unittest.TestCase):
    def test_account_terms_reach_readers_and_text_copies(self):
        for name, builder in [('how-it-works', how_page), ('vision', vision_page)]:
            html = BeautifulSoup(builder.page(builder.config(), 'en'), 'html.parser')
            for text in (html.get_text(' ', strip=True), (ROOT / f'site/{name}.md').read_text()):
                with self.subTest(page=name):
                    self.assertIn('free account with a pen name', text)
                    self.assertIn('No email is needed', text)
                    limit = ('5 proposals in 24 hours. After that, the limit is 50'
                             if name == 'how-it-works' else '5 proposals, comments or replies per day in total')
                    self.assertIn('first week, you can send up to ' + limit, text)

    def test_how_matches_current_opening(self):
        config = json.loads((ROOT / 'editor/config.json').read_text())
        self.assertEqual(config['signup'], 'open')
        for key in ('open_copies', 'proposal_pages', 'proposal_rounds', 'error_pilot', 'following'):
            self.assertIs(config['features'][key], True)
        self.assertEqual(list(config['proposals']['papers']), ['Open science paper', 'WLF paper'])
        self.assertTrue(config['proposals']['wlf_text'])
        settings = yaml.safe_load((ROOT / 'site/chipin.yml').read_text())
        for key in ('note_kinds', 'open_writing'):
            self.assertEqual(settings[key]['live'], [])
        page = BeautifulSoup(how_page.page(how_page.config(), 'en'), 'html.parser')
        for text in (page.get_text(' ', strip=True), (ROOT / 'site/how-it-works.md').read_text()):
            for phrase in ('one private copy of the released Open science paper',
                           'first look at every proposal', 'same proposal number',
                           'Accepting a change does not publish it', 'Public discussion is closed',
                           'Private following lets you see updates', 'Report an error beside a paragraph',
                           'Search public pages, including lessons, questions and papers'):
                self.assertIn(phrase, text)
            self.assertNotRegex(text, r'/(?:home|tmp|Users|var|srv)/|file://|\b(?!GPT-6\b)[A-Z]+-\d+\b')

    def test_how_separates_reading_from_disabled_tools(self):
        cfg = how_page.config()
        html = BeautifulSoup(how_page.page(cfg, 'en'), 'html.parser')
        for text in (html.get_text(' ', strip=True), (ROOT / 'site/how-it-works.md').read_text()):
            public, rest = text.split('By invitation today', 1)
            disabled = rest.split('Built but switched off', 1)[1].split('The system, part by part', 1)[0]
            for phrase in ('Tree opens first', 'Story', 'starter task', 'saved copy',
                           'reference', 'figure'):
                self.assertIn(phrase, public)
            for phrase in ('logic map', 'AI review', 'LaTeX import and export', 'own AI agent',
                           'Git sync', 'data corrections', 'resources', 'permission',
                           'applications to become a reviewer', 'notifications'):
                self.assertIn(phrase, disabled)

    def test_paper_permissions_are_separate(self):
        design = how_page.config()['en']['design']
        self.assertIn('by invitation', design['flow']['access'])
        self.assertIn('private copy', next(p['text'] for p in design['flow']['parts'] if p['key'] == 'proposals'))
        for script in ('papers.js', 'paper-bar.js'):
            source = (ROOT / 'shell' / script).read_text()
            self.assertIn('private copy of an open paper and send a proposal', source)
            self.assertIn('Co-writing requires an invitation', source)
            self.assertNotIn('private copy requires an invitation', source)

    def test_no_blanket_restrictions(self):
        for name in ('about', 'contribute', 'landing', 'how-it-works', 'vision',
                     'map/features', 'map/graph', 'qa/qa/how-can-i-take-part'):
            data = yaml.safe_load((ROOT / f'site/{name}.yml').read_text())
            with self.subTest(name=name):
                self.assertNotRegex(str(data), r'(?i)writing is by invitation|sign-up is closed|there is no sign-up|writing and reporting errors require an invitation')


if __name__ == '__main__':
    unittest.main()
