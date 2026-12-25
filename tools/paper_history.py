"""Public manuscript history. Never export Git objects, review records or raw patches."""
try:
    import credit_labels
except ImportError:
    from tools import credit_labels
from html import escape
import json
import os
import re
import shutil
import subprocess

import papers
import brand
from study_words import OLD_LABEL, public_subject
from paper_versions import compare_blocks, plain

# Filter both sides BEFORE matching. The normal publication gate still applies.
PRIVATE = re.compile(
    r'https?://[^\s<>]*@[^\s<>]+|[^\s<>]*@[^\s<>]+|'
    r'(?<![\w/])(?:[A-Za-z]:[\\/]|[.~]*[\\/]|(?:[\w.-]+[\\/])+(?=[\w.-]+\.(?:md|py|yml|txt|json)))[^\s<>]+|'
    r'\b(?:[A-Z]+-\d{2,}(?:-\d+)?|[0-9a-f]{7,40})\b|\{(?:\+\+|--|~~|>>|==).*',
    re.I)


def public(text, secrets):
    for value in secrets:
        text = re.sub(r'(?<!\w)' + re.escape(value) + r'(?!\w)', '…', text, flags=re.I)
    return PRIVATE.sub('…', text)


def snapshot(text, draft, secrets):
    blocks = []

    def collect(first, last, html):
        value = plain(html)
        if not value:
            return
        tag = re.match(r'<(\w+)', html)[1]
        anchor = re.search(r' id="([^"]+)"', html) if tag == 'p' else None
        blocks.append(((first, last), anchor[1] if anchor else None, [tag, public(value, secrets)]))

    papers.manuscript(papers.strip_marks(text), draft, collect)
    return blocks


def profiles(root):
    names = {}
    for file in (root / 'site/people').glob('*.yml'):
        profile = papers.read(file)
        name = profile.get('display_name')
        if credit_labels.is_test(profile):
            # Keep suppressed aliases for summary redaction and distinguish
            # test accounts from deleted contributors.
            names['account:' + file.stem] = None
            for key in (profile.get('id'), file.stem, name):
                if key:
                    names[key.casefold()] = None
            continue
        if name and profile.get('show', {}).get('commits', True) and not PRIVATE.search(name):
            marked = credit_labels.byline(profile, plain=True)
            names['account:' + file.stem] = marked
            if file.stem == 'maintainer':
                names['osos maintainer'] = marked
            if profile.get('platform_account'):
                # Use the stable, public address only. An old alias or a matching
                # byline is not consent to connect those identities.
                continue
            for key in (profile.get('id'), file.stem, name):
                if key:
                    names[key.casefold()] = marked
    return names


def metadata(author, day, message, names, proposals, secrets, ai_source, trail=False):
    def values(key):
        return re.findall(r'^(?:OSOS-)?(?:' + key + r'):[ \t]*(.+)$', message, re.I | re.M)

    changes = [value.strip().lower() for value in values('Change')]
    change = next(iter(changes), '')
    if trail and any(value not in {'accept', 'accepted', 'edit', 'version', 'restore', 'publish'}
                     for value in changes):
        return
    if change in {'request', 'comment', 'suggest', 'marks', 'raise', 'discuss', 'withdraw',
                  'copy', 'reject', 'decline'}:
        return
    suggested = values('Suggested-by|Proposed-by|Contributor|Author')
    credits = (suggested or [author]) + values('Co-authored-by')
    people = []
    # A missing platform profile after deletion gets generic credit. Do
    # not let another person's matching byline re-identify that account.
    addresses = values('Account-credit')
    if addresses:
        credits = []
        for address in addresses:
            test = f'Account-credit: {address.strip()}\nTest-account: TEST' in message
            if test:
                continue
            missing = 'a former contributor'
            pen = names.get('account:' + address.strip(), missing)
            if pen and pen not in people:
                people.append(pen)
    for value in credits:
        pen = value.split('<')[0].strip().casefold()
        if names.get(pen) and names[pen] not in people:
            people.append(names[pen])
    ai = bool(re.search(r'\b(?:AI draft|Claude|Codex|ChatGPT|GPT-\d)|^(?:OSOS-)?(?:Made-by|AI):\s*(?:AI|yes)',
                        message + '\n' + author, re.I | re.M))
    if not change and not values('Made-by') and not suggested and ai_source:
        ai = True
    numbers = []
    if change in ('accept', 'accepted') or values('Change-request|Proposal'):
        for key in values('Change-request|Proposal') or values('Thread'):
            for item in key.split(','):
                if item.strip():
                    numbers.append(proposals.setdefault(item.strip(), len(proposals) + 1))
    title = message.splitlines()[0] if message else ''
    # Editor subjects often prefix a private account and end with the document path.
    if values('Doc') or title.startswith(author + ':'):
        title = title.partition(':')[2].strip() or title
    title = public(title, secrets | ({author} if author.casefold() not in names else set()))
    if len(title) > 180:
        title = title[:180].rsplit(' ', 1)[0] + '…'
    return dict(day=day, people=people, ai=ai, proposals=numbers, summary=brand.prose(public_subject(title)))


