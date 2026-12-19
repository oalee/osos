"""Offline Playwright check and captures. Run with HTML_ROOT and OUTPUT in osos-pw."""
from itertools import product
from pathlib import Path
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def check(page, variant, width, theme, how, out):
    page.set_viewport_size(dict(width=width, height=844))
    page.emulate_media(color_scheme=theme, reduced_motion="reduce")
    url = 'https://preview.invalid/en/' + ('how-it-works/' if how else '')
    page.goto(url + ('?how=b' if variant == 'b' else ''))
    page.evaluate("theme => document.documentElement.dataset.theme = theme", theme)
    page.evaluate("document.fonts.ready")
    flow = page.locator('.hs')
    assert flow.get_attribute('data-how') == ('b' if variant == 'b' else None)
    assert flow.get_by_role('listitem').count() == 7
    marks = flow.locator('ol > li').evaluate_all(
        'els => els.map(el => {const {x,y}=el.getBoundingClientRect();return [Math.round(x),Math.round(y)]})')
    xs, ys = zip(*marks)
    if width < 780:
        assert len(set(xs)) == 1 and len(set(ys)) == 7 and list(ys) == sorted(ys)
    elif variant == 'a':
        assert ys[0] == ys[1] < ys[2] < ys[3] == ys[4] == ys[5] < ys[6]
        assert xs[0] < xs[1] and xs[2] == xs[3] == xs[6] < xs[4] < xs[5]
    else:
        assert ys[0] == ys[1] == ys[2] < ys[3] == ys[4] == ys[5] < ys[6]
        assert xs[0] < xs[1] < xs[2] and xs[:3] == xs[5:2:-1]
    assert flow.evaluate('el => el.scrollWidth <= el.clientWidth + 1')
    assert flow.evaluate('el => el.getAnimations({subtree:true}).length === 0')
    # The connectors intentionally project into the gap between boxes.
    assert flow.locator('.hs-caption,.hs-name').evaluate_all('els => els.every(e => e.scrollWidth <= e.clientWidth+1)')
    # Follow the real tab order, including the Git explanation when the shell adds it.
    stops = flow.locator('a,button')
    assert flow.get_by_role('link').count() == 13
    stops.first.focus()
    page.keyboard.press('Tab')
    page.keyboard.press('Shift+Tab')
    for el in stops.all():
        assert el.evaluate("e => e === document.activeElement && getComputedStyle(e).outlineStyle !== 'none'")
        if el.evaluate("e => e.tagName === 'BUTTON'"):
            page.keyboard.press('Enter')
            assert el.get_attribute('aria-expanded') == 'true'
            page.keyboard.press('Enter')
        page.keyboard.press('Tab')
    # Capture the generated section at viewport width, without fixed navigation.
    page.evaluate("""() => {
      document.activeElement.blur()
      const box = document.querySelector('.hs').parentElement
      const main = box.closest('main')
      main.replaceChildren(box)
      document.querySelectorAll('body > :not(main):not(link):not(script):not(style)').forEach(e => e.remove())
      box.querySelectorAll('h3,.hw-state').forEach(e => e.remove())
      box.style.cssText='padding-top:12px;margin:0;border:0'
      main.style.paddingBlock='12px 20px'
      scrollTo(0,0)
    }""")
    name = f'{"how" if how else "landing"}-{variant}-{width}-{theme}.png'
    page.screenshot(full_page=True, path=out / name)
    print(name)


def run(root, out):
    out.mkdir(exist_ok=True, parents=True)

    def serve(route):
        url = urlsplit(route.request.url)
        path = (root / url.path.lstrip('/')).resolve()
        if path.is_dir():
            path = (path / 'index.html').resolve()
        if url.hostname == 'preview.invalid' and path.is_relative_to(root) and path.is_file():
            route.fulfill(path=path)
        else:
            route.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(service_workers='block')
        page.route('**/*', serve)
        for args in product(('a','b'), (1366,375), ('light','dark'), (False,True)):
            check(page, *args, out)
        plain = browser.new_page(java_script_enabled=False, service_workers='block')
        plain.route('**/*', serve)
        for path in ('/en/', '/en/how-it-works/'):
            plain.goto('https://preview.invalid' + path + '?how=b')
            assert plain.locator('.hs').get_attribute('data-how') is None
            assert plain.locator('.hs ol li:visible').count() == 7
            assert plain.locator('.hs a:visible').count() == 13
        browser.close()


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    run(*[Path(p).resolve() for p in sys.argv[1:]])
