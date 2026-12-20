"""Offline checks for journey boundaries and the real scratch Store, no browser required."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import pw_journeys as journeys
import run_pw_journeys as launcher


class Journeys(unittest.TestCase):
    def test_origin(self):
        self.assertEqual(journeys.origin('https://example.org/'), 'https://example.org')
        for url in ('file:///tmp', 'http://user@example.org', 'http://x/edit/', 'https://x?y=1'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                journeys.origin(url)

    def test_public_read_only_even_on_loopback(self):
        for base in (journeys.DEFAULT, 'https://example.org'):
            self.assertTrue(journeys.permitted(base, base + '/fa/', 'GET'))
            for path in ('/edit', '/edit/api/me', '/%65dit/', '/i/example', '/git/osos',
                         '/a/../edit/', '/%252fedit/', '/a%2fedit%2f'):
                self.assertFalse(journeys.permitted(base, base + path, 'GET'), path)
            for verb in ('POST', 'DELETE', 'PATCH', 'PUT'):
                self.assertFalse(journeys.permitted(base, base + '/api', verb))
            self.assertFalse(journeys.permitted(base, 'https://other.invalid/', 'GET'))

    def test_scratch_scope_and_proof(self):
        scratch = 'http://127.0.0.1:49152'
        self.assertTrue(journeys.permitted(scratch, scratch + '/edit/api/copy', 'POST', True))
        self.assertFalse(journeys.permitted(scratch, journeys.DEFAULT + '/api', 'POST', True))
        browser = Mock()
        probe = browser.new_context.return_value
        probe.request.get.return_value.status = 200
        probe.request.get.return_value.text.return_value = 'wrong fixture'
        with self.assertRaises(RuntimeError):
            journeys.collaborator(browser, [49152, 'a' * 48])
        probe.new_page.assert_not_called()
        probe.close.assert_called_once()

    def test_phone_boundaries(self):
        p, node = Mock(), Mock()
        for viewport in (320, 375, 414):
            p.viewport_size = {'width': viewport}
            with self.subTest(viewport=viewport), patch.object(journeys, 'ISSUES', []) as issues, \
                    patch.object(journeys, 'expect', create=True):
                for width, height, scroll in [(44, 44, viewport), (43, 44, viewport),
                                              (44, 22, viewport), (44, 44, viewport + 2)]:
                    p.evaluate.return_value = [viewport, scroll]
                    node.bounding_box.return_value = dict(width=width, height=height)
                    journeys.target(p, node, 'report')
                self.assertEqual(len(issues), 3)
                self.assertIn(str(viewport + 2), issues[-1])

    def test_isolated_store(self):
        # A fresh interpreter matches the launcher. Module-level paths must be
        # resolved only after replacing inherited settings with fixture paths.
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, OSOS_EDITOR_DB='unused', OSOS_EDITOR_USERS='unused',
                       GIT_DIR='unused', OSOS_PRIVACY_LISTS='unused')
            subprocess.run([sys.executable, '-B', '-c', """
from pathlib import Path
import sys
import run_pw_journeys as runner
work = Path(sys.argv[1])
cfg = runner.fixture(work)
sys.path.insert(0, str(runner.ROOT / 'editor'))
import server
assert not server.accounts.DB
assert server.auth.USERS == work / 'users.json'
assert server.privacy_scan.LISTS == [work / 'words.txt']
store = server.Store(cfg)
assert store.review_dir == work / 'review'
assert store.paper_labels == set(store.roots) == {runner.LABEL}
assert store.proposals['dir'] == work / 'copies'
assert not store.publish_roots
assert (store.roots[runner.LABEL] / runner.DOC).is_relative_to(work)
assert store.privacy_ready()
""", tmp], cwd=Path(launcher.__file__).parent, env=env, check=True)


if __name__ == '__main__':
    unittest.main()
