"""Check all seven doors, active routes, target sizes and label fit in both languages.
Run: sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -v $PWD/tests:/t -v $PWD/dev/shots/2026-12-16/platforms:/out osos-pw python3 /t/pw_bar.py"
"""
import os, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://127.0.0.1:8094")
OUT = os.environ.get("OUT", "/out")
IDS = ["learn", "research", "papers", "ideas", "problems", "people", "about"]
N = len(IDS)
SAMPLES = {"people": "/en/people/", "learn": "/en/what-is-science/", "ideas": "/en/ideas/", "problems": "/en/problems/", "research": "/en/projects/", "about": "/en/about/"}
FA_SAMPLES = {"ideas": "/fa/ideas/", "learn": "/fa/what-is-science/", "research": "/fa/projects/", "about": "/fa/about/"}
# Check both indexes and detail routes.
EXTRA = {"en": ["/en/contribute/", "/en/contribute/rules/", "/en/contribute/tasks/", "/en/papers/", "/en/papers/open-science-civic-tech/", "/en/questions/", "/en/questions/research/open-science/"],
         "fa": ["/fa/contribute/", "/fa/contribute/rules/", "/fa/contribute/tasks/", "/fa/papers/", "/fa/papers/open-science-civic-tech/", "/fa/questions/"]}
NOT_ON_PREVIEW = {"/git/", "/edit/"}
bad = []


def fault(m):
    bad.append(m); print("FAIL", m)


