"""Browser check of Education (docs/DESIGN-2026-12-16-PLATFORMS.md, E7). Needs the preview up (./build-sites.sh --only shell).
Run: sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -v $PWD/tests:/t -v $PWD/dev/shots/2026-12-16/education:/out osos-pw python3 /t/pw_learn.py"
Education as a platform (docs/DESIGN-2026-12-16-EDUCATION.md, L6): the home (start, 4 levels, subjects with the not-started ones listed open, a Videos row, the idea under the title, the three-part block), the 4 level and 15 subject pages
and the course pages: no sideways scroll, right direction, the block (objectives, implementation) on every page, the state word matches what the page lists (a part with no course
says "Not started" and lists none), no link on these pages that does not answer 200, the search also finds a subject and a course.
At 375 and 1366, en and fa: /learn/ answers, no sideways scroll, three paths, the honest line, the box finds a lesson and says "step n of path"; a path can be walked
from step 1 to step 2 (strip, a question answered with its reason, Move on, the tick on the path page); nothing leaves the preview (no request to another host, no POST);
an outside video (a fixture added to the page in the browser) loads no request to a video site before the tap, then the no-cookie player; shots go to /out. Exits 1 on any fault."""
import os, sys, json, re
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://127.0.0.1:8094")
OUT = os.environ.get("OUT", "/out")
bad = []
seen_ok = {}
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
            if pg.locator(".lstart .lcard").count() != 1: fault(tag + " %d start cards, not 1" % pg.locator(".lstart .lcard").count())
            if pg.locator(".lsubjects .lcard").count() != 2: fault(tag + " %d started subjects, not 2" % pg.locator(".lsubjects .lcard").count())
            if pg.locator(".llevel").count() != 4: fault(tag + " %d levels, not 4" % pg.locator(".llevel").count())
            if pg.locator(".lchips a").count() != 13: fault(tag + " %d not-started subjects, not 13" % pg.locator(".lchips a").count())
            if not all(pg.locator(".lchips a").nth(i).is_visible() for i in range(13)): fault(tag + " not all 15 subject names are visible without a tap")
            if pg.locator(".lvideos .lvid").count() != 2: fault(tag + " %d videos in the Videos row, not 2" % pg.locator(".lvideos .lvid").count())
            if pg.locator("h1 + .lidea").count() != 1: fault(tag + " no idea sentence directly under the title")
            order = pg.evaluate("[...document.querySelectorAll('.lhomegrid > section')].map(e=>e.className)")
            ys = pg.evaluate("[...document.querySelectorAll('.lhomegrid > section')].map(e=>Math.round(e.getBoundingClientRect().top))")
            if w < 900 and not (ys[order.index("lsubj")] < ys[order.index("llevels")]): fault(tag + " at phone width By subject is not before By level")
            first = pg.locator(".lg-guide [data-topic]:visible ol li").first
            if lang == "en":
                start = pg.locator(".lstart .lbegin")
                if start.bounding_box()["y"] + start.bounding_box()["height"] > h:
                    fault(tag + " Start lesson 1 is below the first screen")
                if pg.locator("#courses .lcard").count() != 4:
                    fault(tag + " not all courses listed")
                if w < 900:
                    pg.locator('a[href="#reading-guide"]').click()
            top = first.bounding_box()["y"]
            for level, kind in (("new", "plain"), ("background", "wiki"), ("expert", "paper")):
                pg.select_option("#lg-level", level)
                if first.get_attribute("data-kind") != kind: fault(tag + " wrong first step for " + level)
            pg.select_option("#lg-topic", "how-science-works")
            if pg.input_value("#lg-level") != "new": fault(tag + " level leaked across topics")
            if pg.locator(".lg-guide [data-topic]:visible .lg-missing li").count() != 1: fault(tag + " missing paper")
            pg.select_option("#lg-topic", "what-open-science-is")
            pg.locator("#ob-lang").click()
            if pg.input_value("#lg-level") != "expert": fault(tag + " lost level on language change")
            pg.locator("#ob-lang").click()
            pg.select_option("#lg-level", "new")
            if top > h: fault(tag + " First suggested step is below the first screen (%d)" % top)
            if not pg.locator(".lhonest").is_visible(): fault(tag + " honest line missing")
            if pg.locator(".lprobs").count() != 1: fault(tag + " home has no Problems row")
            if pg.locator(".ob-door[aria-current=page], .ob-dockdoor[aria-current=page]").first.get_attribute("data-door") != "learn": fault(tag + " Education not current")
            pg.screenshot(path="%s/learn-home-%s-%d.png" % (OUT, lang, w), full_page=True)
            if pg.locator(".lb-obj, .ltoday").count(): fault(tag + " platform metrics on learner home")
            pg.locator('a[href="/%s/learn/progress/"]' % lang).click()
            if pg.locator(".labout .lb").count() != 3: fault(tag + " the about block has %d parts, not 3" % pg.locator(".labout .lb").count())
            if not re.match(r"[^:]*:\s*[0۰] ", pg.locator(".labout .lb-obj li").nth(3).inner_text().split("\n")[-1]): fault(tag + " Farsi-read count is not computed (0)")
            if pg.locator(".labout .lb-obj > p.lmeta").inner_text().strip() != pg.evaluate("OSOS_LEARN.words.obj_lead_platform"): fault(tag + " platform objectives lead is not their own")
            if pg.locator(".labout .lstate strong").inner_text() != pg.evaluate("OSOS_LEARN.words.st_on"): fault(tag + " platform state word is not Started")
            pg.go_back(wait_until="networkidle")
            hrefs = pg.evaluate("[...new Set([...document.querySelectorAll('main a[href^=\"/\"]')].map(a=>a.getAttribute('href').split('#')[0]))]")
            for href in hrefs:
                if href not in seen_ok:
                    st = pg.request.get(BASE + href).status
                    seen_ok[href] = st
                if seen_ok[href] != 200: fault(tag + " " + href + " answers %s" % seen_ok[href])
            subj = pg.evaluate("[...document.querySelectorAll('.lsubjects a, .lchips a')].map(a=>a.getAttribute('href'))")
            lvls = pg.evaluate("[...document.querySelectorAll('.llevel')].map(a=>a.getAttribute('href'))")
            if len(subj) != 15: fault(tag + " %d subject links, not 15" % len(subj))
            # the search finds a subject and a course
            pg.fill("#lq", "propaganda" if lang == "en" else "پروپاگاند"); pg.wait_for_timeout(200)
            kinds = pg.locator("#lhits li .lmeta").all_inner_texts()
            if not any(k.strip() == pg.evaluate("OSOS_LEARN.words.kind_subject") for k in kinds): fault(tag + " search finds no subject")
            if not any(k.strip() == pg.evaluate("OSOS_LEARN.words.kind_course") for k in kinds): fault(tag + " search finds no course")
            pg.fill("#lq", "")
            # level and subject pages
            for href in lvls + subj + ["/%s/learn/propaganda-study-wlf/" % lang, "/%s/learn/how-propaganda-works/" % lang]:
                pg.goto(BASE + href, wait_until="networkidle")
                t2 = tag + " " + href
                if pg.evaluate("document.documentElement.scrollWidth") > w: fault(t2 + " scrolls sideways")
                if pg.locator("h1").count() != 1: fault(t2 + " no single h1")
                if pg.locator(".lb-obj li").count() < 2 or pg.locator(".lb-impl .lstate").count() != 1: fault(t2 + " block incomplete")
                # L1: "no check yet" is said once per block (a quiet note), never after each objective; an objective is not listed twice
                if pg.locator(".lb-obj li .lchk").filter(has_text=pg.evaluate("OSOS_LEARN.words.chk_none")).count(): fault(t2 + " 'no check yet' after an objective")
                if pg.locator(".lb-obj .lchknote").count() > 1: fault(t2 + " more than one 'no check yet' note")
                if pg.locator(".lb-obj li").count() and not pg.locator(".lb-obj li .lchk").count() and pg.locator(".lb-obj .lchknote").count() != 1 and "/learn/propaganda" not in href: fault(t2 + " no single 'no check yet' note")
                otexts = [x.strip() for x in pg.evaluate("[...document.querySelectorAll('main .lb-obj li, main .lobj li')].map(e=>e.textContent.replace(/\\s+/g,' '))")]
                if "/learn/subject/" in href and pg.locator(".lobj li").count(): fault(t2 + " subject objectives are also listed under each level")
                # C1: Problems that rest on the same topics; links answer (checked below with the other links) or an honest line
                if "/learn/level/" not in href:
                    if pg.locator(".lprobs").count() != 1: fault(t2 + " no Problems row")
                    elif not pg.locator(".lprobs .lcard").count() and not pg.locator(".lprobs .lmeta").count(): fault(t2 + " Problems row has neither a problem nor an honest line")
                    for hh in pg.evaluate("[...document.querySelectorAll('.lprobs a')].map(a=>a.getAttribute('href'))"):
                        if not re.match(r"/%s/problems/[a-z0-9-]+/$" % lang, hh): fault(t2 + " odd Problems link " + hh)
                nc = pg.locator("main .lcard").count() - pg.locator(".lprobs .lcard").count()
                state = pg.locator(".lb-impl .lstate strong").inner_text()
                if "/learn/level/" in href or "/learn/subject/" in href:
                    if nc == 0 and pg.locator(".lb-idea").count() != 1: fault(t2 + " empty part without its idea")
                    words = pg.evaluate("OSOS_LEARN.words")
                    if (nc > 0) != (state == words["st_on"]): fault(t2 + " state %r does not match %d courses listed" % (state, nc))
                    if "/learn/level/" in href and pg.locator(".lsubrow").count() != 15: fault(t2 + " level page lists %d subjects, not 15" % pg.locator(".lsubrow").count())
                    if "/learn/subject/" in href and pg.locator(".lsubrow").count() != 4: fault(t2 + " subject page lists %d levels, not 4" % pg.locator(".lsubrow").count())
                    if "/learn/subject/" in href and not pg.locator(".lb-obj .llab").count(): fault(t2 + " subject objectives carry no level label")
                    if nc == 0 and pg.locator(".lb-impl .lacts a").count() != 2: fault(t2 + " empty part should have two links")
                    if nc == 0 and pg.locator(".lb-impl .lacts a").first.get_attribute("href") != "/%s/learn/level/everyone/" % lang: fault(t2 + " first link is not courses for everyone")
                for hh in pg.evaluate("[...new Set([...document.querySelectorAll('main a[href^=\"/\"]')].map(a=>a.getAttribute('href').split('#')[0]))]"):
                    if hh not in seen_ok: seen_ok[hh] = pg.request.get(BASE + hh).status
                    if seen_ok[hh] != 200: fault(t2 + " link " + hh + " answers %s" % seen_ok[hh])
                name = href.strip("/").split("/", 1)[1].replace("/", "-")
                if name.split("-")[-1] in ("everyone", "high-school", "media", "physics", "wlf", "school", "science") or "learn-propaganda" in name or w == 375 and "learn-subject-media" in name:
                    pg.screenshot(path="%s/%s-%d-%s.png" % (OUT, name, w, lang), full_page=True)
            pg.goto("%s/%s/learn/" % (BASE, lang), wait_until="networkidle")
            # the box: lesson pages only, with where the hit sits
            pg.fill("#lq", "peer" if lang == "en" else "داوری")
            pg.wait_for_timeout(200)
            hits = pg.locator("#lhits li a")
            if hits.count() < 1: fault(tag + " search finds nothing")
            elif not any(re.search(r"\d", t) for t in pg.locator("#lhits li").all_inner_texts()): fault(tag + " hit does not say its step")
            # walk path one
            pg.goto("%s/%s/learn/how-science-works/" % (BASE, lang), wait_until="networkidle")
            if pg.locator(".ladder li").count() != 4: fault(tag + " ladder has %d steps" % pg.locator(".ladder li").count())
            pg.goto("%s/%s/learn/how-propaganda-works/" % (BASE, lang), wait_until="networkidle")
            if "▶" not in pg.locator(".ladder").inner_text(): fault(tag + " a Watch lesson has no play mark")
            pg.goto("%s/%s/learn/how-science-works/" % (BASE, lang), wait_until="networkidle")
            pg.locator(".ladder li a").first.click(); pg.wait_for_load_state("networkidle")
            if "path=how-science-works" not in pg.url: fault(tag + " step opened without its path")
            if pg.locator(".lstrip").count() != 1: fault(tag + " no strip on the step"); continue
            if not re.search(r"[1۱]", pg.locator(".lstrip .lstep").inner_text()): fault(tag + " strip does not say step 1")
            if pg.locator("#check details.lcheckbox").count() != 1 or pg.evaluate("document.querySelector('#check details').open"): fault(tag + " Check yourself is not a closed fold")
            elif not re.search(r"[4۴]", pg.locator("#check summary").inner_text()): fault(tag + " fold summary lacks the count")
            pg.locator("#check summary").click()
            if pg.locator("#check fieldset").count() != 4: fault(tag + " %d questions, not 4" % pg.locator("#check fieldset").count())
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
