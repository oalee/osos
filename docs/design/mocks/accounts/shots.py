# Screenshots of accounts.html for docs/design/accounts-ux.md. Run inside the osos-pw image with this folder mounted at /out.
from playwright.sync_api import sync_playwright
J=[("bar","en",1366),("bar","fa",375),("join-code","en",1366),("join-name","en",1366),("join-name","fa",375),
("join-key","en",1366),("join-key","fa",375),("join-codes","en",1366),("join-codes","fa",375),("signin","en",1366),("signin","fa",375),
("recover","en",1366),("profile","en",1366),("profile","fa",375),("profile-test","en",1366),("profile-agent","en",1366),("profile-left","en",1366),
("people","en",1366),("people","fa",375),("set-profile","en",1366),("set-profile","fa",375),("set-signin","en",1366),("set-notify","en",1366),
("set-delete","en",1366),("set-delete","fa",375),("you","en",1366),("you","fa",375),("you-author","en",1366)]
with sync_playwright() as p:
    b=p.chromium.launch()
    for s,l,w in J:
        pg=b.new_page(viewport={"width":w,"height":820 if w>500 else 740})
        errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        pg.goto(f"file:///out/accounts.html?s={s}&lang={l}"); pg.add_style_tag(content=".dock{position:static!important}main{padding-bottom:30px!important}"); pg.wait_for_timeout(150)  # the dock is fixed on the real page; static here so a full-page shot hides nothing
        ov=pg.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth")
        pg.screenshot(path=f"/out/{s}-{l}-{w}.png",full_page=True)
        print(s,l,w,"OVERFLOW" if ov else "ok",errs); pg.close()
    b.close()
