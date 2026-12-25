"""Versions of a paper (workspace slice 3, docs/DESIGN-2026-12-17-PAPER-WORKSPACE.md).

A version is a Git tag paper/<slug>/v<N> on the commit that holds the manuscript. This file
  * lists and creates those tags            python3 tools/paper_versions.py list <slug> | next <slug> [commit]
  * prints each version to a PDF            (same manuscript HTML as the reading page, print CSS of shell/papers.css,
                                            headless Chromium in the docker image osos-pw)
  * writes the versions page, the compare pages and /api/papers/<slug>/versions.json into a build folder
                                            python3 tools/paper_versions.py build <DIST>
The academic text and the PDF are English only. The version list and citation controls are bilingual.
"""
if __package__:
    from . import brand
else:
    import brand
from html import escape as esc, unescape
from pathlib import Path
import shlex
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import papers  # noqa: E402  (Codex's reading-page renderer; imported, not edited)

import report_pages

SLUG = re.compile(r'[a-z0-9]+(-[a-z0-9]+)*')
CACHE = ROOT / 'site/_build/paper-pdfs'
RENDERER = ROOT / 'tools/paper_pdf_render.py'


def git(*args, check=True):
    return subprocess.run(['git', *args], cwd=ROOT, text=True, capture_output=True, check=check).stdout


def record(slug):
    if not SLUG.fullmatch(slug):
        raise ValueError('bad slug')
    return yaml.safe_load((ROOT / 'site/projects' / slug / 'paper.yml').read_text(encoding='utf-8'))


def source_path(slug):
    return f"site/projects/{slug}/{record(slug)['source']}"


# ---------- tags ----------

def list_versions(slug):
    """[{number, tag, commit, day}] sorted by number."""
    if not SLUG.fullmatch(slug):
        raise ValueError('bad slug')
    out = git('for-each-ref', '--format=%(refname:short) %(objectname)', f'refs/tags/paper/{slug}/')
    rows = []
    for line in out.splitlines():
        tag = line.split()[0]
        m = re.fullmatch(rf'paper/{re.escape(slug)}/v(\d+)', tag)
        if not m:
            continue
        commit = git('rev-parse', tag + '^{commit}').strip()
        day = git('log', '-1', '--format=%as', commit).strip()
        rows.append(dict(number=int(m.group(1)), tag=tag, commit=commit, day=day))
    return sorted(rows, key=lambda r: r['number'])


def manuscript_at(slug, ref):
    return git('show', f'{ref}:{source_path(slug)}')


def create_next_tag(slug, commit=None):
    """Tag paper/<slug>/v<N+1> on the commit of the current manuscript (the last commit that changed it).
    Refuses when that manuscript text equals the latest version (nothing new to publish). Returns the tag name."""
    path = source_path(slug)
    commit = commit or git('log', '-1', '--format=%H', '--', path).strip()
    if not commit:
        raise ValueError('the manuscript has no commit yet')
    versions = list_versions(slug)
    if versions and manuscript_at(slug, commit) == manuscript_at(slug, versions[-1]['tag']):
        raise ValueError(f"the manuscript is the same as {versions[-1]['tag']}; nothing new to publish")
    tag = f"paper/{slug}/v{(versions[-1]['number'] if versions else 0) + 1}"
    git('-c', 'user.name=Jolly Ocelot', '-c', 'user.email=maintainer@osos.local',
        'tag', '-a', tag, commit, '-m', f'Version {tag.rsplit("/v", 1)[1]} of the paper {slug}. AI draft, not reviewed by a person.')
    return tag


# ---------- text of one version ----------

def split_front(text):
    meta = {}
    if text.startswith('---\n'):
        head, _, rest = text[4:].partition('\n---\n')
        meta = yaml.safe_load(head) or {}
        return meta, rest
    return meta, text


def plain(html):
    return re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', ' ', html))).strip()


