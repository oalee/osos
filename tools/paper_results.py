"""Public paper evidence, from the same graph and study files as the project pages."""
from html import escape
import json
import os
from pathlib import Path
import re
import sys
import yaml

import papers
import report_pages
from say import notes, status_page
import study

ROOT = Path(__file__).resolve().parents[1]


def findings(folder):
    if not (folder / 'findings.yml').exists():
        return {}
    data = study.load(str(folder))
    rows = {}
    for item in data['findings'] or []:
        key = item['id']
        if key in rows:
            raise ValueError('Duplicate finding')
        run = data['runs'][item['run']]
        state = study.finding_state(item, data)[0]
        if state == 'withdrawn' or study.whose(item)[0] == 'not_accurate':
            continue
        rows[key] = dict(statement=item['statement'], caveat=item.get('caveat') or '',
                         run='Original analysis' if run.get('thesis') else run['title'],
                         record_kept=bool(run.get('record_kept')),
                         state='Original analysis' if state == 'thesis' else study.STATE_WORDS[state],
                         checked=study.whose(item)[0] == 'accurate')
    return rows


def source_url(url):
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+(?::[0-9]+)?(?:/[^\s<>\"'()\\]*)?", url):
        raise ValueError('Use an HTTPS source link')
    return url


def results(slug, root=ROOT, graph=None):
    if not re.fullmatch('[a-z0-9-]+', slug):
        raise ValueError('Unknown paper')
    if graph is None:
        graph = yaml.safe_load((root / 'site/map/graph.yml').read_text())
    project = next(p for p in graph['projects'] if p['slug'] == slug)
    if slug == 'wlf-propaganda' or project.get('blind'):
        raise ValueError('Withhold blind projects')
    found = findings(root / 'site/projects' / slug / 'study')
    claims = []
    works = {w['key'].lower(): w for w in graph['works']}
    for row in graph['claims']:
        if row.get('paper') != slug or row.get('status') != 'accepted':
            continue
        claim = dict(statement=row['statement'])
        if 'finding' in row:
            # Never keep pointing to a withdrawn finding as evidence.
            if row['finding'] not in found:
                raise ValueError('Review a claim whose finding is no longer available')
            claim['finding'] = found[row['finding']]['statement']
        elif row.get('source'):
            claim['source'] = works[row['source'][0]]['title']
        else:
            claim['source'] = row.get('citation', '')
        if row.get('source_url') and 'finding' not in row:
            claim['source_url'] = source_url(row['source_url'])
        if not any(claim.get(k) for k in ('finding', 'source', 'source_url')):
            raise ValueError('Missing evidence')
        claims.append(claim)
    checks = root / 'site/projects' / slug / 'checks.yml'
    rows = (yaml.safe_load(checks.read_text()) or {}).get('checks') if checks.is_file() else []
    doubts = [dict(statement=row['text'], settle=row['settle']) for row in rows or []
              if row.get('kind') == 'proof-needed' and row.get('state') == 'open']
    return dict(schema_version=1, slug=slug, findings=list(found.values()), claims=claims, doubts=doubts)


def counts(data):
    return dict(open=0, total=len(data['findings']) + len(data['claims']))


def activity(slug, root=ROOT):
    return counts(results(slug, root))


def render(data, paper, fa):
    def tr(en, persian):
        return persian if fa else en

    lang = tr('en', 'fa')
    title = tr('Results', 'نتیجه‌ها')
    home = paper['url'].replace('/en/', f'/{lang}/', 1)
    name = paper.get('title_fa') if fa else paper['title']
    anchors = not fa and os.environ.get('OSOS_LOGIC_MAP') == '1'
    out = [f'<a class="ol-kicker" href="{escape(home)}">{escape(name or paper["title"])}</a>',
           f'<h1>{title}</h1>', '<p class="ol-ai">' + tr(
               'AI draft (Codex), not reviewed by a person.',
               'پیش‌نویس هوش مصنوعی (Codex) است و هنوز کسی آن را بررسی نکرده است. متن یافته‌ها و ادعاها به انگلیسی است.') + '</p>']
    if not counts(data)['total']:
        out.append('<p>' + tr(
            'No results recorded yet. A result is something the study found or a claim you can check against a source or a finding.',
            'هنوز نتیجه‌ای ثبت نشده است. نتیجه می‌تواند یافته‌ای از پژوهش یا ادعایی باشد که بتوانید آن را با مراجعه به یک منبع یا یافته بررسی کنید.') + '</p>')
    for group, heading in [('findings', tr('What the study found', 'یافته‌های پژوهش')),
                           ('claims', tr('What the claims rest on', 'پشتوانهٔ ادعاها'))]:
        if not data[group]:
            continue
        out.append(f'<h2>{heading}</h2><ol>')
        for number, item in enumerate(data[group], 1):
            anchor = '' if not anchors else f' id="{group}-{number}"'
            out.append(f'<li{anchor}><p lang="en" dir="ltr">' + escape(item['statement']) + '</p>')
            if group == 'findings':
                if item['caveat']:
                    out.append('<p lang="en" dir="ltr">' + escape(item['caveat']) + '</p>')
                out.append('<p>' + tr('Analysis', 'تحلیل') + ' · <bdi lang="en">' +
                           escape(item['run']) + '</bdi></p>')
                if item['state'] != item['run']:
                    out.append('<p lang="en" dir="ltr">' + escape(item['state']) + '</p>')
                if not item['record_kept']:
                    out.append('<p>' + tr('No run record was kept.', 'گزارش اجرای تحلیل نگهداری نشده است.') + '</p>')
                if not item['checked']:
                    out.append('<p>' + tr('The author has yet to check this summary.',
                                           'نویسنده هنوز این خلاصه را بررسی نکرده است.') + '</p>')
            else:
                label = tr('Finding', 'یافته') if 'finding' in item else tr('Source', 'منبع')
                evidence = escape(item.get('finding') or item.get('source') or '')
                if item.get('source_url'):
                    evidence = f'<a href="{escape(item["source_url"])}">{evidence or escape(item["source_url"])}</a>'
                out.append(f'<p>{label} <bdi>{evidence}</bdi></p>')
            if not fa:
                out.append(report_pages.result(data["slug"], item["statement"]))
            out.append('</li>')
        out.append('</ol>')
    if not fa and home == notes.PAPER and "data" in report_pages.live_kinds():
        label = status_page.words()[lang]["forms"]["research"]["data"]
        out.append(f'<p><a href="/say?note&amp;lang=en&amp;do=data">{escape(label)}</a></p>')
    if data.get('doubts'):
        out.append('<h2>' + tr('Doubts', 'تردیدها') + '</h2><p>' +
                   tr('These claims still need evidence.', 'این ادعاها هنوز به شواهد نیاز دارند.') + '</p><ul>')
        for number, item in enumerate(data['doubts'], 1):
            anchor = '' if not anchors else f' id="doubts-{number}"'
            out.append(f'<li{anchor}><p lang="en" dir="ltr">' + escape(item['statement']) + '</p><p>' +
                       tr('What would settle this?', 'چه چیزی این تردید را برطرف می‌کند؟') +
                       ' <bdi lang="en">' + escape(item['settle']) + '</bdi></p></li>')
        out.append('</ul>')
    return title, ''.join(out)


def build(dist, root=ROOT):
    graph = yaml.safe_load((root / 'site/map/graph.yml').read_text())
    for slug, paper in json.loads((dist / 'api/papers.json').read_text())['papers'].items():
        if slug == 'wlf-propaganda':
            continue
        data = results(slug, root, graph)
        folder = dist / 'api/papers' / slug
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'results.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        for lang in ('en', 'fa'):
            title, body = render(data, paper, lang == 'fa')
            papers.page(dist, f'/{lang}/papers/{slug}/results/', title, body)


if __name__ == '__main__':
    build(Path(sys.argv[1]))
