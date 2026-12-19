"""Browser check of People of science (docs/DESIGN-2026-12-16-PEOPLE-OF-SCIENCE.md, P6). AI draft, not reviewed by a person.
Needs a preview (BASE, default http://127.0.0.1:8094). Run:
sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -v $PWD/tests:/t -v $PWD/dev/shots/2026-12-16/people:/out osos-pw python3 /t/pw_people.py"
At 375 and 1366, en and fa, light and dark: /people/ (the right direction, no sideways scroll, all contribution rows in year order, platform members before
People of science, chips of 44px that jump to their period, the same rows with JavaScript off), a profile with uncertain dates (Ibn Sina: "about", the note,
the disputed line) and one with firm dates, 44px targets on chips and the previous/next links, contrast of 4.5 to 1, Farsi: Persian digits in years and no
English sentence outside bdi or lang=en, every internal link and every one of the science profiles answers 200 in both languages, sources are https, no image,
the People door leads to /people/, the wiki page of physics lists its people. Shots go to /out. Exits 1 on any fault."""
import os, re, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://127.0.0.1:8094")
OUT = os.environ.get("OUT", "/out")
bad = []
import functools; print = functools.partial(print, flush=True)
LUM = "(s)=>{const m=s.match(/[\\d.]+/g).map(Number);const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(m[0])+.7152*f(m[1])+.0722*f(m[2])}"


def fault(m):
    bad.append(m); print("FAIL", m)


def contrast(pg, sel, tag):
    el = pg.locator(sel).first
    if not el.count():
        fault(tag + " no element " + sel); return
    fg, bg = pg.evaluate("(e)=>{const cs=getComputedStyle(e);let n=e,b='rgba(0, 0, 0, 0)';while(n){const x=getComputedStyle(n).backgroundColor;if(x!=='rgba(0, 0, 0, 0)'){b=x;break}n=n.parentElement}return [cs.color,b]}", el.element_handle())
    L = lambda s: pg.evaluate("(%s)(%r)" % (LUM, s))
    a, b = L(fg), L(bg); r = (max(a, b) + .05) / (min(a, b) + .05)
    if r < 4.5: fault("%s contrast of %s is %.2f" % (tag, sel, r))


def check_lists(pg, width, theme, tag):
    door = '.ob-dockdoor' if width == 375 else '.ob-door'
    for kind in ('ideas', 'problems', 'questions', 'people'):
        pg.goto(f'{BASE}/en/{kind}/', wait_until='networkidle')
        pg.wait_for_selector(door + '[data-door=people]')
        if not pg.evaluate("""([width,theme]) => {
            const css = selector => getComputedStyle(document.querySelector(selector))
            const root = document.documentElement
            const probe = document.createElement('span')
            root.append(probe)
            const color = key => {
                probe.style.color = 'var(--' + key + ')'
                return getComputedStyle(probe).color
            }
            const ok = root.dataset.theme === theme && root.scrollWidth <= width &&
                css('body').backgroundColor === color('ob-bg') &&
                css('main').color === color('ob-text') &&
                css('.item-list').backgroundColor === color('ob-panel') &&
                css('h1').fontSize === (width === 375 ? '28px' : '44px')
            probe.remove()
            return ok
        }""", [width, theme]):
            fault(f'{tag} {kind} shell theme or width')
        people = pg.locator(door + '[data-door=people]')
        if people.get_attribute('href') != '/en/people/':
            fault(f'{tag} {kind} wrong People destination')
        if kind == 'people':
            if people.get_attribute('aria-current') != 'page':
                fault(tag + ' People not current')
            continue
        if not pg.locator('.item-feeds a').evaluate_all("""links => links.length === 2 &&
            links.every(a => getComputedStyle(a).backgroundColor === 'rgba(0, 0, 0, 0)' &&
                getComputedStyle(a).textDecorationLine.includes('underline') && a.offsetHeight >= 44)"""):
            fault(f'{tag} {kind} primary or missing feed link')
        contrast(pg, '.item-feeds a', tag + ' ' + kind)
        if kind == 'ideas':
            people.click()
            if pg.url != BASE + '/en/people/':
                fault(tag + ' People click from Ideas')


