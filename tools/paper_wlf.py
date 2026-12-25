"""Check the exact Git history before exporting any part of the study."""
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'editor'))
import wlf
if __package__:
    from . import privacy_scan
else:
    import privacy_scan


def git(repo, *args):
    result = subprocess.run(['git', '--no-replace-objects', '-C', str(repo), *args], capture_output=True)
    if result.returncode:
        raise ValueError('Manuscript repository unavailable')
    return result.stdout


# Archive material can be mirrored after scanning. Only wlf.DOCS can become copies.
PUBLIC_FILES = {
    '.gitignore', 'LICENSE', 'LICENSE-CC-BY-4.0.txt', 'LICENSE-MIT.txt', 'LOG.md',
    'PROVENANCE.md', 'README.md', 'code/README.md', 'data/README.md', 'privacy-check.sh',
    'paper/case.fa.yml', 'paper/case.yml', 'paper/research/method-evidence.md',
    'paper/wlf-data-requests.md', 'paper/wlf-data.md', 'paper/wlf-explainer.md',
    'paper/wlf-method.md', 'paper/wlf-overview.md', 'paper/wlf-process-log.md',
    'paper/wlf-propaganda-proposal.md', 'latex/ref.bib', 'latex/reportMaster.cls',
    'latex/main.tex', 'study/CHANGELOG.md',
    *('paper/' + name for name in wlf.DOCS),
    *('study/' + name + '.yml' for name in ('checks', 'dataset', 'findings', 'help', 'journey', 'method', 'paper')),
}


def public_path(name):
    return bool(name in PUBLIC_FILES or name.startswith('paper/') and wlf.figure(name[6:])
                or re.fullmatch(r'latex/sections/(?:[a-z0-9_]+\.tex|images/.+\.(?:png|jpe?g))', name)
                or re.fullmatch(r'study/runs/[a-z]+-\d{4}\.yml', name))


def audit(repo):
    """Scan all reachable paths, unique blobs and complete commits. Never return their text."""
    if not all(p.is_file() for p in privacy_scan.LISTS) or not privacy_scan.words():
        raise ValueError('Manuscript privacy check unavailable')
    if git(repo, 'rev-parse', '--is-shallow-repository').strip() != b'false':
        raise ValueError('Incomplete manuscript history')
    tip = git(repo, 'rev-parse', '--verify', 'refs/heads/main^{commit}').strip().decode()
    commits = git(repo, 'rev-list', '--all', tip).splitlines()
    blobs, paths, issues = {}, {}, set()
    for commit in commits:
        raw = git(repo, 'cat-file', 'commit', commit).decode('utf-8')
        if privacy_scan.scan(raw):
            issues.add(('commit', commit.decode()))
        for role in ('author', 'committer'):
            if not re.search('^' + role + r' OSOS maintainer <[^<>\n]+> ', raw.partition('\n\n')[0], re.M):
                issues.add(('identity', commit.decode()))
        for entry in git(repo, 'ls-tree', '-rz', commit).split(b'\0')[:-1]:
            attrs, path = entry.split(b'\t', 1)
            mode, kind, oid = attrs.split()
            if path not in paths:
                name = path.decode('utf-8', 'replace')
                if privacy_scan.scan(name) or not name.isprintable() or '\ufffd' in name:
                    issues.add(('path', '[withheld]'))
                    name = '[withheld]'
                elif not public_path(name):
                    issues.add(('private path', name))
                paths[path] = name
            name = paths[path]
            if kind != b'blob' or mode not in (b'100644', b'100755'):
                issues.add(('unsafe entry', name))
                continue
            if oid not in blobs:
                data = git(repo, 'cat-file', 'blob', oid).decode('utf-8', 'replace')
                blobs[oid] = privacy_scan.scan(data) or re.search(r'\{>>[cs][a-z0-9]+<<\}', data)
            if blobs[oid]:
                issues.add(('file', name))
    if issues:
        raise ValueError('Privacy review refused ' + ', '.join(kind + ' ' + path for kind, path in sorted(issues)))
    return tip, len(commits), len(blobs)


