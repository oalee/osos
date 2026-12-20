"""Disposable contributor previews. AI draft, not reviewed by a person."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def site(directory):
    import how_page
    import tasks

    tasks.build(directory)
    how_page.build(str(directory))
    shutil.copy(ROOT / 'shell/shell.css', directory / 'en/_app')
    shutil.copytree(ROOT / 'assets', directory / 'assets')
    for ext in ('js', 'css'):
        shutil.copy(ROOT / f'shell/topbar.{ext}', directory / f'assets/osos-topbar.{ext}')
    return partial(SimpleHTTPRequestHandler, directory=directory)


def editor(directory, port):
    # Set paths before importing the editor, which reads them at import time.
    database = directory / 'accounts.db'
    database.touch(mode=0o600, exist_ok=False)
    os.environ.update(OSOS_EDITOR_DB=str(database), OSOS_PRIVACY_LISTS=os.devnull,
                      OSOS_EDITOR_USERS=str(directory / 'unused.json'), OSOS_SIGNUP='invite')
    sys.path.insert(0, str(ROOT / 'editor'))
    import server

    if server.accounts.DB != str(database):
        raise RuntimeError('Start the dev editor in a fresh Python process')
    with server.accounts.connect(write=True) as db:
        server.accounts.initialize(db)
    cfg = dict(roots=[dict(label='Practice', path=str(directory / 'paper'))],
               review_dir=str(directory / 'review'), osos_root=str(directory),
               collab_start=False, collab_port=0)
    server.sandbox.seed(directory / 'paper')
    store = server.Store(cfg)
    for name, role in [('Finch', 'author'), ('Robin', 'reviewer')]:
        _, link = server.auth.create(name, role, ['Practice'], single_use=True)
        print(f'{name} ({role}) http://localhost:{port}/i/{link}', flush=True)
    return server.make_handler(store, port, 'localhost:' + str(port)), store


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['site', 'editor'])
    mode = parser.parse_args().mode
    with tempfile.TemporaryDirectory(prefix='osos-') as tmp, ThreadingHTTPServer(
            ('127.0.0.1', 0), SimpleHTTPRequestHandler) as http:
        directory = Path(tmp)
        port = http.server_port
        if mode == 'site':
            http.RequestHandlerClass = site(directory)
            print(f'http://localhost:{port}/en/contribute/code/', flush=True)
        else:
            http.RequestHandlerClass, store = editor(directory, port)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            if mode == 'editor':
                store.flush()


if __name__ == '__main__':
    main()
