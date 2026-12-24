r"""E2E-01. Run from a scratch checkout with the integrated UTFIX changes.

Use a complete local release build in site/_build/html (including both languages,
WLF reading pages, paper workspace hook, tagged versions and PDFs). With existing
editor dependencies and local osos-pw image, in separate shells from repo root:

  python3 -m http.server 8094 --bind 127.0.0.1 --directory site/_build/html
  (cd editor && npm run build)
  python3 -B tests/test_pw_journeys.py
  python3 -B tests/run_pw_journeys.py http://127.0.0.1:8094

The launcher starts an ephemeral loopback editor and runs all three in Docker.
Use sg docker -c 'python3 -B tests/run_pw_journeys.py' if needed. BASE defaults
to the origin above. Run just the two read-only journeys against any BASE with

  docker run --pull=never --rm --network host -v "$PWD/tests:/t:ro" osos-pw \
    python3 -B /t/pw_journeys.py http://127.0.0.1:8094

No remote Git, DOI or editor requests. Check Git destinations on the page.
The scratch reading page loads just the paper bar assets, as in workspace2a.
"""
import argparse
import hashlib
import json
import re
import sys
import traceback
from urllib.parse import unquote, urlsplit

DEFAULT = 'http://127.0.0.1:8094'
SLUG = 'open-science-civic-tech'
PAPER = f'/en/papers/{SLUG}/'
RICH = '#rich .ProseMirror'
ISSUES = []


def origin(value):
    u = urlsplit(value)
    if (u.scheme not in ('http', 'https') or not u.hostname or u.username is not None
            or u.path not in ('', '/') or u.query or u.fragment or '\\' in value):
        raise ValueError('BASE must be an HTTP(S) origin')
    return f'{u.scheme}://{u.netloc}'


def permitted(base, url, method, scratch=False):
    u = urlsplit(url)
    if f'{u.scheme}://{u.netloc}' != base:
        return False
    if scratch:
        return method in ('GET', 'HEAD', 'POST')
    path = unquote(u.path).lower().replace('\\', '/')
    return (method in ('GET', 'HEAD') and '..' not in path.split('/')
            and not {'edit', 'i', 'git'}.intersection(path.split('/'))
            and '%' not in path and ';' not in path)


def page(browser, base, phone=False, fa=False, key=None, width=375):
    ctx = browser.new_context(viewport=dict(width=width, height=568 if width == 320 else 812) if phone else dict(width=1366, height=768),
                              has_touch=phone, is_mobile=phone, device_scale_factor=2 if phone else 1,
                              locale='fa-IR' if fa else 'en-US', service_workers='block')
    ctx.set_default_timeout(12000)
    if key:
        ctx.add_init_script("localStorage.setItem('osos-editor-view','rich')")
    ctx.add_init_script("window.WebSocket = class { constructor(){throw Error('offline')} }")
    if hasattr(ctx, 'route_web_socket'):
        ctx.route_web_socket('**/*', lambda ws: ws.close())

    def intercept(route):
        req = route.request
        if not permitted(base, req.url, req.method, bool(key)) or req.resource_type == 'media':
            return route.abort()
        if key:
            return route.continue_(headers={**req.headers, 'x-journey': key})
        # A browser continuation can follow redirects without another route event.
        response = route.fetch(max_redirects=0)
        route.fulfill(response=response)

    ctx.route('**/*', intercept)
    p = ctx.new_page()
    p.on('dialog', lambda d: d.dismiss())
    return p


def layout(p, step):
    width, scroll = p.evaluate("""async () => {
        await document.fonts.ready;
        return [innerWidth, Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)]
    }""")
    expected = p.viewport_size['width']
    if width != expected or scroll > expected:
        ISSUES.append(f'{step} at {expected}px: viewport {width}, content {scroll}')


def see(p, selector, *words):
    node = p.locator(selector).first
    expect(node).to_be_visible()
    for word in words:
        expect(node).to_contain_text(word, use_inner_text=True, ignore_case=True)
    layout(p, selector + ' ' + str(words[:1]))
    return node


