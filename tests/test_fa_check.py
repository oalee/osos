"""Offline regression fixtures for the Farsi HTML audit."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import fa_check


def counts(content):
    return fa_check.check('<html lang="fa-IR" dir="rtl"><body>' + content + '</body></html>')["counts"]


class FarsiAudit(unittest.TestCase):
    def test_exclusions(self):
        self.assertEqual(counts("""
            <pre>مي كند 123</pre><code>this is a line</code>
            <script>some words in a script</script><div hidden>ك</div>
            <p>Marie Skłodowska Curie</p><p>John von Neumann</p>
            <p>نشانی https://example.org/123/ك و OSOS و CC BY-SA 4.0</p>
            <li><a>This item is in English</a> (به انگلیسی)</li>
            <p>(به انگلیسی) Read this in English</p>
            <p>تنها در میدان می‌روم، خانه‌ای و کتاب‌ها</p>"""), {})

    def test_runs_and_scope(self):
        self.assertEqual(counts('<p>Read the article (به انگلیسی) و This is <b>still</b> untranslated</p>'
                                '<p>Another sentence goes here.</p>'), {"english": 2})

    def test_mechanics(self):
        self.assertEqual(counts('<p>عربي ك 12 کتاب ها, خانه ای می رود؟ نمیکنم کتابها</p>'),
                         dict(arabic=2, digits=1, zwnj=5, punctuation=1))

    def test_dates(self):
        self.assertEqual(counts('<p>در 2026-12-18</p><p>۱۸ دسامبر ۲۰۲۶</p>'
                                '<p>۲۰۲۶/۱۲/۱۸ (۱۴۰۵/۰۹/۲۷)</p>'), dict(digits=1, gregorian=2))

    def test_root_and_redirect(self):
        page = fa_check.check('<html lang="en"><meta http-equiv="Refresh" content="0; url=/fa/"><div dir="rtl"></div>')
        self.assertTrue(page["redirect"])
        self.assertEqual(page["counts"], dict(lang=1, dir=1))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "fa/a").mkdir(parents=True)
            (root / "fa/a/index.html").write_text('<html lang="fa" dir="rtl">سلام</html>')
            (root / "fa/index.html").write_text("<p>يك</p>")
            (root / "index.html").write_text("<p>English home page</p>")
            before = (root / "fa/index.html").read_bytes()
            result = subprocess.check_output([sys.executable, "-B", fa_check.__file__, tmp, "--json"])
            pages = json.loads(result)
            self.assertEqual(set(pages), {"a/index.html", "index.html"})
            self.assertEqual(pages["a/index.html"]["counts"], {})
            self.assertEqual(pages["index.html"]["counts"]["arabic"], 2)
            self.assertEqual(before, (root / "fa/index.html").read_bytes())


if __name__ == "__main__":
    unittest.main()
