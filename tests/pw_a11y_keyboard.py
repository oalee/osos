"""Run in osos-pw with BASE pointing at a complete scratch static build."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = os.environ.get('BASE', 'http://127.0.0.1:8094').rstrip('/')
PAPER = '/en/papers/open-science-civic-tech/'

# Wait for focus scrolling and ResizeObserver before measuring the actual overlap.
FOCUS = """async () => {
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    const e = document.activeElement, r = e.getBoundingClientRect(), style = getComputedStyle(e);
    const bar = document.querySelector('#osos-bar'), dock = document.querySelector('#ob-dock');
    const top = bar.offsetHeight, bottom = getComputedStyle(dock).position === 'fixed' ? dock.offsetHeight : 0;
    const root = getComputedStyle(document.documentElement);
    if (parseFloat(root.scrollPaddingTop) !== top || parseFloat(root.scrollPaddingBottom) !== bottom)
        return 'stale scroll padding';
    if (innerHeight <= 500 && bottom) return 'fixed short dock';
    if (style.outlineWidth !== '3px' || style.outlineStyle !== 'solid') return 'outline ' + style.outline;
    if (bar.contains(e) || dock.contains(e) || e.id === 'ob-skip')
        return r.top < -1 || r.bottom > innerHeight + 1 ? 'navigation clipped' : '';
    if (r.top < top - 1 || r.top >= innerHeight - bottom ||
        (r.height <= innerHeight - bottom - top && r.bottom > innerHeight - bottom + 1))
        return 'obscured ' + [r.top, r.bottom, top, bottom];
    return '';
}"""

# Sample actual text on solid and translucent surfaces, including inherited colours.
CONTRAST = """() => {
    const rgb = color => color.match(/[0-9.]+/g).map(Number);
    const mix = (fg, bg, alpha = fg[3] ?? 1) =>
        bg.slice(0,3).map((v,i) => fg[i]*alpha + v*(1-alpha));
    const lum = c => c.slice(0,3).reduce((sum,x,i) => {
        x /= 255;
        return sum + [0.2126,0.7152,0.0722][i]*(x<=0.04045 ? x/12.92 : ((x+0.055)/1.055)**2.4);
    },0);
    const bad = [];
    for (const e of document.querySelectorAll('body *')) {
        if (e.disabled || !e.getClientRects().length || !Array.from(e.childNodes).some(n=>n.nodeType===3 && n.data.trim())) continue;
        const s = getComputedStyle(e);
        if (s.visibility !== 'visible') continue;
        let fg = rgb(s.color), bg = [0,0,0,0], opacity = 1;
        const stack = [];
        for (let p=e; p; p=p.parentElement) {
            const style = getComputedStyle(p);
            opacity *= Number(style.opacity);
            stack.push(rgb(style.backgroundColor));
        }
        if (!opacity) continue;
        bg = stack.reverse().reduce((base,layer)=>mix(layer,base), [255,255,255]);
        const l = [lum(bg),lum(mix(fg,bg,opacity*(fg[3] ?? 1)))];
        const ratio = (Math.max(...l)+.05)/(Math.min(...l)+.05);
        if (ratio < 4.5) bad.push([e.tagName,e.className,s.color,bg,ratio]);
    }
    return bad.slice(0,10);
}"""


def visible(page):
    error = page.evaluate(FOCUS)
    assert not error, (page.url, page.locator(':focus').first.evaluate('e=>e.outerHTML.slice(0,120)'), error)


def tab_to(page, selector):
    for _ in range(60):
        page.keyboard.press('Tab')
        visible(page)
        if page.locator(selector + ':focus').count():
            return
    raise AssertionError(selector)


def visit(page, route, theme, forced):
    response = page.goto(BASE + route, wait_until='networkidle')
    assert response.ok, route
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), route
    assert page.evaluate('document.documentElement.dataset.theme') == theme
    assert page.evaluate("localStorage.getItem('osos.theme')") is None
    if not forced:
        assert not (bad := page.evaluate(CONTRAST)), (route, theme, bad)
        if route == PAPER:
            expected = 'rgb(20, 23, 26)' if theme == 'dark' else 'rgb(251, 250, 247)'
            assert page.evaluate('getComputedStyle(document.body).backgroundColor') == expected
    page.keyboard.press('Tab')
    assert page.locator('#ob-skip:focus').count(), route
    visible(page)
    page.keyboard.press('Enter')
    page.wait_for_selector('main:focus, [role=main]:focus')
    visible(page)


def phone_fixtures(browser, width, height):
    """Measure production styles without requesting an account or editor session."""
    root = Path(__file__).resolve().parents[1]
    page = browser.new_page(viewport=dict(width=width, height=height), has_touch=True)
    page.route('**/*', lambda route: route.abort())
    long_word = 'LongName' * 16
    cells = '<td style="white-space:nowrap">Comparison</td>' * 9
    for sheet, content in (
        ('editor/account.css', f'<main class="entry"><form><fieldset><legend>{long_word}</legend>'
         '<label>Name<input type="text"></label><button>Continue</button></fieldset></form></main>'),
        ('editor/static/app.css', f'<div id="app"><nav id="osos-bar"><a href="#">OSOS</a></nav>'
         '<header id="top"><div id="title"><span id="title-name">Manuscript</span></div>'
         '<button class="btn" id="btn-more">More</button></header>'
         '<div id="toolbar"><button class="tb">B</button></div>'
         f'<div class="rich-doc">{long_word}<table><tr>{cells}</tr></table></div></div>'),
        ('shell/topbar.css', f'<main><article>{long_word}<table><tr>{cells}</tr></table>'
         '<details><summary>Sources</summary></details></article></main>'),
    ):
        page.set_content(f'<!doctype html><html lang="en" dir="ltr"><style>{(root / sheet).read_text()}</style>'
                         f'<body>{content}</body></html>')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (sheet, width)
        for control in page.locator('a,button,input,summary').all():
            box = control.bounding_box()
            assert box and min(box['width'], box['height']) >= 44, (sheet, width, box)
        for table in page.locator('table').all():
            assert table.evaluate("""e => e.scrollWidth > e.clientWidth &&
                getComputedStyle(e).overflowX === 'auto'"""), (sheet, width)
    page.close()


def journey(browser, height, theme, forced=False, width=683):
    page = browser.new_page(viewport={'width': width, 'height': height}, device_scale_factor=2,
                            color_scheme=theme, forced_colors='active' if forced else 'none')
    page.set_default_timeout(5000)
    page.route('**/edit/**', lambda route: route.abort())
    for path in ('/en/', '/fa/', '/en/how-it-works/', '/fa/papers/', '/en/papers/'):
        if width < 683 and path.startswith('/fa/'):
            continue
        visit(page, path, theme, forced)
    tab_to(page, '.rp-row h2 a')
    visit(page, PAPER, theme, forced)
    tab_to(page, '.rp-about > summary')
    page.keyboard.press('Enter')
    tab_to(page, '.rp-activity > summary')
    page.keyboard.press('Enter')
    tab_to(page, '.rp-work button[data-tab="discussion"]')
    for key in ('Enter', 'Space'):
        page.keyboard.press(key)
        page.wait_for_selector('#paper-discussion:focus')
        visible(page)
        page.locator('[data-tab="discussion"]').focus()
        page.keyboard.press(key)
        assert page.locator('#paper-discussion').is_hidden()
    for tab in ('read', 'versions'):
        link = page.locator(f'.rp-work a[data-tab="{tab}"]')
        href = link.get_attribute('href')
        assert href.startswith('#'), href
        target = href[1:]
        link.focus()
        page.keyboard.press('Enter')
        page.wait_for_selector('#' + target + ':focus')
        visible(page)
    if page.locator('#ob-more').is_visible():
        page.locator('#ob-more').press('Enter')
    page.locator('#ob-theme').press('Enter')
    page.reload()
    assert page.evaluate('document.documentElement.dataset.theme') != theme
    page.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        journey(browser, 384, 'dark')
        journey(browser, 740, 'light')
        journey(browser, 384, 'light', forced=True)
        for width, height in ((320, 568), (375, 812), (414, 896)):
            phone_fixtures(browser, width, height)
            journey(browser, height, 'light', width=width)
        browser.close()
    print('Keyboard journeys passed')
