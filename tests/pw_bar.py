"""Browser check of the top bar of the five places (docs/SYSTEM-REDESIGN-2026-12-17.md, slice 2; was eight platforms, B6). Needs the preview up (./build-sites.sh --only shell).
Run: sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -v $PWD/tests:/t -v $PWD/dev/shots/2026-12-16/platforms:/out osos-pw python3 /t/pw_bar.py"
At 375, 1024 and 1366, in English and Farsi: the bar is one row (52 px on the phone, under 70 elsewhere), the page does not scroll sideways, eight platform
links exist (desktop row and phone strip), every target is 44 px or more, the platform row does not need to scroll at 1024 and 1366 in English, the phone
strip is at most two screens wide and the fifth platform is partly visible at its start (English), the right platform is aria-current on one sample address each, and every target that the
preview serves answers 200 (/git/ and /edit/ are proxied only on the live site). Shots go to /out. Exits 1 on any fault."""
import os, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://127.0.0.1:8094")
OUT = os.environ.get("OUT", "/out")
IDS = ["learn", "research", "ideas", "problems", "about"]
N = len(IDS)
SAMPLES = {"learn": "/en/what-is-science/", "ideas": "/explore/#/ideas", "problems": "/en/problems/", "research": "/en/projects/", "about": "/en/about/"}
FA_SAMPLES = {"learn": "/fa/what-is-science/", "research": "/fa/projects/", "about": "/fa/about/"}
# more addresses of the Research door: the papers, a paper, the questions (Farsi pages count as the English address)
EXTRA = {"en": ["/en/papers/", "/en/papers/open-science-civic-tech/", "/en/questions/", "/en/questions/research/open-science/"],
         "fa": ["/fa/papers/", "/fa/papers/open-science-civic-tech/", "/fa/questions/"]}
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
            for k, u in list((SAMPLES if lang == "en" else FA_SAMPLES).items()) + [("research", x) for x in EXTRA[lang]]:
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
                if links.count() != N: fault(tag + " %d places, not %d" % (links.count(), N)); continue
                if [links.nth(i).get_attribute("data-door") for i in range(N)] != IDS: fault(tag + " order of platforms differs")
                cur = pg.locator(sel + '[aria-current="page"]')
                if cur.count() != 1 or cur.get_attribute("data-door") != k: fault(tag + " current is not %s" % k)
                for i in range(N):
                    box = links.nth(i).bounding_box()
                    if not box or box["height"] < 43.5 or box["width"] < (56 if phone else 44) - .5: fault(tag + " target %d too small %r" % (i, box))
                row = pg.locator(".ob-dockrow" if phone else ".ob-doors")
                sw, cw = row.evaluate("e=>[e.scrollWidth,e.clientWidth]")
                if sw > cw + 2: fault(tag + " the row of places scrolls (%d > %d)" % (sw, cw))
                if pg.locator(".ob-dockadd:visible, .ob-add:visible").count(): fault(tag + " Add shows, but sending is not open")
                if k == "research": pg.screenshot(path="%s/bar-%s-%d.png" % (OUT, lang, w))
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
