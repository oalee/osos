"""Paper navigation and public views. Inputs are the same projections as the reader and editions."""
from collections import defaultdict
from html import escape, unescape
import json
import re

import brand
import credit_labels
import paper_catalog
import paper_tabs
import papers
import paper_versions
import paper_wlf
from paper_wlf import wlf
from say import paper_reports

LABELS = {
    'read': ('Read', 'خواندن'), 'issues': ('Issues', 'مسئله‌ها'),
    'proposals': ('Proposals', 'پیشنهادها'), 'history': ('History', 'تاریخچه'),
    'source': ('Source', 'فایل‌ها'), 'people': ('People', 'افراد'),
}
KINDS = {'error': ('Error', 'خطا'), 'question': ('Question', 'پرسش'),
         'source': ('Missing source', 'منبع ندارد'), 'unclear': ('Unclear', 'نامفهوم')}
LIMIT = 10



def maintainer(fa):
    """the neutral name the manuscript's commits carry, shown with the brand (the commits themselves are not rewritten)"""
    return "نگهدارندهٔ " + brand.name("fa") if fa else brand.name("en") + " maintainer"

def number(n, fa):
    return str(n).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')) if fa else str(n)


def eligible(slug, rec):
    if slug == wlf.SLUG:
        return rec.get('url') == wlf.URL and rec.get('source') == wlf.DOCS[0]
    return paper_reports.public_paper(slug)


def tabs(slug, rec, lang, active, counts):
    if not eligible(slug, rec) or rec.get('blind') or rec.get('private'):
        return ''
    fa = lang == 'fa'
    base = f'/{lang}/wlf-paper/' if slug == wlf.SLUG else f'/{lang}/papers/{slug}/'
    read = rec['url'].replace('/en/', f'/{lang}/')
    if active == 'read':
        read = '#paper-summary' if fa else '#reading'
    items = [(key, names[fa], read if key == 'read' else base + key + '/')
             for key, names in LABELS.items()]
    return paper_tabs.render('مقاله' if fa else 'Paper', items, active,
                             paper=slug, counts=counts, fa=fa)


def passages(html):
    return [(anchor, unescape(re.sub('<[^>]+>', '', body)).strip())
            for anchor, body in re.findall(r'<p id="(p-[a-z0-9-]+-\d+)">(.*?)</p>', html, re.S)]


def public_reviews(slug, versions, events):
    """Match only approved, published paragraph notes to their exact edition.
    An answer links to a public diff by event position, never by editor ticket.
    """
    snapshot = paper_reports.load('OSOS_APPROVED_REPORTS').get(slug, {}).get('versions', {})
    issues, reviewers = [], []
    for version in versions:
        n = version['number']
        paragraphs = None
        for row in snapshot.get(str(n), []):
            if credit_labels.test_credit(row) or row.get('credit') not in ('named', 'unnamed'):
                continue
            pen = paper_reports.safe_text(row['pen']) if row['credit'] == 'named' else ''
            if pen:
                reviewers.append((pen, n))
            for point in row['points']:
                if point['kind'] != 'paragraph':
                    continue
                if paragraphs is None:
                    text = papers.strip_marks(paper_versions.manuscript_at(slug, version['tag']))
                    paragraphs = passages(papers.manuscript(text))
                pos = int(point['number'])
                if not 1 <= pos <= len(paragraphs):
                    continue
                answer = point['answer']
                changed = answer['action'] == 'changed'
                target = answer['value'] if changed else ''
                linked = []
                if changed:
                    paper_reports.checked_answer(slug, 'changed', target)
                    if '/changes/' in target:
                        index = int(target.split('/')[-2])
                        if index <= len(events):
                            linked = events[index-1].get('proposals', [])
                text = paper_reports.safe_text(point['text'])
                if re.search(r'\b(missing (source|citation|reference)|citation needed)\b', text, re.I):
                    kind = 'source'
                elif text.endswith(('?', '؟')):
                    kind = 'question'
                elif re.search(r'\b(error|wrong|incorrect)\b', text, re.I):
                    kind = 'error'
                else:
                    kind = 'unclear'
                issues.append(dict(kind=kind, pen=pen, version=n, quote=paragraphs[pos-1][1],
                                   text=text, reply='' if changed else paper_reports.safe_text(answer['value']),
                                   closed=True, proposals=linked, target=target))
    return issues, reviewers