def target(p, node, label):
    expect(node).to_be_visible()
    node.scroll_into_view_if_needed()
    layout(p, label)
    if p.viewport_size['width'] <= 414:
        box = node.bounding_box()
        if not box or min(box['width'], box['height']) < 44:
            ISSUES.append(f'{label} needs 44 × 44 CSS px, got {box}')
    return node


def press(p, selector, text=None):
    node = p.locator(selector)
    if text:
        node = node.filter(has_text=text)
    node = target(p, node.first, text or selector)
    if p.viewport_size['width'] <= 414:
        node.tap()
    else:
        node.click()


def visit(p, base, path):
    print('Visit', path, flush=True)
    response = p.goto(base + path, wait_until='domcontentloaded')
    assert response and response.ok, path
    if path.startswith('/fa/'):
        expect(p.locator('html')).to_have_attribute('lang', 'fa')
        expect(p.locator('html')).to_have_attribute('dir', 'rtl')
    layout(p, path)


def follow(p, base, path, text=None):
    press(p, f'a[href="{path}"]:visible', text)
    p.wait_for_url(re.compile('^' + re.escape(base + path) + '$'))
    if path.startswith('/fa/'):
        expect(p.locator('html')).to_have_attribute('lang', 'fa')
        expect(p.locator('html')).to_have_attribute('dir', 'rtl')
    layout(p, path)


def find_sources(browser, base):
    """Three taps from the unchanged landing to an evidenced gap."""
    for lang, width in [('en', 320), ('en', 375), ('en', 414), ('fa', 375)]:
        p = page(browser, base, phone=True, fa=lang=='fa', width=width)
        visit(p,base,f'/{lang}/')
        press(p,'.ob-dockdoor[data-door="problems"]')
        press(p,'.item-tabs a[data-tab="help"]')
        see(p,'.item-tabs a[aria-current="page"]','Needs help' if lang=='en' else 'کمک می‌خواهد')
        need = 'sources' if lang=='en' else 'منبع'
        press(p,f'.item-row:has(strong:text("{need}")) h2 a')
        see(p,'#needs',need)
        p.context.close()


def tasks(browser, base):
    for lang in ('en', 'fa'):
        for phone in (True, False):
            p = page(browser, base, phone=phone, fa=lang == 'fa')
            visit(p, base, f'/{lang}/contribute/tasks/')
            see(p, '#osos-bar')
            main = see(p, 'main#tasks')
            expect(main).to_have_css('direction', 'rtl' if lang == 'fa' else 'ltr')
            grid = see(p, '.hw-cards')
            expect(grid).to_have_css('display', 'grid')
            columns = grid.evaluate('e => getComputedStyle(e).gridTemplateColumns.split(" ").length')
            assert columns == (1 if phone else 2), (lang, phone, columns)
            cards = main.locator('.hw-cards a')
            expect(cards.first).to_be_visible()
            assert cards.evaluate_all("""links => links.every(link => {
                const b = link.getBoundingClientRect()
                return b.height >= 44 && b.left >= 0 && b.right <= innerWidth
            })"""), (lang, phone)
            p.context.close()


