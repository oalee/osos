"""Browser check of the top bar of the eight platforms (docs/DESIGN-2026-12-16-PLATFORMS.md, B6). Needs the preview up (./build-sites.sh --only shell).
Run: sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -v $PWD/tests:/t -v $PWD/dev/shots/2026-12-16/platforms:/out osos-pw python3 /t/pw_bar.py"
At 375, 1024 and 1366, in English and Farsi: the bar is one row (52 px on the phone, under 70 elsewhere), the page does not scroll sideways, eight platform
links exist (desktop row and phone strip), every target is 44 px or more, the platform row does not need to scroll at 1024 and 1366 in English, the phone
strip is at most two screens wide and the fifth platform is partly visible at its start (English), the right platform is aria-current on one sample address each, the note shows on Writing, and every target that the
preview serves answers 200 (/git/ and /edit/ are proxied only on the live site). Shots go to /out. Exits 1 on any fault."""
import os, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://127.0.0.1:8094")
OUT = os.environ.get("OUT", "/out")
IDS = ["education", "knowledge", "ideas", "problems", "projects", "writing", "git", "people"]
SAMPLES = {"education": "/en/what-is-science/", "knowledge": "/explore/#/knowledge", "ideas": "/explore/#/ideas", "problems": "/en/problems/",
           "projects": "/en/projects/", "people": "/explore/#/people"}
FA_SAMPLES = {"education": "/fa/what-is-science/", "projects": "/fa/projects/", "knowledge": "/explore/#/knowledge"}
NOT_ON_PREVIEW = {"/git/", "/edit/"}
bad = []


def fault(m):
    bad.append(m); print("FAIL", m)


with sync_playwright() as p:
    b = p.chromium.launch()
    for lang in ("en", "fa"):
        for w, h in ((375, 700), (1024, 600), (1366, 600)):
            phone = w < 761
            c = b.new_context(viewport={"width": w, "height": h}); pg = c.new_page()
            for k, u in (SAMPLES if lang == "en" else FA_SAMPLES).items():
                tag = "%s %s@%d" % (lang, u, w)
                r = pg.goto(BASE + u, wait_until="networkidle")
                if r is None: pg.reload(wait_until="networkidle")    # only the #route changed
                elif r.status != 200: fault(tag + " status %d" % r.status); continue
                pg.wait_for_selector("#osos-bar")
                pg.wait_for_timeout(300)
                if pg.evaluate("document.documentElement.scrollWidth") > w: fault(tag + " page scrolls sideways")
                bh = pg.evaluate("document.getElementById('osos-bar').offsetHeight")
                if bh > (53 if phone else 70): fault(tag + " bar is %d px high (more than one row)" % bh)
                sel = ".ob-dockdoor" if phone else ".ob-door"
                links = pg.locator(sel)
                if links.count() != 8: fault(tag + " %d platform links, not 8" % links.count()); continue
                if [links.nth(i).get_attribute("data-door") for i in range(8)] != IDS: fault(tag + " order of platforms differs")
                cur = pg.locator(sel + '[aria-current="page"]')
                if cur.count() != 1 or cur.get_attribute("data-door") != k: fault(tag + " current is not %s" % k)
                for i in range(8):
                    box = links.nth(i).bounding_box()
                    if not box or box["height"] < 43.5 or box["width"] < (56 if phone else 44) - .5: fault(tag + " target %d too small %r" % (i, box))
                row = pg.locator(".ob-dockrow" if phone else ".ob-doors")
                sw, cw = row.evaluate("e=>[e.scrollWidth,e.clientWidth]")
                if phone and sw > 2 * cw + 2: fault(tag + " strip is %d wide for a %d window" % (sw, cw))
                if phone and sw > cw + 2:
                    rb = row.bounding_box(); fb = links.nth(4).bounding_box(); fo = links.nth(3).bounding_box()
                    if not rb or not fb or not fo: fault(tag + " no boxes for the strip"); continue
                    if lang == "en":   # row is scrolled to the current platform in some views; check from the start
                        row.evaluate("e=>{e.scrollLeft=0}"); pg.wait_for_timeout(100); fb = links.nth(4).bounding_box()
                        rb = row.bounding_box()
                        vis = min(fb["x"] + fb["width"], rb["x"] + rb["width"]) - max(fb["x"], rb["x"])
                        if not (10 < vis < fb["width"] - 10): fault(tag + " fifth platform is %d of %d px visible (should be part of it)" % (vis, fb["width"]))
                if not phone and lang == "en" and sw > cw + 1: fault(tag + " platform row scrolls (%d > %d)" % (sw, cw))
                wr = links.nth(5)
                if not wr.locator(".ob-dn").is_visible(): fault(tag + " note not visible on Writing")
                if ", " not in (wr.get_attribute("aria-label") or ""): fault(tag + " Writing name lacks the note")
                if phone and not pg.locator(".ob-dockadd").is_visible(): fault(tag + " Add not visible")
                if k == "projects": pg.screenshot(path="%s/bar-%s-%d.png" % (OUT, lang, w))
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
