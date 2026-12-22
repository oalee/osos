"""Run python3 -B tests/open_step5_browser.py in osos-pw with networking disabled.

Use fresh browser contexts and real HTTP handlers. Step 4's router applies
each host cookie before turning a local navigation 303 into a new GET.
"""
from contextlib import ExitStack
import json
import os
import tempfile
from unittest.mock import patch

import open_step4_browser as routes
from open_step4_browser import ORIGIN
import test_open_step5 as step
from test_open_step5 import BASE, COPIES, DATA, PAPER, PRIVATE, PROBLEM, READ, ROOT, WAIT

MOUNT = "/edit"
SRC = ROOT / "editor/src"
ASSETS = {
    "/topbar.js": ROOT / "shell/topbar.js",
    "/en/_app/record-watch.js": ROOT / "shell/record-watch.js",
    "/edit/src/inbox.mjs": SRC / "inbox.mjs",
    "/edit/src/decision.mjs": SRC / "decision.mjs",
    "/edit/decision.json": ROOT / "editor/decision.json",
    "/edit/src/style.css": SRC / "style.css",
    "/edit/src/inbox.css": SRC / "inbox.css",
}
HTML = {"Content-Type": "text/html; charset=utf-8"}
START = '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'


def inbox_page():
    """Mount the real inbox with the editor's DOM and API helpers, as in Step 3."""
    main = (SRC / "main.js").read_text()
    helpers = (main[main.index("const $ = "):main.index("const S = ")] +
               main[main.index("async function api("):main.index("function toast(")])
    return START + """
    <base href="/edit/"><link rel="stylesheet" href="src/style.css">
    <link rel="stylesheet" href="src/inbox.css"><body><script type="module">
    import {forYou} from './src/inbox.mjs';
    const lang='en', errorText=text=>text;
    """ + helpers + """
    await forYou({api, el, name:'Paper Reader', count:()=>{}}).load(true);
    </script>"""


def respond(f, path, req):
    if req.method == "GET":
        if path in ASSETS:
            asset = ASSETS[path]
            mime = {".mjs": "application/javascript", ".json": "application/json"}.get(
                asset.suffix, routes.TYPES.get(asset.suffix))
            return 200, {"Content-Type": mime}, asset.read_bytes()
        if path == "/edit/inbox/":
            return 200, HTML, inbox_page()
        if path in (PROBLEM, PAPER, "/en/"):
            fragment = ""
            if path == PROBLEM:
                fragment = step.watch.pages.released(path, "problem", str)[1]
            return 200, HTML, (START + '<link rel="stylesheet" href="/topbar.css"><body><main>' +
                               fragment + '</main><script src="/topbar.js"></script>')
    if path.startswith(("/account/", "/edit/api/", MOUNT + PAPER)) or path == "/api/me":
        return routes.editor(f, path, req)
    return 404, {}, ""


def session(stack, browser, width, theme, f):
    errors = []

    def participant(client):
        page = routes.participant(stack, browser, width, theme, lambda path, req: respond(f, path, req),
                                  step=5, redirects=("/account/", MOUNT + COPIES, "/en/"), json_api=True)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        if client.jar:
            page.context.add_cookies([dict(name=k, value=v, url=ORIGIN + "/", httpOnly=True,
                                           secure=True, sameSite="Lax") for k, v in client.jar.items() if v])
        return page

    def check(page):
        routes.check(page, width)
        assert page.evaluate("matchMedia('(prefers-color-scheme: dark)').matches") == (theme == "dark")
        assert not errors, errors

    return participant, check


def visit(page, path, status=200):
    response = page.goto(ORIGIN + path)
    assert response.status == status, (path, response.status)
    if path.startswith(("/edit/", "/account/")) and path != "/edit/inbox/":
        assert "no-store" in response.headers["cache-control"]
    return response


def fetch(page, path, status=200):
    # APIRequestContext bypasses Playwright page routing. Stay in the browser.
    code, cache, text = page.evaluate("""async path => {
      const r = await window.fetch(path, {redirect:'error'}).catch(error => {
        // CSP can reject a request before the Step 4 router sees it.
        throw new Error(`GET ${new URL(path, document.baseURI)} from ${location.href}: ${error}`);
      });
      return [r.status, r.headers.get('Cache-Control'), await r.text()];
    }""", path)
    assert code == status and "no-store" in cache, (path, code)
    return json.loads(text)


def account_export(page):
    # Following has default-src 'none' and no connect-src. Fetch from a public
    # tab in the same context so we keep this member's cookies and Step 4 routes.
    with page.context.new_page() as public:
        visit(public, "/en/")
        return fetch(public, DATA)


def button(page, name):
    return page.get_by_role("button", name=name, exact=True)