def history(root, source, draft=None, parse=snapshot):
    filename = source.relative_to(root).as_posix()
    if 'wlf-propaganda' in source.parts:
        return
    trail = os.environ.get('OSOS_PARAGRAPH_TRAIL') == '1'

    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root, text=True)

    if subprocess.run(['git', 'cat-file', '-e', 'HEAD:' + filename], cwd=root,
                      stderr=subprocess.DEVNULL).returncode:
        return
    # Follow the public integration line, never the individual saves on
    # the other side of a merge into it.
    ancestry = ['--first-parent'] if trail else []
    log = git('log', *ancestry, '--topo-order', '--no-patch', '--format=%H%x00%as%x00%an%x00%B%x00',
              '-L', '1,:' + filename)
    fields = log.split('\0')[:-1]
    commits = [fields[i:i+4] for i in range(0, len(fields), 4)]
    names = profiles(root)
    secrets = {key for key, name in names.items() if not name or (key != name.casefold() and key != 'maintainer')}
    for _, _, _, message in commits:
        for value in re.findall(r'^(?:OSOS-)?(?:Thread|Change-request|Proposal): (.+)$', message, re.M | re.I):
            secrets.update(x.strip() for x in value.split(',') if x.strip())
    # Each current block inherits references to earlier edits. Splits share
    # references and merges take their union, without duplicating diff text.
    previous, paths, events, proposals = [], [], [], {}
    stopped = set()
    for sha, day, author, message in reversed(commits):
        raw = git('show', sha.strip() + ':' + filename)
        # Withhold the old label before computing diffs, preserving paragraph credit.
        if parse is myst_snapshot:
            raw = OLD_LABEL.sub('…', raw)
        current = parse(raw, draft, secrets)
        if [b[2] for b in current] == [b[2] for b in previous]:
            continue
        ai_source = re.search(r'^\s*made_by: *["\x27]?AI\b', raw.partition('\n---\n')[0], re.M)
        event = metadata(author, day, message, names, proposals, secrets, ai_source, trail)
        if not event:
            continue
        pair = [[block[2] for block in blocks] for blocks in (previous, current)]
        rows = compare_blocks(pair + ['trail' if trail else True])
        updated = [[] for _ in current]
        cut = set()
        changes = []
        for kind, old, new, parts, *flags in rows:
            ambiguous = trail and flags[0]
            lineage = set()
            if old:
                for path in paths[old[0]:sum(old)]:
                    lineage.update(path)
            if kind != 'same':
                lineage.add((len(events), len(changes)))
                changes.append([kind, parts])
            if new:
                for i in range(new[0], sum(new)):
                    # The boundary diff itself can quote the wrong predecessor.
                    # Keep it in the document diff only. Later clear edits
                    # inherit the stop notice along with their own credit.
                    if ambiguous or (old and old[0] in stopped):
                        cut.add(i)
                    if not ambiguous:
                        updated[i] = sorted(lineage, reverse=True)
        if changes:
            if event['proposals']:
                # Only a containing release tag establishes inclusion. Several
                # decisions can share a day, and the draft can be ahead of it.
                prefix = 'paper/' + source.parent.name + '/v'
                tags = git('tag', '--contains', sha.strip(), '--list', prefix + '*')
                numbers = [int(t[len(prefix):]) for t in tags.splitlines() if t[len(prefix):].isdigit()]
                if numbers:
                    event['version'] = min(numbers)
            events.append(dict(event, edits=changes))
        previous, paths, stopped = current, updated, cut
    # Never attach a stale paragraph's credit to an uncommitted preview.
    rendered = parse(source.read_text(), draft, secrets)
    if not events or [b[2] for b in rendered] != [b[2] for b in previous]:
        return
    paragraphs = {}
    stops = set()
    for i, (_, anchor, _) in enumerate(rendered):
        if not anchor:
            continue
        if trail and anchor in paragraphs:
            stops.add(anchor)
            paragraphs[anchor] = []
            continue
        paragraphs[anchor] = paths[i]
        if i in stopped:
            stops.add(anchor)
    data = dict(events=events, paragraphs=paragraphs)
    if trail:
        data['stopped'] = sorted(stops)
    return data


STYLE = '<link rel="stylesheet" href="/en/_app/paper-history.css">'
KINDS = dict(added='افزوده', changed='ویرایش', removed='حذف', split='تقسیم', merged='ادغام', moved='جابه‌جایی')


def describe(event, fa):
    people = [name.replace('a former contributor', 'مشارکت‌کنندهٔ پیشین')
              if fa and name in ('a former contributor', 'TEST a former contributor') else name
              for name in event['people']]
    people = [credit_labels.human_readable(name) for name in people]
    if event['ai']:
        people.append('هوش مصنوعی' if fa else 'AI')
    labels = ['، '.join(people) if fa else ', '.join(people)]
    if not labels[0]:
        labels[0] = 'مشارکت‌کننده' if fa else 'Contributor'
    for number in event['proposals']:
        labels.append(('پیشنهاد پذیرفته‌شدهٔ ' if fa else 'Accepted proposal ') + str(number))
    return ' · '.join(labels)