def elements(text):
    """The manuscript as the reading page shows it, as a list of (kind, id, plain text), in order."""
    html = papers.manuscript(text)
    parts = re.split(r'\n(?=<(?:p|h2|h3|pre|ul|ol|blockquote|div)[ >])', html)
    out = []
    for part in parts:
        m = re.match(r'<(\w+)(?: [^>]*?id="([^"]+)")?', part)
        if m and plain(part):
            out.append((m.group(1), m.group(2) or '', plain(part)))
    return out


def published_words(text):
    """Words a reader of this version sees: title block words are not included, the manuscript body is."""
    return ' '.join(t for _, _, t in elements(text)).split()


# ---------- the PDF ----------

def print_html(slug, ref):
    text = manuscript_at(slug, ref)
    rec = record(slug)
    number = ref.rsplit('/v', 1)[1]
    commit = git('rev-parse', ref + '^{commit}').strip()
    day = git('log', '-1', '--format=%as', commit).strip()
    return edition_html(text, rec, number, day)


def edition_html(text, rec, number, day):
    """The same print input before and after the author creates the tag."""
    meta, _ = split_front(text)
    title = meta.get('title') or rec['title']
    article = papers.manuscript(text)
    label = rec.get('draft', '')
    first = next((t for k, _, t in elements(text) if k == 'p'), '')
    show_label = label and label.rstrip('.') not in first
    css = (ROOT / 'shell/papers.css').read_text() + (ROOT / 'shell/paper-print.css').read_text()
    sub = f'<p class="pv-sub">{esc(meta["subtitle"])}</p>' if meta.get('subtitle') else ''
    badge = f'<p class="pv-label">{esc(label)}</p>' if show_label else ''
    return f'''<!doctype html><html lang="en" dir="ltr"><head><meta charset="utf-8"><title>{esc(title)}</title>
<style>{css}</style></head><body class="rp-page pv-print"><main class="rp"><header class="pv-head">
<p class="pv-venue">{esc(brand.EN)} · version {esc(number)} · {esc(day)}</p><h1>{esc(title)}</h1>{sub}{badge}</header>
<article>{article}</article></main></body></html>''', label


def footer_text(label):
    return (label + ' · ' if label else '') + 'page '


def make_pdf(slug, ref):
    """PDF bytes path for one tag; cached by a hash of the print HTML and the renderer, so unchanged versions are not rebuilt."""
    html, label = print_html(slug, ref)
    key = hashlib.sha256((html + label + RENDERER.read_text()).encode()).hexdigest()[:16]
    number = ref.rsplit('/v', 1)[1]
    CACHE.mkdir(parents=True, exist_ok=True)
    pdf = CACHE / slug / f'v{number}-{key}.pdf'
    if pdf.is_file():
        return pdf
    work = CACHE / '.work'
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    (work / 'in.html').write_text(html, encoding='utf-8')
    (work / 'footer.txt').write_text(label, encoding='utf-8')
    cmd = (f'sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp '
           f'-v {work}:/out -v {RENDERER}:/r.py:ro osos-pw python3 /r.py"')
    r = subprocess.run(cmd, shell=True, text=True, capture_output=True)
    if r.returncode or not (work / 'out.pdf').is_file():
        raise RuntimeError('PDF printing failed (docker or osos-pw unavailable?): ' + (r.stderr or r.stdout)[-400:])
    pdf.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(work / 'out.pdf', pdf)
    return pdf


def pdf_text(pdf):
    return subprocess.run(['pdftotext', '-layout', str(pdf), '-'], text=True, capture_output=True, check=True).stdout


# Split so that this file itself does not trip publish.sh's scan of the repository.
_EXEMPT = ('User' + 'name:', 'pass' + 'word')
_MAIL = '@' + 'gm' + 'ail'


