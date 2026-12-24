"""FP-20 private push receiver. Call inside the trusted OSOS adapter only.

The adapter owns a disposable bare repository with a pinned refs/heads/main
and the incoming objects. Discard it on *both* outcomes. This is a virtual
ref receiver, never a pre-receive hook that allows ordinary ref writes.
"""
from editor_brand import brand
import hashlib
import os
import re
import select
import sqlite3
import subprocess
import time

import features
import patch_mail
import platform_proposals as intake
from say import join_requests
from tools import propose

OID = r'(?:[0-9a-f]{40}|[0-9a-f]{64})'
HOST = re.compile(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}')


class WrongIdentity(ValueError):
    pass


def git(repo, *args):
    """Bound even rejected output. Never inherit a service environment."""
    env = dict(PATH='/usr/bin:/bin', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='', LC_ALL='C')
    with subprocess.Popen(['git', '--git-dir=.', '--no-replace-objects', *args], cwd=repo, env=env,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as proc:
        try:
            end = time.monotonic() + 5
            out = bytearray()
            while len(out) <= patch_mail.LIMIT:
                remaining = end - time.monotonic()
                if remaining <= 0 or not select.select([proc.stdout], [], [], remaining)[0]:
                    raise RuntimeError()
                block = os.read(proc.stdout.fileno(), 65536)
                if not block:
                    if proc.wait(timeout=1):
                        raise ValueError()
                    return out.decode('utf-8')
                out.extend(block)
            raise ValueError()
        finally:
            if proc.poll() is None:
                proc.kill()


def parent(repo, oid, author, read):
    # cat-file commit alone would peel a tag. Read actual headers, never
    # mailmap names, formatted log output or From lines in commit messages.
    if read(repo, 'cat-file', '-t', oid) != 'commit\n':
        raise ValueError()
    raw = read(repo, 'cat-file', 'commit', oid)
    headers, sep, _ = raw.partition('\n\n')
    lines = headers.split('\n')
    if not sep or '\0' in headers or len(lines) < 4:
        raise ValueError()
    if not re.fullmatch('tree ' + OID, lines[0]) or not re.fullmatch('parent ' + OID, lines[1]):
        raise ValueError()
    if len(lines[1][7:]) != len(oid) or any(line.startswith(('tree ', 'parent ')) for line in lines[2:]):
        raise ValueError()
    for i, key in enumerate(('author', 'committer'), 2):
        expected = key + ' ' + re.escape(author) + r' [0-9]+ [+-][0-9]{4}'
        if not re.fullmatch(expected, lines[i]) or any(line.startswith(key + ' ') for line in lines[4:]):
            raise WrongIdentity()
    return lines[1][7:]


def changes(repo, tip, author):
    base = git(repo, 'rev-parse', '--verify', 'refs/heads/main').rstrip('\n')
    return series(repo, base, tip, author)


def series(repo, base, tip, author, *, check_tree=None, read=None):
    """Validate a linear series from a trusted pin, including intermediate edits."""
    read = read or git
    if (not re.fullmatch(OID, base) or not re.fullmatch(OID, tip)
            or len(base) != len(tip) or tip == base):
        raise ValueError()
    # Check the whole series before producing even the first diff.
    pairs = []
    while tip != base:
        if len(pairs) >= 32:
            raise ValueError()
        prev = parent(repo, tip, author, read)
        pairs.append((prev, tip))
        tip = prev

    result = []
    size = 0
    for old, new in reversed(pairs):
        if check_tree:
            check_tree(repo, new)
        diff = read(repo, 'diff', '--no-ext-diff', '--no-textconv', '--no-renames',
                   '--no-color', '--no-relative', old, new, '--')
        size += len(diff.encode())
        if size > patch_mail.LIMIT or not diff.endswith('\n'):
            raise ValueError()
        join_requests.field(diff, patch_mail.LIMIT, True)
        patch_mail.validate_diff(diff[:-1])
        result.append(diff)
    return result


def receive(cfg, repo, command, *, host, code, title, why, credit, lang='en'):
    """Return (exit status, private reply). host is the trusted listener name.

    code is the one-use OSOS login from the private authentication channel.
    command is one old/new/ref line. The adapter must never persist the ref,
    echo credentials, or forward any other push options.
    """
    try:
        site = cfg.get('public_host', propose.HOST)
        if (not features.enabled(cfg, 'forge_push') or not isinstance(host, str)
                or host != cfg.get('forge_host') or not HOST.fullmatch(host)
                or not HOST.fullmatch(site) or host == site or not intake.enabled(cfg)):
            return 1, f'Push proposals are closed. Use the {brand.EN} account page.'
        user = intake.redeem(code)
        if not intake.eligible(user):
            return 1, f'Sign in to {brand.EN} and get a new one-time code.'
        author = patch_mail.author(user)
        match = re.fullmatch(rf'(0{{40}}|0{{64}}) ({OID}) refs/for/{user["account"]}/'
                             r'([a-zA-Z0-9_-][a-zA-Z0-9_/-]{0,99})\n?', command)
        if (not match or len(match[1]) != len(match[2]) or match[1] == match[2]
                or '//' in match[3] or match[3].endswith('/')):
            return 1, f'Send one topic branch to refs/for/<your {brand.EN} handle>/<topic>.'
        intake.limit_submission(user)
        title, why = patch_mail.description(dict(title=title, why=why, credit=credit))
        series = changes(repo, match[2], author)
        values = patch_mail.values(user, title, why, series)
        # Match tools/propose.py so either transport can send the next round.
        branch = hashlib.sha256(match[3].encode()).hexdigest()
        result = intake.submit(values, branch, 'fa' if lang == 'fa' else 'en')
        return 0, f'Review on {brand.EN} only. https://{site}{result["url"]}'
    except WrongIdentity:
        return 1, (f'Use {author} for both author and committer on every commit. '
                   'Set git config --local user.name and user.email to those values. '
                   f'Make fresh commits on a new branch from main and get a new {brand.EN} code.')
    except OverflowError:
        return 1, f'Check your open branch and round limit on {brand.EN} or try again later.'
    except (ValueError, KeyError, TypeError, AttributeError, PermissionError):
        return 1, ('Send up to 32 linear text commits from current main, at most 200 KB. '
                   'Remove private details, include a title and reason, and agree to pen-name credit.')
    except (OSError, RuntimeError, sqlite3.Error, subprocess.SubprocessError):
        return 1, f'Checks unavailable. Check your {brand.EN} account before trying again.'