def members(browser, width, theme):
    from playwright.sync_api import expect
    with ExitStack() as stack:
        case = step.Members()
        stack.callback(case.doCleanups)
        case.setUp()
        x = case.x
        x.flags.update(following=True, inbox=True)
        participant, check = session(stack, browser, width, theme, x)
        reader, other, guest = map(participant, (case.reader, case.other, case.guest))
        guest.goto(ORIGIN + BASE)
        guest.wait_for_url("**/account/login/**")
        visit(guest, PROBLEM)
        expect(guest.locator(".ob-signin")).to_be_visible()
        fetch(guest, "/edit/api/following?url=" + PROBLEM, 401)
        visit(reader, PROBLEM)
        reader.locator(".ob-account summary").click()
        button(reader, "Follow").click()
        expect(button(reader, "Unfollow")).to_be_visible()
        check(reader)
        reader.locator(f'.ob-account a[href="{BASE}"]').click()
        expect(reader.locator(".following")).to_contain_text("Following (1)")
        assert account_export(reader)["followed_pages"] == [PROBLEM]
        visit(other, BASE)
        expect(other.locator(".following")).to_contain_text("Following (0)")
        assert not account_export(other)["followed_pages"]
        check(other)
        reader.locator(".following").get_by_text("Following (1)", exact=True).click()
        button(reader, "Unfollow Soil").click()
        expect(reader.locator(".following")).to_contain_text("Following (0)")
        check(reader)

        # Follow the other four kinds using the script-free catalogue.
        reader.locator(".following").get_by_text("Discover", exact=True).click()
        targets = (("People", "Fern"), ("Projects", "First project"),
                   ("Papers", "Paper title"), ("Ideas", "Garden"))
        for category, title in targets:
            reader.locator(".following").get_by_text(category, exact=True).click()
            button(reader, "Follow " + title).click()
            expect(button(reader, "Unfollow " + title)).to_be_visible()
            check(reader)
        reader.locator(".following").get_by_text("Updates", exact=True).click()
        expect(reader.locator(".update")).to_have_count(5)
        for label in ("Error reported", "New version · 2", "Change accepted · Fern", "Garden"):
            expect(reader.locator(".following")).to_contain_text(label)
        reader.locator(".following").get_by_text("Following (4)", exact=True).click()
        for removed, (_, title) in enumerate(targets, 1):
            button(reader, "Unfollow " + title).click()
            expect(reader.locator(".following")).to_contain_text(f"Following ({4 - removed})")
        assert not account_export(reader)["followed_pages"]

        x.flags["record_watch"] = True
        x.advance()
        visit(reader, BASE)
        expect(reader.locator(".update")).to_have_count(1)
        expect(reader.locator(".update")).to_contain_text("New version · 7")
        assert x.position()[0] == 4
        check(reader)
        visit(other, PROBLEM)
        other.locator(".ob-account summary").click()
        button(other, "Follow").click()
        expect(button(other, "Unfollow")).to_be_visible()
        assert fetch(other, DATA)["record_watch"][PROBLEM]["version"] == 7
        assert x.position()[0] == 4
        reader.bring_to_front()
        reader.locator(".update a").click()
        strip = reader.get_by_role("region", name="Since you last looked")
        expect(strip).to_contain_text("v4 → v7")
        expect(strip).to_contain_text("Linden")
        strip.get_by_text("See changes").click()
        expect(reader.locator("#record-history details[open]")).to_have_count(3)
        check(reader)
        button(reader, "Mark as seen").click()
        expect(strip).to_contain_text("Marked as seen")
        assert x.position()[0] == 7
        reader.reload()
        expect(reader.locator(".ob-account summary")).to_be_visible()
        expect(reader.locator("[data-record-version]")).to_be_hidden()
        visit(reader, "/account/delete/")
        reader.fill('[name="name"]', step.READER["name"])
        reader.fill('[name="current"]', step.PASSWORD)
        button(reader, "Delete account").click()
        reader.wait_for_url(ORIGIN + "/en/")
        expect(reader.locator(".ob-signin")).to_be_visible()
        assert x.position() is None
        assert fetch(other, DATA)["followed_pages"] == [PROBLEM]
        check(reader)


def inbox_updates(browser, width, theme):
    from playwright.sync_api import expect
    with ExitStack() as stack:
        case = step.Members()
        stack.callback(case.doCleanups)
        case.setUp()
        x = case.x
        # The older inbox control is a separate pilot. The top bar prefers
        # /api/following when both are enabled.
        x.flags.update(inbox=True, follow_inbox=True)
        participant, check = session(stack, browser, width, theme, x)
        reader, other = map(participant, (case.reader, case.other))
        visit(reader, PROBLEM)
        reader.locator(".ob-account summary").click()
        button(reader, "Follow in For you").click()
        expect(button(reader, "Unfollow")).to_be_visible()
        check(reader)
        row = x.data["items"][0]
        row["title"] = "Revised soil"
        visit(other, "/edit/inbox/")
        expect(button(other, "Following (0)")).to_be_visible()
        visit(reader, "/edit/inbox/")
        button(reader, "Following (1)").click()
        check(reader)
        button(reader, "Item updated · Revised soil").click()
        reader.wait_for_url(ORIGIN + PROBLEM)
        assert not fetch(reader, "/edit/api/inbox")["following"]
        row["title"] = "New revision"
        assert len(fetch(reader, "/edit/api/inbox")["following"]) == 1
        x.data["items"].remove(row)
        visit(reader, "/edit/inbox/")
        button(reader, "Following (0)").click()
        assert "New revision" not in reader.content()
        check(reader)
        x.data["items"].append(row)
        visit(reader, PROBLEM)
        reader.locator(".ob-account summary").click()
        button(reader, "Unfollow").click()
        expect(button(reader, "Follow in For you")).to_be_visible()
        assert not fetch(reader, DATA)["following"]
        check(reader)


