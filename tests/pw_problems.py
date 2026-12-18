"""Browser check of the problems pages at 375 and 1366 (docs/DESIGN-2026-12-16-PROBLEMS.md, P5). Needs the preview up.
Run: sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -v $PWD/tests:/t -v $PWD/dev/shots/2026-12-16/problems4:/out osos-pw python3 /t/pw_problems.py"
Checks per page and width: status 200, no sideways scroll, five station ids, every rail link lands on its station, with /say blocked
no writing button, no 'opens soon' text; with dir=rtl set by hand the page does not overflow.
Slice 2: en and fa; the position cards (one shown, answer saved on the device and kept after a reload, nothing sent, answers cleared);
fa pages are rtl with the rail on the right. Exits 1 on any fault."""
import os, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://127.0.0.1:8094")
LANGS = ("en", "fa")
POS_PAGES = ("propaganda", "truth-about-iran-online")
IDS = ["problem", "known", "views", "proposals", "results"]
bad = []


def fault(m):
    bad.append(m); print("FAIL", m)


with sync_playwright() as p:
    b = p.chromium.launch()
    for lang in LANGS:
      PAGES = ["/%s/problems/" % lang]
      _c = b.new_context(); _p = _c.new_page(); _p.goto(BASE + PAGES[0])
      PAGES += _p.locator(".item-row h2 a").evaluate_all(
          "links => links.map(a=>a.pathname).filter(path=>!path.includes('/entry/'))")
      if len(PAGES) < 3: fault(lang + " problem detail links missing")
      _c.close()
      for w, h in ((375, 800), (1366, 900)):
        c = b.new_context(viewport={"width": w, "height": h}); pg = c.new_page()
        posts = []
        pg.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)
        pg.route("**/say", lambda r: r.abort())      # writing off
        for u in PAGES:
            tag = "%s@%d" % (u, w)
            r = pg.goto(BASE + u, wait_until="networkidle")
            if r.status != 200: fault(tag + " status %d" % r.status); continue
            if pg.evaluate("document.documentElement.scrollWidth") > w: fault(tag + " sideways scroll")
            if pg.evaluate("document.documentElement.dir") != ("rtl" if lang == "fa" else "ltr"): fault(tag + " wrong dir")
            txt = pg.inner_text("body").lower()
            if "opens soon" in txt: fault(tag + " says 'opens soon'")
            if lang == "en" and (" views" in txt.replace("your views", "") and "positions" not in txt): fault(tag + " counts 'views'")
            if pg.locator('script[src*="osos-doors"]').count(): fault(tag + " has the project strip")
            for leak in ("put into plain english", "no opinion map", "needs: your view"):
                if leak in txt: fault(tag + " leaked note: " + leak)
            if u != PAGES[0] and pg.locator(".outs, .cbar").count() and not pg.locator(".cb-fund").count(): fault(tag + " cost bar without funded part")
            if u == PAGES[0]:
                if not pg.locator('#area-platform a[href="/explore/#/osos/open-problems"]').count(): fault(tag + " platform link missing")
                if not pg.locator('.item-filter').is_visible(): fault(tag + " filters hidden")
                if pg.locator('.item-row .item-review').count() != pg.locator('.item-row').count(): fault(tag + " missing review state")
                pg.select_option('.item-filter [name=status]', 'raised')
                if 'status=raised' not in pg.url: fault(tag + " status filter missing from address")
                pg.reload(wait_until='networkidle')
                if pg.locator('.item-filter [name=status]').input_value() != 'raised': fault(tag + " lost filter")
                pg.locator('.item-row h2 a').first.click()
                pg.locator('.item-back a').click()
                if 'status=raised' not in pg.url: fault(tag + " breadcrumb lost filter")
            btns = pg.evaluate("[...document.querySelectorAll('main button')].filter(b=>!b.closest('#posbox,.item-filter')).map(b=>b.textContent.trim())")
            if btns: fault(tag + " dead controls: %r" % btns)
            if u != PAGES[0]:
                for s in IDS:
                    if pg.locator("section#%s" % s).count() != 1: fault(tag + " no station " + s)
                for s in IDS[1:]:
                    a = pg.locator('.prail a[data-st="%s"]' % s)
                    if not a.is_visible(): fault(tag + " rail link not visible " + s); continue
                    a.click(); pg.wait_for_timeout(500)
                    top = pg.evaluate("document.getElementById('%s').getBoundingClientRect().top" % s)
                    if not (0 <= top < h * 0.5): fault(tag + " rail link %s lands at %d" % (s, top))
                    if pg.locator('.prail a[aria-current="true"]').get_attribute("data-st") != s: fault(tag + " scroll-spy not on " + s)
                if lang == "fa" and w > 900 and pg.evaluate("document.querySelector('.prail').getBoundingClientRect().left") < w / 2: fault(tag + " fa rail not on the right")
                # positions
                n = pg.locator("li.pos").count()
                if n == 0:
                    if len(pg.inner_text("#views .poslabel").strip()) < 10: fault(tag + " no-positions page does not say so")
                    if pg.locator(".posbox, .choice").count(): fault(tag + " answer controls without positions")
                    if pg.locator(".layman").count() and pg.evaluate("document.querySelector('.layman').getBoundingClientRect().top") > pg.evaluate("document.querySelector('.plainp:not(.layman .plainp)').getBoundingClientRect().top"): fault(tag + " layman text not first")
                    for a in pg.locator(".pknow a").all():
                        if pg.request.get(BASE + a.get_attribute("href")).status != 200: fault(tag + " knowledge link dead " + a.get_attribute("href"))
                    pg.screenshot(path="/out/p4-%s-%d.png" % (u.strip("/").replace("/", "_"), w), full_page=True)
                    continue
                if n != 6: fault(tag + " %d positions" % n)
                vis = pg.evaluate("[...document.querySelectorAll('li.pos')].filter(l=>l.offsetParent!==null).length")
                if vis != 1: fault(tag + " %d positions visible, want 1" % vis)
                if pg.locator("li.pos.cur .reasons").is_visible(): fault(tag + " reasons visible before answering")
                ch = pg.locator("li.pos.cur .choice")
                if ch.count() != 3 or any(ch.nth(i).bounding_box()["height"] < 44 for i in range(3)): fault(tag + " answer buttons missing or under 44px")
                ch.nth(0).click()
                if ch.nth(0).get_attribute("aria-pressed") != "true": fault(tag + " answer not pressed")
                if not pg.locator("li.pos.cur .reasons").is_visible(): fault(tag + " reasons hidden after answer")
                if pg.locator("li.pos.cur .rfor").count() != 1 or pg.locator("li.pos.cur .ragainst").count() != 1: fault(tag + " no for/against")
                pg.locator(".posnav .posbtn").nth(1).click()
                pg.locator("li.pos.cur .choice").nth(1).click()
                if pg.locator(".posyou .yousum").count() != 1: fault(tag + " no where-you-stand line")
                pg.screenshot(path="/out/p4-%s-%d-positions.png" % (u.strip("/").replace("/", "_"), w))
                pg.reload(wait_until="networkidle")
                if pg.locator("li.pos .choice[aria-pressed=true]").count() != 2: fault(tag + " answers not kept after reload")
                if posts: fault(tag + " sent a POST: %r" % posts)
                pg.locator(".posyou .posbtn").click()
                if pg.locator("li.pos .choice[aria-pressed=true]").count() != 0: fault(tag + " answers not cleared")
                pg.goto(BASE + u, wait_until="networkidle")
                pg.screenshot(path="/out/p4-%s-%d.png" % (u.strip("/").replace("/", "_"), w), full_page=True)
            else:
                pg.screenshot(path="/out/p4-%s-%d.png" % (u.strip("/").replace("/", "_"), w), full_page=True)
            if lang == "en":
                pg.evaluate("document.documentElement.setAttribute('dir','rtl')")
                if pg.evaluate("document.documentElement.scrollWidth") > w: fault(tag + " rtl sideways scroll")
                pg.evaluate("document.documentElement.removeAttribute('dir')")
        c.close()
    b.close()
print("playwright problems: %d fault(s)" % len(bad)); sys.exit(1 if bad else 0)
