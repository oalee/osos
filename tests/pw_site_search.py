"""Offline Playwright check. Intercept every request, including the index."""
from pathlib import Path
from playwright.sync_api import sync_playwright

shell = Path(__file__).resolve().parents[1] / 'shell'
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for lang in ('en', 'fa'):
        for width in (375, 1366):
            page = browser.new_page(viewport=dict(width=width, height=720))
            direction = 'rtl' if lang == 'fa' else 'ltr'
            url = f'https://fixture.invalid/{lang}/'
            title = 'آلبرت اینشتین' if lang == 'fa' else 'Einstein'
            def fixture(route):
                if route.request.url == url:
                    route.fulfill(content_type='text/html', body=f'<html lang="{lang}" dir="{direction}"><body></body></html>')
                elif route.request.url == url + 'search.json':
                    route.fulfill(json=[dict(title=title, text='test', aliases='انیشتین', url='#hit', label='Draft')])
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
            q.fill('انیشتین' if lang == 'fa' else 'einstein')
            hit = page.locator('#ob-results a.ob-first')
            assert title in hit.inner_text()
            for item in (q, hit):
                box = item.bounding_box()
                assert box['x'] >= 0 and box['x'] + box['width'] <= width
            q.press('ArrowDown')
            assert hit.evaluate('e => e === document.activeElement')
            hit.press('Escape')
            assert hit.count() == 0
            if width == 375:
                assert q.is_hidden()
                page.locator('#ob-searchbtn').press('Enter')
            q.press('Enter')
            page.wait_for_url(url + '#hit')
            page.close()
    browser.close()
