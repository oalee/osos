"""Offline Chromium rehearsal. Run python3 -B tests/open_step4_browser.py.

Use the same account, paper and browser actions as e2e_journey.sh step4.
Route all traffic to the memory fixtures instead of starting any services.
"""
from contextlib import ExitStack
from html import escape
from http.cookies import SimpleCookie
import json
import os
import sys
import tempfile
from unittest.mock import patch
from urllib.parse import parse_qsl, urlsplit

import e2e_journey as walk
from test_open_step4 import (FORM_TYPE, NOTE, NOTE_FORM, ROOT, SECRET, STATUS,
                             Ordinary, PaperQueue, decisions, e2e, inbox, pilot, request, status_page)

ORIGIN = "https://test.invalid"
ASSETS = {"/" + name: ROOT / "shell" / name for name in ("topbar.css", "look.css", "papers.css", "paper-bar.css")}
ASSETS.update({"/en/_app/" + name: ROOT / "shell" / name for name in ("paper.js", "papers.js", "paper-versions.css")})
ASSETS["/assets/receipt.js"] = ROOT / "shell/receipt.js"
ASSETS.update({"/" + name: ROOT / name for name in ("assets/vazirmatn.css", "assets/fonts/Vazirmatn-Variable.woff2")})
TYPES = {".css": "text/css", ".js": "application/javascript", ".woff2": "font/woff2"}


def trace(req, reason, step=4):
    source = req.redirected_from
    via = f" from {source.method} {source.url}" if source else ""
    print(f"Step {step} {reason}: {req.method} {req.url}{via}", file=sys.stderr, flush=True)


def participant(stack, browser, width, theme, respond, *, step=4, redirects=("/account/",), json_api=False):
    context = browser.new_context(viewport=dict(width=width, height=812 if width == 375 else 900),
                                  is_mobile=width == 375, has_touch=width == 375, color_scheme=theme,
                                  service_workers="block")
    stack.callback(context.close)
    context.set_default_timeout(10000)
    context.on("requestfailed", lambda req: trace(req, req.failure, step))

    def serve(route):
        req = route.request
        if not req.url.startswith(ORIGIN + "/") or req.method not in ("GET", "POST"):
            trace(req, "blocked", step)
            return route.abort()
        url = urlsplit(req.url)
        path = url.path + ("?" + url.query if url.query else "")
        if req.method == "GET" and url.path in ASSETS:
            asset = ASSETS[url.path]
            return route.fulfill(content_type=TYPES[asset.suffix], body=asset.read_bytes())
        if req.method == "POST":
            assert req.all_headers().get("origin") == ORIGIN
            if json_api and url.path.startswith("/edit/api/"):
                assert req.headers.get("x-osos-editor") == "1"
                assert req.headers["content-type"].startswith("application/json")
            else:
                assert req.headers["content-type"].startswith(FORM_TYPE)
        status, headers, body = respond(path, req)
        if status == 404 and not headers:
            trace(req, "unrouted", step)
        # Playwright's header dictionary cannot carry repeated Set-Cookie fields.
        # Apply the fixture's Secure, HttpOnly host cookies to this context only.
        if hasattr(headers, "get_all"):
            for value in headers.get_all("Set-Cookie", []):
                for name, item in SimpleCookie(value).items():
                    assert item["secure"] and item["httponly"] and item["path"] == "/"
                    if item["max-age"] == "0":
                        context.clear_cookies(name=name)
                    else:
                        context.add_cookies([dict(name=name, value=item.value, url=ORIGIN + "/",
                                                  httpOnly=True, secure=True, sameSite="Lax")])
        outgoing = {k: v for k, v in headers.items() if k.lower() not in ("set-cookie", "content-length")}
        # Chromium follows HTTP redirects outside Playwright's route handler.
        # Start a new browser GET to the real Location with the cookies just set.
        if 300 <= status < 400:
            target = outgoing.pop("Location", "")
            assert status == 303 and req.is_navigation_request() and target.startswith(redirects), (
                req.method, req.url, status, target)
            status = 200
            outgoing["Content-Type"] = "text/html; charset=utf-8"
            body = f'<!doctype html><meta http-equiv="refresh" content="0;url={escape(target)}">'
        route.fulfill(status=status, headers=outgoing, body=body)

    context.route("**/*", serve)
    return context.new_page()


def editor(f, path, req):
    client = pilot.Browser(f.handler)
    client.jar.update({k: v.value for k, v in SimpleCookie(req.all_headers().get("cookie", "")).items()})
    prefix = "/edit" if path.startswith("/edit/") else ""
    if prefix and path.startswith("/edit/api/") and req.headers.get("content-type", "").startswith("application/json"):
        return client.send(path.removeprefix(prefix), req.post_data_json, prefix=prefix, editor=True)
    form = dict(parse_qsl(req.post_data, keep_blank_values=True)) if req.method == "POST" else None
    return client.send(path.removeprefix(prefix), form, prefix=prefix)


def check(page, width):
    assert page.evaluate("innerWidth") == width
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url


