"""tools/ideas.py: record-page URLs are checked against the output folder it is given, and an AI origin is never credited to the default
author (BUGHUNT-01 items 11 and 12). AI draft, not reviewed by a person. Run: python3 -m unittest tests.test_graph_urls"""
import os, shutil, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ideas, field  # noqa: E402


class Urls(unittest.TestCase):
    def test_url_follows_the_given_output_not_staging(self):
        d = tempfile.mkdtemp()
        try:
            empty = ideas.Graph([], dist=d).build()
            self.assertFalse([n for n in empty["nodes"] if n.get("url", "").startswith("/en/record/")])   # nothing built there: no link
            first = next(n for n in empty["nodes"] if n["id"].startswith("osos/I-"))
            scope, rid = first["id"].split("/", 1)
            os.makedirs(os.path.join(d, "en", "record", field.slug_of(scope, rid)))
            data = ideas.Graph([], dist=d).build()
            self.assertEqual(next(n for n in data["nodes"] if n["id"] == first["id"]).get("url"), "/en/record/%s/" % field.slug_of(scope, rid))
        finally:
            shutil.rmtree(d)

    def test_ai_raised_idea_has_no_person_edge(self):
        data = ideas.Graph([]).build()
        ai = [n for n in data["nodes"] if any("raised by AI" in (h.get("text") or "") for h in n.get("history") or [])]
        for n in ai:
            self.assertFalse([e for e in data["edges"] if e[0] == n["id"] and e[1] == "by" and e[2].startswith("person/")], n["id"])


if __name__ == "__main__":
    unittest.main()
