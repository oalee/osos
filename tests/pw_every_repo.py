"""Offline repository walk. Run in Chromium with a static build and an evidence directory."""
from pathlib import Path
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def walk(dist, shots):
    def respond(route):
        url = urlsplit(route.request.url)
        path = (dist/url.path.lstrip('/')).resolve()
        if path.is_dir():
            path = path/'index.html'
        if url.hostname == 'preview.invalid' and path.is_relative_to(dist) and path.is_file():
            return route.fulfill(path=path)
        return route.abort()

    shots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (390, 1366):
            for lang in ('en', 'fa'):
                for theme in ('light', 'dark'):
                    page = browser.new_page(viewport=dict(width=width, height=844 if width == 390 else 900),
                                            color_scheme=theme, service_workers='block')
                    page.route('**/*', respond)
                    page.add_init_script(f"localStorage.setItem('osos.theme','{theme}')")
                    page.goto(f'https://preview.invalid/{lang}/osos-paper/')
                    tabs = page.locator('.pw-tabs[data-repo=osos]')
                    keys = ['read', 'issues', 'proposals', 'history', 'source', 'people']
                    for i, key in enumerate(keys):
                        assert tabs.locator('a').evaluate_all('(links) => links.map(a=>a.dataset.tab)') == keys
                        assert tabs.locator('[aria-current]').get_attribute('data-tab') == key
                        page.evaluate('document.fonts.ready')
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), page.url
                        assert page.evaluate("document.documentElement.dataset.theme === 'dark'") == (theme == 'dark')
                        if key == 'source':
                            assert page.locator('a[href="/git/osos/osos/src/branch/main/site/projects/osos/osos-paper.md"]').count()
                        if key == 'history':
                            assert page.locator('.repo-entry a[href*="/changes/"]').count()
                        if width == 390 or key == 'read':
                            page.screenshot(path=shots/f'osos-paper-{width}-{lang}-{theme}-{key}.png')
                        tabs.locator(f'[data-tab={keys[(i+1) % len(keys)]}]').click()
                        page.wait_for_load_state()
                    assert urlsplit(page.url).path == f'/{lang}/osos-paper/'
                    page.goto(f'https://preview.invalid/{lang}/projects/osos/')
                    nav = page.locator('.pw-tabs')
                    assert nav.locator('[data-tab=source]').get_attribute('href') == '/git/osos/osos'
                    assert nav.locator('[data-tab=history]').get_attribute('href') == '/git/osos/osos/commits/branch/main'
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), page.url
                    if width == 390:
                        page.screenshot(path=shots/f'project-{width}-{lang}-{theme}.png')
                    page.close()
                    print(width, lang, theme, 'OK')
        browser.close()


if __name__ == '__main__':
    walk(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
