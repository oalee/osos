"""Offline screenshots. Run --build DIST in a checkout, then --walk DIST SHOTS in osos-pw."""
from contextlib import ExitStack
from pathlib import Path
import json
import os
import sys
from unittest.mock import patch
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
SLUG = 'open-science-civic-tech'
PAPER = f'/en/papers/{SLUG}/'


def build(dist):
    import papers
    import contribute_page
    import paper_workspace
    import paper_versions
    import paper_results
    import reader_questions
    import topbar_nav

    (dist/'en/_app').mkdir(exist_ok=True, parents=True)
    (dist/'api').mkdir(exist_ok=True)
    projects = set(papers.read(ROOT/'site/map/papers.yml')) | {SLUG}
    doors = dict(search=[], index={}, projects={slug:dict(doors=[]) for slug in projects})
    (dist/'api/doors.json').write_text(json.dumps(doors))
    for lang in ('en', 'fa'):
        for name in ('projects','questions','wlf-paper','osos-paper','faq', *('projects/'+s for s in projects)):
            papers.page(dist, f'/{lang}/{name}/', name, '<h1>Fixture</h1><div id="reader-questions"></div>')
    papers.build(dist)
    reader_questions.build(dist)
    paper_results.build(dist)
    # No PDF generation, service or privacy list is needed to exercise the navigation.
    stub = dist/'fixture.pdf'
    stub.write_bytes(b'fixture')
    with patch.object(paper_versions, 'make_pdf', return_value=stub), patch.dict(os.environ, SITE_URL='https://test.invalid'):
        paper_versions.build(dist, scan=False)
    paper_workspace.main(dist)
    contribute_page.build(dist)
    for lang in ('en', 'fa'):
        nav = topbar_nav.nav(lang)
        for file in (dist/lang).rglob('index.html'):
            src = file.read_text()
            if 'osos-topbar.js' in src:
                src = src.replace('<script src="/assets/osos-topbar.js"></script>', topbar_nav.SCRIPT)
                tags = ''
            else:
                tags = topbar_nav.TAG
            extra = nav + tags + '<link rel="stylesheet" href="/look.css">'
            file.write_text(src.replace('</head>', extra + '</head>'))
    for ext in ('js','css'):
        data = (ROOT/f'shell/topbar.{ext}').read_text()
        if ext == 'css':
            data = (ROOT/'shell/ds.css').read_text() + '\n' + data
        (dist/f'assets/osos-topbar.{ext}').write_text(papers.brand.expand(data))
    for name in ('paper.js','shell.css'):
        (dist/'en/_app'/name).write_bytes((ROOT/'shell'/name).read_bytes())