def pages(rows, base, fa):
    def url(i):
        return base if not i else f'{base}page/{i+1}/'
    for i in range(0, max(1, len(rows)), LIMIT):
        links = []
        if i:
            links.append(papers.link(url(i//LIMIT-1), 'قبلی' if fa else 'Previous'))
        if i + LIMIT < len(rows):
            links.append(papers.link(url(i//LIMIT+1), 'بعدی' if fa else 'Next'))
        pager = '<nav class="repo-pager">' + ' · '.join(links) + '</nav>' if links else ''
        yield url(i//LIMIT), ''.join(rows[i:i+LIMIT]) + pager


def issue_card(issue, i, base, fa):
    def t(en, ir):
        return ir if fa else en

    who = escape(issue['pen']) or t('A reader', 'یک خواننده')
    kind = KINDS[issue['kind']][fa]
    state = t('Closed', 'بسته') if issue['closed'] else t('Open', 'باز')
    version = number(issue['version'], fa)
    label = t(f'Version {version}', f'نسخهٔ {version}')
    reply = escape(issue['reply'])
    if issue['target']:
        reply = papers.link(issue['target'], t('See the correction', 'مشاهدهٔ اصلاح'))
    links = []
    for proposal in issue['proposals']:
        label_p = t(f'Addressed by proposal {proposal}', f'اصلاح با پیشنهاد {number(proposal, fa)}')
        links.append(papers.link(f'{base}proposals/{proposal}/', label_p))
    return (f'<article class="repo-entry" id="issue-{i}"><strong>{kind} · {state}</strong> · '
            f'<bdi>{who}</bdi> · {label}<p dir="auto">{escape(issue["text"])}</p>'
            f'<blockquote lang="en" dir="ltr">{escape(issue["quote"])}</blockquote>'
            f'<p>{t("Author", "نویسنده")} · <bdi>{reply}</bdi></p>{" · ".join(links)}</article>')


def build(dist, slug, rec, activity, *, copies=False, reports=False, summaries=False, reviews=False):
    if not eligible(slug, rec) or rec.get('blind') or rec.get('private'):
        return
    study = slug == wlf.SLUG
    commits = paper_wlf.timeline(wlf.ROOT) if study else []
    reader = papers.path(dist, rec['url'])
    history = reader.parent/'history.json'
    events = json.loads(history.read_text())['events'] if not study and history.is_file() else []
    versions_file = dist/'api/papers'/slug/'versions.json'
    versions = json.loads(versions_file.read_text())['versions'] if not study and versions_file.is_file() else []
    issues, reviewers = public_reviews(slug, versions, events) if versions else ([], [])
    accepted = defaultdict(list)
    for index, event in enumerate(events, 1):
        for proposal in event['proposals']:
            accepted[proposal].append((index, event))
    carried = len(accepted) + sum(row[-1] for row in commits)
    counts = dict(issues=len(issues), proposals=carried, history=len(commits)+len(versions)+len(accepted))
    activity['counts']['changes']['total'] = activity['life']['carried'] = carried
    # A manuscript can have edits before its first tag or accepted proposal.
    activity['life']['brought'] = 1
    counts['history'] += sum(not event['proposals'] for event in events)
    activity['counts'].setdefault('errors', {})['total'] = len(issues)
    home = wlf.URL if study else f'/en/papers/{slug}/'
    activity['tab_urls']['changes'] = home + 'proposals/'
    activity['tab_urls']['errors'] = home + 'issues/'
    # The report form only accepts the passages with a live member action.
    article = reader.read_text()
    reportable = dict(re.findall(r'id="report-(p-[a-z0-9-]+)" data-feedback="(\d+)"', article))
    choices = [(a, q) for a, q in passages(article) if a in reportable] if reports else []
    if study:
        choices = paper_wlf.readers(dist, copies, reports)
        activity['version']['number'] = len(commits)
        activity['tab_urls']['versions'] = home + 'history/'
        reportable = {anchor: anchor.split('-')[-1] for anchor, _ in choices}
    for lang in ('en', 'fa'):
        fa = lang == 'fa'
        base = f'/{lang}/wlf-paper/' if slug == wlf.SLUG else f'/{lang}/papers/{slug}/'
        read = rec['url'].replace('/en/', f'/{lang}/')
        title = rec['title_fa' if fa else 'title']

        def t(en, ir):
            return ir if fa else en

        def num(n):
            return number(n, fa)

        def navigation(active):
            nav = tabs(slug, rec, lang, active, counts)
            flags = f' data-accepted="{carried}" data-issues="{len(issues)}"'
            # The live endpoints are unscoped. Never attach one paper's reports to another.
            if versions and rec['url'] == papers.notes.PAPER and (reports or summaries):
                flags += f' data-edition="{versions[-1]["number"]}" data-feed="{"fixes" if reports else "summaries"}"'
            if study and reports:
                flags += f' data-edition="{len(commits)}" data-feed="fixes"'
            if reviews:
                flags += ' data-review="yes"'
            nav = nav.replace(' aria-label=', flags + ' aria-label=')
            if versions:
                v = versions[-1]['number']
                stamp = t(f'Version {v}', f'نسخهٔ {num(v)}')
                nav += f'<a class="repo-version" href="{base}versions/">{stamp}</a>'
            return nav

        def actions(primary=True):
            issue = (f'<a class="pb-btn pb-issue" href="{base}issues/new/">'
                     f'{t("Open an issue", "ثبت مسئله")}</a>') if choices else ''
            return (f'<div id="paper-bar" data-paper="{slug}">{issue}</div>'
                    if copies and primary else issue)

        def show(key, content, url=None, *, action=True):
            heading = LABELS[key][fa]
            head = (f'<h1>{escape(title)}</h1>' + navigation(key) +
                    f'<div class="repo-header"><h2>{heading}</h2>{actions(key != "issues") if action else ""}</div>')
            papers.page(dist, url or base + key + '/', heading + ' · ' + title,
                        head + content + '<script defer src="/en/_app/paper-repo.js"></script>')

        file = papers.path(dist, read)
        html = file.read_text()
        if study:
            html = re.sub(r'(<h1\b[^>]*>).*?</h1>', lambda m: m[1] + escape(title) + '</h1>', html, count=1)
        nav = navigation('read')
        if not fa and 'id="s-abstract"' in html:
            nav = nav.replace('#reading', '#s-abstract')
        html = re.sub(r'<nav class="pw-tabs" data-repo="[^"]+"[^>]*>.*?</nav>(?:<a class="repo-version".*?</a>)?',
                      lambda _: nav, html, count=1)
        html = html.replace(f'<div id="paper-bar" data-paper="{slug}"></div>', actions())
        file.write_text(html)

        issue_url = base + 'issues/'
        if choices:
            options = []
            for anchor, quote in choices:
                ordinal = num(reportable[anchor])
                label = t(f'Paragraph {ordinal}', f'بند {ordinal}')
                if study:
                    label = paper_wlf.section_name(int(anchor.split('-')[2]), fa) + ' · ' + label
                snippet = quote if len(quote) <= 155 else quote[:155].rsplit(' ', 1)[0] + '…'
                options.append(f'<a class="repo-pick" href="/account/errors/?paragraph={anchor}">'
                               f'<strong>{label}</strong><bdi lang="en">{escape(snippet)}</bdi></a>')
            help_text = t('Choose a paragraph. A person reads your report in private.',
                          'یک بند را انتخاب کنید. یک نفر گزارش شما را به‌صورت خصوصی می‌خواند.')
            for url, body in pages(options, issue_url + 'new/', fa):
                show('issues', f'<p>{help_text}</p>{body}', url, action=False)

        # The static list also works without the live correction feed or scripts.
        rows = [issue_card(issue, i, base, fa) for i, issue in enumerate(issues, 1)]
        if rows:
            # Compact public index for filtering. Keep a paged, script-free fallback.
            folder = papers.path(dist, issue_url).parent
            folder.mkdir(parents=True, exist_ok=True)
            index = [dict(kind=issue['kind'], closed=issue['closed'], html=row)
                     for issue, row in zip(issues, rows)]
            (folder/'index.json').write_text(json.dumps(index, ensure_ascii=False))
        for url, body in pages(rows, issue_url, fa):
            empty = t('No public errors or questions yet.', 'هنوز خطا یا پرسشی منتشر نشده است.')
            intro = t('Errors and questions', 'خطاها و پرسش‌ها')
            body = (f'<p>{intro} · {t("Open", "باز")} {num(0)} · {t("Closed", "بسته")} {num(len(rows))}</p>'
                    + body if rows else f'<p>{empty}</p>')
            show('issues', f'<section id="repo-issues">{body}</section>', url)
        for i, row in enumerate(rows, 1):
            show('issues', row, f'{issue_url}{i}/')

        people = defaultdict(list)
        timeline = []
        proposals = []
        if study:
            people[maintainer(fa)].append(t("Maintains the manuscript", "نگهداری متن مقاله"))
            for order, (oid, stamp, sections, figures, other, decision) in enumerate(commits):
                changes = [paper_wlf.section_name(n, fa) for n in sections]
                if figures:
                    changes.append(t("Figures", "شکل‌ها"))
                changes.extend(t(*names) for names in other)
                label = t(", ", "، ").join(changes) or t("Project update", "به‌روزرسانی پروژه")
                entry = papers.link(wlf.FORGE + '/commit/' + oid, label) + ' · <bdi>' + maintainer(fa) + '</bdi>'
                if decision:
                    entry = t('Accepted change', 'تغییر پذیرفته‌شده') + ' · ' + entry
                    proposals.append(f'<div class="repo-entry">{entry}</div>')
                timeline.append((stamp, -order, entry))
        for v in versions:
            n = v['number']
            version = t(f'Version {n}', f'نسخهٔ {num(n)}')
            edition = papers.link(f'{base}versions/#v{n}', version)
            if v.get('author'):
                people[v['author']].append(t('Author', 'نویسنده') + ' · ' + edition)
            if v.get('compare_url'):
                edition += ' · ' + papers.link(v['compare_url'], t(f'Compare with version {n-1}', f'مقایسه با نسخهٔ {num(n-1)}'))
            timeline.append((v['day'], n, edition))
        for pen, version in reviewers:
            people[pen].append(papers.link(f'/en/papers/{slug}/versions/#v{version}',
                                          t(f'Reviewed version {version}', f'بازبینی نسخهٔ {num(version)}')))
        contributions = defaultdict(list)
        for index, event in enumerate(events, 1):
            label = t('Edited the manuscript', 'ویرایش متن')
            if event['proposals']:
                label = t('Proposed a change', 'پیشنهاد تغییر')
            detail = read + f'changes/{index}/'
            if not event['proposals']:
                edit = t(f'Manuscript edit {index}', f'ویرایش {num(index)} متن مقاله')
                timeline.append((event['day'], index, papers.link(detail, edit)))
            for pen in event['people']:
                contributions[pen, label].append(detail)
            if event.get('ai'):
                contributions[t('AI', 'هوش مصنوعی'), t('Helped draft the text', 'کمک به نگارش')].append(detail)
        for (pen, label), links in contributions.items():
            people[pen].append(label + ' · ' + t(', ', '، ').join(papers.link(url, num(i)) for i, url in enumerate(links, 1)))

        for n, edits in sorted(accepted.items(), reverse=True):
            url = f'{base}proposals/{n}/'
            name = t(f'Proposal {n}', f'پیشنهاد {num(n)}')
            pens = dict.fromkeys(p for _, event in edits for p in event['people']
                                 if not credit_labels.test_credit(dict(pen=p)))
            who = ', '.join(f'<bdi>{escape(p)}</bdi>' for p in pens) or t('a contributor', 'یک مشارکت‌کننده')
            status = t(f'by {who} accepted', f'از {who} پذیرفته شد')
            stamp = ''
            version = edits[0][1].get('version')
            if version in {v['number'] for v in versions}:
                stamp = t(f'Version {version}', f'نسخهٔ {num(version)}') + ' · '
            heading = stamp + papers.link(url, name) + ' ' + status
            diffs = ' · '.join(papers.link(read + f'changes/{index}/', t('Compare', 'مقایسه'))
                               for index, _ in edits)
            timeline.append((edits[0][1]['day'], 0, heading + ' · ' + diffs))
            addresses = ' · '.join(papers.link(f'{issue_url}{i}/', t(f'Addresses issue {i}', f'پاسخ به مسئلهٔ {num(i)}'))
                                   for i, issue in enumerate(issues, 1) if n in issue['proposals'])
            row = f'<article class="repo-entry">{heading}<p>{diffs}</p>{addresses}</article>'
            proposals.append(row)
            show('proposals', row, url)
        for url, body in pages(proposals, base + 'proposals/', fa):
            empty = t('No published proposals yet.', 'هنوز پیشنهادی منتشر نشده است.')
            show('proposals', '<div id="repo-review"></div>' + (body or f'<p>{empty}</p>'), url)
        rows = [f'<div class="repo-entry"><time dir="ltr">{day[5:] if study else day}</time> · {label}</div>'
                for day, _, label in sorted(timeline, reverse=True)]
        more = papers.link(read+'changes/', t('All manuscript edits', 'همهٔ ویرایش‌ها')) if events else ''
        if rec.get('history'):
            git = papers.link(rec['history'], t('Git history', 'تاریخچهٔ گیت'))
            more = ' · '.join(filter(None, (more, git)))
        for url, body in pages(rows, base+'history/', fa):
            show('history', body + more or t('No releases yet.', 'هنوز نسخه‌ای منتشر نشده است.'), url)
        rows = [f'<article class="repo-entry"><strong><bdi>{escape(pen)}</bdi></strong>'
                + '<p>' + '<br>'.join(dict.fromkeys(roles)) + '</p></article>'
                for pen, roles in people.items() if not credit_labels.test_credit(dict(pen=pen))]
        for url, body in pages(rows, base+'people/', fa):
            show('people', '<div id="repo-credits"></div>' + (body or t('No public credits yet.', 'هنوز نامی منتشر نشده است.')), url)

        source = paper_catalog.manuscript(rec)
        kind = 'LaTeX' if source.endswith('.tex') else 'Markdown'
        files = rec['git']
        download = (rec['url'] + source if rec.get('source') else
                    files.replace('/src/branch/', '/raw/branch/') + '/' + source)
        body = (f'<div class="repo-entry">{papers.link(files+"/"+source, source)} · {kind} · '
                f'<a download href="{escape(download)}">{t("Download", "دریافت")}</a></div>')
        if study:
            body = ''
            for n, (key, name) in enumerate(wlf.SLUGS.items()):
                raw = files.replace('/src/branch/', '/raw/branch/') + '/' + name
                edit = ''
                if copies:
                    from paper_workspace import copy_url
                    edit = ' · ' + papers.link(copy_url(key, lang), t('Suggest a change', 'پیشنهاد تغییر'))
                body += (f'<div class="repo-entry">{papers.link(files+"/"+name, paper_wlf.section_name(n, fa))} · '
                         f'<a download href="{raw}">{t("Download", "دریافت")}</a>{edit}</div>')
            body += '<div class="repo-entry">' + papers.link(files + '/figures', t('Figures', 'شکل‌ها')) + '</div>'
        if rec.get('code'):
            body += f'<div class="repo-entry">{papers.link(rec["code_url"], rec["code"])}</div>'
        body += papers.link(files, t('Source files', 'همهٔ فایل‌ها'))
        if rec.get('history'):
            body += ' · ' + papers.link(rec['history'], t('Git history', 'تاریخچهٔ گیت'))
        if versions:
            body += ' · ' + papers.link(versions[-1]['pdf_url'], t('Download PDF', 'دریافت پی‌دی‌اف'))
        show('source', body)