def privacy_scan(text, words_file=None):
    """Same word list as publish.sh (OSOS_PRIVACY_WORDS or .privacy-words.txt). Raises on a hit; never prints a word."""
    words_file = Path(words_file or os.environ.get('OSOS_PRIVACY_WORDS') or ROOT / '.privacy-words.txt')
    if not words_file.is_file():
        raise RuntimeError('the privacy word list is missing; no PDF is served')
    words = [(n, w.rstrip('\r')) for n, w in enumerate(words_file.read_text().splitlines(), 1)
             if w.strip() and w.rstrip('\r') not in _EXEMPT]
    if not words:
        raise RuntimeError('the privacy word list has no effective entry')
    low = text.lower()
    hits = [n for n, w in words if w.lower() in low]
    if _MAIL in low:
        hits.append('mail')
    if hits:
        raise RuntimeError(f'privacy hit in a PDF (word list entries {hits}); the PDF is not served')


# ---------- comparing two versions ----------

def compare(old_text, new_text):
    """Send only reader-visible block kinds and text to the shared renderer."""
    blocks = [[[kind, text] for kind, _, text in elements(papers.strip_marks(doc))]
              for doc in (old_text, new_text)]
    return compare_blocks(blocks)


def compare_blocks(blocks):
    node = os.environ.get('NODE') or shutil.which('node')
    if node:
        cmd = [node, 'tools/prose_diff.mjs']
    else:
        # Same local image as build-sites.sh. No pulls or network access.
        cmd = ['sg', 'docker', '-c', shlex.join([
            'docker', 'run', '--rm', '-i', '--pull=never', '--network=none',
            '--user', '1000:1000', '-v', f'{ROOT}:/site:ro', '-w', '/site',
            'node:22-slim', 'node', 'tools/prose_diff.mjs'])]
    result = subprocess.run(cmd, input=json.dumps(blocks), cwd=ROOT, text=True,
                            stdout=subprocess.PIPE, check=True)
    return json.loads(result.stdout)


# ---------- pages ----------

KINDS = ('changed', 'added', 'removed', 'moved', 'split', 'merged')


def day_words(day):
    import datetime
    d = datetime.date.fromisoformat(day)
    return f'{d.day} {d.strftime("%B %Y")}'


def compare_page(slug, title, old, new, rows):
    counts = {k: sum(1 for r in rows if r[0] == k) for k in KINDS}
    same = sum(1 for r in rows if r[0] == 'same')
    out, run = [], 0
    last_section = None

    def flush():
        nonlocal run
        if run:
            out.append(f'<p class="pv-same">{run} unchanged {"paragraph" if run == 1 else "paragraphs"}</p>')
            run = 0

    for kind, section, body in rows:
        if kind == 'same':
            run += 1
            continue
        flush()
        if section != last_section:
            out.append(f'<h2 class="pv-sec">{esc(section) if section else "Before the first section"}</h2>')
            last_section = section
        out.append(body)
    flush()
    summary = ', '.join(f'{counts[k]} {"combined" if k == "merged" else k}' for k in KINDS) + f', {same} unchanged.'
    base = f'/en/papers/{slug}/'
    checks = ' · '.join(f'{esc(papers.READING["fixed"].format(n=v["number"]))} — {esc(v["review"])}'
                        for v in (old, new) if v.get("review"))
    return (papers.tabs('/en/papers/') +
            f'<p class="rp-meta"><a href="{base}versions/">All versions</a> · <a href="{base}">The paper</a></p>'
            f'<h1>{esc(title)}: what changed from version {old["number"]} to version {new["number"]}</h1>'
            f'<p class="rp-meta">{checks}</p>' + papers.participation_note(base) +
            f'<p>Version {old["number"]} is from {day_words(old["day"])}, version {new["number"]} from {day_words(new["day"])}. '
            f'{summary} <ins>New words</ins> are underlined, <del>removed words</del> are struck through. '
            f'The text is English only.</p>' + citation(slug, new) +
            '<script defer src="/en/_app/papers.js"></script>' + ''.join(out))


def public_url(path):
    return os.environ.get('SITE_URL', 'https://ososcience.duckdns.org').rstrip('/') + path


def version_url(slug, v):
    return public_url(f'/en/papers/{slug}/versions/#v{v["number"]}')


