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
        'papers.css', 'papers.js', 'paper.js', 'paper-versions.css', 'paper-history.js',
        'paper-history.css', 'paper-bar.css', 'paper-bar.js', 'look.css', 'topbar.css')}
    assets['/en/_app/paper-reading.css'] = (dist/'en/_app/paper-reading.css').read_text()
    sample = ('<figure><img alt="Two bars" width="60" src="data:image/svg+xml,'
              '%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%22600%22 height=%22300%22/%3E">'
              '<figcaption>Comparison</figcaption></figure>'
              '<div class="math"><span style="display:inline-block;width:1800px">x + y</span></div>'
              '<sup class="fnref"><a href="#note">1</a></sup>'
              '<ol class="footnotes"><li id="note">Sample note</li></ol>')
    pages[PAPER] = pages[PAPER].replace('<h2 id="s-abstract">', sample + '<h2 id="s-abstract">')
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


def check(browser, local, scratch, width, theme, zoom):
    page = browser.new_page(viewport={'width': round(width/zoom), 'height': 820//zoom},
                            device_scale_factor=zoom, color_scheme=theme, service_workers='block')
    page.route('**/*', local)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))

    def shot(name):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), name
        page.screenshot(path=scratch / f'{width}-{theme}-{zoom}-{name}.png')

    page.goto('https://fixture.invalid' + INDEX)
    shot('papers')
    page.locator(f'h2 a[href="{PAPER}"]').click()
    shot('reader')
    page.locator('.rp-about > summary').press('Enter')
    page.locator('.pv-cite summary').press('Enter')
    assert page.locator('.pv-cite button').first.is_visible()
    shot('citation')
    page.locator('.pv-cite summary').press('Space')
    page.locator('.rp-about > summary').press('Space')
    page.locator('.rp-preface > summary').press('Enter')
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
    assert not page.locator('.rp-contents').evaluate('el => el.open')
    page.wait_for_function("document.querySelector('.read-strip progress').value > 0")
    shot('progress')
    cite = page.locator('#reading a[href^="#ref-"]').first
    cite.hover()
    popup = page.locator('.citepop')
    popup.wait_for()
    assert popup.locator('p').inner_text() == page.locator(cite.get_attribute('href')).inner_text()
    cite.press('Enter')
    page.keyboard.press('Escape')
    assert cite.evaluate('el => document.activeElement === el')
    page.locator('.fnref a').click()
    assert 'Sample note' in popup.inner_text()
    page.keyboard.press('Escape')
    figure = page.locator('figure img[data-zoom]').first
    figure.press('Enter')
    assert page.locator('.lb img').get_attribute('alt') == 'Two bars'
    assert 'Comparison' in page.locator('.lb-cap').inner_text()
    shot('figure')
    page.keyboard.press('Escape')
    assert figure.evaluate('el => document.activeElement === el')
    assert page.locator('.math').evaluate('el => el.tabIndex === 0 && el.scrollWidth > el.clientWidth')
    page.emulate_media(media='print')
    assert not page.locator('.read-strip').is_visible()
    assert not row.is_visible()
    assert page.evaluate("performance.getEntriesByName('first-contentful-paint').length")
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
            for theme in ('light', 'dark'):
                for zoom in (1, 2):
                    check(browser, local, scratch, width, theme, zoom)
        browser.close()
