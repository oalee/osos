"""Offline checks for a scratch public build. Run with Playwright and the HTML root."""
from pathlib import Path
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def exercise(page, lang):
    base = f"https://lists.test/{lang}/"
    fa = lang == "fa"
    page.set_default_timeout(4000)
    page.goto(base + "problems/")
    assert page.locator("main .root:visible").count() == 4
    assert page.locator(".roots .suggestions > a:visible").count() == 4
    page.locator(".roots summary").first.click()
    assert page.locator(".roots details a:visible").count()
    search = page.locator(".list-filters input[type=search]")
    kind = page.locator(".list-filters select[name=kind]")
    search.fill("آموزگار شخصی" if fa else "personal teacher")
    target = f'/{lang}/ideas/i-073/'
    assert page.locator(f'[data-results] h3 a[href="{target}"]').is_visible()
    kind.select_option("problem")
    assert not page.locator('[data-results] [data-kind=idea]').count()
    search.fill("zzzzz")
    assert page.locator("main [role=status]").inner_text()
    assert not page.locator("main article:visible").count()
    page.goto(base + "ideas/")
    page.wait_for_url(base + "problems/?kind=idea")
    assert kind.input_value() == "idea"
    assert not page.locator("main .root:visible").count()
    assert page.locator("[data-results] article").count() == 12
    assert not page.locator("[data-results] h2 a").count()
    page.locator(".list-pages button").last.click()
    assert "page=2" in page.url
    page.go_back()
    assert "page=2" not in page.url
    page.locator("[name=group]").check()
    assert page.locator("[data-results] h2 a").count()
    page.reload()
    assert page.locator("[name=group]").is_checked()
    assert not page.locator("[data-results] .listing-grid:empty").count()
    page.locator(".list-filters select[name=state]").select_option(index=1)
    assert page.locator("[data-results] article").count()
    page.goto(base + "ideas/?q=teacher")
    page.wait_for_url(base + "problems/?kind=idea&q=teacher")
    page.goto(base + "ideas/?project=osos")
    page.wait_for_url("**/ideas/browse/all/**")
    page.goto(base + "projects/")
    assert page.locator("main .root").count() == 0
    assert page.locator("[data-results] article").count() == 12
    assert page.locator("[data-results] article").first.locator("bdi").inner_text()
    search.fill("مدنی" if fa else "civic technology")
    assert page.locator(f'[data-results] a[href="/{lang}/projects/open-science-civic-tech/"]').count()
    page.locator("nav.research-tabs a").last.click()
    assert page.url == base + "papers/"
    assert page.locator('.research-tabs [aria-current]').get_attribute("href") == f"/{lang}/papers/"
    assert page.locator(".rp-row").count() >= 3
    page.locator("nav.research-tabs a").first.click()
    assert page.url == base + "projects/"
    page.goto(base + "learn/")
    assert page.locator(f'main a[href^="/{lang}/problems/"]').count() == 1
    page.goto(base + "people/")
    if fa:
        assert page.locator("#members").is_visible() and page.locator("#science").is_visible()
        assert page.locator("#members").bounding_box()["y"] < page.locator("#science").bounding_box()["y"]
    else:
        headings = page.locator(".people-one h2")
        assert headings.all_text_contents() == ["People active here", "People of science (history)"]
        page.locator('input[value=history]').check()
        page.locator('.people-one a[href*="/people/maintainer/"]').wait_for(state="detached")
        headings.first.wait_for()
        assert headings.all_text_contents() == ["People of science (history)"]
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def main(root):
    def offline(route):
        url = urlsplit(route.request.url)
        path = (root / url.path.lstrip("/")).resolve()
        if path.is_dir():
            path = path / "index.html"
        if url.hostname == "lists.test" and path.is_relative_to(root) and path.is_file():
            route.fulfill(path=path)
        else:
            route.fulfill(status=404, body="")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        for width in (390, 1366):
            errors = []
            page = browser.new_page(viewport={"width": width, "height": 844}, color_scheme="light")
            page.route("**/*", offline)
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            for lang in ("en", "fa"):
                exercise(page, lang)
                assert not errors, errors
                print(width, lang, "OK")
            page.close()
        browser.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
