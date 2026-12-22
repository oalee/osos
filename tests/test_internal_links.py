"""Offline build gate tests. Run python3 -B tests/test_internal_links.py."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path, PurePosixPath
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build_hooks import internal_links
import project_pages


class Build(PurePosixPath):
    files = {}

    def rglob(self, pattern):
        return (p for p in self.files if p.match(pattern) and p.is_relative_to(self))

    def is_file(self):
        return self in self.files

    exists = is_file

    def is_dir(self):
        return any(self in p.parents for p in self.files)

    def read_text(self, **kwargs):
        return self.files[self]

    def write_text(self, text, **kwargs):
        self.files[self] = text

    def mkdir(self, **kwargs):
        pass


class InternalLinks(unittest.TestCase):
    def setUp(self):
        self.root = Build("/fixture")
        Build.files.clear()

    def test_static_targets(self):
        (self.root / "en/topic/index.html").write_text("""
            <a href="../feed.atom?x=1&amp;y=2#latest">Feed</a>
            <a href="/fa/a%20page">Other language</a>
            <a href="/en/topic/#here">Section</a>
            <a href="/account/">Account</a><a href="/edit/doc/">Edit</a>
            <a href="https://external.invalid/en/absent/">External</a>
            <script>const text = '<a href="/en/not-markup/">'</script>
            <!-- <link href="/fa/comment/"> -->
        """)
        (self.root / "en/feed.atom").write_text("feed")
        (self.root / "fa/a page/index.html").write_text("")
        self.assertEqual(internal_links.missing_links(self.root), {})

    def test_fails_on_links_from_any_html_page(self):
        (self.root / "404.html").write_text(f"""
            <LINK rel="alternate" hreflang="fa" HREF='{internal_links.SITE_URL}/fa/people/page/2/'>
            <a href=/en/missing.atom?private=value>Feed</a>
            <a href="/en/missing.atom#again">Same feed</a>
            <a href="/fa/projects/example/">Project</a>
            <a href="/en/account/example/">Static page</a>
        """)
        (self.root / "fa/projects/example/other.html").write_text("")
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(internal_links.check_build(self.root), 1)
        log = output.getvalue()
        self.assertIn("4 missing targets", log)
        self.assertIn("/fa/people/page/2/ <- /404.html", log)
        self.assertEqual(log.count("/en/missing.atom"), 1)
        self.assertNotIn("private", log)

    def test_project_redirect_preserves_existing_home(self):
        fa = self.root / "fa/projects/example/index.html"
        project_pages.farsi_fallback(self.root, "example", "Example")
        self.assertIn('href="/en/projects/example/"', fa.read_text())
        self.assertIn('http-equiv="refresh"', fa.read_text())
        (self.root / "en/projects/example/index.html").write_text("English")
        self.assertFalse(internal_links.missing_links(self.root))
        fa.write_text("Existing home")
        project_pages.farsi_fallback(self.root, "example", "Example")
        self.assertEqual(fa.read_text(), "Existing home")


if __name__ == "__main__":
    unittest.main()