with sync_playwright() as p:
    b = p.chromium.launch()
    for lang in ("en", "fa"):
        for w, h in ((320, 568), (375, 700), (414, 896), (1024, 600), (1366, 600)):
            if lang != "en" and w in (320, 414):
                continue
            phone = w < 761
            c = b.new_context(viewport={"width": w, "height": h}); pg = c.new_page()
            for k, u in list((SAMPLES if lang == "en" else FA_SAMPLES).items()) + [("about" if "/contribute/" in x else "papers" if "/papers/" in x else "research", x) for x in EXTRA[lang]]:
                tag = "%s %s@%d" % (lang, u, w)
                r = pg.goto(BASE + u, wait_until="networkidle")
                if r is None: pg.reload(wait_until="networkidle")    # only the #route changed
                elif r.status != 200: fault(tag + " status %d" % r.status); continue
                pg.wait_for_selector("#osos-bar")
                pg.wait_for_timeout(300)
                if pg.evaluate("document.documentElement.scrollWidth") > w: fault(tag + " page scrolls sideways")
                bh = pg.evaluate("document.getElementById('osos-bar').offsetHeight")
                if bh > (53 if phone else 70): fault(tag + " bar is %d px high (more than one row)" % bh)
                if w == 320:
                    pg.locator('#ob-more').click()
                    for name in ('#ob-vers', '#ob-theme'):
                        box = pg.locator(name).bounding_box()
                        assert box and min(box['width'], box['height']) >= 44, (tag, name)
                        assert box['x'] >= 0 and box['x'] + box['width'] <= w
                    pg.keyboard.press('Escape')
                    assert pg.locator('#ob-more:focus').count()
                    assert pg.locator('#ob-extra').is_hidden()
                sel = ".ob-dockdoor" if phone else ".ob-door"
                pinned = phone and pg.evaluate("!!window.OSOS_NAV.pinContribute")
                links = pg.locator(sel)
                if links.count() != N: fault(tag + " %d places, not %d" % (links.count(), N)); continue
                if [links.nth(i).get_attribute("data-door") for i in range(N)] != IDS: fault(tag + " order of platforms differs")
                if "/contribute/" in u:
                    assert not pg.locator('.ob-door[aria-current]').count()
                    assert pg.locator('#osos-bar > .ob-contribute').get_attribute('aria-current') == 'page'
                    if pinned:
                        assert not pg.locator('.ob-dockdoor[aria-current]').count()
                        assert pg.locator('.ob-dock > .ob-contribute').get_attribute('aria-current') == 'page'
                    elif phone:
                        assert pg.locator('.ob-dockdoor[data-door="about"]').get_attribute('aria-current') == 'location'
                        assert pg.locator('.ob-about .ob-contribute').get_attribute('aria-current') == 'page'
                else:
                    cur = pg.locator(sel + '[aria-current="page"]')
                    if cur.count() != 1 or cur.get_attribute("data-door") != k: fault(tag + " current is not %s" % k)
                for i in range(N):
                    box = links.nth(i).bounding_box()
                    if not box or box["height"] < 43.5 or box["width"] < 43.5: fault(tag + " target %d too small %r" % (i, box))
                    if phone and links.nth(i).evaluate("a=>a.querySelector('.ob-dw').getBoundingClientRect().width > a.clientWidth + .5"):
                        fault(tag + " label exceeds target %d" % i)
                row = pg.locator(".ob-dockrow" if phone else ".ob-doors")
                sw, cw = row.evaluate("e=>[e.scrollWidth,e.clientWidth]")
                if sw > cw + 2 and not pinned: fault(tag + " the row of places scrolls (%d > %d)" % (sw, cw))
                if phone and u == '/en/papers/open-science-civic-tech/':
                    if pinned:
                        action = pg.locator('.ob-dock > .ob-contribute')
                        box = action.bounding_box()
                        assert box['x'] >= 0 and box['x'] + box['width'] <= w and box['height'] >= 44
                    else:
                        pg.locator('.ob-dockdoor[data-door="about"]').click()
                        action = pg.locator('.ob-about[open] .ob-contribute')
                    action.click()
                    pg.wait_for_url(BASE + '/en/contribute/')
                    assert pg.locator('#participation').is_visible()
                    pg.locator('[data-tile="bring"]').click()
                    assert pg.locator('dialog[open] [data-action="idea"] a[data-example]').is_visible()
                    pg.keyboard.press('Escape')
                    pg.go_back(wait_until='networkidle')
                if pg.locator(".ob-dockadd:visible, .ob-add:visible").count(): fault(tag + " Add shows, but sending is not open")
                if u == f'/{lang}/contribute/':
                    target = f'/{lang}/contribute/'
                    assert pg.locator('#osos-bar > .ob-contribute').is_visible() == (not phone)
                    assert pg.locator('#osos-bar > .ob-contribute').get_attribute('href') == target
                    for tile in pg.locator('[data-tile]').all():
                        tile.press('Enter')
                        assert pg.locator('dialog[open] button:focus').count() == 1
                        pg.keyboard.press('Tab')
                        assert pg.locator('dialog[open] a:focus').count() == 1
                        pg.keyboard.press('Escape')
                        assert tile.evaluate('e => e === document.activeElement')
                    pg.locator('#growth > summary').press('Enter')
                    assert pg.locator('.steps details[open]').count() == (2 if phone else 8)
                    if phone and not pinned:
                        pg.locator('.ob-dockdoor[data-door="about"]').click()
                        assert pg.locator('.ob-about[open] a').first.is_visible()
                        assert pg.locator('.ob-about[open] a').first.get_attribute('href') == target
                        pg.keyboard.press('Escape')
                    if phone:
                        pg.locator('.steps summary').first.press('Enter')
                        assert pg.locator('.steps details').first.evaluate('e => e.open')
                    assert pg.locator('main a:visible, main summary:visible').evaluate_all('els => els.every(e => e.offsetHeight >= 44)')
                if k == "research": pg.screenshot(path="%s/bar-%s-%d.png" % (OUT, lang, w))
                if u.endswith('/papers/open-science-civic-tech/') and w == 1366:
                    target = '/en/contribute/?paper=open-science-civic-tech#paper' if lang == 'en' else '/fa/contribute/#plain'
                    assert pg.locator('#paper-bar .rp-contribute').get_attribute('href') == target
                    if lang == 'en':
                        pg.locator('.rp-activity > summary').click()
                    for key in ('errors', 'changes'):
                        tab = pg.locator(f'a[data-tab="{key}"]')
                        assert tab.get_attribute('href') == (target if key == 'changes' else
                            '/en/contribute/?do=error&on=%2Fen%2Fpapers%2Fopen-science-civic-tech%2F')
                        assert tab.locator('small').inner_text() == ('none yet' if lang == 'en' else 'هنوز موردی نیست')
                    assert pg.locator('a[data-tab="results"]').get_attribute('href') == f'/{lang}/papers/open-science-civic-tech/results/'
                    for key in ('discussion',):
                        tab = pg.locator(f'button[data-tab="{key}"]')
                        assert tab.locator('small').inner_text() == ('none yet' if lang == 'en' else 'هنوز موردی نیست')
                        tab.click()
                        panel = pg.locator('.rp-empty:visible')
                        assert panel.count() == 1 and panel.get_attribute('id') == 'paper-' + key
                        assert panel.locator('a').get_attribute('href') == (
                            f'/{lang}/contribute/?do=discussion&on=%2F{lang}%2Fpapers%2Fopen-science-civic-tech%2F')
                    pg.locator('.pv-cite summary').click()
                    pg.evaluate("()=>{Object.defineProperty(navigator,'clipboard',{value:{writeText:t=>window.copied=t}})}")
                    for button in pg.locator('.pv-cite button').all():
                        button.click()
                        assert pg.evaluate('window.copied') == button.evaluate('b=>b.previousElementSibling.textContent')
                    assert pg.evaluate("document.documentElement.scrollWidth") <= w
                    site = pg.locator('#ob-vers')
                    assert site.locator('.ob-tx').inner_text() == ('Site versions' if lang == 'en' else 'نسخه‌های سایت')
                    pg.route('**/osos-versions.json', lambda route: route.abort())
                    site.click()
                    pg.locator('#ob-versheet [role=status]').filter(has_text='Could not' if lang == 'en' else 'ممکن نشد').wait_for()
                    assert pg.locator('#ob-versheet a').is_visible()
                    site.click()
                    pg.unroute('**/osos-versions.json')
                    site.click()
                    pg.locator('#ob-versheet .ob-vlinks').wait_for()
            # every target answers
            if lang == "en" and w == 1366:
                for d in pg.evaluate("[...document.querySelectorAll('.ob-door')].map(a=>a.getAttribute('href'))"):
                    if d.startswith(("/git/", "/edit/")): continue
                    s = pg.request.get(BASE + d.split("#")[0]).status
                    if s != 200: fault("target %s answers %d" % (d, s))
            c.close()
    b.close()
if bad: sys.exit(1)
print("pw_bar: OK")
