"""Offline checks with a local public HTML tree. Run with DIST and optional screenshot directory."""
from pathlib import Path
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect

DIST = Path(sys.argv[1]).resolve()
SHOTS = Path(sys.argv[2]) if len(sys.argv) > 2 else None
ORIGIN = 'https://reader.invalid'
PAPER = 'open-science-civic-tech'
REPORTS = '/edit/api/reader-reports'


def check(browser, lang, width):
    page = browser.new_page(viewport=dict(width=width, height=844 if width == 390 else 768),
                            locale=lang, service_workers='block')
    errors, requests = [], []
    flags = {}
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('console', lambda message: errors.append(message.text) if message.type == 'error' else None)

    def serve(route):
        url = urlsplit(route.request.url)
        path = url.path
        requests.append(path)
        assert url.netloc == 'reader.invalid'
        if path in ('/api/me', '/edit/api/me'):
            return route.fulfill(json=dict(signed_in=False, features=flags))
        if path == REPORTS:
            return route.fulfill(json=dict(errors=[]))
        if path == '/edit/api/error-fixes':
            return route.fulfill(json=dict(version=2, fixes=[]))
        asset = (DIST / path.lstrip('/')).resolve()
        if asset.is_dir():
            asset /= 'index.html'
        if not asset.is_relative_to(DIST) or not asset.is_file():
            errors.append(path)
            return route.fulfill(status=404)
        return route.fulfill(path=asset)

    page.route('**/*', serve)
    base = f'{ORIGIN}/{lang}/'
    page.goto(base + 'search/', wait_until='networkidle')
    start = page.locator('#search-start')
    expect(start).to_be_visible()
    expect(start.locator('section')).to_have_count(3)
    for link in start.locator('a').all():
        href = link.get_attribute('href')
        assert href.startswith('/' + lang + '/') and (DIST / href.strip('/') / 'index.html').is_file(), href
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    if SHOTS:
        page.screenshot(path=SHOTS / f'search-{lang}-{width}.png')
    query = page.locator('#all-query')
    query.fill('علم' if lang == 'fa' else 'science')
    expect(start).to_be_hidden()
    expect(page.locator('#all-results a').first).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    query.fill('')
    expect(start).to_be_visible()
    expect(page.locator('#all-results a')).to_have_count(0)
    page.goto(base + f'papers/{PAPER}/', wait_until='networkidle')
    assert REPORTS not in requests and not errors, (requests, errors)

    # Rehearse the older reader without repository tabs as well. A missing
    # switch and a false switch must both leave the endpoint untouched.
    page.route('**/legacy/', lambda route: route.fulfill(content_type='text/html', body=f'''
        <html lang="{lang}"><div id="paper-bar" data-paper="{PAPER}"></div>
        <script src="/en/_app/paper-bar.js"></script></html>'''))
    for enabled in (None, False, True):
        flags.clear()
        if enabled is not None:
            flags['reader_reports'] = enabled
        requests.clear()
        page.goto(base + 'legacy/', wait_until='networkidle')
        assert requests.count(REPORTS) == int(enabled is True), requests
        assert not errors, errors
    page.close()
    print(lang, width, 'passed')


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for lang in ('en', 'fa'):
        for width in (390, 1366):
            check(browser, lang, width)
    browser.close()