def snapshots(browser, width, theme, *, drill):
    from playwright.sync_api import expect
    with ExitStack() as stack:
        case = step.Visibility()
        stack.callback(case.doCleanups)
        case.setUp()
        f = case.f
        participant, check = session(stack, browser, width, theme, f)
        visitor, writer, author = map(participant, (f.b, f.writer, f.editor))
        # The script-free copy pages deliberately block fetch via CSP.
        # Check the reader's projections from the original paper throughout.
        paper = participant(f.b)
        visit(paper, PAPER)

        def waiting(n):
            assert fetch(paper, MOUNT + WAIT) == {"waiting": n}

        def absent():
            visit(visitor, MOUNT + READ, 404)
            visit(visitor, MOUNT + READ + "compare/?view=whole", 404)
            visit(visitor, MOUNT + step.journey.PAGE, 404)
            visit(visitor, MOUNT + COPIES)
            assert "Brook" not in visitor.content()
            assert fetch(paper, MOUNT + COPIES + "?view=family")["count"] == 0
            waiting(0)
            check(visitor)

        waiting(0)
        f.threads[step.journey.FID] = {"legacy": dict(kind="change", status="open")}
        waiting(0)
        f.threads[step.journey.FID].clear()
        case.admit()
        waiting(0)
        f.flags["public_copies"] = True
        absent()
        visit(writer, MOUNT + COPIES + "make/")
        expect(writer.locator('[value="private"]')).to_be_checked()
        writer.check('[value="held"]')
        button(writer, "Save choice").click()
        expect(writer.locator("main")).to_contain_text("Waiting for a first look")
        check(writer)
        absent()
        f.head = "later"
        visit(author, MOUNT + COPIES + "look/")
        assert "green bird" in author.inner_text("article") and PRIVATE not in author.content()
        check(author)
        button(author, "Pass for public reading").click()
        expect(author.locator("main h1")).to_have_text("Waiting for a first look")
        expect(author.locator("article")).to_have_count(0)
        waiting(1)
        visit(visitor, MOUNT + COPIES + "?view=open")
        expect(visitor.locator("article")).to_contain_text("Brook")
        check(visitor)
        visitor.locator('article a[href="copy/brook/"]').click()
        expect(visitor.locator("main")).to_contain_text("green bird")
        assert PRIVATE not in visitor.content()
        visitor.get_by_text("Compare with the original", exact=True).click()
        expect(visitor.locator("ins").first).to_be_visible()
        assert PRIVATE not in visitor.content()
        check(visitor)
        if drill:
            moderator = participant(case.moderator)
            visitor.get_by_text("Report this contribution", exact=True).click()
            visitor.select_option('[name="code"]', step.safety.NAMES)
            visitor.fill('[name="note"]', step.REPORT_NOTE)
            button(visitor, "Send privately").click()
            expect(visitor.locator("h1")).to_have_text("Report sent privately")
            check(visitor)
            absent()
            visit(moderator, step.safety.QUEUE)
            expect(moderator.locator("article")).to_contain_text("Hidden pending review")
            moderator.select_option('select[name="op"]', "hide")
            moderator.select_option('select[name="reason"]', step.safety.NAMES)
            check(moderator)
            button(moderator, "Record decision").click()
            expect(moderator.locator("article h2")).to_contain_text("Removed")
            f.flags["moderation"] = False
        else:
            visit(writer, MOUNT + COPIES + "make/")
            expect(writer.locator("main")).to_contain_text("Public save")
            writer.check('[value="private"]')
            button(writer, "Save choice").click()
            expect(writer.locator("main p strong")).to_have_text("Only you")
        absent()
        visit(participant(f.b), MOUNT + READ, 404)
        visit(writer, MOUNT + COPIES + "make/compare/?view=whole")
        expect(writer.locator("main")).to_contain_text(PRIVATE)
        check(writer)


def main():
    from playwright.sync_api import sync_playwright
    scratch = ROOT.parent / "osos-scratch-step5-rehearse"
    created = not scratch.exists()
    scratch.mkdir(exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=scratch) as tmp, patch.dict(os.environ, TMPDIR=tmp):
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                try:
                    for width in (375, 1366):
                        for theme in ("light", "dark"):
                            for run in (members, inbox_updates):
                                run(browser, width, theme)
                                print("PASS", width, theme, run.__name__, flush=True)
                            # Rehearse emergency removal before the consenting pilot.
                            for drill in (True, False):
                                snapshots(browser, width, theme, drill=drill)
                                print("PASS", width, theme, "takedown" if drill else "withdrawal", flush=True)
                finally:
                    browser.close()
    finally:
        if created:
            scratch.rmdir()


if __name__ == "__main__":
    main()
