"""Offline keyboard, structure and colour checks for public and account pages."""
from pathlib import Path
import sys
from unittest.mock import patch
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import a11y_check as audit
import papers


class KeyboardTests(unittest.TestCase):
    def test_summary_follows_rendered_english_section(self):
        record = dict(url='/en/papers/example/', project='/en/projects/example/',
                      source='example.md', code_url='code', status='Draft',
                      summary='Brief', summary_fa='کوتاه')
        with patch.object(papers, 'path') as path:
            path.return_value.is_file.return_value = False
            for lang, heading, available in [('en', 'Lay summary', True),
                                             ('fa', 'Lay summary', False),
                                             ('en', 'Method', False)]:
                article = papers.manuscript('## ' + heading + '\n\nExample')
                page = papers.hub(Path('/fixture'), 'example', record, lang, {}, set(), article)
                pending = ''.join(papers.pending.pop(('example', lang)))
                self.assertEqual('href="#s-lay-summary"' in page, available)
                label = 'Plain summary' if lang == 'en' else 'خلاصهٔ ساده'
                self.assertEqual(label in pending, not available)

    def test_text_tokens_even_at_large_sizes(self):
        sheets = {p.name: list(audit.rules(p.read_text())) for p in (ROOT/'shell').glob('*.css')}
        for name, rows in sheets.items():
            shared = {}
            for theme in ('light', 'dark'):
                env = {}
                for base in ('shell.css', 'ds.css', 'topbar.css', 'look.css', 'pcards.css', name):
                    env.update(audit.variables(sheets[base], theme))
                shared[theme] = env
            # Reuse A11Y-01 with ordinary text thresholds for every size.
            ordinary = [(n, s, c, {**d, 'font-size': '16px'}) for n, s, c, d in rows]
            failures = [hint for kind, _, hint in audit.check_css(ordinary, shared)
                        if kind == 'contrast']
            with self.subTest(sheet=name):
                self.assertEqual(failures, [])

    def test_paper_surfaces(self):
        shell = ROOT / 'shell'
        rows = list(audit.rules((shell/'papers.css').read_text()))
        bar = list(audit.rules((shell/'ds.css').read_text() + (shell/'topbar.css').read_text()))
        for theme in ('light', 'dark'):
            def declaration(selector, prop):
                return next(d[prop] for _, s, c, d in reversed(rows)
                            if s.endswith(selector) and prop in d and audit.applies(s, c, theme))

            bg = declaration('.rp-page', 'background')
            palette = audit.variables(bar, theme)
            look = audit.variables(list(audit.rules((shell/'look.css').read_text())), theme)
            def resolved(value):
                return audit.resolve(value, {**palette, **look})
            inks = [declaration('.rp-page', 'color'), declaration('.rp-tabs a', 'color'),
                    declaration('.rp-pending li.rp-later', 'color'),
                    palette['--ob-muted'], palette['--ob-accent']]
            for ink in inks:
                values = list(map(audit.luminance, (resolved(bg), resolved(ink))))
                self.assertGreaterEqual((max(values)+.05)/(min(values)+.05), 4.5)


