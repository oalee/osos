"""Public newcomer paths. Run python3 -B tests/test_site_ux.py with Node on PATH."""
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import landing_home
import learn_pages
import project_pages
import topbar_nav
import versions_compare
import versions_history as history
import versions_page as versions
import vision_page


def soup(html):
    return BeautifulSoup(html, 'html.parser')


def navigation(doc):
    return json.loads(doc.find('script', string=lambda s: s and s.startswith('window.OSOS_NAV='))
                      .string.split('=', 1)[1])


class PublicSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.words = versions.L.words()
        cls.pages = [soup(versions.render('en', cls.words, [], [])),
                     soup(versions_compare.render('en', cls.words, versions.CSS))]
        cls.nav = navigation(soup(topbar_nav.nav('en')))

    def test_versions_use_the_same_destinations_and_fallbacks(self):
        self.assertEqual([x['label'] for x in self.nav['doors']],
                         ['Learn', 'Research', 'Papers', 'Ideas', 'Problems', 'People', 'About'])
        self.assertEqual(self.nav['contribute']['target'], '/en/contribute/')
        for page in self.pages:
            with self.subTest(page=page.title.text):
                self.assertEqual(navigation(page), self.nav)
                self.assertEqual(len(page.select('script[src="/assets/osos-topbar.js"][defer]')), 1)
                self.assertTrue(page.select_one('noscript a[href="/account/"]'))
                self.assertTrue(page.select_one('noscript a[href="/en/search/"]'))
                self.assertEqual((page.html['lang'], page.html['dir']), ('en', 'ltr'))
                self.assertEqual(len(page.select('main h1.ol-h1')), 1)

    def test_both_version_views_respect_manual_theme(self):
        for page in self.pages:
            # The theme preamble (first style) sets the dark canvas colour before paint; the rest is the page sheet.
            sheets = [x.string or '' for x in page.select('style')]
            self.assertIn('html[data-theme=dark]{color-scheme:dark;', sheets[0])
            css = ''.join(sheets[1:])
            self.assertIn('background:var(--ob-bg)', css)
            self.assertIn('color:var(--ob-text)', css)
            self.assertIn('color:var(--ol-accent-ink)', css)
            self.assertNotIn('prefers-color-scheme', css)
            self.assertNotRegex(css, r'#[0-9a-fA-F]{3,8}\b')
            self.assertTrue(page.select_one('link[href="/assets/osos-topbar.css"]'))
        self.assertTrue(self.pages[1].select_one('a[href="/versions/"]'))
        self.assertTrue(self.pages[0].select_one('a[href="#p-site"]'))
        self.assertTrue(self.pages[0].find(id='p-site'))

    def test_search_highlights_follow_the_theme_in_both_views(self):
        sheet = (ROOT / 'shell/topbar.css').read_text()
        rule = sheet.split('#osos-bar .ob-results mark,#all-results mark{', 1)[1].split('}', 1)[0]
        self.assertIn('color:var(--ol-accent-ink)', rule)
        self.assertIn('background:var(--ol-accent)', rule)

    def test_snapshot_text_stays_filtered_in_json_and_html(self):
        data = dict(name='example', date='2026-12-19', created=1, keep=True,
                    message='PrivateExample: keep out', note='ITEMS-05: Improve /home/example/file lists')
        with (patch.object(history, 'privacy_words', return_value=['privateexample']),
              patch.object(versions.os, 'listdir', return_value=['example.json']),
              patch.object(versions.os.path, 'isdir', return_value=False),
              patch('builtins.open', return_value=io.StringIO(json.dumps(data)))):
            rows = versions.snapshots('/fixture')
        markup = versions.whole_site(rows, self.words, 'en')
        self.assertNotRegex(json.dumps(rows) + markup, r'PrivateExample|ITEMS-05|/home/|build_version')
        self.assertIn('Improve lists', markup)
        self.assertIn(self.words['history']['small_change']['en'], markup)
        self.assertFalse(soup(markup).select('button[data-v]'))

    def test_history_task_labels_and_local_paths(self):
        self.assertEqual(history.plain('TIME-DATA-02: A11Y-01: Improve COVID-19 links', []),
                         'Improve COVID-19 links')
        self.assertEqual(history.plain('SEC-OPEN: REVIEW-W1: G5-G9 improve links (tools/check.py)', []),
                         'Improve links')
        self.assertEqual(history.plain('CC BY-SA, CC0 and ISCED-F', []), 'CC BY-SA, CC0 and ISCED-F')
        self.assertEqual(history.plain('Check /tmp/sample /srv/example ~/work /Users/test/index links', []),
                         'Check links')

    def test_build_filter_uses_storage_and_keeps_all_links_without_scripts(self):
        rows = [dict(name=name, date='2026-12-20', message='Updated', stored=stored, keep=keep)
                for name, stored, keep in [('today', True, False), ('old', False, True)]]
        page = soup(versions.whole_site(rows, self.words, 'en'))
        self.assertEqual(page.select_one('li:not(.every) button')['data-v'], 'today')
        self.assertTrue(page.select_one('li.every .off'))
        self.assertFalse(page.select('#sitelist li[hidden]'))
        self.assertTrue(page.select_one('#every[hidden][aria-controls="sitelist"]'))
        self.assertTrue(page.select_one('a#today[href="/en/"]'))

    def test_vision_reaches_the_existing_open_science_section(self):
        source = soup(vision_page.page(vision_page.config(), 'en'))
        url = source.select_one('a[href^="/en/#open-science"]')['href']
        data = yaml.safe_load((ROOT / 'site/landing.yml').read_text())
        cfg = dict(data['home'], _langs=['en'], provenance=data['home_provenance'])
        home = soup(landing_home.page(cfg, 'en', '<video></video>', None, {}))
        section, = home.find_all(id=url.split('#')[1])
        self.assertEqual(section.h2['id'], 'h-open')
        self.assertEqual(len(section.select('.ld-parts > li')), 4)
        self.assertEqual(len(home.select('main > section')), 5)
        self.assertTrue(home.select_one('.ld-hero video'))

    def test_door_names_match_the_page_heading(self):
        labels = {row['target']: row['label'] for row in self.nav['doors']}
        self.assertEqual(learn_pages.data()[0]['words']['en']['title'], labels['/en/learn/'])
        project = soup(project_pages.index_page([]))
        self.assertEqual(project.h1.text, labels['/en/projects/'] + ' projects')
        self.assertIn(project.h1.text, project.title.text)

    @unittest.skipUnless(shutil.which('node'), 'Node is required for the browser logic fixture')
    def test_current_destination_and_show_every_build(self):
        subprocess.run(['node', 'tests/site_ux.cjs'], cwd=ROOT, check=True, text=True,
                       input=json.dumps(dict(nav=self.nav, script=versions.JS, tabs=history.JS)))


if __name__ == '__main__':
    unittest.main()
