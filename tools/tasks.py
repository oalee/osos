"""Public developer tasks. AI draft, not reviewed by a person."""
if __package__:
    from . import brand
else:
    import brand
from html import escape
from pathlib import Path
import re
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.code_contributions import guide
from say import notes, status_page
from tools import contribution_door
INFRA = 'docs/system/02-infrastructure.md'
FORGE = '/git/osos/osos/src/branch/main/'

# Match the subject, not a row number. Each suggestion is a local first test.
# English | Persian | size | skills
SUGGESTIONS = {
    'Recovery': 'Test an alert when a backup is missing|هشدار نبود نسخهٔ پشتیبان را بیازمایید|S|Python',
    'Hosting': 'Check exported history for accidental disclosure|سابقهٔ خروجی را برای افشای ناخواسته بررسی کنید|M|Git, Python',
    'Accounts': 'Test that guests cannot see private previews|بررسی کنید که مهمان پیش‌نمایش خصوصی را نمی‌بیند|M|HTTP, Python',
    'Editor': 'Check credit after a crash during a shared edit|ثبت سهم افراد را پس از توقف ویرایشگر بیازمایید|M|Git, Python',
    'Records': 'Compare public records with approved fields|اطلاعات عمومی را با فهرست مجاز مقایسه کنید|M|JSON, Python',
    'Build': 'Check that a PDF matches its release|نسخهٔ پی‌دی‌اف را با نسخهٔ منتشرشده بسنجید|M|PDF, Git',
    'Search': 'Try the same search with both forms of Persian yeh|جست‌وجو را با «ی» فارسی و شکل عربی آن بیازمایید|S|JavaScript, Unicode',
    'Platform': 'Test a patch without access to private files|وصله را بدون دسترسی به پرونده‌های خصوصی بیازمایید|M|Linux, Git',
    'Inventory': 'Simulate restoring a backup with a missing thread|بازیابی نسخه‌ای با یک گفت‌وگوی گمشده را شبیه‌سازی کنید|M|Python, SQLite',
    'Audit': 'Test that preview writes stay in temporary storage|محدود بودن تغییرات پیش‌نمایش به فضای موقت را بیازمایید|S|Python, Linux',
    'Parallel': 'Simulate a hosting outage and rollback|قطعی میزبان و بازگشت به نسخهٔ پیشین را شبیه‌سازی کنید|L|DNS, Linux',
    'Migrate': 'Try redeeming one synthetic invitation twice at once|یک دعوت آزمایشی را هم‌زمان دو بار به کار ببرید|M|Python, SQLite',
    'Pilot': 'Replay two competing edits on a sample paper|دو ویرایش هم‌زمان را روی مقالهٔ نمونه بازپخش کنید|L|Git, Python',
    'Private': 'Test who can read a sample report|دسترسی به گزارش نمونه را بیازمایید|M|HTTP, Python',
    'Isolated': 'Make the build reject a damaged PDF|رد شدن پی‌دی‌اف خراب را هنگام ساخت بیازمایید|M|Python, PDF',
    'Search and platform': 'Trace a sample patch through independent review|مسیر وصلهٔ نمونه تا بازبینی مستقل را بررسی کنید|M|Git, Markdown',
    'Only after': 'Rehearse closing a mock moderation queue|بستن صف آزمایشی بررسی پیام‌ها را تمرین کنید|M|Python, HTTP',
    'Level-tab': 'Test how readers find lessons without level tabs|یافتن درس‌ها بدون زبانه‌های سطح را بیازمایید|S|HTML, UX',
    'Explanations': 'Check narration against captions in one explainer|گفتار یک ویدیو را با زیرنویس آن بسنجید|S|WebVTT',
    'The sidebar': 'Test whether readers can find a project from navigation|یافتن پروژه از منو را بیازمایید|S|HTML, UX',
}
FA_SKILLS = {
    'Python': 'پایتون', 'Git': 'گیت', 'HTTP': 'اچ‌تی‌تی‌پی', 'JSON': 'جی‌سون',
    'PDF': 'پی‌دی‌اف', 'JavaScript': 'جاوااسکریپت', 'Unicode': 'یونیکد',
    'Linux': 'لینوکس', 'SQLite': 'اس‌کیوالایت', 'DNS': 'سامانهٔ نام دامنه',
    'Markdown': 'مارک‌داون', 'HTML': 'اچ‌تی‌ام‌ال', 'UX': 'تجربهٔ کاربری',
    'WebVTT': 'زیرنویس وب‌وی‌تی‌تی',
}
UNSAFE = re.compile(r'[/\\@<>:`]|\b[A-Z][A-Z0-9]*(?:-[A-Z]+)*-\d+\b|\b(?:localhost|WLF)\b', re.I)


