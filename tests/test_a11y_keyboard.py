"""Offline regression checks for the paper list and shared text colours."""
from pathlib import Path
import sys
import tempfile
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
        with tempfile.TemporaryDirectory() as dist:
            for lang, heading, available in [('en', 'Lay summary', True),
                                             ('fa', 'Lay summary', False),
                                             ('en', 'Method', False)]:
                article = papers.manuscript('## ' + heading + '\n\nExample')
                page = papers.hub(Path(dist), 'example', record, lang, {}, set(), article)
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
                for base in ('shell.css', 'topbar.css', 'look.css', 'pcards.css', name):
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
        bar = list(audit.rules((shell/'topbar.css').read_text()))
        for theme in ('light', 'dark'):
            def declaration(selector, prop):
                return next(d[prop] for _, s, c, d in reversed(rows)
                            if s.endswith(selector) and prop in d and audit.applies(s, c, theme))

            bg = declaration('.rp-page', 'background')
            palette = audit.variables(bar, theme)
            inks = [declaration('.rp-page', 'color'), declaration('rp-tabs) a' if theme == 'dark' else '.rp-tabs a', 'color'),
                    declaration('.rp-pending li.rp-later', 'color'),
                    palette['--ob-muted'], palette['--ob-accent']]
            for ink in inks:
                values = list(map(audit.luminance, (bg, ink)))
                self.assertGreaterEqual((max(values)+.05)/(min(values)+.05), 4.5)


if __name__ == '__main__':
    unittest.main()
