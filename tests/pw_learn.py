"""Browser check of Education (docs/DESIGN-2026-12-16-PLATFORMS.md, E7). Needs the preview up (./build-sites.sh --only shell).
Run: sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -v $PWD/tests:/t -v $PWD/dev/shots/2026-12-16/platforms:/out osos-pw python3 /t/pw_learn.py"
At 375 and 1366, en and fa: /learn/ answers, no sideways scroll, three paths, the honest line, the box finds a lesson and says "step n of path"; a path can be walked
from step 1 to step 2 (strip, a question answered with its reason, Move on, the tick on the path page); nothing leaves the preview (no request to another host, no POST);
an outside video (a fixture added to the page in the browser) loads no request to a video site before the tap, then the no-cookie player; shots go to /out. Exits 1 on any fault."""
import os, sys, json, re
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://127.0.0.1:8094")
OUT = os.environ.get("OUT", "/out")
bad = []
import functools; print = functools.partial(print, flush=True)


def fault(m):
    bad.append(m); print("FAIL", m)


with sync_playwright() as p:
    b = p.chromium.launch()
    for lang in ("en", "fa"):
        for w, h in ((375, 800), (1366, 900)):
            tag = "%s@%d" % (lang, w)
            c = b.new_context(viewport={"width": w, "height": h}); pg = c.new_page(); pg.set_default_timeout(8000); print("..", tag)
            outside = []
            pg.on("request", lambda r: (not r.url.startswith(BASE)) and not r.url.startswith("data:") and outside.append((r.method, r.url)))
            pg.on("request", lambda r: r.method == "POST" and outside.append((r.method, r.url)))
            r = pg.goto("%s/%s/learn/" % (BASE, lang), wait_until="networkidle")
            if r.status != 200: fault(tag + " /learn/ status %d" % r.status); continue
            if pg.evaluate("document.documentElement.scrollWidth") > w: fault(tag + " learn page scrolls sideways")
            if pg.evaluate("document.documentElement.dir") != ("rtl" if lang == "fa" else "ltr"): fault(tag + " wrong direction")
            if pg.locator(".lcard").count() != 3: fault(tag + " %d path cards, not 3" % pg.locator(".lcard").count())
            if not pg.locator(".lhonest").is_visible(): fault(tag + " honest line missing")
            if pg.locator(".ob-door[aria-current=page], .ob-dockdoor[aria-current=page]").first.get_attribute("data-door") != "education": fault(tag + " Education not current")
            pg.screenshot(path="%s/learn-home-%s-%d.png" % (OUT, lang, w))
            for href in pg.evaluate("[...document.querySelectorAll('.lcard')].map(a=>a.getAttribute('href'))"):
                if pg.request.get(BASE + href).status != 200: fault(tag + " " + href + " not 200")
            # the box: lesson pages only, with where the hit sits
            pg.fill("#lq", "peer" if lang == "en" else "داوری")
            pg.wait_for_timeout(200)
            hits = pg.locator("#lhits li a")
            if hits.count() < 1: fault(tag + " search finds nothing")
            elif not re.search(r"\d", pg.locator("#lhits li").first.inner_text()): fault(tag + " hit does not say its step")
            # walk path one
            pg.goto("%s/%s/learn/how-science-works/" % (BASE, lang), wait_until="networkidle")
            if pg.locator(".ladder li").count() != 4: fault(tag + " ladder has %d steps" % pg.locator(".ladder li").count())
            pg.locator(".ladder li a").first.click(); pg.wait_for_load_state("networkidle")
            if "path=how-science-works" not in pg.url: fault(tag + " step opened without its path")
            if pg.locator(".lstrip").count() != 1: fault(tag + " no strip on the step"); continue
            if not re.search(r"1", pg.locator(".lstrip .lstep").inner_text()): fault(tag + " strip does not say step 1")
            if pg.locator("#check fieldset").count() != 3: fault(tag + " %d questions, not 3" % pg.locator("#check fieldset").count())
            pg.locator("#check fieldset").first.locator("input").nth(0).check()
            if not pg.locator("#check .lfeed").first.inner_text().strip(): fault(tag + " no answer shown")
            if w == 375: pg.locator(".lstrip").screenshot(path="%s/learn-strip-%s-%d.png" % (OUT, lang, w))
            pg.screenshot(path="%s/learn-step-%s-%d.png" % (OUT, lang, w), full_page=True)
            if pg.evaluate("document.documentElement.scrollWidth") > w: fault(tag + " step page scrolls sideways")
            pg.locator(".lmove .lprimary").click(); pg.wait_for_load_state("networkidle")
            if "what-is-open-science" not in pg.url: fault(tag + " Move on went to " + pg.url)
            pg.goto("%s/%s/learn/how-science-works/" % (BASE, lang), wait_until="networkidle")
            if not pg.locator(".ladder li.ldone").count() == 1: fault(tag + " step 1 not ticked")
            if outside: fault(tag + " left the preview: %r" % outside[:3])
            c.close()
    # an outside video (I-058): no request to the video site before the tap
    c = b.new_context(viewport={"width": 375, "height": 800}); pg = c.new_page()
    reqs = []
    pg.on("request", lambda r: reqs.append(r.url))
    fixture = {"url": "https://www.youtube.com/watch?v=aaaaaaaaaaa", "by": "A maker", "minutes": 4, "lang": "English", "captions": "English", "covers": "What it covers", "licence": "Standard licence"}

    def patch(route):
        resp = route.fetch(); body = resp.text()
        body = body.replace('"outside": null', '"outside": ' + json.dumps(fixture))
        route.fulfill(response=resp, body=body)
    pg.route("**/what-is-science/?path=*", patch)
    pg.route("https://www.youtube-nocookie.com/**", lambda r: r.abort())
    pg.goto(BASE + "/en/what-is-science/?path=how-science-works", wait_until="networkidle")
    if pg.locator(".lvideo").count() != 1: fault("outside video card missing")
    else:
        if any("youtube" in u for u in reqs): fault("a request to the video site before the tap")
        for k in ("A maker", "English"):
            if k not in pg.locator(".lvideo").inner_text(): fault("card lacks " + k)
        pg.locator(".lvideo button").click(); pg.wait_for_timeout(300)
        src = pg.locator(".lvideo iframe").get_attribute("src") or ""
        if not src.startswith("https://www.youtube-nocookie.com/embed/aaaaaaaaaaa"): fault("player is not the no-cookie one: " + src)
        pg.screenshot(path=OUT + "/learn-outside-video-375.png")
    pg.unroute_all(behavior="ignoreErrors"); c.close(); b.close()
if bad: sys.exit(1)
print("pw_learn: OK")