def check_timeline(pg, tag):
    rows = pg.locator('.prow')
    expected = rows.all_text_contents()
    visible = pg.locator('.prow:visible')
    shown = []
    for _ in range((len(expected) + 19) // 20):
        if not 0 < visible.count() <= 20:
            fault(tag + ' science page size')
            return
        shown.extend(visible.all_text_contents())
        more = pg.locator('#science .item-pages button').last
        if more.is_disabled():
            break
        more.click()
    if shown != expected:
        fault(tag + ' science paging lost or repeated rows')
    search = pg.locator('.psearch input')
    search.fill('Galileo')
    if not visible.count() or any('galileo' not in text.lower() for text in visible.all_text_contents()):
        fault(tag + ' science search')
    search.clear()


with sync_playwright() as p:
    b = p.chromium.launch()
    ids = None
    science = p.request.new_context().get(BASE+"/api/people-of-science.json").json()["people"]
    contributions = sum(len(p["contributions"]) for p in science)
    for lang in ("en", "fa"):
        for w, h in ((375, 800), (1366, 900)):
            for theme in ("light", "dark"):
                tag = "%s@%d/%s" % (lang, w, theme); print("..", tag)
                c = b.new_context(viewport={"width": w, "height": h}); c.add_init_script("try{localStorage.setItem('osos.theme','%s')}catch(e){}" % theme)
                pg = c.new_page(); pg.set_default_timeout(8000)
                if lang == 'en':
                    check_lists(pg, w, theme, tag)
                imgs = []
                r = pg.goto("%s/%s/people/" % (BASE, lang), wait_until="networkidle")
                if r.status != 200: fault(tag + " /people/ status %d" % r.status); continue
                if pg.evaluate("document.documentElement.scrollWidth") > w: fault(tag + " index scrolls sideways")
                if pg.evaluate("document.documentElement.dir") != ("rtl" if lang == "fa" else "ltr"): fault(tag + " wrong direction")
                n = pg.locator(".prow").count()
                if n != contributions: fault(tag + " incomplete contribution timeline")
                if not pg.evaluate("(()=>{const a=document.querySelector('#science'),m=document.querySelector('#members');return !!a&&!!m&&(m.compareDocumentPosition(a)&4)>0})()"): fault(tag + " members should come before People of science")
                if not pg.locator("#members .item-row").count(): fault(tag + " no platform member listed")
                if lang == "fa" and re.search(r"[A-Za-z]{5,}", pg.locator("#members .pmabout").first.inner_text()): fault(tag + " the member's description is English")
                pg.locator('#members .item-nav a[href$="#science"]').click()
                pg.locator("#science").wait_for()
                chips = pg.locator(".pchip")
                if chips.count() < 8: fault(tag + " only %d period chips" % chips.count())
                for i in range(chips.count()):
                    bb = chips.nth(i).bounding_box()
                    if bb["height"] < 43.5 or bb["width"] < 43.5: fault(tag + " chip %d is %dx%d" % (i, bb["width"], bb["height"]))
                rows = pg.evaluate("[...document.querySelectorAll('.prow .pyear')].map(e=>e.textContent)")
                if lang == "fa" and any(re.search(r"[0-9]", y) for y in rows): fault(tag + " Western digits in a year")
                if lang == "en":
                    ys = pg.evaluate("[...document.querySelectorAll('.prow .pyear')].map(e=>{const t=e.textContent;const n=+t.match(/\\d+/)[0];return /BCE/.test(t)?-n:n})")
                    if ys != sorted(ys): fault(tag + " rows are not in year order")
                if pg.evaluate("document.querySelectorAll('main img, main picture').length"): fault(tag + " an image on the page (no portraits)")
                # P8: names index (all names, grouped by period), phone page well under a third of the old 26,900px; no year 0
                if pg.locator("#names .pnlist a").count() != len(science): fault(tag + " incomplete names index")
                hgt = pg.evaluate("document.documentElement.scrollHeight")
                if w == 375 and hgt > 9000: fault(tag + " the page is %dpx high, over 9000" % hgt)
                if lang == 'en':
                    check_timeline(pg, tag)
                if re.search(r"(^|\D)0(\D|$)", " ".join(pg.evaluate("[...document.querySelectorAll('.pchip,.pperiod h3')].map(e=>e.textContent)")).replace("۰", "0")): fault(tag + " a period named year 0")
                chips.nth(5).click(); pg.wait_for_timeout(200)
                tgt = pg.evaluate("(()=>{const t=document.querySelector(location.hash);return t?Math.round(t.getBoundingClientRect().top):null})()")
                if tgt is None or tgt > 200 or tgt < -5: fault(tag + " chip did not jump to its period (top %s)" % tgt)
                for sel in (".pyear", ".pwhon", ".pchip", ".pnote", ".pperiod h3", ".lead"):
                    pg.evaluate("window.scrollTo(0,0)")
                    if sel == ".pnote": continue
                    contrast(pg, sel, tag + " index")
                pg.goto("%s/%s/people/" % (BASE, lang)); pg.screenshot(path="%s/index-%s-%d-%s.png" % (OUT, lang, w, theme))
                bad_links = []
                for a in pg.evaluate("[...new Set([...document.querySelectorAll('main a[href]')].map(a=>a.getAttribute('href')))]"):
                    if a.startswith("/") and "#" not in a.split("?")[0][-1:] and not a.startswith("/explore"):
                        s = pg.request.get(BASE + a.split("#")[0]).status
                        if s != 200: bad_links.append((a, s))
                if bad_links: fault(tag + " links that fail: %s" % bad_links[:5])
                if ids is None:
                    ids = pg.evaluate("[...new Set([...document.querySelectorAll('.pwho a')].map(a=>a.getAttribute('href')))]")
                    if len(ids) != len(science): fault("incomplete profile links")
                # a profile with uncertain dates
                r = pg.goto("%s/%s/people/ibn-sina/" % (BASE, lang), wait_until="networkidle")
                if pg.evaluate("document.documentElement.scrollWidth") > w: fault(tag + " profile scrolls sideways")
                txt = pg.locator("dl.pfacts").inner_text()
                want = "about 980" if lang == "en" else "حدود ۹۸۰"
                if want not in txt: fault(tag + " born year is not shown as about: %r" % txt[:80])
                if not pg.locator(".pfacts .pnote").count(): fault(tag + " the note on the uncertain birth is missing")
                if not pg.locator(".pcontrib .pyear").first.inner_text().startswith("about" if lang == "en" else "حدود"): fault(tag + " first contribution year lacks 'about'")
                pg.goto("%s/%s/people/brian-nosek/" % (BASE, lang), wait_until="networkidle")
                if pg.locator(".pliving").count() != 1 or pg.locator(".pfacts dd", has_text=pg.locator(".pliving").inner_text()).count(): fault(tag + " a living person does not show one Living line")
                pg.goto("%s/%s/people/edward-bernays/" % (BASE, lang), wait_until="networkidle")
                if not pg.locator(".plabel").count(): fault(tag + " topic links have no label")
                if not pg.locator("a[href*='/problems/propaganda/']").count(): fault(tag + " Bernays does not link to the propaganda problem")
                pg.goto("%s/%s/people/galileo/" % (BASE, lang), wait_until="networkidle")
                if pg.locator(".pdis").count(): fault(tag + " Galileo shows a disputed line it should not")
                pg.goto("%s/%s/people/robert-grosseteste/" % (BASE, lang), wait_until="networkidle")
                if not pg.locator(".pdis").count(): fault(tag + " the disputed contribution of Grosseteste is not marked")
                for sel in (".pyear", ".psrc", ".pnote", ".pdis", ".crumb a", ".plinks a"):
                    contrast(pg, sel, tag + " profile")
                for sel in (".plinks a", ".pnav a"):
                    for i in range(pg.locator(sel).count()):
                        bb = pg.locator(sel).nth(i).bounding_box()
                        if bb and bb["height"] < 43.5: fault(tag + " %s %d is %dpx high" % (sel, i, bb["height"]))
                if pg.locator("main a[href^=http]").count() != pg.locator("main a[href^='https://']").count(): fault(tag + " a source link is not https")
                if lang == "fa":
                    s = pg.evaluate("""(()=>{const m=document.querySelector('main').cloneNode(true);m.querySelectorAll('bdi,[lang=en],[lang=la],a[href^=http]').forEach(x=>x.remove());return m.innerText})()""")
                    if re.search(r"[A-Za-z]{3,}", s): fault(tag + " English outside bdi in a Farsi profile: %r" % re.findall(r"[A-Za-z][A-Za-z ,.]{3,}", s)[:3])
                    yrs = pg.evaluate("[...document.querySelectorAll('.pyear')].map(e=>e.textContent)")
                    if any(re.search(r"[0-9]", y) for y in yrs): fault(tag + " Western digits in a profile year")
                pg.goto("%s/%s/people/ibn-sina/" % (BASE, lang)); pg.screenshot(path="%s/ibn-sina-%s-%d-%s.png" % (OUT, lang, w, theme), full_page=(w == 375))
                # wiki page and the door
                pg.goto("%s/%s/wiki-physics/" % (BASE, lang), wait_until="networkidle")
                if pg.locator(".wikipeople a").count() < 4: fault(tag + " wiki-physics lists %d people" % pg.locator(".wikipeople a").count())
                if not pg.locator("#connections .wikipeople").count(): fault(tag + " the people are not inside Connections")
                if theme == "light":
                    pg.goto("%s/%s/people/" % (BASE, lang), wait_until="networkidle")
                    d = pg.locator('a[data-door=people]')
                    if not d.count() or "/people/" not in (d.first.get_attribute("href") or ""): fault(tag + " People door does not lead to /people/")
                c.close()
    if ids:
        c = b.new_context(); pg = c.new_page()
        for lang in ("en", "fa"):
            for h in ids:
                u = h.replace("/en/", "/%s/" % lang, 1)
                r = pg.request.get(BASE + u)
                if r.status != 200: fault("profile %s answers %d" % (u, r.status))
        c.close()
    # JavaScript off: the same rows, the chips are anchors
    c = b.new_context(java_script_enabled=False); pg = c.new_page(); pg.goto(BASE + "/en/people/#science")
    if not pg.locator("#science").is_visible() or pg.locator(".prow").count() != contributions or pg.locator(".pchip").count() < 8: fault("without JavaScript the list is incomplete")
    c.close()
    b.close()
print("FAULTS: %d" % len(bad)); sys.exit(1 if bad else 0)
