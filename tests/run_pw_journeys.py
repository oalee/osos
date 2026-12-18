"""Host launcher for tests/pw_journeys.py. Run as a fresh process in a scratch build."""
import argparse
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SLUG = 'open-science-civic-tech'
DOC = SLUG + '-paper.md'
LABEL = 'Open science paper'
PAPER = f'/en/papers/{SLUG}/'


def fixture(work):
    repo = work / 'repo'
    folder = repo / 'site/projects' / SLUG
    folder.mkdir(parents=True)
    shutil.copyfile(ROOT / 'site/projects' / SLUG / DOC, folder / DOC)
    for key in list(os.environ):
        if key.startswith(('GIT_', 'OSOS_')):
            del os.environ[key]
    words = work / 'words.txt'
    words.write_text('fixtureonlyprivateword\n')
    os.environ.update(OSOS_PRIVACY_LISTS=str(words), OSOS_EDITOR_FORCE_REMOTE='1',
                      OSOS_EDITOR_USERS=str(work / 'users.json'),
                      GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1',
                      GIT_AUTHOR_NAME='Fixture', GIT_AUTHOR_EMAIL='test@example.invalid',
                      GIT_COMMITTER_NAME='Fixture', GIT_COMMITTER_EMAIL='test@example.invalid')
    for args in (['init', '-q', '-b', 'main'], ['add', '.'],
                 ['commit', '-qm', 'The paper\n\nAI draft, not reviewed by a person.']):
        subprocess.run(['git', *args], cwd=repo, check=True)
    return dict(roots=[dict(label=LABEL, path=str(folder))], osos_root=str(repo),
                review_dir=str(work / 'review'), collab_start=False,
                proposals=dict(dir=str(work / 'copies'), allow=[LABEL],
                               papers={LABEL: dict(slug=SLUG, doc=DOC)}))


def run(work, base):
    dist = ROOT / 'site/_build/html'
    assets = {PAPER: dist / PAPER[1:] / 'index.html'}
    for rel in (f'api/papers/{SLUG}/activity.json', 'en/_app/paper-bar.css', 'en/_app/paper-bar.js'):
        assets['/' + rel] = dist / rel
    for target in [*assets.values(), ROOT / 'editor/static/app.js']:
        if not target.is_file():
            raise SystemExit(f'Missing scratch build file {target}')

    cfg = fixture(work)
    sys.path.insert(0, str(ROOT / 'editor'))
    import server
    store = server.Store(cfg)
    # Bind before choosing the editor's allowed Host. No fallback to a fixed port.
    with ThreadingHTTPServer(('127.0.0.1', 0), None) as http:
        port = http.server_port
        key = secrets.token_hex(24)
        start = LABEL + '/' + DOC
        invites = {role: server.auth.create(name, role, [LABEL], start=start)[1]
                   for role, name in [('reviewer', 'Sara Reviewer'), ('author', 'Ola Owner')]}

        class Site(server.make_handler(store, port, 'invalid.invalid')):
            def do_GET(self):
                path = urlsplit(self.path).path
                if path == '/fixture-check':
                    return self.send(200, hashlib.sha256(key.encode()).hexdigest().encode(), 'text/plain')
                if self.headers.get('X-Journey') != key:
                    return self.send_error(403)
                if path in assets:
                    file = assets[path]
                    return self.send(200, file.read_bytes(), mimetypes.guess_type(file)[0] + '; charset=utf-8')
                if path in ('/author', '/reviewer'):
                    self.path = '/i/' + invites[path[1:]]
                elif self.path.startswith('/edit/'):
                    self.path = self.path[5:]
                return super().do_GET()

            def do_POST(self):
                if self.headers.get('X-Journey') != key:
                    return self.send_error(403)
                if self.path.startswith('/edit/'):
                    self.path = self.path[5:]
                return super().do_POST()

        http.RequestHandlerClass = Site
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            script = ROOT / 'tests/pw_journeys.py'
            cmd = ['docker', 'run', '--pull=never', '--rm', '-i', '--network', 'host',
                   '-v', f'{script}:/journeys.py:ro', 'osos-pw', 'python3', '-B',
                   '/journeys.py', '--fixture', *([base] if base else [])]
            return subprocess.run(cmd, input=json.dumps([port, key]), text=True).returncode
        finally:
            http.shutdown()
            thread.join()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('BASE', nargs='?')
    with tempfile.TemporaryDirectory(prefix='osos-journeys-') as tmp:
        sys.exit(run(Path(tmp), parser.parse_args().BASE))
