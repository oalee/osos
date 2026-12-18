"""Offline Playwright check and captures. Run with HTML_ROOT and OUTPUT in osos-pw."""
from itertools import product
from pathlib import Path
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def check(page, lang, width, theme, how, out):
    page.set_viewport_size(dict(width=width, height=844))
    page.emulate_media(color_scheme=theme, reduced_motion="reduce")
    page.goto(f'https://preview.invalid/{lang}/' + ('how-it-works/' if how else ''))
    page.evaluate("theme => document.documentElement.dataset.theme = theme", theme)
    page.evaluate("document.fonts.ready")
    cycle = page.locator('.hc')
    assert cycle.get_by_role('listitem').count() == 6
    marks = cycle.locator('.hc-mark').evaluate_all(
        'els => els.map(el => {const {x,y}=el.getBoundingClientRect();return [Math.round(x),Math.round(y)]})')
    xs, ys = zip(*marks)
    if width == 390:
        assert len(set(xs)) == 1 and len(set(ys)) == 6 and list(ys) == sorted(ys)
    else:
        assert xs[:3] == xs[5:2:-1] and len(set(xs)) == 3
        assert list(xs[:3]) == sorted(xs[:3], reverse=lang == 'fa')
        assert len(set(ys)) == 2 and ys[0] < ys[-1]
    assert cycle.evaluate('el => el.scrollWidth <= el.clientWidth + 1')
    assert cycle.evaluate('el => el.getAnimations({subtree:true}).length === 0')
    # Follow the real tab order, including the Git explanation when the shell adds it.
    stops = cycle.locator('a,button')
    assert cycle.get_by_role('link').count() == 7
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
      const box = document.querySelector('.hc').parentElement
      const main = box.closest('main')
      main.replaceChildren(box)
      document.querySelectorAll('body > :not(main):not(link):not(script):not(style)').forEach(e => e.remove())
      box.querySelectorAll('h3,.hw-state').forEach(e => e.remove())
      box.style.cssText='padding-top:12px;margin:0;border:0'
      main.style.paddingBlock='12px 20px'
      scrollTo(0,0)
    }""")
    name = f'{"how-" if how else ""}{lang}-{width}-{theme}.png'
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
        for args in product(('en','fa'), (1280,390), ('light','dark'), (False,True)):
            check(page, *args, out)
        browser.close()


if __name__ == '__main__':
    here = Path(__file__).parent
    run(*[Path(p).resolve() for p in (sys.argv[1:] or [here / 'html', here / 'shots'])])
