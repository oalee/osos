"""Browser check of the history timeline on /what-is-science/ (docs/DESIGN-2026-12-16-SCIENCE-HISTORY.md, H2 to H5). AI draft, not reviewed by a person.
Needs a preview (BASE, default http://127.0.0.1:8094). Run:
sg docker -c "docker run --rm --network host --user 1000:1000 -e HOME=/tmp -e BASE=http://127.0.0.1:8094 -v $PWD/tests:/t -v $PWD/dev/shots/2026-12-16/history:/out osos-pw python3 /t/pw_history.py"
At 375 and 1366, en and fa, light and dark: 16 cards in order under 5 era headings; a gap note twice; no sideways scroll; the right direction; a card opens;
the year is left of the line at 1366 and above the card at 375 (mirrored in Farsi); with JavaScript off the cards are there and open; Choosing "Doubt" marks the five
steps of the data file and a second choice clears; the labels are buttons with aria-pressed; Farsi: Persian digits in the years, no Latin letter outside bdi, the quote note;
no English sentence in a Farsi card; every wiki and source link of the first card answers (wiki links all answer 200); contrast of year and label text at least 4.5 to 1. Exits 1 on any fault."""
import os, re, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://127.0.0.1:8094")
OUT = os.environ.get("OUT", "/out")
bad = []
import functools; print = functools.partial(print, flush=True)


def fault(m):
    bad.append(m); print("FAIL", m)


