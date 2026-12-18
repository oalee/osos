"""Exercise the preview backend without a network or running services."""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'say'))
import preview


class Scratch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / 'repo'
        self.repo.mkdir()

    def test_preview(self):
        outside = self.root / 'outside'
        outside.write_text('unchanged')
        scratch = self.root / 'site/_build/say-preview-private'
        scratch.parent.mkdir(parents=True)
        scratch.symlink_to(self.repo)
        with self.assertRaises(ValueError):
            preview.configure(self.root)
        scratch.unlink()
        scratch.mkdir(mode=0o700)
        (scratch / 'pending.jsonl').symlink_to(outside)
        writes = []
        recording = True
        def observe(event, args):
            if not recording:
                return
            if event == 'open' and not isinstance(args[0], int) and args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
                writes.append(Path(args[0]).resolve())
            elif event in ('os.mkdir', 'os.remove', 'os.rename'):
                writes.extend(Path(p).resolve() for p in args[:2 if event == 'os.rename' else 1])
        sys.addaudithook(observe)
        try:
            preview.configure(self.root)
            handler = object.__new__(preview.PreviewHandler)
            handler.send = Mock()
            handler.path = '/say'
            body = json.dumps(dict(project='demo', part='intro', kind='remark', text='fixture')).encode()
            handler.headers = {'Content-Length': str(len(body))}
            handler.rfile = io.BytesIO(body)
            handler.do_POST()
            self.assertEqual(handler.send.call_args.args[0], 200)
            server = preview.server
            self.assertEqual(json.loads(Path(server.PENDING).read_text())['text'], 'fixture')
            server.add_outcome(server.PENDING, 'demo', 'one', 'comment', 'intro', 'returned')
            outcomes = Path(server.outcomes_path())
            row = json.loads(outcomes.read_text())
            row['date'] = '2000-01-01'
            outcomes.write_text(json.dumps(row))
            server.prune()
            self.assertEqual(outcomes.read_text(), '')
            self.assertTrue(Path(server.invite_file()).is_relative_to(scratch))
        finally:
            recording = False
        self.assertTrue(writes)
        self.assertTrue(all(path.is_relative_to(scratch) for path in writes))
        self.assertEqual(outside.read_text(), 'unchanged')
        config = (ROOT / 'deploy/preview.Caddyfile').read_text()
        self.assertEqual([line.strip() for line in config.splitlines() if 'reverse_proxy' in line],
                         ['reverse_proxy unix//scratch/preview.sock {'])
        self.assertIn('/edit /edit/* /mcp /mcp/*', config)
        launch = (ROOT / 'deploy/run-site.sh').read_text().split('exit 0')[0]
        self.assertIn('preview.Caddyfile:/etc/caddy/Caddyfile:ro', launch)
        self.assertIn('/staging:/staging:ro', launch)
        self.assertIn('OSOS_ISOLATED_PREVIEW', launch)


if __name__ == '__main__':
    unittest.main()