def diff_html(edits, fa):
    result = []
    for kind, parts in edits:
        result.append('<p><strong>' + (KINDS[kind] if fa else kind.capitalize()) +
                      '</strong></p><p lang="en" dir="ltr">')
        for tag, text in parts:
            safe = escape(text)
            if tag:
                label = ('افزوده' if fa else 'Added') if tag == 'ins' else ('حذف' if fa else 'Removed')
                safe = f'<span class="ph-hidden" lang="{"fa" if fa else "en"}">{label}</span><{tag}>{safe}</{tag}>'
            result.append(safe)
        result.append('</p>')
    return ''.join(result)


def build(root, dist, source, paper, url, parse=snapshot):
    if 'wlf-propaganda' in url.split('/') or paper.get('blind'):
        return ''
    data = history(root, source, papers.label_for(paper, False), parse)
    if not data:
        return ''
    for suffix in ('css', 'js'):
        name = 'paper-history.' + suffix
        shutil.copyfile(papers.ROOT/'shell'/name, dist/'en/_app'/name)
    folder = papers.path(dist, url).parent
    folder.mkdir(parents=True, exist_ok=True)
    (folder/'history.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    for fa in (False, True):
        base = url.replace('/en/', '/fa/') if fa else url
        route = base + 'changes/'
        title = 'تغییرها' if fa else 'Changes'
        back = papers.link(base, paper['title_fa' if fa else 'title'])
        other = papers.link(route.replace('/fa/', '/en/') if fa else route.replace('/en/', '/fa/'),
                            'English' if fa else 'فارسی')
        rows = []
        for n, event in reversed(list(enumerate(data['events'], 1))):
            detail = route + str(n) + '/'
            heading = (f'<time dir="ltr">{event["day"]}</time> · {escape(describe(event, fa))}'
                       f'<p dir="auto" lang="en">{escape(event["summary"])}</p>')
            label = 'مشاهدهٔ تفاوت‌ها' if fa else 'View diff'
            rows.append(f'<li>{heading}{papers.link(detail, label)}</li>')
            papers.page(dist, detail, label, STYLE + papers.link(route, title) +
                        f'<h1>{label}</h1>{heading}<div class="ph-diff">' +
                        diff_html(event['edits'], fa) + '</div>')
        papers.page(dist, route, title, STYLE + back + ' · ' + other +
                    f'<h1>{title}</h1><ol class="ph-list" reversed>{"".join(rows)}</ol>')
    return STYLE + f'<script defer src="/en/_app/paper-history.js" data-history="{escape(url)}history.json"></script>'


def myst_snapshot(text, draft, secrets):
    """The original design paper uses one paragraph or list item per line."""
    blocks = []
    offset = text.index('\n---\n') + 5 if text.startswith('---\n') else 0
    for line, raw in enumerate(papers.strip_marks(text[offset:]).splitlines(), text.count('\n', 0, offset) + 1):
        raw = raw.strip()
        if not raw or raw.startswith((':::', ':alt:', '<!--', '---')):
            continue
        kind = 'h2' if raw.startswith('#') else 'table' if raw.startswith('|') else 'p'
        raw = re.sub(r'^(?:[-*]|\d+\.|#+)\s+(?:\[[ x]\] )?', '', raw)
        raw = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', raw)
        value = plain(papers.inline(brand.prose(raw)))
        blocks.append(((line, line), f'paragraph-{len(blocks)+1}' if kind == 'p' else None,
                       [kind, public(value, secrets)]))
    return blocks


MYST_P = re.compile(r'<p(?: lang="en" dir="ltr")?>(.*?)</p>', re.S)


def myst_keys(blocks, html):
    def norm(text):
        return re.sub(r'\W', '', brand.prose(text).casefold())
    available = {}
    for _, key, (_, value) in blocks:
        if key:
            available.setdefault(norm(value), []).append(key)
    keys = []
    for match in MYST_P.finditer(html):
        options = available.get(norm(plain(match[1])))
        keys.append(options.pop(0) if options else None)
    return keys


def annotate_myst(dist, url, source):
    """Match English text first. Only pair the translated edition with identical structure."""
    keys = None
    for route in (url, url.replace('/en/', '/fa/')):
        path = papers.path(dist, route)
        before, sep, body = path.read_text().partition(papers.END)
        main, end, rest = body.partition('</main>')
        main = re.sub(r' data-history-key="paragraph-\d+"', '', main)
        if keys is None:
            keys = myst_keys(myst_snapshot(source.read_text(), None, []), main)
        elif len(keys) != len(MYST_P.findall(main)):
            continue
        indices = iter(keys)

        def mark(match):
            key = next(indices)
            return match[0].replace('<p', f'<p data-history-key="{key}"', 1) if key else match[0]

        path.write_text(before + sep + MYST_P.sub(mark, main) + end + rest)
