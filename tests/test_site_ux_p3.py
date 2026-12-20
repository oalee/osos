"""Offline generated pages and interaction tests. Run with Node on PATH."""
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import test_paper_reading as paper
from test_projects_index import row, pp
import learn_pages
import versions_page as versions
import versions_compare as compare
import versions_history as history

ROOT = Path(__file__).resolve().parents[1]


def soup(source):
    return BeautifulSoup(source, 'html.parser')


class PriorityThree(unittest.TestCase):
    def test_lesson_search_precedes_suggested_order(self):
        words = learn_pages.data()[0]['words']['en']
        ctx = dict(paths=[], fields=[], levels=[], fa_keys=set(), edu={'idea': {'en': 'Learn.'}},
                   guide={'words': {'en': {'search': 'Find', 'videos': 'Videos'}}})
        with (patch.object(learn_pages, 'guide', return_value='<section class="lg-guide"></section>'),
              patch.object(learn_pages, 'video_row', return_value=(0, '')),
              patch.object(learn_pages, 'problems_row', return_value='')):
            page = soup(learn_pages.home('en', words, ctx))
        self.assertTrue(page.select_one('form.lfind input#lq[type=search]'))
        self.assertTrue(page.select_one('.lfind + #lhits + #lbody .lg-guide'))
        self.assertIn('box-sizing:border-box', (ROOT/'shell/learn.css').read_text().split('.lfind input{')[1].split('}')[0])

    def test_research_requests_and_selected_filters(self):
        rows = [row(1, n=pp.needs_of('Proposal', [{'status': 'ready'}], True)), row(2)]
        for kind in ('funding', 'check', 'view'):
            page = soup(pp.index_page(rows, group='problem', needs=kind))
            self.assertTrue(page.select_one('.pj-head input#pj-q'))
            self.assertEqual(page.select_one('.pj-chips [aria-current]')['data-n'], kind)
            self.assertEqual(page.select_one('.pj-sw [aria-current]')['data-g'], 'problem')
            self.assertEqual([a['href'] for a in page.select('.pc-t a')], [rows[0]['u']])
            for term in ('hosting', 'source', 'example'):
                self.assertIn(term, page.select_one('.pj-examples').text)
        self.assertIn('[aria-pressed=true]', (ROOT/'shell/projects.css').read_text())

    def test_reader_return_routes_and_citation(self):
        dist = paper.build()
        reader = dist.html(paper.PAPER)
        for link in ('/en/projects/', '/en/questions/'):
            self.assertTrue(reader.select_one(f'.rp-back a[href="{link}"]'))
            self.assertTrue(dist.html(link).find('a'))
        self.assertIn('Site versions', reader.select_one('.rp-editions').text)
        self.assertEqual(reader.select_one('#paper-versions .pv-cite summary').text, 'Cite version 2')
        self.assertIn('/versions/#v2', reader.select_one('.pv-cite').text)
        css = (ROOT/'shell/papers.css').read_text()
        self.assertRegex(css, r'#reading\{font:[^}]*Georgia,serif')
        for sheet in (css, (ROOT/'shell/paper-bar.css').read_text()):
            self.assertIn('var(--ol-accent)', sheet)
            self.assertNotRegex(sheet, '#00695e|#94dfca')

    def test_history_help_and_panels(self):
        words = versions.L.words()
        with patch.object(history, 'model', return_value=[]):
            page = soup(versions.render('en', words, [], [], history.panel(words, 'en')))
        self.assertIn('author decides which experiments', page.select_one('.steward').text)
        for term in ('newest changes come first', 'bring separate work together'):
            self.assertIn(term, page.select_one('#tab-history').text)
        both = soup(compare.render('en', words, versions.CSS))
        self.assertFalse(both.select_one('#sync[checked]'))
        for doc, count in [(page, 2), (both, 3)]:
            tabs = doc.select('[role=tab]')
            self.assertEqual(len(tabs), count)
            for tab in tabs:
                self.assertEqual(doc.find(id=tab['aria-controls'])['role'], 'tabpanel')

    def test_search_return_keyboard_scroll_and_saved_banner(self):
        words = versions.L.words()
        script = soup(compare.render('en', words, versions.CSS)).find('script', string=lambda s: s and s.startswith('var W='))
        subprocess.run(['node', 'tests/site_ux_p3.cjs'], cwd=ROOT, check=True, text=True,
                       input=json.dumps(dict(compare=script.string, history=history.JS, words=words,
                                             project=row(1, y=''))))


if __name__ == '__main__':
    unittest.main()