class NewPages(unittest.TestCase):
    def check_page(self, markup):
        from bs4 import BeautifulSoup
        self.assertEqual(list(audit.check_html(markup)), [])
        doc = BeautifulSoup(markup, 'html.parser')
        self.assertTrue(doc.select_one('main h1'))
        for el in doc.select('[aria-describedby], [aria-controls]'):
            for attr in ('aria-describedby', 'aria-controls'):
                for target in el.get(attr, '').split():
                    self.assertIsNotNone(doc.find(id=target), target)
        return doc

    def test_public_pages(self):
        from test_how_diagram import render
        from test_people_fix import fixture
        import time_view
        for page in render('en'):
            doc = self.check_page(str(page))
            self.assertEqual(len(doc.select('.hs ol[role=list] > li > a.hs-name')), 7)
        pages = fixture()
        for name in ('ideas', 'problems', 'questions', 'people'):
            with self.subTest(name=name):
                doc = self.check_page(pages[f'/en/{name}/'])
                if name == 'people':
                    # The directory has a search form and a named pager instead of tabs.
                    self.assertTrue(doc.select_one('.people-one [role=status][tabindex="-1"]'))
                    self.assertTrue(doc.select_one('.people-one nav[aria-label]'))
                    self.assertTrue(doc.select_one('.people-one [role=search] button').get_text(strip=True))
                    continue
                self.assertTrue(doc.select_one('.item-total [role=status][tabindex="-1"]'))
                self.assertTrue(doc.select_one('nav.item-tabs[aria-label]'))
                if name != 'problems':  # PAPER-FIRST hides filters on short English problem lists
                    self.assertTrue(doc.select_one('dialog #apply').get_text(strip=True))
        data = time_view.load()
        for design in ('lanes', 'metro', 'tree'):
            doc = self.check_page(time_view.page(data, 'en', design=design))
            self.assertTrue(doc.select_one('.tv-stage[aria-describedby][tabindex="0"]'))
            self.assertTrue(doc.select_one('.tv-win[role=slider][aria-label]'))
            self.assertTrue(doc.select_one('.tv-range[aria-live=polite]'))
            self.assertFalse(doc.select_one('.tv-list').has_attr('hidden'))
            moments = doc.select('.tv-list .tv-m')
            self.assertGreater(len(moments), 0)
            self.assertEqual(len(doc.select('.tv-era ol[role=list] > .tv-m > h4')), len(moments))

    def test_account_and_proposal_pages(self):
        from test_open_signup import SignupFixture
        import decisions
        import proposal_page
        fixture = SignupFixture()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        def visit(browser, path):
            status, _, page = browser.send('/account/' + path)
            self.assertEqual(status, 200)
            return self.check_page(page)
        visit(fixture.b, 'join/')
        visit(fixture.b, 'login/')
        owner = fixture.author()
        fixture.store.cfg['features'].update(inbox=True, inbox_decisions=True)
        view = dict(errors=[], waiting=[], paper_reports={}, total=0)
        with patch.object(decisions, 'present', return_value=view):
            visit(owner, '')
            visit(owner, 'for-you/')
        change = dict(number=1, title='Example', author='Reader', sent_at='2026-01-01', sent=1)
        for state in ('withdrawn', 'open'):
            page = proposal_page.heading('en', 'example', change, state, 0, 1,
                                         proposal_page.TABS, 'changes')[0]
            if state == 'open':
                page += '</div></section></main></html>'
            doc = self.check_page(page)
            if state == 'withdrawn':
                self.assertNotIn(change['title'], doc.get_text())
            else:
                self.assertTrue(doc.select_one('nav[aria-label] a[aria-current=page]'))

    def test_editor_colours(self):
        sys.path.insert(0, str(ROOT / "editor"))
        import proposal_page
        def contrast(ink, surface):
            a, b = sorted(map(audit.luminance, (ink, surface)))
            self.assertGreaterEqual((b + .05)/(a + .05), 4.5, (ink, surface))
        account = list(audit.rules((ROOT/'editor/account.css').read_text()))
        for theme in ('light', 'dark'):
            env = audit.variables(account, theme)
            for ink in ('--text', '--ink'):
                for surface in ('--bg', '--paper'):
                    contrast(env[ink], env[surface])
            styles = {}
            for _, selector, context, props in audit.rules(proposal_page.STYLE):
                if audit.applies(selector, context, theme):
                    for tag in selector.split(','):
                        styles.setdefault(tag, {}).update(props)
            for tag in ('del', 'ins', 'strong', 'button'):
                contrast(styles[tag]['color'], styles[tag]['background'])
            for tag in ('body', 'a', 'time', 'aside h2'):
                for surface in ('article', 'body'):
                    contrast(styles[tag]['color'], styles[surface]['background'])


if __name__ == '__main__':
    unittest.main()