def suggestion(subject, link):
    for prefix in sorted(SUGGESTIONS, key=len, reverse=True):
        if subject.startswith(prefix):
            return (*SUGGESTIONS[prefix].split('|'), link)
    if subject and not UNSAFE.search(subject):
        return subject, subject, 'M', 'Python', link
    raise ValueError('Add safe bilingual task wording for this source')


def infrastructure(doc):
    section = None
    for line in doc.splitlines():
        if line.startswith('## '):
            section = line.split()[1]
        if section not in ('3.', '4.') or not re.match(r'^\| *\d+ *\|', line):
            continue
        _, number, change, *rest = (part.strip() for part in line.split('|'))
        # The migration preamble explicitly records steps 1 and 2 as implemented.
        if section == '4.' and (int(number) <= 2 or re.search(r'\((done|implemented|complete)\)', change, re.I)):
            continue
        anchor = '3-gaps-in-order-of-impact' if section == '3.' else '4-migration-with-stop-tests'
        yield section, suggestion(change, FORGE + INFRA + '#' + anchor)


def problems(root):
    records = yaml.safe_load((root / 'site/map/graph.yml').read_text())['records']
    pages = [yaml.safe_load(p.read_text()) for p in sorted((root / 'site/problems').glob('*.yml'))]
    for item in records + pages:
        if item.get('status') != 'open' or item.get('private') or item.get('visibility', 'public') != 'public':
            continue
        if item.get('scope') == 'wlf-propaganda' or item.get('draft') or item.get('public') is False:
            continue
        if item.get('kind') == 'issue' and item.get('scope') == 'osos':
            yield suggestion(item['title'], 'decisions/#project-osos')
        elif item.get('kind', 'problem') == 'problem' and (
                item.get('platform') is True or item.get('area') == 'platform' or 'platform' in (item.get('tags') or [])):
            yield suggestion(item['title'], 'problems/')


def findings(root):
    # Only public, structured summaries. Never copy prose from coordination logs.
    for path in sorted(root.glob('**/findings-*.md')):
        if path.is_symlink() or '_build' in path.parts:
            continue
        for line in path.read_text().splitlines():
            if not line.lower().startswith('- [open] '):
                continue
            en, fa, size, skills, link = (s.strip() for s in line[9:].split('|'))
            if (not en or not fa or not skills or UNSAFE.search(en + ' ' + fa + ' ' + skills)
                    or size not in ('S', 'M', 'L') or link not in ('how-it-works/#parts', 'contribute/', 'problems/')):
                raise ValueError('Invalid public finding')
            yield en, fa, size, skills, link


def code_guide(dist, lang, words):
    body = [f'<nav class="hw-nav"><a href="/{lang}/contribute/tasks/">{escape(words["back"])}</a></nav>',
            f'<h1 class="ol-h1">{escape(words["title"])}</h1><p class="ol-lead">{escape(words["lead"])}</p>']
    for section in words['sections']:
        body.append(f'<section class="hw-sec"><h2>{escape(section["heading"])}</h2><p>{escape(section["text"])}</p>')
        blocks = section.get('alternatives', [])
        if 'commands' in section:
            blocks = ['\n'.join(section['commands'])]
        for block in blocks:
            body.append(f'<pre class="hw-command" dir="ltr"><code>{escape(block)}</code></pre>')
        if section.get('after'):
            body.append(f'<p>{escape(section["after"])}</p>')
        body.append('</section>')
    body.append(f'<p><a href="{FORGE}README.md">{escape(words["readme"])}</a> · '
                f'<a href="{FORGE}CONTRIBUTING.md">{escape(words["more"])}</a></p>')
    write_page(dist, lang, '', escape(words['title']), ''.join(body), section='code')


