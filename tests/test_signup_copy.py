"""Offline checks for English account and paper access copy."""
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
                    self.assertIn('first week, you can send up to 5 proposals, comments or replies per day in total', text)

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
