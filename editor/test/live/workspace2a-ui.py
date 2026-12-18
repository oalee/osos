# WORKSPACE-2A in the browser (see run-workspace2a.py). Runs in the osos-pw image, 1366 and 375 wide for the reading page.
import os, re, sys, time
from playwright.sync_api import sync_playwright
SH = "/shots"; fails = 0
SITE, ED = "http://127.0.0.1:8240", "http://127.0.0.1:8230"
PAGE = SITE + "/en/papers/open-science-civic-tech/"
def check(n, ok, x=""):
    global fails
    print(("PASS " if ok else "FAIL ") + n + (("  " + str(x)[:400]) if x and not ok else "")); fails += (not ok)
def ctx(b, w=1366, h=820):
    c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 500, is_mobile=w < 500, device_scale_factor=2 if w < 500 else 1)
    c.add_init_script("try{localStorage.setItem('osos-editor-view','rich')}catch(e){}")
    return c
def page(c):
    p = c.new_page(); p.on("pageerror", lambda e: (print("PAGEERROR", e), globals().__setitem__("fails", fails + 1))); p.on("dialog", lambda d: d.accept()); return p
def redeem(c, url):
    p = page(c); p.goto(url); p.wait_for_selector("#file-list .file", state="attached", timeout=20000); return p
