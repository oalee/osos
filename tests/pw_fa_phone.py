"""Run against local build files only: python3 -B tests/pw_fa_phone.py DIST OUT."""
from pathlib import Path
import sys
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

dist, out = (Path(s).resolve() for s in sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
origin = 'https://reader.invalid'


def local(route):
    url = urlsplit(route.request.url)
    target = (dist / url.path.lstrip('/')).resolve()
    if url.netloc != 'reader.invalid' or not target.is_relative_to(dist) or url.path.startswith('/edit/'):
        return route.abort()
    if target.is_dir():
        target = target / 'index.html'
    if not target.is_file():
        return route.fulfill(status=404, body='')
    route.fulfill(path=target)


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for lang in ('fa', 'en'):
        page = browser.new_page(viewport={'width': 375, 'height': 812}, is_mobile=True, has_touch=True,
                                service_workers='block')
        page.route('**/*', local)
        page.set_default_timeout(5000)

        def visit(path):
            assert page.goto(f'{origin}/{lang}/{path}', wait_until='networkidle').ok
            assert page.evaluate('document.documentElement.scrollWidth <= 375'), path
            if lang == 'fa':
                page.screenshot(path=out / ((path.strip('/').replace('/', '-') or 'home') + '.png'))

        visit('wlf-explainer/')
        assert page.locator('[data-ai-draft]').first.is_visible()
        assert not page.locator('[data-ai-draft] button').count()
        if lang == 'fa':
            text = page.locator('main').inner_text()
            assert 'دو گام' in text and 'This part is not translated' not in text
            assert page.locator('.adm-t').first.inner_text() == 'یادداشت'
        visit('contribute/')
        label = page.locator('[data-ai-draft] button').first
        assert label.is_visible()
        label.tap()
        assert label.get_attribute('aria-expanded') == 'true'
        targets = ('questions', 'learn', 'faq') if lang == 'fa' else ('papers/open-science-civic-tech', 'wlf-paper')
        for target in targets:
            assert page.locator(f'main a[href="/{lang}/{target}/"]').count()
        for path in ('contribute/', '', 'how-it-works/'):
            visit(path)
            terms = page.locator('button.osos-term')
            assert terms.count() == (1 if path == 'contribute/' else 2), (lang, path, terms.all_text_contents())
            for term in terms.all():
                term.evaluate("e => {for (let p=e.parentElement; p; p=p.parentElement) if (p.tagName==='DETAILS') p.open=true}")
                term.tap()
                assert term.evaluate('e => !e.nextElementSibling.hidden')
                term.press('Enter')
                assert term.evaluate('e => e.nextElementSibling.hidden')
        if lang == 'fa':
            visit('papers/')
            assert page.get_by_text('خلاصهٔ ساده به فارسی', exact=True).is_visible()
            visit('wlf-paper/')
            assert 'زن، زندگی، آزادی' in page.locator('.os-sheetbtn').inner_text()
            visit('papers/open-science-civic-tech/')
            assert 'به انگلیسی' not in page.locator('.pw-tabs[data-repo]').inner_text()
            visit('learn/')
        page.close()
    browser.close()
