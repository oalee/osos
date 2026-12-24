"""Offline Playwright check. Set TMPDIR to a writable scratch directory."""
import json
import sys
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
import test_first_contributions as fixture
import logic_map
import topbar_nav

dist = fixture.build()
catalog = json.loads((dist / 'api/papers.json').read_text())
(dist / 'api/items.json').write_text('[]')
for slug in catalog['papers']:
    if slug != 'wlf-propaganda':
        (dist / 'api/papers' / slug / 'results.json').write_text('{}')
os.environ['OSOS_LOGIC_MAP'] = '1'
logic_map.build(dist)
html = fixture.first.papers.path(dist, fixture.PAPER).read_text()
html = html.replace('</head>', topbar_nav.nav('en') + '''
<link rel="stylesheet" href="/look.css"><link rel="stylesheet" href="/topbar.css">
<link rel="stylesheet" href="/paper-bar.css"><script defer src="/topbar.js"></script>
<script defer src="/paper-bar.js"></script></head>''')


def serve(route):
    path = urlsplit(route.request.url).path
    name = Path(path).name
    if path == fixture.PAPER:
        route.fulfill(content_type='text/html', body=html)
    elif name.endswith(('.css', '.js')):
        asset = fixture.ROOT / 'shell' / name
        body = (asset if asset.exists() else dist / path.lstrip('/')).read_text()
        if name == 'topbar.css':
            body = (fixture.ROOT / 'shell/ds.css').read_text() + body
        route.fulfill(content_type='text/css' if name.endswith('.css') else 'text/javascript', body=body)
    elif path.endswith('activity.json'):
        route.fulfill(json={'propose_url': '/edit/', 'counts': {}})
    elif path == '/api/me':
        route.fulfill(json={'may_copy': True})
    else:
        route.fulfill(status=404, body='')


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('CHROME'))
    for width, height in [(375, 812), (1366, 768)]:
        for theme in ['light', 'dark']:
            page = browser.new_page(viewport=dict(width=width, height=height), color_scheme=theme)
            page.route('**/*', serve)
            page.goto('https://paper.invalid' + fixture.PAPER, wait_until='networkidle')
            positions = page.evaluate("""() => ['#s-abstract','#s-1','#ob-dock'].map(
                s=>Math.round(document.querySelector(s).getBoundingClientRect()[s==='#ob-dock'?'height':'top']))""")
            print(width, theme, positions, flush=True)
            if '--baseline' not in sys.argv:
                abstract, section, dock = positions
                assert page.locator('html').get_attribute('data-theme') == theme
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                assert 0 < abstract < section
                assert page.locator('#s-abstract').bounding_box()['height'] + abstract < height - dock
                for selector in ('#ob-vers', '#ob-theme'):
                    icon = page.locator(selector)
                    assert icon.get_attribute('title') and icon.get_attribute('aria-label')
                if width == 375:
                    assert 44 <= dock <= 62
                    action = page.locator('#ob-dock > .ob-contribute')
                    assert action.is_visible() and action.get_attribute('href') == '/en/contribute/'
                    action.focus()
                    assert action.evaluate('a => a === document.activeElement')
                page.locator('#paper-bar .pb-propose').focus()
                page.keyboard.press('Tab')
                assert page.locator('#paper-bar .rp-contribute:focus').count()
                page.keyboard.press('Tab')
                assert page.locator('.rp-about > summary:focus').count()
                page.keyboard.press('Enter')
                assert page.locator('#logic-map').is_visible()
                assert page.locator('.pv-cite > summary').is_visible()
                page.keyboard.press('Space')
                assert page.locator('#logic-map').is_hidden()
            page.close()
    browser.close()