def walk(dist, shots):
    from playwright.sync_api import sync_playwright, expect
    import open_step4_browser as routes
    shots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw, ExitStack() as stack:
        stack.enter_context(patch.dict(routes.ASSETS, {'/en/_app/papers.js': dist/'en/_app/papers.js'}))
        browser = pw.chromium.launch()
        stack.callback(browser.close)
        f = routes.pilot.Pilot()
        stack.callback(f.doCleanups)
        f.setUp()
        cfg = json.loads((ROOT/'editor/config.json').read_text())
        f.store.cfg['features'].update(cfg['features'])
        f.store.cfg['proposals']['allow'] = ['First']
        f.store.review_papers = {'First': f.sp}
        f.store.paper_labels = {'First'}
        f.store.paragraph_comments = False
        f.article = (dist/PAPER.strip('/')/'index.html').read_text()
        errors = []
        sample = False

        def respond(path, req):
            url = urlsplit(path).path
            if url == '/edit/api/following':
                return 200, {'Content-Type':'application/json'}, '{"following":false}'
            if url == '/edit/api/error-fixes':
                rows = [dict(anchor='p-1-5', reported=1, version=2, answer=f'Correction {n}.',
                             credit='River', private='Hidden report') for n in range(12 if sample else 0)]
                return 200, {'Content-Type':'application/json'}, json.dumps(dict(version=2, fixes=rows))
            if url.startswith(('/account/', '/api/me', '/edit/')):
                # Use the same in-memory HTTP client for each page in this session.
                client = f.reader if signed else f.b
                prefix = '/edit' if url.startswith('/edit/') else ''
                return client.send(path.removeprefix(prefix), prefix=prefix)
            asset = dist/url.lstrip('/')
            if url.endswith('/'):
                asset = asset/'index.html'
            if asset.is_file():
                mime = routes.TYPES.get(asset.suffix, 'application/json' if asset.suffix == '.json' else 'text/html')
                return 200, {'Content-Type':mime}, asset.read_bytes()
            return 404, {'Content-Type':'text/plain'}, ''

        for width in (390, 1366):
            for signed in (False, True):
                page = routes.participant(stack, browser, width, 'light', respond, step='paper', json_api=True)
                page.on('pageerror', lambda e: errors.append(str(e)))
                for lang in ('en','fa'):
                    base = PAPER.replace('/en/', f'/{lang}/')
                    for key in ('read','issues','proposals','history','source','people','issues/new','account','contribute'):
                        target = base + ('' if key == 'read' else key+'/')
                        if key == 'account':
                            target = ('/account/' if signed else '/account/login/') + '?lang=' + lang
                        if key == 'contribute':
                            target = f'/{lang}/contribute/'
                        page.goto(routes.ORIGIN + target, wait_until='networkidle')
                        page.evaluate("document.fonts.ready")
                        if key == 'read' and signed:
                            page.wait_for_selector('#paper-bar [href^="/edit/#fork="]')
                        if key == 'contribute' and lang == 'en':
                            expect(page.locator('.contribute ol:has(a[href="/en/papers/"]) > li')).to_have_count(4)
                        routes.check(page, width)
                        assert not errors, errors
                        if key not in ('account','contribute'):
                            tabs = page.locator('.pw-tabs[data-repo]')
                            expect(tabs.locator('a')).to_have_count(6)
                            expect(tabs.locator('[aria-current]')).to_be_in_viewport()
                            if width == 390:
                                assert tabs.evaluate('e => e.scrollWidth > e.clientWidth')
                            if key == 'read':
                                expect(page.locator('#paper-bar .pb-propose')).to_have_count(1)
                                expect(page.locator('.read-strip .pb-propose')).to_have_count(0)
                                if lang == 'en':
                                    href = page.locator('#report-p-1-5 [data-copy]').get_attribute('href')
                                    assert ('anchor=p-1-5' if signed else '%23p-1-5') in href, href
                            if key == 'issues':
                                expect(page.locator('.pb-issue')).to_have_count(1)
                        if key == 'account':
                            links = page.locator('header a').evaluate_all('as => as.map(a => a.getAttribute("href"))')
                            places = ('learn', 'problems', 'projects', 'people', 'about', 'contribute')
                            assert links[1:7] == [f'/{lang}/{place}/' for place in places], links
                        name = f'{lang}-{width}-{"member" if signed else "visitor"}-{key.replace("/", "-")}'
                        page.screenshot(path=shots/(name+'.png'))
                    print(lang, width, signed, flush=True)
                if not signed:
                    sample = True
                    page.goto(routes.ORIGIN + PAPER + 'issues/')
                    expect(page.locator('.repo-entry')).to_have_count(10)
                    assert 'Hidden report' not in page.content()
                    routes.check(page, width)
                    page.screenshot(path=shots/f'en-{width}-visitor-issues-example.png')
                    page.get_by_role('button',name='Next',exact=True).click()
                    expect(page.locator('.repo-entry')).to_have_count(2)
                    page.locator('.repo-filters input').fill('Correction 4.')
                    expect(page.locator('.repo-entry')).to_have_count(1)
                    sample = False
                page.context.close()


if __name__ == '__main__':
    os.environ['OSOS_PRIVACY_LISTS'] = os.devnull
    if sys.argv[1] == '--build':
        build(Path(sys.argv[2]))
    else:
        walk(Path(sys.argv[2]), Path(sys.argv[3]))
