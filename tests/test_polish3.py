"""Offline public identity and profile checks."""
from pathlib import Path
import subprocess
import sys
import unittest

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import about_page
import paper_history
import people_index


class PublicProfile(unittest.TestCase):
    def test_founder(self):
        person = yaml.safe_load((ROOT / 'site/people/maintainer.yml').read_text())
        name = person['display_name']
        self.assertEqual(name, 'Jolly Ocelot')
        self.assertTrue(person['pseudonym'])
        words = yaml.safe_load((ROOT / 'site/about.yml').read_text())['en']
        page = BeautifulSoup(about_page.page(words, 'en'), 'html.parser')
        self.assertEqual(page.select_one('a[href="/en/people/maintainer/"]').text, name)
        self.assertEqual(paper_history.profiles(ROOT)['osos maintainer'], name)
        mapped = subprocess.check_output(
            ['git', 'check-mailmap', 'OSOS maintainer <maintainer@osos.local>'], cwd=ROOT, text=True)
        self.assertEqual(mapped.split(' <')[0], name)

    def test_empty_counts(self):
        person = dict(id='sample', display_name='Example', projects=[dict(slug='sample', title='Sample')])
        for total, expected in [(0, ''), (1, '1 accepted change'), (2, '2 accepted changes')]:
            person['contributions'] = dict(accepted=total)
            row = next(people_index.directory_rows([person], 'en', people_index.labels('en')))
            self.assertEqual(row['count'], expected)
        pages = {}
        people_index.member_profile('en', person, pages.__setitem__)
        page = BeautifulSoup(pages['/en/people/sample/'], 'html.parser')
        self.assertEqual(page.select_one('[data-tab="accepted"]').text, 'Accepted changes')
        self.assertIn('1', page.select_one('[data-tab="projects"]').text)


if __name__ == '__main__':
    unittest.main()