def groups_for(root):
    rows = list(infrastructure((root / INFRA).read_text()))
    return [
        ('Infrastructure gaps', 'کاستی‌های زیرساخت', [t for k, t in rows if k == '3.']),
        ('Unfinished steps', 'گام‌های ناتمام', [t for k, t in rows if k == '4.']),
        ('Open platform problems', 'مشکلات باز سامانه', list(problems(root))),
        ('Open findings', 'یافته‌های باز', list(findings(root / 'docs'))),
    ]


def reservable(groups):
    """Only unambiguous addresses made from public English titles."""
    titles = {}
    for _, _, rows in groups:
        for title, _, _, _, _ in rows:
            slug = re.sub('[^a-z0-9]+', '-', title.lower()).strip('-')
            if slug and len(slug) <= 160 and not UNSAFE.search(title):
                titles[slug] = title if slug not in titles else None
    return {slug: title for slug, title in titles.items() if title}


def build(dist, root=ROOT, *, early=False):
    guides = brand.expand(yaml.safe_load((ROOT / 'site/code-guide.yml').read_text()))
    for lang, words in guides.items():
        code_guide(dist, lang, words)
    settings = root / 'editor/config.json'
    intake = settings.is_file() and notes.platform_enabled(
        yaml.safe_load(settings.read_text()), notes.settings(root / 'site/chipin.yml'))
    for lang in ('en', 'fa'):
        title, body = guide(lang, intake)
        write_page(dist, lang, 'send', title, body)
    groups = groups_for(root)
    addresses = {title: slug for slug, title in reservable(groups).items()} if intake else {}
    categories = {
        'code': {'Python','JavaScript','Git','HTTP','Linux'},
        'design': {'UX','HTML'},
        'data': {'JSON','SQLite'},
        'translate': {'Unicode','WebVTT'},
    }
    starters = '' if early else starter_cards(dist, root)
    for skill in ('', *categories):
        filtered = [(en, fa, [row for row in tasks if not skill or
                     categories[skill].intersection(map(str.strip, row[3].split(',')))])
                    for en, fa, tasks in groups]
        if not skill or any(rows for _, _, rows in filtered):
            render(dist, skill, filtered, intake, guides, starters, addresses)


def starter_cards(dist, root):
    import starter_tasks
    return starter_tasks.cards(dist, root, status_page.words()['en']['first_tasks'])


