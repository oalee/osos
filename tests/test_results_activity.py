"""Public Results counts must agree with the built feed even on a nonempty paper."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import paper_workspace


class ResultsActivity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dist = Path(tmp.name)
        (self.dist / 'api').mkdir()
        (self.dist / 'api/papers.json').write_text('{"questions": {}}')

    def make(self, slug='sample', feed=True):
        if feed:
            folder = self.dist / 'api/papers' / slug
            folder.mkdir(parents=True)
            data = dict(slug=slug, findings=[{'text':'example'}], claims=[{}, {}])
            (folder / 'results.json').write_text(json.dumps(data))
        return paper_workspace.activity(slug, {}, self.dist, {})

    def test_published(self):
        a = self.make()
        self.assertEqual(a['counts']['results'], {'open': 0, 'total': 3})
        self.assertEqual(a['life']['evidence'], 3)
        self.assertEqual(a['tab_urls']['results'], '/en/papers/sample/results/')
        self.assertNotIn('example', json.dumps(a))

    def test_absent(self):
        self.assertIsNone(self.make(feed=False)['tab_urls']['results'])

    def test_excluded_even_with_stale_feed(self):
        a = self.make('wlf-propaganda')
        self.assertEqual(a['life']['evidence'], 0)
        self.assertIsNone(a['tab_urls']['results'])


if __name__ == '__main__':
    unittest.main()