def farsi(browser, base):
    p = page(browser, base, phone=True, fa=True)
    visit(p, base, '/fa/')
    see(p, 'body', 'علمی که هر کسی', 'علم باز', 'هوش مصنوعی')
    follow(p, base, '/fa/papers/', 'مقاله‌ها را بخوانید')
    see(p, 'body', 'هوش مصنوعی', 'زن، زندگی، آزادی', 'فناوری مدنی')
    follow(p, base, '/fa/wlf-explainer/', 'خلاصهٔ ساده به فارسی')
    article = see(p, 'main', 'دو گام', 'پروپاگاندا')
    expect(article).not_to_contain_text('This part is not translated')
    visit(p, base, '/fa/papers/')
    follow(p, base, '/fa/wlf-paper/', 'زن، زندگی، آزادی')
    see(p, '.os-sheetbtn', 'زن، زندگی، آزادی')
    see(p, '.rp-work', 'خواندن')
    press(p, '.rp-work button[data-tab=errors]', 'خطاها')
    see(p, '#paper-errors', 'ویرایش گروهی این مقاله فعال نیست')
    expect(p.locator('.pb-btn,.pb-report')).to_have_count(0)
    visit(p, base, '/fa/papers/')
    follow(p, base, PAPER.replace('/en/', '/fa/'), 'فناوری مدنی')
    see(p, '.rp-hub', 'خلاصه', 'پرسش‌ها', 'نسخه‌ها')
    see(p, '#paper-bar', 'فقط با دعوت')
    follow(p, base, '/fa/contribute/', 'مشارکت')
    see(p, 'body', 'دعوت', 'گزارش خطا', 'فرم عمومی')
    visit(p, base, '/fa/')
    follow(p, base, '/fa/learn/', 'یادگیری را شروع کنید')
    see(p, 'main', 'علم چگونه کار می‌کند', 'درس', 'زیست')
    follow(p, base, '/fa/learn/how-science-works/', 'علم چگونه کار می‌کند')
    see(p, 'main', 'علم چگونه کار می‌کند', 'علم چیست')
    follow(p, base, '/fa/what-is-science/?path=how-science-works', 'علم چیست')
    see(p, 'main', 'علم چیست', 'دو هزار سال')
    visit(p, base, '/fa/learn/')
    follow(p, base, '/fa/video/osos-pilot-layman/?path=what-open-science-is', 'علم باز')
    see(p, 'body', 'فارسی', 'English')
    see(p, '#script .vp-stext', 'ریحان')
    p.context.close()


def researcher(browser, base):
    p = page(browser, base)
    visit(p, base, '/en/')
    see(p, 'body', 'Science that everyone can learn', 'AI')
    follow(p, base, '/en/about/', 'About')
    see(p, 'body', 'Who runs Open Source Science', 'pen name', 'AI tools')
    see(p, 'a[href="/git/osos"]', 'Code and history')
    follow(p, base, '/en/people/', 'Who is here')
    see(p, '.people-one', 'Jolly Ocelot')
    visit(p, base, '/en/')
    follow(p, base, '/en/papers/', 'Read the papers')
    see(p, 'body', 'Draft, written with AI', 'not yet approved')
    follow(p, base, PAPER, 'Carrying ideas further')
    see(p, '#reading', 'no person has reviewed it', 'what would falsify the view',
        'Appendix A', 'No field trial is reported')
    see(p, '#paper-bar', 'Co-writing requires an invitation')
    expect(p.locator('.pb-btn,.pb-report')).to_have_count(0)
    press(p, '.rp-work button[data-tab=errors]', 'Errors')
    see(p, '#paper-errors', 'No errors have been reported publicly yet', 'invitation')
    press(p, '.rp-work a[href$="#research-questions"]', 'Questions')
    if not p.locator('#research-questions[open]').count():
        press(p, '#research-questions summary', 'Research questions')
    see(p, '#research-questions a', 'What is open science')
    press(p, '.rp-follow summary', 'Follow')
    see(p, '.rp-follow a[href$="/site.atom"]', 'All Open Source Science news')
    more = see(p, '.rp-more summary', 'More ways')
    if not p.locator('.rp-more[open]').count():
        more.click()
    see(p, f'a[href="/git/osos/osos/commits/branch/main/site/projects/{SLUG}"]:visible', 'Revision history')
    follow(p, base, PAPER + 'versions/', 'Versions')
    see(p, '#v1', 'Version 1', 'PDF')
    see(p, '#v2', 'Version 2', 'PDF')
    press(p, '#v2 summary', 'Cite this version')
    see(p, '#v2 .pv-cite', 'DOI: not yet', 'Carrying ideas further', '@misc')
    pdf = see(p, f'a[href="/papers/{SLUG}/latest.pdf"]')
    assert pdf.evaluate("""async a => {
        const r = await fetch(a.href);
        return r.ok && r.headers.get('content-type').startsWith('application/pdf')
            && (await (await r.blob()).slice(0,5).text()) === '%PDF-';
    }"""), 'Latest PDF missing or invalid'
    follow(p, base, PAPER + 'versions/v2/', 'What changed from version 1')
    see(p, 'body', 'changed', 'added', 'removed')
    for tag in ('ins', 'del'):
        see(p, f'{tag}:visible', re.compile(r'\S'))
    visit(p, base, PAPER)
    follow(p, base, '/en/contribute/', 'How to take part')
    see(p, 'body', 'invitation', 'Flag an error', 'How credit works', 'appeal')
    p.context.close()


