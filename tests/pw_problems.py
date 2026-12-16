"""Browser check of the problems pages at 375 and 1366 (docs/DESIGN-2026-12-16-PROBLEMS.md, P5). Needs the preview up.
Run: sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -v $PWD/tests:/t -v $PWD/dev/shots/2026-12-16/problems:/out osos-pw python3 /t/pw_problems.py"
Checks per page and width: status 200, no sideways scroll, five station ids, every rail link lands on its station, with /say blocked
no writing button, no 'opens soon' text; with dir=rtl set by hand the page does not overflow. Exits 1 on any fault."""
import os, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://127.0.0.1:8094")
PAGES = ["/en/problems/", "/en/problems/propaganda/", "/en/problems/truth-about-iran-online/"]
IDS = ["problem", "known", "views", "proposals", "results"]
bad = []


def fault(m):
    bad.append(m); print("FAIL", m)


with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in ((375, 800), (1366, 900)):
        c = b.new_context(viewport={"width": w, "height": h}); pg = c.new_page()
        pg.route("**/say", lambda r: r.abort())      # writing off
        for u in PAGES:
            tag = "%s@%d" % (u, w)
            r = pg.goto(BASE + u, wait_until="networkidle")
            if r.status != 200: fault(tag + " status %d" % r.status); continue
            if pg.evaluate("document.documentElement.scrollWidth") > w: fault(tag + " sideways scroll")
            txt = pg.inner_text("body").lower()
            if "opens soon" in txt: fault(tag + " says 'opens soon'")
            btns = pg.evaluate("[...document.querySelectorAll('main button')].map(b=>b.textContent.trim())")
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
                pg.screenshot(path="/out/p5-%s-%d.png" % (u.strip("/").replace("/", "_"), w))
            pg.evaluate("document.documentElement.setAttribute('dir','rtl')")
            if pg.evaluate("document.documentElement.scrollWidth") > w: fault(tag + " rtl sideways scroll")
            if u != PAGES[0] and pg.evaluate("(()=>{const r=document.querySelector('.prail').getBoundingClientRect();return %d>900 ? r.left>innerWidth/2 : true})()" % w) is not True:
                fault(tag + " rtl rail not on the right")
            pg.screenshot(path="/out/p5-rtl-%s-%d.png" % (u.strip("/").replace("/", "_"), w))
            pg.evaluate("document.documentElement.removeAttribute('dir')")
        c.close()
    b.close()
print("playwright problems: %d fault(s)" % len(bad)); sys.exit(1 if bad else 0)
