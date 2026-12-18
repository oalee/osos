from playwright.sync_api import sync_playwright
B="file:///out/docs/design/mocks-journeys/journeys.html"
jobs=[("?screen=door&lang=en",1366,900,"door-en-1366.png"),("?screen=door&lang=fa&sheet=1",375,800,"door-fa-375.png"),
("?screen=form&lang=fa",375,800,"form-fa-375.png"),("?screen=status&lang=fa",375,800,"status-fa-375.png"),("?screen=inbox&lang=en",1366,768,"inbox-en-1366.png")]
with sync_playwright() as p:
    b=p.chromium.launch()
    for u,w,h,o in jobs:
        c=b.new_context(viewport={"width":w,"height":h}); pg=c.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        pg.goto(B+u); pg.wait_for_timeout(400)
        print(o,pg.evaluate("[document.documentElement.scrollWidth,document.documentElement.scrollHeight]"),errs)
        pg.screenshot(path="/out/docs/design/mocks-journeys/"+o,full_page=True); c.close()
    b.close()