def report(p, base, phone):
    visit(p, base, '/reviewer')
    see(p, '#welcome', 'Sara Reviewer', 'pen name', 'credits')
    see(p, RICH, 'Carrying ideas further')
    if phone:
        expect(p.locator('#file-list .file').first).to_be_hidden()
    press(p, '#welcome button', 'Confirm')
    expect(p.locator('#welcome')).to_be_hidden()
    visit(p, base, PAPER)
    for selector, label in [('.pb-edit', 'Edit'), ('#paper-bar .pb-propose', 'Make your copy')]:
        target(p, see(p, selector, label), label)
    link = p.locator('#reading .pb-report').nth(5 if phone else 3)
    para = link.locator('..')
    words = ' '.join(para.inner_text().split()[:4])
    if phone:
        target(p, para, 'Report paragraph').tap()
    else:
        para.hover()
    target(p, link, 'Report an error')
    expect(link).to_have_text('Report an error')
    if phone:
        link.tap()
    else:
        link.click()
    see(p, '.draft.type-error', 'Error', words, 'invited reviewers')
    expect(p.locator('#welcome')).to_be_hidden()
    message = 'Please check the date.' if phone else 'Please check the wording against the source.'
    field = target(p, p.locator('.draft-in'), 'Error description')
    expect(field).to_have_attribute('placeholder', re.compile('What is wrong'))
    field.fill(message)
    press(p, '.draft button.primary', 'Send')
    see(p, '#status-text', 'Error sent')
    expect(p.locator('.draft-in')).to_have_count(0)
    if not phone:
        see(p, '.card.type-error:visible', message)
    visit(p, base, PAPER)
    press(p, '#paper-bar .pb-propose', 'Make your copy')
    see(p, '#copybar.on', 'This is your copy',
        'Only accepted edits reach the paper' if phone else 'until the author accepts')
    see(p, RICH, 'Carrying ideas further')


def append_text(p, index, phrase):
    paragraphs = p.locator(RICH + ' > p').filter(has_text=re.compile('.{121}'))
    node = paragraphs.nth(index)
    target(p, node, 'Paragraph to edit')
    if p.viewport_size['width'] <= 414:
        node.tap()
    else:
        node.click()
    node.evaluate('e => getSelection().collapse(e, e.childNodes.length)')
    p.keyboard.insert_text(' ' + phrase)
    expect(node).to_contain_text(phrase)
    layout(p, phrase)


