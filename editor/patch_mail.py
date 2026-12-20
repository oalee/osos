"""Strict text-only format-patch subset. Rebuild mail instead of editing headers."""
from email.header import Header
from email.parser import Parser
from email import policy
from email.utils import parseaddr
import re

import identity
from say import join_requests, request_guard
from tools import privacy_scan

LIMIT = 200_000
FILE = re.compile(r'diff --git a/([a-zA-Z0-9_./-]+) b/\1$')


def safe(text):
    words = privacy_scan.words()
    value = privacy_scan.norm(text)
    if (not words or request_guard.PRIVATE_DETAIL.search(value)
            or any(word in value for word in words) or re.search(
            r'[\w.+-]@[\w.-]|/(?:home|users|tmp|root|var|mnt)/|file://|[a-z]:\\|\bwlf\b', value)):
        raise ValueError()


SPLIT = re.compile(r'(?m)^From (?:[0-9a-f]{40}|[0-9a-f]{64}) Mon Sep 17 00:00:00 2001\n')
HUNK = re.compile(r'@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@.*')
STAMP = 'Mon, 17 Sep 2001 00:00:00 +0000'


def validate(block):
    lines = iter(block.split('\n'))
    match = FILE.fullmatch(next(lines))
    if not match:
        raise ValueError()
    path = match[1]
    parts = path.split('/')
    if (len(path) > 512 or len(parts) > 32
            or any(part.startswith('.') or not part or len(part) > 255 for part in parts)
            or re.search(r'(?i)wlf|invites|privacy-words|\.local(?:\.|$)', path)):
        raise ValueError()
    line = next(lines, '')
    if re.fullmatch(r'(?:new|deleted) file mode 100(?:644|755)', line):
        line = next(lines, '')
    if re.fullmatch(r'index [a-f0-9]+\.\.[a-f0-9]+(?: 100(?:644|755))?', line):
        line = next(lines, '')
    if (line not in ('--- /dev/null', '--- a/' + path)
            or next(lines, '') not in ('+++ /dev/null', '+++ b/' + path)):
        raise ValueError()
    old = new = 0
    hunks = 0
    for line in lines:
        if line == r'\ No newline at end of file':
            continue
        if not old and not new and (m := HUNK.fullmatch(line)):
            old, new = (int(n or '1') for n in m.groups())
            hunks += 1
        elif line.startswith((' ', '+', '-')):
            old -= line[0] != '+'
            new -= line[0] != '-'
        else:
            raise ValueError()
        if min(old, new) < 0:
            raise ValueError()
    if old or new or not hunks:
        raise ValueError()


def validate_diff(body):
    if len(body.encode()) > LIMIT or body.count('\ndiff --git ') >= 128:
        raise ValueError()
    for block in re.split(r'\n(?=diff --git )', body):
        validate(block)


def parse(text, description=""):
    if not isinstance(text, str) or len(text.encode()) > LIMIT:
        raise ValueError()
    text = text.replace('\r\n', '\n')
    join_requests.field(text, LIMIT, True)
    messages = SPLIT.split(text)
    if not messages[0]:
        messages.pop(0)
    if not 1 <= len(messages) <= 32:
        raise ValueError()
    changes, found = [], []
    for mail in messages:
        envelope, sep, body = mail.partition('\ndiff --git ')
        if not sep or '\n---\n' not in envelope + '\n':
            raise ValueError()
        header = Parser(policy=policy.default).parsestr(envelope, headersonly=True)
        if any(len(header.get_all(k, [])) != 1 for k in ('From', 'Date', 'Subject')):
            raise ValueError()
        name, address = parseaddr(str(header['From']))
        zone = re.search(r'[+-]\d{4}$', str(header['Date']))
        if not address or not zone:
            raise ValueError()
        # Reject the sender's mail identity repeated in commit text or file contents.
        body = 'diff --git ' + re.sub(r'\n-- \n[0-9][^\n]*\n*\Z', '', body).rstrip('\n')
        if len(name) >= 4 and privacy_scan.norm(name) in privacy_scan.norm(body + '\n' + description):
            raise ValueError()
        found.append(f'{name[:1]}••• <{address[:1]}•••@•••> · {zone[0]}')
        validate_diff(body)
        changes.append(body + '\n')
    return changes, found


def diff_only(text):
    return ''.join(parse(text)[0])


def author(user):
    name = identity.public(user['name'], 40)
    if not name or not identity.valid_handle(user['account']):
        raise ValueError()
    return f'{name} <{user["account"]}@users.osos.invalid>'


def description(data):
    title = join_requests.field(data['title'], 120)
    why = join_requests.field(data['why'].replace('\r\n', '\n'), 2000, True)
    if not title or not why or data.get('credit') != 'yes':
        raise ValueError()
    return title, why


def prepare(data, user):
    title, why = description(data)
    changes, found = parse(data['patch'], title + '\n' + why)
    return values(user, title, why, changes), found


def values(user, title, why, changes):
    if not isinstance(changes, list) or not 1 <= len(changes) <= 32:
        raise ValueError()
    diff = ''.join(changes)
    if len(diff.encode()) > LIMIT or diff.count('diff --git ') > 128:
        raise ValueError()
    for change in changes:
        validate_diff(change.rstrip('\n'))
    safe('\n'.join((title, why, diff, user['name'], user['account'])))
    return dict(title=title, text=why, new=diff, credit=user['name'], pseudonym=user['name'],
                author=author(user), source='', ai_model='', metoo=False, submitted_by=user['id'],
                changes=changes)


def download(row):
    # No source hashes, author trailers, signatures or original clock.
    address = row['author'].split(' <', 1)[1]
    name = Header(row['credit'], 'utf-8').encode()
    subject = Header(row['title'], 'utf-8').encode()
    return ''.join(f'From {"0"*40} Mon Sep 17 00:00:00 2001\n'
                   f'From: {name} <{address}\nDate: {STAMP}\nSubject: [PATCH] {subject}\n'
                   'MIME-Version: 1.0\nContent-Type: text/plain; charset=UTF-8\n'
                   f'Content-Transfer-Encoding: 8bit\n\n---\n{diff}\n'
                   for diff in row['changes'])
