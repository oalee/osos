"""Public paper evidence, from the same graph and study files as the project pages."""
from html import escape
import json
from pathlib import Path
import re
import sys
import yaml

import papers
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
    return dict(schema_version=1, slug=slug, findings=list(found.values()), claims=claims)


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
    out = [f'<a class="ol-kicker" href="{escape(home)}">{escape(name or paper["title"])}</a>',
           f'<h1>{title}</h1>', '<p class="ol-ai">' + tr(
               'AI draft (Codex), not reviewed by a person.',
               'پیش‌نویس هوش مصنوعی (Codex) است و هنوز کسی آن را بررسی نکرده است. متن یافته‌ها و ادعاها به انگلیسی است.') + '</p>']
    for group, heading in [('findings', tr('What the study found', 'یافته‌های پژوهش')),
                           ('claims', tr('What the claims rest on', 'پشتوانهٔ ادعاها'))]:
        if not data[group]:
            continue
        out.append(f'<h2>{heading}</h2><ol>')
        for item in data[group]:
            out.append('<li><p lang="en" dir="ltr">' + escape(item['statement']) + '</p>')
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
                    label = f'<a href="{escape(item["source_url"])}">{label}</a>'
                out.append(f'<p>{label} <bdi>{evidence}</bdi></p>')
            out.append('</li>')
        out.append('</ol>')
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
            if not counts(data)['total']:
                body += '<p>' + ('هنوز نتیجه‌ای ثبت نشده است.' if lang == 'fa' else 'No results recorded yet.') + '</p>'
            papers.page(dist, f'/{lang}/papers/{slug}/results/', title, body)


if __name__ == '__main__':
    build(Path(sys.argv[1]))
