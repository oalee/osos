"""Offline R9 history and output checks. No sockets or deployment."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Audit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.words = self.root / 'list'
        self.words.write_text('BlindCanary\nنشانکیک')
        self.repo = self.root / 'repo'
        self.repo.mkdir()

    def git(self, *args):
        subprocess.run(['git', '-c', 'user.name=Fixture', '-c', 'user.email=test@example.invalid',
                        '-c', 'commit.gpgsign=false', *args], cwd=self.repo, check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def audit(self, expected, *args):
        result = subprocess.run([sys.executable, '-B', ROOT / 'tools/public_history.py', *args],
                                env=dict(os.environ, OSOS_PRIVACY_LISTS=str(self.words)),
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, expected)
        self.assertFalse(result.stderr)
        for word in ('blindcanary', 'نشانکیک', 'نشانكيك', str(self.root), 'context'):
            self.assertFalse(word in result.stdout.lower())
        return [json.loads(row) for row in result.stdout.splitlines()]

    def test_removed_and_logs(self):
        self.git('init')
        old = self.repo / 'gone.md'
        old.write_text('context BLINDCANARY نشانكيك')
        self.git('add', '.')
        self.git('commit', '-m', 'BlindCanary نشانکیک')
        self.git('tag', '-a', 'fixture', '-m', 'نشانکیک')
        old.unlink()
        self.git('commit', '-am', 'clean')
        logs = self.root / 'logs'
        logs.mkdir()
        (logs / 'worker.log').write_text('BlindCanary نشانک\u200cیک context')
        (logs / 'access.log').write_text(json.dumps(['Blind%43anary', 'نشانکیک']))
        build = self.root / 'output'
        build.mkdir()
        (build / 'BlindCanary.html').write_text('نشانکیک')
        history, output, log = self.audit(1, '--repo', self.repo, '--build', build, '--logs', logs)
        self.assertEqual(history['paths'], {'gone.md': 2, '[commit]': 2, '[tag]': 1})
        self.assertEqual(log['paths'], {'worker.log': 2, 'access.log': 2})
        self.assertEqual(output['paths'], {'[withheld]': 2})

    def test_fail_closed(self):
        clean = self.root / 'clean'
        clean.write_text('ordinary')
        self.audit(0, '--logs', clean)
        self.audit(2, '--repo', self.repo)
        (self.repo / 'escape').symlink_to(clean)
        self.audit(2, '--build', self.repo)
        private = self.root / 'invites.local.txt'
        private.write_text('BlindCanary')
        self.assertFalse(self.audit(2, '--build', private)[0]['paths'])
        self.words.write_text('')
        self.audit(2, '--logs', clean)
        self.words.unlink()
        self.audit(2, '--logs', clean)

if __name__ == '__main__':
    unittest.main()
