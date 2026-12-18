#!/usr/bin/env python3
"""Offline R9 audit. Run from a trusted checkout on stationary local copies.

OSOS_PRIVACY_LISTS=/private/list python3 -B tools/public_history.py \
    --repo COPY --build OUTPUT --logs LOG_COPY
Repeat inputs as needed. Default history includes all local refs and HEAD.
Use --ref refs/remotes/origin/main (repeatable) to narrow a single repo.
Exit 1 for matches, 2 for incomplete input, 0 for no text matches.
Counts are matching list entries per distinct blob, metadata record or file.
Binary content gets a separate inventory count and requires manual review.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

import privacy_scan


def protected(path):
    name = Path(path).name.lower()
    return (name in {'.privacy-words.txt', 'privacy-words.txt', 'invites.local.txt',
                     'users.local.json', 'invites.json', '.env'} or
            'token' in name and not name.endswith('.png'))


def run(cmd, data=None, cwd=None):
    return subprocess.run(cmd, input=data, cwd=cwd, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, check=True,
                          env=dict(os.environ, GIT_NO_LAZY_FETCH='1',
                                   GIT_ALLOW_PROTOCOL='', GIT_NO_REPLACE_OBJECTS='1')).stdout


class Audit:
    def __init__(self):
        self.counts = Counter()
        self.paths = Counter()
        self.cache = {}

    def record(self, kind, path, count):
        self.counts[kind] += 1
        if count:
            self.counts['hits'] += count
            self.paths[path] += count

    def name(self, path):
        hits = privacy_scan.scan(path)
        if hits:
            self.record('names', '[withheld]', hits)
            return '[withheld]'
        return path

    def content(self, path, data):
        key = hashlib.sha256(data).digest()
        if key not in self.cache:
            if data.startswith(b'%PDF-'):
                data = run(['pdftotext', '-', '-'], data) + run(['pdfinfo', '-'], data)
            binary = b'\0' in data
            self.cache[key] = binary, privacy_scan.scan(data.decode('utf8', 'replace'))
        binary, hits = self.cache[key]
        self.record('binary' if binary else 'text', path, hits)

    def files(self, root, prefix='', logs=False):
        if root.is_symlink():
            self.counts['errors'] += 1
        elif root.is_dir():
            for child in root.iterdir():
                self.files(child, prefix + child.name + '/', logs)
        elif root.is_file() and not protected(root):
            data = root.read_bytes()
            if logs:
                # Access logs often URL-encode queries or JSON-escape Persian.
                text = unquote(data.decode(errors='replace'))
                decoded = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m[1], 16)), text)
                data += b'\n' + decoded.encode(errors='replace')
            self.content(self.name(prefix.rstrip('/') or root.name), data)
        else:
            self.counts['errors'] += 1

    def history(self, repo, refs):
        def git(*args):
            return run(['git', *args], cwd=repo)

        if git('rev-parse', '--show-prefix').strip():
            raise ValueError
        if git('rev-parse', '--is-shallow-repository').strip() != b'false':
            raise ValueError
        tips = refs or ['--all', 'HEAD']
        commits = git('rev-list', *tips).splitlines()
        if not commits:
            raise ValueError
        names = refs or git('for-each-ref', '--format=%(refname)').decode().splitlines()
        tags = set()
        for name in names:
            self.name(name)
            oid = git('rev-parse', '--verify', name).strip()
            while git('cat-file', '-t', oid).strip() == b'tag':
                if oid in tags:
                    break
                tags.add(oid)
                tag = git('cat-file', 'tag', oid)
                self.record('tags', '[tag]', privacy_scan.scan(tag.decode(errors='replace')))
                oid = tag.splitlines()[0].split()[1]
            git('rev-parse', '--verify', name + '^{commit}')

        blobs = defaultdict(set)
        for commit in commits:
            meta = git('cat-file', 'commit', commit)
            self.record('commits', '[commit]', privacy_scan.scan(meta.decode(errors='replace')))
            for row in git('ls-tree', '-rz', commit).split(b'\0')[:-1]:
                fields, path = row.split(b'\t', 1)
                _, kind, oid = fields.split()
                if kind != b'blob':
                    self.counts['errors'] += 1
                    continue
                blobs[oid].add(path.decode(errors='replace'))
        safe = {p: self.name(p) for p in {p for paths in blobs.values() for p in paths}}
        # Request only eligible objects, in bounded batches. Never check out a
        # historical tree or run repository filters, hooks or external diffs.
        eligible = []
        for oid, paths in blobs.items():
            if any(map(protected, paths)):
                self.counts['errors'] += 1
            else:
                eligible.append(oid)
        for start in range(0, len(eligible), 16):
            batch = eligible[start:start + 16]
            data = run(['git', 'cat-file', '--batch'], b'\n'.join(batch) + b'\n', repo)
            stream = io.BytesIO(data)
            for oid in batch:
                actual, kind, size = stream.readline().split()
                if actual != oid or kind != b'blob':
                    raise ValueError
                blob = stream.read(int(size))
                if stream.read(1) != b'\n':
                    raise ValueError
                self.content(safe[min(blobs[oid])], blob)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('repo', 'build', 'logs'):
        parser.add_argument('--' + key, action='append', type=Path, default=[])
    parser.add_argument('--ref', action='append', default=[])
    args = parser.parse_args()
    try:
        if (not all(p.is_file() for p in privacy_scan.LISTS) or not any(privacy_scan.words())
                or args.ref and (len(args.repo) != 1 or any(not r.startswith('refs/') for r in args.ref))):
            raise ValueError
    except Exception:
        print('{"errors":1}')
        return 2
    status = 0
    audit = Audit()
    for kind in ('repo', 'build', 'logs'):
        for index, root in enumerate(getattr(args, kind), 1):
            audit.counts.clear()
            audit.paths.clear()
            try:
                if kind == 'repo':
                    audit.history(root, args.ref)
                else:
                    audit.files(root, logs=kind == 'logs')
                    if not audit.counts['text'] and not audit.counts['binary']:
                        raise ValueError
            except Exception:
                audit.counts['errors'] += 1
            status = max(status, 2 if audit.counts['errors'] else int(bool(audit.paths)))
            print(json.dumps({kind: index, **audit.counts, 'paths': audit.paths}, sort_keys=True), flush=True)
    return status if args.repo or args.build or args.logs else 2


if __name__ == '__main__':
    raise SystemExit(main())