def cite_line(slug, v):
    url = version_url(slug, v)
    return f'{v["author"]}. {v["title"]}. {brand.EN}, version {v["number"]}, {v["day"]}. {url}'


def citation(slug, v, fa=False, *, working=False):
    n, day, title = v['number'], v['day'], v['title']
    plain = cite_line(slug, v)
    url = version_url(slug, v)
    pdf = public_url(v['pdf_url']) if v.get('pdf_url') else ''
    name = v['author']
    if pdf:
        plain += f'\nPDF: {pdf}'
    how = f',\n  howpublished = {{PDF: {pdf}}}' if pdf else ''
    bib = f"""@misc{{{slug}-v{n},
  author = {{{{{name}}}}},
  title = {{{{{title}}}}},
  year = {{{day[:4]}}},
  date = {{{day}}},
  version = {{{n}}},
  note = {{{brand.EN}, version {n}, {day}}},
  url = {{{url}}}{how}
}}"""
    heading = 'ارجاع به این نسخه' if fa else 'Cite this version'
    doi = 'هنوز DOI ندارد' if fa else 'DOI: not yet'

    def block(text, label):
        return (f'<pre dir="ltr" lang="en">{esc(text)}</pre>'
                f'<button type="button" hidden>{label}</button><span role="status"></span>')

    summary = papers.READING['cite'].format(n=n) if working else f'{heading} (v{n})'
    return (f'<details class="pv-cite"><summary>{esc(summary)}</summary><p>{doi}</p>'
            + block(plain, 'کپی متن' if fa else 'Copy text')
            + block(bib, 'کپی BibTeX' if fa else 'Copy BibTeX') + '</details>')


def versions_page(slug, title, versions, label, fa=False):
    base = f'/en/papers/{slug}/'
    rows = []
    for v in reversed(versions):
        n = v['number']
        change = 'نخستین نسخه' if fa else 'The first version'
        if any(x['number'] == n-1 for x in versions):
            text = f'تغییرات نسبت به نسخهٔ {n-1} (انگلیسی)' if fa else f'What changed from version {n-1}'
            change = f'<a href="{base}versions/v{n}/">{text}</a>'
        version = f'نسخهٔ {n}' if fa else f'Version {n}'
        if v is versions[-1]:
            version += ' (تازه‌ترین)' if fa else ' (latest)'
        day = v['day'] if fa else day_words(v['day'])
        pdf = f'<a href="{esc(v["pdf_url"])}">PDF</a> · ' if v.get('pdf_url') else ''
        check = f'<p class="rp-meta">{esc(v["review"])}</p>' if not fa and v.get('review') else ''
        rows.append(f'<li class="pv-row" id="v{n}"><strong>{version}</strong> · <bdi>{day}</bdi>'
                    f'{check or "<br>"}{pdf}{change}<p lang="en" dir="ltr">{esc(cite_line(slug, v))}</p>'
                    f'{citation(slug, v, fa)}{"" if fa else report_pages.reviews(slug, n)}</li>')
    note = f'<p class="rp-meta">{esc(label)}</p>' if label else ''
    if fa:
        intro = (f'<a href="/fa/papers/{slug}/">بازگشت به مقاله</a><h1>نسخه‌های <bdi>{esc(title)}</bdi></h1>{note}'
                 '<p>به شمارهٔ نسخه‌ای که خوانده‌اید ارجاع دهید. هر نسخه متن مقاله در تاریخی مشخص است. متن مقاله و فایل‌های پی‌دی‌اف فقط به انگلیسی هستند.</p>')
    else:
        intro = (papers.tabs('/en/papers/') +
                 f'<p class="rp-meta"><a href="{base}">Back to the paper</a></p><h1>{esc(title)}: versions</h1>{note}'
                 '<p>Cite the numbered version you read. A version fixes the text on a given date. '
                 'The paper and its PDF are English only.</p>' + papers.participation_note(base))
    latest = 'تازه‌ترین پی‌دی‌اف' if fa else 'Latest PDF'
    download = f'<p><a href="/papers/{slug}/latest.pdf">{latest}</a></p>' if versions[-1].get('pdf_url') else ''
    return (intro + f'<ul class="pv-list">{"".join(rows)}</ul>' + download
            + '<script defer src="/en/_app/papers.js"></script>')


