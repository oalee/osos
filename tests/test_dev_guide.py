"""Offline guide checks. Add --clean to rehearse in disposable clones of HEAD."""
from contextlib import redirect_stdout
import http.client
import io
import os
from pathlib import Path
import re
import shlex
import signal
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from urllib.request import ProxyHandler, build_opener

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import dev_preview
import tasks

CLEAN = '--clean' in sys.argv
if CLEAN:
    sys.argv.remove('--clean')

# Never execute arbitrary instructions from Markdown or YAML.
COMMANDS = """git clone https://ososcience.duckdns.org/git/osos/osos.git
git clone https://ososcience.duckdns.org/git/osos/osos.git
cd osos
git switch -c fix-task-link
git config --local user.name "River Finch"
git config --local user.email "river-finch@example.invalid"
git var GIT_AUTHOR_IDENT
git var GIT_COMMITTER_IDENT
python3 -B tools/dev_preview.py site
python3 -B tools/dev_preview.py editor
python3 -B tests/test_tasks.py
git diff --check
git add -p
git diff --cached
git commit -m "Fix the task link in the code guide"
git log -1 --format=fuller""".splitlines()


class Guide(unittest.TestCase):
    def test_build(self):
        pages = {}
        with patch.object(Path, 'mkdir'), patch.object(
                Path, 'write_text', lambda path, text: pages.update({str(path): text})):
            tasks.build(Path('dist'))
        html = pages['dist/en/contribute/code/index.html']
        page = BeautifulSoup(html, 'html.parser')
        self.assertEqual((page.html['lang'], page.html['dir']), ('en', 'ltr'))
        self.assertNotIn('dist/fa/contribute/code/index.html', pages)
        self.assertIn('/en/contribute/code/', pages['dist/en/contribute/tasks/index.html'])
        self.assertNotRegex(html, r'/home/|/tmp/|\b[A-Z]+-\d+|<form')
        self.assertEqual([line for code in page.select('pre code')
                          for line in code.text.splitlines()], COMMANDS)
        source = (ROOT / 'CONTRIBUTING.md').read_text()
        self.assertEqual(re.findall(r'```sh\n(.*?)\n```', source, re.S),
                         ['\n'.join(COMMANDS[a:b]) for a, b in
                          [(0, 1), (1, 2), (2, 8), (8, 9), (9, 10), (10, 12), (12, 16)]])
        self.assertIn('Private code submissions are **OFF**', source)

    def test_editor_grants(self):
        directory = Path('practice-fixture').absolute()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        self.enterContext(patch.dict(os.environ, OSOS_EDITOR_DB=str(directory / 'accounts.db'),
                                     OSOS_PRIVACY_LISTS=os.devnull))
        sys.path.insert(0, str(ROOT / 'editor'))
        import server
        with patch.object(Path, 'touch'), patch.object(server.accounts, 'connect', return_value=db), \
                patch.object(server.sandbox, 'seed'), patch.object(server.review, 'Threads'), \
                patch.object(Path, 'mkdir'), patch('os.chmod'), patch.object(Path, 'exists', return_value=True), \
                patch.object(Path, 'read_text', return_value='fixture'), \
                redirect_stdout(io.StringIO()):
            handler, store = dev_preview.editor(directory, 18080)
            users = server.accounts.snapshot(db)['users'].values()
            data = io.BytesIO(b'GET /api/files HTTP/1.0\r\nHost: localhost:18080\r\n\r\n')
            output = io.BytesIO()
            handler(SimpleNamespace(makefile=lambda *args: data, sendall=output.write),
                    ('127.0.0.1', 1), None)
            output.seek(0)
            with http.client.HTTPResponse(SimpleNamespace(makefile=lambda *args: output)) as response:
                response.begin()
                self.assertEqual(response.status, 401)
        cfg = store.cfg
        self.assertFalse(cfg['collab_start'])
        self.assertEqual(cfg['roots'], [{'label': 'Practice', 'path': str(directory / 'paper')}])
        self.assertEqual({u['role'] for u in users}, {'author', 'reviewer'})
        self.assertTrue(all(u['single_use'] and u['roots'] == ['Practice'] for u in users))


@unittest.skipUnless(CLEAN, 'use --clean for local clones and loopback servers')
class Rehearsal(unittest.TestCase):
    def test_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(PATH=os.environ['PATH'], TMPDIR=tmp, HOME=tmp, GIT_CONFIG_NOSYSTEM='1',
                       GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL='file',
                       GIT_CONFIG_COUNT='2')
            for i, line in enumerate(COMMANDS[:2]):
                env[f'GIT_CONFIG_KEY_{i}'] = f'url.{ROOT}.insteadOf'
                env[f'GIT_CONFIG_VALUE_{i}'] = line.split()[-1]
            parent = Path(tmp)
            for i in range(2):
                cwd = parent / str(i)
                cwd.mkdir()

                def run(cmd, answer=''):
                    return subprocess.run(shlex.split(cmd), cwd=cwd, env=env, check=True,
                                          text=True, input=answer, stdout=subprocess.PIPE).stdout

                run(COMMANDS[i])
                cwd /= COMMANDS[2].split()[1]
                self.assertEqual(run('git status --porcelain'), '')
            if run('git branch --show-current').strip() != 'main':
                run('git branch main HEAD')
            for line in COMMANDS[3:8]:
                run(line)
            for line in COMMANDS[8:10]:
                self.preview(line, cwd, env)
            run(COMMANDS[10])
            run('python3 -B tools/records.py check')
            run('python3 -B tools/idea_map.py --check')
            with (cwd / 'CONTRIBUTING.md').open('a') as f:
                f.write('\nOffline fixture.\n')
            for line in COMMANDS[11:]:
                result = run(line, 'y\n')
            self.assertIn('River Finch <river-finch@example.invalid>', result)
            output = run('git format-patch main --stdout')
            (cwd / 'change.patch').write_text(output)
            self.assertIn('Offline fixture.', output)

    def preview(self, line, cwd, env):
        with subprocess.Popen(shlex.split(line), cwd=cwd, env=env, text=True,
                              stdout=subprocess.PIPE) as process:
            try:
                for _ in range(2 if line.endswith('editor') else 1):
                    url = process.stdout.readline().strip().split()[-1]
                    self.assertTrue(url.startswith('http://localhost:'))
                    with build_opener(ProxyHandler({})).open(url, timeout=10) as response:
                        self.assertEqual(response.status, 200)
                        if line.endswith('site'):
                            self.assertIn(b'Contribute code', response.read())
            finally:
                process.send_signal(signal.SIGINT)
                process.wait(timeout=10)
            self.assertEqual(process.returncode, 0)


if __name__ == '__main__':
    unittest.main()