def render(dist, skill, groups, intake=False, guides=None, starters='', addresses=None):
    for lang in ('en', 'fa'):
        fa = lang == 'fa'
        title = 'فرصت‌های مشارکت' if fa else 'Tasks to pick up'
        intro = ('برای توسعهٔ سامانه از دادهٔ ساختگی و محیط محلی استفاده کنید. هنوز راه عمومی برای ارسال کد نداریم. اندازهٔ کار فقط برای نخستین آزمون است. سند فنی به انگلیسی است.'
                 if fa else 'Use local fixtures to contribute code. Code submissions are still closed. Each link gives context for a first check. Sizes estimate that check, not the whole project.')
        sizes = ('کوچک', 'متوسط', 'بزرگ') if fa else ('Small', 'Medium', 'Large')
        back = 'راهنمای مشارکت' if fa else 'How to contribute'
        guide = f'/{lang}/contribute/tasks/send/'
        practice = 'تمرین هشدار پشتیبان' if fa else 'Try the backup alert example'
        handoff = 'ذخیرهٔ وصله روی رایانهٔ خودتان' if fa else 'Save a patch locally'
        if intake:
            handoff = 'فرستادن وصله برای بازبینی' if fa else 'Send a patch for review'
            intro = (f'برای فرستادن وصله حساب {brand.FA} لازم است. اندازهٔ کار برای نخستین آزمون است.' if fa else
                     f'Send a private patch with your {brand.EN} account. Sizes estimate the first check.')
        start = '' if fa or skill else '<!--first-->' + starters + '<!--/first-->'
        body = [f'<nav class="hw-nav"><a href="/{lang}/contribute/">{back}</a></nav>'
                f'<h1 class="ol-h1">{title}</h1>{start}']
        if not fa and not skill and not intake:
            # The skill pages remain available as local exercises.
            write_page(dist, lang, skill, title, ''.join(body))
            continue
        body.append(f'<p class="ol-lead">{escape(intro)}</p>'
                    f'<p><a href="{guide}">{practice}</a> · <a href="{guide}#send">{handoff}</a></p>')
        if guides and lang in guides:
            body.append(f'<p><a href="/{lang}/contribute/code/">{escape(guides[lang]["link"])}</a></p>')
        if not fa and skill == "design":
            words = status_page.words()[lang]["forms"]["note"]["findings"]
            action = escape(words["closed"])
            if "fault" in contribution_door.live_kinds():
                url = contribution_door.context(lang, "fault", "") + "&mode=journey"
                action = f'<a href="{escape(url)}">{escape(words["start"])}</a>'
            body.append(f'<section class="hw-sec" id="journey"><h2>{escape(words["task"])}</h2>'
                        f'<p>{escape(words["exercise"])}</p><p>{escape(words["sheet"])}</p><p>{action}</p></section>')
        for english, persian, tasks in groups:
            if not tasks:
                continue
            body.append(f'<section class="hw-sec"><h2>{persian if fa else english}</h2><ul class="hw-cards">')
            if not fa and not skill:
                tasks = tasks[:4]
            for en, translated, size, skills, link in tasks:
                url = link if link.startswith('/') else f'/{lang}/{link}'
                if fa:
                    skills = '، '.join(FA_SKILLS.get(k, k) for k in map(str.strip, skills.split(',')))
                body.append(f'<li><a href="{escape(url)}"><strong><bdi>{escape(translated if fa else en)}</bdi></strong>'
                            f' <span>{sizes["SML".index(size)]} · <bdi>{escape(skills)}</bdi></span></a>')
                if intake and not fa and addresses and en in addresses:
                    body.append(f'<a href="/account/code-task/?task={addresses[en]}" '
                                f'aria-label="Check availability for {escape(en)}">Check availability</a>')
                body.append('</li>')
            body.append('</ul></section>')
        body.append(f'<p><a href="{guide}#send">{handoff}</a></p>')
        write_page(dist, lang, skill, title, ''.join(body))


def write_page(dist, lang, skill, title, body, section='tasks'):
    fa = lang == 'fa'
    label = 'پیش‌نویس هوش مصنوعی، بازبینی انسانی نشده' if fa else 'AI draft, not reviewed by a person.'
    out = dist / lang / 'contribute' / section / skill
    out.mkdir(parents=True, exist_ok=True)
    (out / 'index.html').write_text(f"""<!doctype html>
<html lang="{lang}" dir="{'rtl' if fa else 'ltr'}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title} · {escape(brand.name(lang))}</title>
<link rel="stylesheet" href="/assets/vazirmatn.css">
<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/how.css">
</head><body>
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js" defer></script>
<main class="hw" id="tasks">{body}<p class="ol-ai hw-ai">{label}</p></main></body></html>""")


def refresh(dist, root=ROOT):
    page = dist / 'en/contribute/tasks/index.html'
    before, marker, rest = page.read_text().partition('<!--first-->')
    _, end, after = rest.partition('<!--/first-->')
    if not marker or not end:
        raise ValueError('Missing starter task slot')
    page.write_text(before + marker + starter_cards(dist, root) + end + after)


if __name__ == '__main__':
    dist = Path(sys.argv[1])
    if '--refresh' in sys.argv:
        refresh(dist)
    else:
        build(dist, early='--early' in sys.argv)
