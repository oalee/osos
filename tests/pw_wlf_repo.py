"""Rehearse the build on copies of public reader HTML, then walk it with offline Chromium."""
import json
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
PAGES = ("", "issues", "proposals", "history", "source", "people", "issues/new")


def build(dist, public):
    import papers, paper_workspace, topbar_nav
    dist.mkdir(exist_ok=True)
    (dist / 'en/_app').mkdir(exist_ok=True, parents=True)
    (dist / 'api').mkdir(exist_ok=True)
    (dist / 'assets').mkdir(exist_ok=True)
    projects = set(papers.read(ROOT/'site/map/papers.yml')) | {'open-science-civic-tech'}
    doors = dict(search=[], index={}, projects={slug:dict(doors=[]) for slug in projects})
    (dist/'api/doors.json').write_text(json.dumps(doors))
    for lang in ('en', 'fa'):
        for name in ('projects','questions','osos-paper', *('projects/'+s for s in projects)):
            papers.page(dist, f'/{lang}/{name}/', name, '<h1>Fixture</h1>')
        for src in (public/lang).glob('wlf-paper*/index.html'):
            out = dist/src.relative_to(public)
            out.parent.mkdir(parents=True, exist_ok=True)
            data = src.read_text()
            data = re.sub(r'<script[^>]+(?:/_reader/|osos-version-bar|osos-doors)[^>]*></script>', '', data)
            for css in re.findall('href="(/_reader/[^"]+css)"', data):
                (dist/'_reader').mkdir(exist_ok=True)
                shutil.copyfile(public/css[1:], dist/css[1:])
            out.write_text(data)
        for name in ('wlf-explainer','case/wlf-propaganda','wlf-method','wlf-data','learn/propaganda-study-wlf','topic/propaganda'):
            if (public/lang/name/'index.html').is_file():
                papers.page(dist, f'/{lang}/{name}/', name, '')
    from unittest.mock import patch
    import paper_history
    with patch.object(paper_history, "build", return_value=""):
        papers.build(dist)
    paper_workspace.main(dist)
    for lang in ('en','fa'):
        nav = topbar_nav.nav(lang)
        for page in (dist/lang).rglob('index.html'):
            html = page.read_text()
            if 'osos-topbar.js' not in html:
                html = html.replace('</head>', nav + topbar_nav.TAG + '</head>')
            page.write_text(html.replace('</head>', '<link rel="stylesheet" href="/look.css"></head>'))
    for ext in ('js','css'):
        data = (ROOT/f'shell/topbar.{ext}').read_text()
        if ext == 'css':
            data = (ROOT/'shell/ds.css').read_text() + '\n' + data
        (dist/f'assets/osos-topbar.{ext}').write_text(papers.brand.expand(data))
    for name in ('paper.js','paper-versions.css','shell.css'):
        shutil.copyfile(ROOT/'shell'/name, dist/'en/_app'/name)
    shutil.copyfile(ROOT/'shell/look.css', dist/'look.css')


def walk(dist, shots):
    from playwright.sync_api import sync_playwright
    shots.mkdir(exist_ok=True, parents=True)

    def serve(route):
        path = urlsplit(route.request.url).path
        if path == '/api/me':
            return route.fulfill(json=dict(signed_in=False, may_copy=True))
        if path == '/edit/api/error-fixes':
            return route.fulfill(json=dict(version=41, fixes=[]))
        target = dist / path.lstrip('/')
        if path.endswith('/'):
            target /= 'index.html'
        if target.is_file() and dist in target.resolve().parents:
            return route.fulfill(path=target)
        return route.fulfill(status=404, body='')

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors = []
        for width in (390, 1366):
            for theme in ('light', 'dark'):
                page = browser.new_page(viewport=dict(width=width, height=844 if width == 390 else 900))
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.add_init_script(f"localStorage.setItem('osos.theme','{theme}')")
                page.route('**/*', serve)
                for lang in ('en','fa'):
                    for key in PAGES:
                        url = f'https://test.invalid/{lang}/wlf-paper/' + (key+'/' if key else '')
                        page.goto(url)
                        page.evaluate('document.fonts.ready')
                        page.wait_for_timeout(100)
                        nav = page.locator('.pw-tabs[data-repo]')
                        assert nav.locator('a').count() == 6, url
                        active = nav.locator('[aria-current]')
                        assert active.get_attribute('data-tab') == (key.split('/')[0] or 'read')
                        assert page.evaluate('document.documentElement.scrollWidth') <= width, url
                        assert page.locator('.pb-issue').count() == (key != 'issues/new'), url
                        if not key:
                            assert page.locator('#reading [data-copy]').count()
                        if key == 'source':
                            assert page.locator('[download]').count() == 10
                        if key == 'history':
                            assert page.locator('.repo-entry').count() == 10
                        if key == 'people':
                            assert 'OSOS maintainer' in page.locator('main').inner_text()
                        assert not errors, errors[:1]
                        name = (key or 'read').replace('/', '-')
                        page.screenshot(path=shots/f'{width}-{lang}-{theme}-{name}.png')
                page.close()
        browser.close()


if __name__ == "__main__":
    (build if sys.argv[1] == '--build' else walk)(Path(sys.argv[2]), Path(sys.argv[3]))