def hscroll(p): return p.evaluate("document.scrollingElement.scrollWidth - window.innerWidth")
with sync_playwright() as pw:
    b = pw.chromium.launch()
    # ---- a stranger on the reading page: a plain note, no way in
    anon = ctx(b); a = page(anon); a.goto(PAGE); a.wait_for_selector("#paper-bar .pb-actions", timeout=10000); time.sleep(1)
    t = a.inner_text("#paper-bar")
    check("a stranger sees 'Writing is by invitation for now.' and how to take part", "Writing is by invitation for now." in t and a.locator("#paper-bar a[href='/en/contribute/']").count() == 1, t)
    check("a stranger has no Edit, no Propose, no per-paragraph Report", a.locator(".pb-btn, .pb-report").count() == 0)
    a.screenshot(path=SH + "/01-stranger-en-1366.png")
    af = page(anon); af.goto(SITE + "/fa/papers/open-science-civic-tech/"); af.wait_for_selector("#paper-bar .pb-note", timeout=10000)
    check("in Farsi the note and the link are Farsi", "فقط با دعوت" in af.inner_text("#paper-bar") and af.locator("#paper-bar a[href='/fa/contribute/']").count() == 1, af.inner_text("#paper-bar"))
    af.screenshot(path=SH + "/02-stranger-fa-1366.png")
    # ---- the invited reviewer
    rc = ctx(b); R = redeem(rc, os.environ["URL1"])
    me = R.evaluate("fetch('api/me').then(r=>r.json())")
    check("the reviewer is offered the paper's copy, and is not a guest", me["role"] == "reviewer" and not me["guest"] and me["proposals"] and me["proposals"]["kind"] == "paper" and not me["proposals"]["copy"], me)
    P = page(rc); P.goto(PAGE); P.wait_for_selector("#paper-bar .pb-btn", timeout=10000); time.sleep(1)
    check("the reviewer sees Edit and Propose a change", P.locator(".pb-edit").count() == 1 and P.locator(".pb-propose").count() == 1 and "invitation" not in P.inner_text("#paper-bar"))
    n_rep = P.locator("#reading p[id^='p-'] .pb-report").count(); check("every paragraph has its Report an error", n_rep >= 10, n_rep)
    check("the buttons use plain words (no Git words)", not re.search(r"\b(branch|commit|merge|pull request|fork|issue)\b", P.inner_text("#paper-bar") + " ".join(P.locator(".pb-report").all_inner_texts()), re.I))
    check("no sideways scroll at 1366", hscroll(P) <= 0, hscroll(P))
    P.screenshot(path=SH + "/03-reviewer-reading-1366.png")
    # report an error at the third paragraph
    p3 = P.locator("#reading p[id^='p-']").nth(3); p3.scroll_into_view_if_needed(); p3.hover()
    first_words = " ".join((p3.evaluate("e => e.firstChild.textContent") or "").split()[:6])
    P.screenshot(path=SH + "/04-reviewer-report-hover-1366.png")
    p3.locator(".pb-report").click(); P.wait_for_selector("#rich .ProseMirror p", state="attached", timeout=25000); time.sleep(3)
    check("Report an error opens the editor at the paper itself (not a copy)", "/edit/" in P.url and "Copy" not in P.url.split("#")[1] and "Open%20science%20paper" in P.url.replace("%2F", "/") .replace(" ", "%20"), P.url)
    P.wait_for_selector(".draft-in, textarea.draft-in, .draft textarea", timeout=15000)
    typ = P.evaluate("document.querySelector('.card.draft, .draft')?.className || ''")
    check("the Raise box is open on that paragraph as an error", "error" in typ or P.locator(".type-error, .t-error").count() >= 1 or "What is wrong" in P.inner_text("body"), typ)
    P.screenshot(path=SH + "/05-raise-box-1366.png")
    P.locator(".draft-in, .draft textarea").first.click()
    P.keyboard.type("This figure is not in the cited source."); P.keyboard.press("Enter"); time.sleep(3)
    th = P.evaluate("fetch('api/file?id=' + encodeURIComponent('Open science paper/open-science-civic-tech-paper.md')).then(r=>r.json()).then(f=>f.threads.filter(t=>t.type==='error').map(t=>({q:t.quote,m:t.messages[0].text})))")
    check("the error is raised on the clicked paragraph", len(th) == 1 and first_words.split()[0] in th[0]["q"] and "not in the cited source" in th[0]["m"], (th, first_words))
    check("the paper's text itself was not changed by raising it", "{~~" not in P.evaluate("fetch('api/file?id=' + encodeURIComponent('Open science paper/open-science-civic-tech-paper.md')).then(r=>r.json()).then(f=>f.text)"))
    # Propose a change from the reading page
    P.goto(PAGE); P.wait_for_selector(".pb-propose", timeout=10000); P.locator(".pb-propose").click()
    try: P.wait_for_selector("#copybar.on", timeout=15000)
    except Exception: print("DEBUG url", P.url, "| toast:", P.evaluate("document.querySelector('#toast')?.innerText"), "| me.proposals:", P.evaluate("window.__osos.S.me.proposals"), "| id", P.evaluate("window.__osos.S.id")); raise
    time.sleep(3)
    check("Propose a change opens her own copy, with the banner", "This is your copy" in P.inner_text("#copybar") and "The paper itself does not change until the author accepts" in P.inner_text("#copybar").replace("\n", " "), P.inner_text("#copybar"))
    check("her copy's buttons say the paper, not the practice text", "Back to the paper" in P.inner_text("#copybar") and "practice" not in P.inner_text("#copybar").lower())
    P.screenshot(path=SH + "/06-copy-1366.png")
    paras = P.locator("#rich .ProseMirror > p")
    cand = [i for i in range(min(paras.count(), 40)) if len(paras.nth(i).inner_text()) > 120]
    def append(i, text):
        loc = paras.nth(i); loc.scroll_into_view_if_needed(); loc.click()
        P.evaluate("(i) => { const p = document.querySelectorAll('#rich .ProseMirror > p')[i]; const r = document.createRange(); r.selectNodeContents(p); r.collapse(false); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }", i)
        P.keyboard.type(text)
    append(cand[0], " (Added by the reviewer, first.)"); append(cand[1], " (Added by the reviewer, second.)"); time.sleep(4)
    cs = P.evaluate("fetch('api/copy?label=' + encodeURIComponent(decodeURIComponent(location.hash.slice(1)).split('/')[0])).then(r=>r.json())")
    check("two paragraphs changed in her copy; the paper is not touched", len(cs["changes"]) == 2, cs.get("changes"))
    P.click("#cp-send"); P.wait_for_selector("#fr-summary", timeout=8000)
    check("the form speaks of the author and of the invited, not of guests or made-up names", "The author reads what you send" in P.inner_text(".modal.send") and "made-up" not in P.inner_text(".modal.send") and "guest" not in P.inner_text(".modal.send").lower(), P.inner_text(".modal.send")[:300])
    P.fill("#fr-summary", "Two small additions"); P.check("#fr-wording"); P.screenshot(path=SH + "/07-send-form-1366.png"); P.click("#fr-send"); time.sleep(3)
    check("sent", P.locator("#fr-summary").count() == 0 and "everyone invited" in P.inner_text("#toast"), P.inner_text("#toast"))
    # ---- the owner decides
    oc = ctx(b); O = redeem(oc, os.environ["URL0"])
    O.evaluate("(id) => document.querySelector('#file-list .file[data-id=\"' + id + '\"]').click()", "Open science paper/open-science-civic-tech-paper.md")
    O.wait_for_selector("#rich .ProseMirror p", timeout=20000); time.sleep(3)
    check("the owner has no copy to make, only Edit on the paper itself", not O.is_visible("#btn-propose"))
    O.wait_for_selector("#btn-changes:not([hidden])", timeout=15000); O.click("#btn-changes"); O.wait_for_selector("#changes-box .chcard", timeout=8000)
    card = O.inner_text("#changes-box"); check("the owner sees who proposed what: 'Dana Reviewer'", "Dana Reviewer" in card and "Two small additions" in card, card[:200])
    O.screenshot(path=SH + "/08-owner-changes-1366.png")
    O.locator(".chpara").nth(0).locator(".ch-accept").click(); time.sleep(4)
    text = O.evaluate("fetch('api/file?id=' + encodeURIComponent('Open science paper/open-science-civic-tech-paper.md')).then(r=>r.json()).then(f=>f.text)")
    check("accepting one paragraph puts its words in the paper; the other still waits as a mark", "(Added by the reviewer, first.)" in text.replace("{~~", "").split("~>")[-1] or text.count("(Added by the reviewer, first.)") >= 1, text.count("{~~"))
    check("exactly one mark left in the file", text.count("{~~") == 1 and text.count("(Added by the reviewer, second.)") >= 1, text.count("{~~"))
    # the reviewer comes back
    P.reload(); P.wait_for_selector("#copybar.on", timeout=20000); time.sleep(3)
    check("she is told: 1 accepted, 1 waiting", re.search(r"1 accepted, 0 declined, 1 waiting", P.inner_text("#copybar")) is not None, P.inner_text("#copybar"))
    # a reviewer cannot edit the paper's own text; her typing there is a suggestion
    P.evaluate("document.querySelector('#cp-back').click()"); time.sleep(3)
    check("on the paper itself she is a reviewer again: 'recorded as suggestions'", "recorded as suggestions" in P.inner_text("#toolbar"), P.inner_text("#toolbar"))
    P.screenshot(path=SH + "/09-reviewer-on-paper-1366.png")
    # ---- phone: reading page
    pc = ctx(b, 375, 740); Q = redeem(pc, os.environ["URL1"]); Q.goto(PAGE); Q.wait_for_selector(".pb-btn", timeout=10000); time.sleep(1)
    check("375: Edit and Propose are there and large enough", all(Q.locator(s).bounding_box()["height"] >= 44 for s in (".pb-edit", ".pb-propose")))
    check("375: no sideways scroll", hscroll(Q) <= 0, hscroll(Q))
    Q.screenshot(path=SH + "/10-reviewer-reading-375.png")
    af2 = page(ctx(b, 375, 740)); af2.goto(SITE + "/fa/papers/open-science-civic-tech/"); af2.wait_for_selector(".pb-note", timeout=10000)
    check("375 Farsi: no sideways scroll", hscroll(af2) <= 0, hscroll(af2)); af2.screenshot(path=SH + "/11-stranger-fa-375.png")
    b.close()
print("FAILED %d" % fails if fails else "ALL PASSED"); sys.exit(1 if fails else 0)
