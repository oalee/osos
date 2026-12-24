"""Offline checks and captures. Run python3 -B tests/pw_landing.py HTML_ROOT OUTPUT."""
from itertools import product
from pathlib import Path
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def run(root, out):
    out.mkdir(parents=True, exist_ok=True)
    origin = "https://preview.invalid"

    def serve(route):
        url = urlsplit(route.request.url)
        path = (root / url.path.lstrip("/")).resolve()
        if path.is_dir():
            path = (path / "index.html").resolve()
        if url.hostname == "preview.invalid" and path.is_relative_to(root) and path.is_file():
            route.fulfill(path=path)
        else:
            route.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for lang in ("en", "fa"):
            page = browser.new_page(locale=lang, service_workers="block", reduced_motion="reduce")
            page.route("**/*", serve)
            page.goto(origin + "/")
            page.wait_for_url(origin + f"/{lang}/")
            page.locator("main.next").wait_for()
            page.evaluate("localStorage.setItem('osos-lang', document.documentElement.lang === 'en' ? 'fa' : 'en')")
            page.goto(origin + "/?test=1#check")
            page.wait_for_url(origin + ("/fa/" if lang == "en" else "/en/") + "?test=1#check")
            page.evaluate("localStorage.clear()")
            if lang == "en":
                page.goto(origin + "/en/landing-next/")
                page.wait_for_url(origin + "/en/")
            for width, theme in product((375, 390, 1366), ("light", "dark")):
                page.set_viewport_size({"width": width, "height": 812 if width < 600 else 768})
                page.emulate_media(color_scheme=theme)
                page.goto(origin + f"/{lang}/")
                page.wait_for_selector("#osos-bar")
                page.evaluate("document.fonts.ready")
                assert page.locator("html").get_attribute("data-theme") == theme
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.locator(".revision").is_hidden()
                assert page.locator(".steps blockquote:visible").count() == 5
                assert page.locator(".next").evaluate("el => !el.getAnimations({subtree:true}).length")
                assert page.locator(".next").evaluate("""el => [...el.querySelectorAll('li,a,h1,h2,h3,blockquote')]
                    .every(item => item.scrollWidth <= item.clientWidth + 1)""")
                if lang == "fa":
                    assert page.evaluate("document.fonts.check('16px Vazirmatn')")
                name = f"{lang}-{width}-{theme}.png"
                # Put the fixed phone dock at the foot of the full-page capture.
                # All interaction and geometry checks use its normal fixed position.
                page.screenshot(full_page=True, path=out / name, style=".ob-dock { position: static !important }")
                print(name)
                page.locator(".hero .try").focus()
                page.evaluate("window.fragmentReady = false; addEventListener('hashchange', () => window.fragmentReady = true, {once:true})")
                page.keyboard.press("Enter")
                page.wait_for_url(origin + f"/{lang}/#check")
                page.wait_for_function("window.fragmentReady")
                assert page.locator("#check").evaluate("e => e === document.activeElement")
                page.keyboard.press("Tab")
                assert page.locator(".steps a").first.evaluate("e => e === document.activeElement")

            page.emulate_media(reduced_motion="no-preference")
            paper = page.locator(".revision")
            for n in (1, 2, 3, 4, 5, 4, 3, 2, 1):
                step = page.locator(".steps li").nth(n - 1)
                step.evaluate("el => el.scrollIntoView({block:'center'})")
                page.wait_for_selector(f'#check[data-step="{n}"]', timeout=2000)
                assert (paper.bounding_box()["x"] > step.bounding_box()["x"]) == (lang == "fa")
                assert paper.locator("del").is_visible() == (n <= 3)
                assert paper.locator("ins").is_visible() == (n >= 3)
                box = paper.bounding_box()
                assert box["y"] >= 0 and box["y"] + box["height"] <= 768, box
            page.emulate_media(reduced_motion="reduce")
            paper.wait_for(state="hidden")
            page.locator("#video").click()
            page.wait_for_url(origin + f"/{lang}/video/osos-pilot-layman/")
            assert page.locator("video").evaluate("v => v.controls && v.paused && !v.autoplay")
            assert page.locator(f'video track[srclang="{lang}"]').count()
            page.close()
            plain = browser.new_page(java_script_enabled=False, service_workers="block")
            plain.route("**/*", serve)
            plain.goto(origin + f"/{lang}/")
            assert plain.locator(".steps blockquote:visible").count() == 5
            assert plain.locator(".revision").is_hidden()
            assert plain.locator(".levels a#video").is_visible()
            plain.close()
        browser.close()


if __name__ == "__main__":
    run(*[Path(p).resolve() for p in sys.argv[1:]])
