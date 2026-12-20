"""Offline timeline checks. Add --browser for osos-pw (no pulls or network)."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest
from urllib.parse import urlsplit


def fixtures():
    from tools import time_view
    d = time_view.load()
    assert not time_view.check(d)
    return {lang: time_view.page(d, lang) for lang in time_view.LANGS}


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


class Timeline(unittest.TestCase):
    def test_views(self):
        for lang, page in fixtures().items():
            with self.subTest(lang=lang):
                self.assertIn('name="robots" content="noindex"', page)
                self.assertIn('class="tv-view" id="tv" hidden', page)
                self.assertIn('class="tv-stage" dir="ltr"', page)
                self.assertIn('class="tv-list" id="list" aria-labelledby=', page)
                self.assertIn('class="tv-era tv-todaylist"', page)
                self.assertNotIn(str(ROOT), page)
                data = json.loads(re.search('id="tv-data">(.*?)</script>', page)[1])
                self.assertEqual(len(data["lanes"]), 6)
                self.assertGreaterEqual(len(data["nodes"]), 53)
                locations = [page.index(f'id="m-{n["id"]}"') for n in data["nodes"]]
                self.assertEqual(locations, sorted(locations))
                self.assertEqual(page.count('class="tv-rel"'), len({
                    link[key] for link in data["links"] for key in ("f", "t")}))
                if lang == "fa":
                    self.assertIn('lang="fa" dir="rtl"', page)
                    self.assertIn('۱۸۰۰', data["nodes"][0]["w"])
                subprocess.run([os.environ.get("NODE", "node"), ROOT / "tests/time_view.cjs"],
                               input=json.dumps({"data": data}), text=True, check=True)


CHECK = """() => {
    const labels = [...document.querySelectorAll('.tv-n, .tv-year, .tv-lname')]
    const stage = document.querySelector('.tv-stage').getBoundingClientRect()
    const errors = []
    for (const [i, e] of labels.entries()) {
        const a = e.getBoundingClientRect()
        if (e.matches('.tv-n') && (a.width < 43.9 || a.height < 44 || e.tabIndex !== 0))
            errors.push('small or unreachable ' + e.textContent)
        if (a.left < stage.left - .1 || a.right > stage.right + .1 ||
            [...(e.matches('.tv-n') ? e.querySelectorAll('.tv-lb, .tv-lb *') : [e])]
              .some(n => n.scrollWidth > n.clientWidth + 1))
            errors.push('clipped ' + e.textContent)
        for (const other of labels.slice(i + 1)) {
            const b = other.getBoundingClientRect()
            if (a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom)
                errors.push(e.textContent + ' overlaps ' + other.textContent)
        }
    }
    return errors
}"""


def browser_suite(files):
    from playwright.sync_api import sync_playwright

    def local(route):
        url = urlsplit(route.request.url)
        if url.hostname == "fixture.invalid" and url.path in files:
            mime, text = files[url.path]
            route.fulfill(body=base64.b64decode(text), content_type=mime)
        else:
            route.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        review = "(" + Path(__file__).with_name("time_view_browser.js").read_text() + ")"
        for lang in ("en", "fa"):
            url = f"https://fixture.invalid/{lang}/science-through-time/"
            for width in (320, 375, 390, 768, 1024, 1366, 1920):
                phone = width <= 768
                page = browser.new_page(viewport={"width": width, "height": 812 if phone else 900},
                                        has_touch=phone, reduced_motion="reduce",
                                        color_scheme="dark" if width in (375, 1366) else "light")
                page.route("**/*", local)
                failures = []
                page.on("pageerror", lambda exc: failures.append(str(exc)))
                page.goto(url)
                page.evaluate("document.fonts.ready")
                if width in (390, 1366):
                    page.evaluate(review, False)
                    page.goto(url)
                    page.reload()
                    page.evaluate("document.fonts.ready")
                nodes = page.locator(".tv-n")
                assert nodes.count() == 6
                assert page.locator(".tv-edges .tv-e").count() == 1
                assert page.locator(".tv-n[aria-current=true]").count() == 1
                assert not page.evaluate(CHECK)
                if Path("/shots").is_dir():
                    page.screenshot(path=f"/shots/{lang}-{width}.png")
                page.locator(".tv-stage").focus()
                for i in range(nodes.count()):
                    page.keyboard.press("Tab")
                    assert nodes.nth(i).evaluate("e => e === document.activeElement")
                page.keyboard.press("ArrowLeft")
                page.keyboard.press("Enter")
                assert page.locator(".tv-card").is_visible()
                assert not page.evaluate(CHECK)
                page.keyboard.press("Escape")
                assert page.locator(".tv-n:focus").count()
                page.locator('.tv-subject').select_option('earth')
                assert page.locator(".tv-stage.single").count()
                assert not page.evaluate(CHECK)
                page.locator(".tv-stage").focus()
                page.keyboard.press("+")
                page.keyboard.press("ArrowRight")
                previous = page.url
                assert all(k in previous for k in ("subject=earth", "z=2", "x="))
                page.reload()
                assert page.url == previous
                assert not page.evaluate(CHECK)
                page.locator(".tv-stage").press("-")
                assert "z=" not in page.url
                page.goto(url + "#at=wegener")
                page.wait_for_selector(".tv-n.rel")
                assert page.locator(".tv-edges .tv-e-accepted_later").count()
                assert not page.evaluate(CHECK)
                assert (page.locator(".tv-card").evaluate("e => getComputedStyle(e).position") == "fixed") == phone
                page.locator(".tv-cbar .x").click()
                if phone:
                    nodes.first.tap()
                    assert page.locator(".tv-card").is_visible()
                    page.locator(".tv-cbar .x").tap()
                page.locator(".tv-tool.wide").click()
                stage = page.locator(".tv-stage")
                stage.scroll_into_view_if_needed()
                rect = stage.bounding_box()
                x, y = rect["x"] + rect["width"] * .6, rect["y"] + 15
                slider = page.locator(".tv-win")
                if phone:
                    page.touchscreen.tap(x, y)
                    page.touchscreen.tap(x, y)
                else:
                    page.mouse.dblclick(x, y)
                page.wait_for_function("document.querySelector('.tv-win').style.width === '50%'")
                page.locator(".tv-tool.wide").click()
                stage.scroll_into_view_if_needed()
                rect = stage.bounding_box()
                x, y = rect["x"] + rect["width"] * .6, rect["y"] + 15
                if phone:
                    cdp = page.context.new_cdp_session(page)

                    def touch(kind, points):
                        cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [
                            {"x": px, "y": y, "id": i} for i, px in enumerate(points)]})

                    touch("touchStart", [x-25, x+25])
                    for delta in range(30, 66, 5):
                        touch("touchMove", [x-delta, x+delta])
                    touch("touchEnd", [])
                    page.wait_for_function("parseFloat(document.querySelector('.tv-win').style.width) < 90")
                    before = slider.evaluate("e => e.style.left")
                    touch("touchStart", [x])
                    touch("touchMove", [x-30])
                    touch("touchEnd", [])
                else:
                    page.mouse.move(x, y)
                    stage.focus()
                    page.mouse.wheel(0, -180)
                    page.wait_for_function("parseFloat(document.querySelector('.tv-win').style.width) < 90")
                    before = slider.evaluate("e => e.style.left")
                    page.mouse.down()
                    page.mouse.move(x-60, y, steps=4)
                    page.mouse.up()
                page.wait_for_function("old => document.querySelector('.tv-win').style.left !== old", arg=before)
                assert not page.evaluate(CHECK)
                page.goto(url + "?stress=4000")
                page.wait_for_selector(".tv-stress")
                if width in (390, 1366):
                    page.evaluate(review, True)
                    page.locator(".tv-tool.wide").click()
                page.locator(".tv-stage").focus()
                assert not page.evaluate(CHECK)
                ms, peak = page.evaluate("""async () => {
                    let peak = 0
                    const t0 = performance.now()
                    const stage = document.querySelector('.tv-stage')
                    for (let i=0; i<60; i++) {
                        stage.dispatchEvent(new WheelEvent('wheel', {clientX:innerWidth*.7, deltaY:i<30?-25:25}))
                        await new Promise(requestAnimationFrame)
                        peak = Math.max(peak, stage.querySelectorAll('.tv-n').length)
                    }
                    return [performance.now()-t0, peak]
                }""")
                assert ms < 2500 and peak < 100, (ms, peak)
                assert not page.evaluate(CHECK)
                assert not failures, failures
                print(lang, width, round(ms), "ms for 60 frames", peak, "peak buttons")
                page.close()
        browser.close()


def docker_check():
    # Send only public fixtures over stdin. No host tree, service or HTTP listener.
    files = {}

    def add(url, mime, content):
        files[url] = (mime, base64.b64encode(content).decode())

    for lang, page in fixtures().items():
        add(f"/{lang}/science-through-time/", "text/html;charset=utf-8", page.encode())
    for name in ("time-explorer.js", "timeview.js", "timeview.css", "shell.css", "topbar.js", "topbar.css"):
        url = "/assets/osos-" + name if name.startswith("topbar") else "/en/_app/" + name
        add(url, "text/css" if name.endswith(".css") else "application/javascript",
            (ROOT / "shell" / name).read_bytes())
    for name in ("vazirmatn.css", "fonts/Vazirmatn-Variable.woff2"):
        add("/assets/" + name, "text/css" if name.endswith(".css") else "font/woff2",
            (ROOT / "assets" / name).read_bytes())
    args = ["docker", "run", "--rm", "-i", "--network=none", "--pull=never",
            "-v", f"{Path(__file__).resolve()}:/test.py:ro",
            "-v", f"{ROOT / 'tests/time_view_browser.js'}:/time_view_browser.js:ro"]
    if os.environ.get("TIME_SHOTS"):
        args += ["-v", os.environ["TIME_SHOTS"] + ":/shots"]
    subprocess.run(args + ["osos-pw", "python3", "-B", "/test.py", "--inside"],
                   input=json.dumps(files), text=True, check=True)


if __name__ == "__main__":
    if "--inside" in sys.argv:
        browser_suite(json.load(sys.stdin))
    elif "--browser" in sys.argv:
        docker_check()
    else:
        unittest.main()