def members(browser, width, theme):
    with ExitStack() as stack:
        case = e2e.Journey()
        stack.callback(case.doCleanups)
        f = case.fixture("step4")
        stack.enter_context(patch.object(walk, "ORIGIN", ORIGIN))
        stack.enter_context(patch.object(pilot.privacy_scan, "words", return_value=["fixtureblocked"]))
        words = json.loads((ROOT / "editor/writer.yml").read_text())
        bar = (ROOT / "shell/paper-bar.js").read_text().replace("/*WRITER_WORDS*/null", json.dumps(words))

        def stage(text, version):
            f.version = f.store.review_papers[walk.LABEL]["released_version"] = version
            f.article = walk.public_page(theme, text, pilot=True)
            assert all(value not in f.article for value in (walk.REPORT, walk.RETRACT, walk.SOURCE, walk.FID))

        def respond(path, req):
            if path == "/bar.js":
                return 200, {"Content-Type": "application/javascript"}, bar
            if path == walk.READ:
                return 200, {"Content-Type": "text/html; charset=utf-8"}, f.article
            if path == f"/api/papers/{walk.SLUG}/activity.json":
                return 200, {"Content-Type": "application/json"}, json.dumps(
                    dict(version=dict(number=f.version), slug=walk.SLUG, tab_urls=dict(read=walk.READ),
                         propose_url="/edit/#paper=" + walk.SLUG))
            if (path.startswith(("/account/", "/api/me", "/edit/api/"))
                    or path == "/edit" + walk.READ + "changes/?count=1"):
                return editor(f, path, req)
            return 404, {}, ""

        def capture(page, name):
            check(page, width)
            if name == "withdrawn":
                row = json.loads(f.queue)
                assert not set(row).intersection(("text", "quote", "source", "ai_model", "credit"))
            if name == "accepted-receipt":
                assert f.db.execute("SELECT kind,state,payload FROM intake").fetchall() == [
                    ("error", "recorded", "{}")] * 2

        stage(walk.PAPER, 2)
        walk.error_journey(lambda: participant(stack, browser, width, theme, respond), capture, stage)


def paper_queue(browser, width, theme):
    """Separate reader_reports form and receipt store."""
    with ExitStack() as stack:
        case = PaperQueue()
        stack.callback(case.doCleanups)
        case.setUp()
        page = participant(stack, browser, width, theme, lambda path, req:
                           editor(case.f, path, req) if path.startswith("/edit/api/reader-reports/") else (404, {}, ""))
        page.goto(ORIGIN + "/edit/api/reader-reports/form")
        page.fill("[name=problem]", SECRET)
        page.locator("form button").click()
        code = page.input_value("#code")
        check(page, width)
        (key, row), = case.api(suffix="/inbox", browser=case.f.author_browser)
        assert row["problem"] == SECRET and case.api() == {"errors": []}
        case.api(dict(receipt=key, action="decline", text="Already checked"), browser=case.f.author_browser,
                 suffix="/inbox")
        page.locator("#lookup button").click()
        assert "Already checked" in page.inner_text("article")
        assert code not in page.url and SECRET not in page.content()
        check(page, width)


def ordinary(browser, width, theme):
    def respond(path, req):
        if path not in (NOTE_FORM, NOTE, STATUS):
            return 404, {}, ""
        status, data = request(path, req.post_data_buffer, content_type=FORM_TYPE)
        return status, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}, data

    with ExitStack() as stack:
        case = Ordinary()
        stack.callback(case.doCleanups)
        case.setUp()
        page = participant(stack, browser, width, theme, respond)

        def send(named=False):
            page.goto(ORIGIN + NOTE_FORM)
            assert page.inner_text("blockquote") == "First year."
            page.fill("textarea[name=text]", SECRET)
            if named:
                page.check("[name=credit][value=pen]")
                page.fill("[name=pen]", "Ash")
            check(page, width)
            page.locator("form:has(textarea) button").click()
            code = page.input_value("#code")
            assert code and code not in page.url and SECRET not in page.content()
            assert not page.evaluate("localStorage.getItem('osos.receipt')")
            check(page, width)
            return code

        def lookup(code):
            page.fill("#code", code)
            page.locator("#lookup button").click()
            assert code not in page.url and SECRET not in page.content()
            check(page, width)

        case.settings["journeys"] = case.box.flags["journeys"] = False
        code = send()
        case.settings["paused_until"] = "2099-01-01"
        page.locator("button[value=confirm]").click()
        page.locator("button[value=withdraw]").click()
        assert not case.box.rows
        assert status_page.words()["en"]["status"]["withdrawn"] in page.inner_text("body")
        lookup(code)
        assert status_page.words()["en"]["status"]["unknown"] in page.inner_text("body")
        del case.settings["paused_until"]
        case.settings["journeys"] = case.box.flags["journeys"] = True

        code = send()
        case.decide("decline", reason="off-record", note="First decision")
        lookup(code)
        page.fill("article [name=text]", "Please check the year")
        page.locator("article button").click()
        assert not decisions.present(case.box.store, inbox.AUTHOR)["waiting"]
        case.decide("opinion", inbox.MAINT, note="Second decision")
        lookup(code)
        assert all(text in page.inner_text("article") for text in ("First decision", "Second decision"))

        code = send(named=True)
        case.decide("accept", note="Year corrected")
        lookup(code)
        page.fill("article [name=text]", "Ash")
        page.locator("article button").click()
        case.decide("remove", note=walk.READ)
        lookup(code)
        assert "Name removed" in page.inner_text("article") and "Ash" not in page.inner_text("article")


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    scratch = ROOT.parent / "osos-scratch-step4-rehearse"
    created = not scratch.exists()
    scratch.mkdir(exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=scratch) as tmp, patch.dict(os.environ, TMPDIR=tmp):
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                try:
                    for width in (375, 1366):
                        for theme in ("light", "dark"):
                            for run in (members, paper_queue, ordinary):
                                run(browser, width, theme)
                                print("PASS", width, theme, run.__name__, flush=True)
                finally:
                    browser.close()
    finally:
        if created:
            scratch.rmdir()