def timeline(repo):
    tip, _, _ = audit(repo)
    decisions = set(git(repo, 'log', '--format=%H', '--grep=^Change: accept$', tip).decode().splitlines())
    rows = []
    for line in git(repo, 'log', '--format=%H %cs', tip).decode().splitlines():
        oid, day = line.split()
        paths = git(repo, 'diff-tree', '--root', '--no-commit-id', '-r', '-z', '--name-only', oid).decode().split('\0')
        files = [p[6:] for p in paths if p.startswith('paper/')]
        sections = [n for n, doc in enumerate(wlf.DOCS) if doc in files]
        figures = any(wlf.figure(f) for f in files)
        # No raw subjects, identities, paths, or private thread numbers in the reader.
        other = []
        for prefix, labels in (
                ('study/', ('Study notes', 'یادداشت‌های پژوهش')),
                ('paper/case', ('Study summary', 'خلاصهٔ پژوهش')),
                ('paper/wlf-data', ('Data access policy', 'سیاست دسترسی به داده‌ها')),
                ('paper/wlf-method', ('Method', 'روش پژوهش')),
                ('latex/', ('Source archive', 'بایگانی منبع'))):
            if any(path.startswith(prefix) for path in paths):
                other.append(labels)
        rows.append((oid, day, sections, figures, other, oid in decisions))
    return rows


def section_name(n, fa):
    if n == 0:
        return 'معرفی مقاله' if fa else 'Paper overview'
    if n == 9:
        return 'منابع' if fa else 'References'
    return ('فصل ' + str(n).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))) if fa else f'Chapter {n}'


def annotate(html, section, fa, reports):
    """Anchor published prose only. Keep actions out of the paragraph's quoted text."""
    counter = 0

    def article(match):
        def paragraph(p):
            nonlocal counter
            if len(re.sub('<[^>]+>', '', p[1]).strip()) < 2:
                return p[0]
            counter += 1
            anchor = f'p-section-{section}-{counter}'
            text = 'ثبت مسئله' if fa else 'Open an issue'
            permalink = 'پیوند بند' if fa else 'Link to paragraph'
            link = f'<a href="#{anchor}" aria-label="{permalink} {counter}">¶</a>'
            issue = (f'<a href="/account/errors/?paragraph={anchor}">{text}</a>' if reports else '')
            return (f'<p id="{anchor}">{p[1]}</p><div class="rp-note" id="report-{anchor}" '
                    f'data-feedback="{counter}">{issue}{link}</div>')
        return re.sub(r'<p>(.*?)</p>', paragraph, match[0], flags=re.S)
    return re.sub(r'<article\b[^>]* id="reading"[^>]*>.*?</article>', article, html, flags=re.S)


def readers(dist, copies, reports):
    import papers
    choices = []
    for n, slug in enumerate(wlf.SLUGS):
        if slug.endswith('-9'):
            continue
        english_count = 0
        for lang in ('en', 'fa'):
            file = papers.path(dist, wlf.reader(slug).replace('/en/', f'/{lang}/'))
            if not file.is_file():
                continue
            fa = lang == 'fa'
            html = file.read_text()
            if n:
                name = 'مقاله' if fa else 'Paper'
                back = papers.link(f'/{lang}/wlf-paper/', name)
                bar = f'<div id="paper-bar" data-paper="{slug}"></div>' if copies else ''
                html = html.replace('</h1>', f'</h1>{back}{bar}', 1)
                if papers.CSS not in html:
                    html = html.replace('</head>', papers.CSS + '</head>', 1)
            annotated = annotate(html, n, fa, reports)
            count = annotated.count(f'<p id="p-section-{n}-')
            if not fa:
                english_count = count
            # Several translated chapters are short summaries. Only use parallel
            # paragraph links where the translation preserves the paragraph count.
            if not fa or count == english_count:
                html = annotated
            file.write_text(html)
            if not fa and reports:
                for anchor, body in re.findall(r'<p id="(p-section-\d+-\d+)">(.*?)</p>', html, re.S):
                    from html import unescape
                    quote = unescape(re.sub('<[^>]+>', '', body)).strip()
                    if 0 < len(quote) <= 12000:
                        choices.append((anchor, quote))
    return choices