def collaborator(browser, fixture):
    port, key = fixture
    if type(port) is not int or not 1024 <= port <= 65535 or not re.fullmatch('[a-f0-9]{48}', key):
        raise ValueError('Invalid scratch fixture')
    base = f'http://127.0.0.1:{port}'
    probe = browser.new_context()
    try:
        proof = probe.request.get(base + '/fixture-check', max_redirects=0)
        if proof.status != 200 or proof.text() != hashlib.sha256(key.encode()).hexdigest():
            raise RuntimeError('No matching scratch editor')
    finally:
        probe.close()
    p = page(browser, base, key=key)
    report(p, base, False)
    first, second = 'Check the Budapest definition.', 'Check the journal fee figure.'
    append_text(p, 0, first)
    append_text(p, 1, second)
    see(p, '#cpstate', '2 paragraphs changed')
    press(p, '#cp-send', 'Propose these changes')
    see(p, '.modal.send', 'The author reads', first, second)
    summary = 'Clarify the definition and fees'
    claim = 'Open access includes free availability.'
    p.fill('#fr-summary', summary)
    p.fill('#cl-stmt-1', claim)
    p.fill('#cl-src-1', 'https://www.budapestopenaccessinitiative.org/read/')
    fee_claim = 'Journal fees vary.'
    p.fill('#cl-stmt-2', fee_claim)
    p.fill('#cl-src-2', 'DOAJ 2023')
    press(p, '#fr-send', 'Send')
    see(p, '#cpstate', 'Accepted 0 · Not accepted 0 · Sent, waiting 2')

    owner = page(browser, base, key=key)
    visit(owner, base, '/author')
    see(owner, RICH, 'Carrying ideas further')
    press(owner, '#btn-changes', 'Changes')
    see(owner, '#changes-box .chcard', 'Sara Reviewer', summary, claim, fee_claim, 'DOAJ 2023', 'Has evidence',
        'Before', 'After', first, second)
    form = owner.locator('.chpara').filter(has_text=first).locator('form.decision')
    form.locator('select').select_option(label='Accept')
    form.locator('textarea').fill('The reference supports this change.')
    form.locator('button').click()
    see(owner, '#toast.show', 'Accepted · 1')
    if not owner.is_visible('#changes-box'):
        press(owner, '#btn-changes')
    form = owner.locator('.chpara').filter(has_text=second).locator('form.decision')
    form.locator('select').select_option(label='Decline')
    assert 'Why? Write at least one sentence.' in form.inner_text()
    reason = 'Please cite the exact page for the fee figure.'
    form.locator('textarea').fill(reason)
    form.locator('button').click()
    see(owner, '#toast.show', 'Not accepted · 1')
    owner.context.close()

    p.reload()
    see(p, '#cpstate', 'Accepted 1 · Not accepted 1 · Sent, waiting 0')
    press(p, '#cpstate summary')
    see(p, '#cpstate', reason, first, second)
    see(p, '.copy-outcome[data-outcome="Accepted"]', first)
    see(p, '.copy-outcome[data-outcome*="exact page"]', second)
    press(p, '#cp-back', 'Back to the paper')
    see(p, '#toolbar', 'recorded as suggestions')
    paper = see(p, RICH, first)
    expect(paper).not_to_contain_text(second)
    press(p, '#btn-history', 'History')
    see(p, '.hlist', "Sara Reviewer's change, accepted by Ola Owner")
    press(p, '#btn-who', 'Who wrote this')
    see(p, '.whodoc', 'Sara Reviewer')
    p.context.close()

    mobile = page(browser, base, phone=True, key=key)
    report(mobile, base, True)
    see(mobile, '#cpstate', 'Accepted 1 · Not accepted 1')
    assert mobile.locator('#copybar').bounding_box()['height'] < 160, 'Phone copy banner too tall'
    append_text(mobile, 1, 'See the fee table.')
    press(mobile, '#cp-send', 'Send')
    see(mobile, '.send .pchange', second, 'See the fee table.')
    expect(mobile.locator('.send .pchange')).to_have_count(1)
    for selector, value in [('#fr-summary', 'Source for fees'), ('#cl-stmt-1', 'Fees vary.'),
                            ('#cl-src-1', 'https://doaj.org/')]:
        target(mobile, mobile.locator(selector), selector).fill(value)
    target(mobile, see(mobile, '#fr-send', 'Send'), 'Propose these changes')
    mobile.context.close()


def main():
    global expect
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('BASE', nargs='?', default=DEFAULT, type=origin)
    parser.add_argument('--fixture', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    jobs = [(find_sources, args.BASE), (farsi, args.BASE), (researcher, args.BASE), (tasks, args.BASE)]
    if args.fixture:
        jobs.append((collaborator, json.load(sys.stdin)))
    else:
        print('Read-only run. Use tests/run_pw_journeys.py for the scratch collaborator.')
    from playwright.sync_api import sync_playwright, expect
    expect.set_options(timeout=12000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for journey, arg in jobs:
            before = len(ISSUES)
            try:
                journey(browser, arg)
            except Exception:
                traceback.print_exc()
                ISSUES.append(journey.__name__ + ' failed')
            finally:
                for ctx in browser.contexts:
                    ctx.close()
            print('PASS' if len(ISSUES) == before else 'FAIL', journey.__name__, flush=True)
        browser.close()
    for issue in ISSUES:
        print('FAIL', issue)
    return int(bool(ISSUES))


if __name__ == '__main__':
    sys.exit(main())
