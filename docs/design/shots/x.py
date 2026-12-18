import sys, json
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8791"
P = "/science-through-time/"
out = {}
with sync_playwright() as p:
    br = p.chromium.launch()
    def page(w, h, **kw):
        c = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=kw.get("dpr", 1), has_touch=kw.get("touch", False))
        pg = c.new_page(); errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e)))
        return pg, errs
    def info(pg):
        return pg.evaluate("""() => ({over: document.documentElement.scrollWidth - window.innerWidth, nodes: document.querySelectorAll('.tv-n').length,
          groups: document.querySelectorAll('.tv-c').length, labels: document.querySelectorAll('.tv-lb:not(.hid)').length, edges: document.querySelectorAll('path.tv-e[data-f]').length,
          cw: document.querySelector('.tv-canvas').offsetWidth, vw: document.querySelector('.tv-scroll').clientWidth})""")
    # desktop en
    pg, e = page(1366, 900); pg.goto(B + "/en" + P); pg.wait_for_timeout(700)
    out["en-desktop"] = info(pg); pg.screenshot(path="/out/time-en-desktop-1366.png")
    pg.click('.tv-n[data-id="wegener"]'); pg.wait_for_timeout(200)
    out["en-desktop-sel"] = pg.evaluate("() => ({card: document.querySelector('.tv-card h2').textContent, hash: location.hash, on: document.querySelectorAll('.tv-e.on').length})")
    pg.screenshot(path="/out/time-en-desktop-1366-selected.png")
    # keyboard: arrow right from wegener goes to the next in the Earth lane; Enter chooses it
    pg.focus('.tv-n[data-id="wegener"]'); pg.keyboard.press("ArrowRight"); pg.keyboard.press("Enter"); pg.wait_for_timeout(150)
    out["kbd"] = pg.evaluate("() => ({focus: document.activeElement.getAttribute('data-id'), card: document.querySelector('.tv-card h2').textContent})")
    pg.keyboard.press("ArrowUp"); out["kbd-up"] = pg.evaluate("() => document.activeElement.getAttribute('aria-label')")
    # zoom in twice, screenshot
    pg.click('.tv-n[data-id="einstein"]'); pg.click('button[aria-label="Zoom in"]'); pg.click('button[aria-label="Zoom in"]'); pg.wait_for_timeout(300)
    out["en-zoom"] = info(pg); pg.screenshot(path="/out/time-en-desktop-1366-zoomed.png")
    # scrubber keyboard
    pg.focus('.tv-win'); pg.keyboard.press("Home"); pg.wait_for_timeout(100); out["scrub"] = pg.get_attribute('.tv-win', 'aria-valuetext')
    # list view
    pg.click('.tv-tab[data-view="list"]'); pg.wait_for_timeout(150); out["list"] = pg.evaluate("() => ({hidden: document.getElementById('tv').hidden, items: document.querySelectorAll('.tv-list .tv-m').length})")
    pg.screenshot(path="/out/time-en-desktop-1366-list.png")
    out["en-errors"] = e
    # reload with hash: selection survives
    pg2, e2 = page(1366, 900); pg2.goto(B + "/en" + P + "#at=mendel&z=1"); pg2.wait_for_timeout(500)
    out["restore"] = pg2.evaluate("() => document.querySelector('.tv-card h2') && document.querySelector('.tv-card h2').textContent")
    # desktop fa
    pg, e = page(1366, 900); pg.goto(B + "/fa" + P); pg.wait_for_timeout(900); pg.click('.tv-n[data-id="tusi"]'); pg.wait_for_timeout(200)
    out["fa-desktop"] = info(pg); out["fa-errors"] = e; pg.screenshot(path="/out/time-fa-desktop-1366.png")
    # phone en, fa
    pg, e = page(375, 800, dpr=2, touch=True); pg.goto(B + "/en" + P); pg.wait_for_timeout(700)
    out["en-phone"] = info(pg); pg.evaluate("() => document.getElementById('tv').scrollIntoView()"); pg.screenshot(path="/out/time-en-phone-375.png")
    pg.evaluate("() => { const s = document.querySelector('.tv-scroll'); s.scrollLeft = s.scrollWidth * 0.62; }"); pg.wait_for_timeout(200)
    pg.screenshot(path="/out/time-en-phone-375-later.png")
    pg.evaluate("() => { const s = document.querySelector('.tv-scroll'); s.scrollLeft = s.scrollWidth; }"); pg.wait_for_timeout(200)
    pg.screenshot(path="/out/time-en-phone-375-today.png")
    pg.goto(B + "/en" + P + "#at=semmelweis"); pg.reload(); pg.wait_for_timeout(600); pg.evaluate("() => document.querySelector('.tv-stage').scrollIntoView()")
    pg.screenshot(path="/out/time-en-phone-375-selected.png", full_page=False)
    out["en-phone-errors"] = e
    pg, e = page(375, 800, dpr=2, touch=True); pg.goto(B + "/fa" + P + "#at=ibn-sina"); pg.wait_for_timeout(900)
    out["fa-phone"] = info(pg); pg.evaluate("() => document.getElementById('tv').scrollIntoView()"); pg.screenshot(path="/out/time-fa-phone-375.png")
    pg.screenshot(path="/out/time-fa-phone-375-full.png", full_page=True)
    # stress: 4000 made-up dots
    pg, e = page(1366, 900); pg.goto(B + "/en" + P + "?stress=4000"); pg.wait_for_timeout(1200)
    out["stress"] = info(pg); out["stress-errors"] = e; pg.screenshot(path="/out/time-stress-4000-desktop.png")
    t = pg.evaluate("() => { const t0 = performance.now(); for (let i = 0; i < 5; i++) document.querySelector('button[aria-label=\"Zoom in\"]').click(); return performance.now() - t0; }")
    pg.wait_for_timeout(400); out["stress-zoom5"] = dict(info(pg), ms=round(t)); pg.screenshot(path="/out/time-stress-4000-zoomed.png")
    # no script: the list is the page
    c = br.new_context(viewport={"width": 1366, "height": 900}, java_script_enabled=False); pg = c.new_page(); pg.goto(B + "/en" + P); pg.wait_for_timeout(300)
    out["noscript"] = {"items": pg.locator('.tv-list .tv-m').count(), "view_visible": pg.locator('#tv').is_visible()}
    br.close()
print(json.dumps(out, indent=1, ensure_ascii=False))