DOUBT = ["al-razi", "ibn-al-haytham", "royal-society", "hume", "merton"]
LUM = """(c)=>{const m=c.match(/[\\d.]+/g).map(Number);const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(m[0])+.7152*f(m[1])+.0722*f(m[2])}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    seen = {}
    for lang in ("en", "fa"):
        for w, h in ((375, 800), (1366, 900)):
            for theme in ("light", "dark"):
                tag = "%s@%d/%s" % (lang, w, theme)
                c = b.new_context(viewport={"width": w, "height": h}, color_scheme=theme); pg = c.new_page(); pg.set_default_timeout(8000)
                pg.add_init_script("try{localStorage.setItem('osos-theme','%s')}catch(e){}" % theme)
                r = pg.goto("%s/%s/what-is-science/" % (BASE, lang), wait_until="networkidle")
                if r.status != 200: fault(tag + " status %d" % r.status); continue
                pg.evaluate("document.documentElement.setAttribute('data-theme','%s')" % theme)
                n = pg.locator(".hcard").count()
                if n != 16: fault(tag + " %d cards, not 16" % n); continue
                ids = pg.evaluate("[...document.querySelectorAll('.hcard')].map(e=>e.dataset.step)")
                if len(pg.locator(".hist").all()) != 5: fault(tag + " not 5 eras")
                if pg.locator(".hgap").count() != 2: fault(tag + " %d gap notes, not 2" % pg.locator(".hgap").count())
                ys = pg.evaluate("[...document.querySelectorAll('.hcard')].map(e=>e.getBoundingClientRect().top+scrollY)")
                if ys != sorted(ys): fault(tag + " cards are not in order down the page")
                # each era list sits right under its heading
                if pg.evaluate("[...document.querySelectorAll('.hist')].some(e=>!/^H2$/.test(e.previousElementSibling&&e.previousElementSibling.tagName==='P'?(function(x){while(x&&x.tagName!=='H2')x=x.previousElementSibling;return x&&x.tagName})(e.previousElementSibling):e.previousElementSibling.tagName))"): fault(tag + " an era list is not under a heading")
                if pg.evaluate("document.documentElement.scrollWidth") > w: fault(tag + " scrolls sideways")
                if pg.evaluate("document.documentElement.dir") != ("rtl" if lang == "fa" else "ltr"): fault(tag + " wrong direction")
                # position of year against card
                box = pg.evaluate("(()=>{const c=document.querySelector('#h-ibn-al-haytham');const y=c.querySelector('.hyear').getBoundingClientRect(),b=c.querySelector('.hbody').getBoundingClientRect();return {y:[y.left,y.right,y.top,y.bottom],b:[b.left,b.right,b.top,b.bottom]}})()")
                if w >= 640:
                    side = (box["y"][1] <= box["b"][0] + 1) if lang == "en" else (box["y"][0] >= box["b"][1] - 1)
                    if not side: fault(tag + " year is not beside the card on the line side: %s" % box)
                else:
                    inside = box["b"][2] <= box["y"][2] and box["y"][3] <= box["b"][3]
                    on_end = (box["y"][0] > (box["b"][0] + box["b"][1]) / 2) if lang == "en" else (box["y"][1] < (box["b"][0] + box["b"][1]) / 2)
                    if not (inside and on_end): fault(tag + " year is not at the end of the card's first line: %s" % box)
                # H2: the labels are explained before the first era heading; H1: an era's text is one or two sentences
                if not pg.evaluate("(()=>{const i=document.querySelector('.hintro .hlabels'),c=document.querySelector('.hcard');return !!i&&!!c&&(i.compareDocumentPosition(c)&4)>0&&document.querySelectorAll('.hintro').length===1&&document.querySelectorAll('.hparts li .hpart').length===6&&[...document.querySelectorAll('.hparts li .hpart')].every(e=>i.textContent.includes(e.textContent))})()"): fault(tag + " the six labels are not explained before the first card")
                if pg.evaluate("[...document.querySelectorAll('.hist')].some(e=>{let x=e.previousElementSibling,n=0;while(x&&x.tagName!=='H2'){n+=(x.innerText.match(/[.!?]/g)||[]).length;x=x.previousElementSibling}return n>4})"): fault(tag + " an era text is longer than a few sentences")
                # touch target of the fold at 375
                sm = pg.locator("#h-ibn-al-haytham summary").bounding_box()
                if sm["height"] < 43: fault(tag + " fold summary is %dpx high" % sm["height"])
                for sel in (".hyear", ".hpart", ".hmeta", ".hnote"):
                    el = pg.locator("#h-ibn-al-haytham " + sel).first
                    if sel == ".hnote":
                        pg.locator("#h-ibn-al-haytham summary").click()
                        el = pg.locator("#h-ibn-al-haytham .hnote").first
                    fg, bg = pg.evaluate("(e)=>{const cs=getComputedStyle(e);let n=e,bgc='rgba(0, 0, 0, 0)';while(n){const x=getComputedStyle(n).backgroundColor;if(x!=='rgba(0, 0, 0, 0)'){bgc=x;break}n=n.parentElement}return [cs.color,bgc]}", el.element_handle())
                    L = lambda s: pg.evaluate("(%s)(%r)" % (LUM, s))
                    a, bb = L(fg), L(bg); ratio = (max(a, bb) + .05) / (min(a, bb) + .05)
                    if ratio < 4.5: fault(tag + " contrast of %s is %.2f" % (sel, ratio))
                # the fold has its parts
                d = pg.locator("#h-ibn-al-haytham .hdetail")
                if not d.locator(".hquote").count() or not d.locator(".hsrc a").count() or not d.locator(".hwiki a").count(): fault(tag + " fold lacks quote, sources or wiki")
                if lang == "fa":
                    if not d.locator(".hquote .hnote").count(): fault(tag + " Farsi quote has no note")
                    yrs = pg.evaluate("[...document.querySelectorAll('.hyear')].map(e=>e.textContent)")
                    if any(re.search(r"[0-9]", y) for y in yrs): fault(tag + " Western digits in a year: %s" % yrs)
                    if any(re.search(r"[0-9]", y) for y in pg.evaluate("[...document.querySelectorAll('.hgap')].map(e=>e.textContent)")): fault(tag + " Western digits in a gap")
                    txt = pg.evaluate("[...document.querySelectorAll('.hcard')].map(e=>{const c=e.cloneNode(true);c.querySelectorAll('bdi,a,.hsrc').forEach(x=>x.remove());return c.innerText})")
                    for i, t in enumerate(txt):
                        if re.search(r"[A-Za-z]{3}", t): fault(tag + " Latin letters outside bdi in card %s: %r" % (ids[i], re.findall(r"[A-Za-z]{3,}", t)[:3]))
                        if re.search(r"\b(the|and|which|with)\b", t): fault(tag + " English in Farsi card %s" % ids[i])
                    if not pg.locator("bdi[lang=la]").count(): fault(tag + " no Latin phrase marked lang=la")
                else:
                    if pg.locator("bdi,.hquote .hnote").count() and pg.locator(".hquote .hnote").count(): fault(tag + " quote note shown in English")
                # the labels
                if pg.locator("button.hpart").count() < 6: fault(tag + " labels are not buttons")
                pg.locator(".hparts button.hpart").nth(2).click()
                marked = pg.evaluate("[...document.querySelectorAll('.hcard.hmark')].map(e=>e.dataset.step)")
                if sorted(marked) != sorted(DOUBT): fault(tag + " Doubt marks %s" % marked)
                if pg.locator(".hparts button[aria-pressed=true]").count() != 1: fault(tag + " aria-pressed not on one label")
                if not pg.locator(".hstate").inner_text().strip(): fault(tag + " no state announced")
                if tag.endswith("light") or w == 1366:
                    pg.locator("#h-royal-society").scroll_into_view_if_needed()
                    pg.screenshot(path="%s/hist-marked-%s-%d-%s.png" % (OUT, lang, w, theme))
                pg.locator(".hparts button.hpart").nth(2).click()
                if pg.locator(".hcard.hmark").count(): fault(tag + " second choice does not clear")
                pg.keyboard.press("Tab")
                # links of the card
                for sel in ("#h-ibn-al-haytham .hwiki a", "#h-newton .hwiki a"):
                    for a in pg.locator(sel).all():
                        href = a.get_attribute("href")
                        if href not in seen: seen[href] = pg.request.get(BASE + href).status
                        if seen[href] != 200: fault(tag + " %s answers %s" % (href, seen[href]))
                pg.evaluate("document.querySelectorAll('.hmore').forEach(e=>e.open=false)")
                pg.screenshot(path="%s/hist-full-%s-%d-%s.png" % (OUT, lang, w, theme), full_page=True)
                c.close()
        # without JavaScript
        c = b.new_context(viewport={"width": 375, "height": 800}, java_script_enabled=False); pg = c.new_page()
        pg.goto("%s/%s/what-is-science/" % (BASE, lang))
        if pg.locator(".hcard").count() != 16: fault(lang + " no-JS: not 16 cards")
        pg.locator("#h-newton summary").click()
        if not pg.evaluate("document.querySelector('#h-newton details').open"): fault(lang + " no-JS: the fold does not open")
        if pg.locator("button.hpart").count(): fault(lang + " no-JS: buttons without JavaScript")
        c.close()
sys.exit(1 if bad else 0)
