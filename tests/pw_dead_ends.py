"""Offline build and Chromium captures. AI draft, not reviewed by a person.

python3 -B tests/pw_dead_ends.py build SCRATCH/html PUBLIC_HTML
python3 -B tests/pw_dead_ends.py check SCRATCH/html SHOTS
Only the generated files are needed in the offline browser container.
"""
from itertools import product
from pathlib import Path
import json
import shutil
import subprocess
import sys
from urllib.parse import urlsplit


def build(root, public):
    import os
    from bs4 import BeautifulSoup
    source = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(source / "tools"))
    import project_pages as pages
    import landing_fixture
    from tools import brand, dead_ends, board_sync
    os.environ["OSOS_PRIVACY_LISTS"] = str(source / "LICENSE-MIT.txt")
    board_sync.privacy_scan.LISTS = [source / "LICENSE-MIT.txt"]
    for path in ("api/doors.json", "api/finances.json", "api/graph-views.json",
                 "assets/vazirmatn.css", "assets/fonts/Vazirmatn-Variable.woff2",
                 "en/_app/shell.css", "en/_app/ds.css"):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(public / path, root / path)
    for name in ("project.css", "roadmap.css", "pcards.css", "project.js", "landing-next.js", "landing-next.css"):
        shutil.copyfile(source / "shell" / name, root / "en/_app" / name)
    for ext in ("css", "js"):
        text = (source / "shell" / ("topbar." + ext)).read_text()
        (root / "assets" / ("osos-topbar." + ext)).write_text(brand.script(text))
    pages.homes(root)
    for lang in ("en", "fa"):
        (root / lang / "index.html").write_text(landing_fixture.home(lang))
        index = BeautifulSoup((root / lang / "dead-ends/index.html").read_text(), "html.parser")
        for a in index.select("article footer a"):
            target = urlsplit(a["href"])
            doc = BeautifulSoup((public / target.path.strip("/") / "index.html").read_text(), "html.parser")
            assert not target.fragment or doc.find(id=target.fragment), target
    for slug in board_sync.public_projects():
        page = BeautifulSoup((root / "en/projects" / slug / "index.html").read_text(), "html.parser")
        assert page.select_one(f'.pw-tabs a[href="/en/dead-ends/?project={slug}"] span').text == str(len(dead_ends.load(slug)))
    subprocess.run([sys.executable, "-B", "tools/inject_topbar.py", str(root)], check=True)
    for file in root.rglob("*.html"):
        file.write_text(brand.markup(file.read_text()))
    # Capture an opt-in editor form from an in-memory account, with no browser session or live requests.
    sys.path.insert(0, str(source / "editor"))
    import test_dead_ends as suite
    fixture = suite.Proposals()
    try:
        fixture.setUp()
        (root / "account").mkdir(exist_ok=True)
        shutil.copyfile(source / "editor/account.css", root / "account/style.css")
        for lang in ("en", "fa"):
            query = "&lang=fa" if lang == "fa" else ""
            form = fixture.get(fixture.member, suite.URL + query)
            (root / "account" / (lang + ".html")).write_text(str(form))
            # The rollout switches remain off in the release. Exercise both opt-ins separately.
            opt = dead_ends.index({"qa": []}, {"qa": "Answers"}, lang, True, True)
            (root / lang / "opt-in.html").write_text(opt)
            row = dict(tried="Test of a shorter title", who="Author", reason="Needs stronger evidence",
                       date="2026-12-24", evidence=[f"/edit/{lang}/papers/sample/changes/1/"], ai_draft=False)
            card = dead_ends.article("qa", "Answers", row, lang, decline=True)
            (root / lang / "sample.json").write_text(json.dumps(dict(records=[dict(project="qa", html=card)])))
    finally:
        fixture.doCleanups()


def check(root, out):
    from playwright.sync_api import sync_playwright
    out.mkdir(parents=True, exist_ok=True)
    origin = "https://preview.invalid"

    def serve(route):
        url = urlsplit(route.request.url)
        path = (root / url.path.lstrip("/")).resolve()
        if url.path == "/account/dead-ends/" and url.query in ("public=en", "public=fa"):
            path = root / url.query[-2:] / "sample.json"
        if path.is_dir():
            path /= "index.html"
        if url.hostname == "preview.invalid" and path.is_relative_to(root) and path.is_file():
            route.fulfill(path=path)
        else:
            route.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for lang, width, theme in product(("en", "fa"), (390, 1366), ("light", "dark")):
            page = browser.new_page(locale=lang, color_scheme=theme, service_workers="block",
                                    reduced_motion="reduce", viewport=dict(width=width, height=844 if width == 390 else 870))
            page.set_default_timeout(5000)
            page.route("**/*", serve)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))

            def shot(name):
                page.evaluate("document.fonts.ready")
                assert not errors, errors
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
                if name != "editor":
                    assert page.locator("html").get_attribute("data-theme") == theme
                page.screenshot(path=out / f"{name}-{lang}-{width}-{theme}.png")

            page.goto(f"{origin}/{lang}/")
            page.wait_for_selector("#osos-bar")
            page.locator(".walls li").last.evaluate("el => el.scrollIntoView({block:'center'})")
            shot("wall")
            page.locator(".walls a").last.click()
            assert page.locator("#entries article:visible").count() == 5
            shot("index")
            page.locator("#next").click()
            assert "page=2" in page.url
            page.locator("#prev").click()
            page.locator("select[name=project]").select_option("video-explanations")
            assert page.locator("#entries article:visible").count() == 2
            q = page.locator("input[name=q]")
            q.fill("seven" if lang == "en" else "هفت")
            assert page.locator("#entries article:visible").count() == 1
            page.evaluate("window.scrollTo(0, 0)")
            shot("filtered")
            q.fill("zzzzz")
            assert page.locator("#none").is_visible()
            page.locator("#dead-ends [type=reset]").click()
            page.wait_for_function("document.querySelectorAll('#entries article:not([hidden])').length===5")
            page.goto(f"{origin}/{lang}/projects/osos/")
            tab = page.locator('.pw-tabs a[href*="dead-ends"]')
            tab.wait_for()
            shot("project")
            tab.click()
            assert page.locator("select[name=project]").input_value() == "osos"
            assert page.locator("#entries article:visible").count() == 5
            page.goto(f"{origin}/{lang}/opt-in.html?project=qa")
            page.wait_for_selector("#entries article")
            assert "Needs stronger evidence" in page.locator("#entries").inner_text()
            q.fill("evidence")
            assert page.locator("#entries article:visible").count() == 1
            url = page.locator("#propose").get_attribute("href")
            assert url == "/account/dead-ends/?project=qa" + ("&lang=fa" if lang == "fa" else "")
            page.goto(f"{origin}/account/{lang}.html")
            page.locator("textarea[name=tried]").wait_for()
            shot("editor")
            page.close()
            print("PASS", lang, width, theme, flush=True)
        browser.close()


if __name__ == "__main__":
    action, root, other = sys.argv[1:]
    {"build": build, "check": check}[action](Path(root).resolve(), Path(other).resolve())
