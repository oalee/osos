#!/usr/bin/env python3
"""Send branch commits for private OSOS review. No push, local state or configuration changes."""
if __package__:
    from . import brand
else:
    import brand
import argparse
import getpass
import hashlib
from http.client import HTTPSConnection, HTTPException
import json
import re
import subprocess
import sys
import warnings

HOST = 'ososcience.duckdns.org'
URL = '/account/propose/'
LIMIT = 200_000


def git(*args):
    return subprocess.check_output(['git', '--no-pager', *args], stderr=subprocess.DEVNULL,
                                   env={'PATH': '/usr/bin:/bin', 'GIT_CONFIG_NOSYSTEM': '1',
                                        'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_OPTIONAL_LOCKS': '0',
                                        'LC_ALL': 'C.UTF-8'})


def collect(title, why):
    branch = git('symbolic-ref', '--short', 'HEAD').strip()
    if branch == b'main':
        raise ValueError('Make a branch first.')
    if git('rev-list', '--merges', 'refs/heads/main..HEAD'):
        raise ValueError('Send a branch without merge commits.')
    raw = git('format-patch', '--stdout', '--no-signature', '--no-ext-diff', '--no-textconv',
              '--no-renames', '--no-cover-letter', 'refs/heads/main..HEAD')
    if not raw or len(raw) > LIMIT:
        raise ValueError('Commit a text change on this branch. The patch limit is 200 KB.')
    return dict(title=title, why=why or title, credit='yes', patch=raw.decode(),
                branch=hashlib.sha256(branch).hexdigest())


def send(payload):
    connection = HTTPSConnection(HOST, timeout=90)
    try:
        connection.request('POST', URL, json.dumps(payload, ensure_ascii=False).encode(),
                           {'Content-Type': 'application/json'})
        response = connection.getresponse()
        if response.status != 201:
            raise ValueError({403: 'Get a fresh one-time code.', 404: 'Submissions are closed.',
                              429: 'Check the open branch or try again later.',
                              503: 'Checks are unavailable.'}.get(response.status, 'Check the patch and title.'))
        return json.loads(response.read(4096))
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--title', required=True)
    parser.add_argument('--why', help='What changed and how you tested it')
    args = parser.parse_args()
    try:
        payload = collect(args.title, args.why)
        for initial, zone in re.findall(r'^From: (.).*\nDate: .*([+-]\d{4})$', payload['patch'], re.M):
            print('Found in your patch', initial if initial.isalpha() else '•', '••• <•••@•••>', zone)
        print(f'{brand.EN} replaces commit identities with the pen name and no-reply address shown on your account, at 00:00 UTC.')
        print('Remove private details from the diff. Entering a code sends this branch and agrees to pen-name credit.')
        print(f'Get a one-time code at https://{HOST}/account/')
        with warnings.catch_warnings():
            warnings.simplefilter('error', getpass.GetPassWarning)
            payload['code'] = getpass.getpass('One-time code: ').strip()
        if not re.fullmatch('[a-zA-Z0-9_-]{43}', payload['code']):
            raise ValueError('Check the code.')
        result = send(payload)
        print('Stored as', result['author'], '· 00:00 UTC')
        print('Round', result['round'], '·', 'tests passed' if result['tests'] else 'tests failed')
        print(f'https://{HOST}' + result['url'])
        print('Keep your private receipt', result['receipt'])
        return 0
    except subprocess.CalledProcessError:
        print('Run from a clone with a local main branch and a checked-out topic branch.', file=sys.stderr)
    except (OSError, EOFError, HTTPException, getpass.GetPassWarning, UnicodeError, json.JSONDecodeError, KeyError):
        print('Could not send or confirm. Check your account before retrying.', file=sys.stderr)
    except ValueError as exc:
        print(exc, file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
