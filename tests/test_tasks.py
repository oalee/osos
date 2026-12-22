"""Offline developer pages and search. Run python3 -B tests/test_tasks.py."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import fa_check
import how_page
import site_search
import tasks


class Tasks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dist = self.root / 'html'

    def test_open_sources(self):
        for folder in ('docs/system', 'site/map', 'site/problems'):
            (self.root / folder).mkdir(parents=True)
        (self.root / tasks.INFRA).write_text("""## 3. Gaps
| 1 | Recovery | Work |
## 4. Migration
| 1 | Check backup | Test | Keep |
| 2 | Check static | Test | Keep |
| 3 | Audit (done) | Test | Keep |
| 4 | Inventory | Test | Keep |
""")
        (self.root / 'site/map/graph.yml').write_text("""records:
  - {kind: issue, scope: osos, status: open, title: The sidebar, id: P-006}
  - {kind: issue, scope: osos, status: resolved, title: Old}
  - {kind: issue, scope: osos, status: open, private: true, title: Secret}
  - {kind: problem, scope: other, status: open, title: Unrelated}
""")
        (self.root / 'site/problems/sample.yml').write_text('status: open\ntags: [platform]\ntitle: Check layout')
        (self.root / 'docs/findings-example.md').write_text(
            'Private notes /tmp/report\n- [closed] Old\n- [open] Check focus | بررسی تمرکز | S | HTML | contribute/\n')
        tasks.build(self.dist, self.root)
        for lang in ('en', 'fa'):
            html = (self.dist / lang / 'contribute/tasks/index.html').read_text()
            page = BeautifulSoup(html, 'html.parser')
            if lang == 'en':
                self.assertFalse(page.select('li'))
                self.assertNotIn('Check focus', html)
                self.assertIn('No starter edits', html)
                continue
            self.assertEqual(len(page.select('li a')), 5)
            self.assertEqual(page.html['dir'], 'rtl' if lang == 'fa' else 'ltr')
            self.assertIn('بررسی تمرکز' if lang == 'fa' else 'Check focus', html)
            self.assertNotRegex(html, r'P-006|Old|Secret|Unrelated|/tmp|Check static|Check backup')
            for item in page.select('li'):
                self.assertEqual(len(item.select('bdi')), 2)
                self.assertTrue(item.a['href'].startswith(('/git/', f'/{lang}/')))

    def test_shared_cards_and_language(self):
        tasks.build(self.dist)
        subprocess.run([sys.executable, '-B', ROOT / 'tools/inject_topbar.py', self.dist], check=True)
        for lang in ('en', 'fa'):
            html = (self.dist / lang / 'contribute/tasks/index.html').read_text()
            page = BeautifulSoup(html, 'html.parser')
            for path in ('/en/_app/shell.css', '/en/_app/how.css', '/assets/osos-topbar.css'):
                self.assertEqual(len(page.select(f'link[href="{path}"]')), 1)
            self.assertEqual(len(page.select('script[src="/assets/osos-topbar.js"]')), 1)
            self.assertTrue(page.select_one('main.hw h1.ol-h1'))
            cards = page.select('.hw-sec .hw-cards > li > a')
            self.assertEqual(bool(cards), lang == 'fa')
            self.assertEqual(len(cards), len(page.select('main li')))
            for card in cards:
                self.assertTrue(card.strong.bdi.text)
                self.assertTrue(card.span.bdi.text)
            if lang == 'fa':
                self.assertNotRegex(page.main.get_text(), '[A-Za-z]')
                self.assertFalse(fa_check.check(html)['counts'].get('english'))

    def test_unsafe_finding(self):
        p = self.root / 'findings-example.md'
        for value in ('INFRA-10', '/home/test', 'P-002', '<script>', 'name@example.org'):
            p.write_text(f'- [open] {value} | متن | S | HTML | contribute/')
            with self.assertRaises(ValueError):
                list(tasks.findings(self.root))

    def test_search_build(self):
        tasks.build(self.dist)
        how_page.build(str(self.dist))
        for lang in ('en', 'fa'):
            (self.dist / lang / 'contribute/index.html').write_text('<main><h1>Contribute</h1></main>')
        site_search.build(self.dist)
        for lang in ('en', 'fa'):
            rows = json.loads((self.dist / lang / 'search.json').read_text())
            urls = {r['url'] for r in rows}
            self.assertEqual(f'/{lang}/contribute/code/' in urls, lang == 'en')
            for path in ('contribute/', 'contribute/tasks/', 'how-it-works/', 'how-it-works/#parts'):
                self.assertIn(f'/{lang}/{path}', urls)
            html = (self.dist / lang / 'contribute/tasks/index.html').read_text()
            self.assertNotRegex(html, r'\b[A-Z]+-\d+|/home/|/tmp/')
            self.assertIn('MIT', (ROOT / ('site/contribute.md' if lang == 'en' else
                                           'locales/fa/LC_MESSAGES/contribute.po')).read_text())

    def test_reader_links(self):
        # The contributor hub now owns these links. Keep checking Markdown
        # routing for authors linking the task list and system design.
        links = ['/contribute/tasks/', '/how-it-works#parts']
        if not shutil.which('node'):
            self.skipTest('Node is needed to exercise reader rendering')
        subprocess.run(['node', '--input-type=module', '-e', """
            import {renderNode} from './reader/src/lib/mdast.mjs';
            import assert from 'node:assert/strict';
            for (const lang of ['en', 'fa']) {
              for (const url of JSON.parse(process.argv[1])) {
                const expected = url.startsWith('https:') ? url : '/' + lang + url.replace('#', '/#');
                assert(renderNode({type:'link', url}, {lang}).includes('href="' + expected + '"'));
              }
            }
        """, json.dumps(links)], cwd=ROOT, check=True)


if __name__ == '__main__':
    unittest.main()