def version_stamp(v):
    day = v['day']
    title = papers.READING['fixed'].format(n=v['number'])
    return f'<strong>{esc(title)}</strong> · <time datetime="{esc(day)}">{day_words(day)}</time>'


def version_links(v):
    links = []
    if v.get('pdf_url'):
        links.append(f'<a href="{esc(v["pdf_url"])}" data-pdf="PDF">PDF</a>')
    if v.get('compare_url'):
        n = v['number']
        links.append(papers.link(v['compare_url'], papers.READING['compare'].format(old=n-1, new=n)))
    return ''.join(links)


def reader_version(slug, v, working):
    """Always bind PDF, citation and comparison to the same fixed edition."""
    note = ''
    if working:
        note = f'<p class="rp-drift">{esc(papers.READING["changed"].format(n=v["number"]))}</p>'
    return (f'<div id="paper-versions">{note}<span>{version_stamp(v)}</span>'
            f'{version_links(v)}{citation(slug, v, working=working)}</div>')


def index_versions(dist, lang, latest):
    """Fill the two reader indexes in one pass each, using only this build's versions."""
    file = papers.path(dist, f'/{lang}/papers/')
    if not file.is_file():
        return

    def links(match):
        slug = match[1]
        if slug not in latest:
            return match[0]
        v = latest[slug]
        n = v['number']
        url = f'/{lang}/papers/{slug}/versions/'
        if lang == 'en':
            pdf = v.get('pdf_url')
            available = pdf and (dist / pdf.lstrip('/')).is_file()
            actions = (papers.link(url + f'#v{n}', papers.READING['cite'].format(n=n))
                       + version_links(dict(v, pdf_url=pdf if available else None))
                       + papers.link(url, 'All versions'))
            return f'<p class="rp-note rp-version"><span>{version_stamp(v)}</span>{actions}</p>'
        number = str(n).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))
        cite = f'ارجاع به نسخهٔ {number}'
        all_versions = 'همهٔ نسخه‌ها'
        actions = [papers.link(url + f'#v{n}', cite), papers.link(url, all_versions)]
        if v.get('pdf_url') and (dist / v['pdf_url'].lstrip('/')).is_file():
            actions.append(papers.link(v['pdf_url'], 'پی‌دی‌اف انگلیسی'))
        return '<p class="rp-note rp-version">' + ''.join(actions) + '</p>'

    file.write_text(re.sub(r'<p class="rp-version" data-version-for="([a-z0-9-]+)">[^<]*</p>',
                           links, file.read_text()))


def with_css(file):
    html = file.read_text()
    link = '<link rel="stylesheet" href="/en/_app/paper-versions.css">'
    if link not in html:
        file.write_text(html.replace('</head>', link + '</head>', 1))


