"""Scratch-only say backend for deploy/preview.Caddyfile. No live CLI defaults."""
import fcntl
import os
from pathlib import Path
from socketserver import ThreadingUnixStreamServer
import stat
import tempfile

import server


def configure(root):
    scratch = root / 'site/_build/say-preview-private'
    if scratch.resolve() != scratch:
        raise ValueError('unsafe preview directory')
    scratch.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = scratch.stat()
    if info.st_uid != os.getuid() or info.st_mode & 0o022:
        raise ValueError('unsafe preview permissions')
    # One new private directory per process, so old queues, locks, invites
    # and temporary files (including links) are never opened.
    session = Path(tempfile.mkdtemp(dir=scratch))
    server.PENDING = str(session / 'pending.jsonl')
    server.INVITES = str(session / 'invites.json')
    server.SITE = 'preview'
    return scratch


class PreviewHandler(server.H):
    def addr(self):
        return 'preview'


def main():
    os.umask(0o077)
    scratch = configure(Path(__file__).resolve().parents[1])
    fd = os.open(scratch, os.O_DIRECTORY | os.O_NOFOLLOW)
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    path = scratch / 'preview.sock'
    if path.exists() and stat.S_ISSOCK(path.lstat().st_mode):
        path.unlink()
    with ThreadingUnixStreamServer(str(path), PreviewHandler) as backend:
        backend.serve_forever()


if __name__ == '__main__':
    main()
