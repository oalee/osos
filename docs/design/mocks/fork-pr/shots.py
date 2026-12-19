# Screenshots of forkpr.html for docs/design/fork-and-pr.md. Run inside the osos-pw image with this folder mounted at /out.
from playwright.sync_api import sync_playwright
S=["paper","join","make","copy","propose","proposal","review","update","copies","compare","own","code","code-proposal","foryou"]
J=[(s,"en",1366) for s in S]+[(s,"fa",375) for s in S]+[(s,"en",375) for s in ("paper","copy","proposal","update")]+[(s,"fa",1366) for s in ("proposal","copies","review")]
with sync_playwright() as p:
    b=p.chromium.launch()
    for s,l,w in J:
        pg=b.new_page(viewport={"width":w,"height":820 if w>500 else 740})
        errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        pg.goto(f"file:///out/forkpr.html?s={s}&lang={l}"); pg.add_style_tag(content=".bar{position:static!important}"); pg.wait_for_timeout(150)  # the decision bar is sticky on the real page; static here so a full-page shot hides nothing
        ov=pg.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth")
        small=pg.evaluate("[...document.querySelectorAll('a.btn,.signin')].filter(e=>e.getBoundingClientRect().height<40).length")
        pg.screenshot(path=f"/out/{s}-{l}-{w}.png",full_page=True)
        print(s,l,w,"OVERFLOW" if ov else "ok","small-targets:%d"%small,errs); pg.close()
    b.close()