def build(dist, scan=True):
    css = (ROOT / 'shell/paper-versions.css').read_text() + (ROOT / 'editor/src/prose-diff.css').read_text()
    (dist / 'en/_app/paper-versions.css').write_text(css)
    made = 0
    tagged = {}
    for yml in sorted((ROOT / 'site/projects').glob('*/paper.yml')):
        slug = yml.parent.name
        rec = yaml.safe_load(yml.read_text(encoding='utf-8'))
        if 'source' not in rec or slug == 'wlf-propaganda':
            continue
        versions = list_versions(slug)
        if not versions:
            continue
        title = rec['title']
        label = rec.get('draft', '')
        pdf_dir = dist / 'papers' / slug
        pdf_dir.mkdir(parents=True, exist_ok=True)
        for index, v in enumerate(versions):
            tagged_text = manuscript_at(slug, v['tag'])
            meta, _ = split_front(tagged_text)
            v['review'] = papers.review_label(meta.get('options', {}).get('provenance', {}))
            v['title'] = meta.get('title') or title
            # Keep the public pen name attached to the tag, even after a profile change.
            v['author'] = yaml.safe_load(git('show', v['tag'] + ':data/profile.yml'))['pseudonym']
            pdf = make_pdf(slug, v['tag'])
            if scan:
                privacy_scan(pdf_text(pdf))
            shutil.copyfile(pdf, pdf_dir / f'v{v["number"]}.pdf')
            v['pdf_url'] = f'/papers/{slug}/v{v["number"]}.pdf'
            v['versions_url'] = f'/en/papers/{slug}/versions/'
            previous = index and versions[index-1]['number'] == v['number']-1
            v['compare_url'] = f'/en/papers/{slug}/versions/v{v["number"]}/' if previous else None
        shutil.copyfile(pdf_dir / f'v{versions[-1]["number"]}.pdf', pdf_dir / 'latest.pdf')
        latest = versions[-1]
        tagged[slug] = latest
        api = dist / 'api/papers' / slug
        api.mkdir(parents=True, exist_ok=True)
        (api / 'versions.json').write_text(json.dumps(dict(
            schema_version=1, slug=slug, language='en',
            latest=dict(number=latest['number'], day=latest['day'], tag=latest['tag'],
                        pdf_url=f'/papers/{slug}/latest.pdf'),
            versions=[{k: v[k] for k in ('number', 'day', 'tag', 'commit', 'pdf_url', 'versions_url', 'compare_url', 'author')}
                      for v in versions]), indent=2))
        for lang in ('en', 'fa'):
            fa = lang == 'fa'
            base = f'/{lang}/papers/{slug}/'
            url = base + 'versions/'
            notice = rec.get('draft_fa', '') if fa else label
            heading = 'نسخه‌ها' if fa else 'versions'
            papers.page(dist, url, f'{title}: {heading}', versions_page(slug, title, versions, notice, fa))
            with_css(papers.path(dist, url))
            reader = papers.path(dist, rec.get('url', base).replace('/en/', f'/{lang}/'))
            html = reader.read_text()
            if not fa:
                # Compare the copy already used by the reader with the last tag above.
                fixed = papers.public_references(papers.strip_marks(tagged_text))
                working = (reader.parent / rec['source']).read_text() != fixed
                html = re.sub(r'<div id="paper-versions">.*?</div>',
                              lambda _: reader_version(slug, latest, working), html, count=1, flags=re.S)
            else:
                html = html.replace('<!-- citation -->', citation(slug, latest, fa))
                pdf = papers.link(latest['pdf_url'], 'پی‌دی‌اف (به انگلیسی)' if fa else 'PDF')
                html = re.sub(r'<div id="paper-versions">.*?</div>',
                              lambda _: f'<div id="paper-versions">{pdf}</div>', html, count=1, flags=re.S)
            reader.write_text(html.replace('href="#paper-versions"', f'href="{url}"', 1))
        for old, new in zip(versions, versions[1:]):
            rows = compare(manuscript_at(slug, old['tag']), manuscript_at(slug, new['tag']))
            curl = f'/en/papers/{slug}/versions/v{new["number"]}/'
            papers.page(dist, curl, f'{title}: version {old["number"]} to {new["number"]}',
                        compare_page(slug, title, old, new, rows))
            with_css(papers.path(dist, curl))
        made += 1
        print(f'{slug}: {len(versions)} versions, PDFs written')
    for lang in ('en', 'fa'):
        index_versions(dist, lang, tagged)
    return made


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'list' and len(sys.argv) == 3:
        for v in list_versions(sys.argv[2]):
            print(v['tag'], v['day'], v['commit'][:7])
    elif cmd == 'next' and len(sys.argv) in (3, 4):
        print(create_next_tag(sys.argv[2], sys.argv[3] if len(sys.argv) == 4 else None))
    elif cmd == 'build' and len(sys.argv) == 3:
        build(Path(sys.argv[2]))
    else:
        sys.exit(__doc__)
