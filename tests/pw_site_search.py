"""Offline Playwright check. Intercept every request, including the index."""
import os
from pathlib import Path
from urllib.parse import urlsplit
from test_search02 import fixture as build_fixture
from playwright.sync_api import sync_playwright

shell = Path(__file__).resolve().parents[1] / 'shell'
dist = build_fixture()
shots = os.environ.get('SEARCH_SHOTS')
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for lang in ('en', 'fa'):
        for width in (375, 1366):
            page = browser.new_page(viewport=dict(width=width, height=720))
            direction = 'rtl' if lang == 'fa' else 'ltr'
            url = f'https://fixture.invalid/{lang}/'
            title = 'آلبرت اینشتین' if lang == 'fa' else 'Apple'
            def fixture(route):
                if route.request.url == url:
                    route.fulfill(content_type='text/html', body=f'<html lang="{lang}" dir="{direction}"><body></body></html>')
                elif route.request.url == url + 'search.json':
                    route.fulfill(json=[dict(title=title, text='test', aliases='انیشتین', url='#hit', label='Draft')])
                elif lang == 'en':
                    path = urlsplit(route.request.url).path
                    if path.endswith('/'):
                        path += 'index.html'
                    asset = dist/path.lstrip('/')
                    if asset.is_file():
                        mime = 'text/javascript' if path.endswith('.js') else 'application/json' if path.endswith('.json') else 'text/html'
                        route.fulfill(content_type=mime,body=asset.read_text())
                    elif path.endswith(('items.css', 'shell.css', 'ds.css')):
                        route.fulfill(content_type='text/css',body=(shell/Path(path).name).read_text())
                    elif path.endswith('osos-topbar.css'):
                        route.fulfill(content_type='text/css',body=(shell/'topbar.css').read_text()+(shell/'look.css').read_text())
                    elif path.endswith('osos-topbar.js'):
                        route.fulfill(content_type='text/javascript',body=(shell/'topbar.js').read_text())
                    else:
                        route.abort()
                else:
                    route.abort()
            page.route('**/*', fixture)
            page.goto(url)
            for css in ['topbar.css', 'look.css']:
                page.add_style_tag(path=shell / css)
            page.add_script_tag(path=shell / 'topbar.js')
            q = page.locator('#ob-q')
            if width == 375:
                page.locator('#ob-searchbtn').press('Enter')
                assert q.evaluate('e => e === document.activeElement')
            q.fill('انیشتین' if lang == 'fa' else 'apple')
            hit = page.locator('#ob-results a.ob-first')
            assert title in hit.inner_text()
            for item in (q, hit):
                box = item.bounding_box()
                assert box['x'] >= 0 and box['x'] + box['width'] <= width
            if lang == 'en':
                assert hit.locator('mark').count()
                if shots:
                    page.screenshot(path=Path(shots)/f'preview-{width}.png')
            q.press('ArrowDown')
            assert hit.evaluate('e => e === document.activeElement')
            hit.press('Escape')
            assert hit.count() == 0
            if width == 375:
                assert q.is_hidden()
                page.locator('#ob-searchbtn').press('Enter')
            q.press('Enter')
            if lang == 'fa':
                page.wait_for_url(url + '#hit')
            else:
                page.wait_for_url(url + 'search/?q=apple')
                page.locator('#all-results mark').first.wait_for()
                assert page.locator('#all-results a').count() == 10
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                if shots:
                    page.screenshot(path=Path(shots)/f'results-{width}.png')
                if width == 375:
                    page.locator('#search-kind').select_option(label='Papers (1)')
                else:
                    page.locator('.item-tabs a[href*="kind=papers"]').click()
                target = page.locator('#all-results a[href$="#p-method-1"]')
                target.wait_for()
                page.locator('#all-query').press('ArrowDown')
                assert target.evaluate('e => e === document.activeElement')
            page.close()
    browser.close()
