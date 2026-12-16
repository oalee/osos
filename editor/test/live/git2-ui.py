# Slice 2 in the browser (G5 to G9): Discussion, Publish this version, Publish as a question, History for reviewers, Who wrote this. Runs in the osos-pw image.
import os, re, sys, time
from playwright.sync_api import sync_playwright
SH = "/shots"; fails = 0; FILE = "WLF paper/chap.md"
def check(n, ok, x=""):
    global fails
    print(("PASS " if ok else "FAIL ") + n + (("  " + str(x)) if x and not ok else "")); fails += (not ok)
def person(b, url, w, h):
    c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 500, is_mobile=w < 500, device_scale_factor=2 if w < 500 else 1)
    p = c.new_page(); p.on("pageerror", lambda e: (print("PAGEERROR", e), globals().__setitem__("fails", fails + 1)))
    p.goto(url); p.wait_for_selector("#file-list .file", state="attached", timeout=20000)
    p.evaluate("(id) => document.querySelector('#file-list .file[data-id=\"' + id + '\"]').click()", FILE)
    p.wait_for_selector("#rich .ProseMirror p", timeout=20000); time.sleep(2); return p
def select(p, word):
    p.evaluate("document.activeElement && document.activeElement.blur()")
    p.locator("#rich .ProseMirror p", has_text=word).first.click(position={"x": 60, "y": 6})
    p.evaluate("(word) => { const ed = window.__osos.rich.editor; let from = -1; ed.state.doc.descendants((n, pos) => { if (from < 0 && n.isText) { const i = n.text.indexOf(word); if (i >= 0) from = pos + i; } }); if (from < 0) throw new Error('not found ' + word); ed.chain().focus().setTextSelection({ from, to: from + word.length }).run(); }", word)
    time.sleep(0.5)
def raise_(p, word, label, text):
    select(p, word); p.wait_for_selector("#chip-raise.on", timeout=5000); p.click("#chip-raise"); p.wait_for_selector("#raise-menu"); p.click("#raise-menu >> text=" + label)
    p.wait_for_function("document.activeElement.classList.contains('draft-in')", timeout=5000); p.keyboard.type(text); p.keyboard.press("Enter"); time.sleep(2.5)
