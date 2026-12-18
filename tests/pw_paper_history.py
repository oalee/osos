"""Run python3 -B tests/pw_paper_history.py DIST against a scratch build, without a server."""
from pathlib import Path
import sys
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


def check(browser, dist, lang, path):
    page = browser.new_page(viewport={'width': 375, 'height': 740}, service_workers='block')
    requests = []

    def fixture(route):
        url = urlparse(route.request.url)
        file = (dist/url.path.lstrip('/')).resolve()
        if url.hostname != 'fixture.invalid' or not file.is_relative_to(dist):
            return route.abort()
        if file.is_dir():
            file = file/'index.html'
        if file.name == 'history.json':
            requests.append(file)
        if file.is_file():
            return route.fulfill(path=file)
        return route.abort()

    page.route('**/*', fixture)
    page.goto(f'https://fixture.invalid/{lang}/{path}/')
    if lang == 'fa' and path.startswith('papers'):
        page.locator('details:has(.ph-reading) summary').click()
    button = page.locator('.ph-open').first
    box = button.bounding_box()
    assert box['height'] >= 44 and box['width'] >= 44 and not requests
    for key in ('Enter', 'Space'):
        button.press(key)
        page.wait_for_selector('dialog.ph-diff ins')
        assert page.locator('dialog').filter(has=page.locator('ins')).first.evaluate(
            'e => e.scrollWidth <= e.clientWidth + 1')
        page.keyboard.press('Escape')
        assert button.evaluate('e => document.activeElement === e')
    assert len(requests) == 1
    page.locator(f'a[href="/{lang}/{path}/changes/"]').first.click()
    page.locator('.ph-list a').first.click()
    page.wait_for_selector('.ph-diff ins, .ph-diff del')
    page.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for language in ('en', 'fa'):
            for paper in ('papers/open-science-civic-tech', 'osos-paper'):
                check(browser, Path(sys.argv[1]).resolve(), language, paper)
        browser.close()
