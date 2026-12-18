"""Offline fixtures. Run python3 -B tests/test_a11y_check.py."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import a11y_check as audit
import discussions


def issues(body):
    return [k for k, _, _ in audit.check_html(
        '<html lang="fa" dir="rtl"><main>' + body + '</main></html>')]


def styles(css):
    rows = list(audit.rules(css))
    themes = {t: audit.variables(rows, t) for t in ('light', 'dark')}
    return list(audit.check_css(rows, themes))


class Accessibility(unittest.TestCase):
    def test_bad_document(self):
        results = list(audit.check_html('''<html><nav></nav><h1>A</h1><h3>B</h3>
            <a href="#"><img></a><button><span aria-hidden="true">x</span></button>
            <select id="q"></select><input id="q" placeholder="Search" tabindex="1">
            <div aria-hidden="true"><a href="#" tabindex="-1">Go</a></div></html>'''))
        self.assertCountEqual([k for k, _, _ in results], [
            'lang','dir','nav','main','heading','alt','name','name','label','label',
            'duplicate-id','tabindex','hidden-focus'])

    def test_names_and_labels(self):
        self.assertEqual(issues('''<nav aria-labelledby="n"><a href="#"><img alt="Home"></a></nav>
          <h1 id="n">خانه</h1><h2>Title</h2><img alt="">
          <input type="hidden"><label>Name<input></label>
          <textarea id="t"></textarea><label for="t">Note</label>
          <button aria-labelledby="n"></button><a href="#" aria-label="Read"></a>
          <input type="submit"><button><span>Go</span></button>'''), [])

    def test_visibility(self):
        self.assertEqual(issues('''<main hidden></main><div inert><button></button></div>
          <div aria-hidden="true"><button disabled></button><input tabindex="0"></div>
          <div role="button" aria-labelledby="missing"></div>'''), ['hidden-focus','name'])
        self.assertEqual(issues('<div role="main"></div>'), ['main'])

    def test_contrast(self):
        bad = styles(''':root{--bg:#fff;--base:#767676;--text:var(--base)}
          [data-theme="dark"]{--bg:#000;--base:#555}
          p{color:var(--text)}''')
        self.assertEqual(len(bad), 1)
        self.assertIn('dark', bad[0][2])
        self.assertIn('2.82', bad[0][2])

    def test_large_type(self):
        bad = styles(''':root{--bg:white;--muted:#888}
          h1{font-size:24px;color:var(--muted)}
          b{font-size:19px;font-weight:700;color:var(--muted)}
          p{font-size:23px;color:var(--muted)}''')
        self.assertEqual(len(bad), 2)
        self.assertTrue(all(h.startswith('p ') for _, _, h in bad))

    def test_targets(self):
        bad = styles('''@media (min-width:900px){button{height:20px}}
          @media (max-width:640px){.btn{width:44px;min-height:2rem}}
          button svg{width:16px} a{height:44px}''')
        self.assertEqual(len(bad), 1)
        self.assertIn('32px', bad[0][2])

    def test_directory_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            page = root/'index.html'
            page.write_text('<html lang="en" dir="ltr"><main><button></button></main>')
            (root/'shell.css').write_text('button{height:30px}')
            before = {p:p.read_bytes() for p in root.iterdir()}
            with contextlib.redirect_stdout(io.StringIO()) as stream:
                self.assertTrue(audit.audit(root, root))
            report = stream.getvalue()
            self.assertLess(report.index('P1 name'), report.index('P3 target'))
            self.assertNotIn(d, report)
            self.assertEqual(before, {p:p.read_bytes() for p in root.iterdir()})

    def test_duplicate_times(self):
        sample = '**2026-12-09T12:38:37**\n\n> Example\n\n' * 2
        with patch.object(discussions, 'read', return_value=sample):
            result = discussions.log_page()
        self.assertIn('id="t-2026-12-09T12-38-37-2"', result)
        self.assertEqual(list(audit.check_html(result)), [])


if __name__ == '__main__':
    unittest.main()
