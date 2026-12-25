"""Offline POLISH-4 regressions. Run python3 -B tests/test_polish4.py."""
import unittest
from unittest.mock import patch

from test_contribution_audit_2 import guide, parse, paper_workspace, SLUG
from founder import introduce_founder
from contribution_door import meter
import versions_history as history
from test_paper_reading import papers


def history_fixture():
    changes = [dict(date="2026-12-01", text=f"Change {i}", published=i % 2 == 0,
                    short="example", labelled=False, merge=False, pages=[], versions=[]) for i in range(25)]
    with patch.object(history, "model", return_value=changes):
        return history.panel(history.L.words(), "en")


class Polish(unittest.TestCase):
    def test_title_meter_and_code(self):
        page = guide()
        self.assertIn("Carrying ideas further: open science as civic technology", page.h1.text)
        self.assertFalse(page.select(".meter"))
        self.assertEqual(page.select_one("#paper .paper-copy")["href"], papers.notes.PAPER + "#paper-bar")
        words = papers.CONTRIBUTE["en"]["door"]["meter"]
        empty = dict(total=0, waiting=0, done=0, ads=0, names=0, median=0)
        self.assertFalse(meter("en", words, 7, empty))
        self.assertIn("2 waiting", meter("en", words, 7, dict(empty, total=2, waiting=2)))
        code = guide("skills").select_one("[data-action=code]")
        self.assertEqual(code["data-state"], "off")
        self.assertIn("Code submissions are closed", code.text)
        self.assertEqual(code.a["href"], "/en/contribute/tasks/code/")

    def test_founder(self):
        source = '<script>"The founder"</script>\n<q>The founder</q>' + str(guide())
        path = "/en/contribute/index.html"
        output = introduce_founder(source, path)
        self.assertEqual(introduce_founder(output, path), output)
        self.assertEqual(introduce_founder(source, "/en/index.html"), source)
        self.assertEqual(introduce_founder(source, "/fa/index.html"), source)
        doc = parse(output)
        self.assertEqual(doc.main.text.count("The founder (Jolly Ocelot)"), 1)
        self.assertEqual(doc.select_one('main a[href="/en/people/maintainer/"]').text, "Jolly Ocelot")
        self.assertFalse(doc.q.a)

    def test_strip(self):
        html = ('<div id="paper-bar" data-paper="%s"></div>'
                '<nav class="read-strip"><progress></progress></nav>')
        output = paper_workspace.copy_links(html % SLUG, SLUG, "en")
        page = parse(output)
        self.assertIsNone(page.select_one(".read-strip a"))
        self.assertEqual(page.select_one("#paper-bar a").text, "Suggest a change")
        self.assertEqual(paper_workspace.copy_links(output, SLUG, "en"), output)
        wlf = "wlf-propaganda"
        self.assertIn("Suggest a change", paper_workspace.copy_links(html % wlf, wlf, "en"))
        self.assertEqual(paper_workspace.copy_links(html % "wlf-data", "wlf-data", "en"), html % "wlf-data")

    def test_history(self):
        panel = parse(history_fixture())
        self.assertEqual(len(panel.select("#hist .cm")), 25)
        self.assertEqual([b.text for b in panel.select('#hist-pages button[aria-controls="hist"]')],
                         ["Newer changes", "Older changes"])


if __name__ == "__main__":
    unittest.main()