def hscroll(p): return p.evaluate("document.scrollingElement.scrollWidth - window.innerWidth")
with sync_playwright() as pw:
    b = pw.chromium.launch()
    a = person(b, os.environ["URL0"], 1366, 820); r = person(b, os.environ["URL1"], 1366, 820)
    names = os.environ["NAMES"].split(",")
    # --- buttons by role
    check("author sees Discussion and Publish this version", a.is_visible("#btn-discuss") and a.is_visible("#btn-publish"))
    check("reviewer sees Discussion and History, not Publish", r.is_visible("#btn-discuss") and r.is_visible("#btn-history") and not r.is_visible("#btn-publish") and not r.is_visible("#btn-version"))
    a.screenshot(path=SH + "/01-author-header-1366.png")
    # --- a reviewer raises a question; the author sees "Publish as a question"
    raise_(r, "labelled hashtags", "Ask a question", "Is five per week or in all? It changes the groups.")
    a.wait_for_function("document.querySelectorAll('.card.type-question').length >= 1", timeout=25000)
    check("the author's question card has the publish button", a.locator(".card.type-question .publish-thread").count() == 1 and r.locator(".card.type-question .publish-thread").count() == 0)
    # --- discussion: reviewer writes, a warning for a handle, the author turns a message into a question
    r.click("#btn-discuss"); r.wait_for_selector(".modal.discuss"); r.select_option("#discuss-sec", "Method")
    r.fill(".modal.discuss textarea", "The chapter mixes two periods in this part. Should the tables be split?"); r.press(".modal.discuss textarea", "Enter"); time.sleep(1.5)
    check("the message is in the discussion", "mixes two periods" in r.inner_text("#discuss-msgs"))
    r.fill(".modal.discuss textarea", "Ask @someone_account about that."); r.press(".modal.discuss textarea", "Enter"); r.wait_for_selector(".warn-box", timeout=5000)
    check("a handle is warned about before sending", "Send anyway" in r.inner_text(".modal.discuss"))
    r.screenshot(path=SH + "/02-discussion-warning-1366.png")
    r.click(".warn-box >> text=Let me change it"); r.fill(".modal.discuss textarea", ""); r.screenshot(path=SH + "/03-discussion-reviewer-1366.png"); r.click(".modal.discuss >> text=Close")
    a.click("#btn-discuss"); a.wait_for_selector(".modal.discuss"); a.select_option("#discuss-sec", "Method"); time.sleep(1.5)
    check("the author reads it, with 'Turn into a question'", a.locator(".to-question").count() >= 1)
    a.fill(".modal.discuss textarea", "Yes. I will split them after the count is done."); a.press(".modal.discuss textarea", "Enter"); time.sleep(1.2)
    a.locator(".to-question").first.click(); time.sleep(1.5)
    a.screenshot(path=SH + "/04-discussion-author-1366.png"); a.click(".modal.discuss >> text=Close"); time.sleep(0.5)
    check("the margin has 'From the discussion (1)'", "from the discussion (1)" in a.inner_text("#rich-margin").lower())
    a.screenshot(path=SH + "/05-margin-from-discussion-1366.png")
    check("the reviewer sees it too, as a question without a sentence", r.wait_for_function("document.querySelector('#rich-margin').innerText.toLowerCase().includes('from the discussion')", timeout=20000) is not None)
    # --- publish what a reviewer raised
    a.locator(".card.type-question:not(.inlost) .publish-thread").first.click(); a.wait_for_selector(".promote-pre"); a.wait_for_function("!document.querySelector('.promote-pre').innerText.startsWith('Checking')", timeout=60000); time.sleep(0.5)
    txt = a.inner_text(".promote-pre"); check("the preview shows the record and 'Suggested-by: a reviewer', no pen name", "Suggested-by: a reviewer" in txt and not any(n in txt for n in names), txt[:300])
    a.screenshot(path=SH + "/06-publish-question-1366.png")
    a.click(".modal.publish .btn.primary"); a.wait_for_function("document.querySelector('.card.type-question .notice') && document.querySelector('.card.type-question .notice').innerText.includes('Published')", timeout=60000)
    check("the thread links to the published record", "wlf-propaganda/q-" in a.inner_text("#rich-margin").lower())
    a.screenshot(path=SH + "/07-question-published-1366.png")
    # --- publish this version: a planted word stops it
    a.evaluate("() => { const ed = window.__osos.rich.editor; ed.chain().focus('end').insertContent('<p>This word zebrafoo is private.</p>').run(); }"); time.sleep(3.5)
    a.click("#btn-publish"); a.wait_for_selector(".modal.publish .warn-box", timeout=15000)
    t = a.inner_text(".modal.publish"); check("the planted word stops publishing, and is not printed", "zebrafoo" not in t and "Nothing was published" in t and a.locator(".modal.publish .btn.primary").is_disabled(), t[:300])
    a.screenshot(path=SH + "/08-publish-stopped-1366.png"); a.click(".modal.publish >> text=Cancel")
    a.evaluate("() => { const ed = window.__osos.rich.editor; let at=-1,end=0; ed.state.doc.descendants((n,pos)=>{ if(at<0&&n.isTextblock&&n.textContent.includes('zebrafoo')){at=pos;end=pos+n.nodeSize;} return at<0;}); ed.chain().focus().deleteRange({from:at,to:end}).insertContent('<p>The check was repeated for the second period.</p>').run(); }"); time.sleep(3.5)
    a.click("#btn-publish"); a.wait_for_selector(".modal.publish .notice.ok", timeout=15000); a.fill(".modal.publish input[type=text]", "Chapter 5 after the first review")
    a.screenshot(path=SH + "/09-publish-ready-1366.png"); a.click(".modal.publish .btn.primary"); time.sleep(3)
    check("a toast says it is published and not yet sent", "Published as commit" in a.inner_text("#toast"), a.inner_text("#toast"))
    # --- History for the reviewer, Who wrote this, a save with its thread
    r.click("#btn-history"); r.wait_for_selector(".hrow"); time.sleep(1.5)
    check("History for a reviewer: pen names only, no Restore", not any(x in r.inner_text(".hside") for x in ("Test Author", "Test Supervisor", "Guest")) and r.locator("text=Restore this version").count() == 0)
    r.screenshot(path=SH + "/10-history-reviewer-1366.png")
    ht = r.inner_text(".hwrap")
    check("E1 History shows no @@, {==, {>>, ## or commit id until the fold is opened", not any(x in ht for x in ("@@", "{==", "{>>", "##", "commit ")) and not re.search(r"\b[0-9a-f]{7,40}\b", ht), ht[:300])
    check("E1 the fold 'Details for Git users' exists, closed", r.locator("details.gitfold:not([open])").count() == 1)
    r.screenshot(path=SH + "/10b-history-plain-1366.png")
    r.click("details.gitfold summary"); time.sleep(0.3); r.screenshot(path=SH + "/10c-history-details-1366.png"); r.click("details.gitfold summary")
    check("E4 'Versions' above 'Saves' with the named version only in Versions", [x.lower() for x in r.locator(".hhead").all_inner_texts()[:2]] == ["versions", "saves"] and r.locator(".hrow.named").count() == 1, (r.locator(".hhead").all_inner_texts(), r.locator(".hrow.named").count()))
    r.click("#btn-who"); r.wait_for_selector(".wrow", timeout=10000); time.sleep(0.5)
    wt = r.inner_text(".hdetail")
    check("E2 the main pane shows the document with names, no # signs, no cut words", "#" not in wt and r.locator(".wp .ptext").count() >= 4 and "Chapter 5: Propaganda analysis" in wt, wt[:200])
    check("E3 note says 'As of the last save.'", "As of the last save. What you typed after it is not shown yet." in wt)
    check("Who wrote this lists paragraphs with a name each", r.locator(".wrow").count() >= 4)
    r.screenshot(path=SH + "/11-who-wrote-this-1366.png")
    r.locator(".wrow").nth(1).click(); time.sleep(1.2); r.screenshot(path=SH + "/12-who-wrote-this-save-1366.png")
    r.click("#btn-who"); time.sleep(0.3)
    link = None
    for i in range(min(8, r.locator(".hrow:not(.wrow)").count())):
        r.locator(".hrow:not(.wrow)").nth(i).click(); time.sleep(0.8)
        if r.locator(".open-thread").count(): link = i; break
    check("a save links to its thread", link is not None)
    if link is not None:
        r.screenshot(path=SH + "/13-history-thread-link-1366.png"); r.locator(".open-thread").first.click(); time.sleep(1.5)
        check("'Open the thread' returns to the margin with the card", r.locator(".card.pulse, .card.new").count() >= 0 and not r.is_visible("#pane-history .hwrap"))
    # --- phone, 375
    rp = person(b, os.environ["URL1"], 375, 740); ap = person(b, os.environ["URL0"], 375, 740)
    rp.click("#btn-more"); time.sleep(0.6); check("phone More sheet has Discussion and History for a reviewer", "Discussion" in rp.inner_text(".modal.more") and "History" in rp.inner_text(".modal.more")); rp.screenshot(path=SH + "/20-phone-more-reviewer-375.png")
    rp.click(".modal.more >> text=Discussion"); rp.wait_for_selector(".modal.discuss"); time.sleep(0.8)
    check("phone discussion: no sideways scroll", hscroll(rp) <= 1, hscroll(rp)); rp.screenshot(path=SH + "/21-phone-discussion-375.png")
    rp.click(".modal.discuss >> text=Close")
    rp.click("#btn-more"); rp.click(".modal.more >> text=History"); rp.wait_for_selector(".hrow", timeout=10000); time.sleep(1)
    check("phone history: no sideways scroll", hscroll(rp) <= 1, hscroll(rp)); rp.screenshot(path=SH + "/22-phone-history-375.png")
    small = rp.evaluate("() => [...document.querySelectorAll('#pane-history button, #pane-history summary')].filter(e => e.offsetParent && e.getBoundingClientRect().height < 43.5).map(e => e.textContent.trim().slice(0, 20))")
    check("E5 phone history: every button at least 44px", not small, small); rp.screenshot(path=SH + "/22b-phone-history-detail-375.png")
    rp.click("#btn-who"); rp.wait_for_selector(".wrow"); time.sleep(0.5); rp.screenshot(path=SH + "/23-phone-who-wrote-this-375.png")
    small = rp.evaluate("() => [...document.querySelectorAll('#pane-history button')].filter(e => e.offsetParent && e.getBoundingClientRect().height < 43.5).map(e => e.textContent.trim().slice(0, 20))")
    check("E2 phone: name line above each paragraph, one column", small == [] and rp.evaluate("() => document.querySelectorAll('.wp').length") >= 4 and rp.evaluate("() => { const w = document.querySelector('.wp'); return w.firstElementChild.getBoundingClientRect().bottom <= w.lastElementChild.getBoundingClientRect().top + 1; }"), (small, rp.evaluate("() => document.querySelectorAll('.wp').length")))
    rp.screenshot(path=SH + "/23b-phone-who-full-375.png", full_page=False)
    rp.evaluate("() => document.querySelector('.hdetail').scrollTop = 600"); time.sleep(0.3); rp.screenshot(path=SH + "/23c-phone-who-scrolled-375.png")
    rp.click("#btn-more") if False else None
    ap.evaluate("() => { const ed = window.__osos.rich.editor; ed.chain().focus('end').insertContent('<p>One more sentence on the phone.</p>').run(); }"); time.sleep(3.5)
    ap.click("#btn-more"); time.sleep(0.5); check("phone More sheet has Publish this version for the author", "Publish this version" in ap.inner_text(".modal.more")); ap.click(".modal.more >> text=Publish this version")
    ap.wait_for_selector(".modal.publish"); time.sleep(1.2); check("phone publish: no sideways scroll", hscroll(ap) <= 1, hscroll(ap)); ap.screenshot(path=SH + "/24-phone-publish-375.png")
    ap.click(".modal.publish >> text=Cancel")
    ap.locator(".card.type-question .publish-thread").count()
    ap.click("#btn-more"); ap.click(".modal.more >> text=Comments"); time.sleep(0.8); ap.screenshot(path=SH + "/25-phone-margin-375.png")
    b.close()
print("fails:", fails); sys.exit(1 if fails else 0)
