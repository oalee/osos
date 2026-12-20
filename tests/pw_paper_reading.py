"""Optional Chromium pass. Run python3 -B tests/pw_paper_reading.py SCRATCH with Playwright available."""
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

from test_paper_reading import build, INDEX, PAPER, ROOT, SLUG, papers
from playwright.sync_api import sync_playwright


def fixtures():
    dist = build()
    pages = {path: papers.path(dist, path).read_text() for path in (INDEX, PAPER)}
    assets = {f'/en/_app/{name}': (ROOT/'shell'/name).read_text() for name in (
        'papers.css', 'papers.js', 'paper-versions.css', 'paper-history.js',
        'paper-history.css', 'paper-bar.css', 'paper-bar.js', 'look.css', 'topbar.css')}
    assets['/en/_app/paper-bar.js'] = assets['/en/_app/paper-bar.js'].replace(
        '/*WRITER_WORDS*/null', (ROOT/'editor/writer.yml').read_text())
    for path in pages:
        extra = '<link rel="stylesheet" href="/en/_app/topbar.css"><link rel="stylesheet" href="/en/_app/look.css">'
        if path == PAPER:
            extra += ('<link rel="stylesheet" href="/en/_app/paper-history.css">'
                      '<link rel="stylesheet" href="/en/_app/paper-bar.css">'
                      f'<script defer src="/en/_app/paper-history.js" data-history="{PAPER}history.json"></script>'
                      '<script defer src="/en/_app/paper-bar.js"></script>')
        pages[path] = pages[path].replace('</head>', extra + '</head>')

    def local(route):
        url = urlsplit(route.request.url)
        path = url.path
        if url.hostname != 'fixture.invalid':
            return route.abort()
        if path in pages:
            return route.fulfill(content_type='text/html; charset=utf-8', body=pages[path])
        if path in assets:
            mime = 'text/css' if path.endswith('.css') else 'application/javascript'
            return route.fulfill(content_type=mime, body=assets[path])
        if path == PAPER + 'history.json':
            return route.fulfill(json={'paragraphs': {'p-intro-1': [[0, 0]]}, 'events': [
                dict(day='2026-03-02', people=[], proposals=[], ai=True, summary='Example',
                     edits=[['added', [['ins', 'Earlier text']]]])]})
        if path == f'/api/papers/{SLUG}/activity.json':
            return route.fulfill(json=dict(slug=SLUG, schema_version=1, counts={}, propose_url='/edit/#Sample'))
        return route.fulfill(status=404, body='')

    return local


def check(browser, local, scratch, width):
    page = browser.new_page(viewport={'width': width, 'height': 820}, service_workers='block')
    page.route('**/*', local)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))

    def shot(name):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), name
        page.screenshot(path=scratch / f'{width}-{name}.png')

    page.goto('https://fixture.invalid' + INDEX)
    shot('papers')
    page.locator(f'h2 a[href="{PAPER}"]').click()
    shot('reader')
    page.locator('.pv-cite summary').press('Enter')
    assert page.locator('.pv-cite button').first.is_visible()
    shot('citation')
    page.locator('.pv-cite summary').press('Space')
    row = page.locator('#p-intro-1 + .rp-note')
    row.locator('summary').press('Enter')
    assert row.locator('.rp-choices a').count() == 5
    shot('options')
    button = row.locator('.ph-open')
    button.press('Enter')
    page.wait_for_selector('.ph-diff ins')
    shot('history')
    page.keyboard.press('Escape')
    assert button.evaluate('el => document.activeElement === el')
    page.locator('.rp-contents summary').click()
    page.locator('.rp-contents a[href="#s-3"]').click()
    assert page.url.endswith('#s-3')
    assert not errors, errors
    page.close()


if __name__ == '__main__':
    scratch = Path(sys.argv[1]).resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    os.environ['TMPDIR'] = str(scratch)
    local = fixtures()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (375, 1366):
            check(browser, local, scratch, width)
        browser.close()
