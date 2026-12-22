"""Run python3 -B tests/open_step2_browser.py in osos-pw with --network none.

Mount the cached editor dependencies at editor/node_modules or set NODE_PATH.
Use only fixture accounts, handlers and browser contexts. Invitations and
RPR-03 advice run separately, with their two additional switches in memory.
"""
from contextlib import ExitStack
import os
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch

from journey_input import Controls, check_names
import open_step4_browser as routes
from open_step5_browser import HTML, ORIGIN, START, button, fetch, visit
from test_open_step2 import (ACCOUNT, BASE, CONFIRM, FID, INBOX, NOTE, PAGE, REASON, ROOT,
                             SECOND, SUMMARY, WLF, Step2, detail, marks, sent_at, server)

PANEL = "/edit/inbox/"
PROPOSAL = "/edit" + PAGE
API = "/edit" + INBOX
SRC = ROOT / "editor/src"


def bundle():
    """Mount the real inbox, diff, sequential review and numbered-page navigation."""
    main = (SRC / "main.js").read_text()

    def section(start, end):
        return main[main.index(start):main.index(end, main.index(start))]

    code = """
import {forYou} from './inbox.mjs';
import {reviewSession} from './review-session.mjs';
import {wordParts} from './prose-diff.mjs';
import {errorText, lang, ui} from './i18n.js';
""" + section("const $ = ", "const S = ") + section("async function api(", "function toast(") + section(
        "const statusUrl =", "async function proposalPage(") + section("async function fromInbox(", "async function start(") + """
document.documentElement.dataset.theme = matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
forYou({api, el, wordParts, name:'', count:()=>{}, navigate:fromInbox,
        review:(order,host,back)=>reviewSession({order,host,back,api,el,wordParts,ui})}).load(true);
"""
    modules = Path(os.environ.get("NODE_PATH", ROOT / "editor/node_modules")).resolve()
    return subprocess.check_output([modules / ".bin/esbuild", "--bundle", "--format=iife"],
                                   cwd=SRC, input=code, text=True, env=dict(os.environ, NODE_PATH=str(modules)))


def respond(f, script, path, req):
    if req.method == "GET":
        if path == "/en/":
            return 200, HTML, START + "<body></body>"
        if path == PANEL:
            return 200, HTML, START + """<base href="/edit/">
                <link rel="stylesheet" href="src/style.css"><link rel="stylesheet" href="src/inbox.css">
                <body><script src="rehearsal.js"></script>"""
        if path == "/edit/rehearsal.js":
            return 200, {"Content-Type": "application/javascript"}, script
        if path in ("/edit/src/style.css", "/edit/src/inbox.css"):
            return 200, {"Content-Type": "text/css"}, (SRC / Path(path).name).read_bytes()
    if path.startswith(("/account/", "/edit/api/", "/edit/en/papers/")):
        return routes.editor(f, path, req)
    return 404, {}, ""


def session(stack, browser, width, theme, script):
    case = Step2()
    stack.callback(case.doCleanups)
    case.setUp()
    errors = []

    def participant(client):
        page = routes.participant(stack, browser, width, theme,
                                  lambda path, req: respond(case.f, script, path, req),
                                  step=2, redirects=("/account/", PROPOSAL), json_api=True)
        page.context.on("weberror", lambda error: errors.append(str(error.error)))
        if client.jar:
            page.context.add_cookies([dict(name=k, value=v, url=ORIGIN + "/", httpOnly=True,
                                           secure=True, sameSite="Lax") for k, v in client.jar.items() if v])
        return page

    def check(page, stage):
        routes.check(page, width)
        assert not errors, errors
        assert page.evaluate("matchMedia('(prefers-color-scheme: dark)').matches") == (theme == "dark")
        assert "wlf" not in page.content().lower(), stage
        if page.url == ORIGIN + PANEL:
            assert page.evaluate("getComputedStyle(document.documentElement).colorScheme") == theme
            assert page.locator("dialog[open]").evaluate("d => d.scrollWidth <= d.clientWidth"), stage
        check_names(page, stage)

    return case, participant, check


def inspect_inbox(page, path=API, status=200):
    # Account and proposal CSP may prohibit fetch. Keep the same cookies and
    # context routes, without lifting the real pages' restrictions.
    with page.context.new_page() as public:
        visit(public, "/en/")
        return fetch(public, path, status)


def start(page, count):
    from playwright.sync_api import expect
    panel = page.get_by_role("dialog", name="For you")
    expect(panel.locator("section[aria-live=polite]")).to_be_visible()
    Controls(keys=True).activate(button(panel, f"Read proposals one at a time ({count})"))
    host = panel.locator(".fy-review")
    expect(host.locator("h3")).to_be_focused()
    expect(host.locator("h4")).to_have_count(1)
    return host


def decide(page, host, key, value, reason):
    from playwright.sync_api import expect
    page.keyboard.press(key)
    expect(host.get_by_role("combobox", name="Decision")).to_have_value(value)
    why = host.get_by_role("textbox", name="Why? Write at least one sentence.")
    expect(why).to_be_focused()
    why.fill(reason)
    with page.expect_response("**/api/changedecide") as result:
        page.keyboard.press("Control+Enter")
    assert result.value.ok, result.value.status
    return result.value.request.post_data_json


def author(browser, width, theme, script):
    from playwright.sync_api import expect
    with ExitStack() as stack:
        case, participant, check = session(stack, browser, width, theme, script)
        owner, member, guest, other, reviewer = map(participant, (
            case.owner, case.member, case.guest, case.other, case.reviewer))
        guest.goto(ORIGIN + ACCOUNT)
        guest.wait_for_url("**/account/login/**")
        for page in (guest, member, other, reviewer):
            if page != guest:
                visit(page, ACCOUNT)
            assert all(text not in page.content() for text in (SUMMARY, SECOND, case.ticket, case.second))
        visit(owner, ACCOUNT)
        expect(owner.locator("article")).to_have_count(2)
        assert not inspect_inbox(owner)["waiting"]
        check(owner, "first look")
        for i, summary in enumerate((SUMMARY, SECOND)):
            item = owner.locator("article").filter(has_text=summary)
            item.get_by_role("radio", name="Send to the author for review").check()
            with patch.object(server.review, "now", return_value=sent_at(i)):
                button(item, "Confirm decision").click()
                # Wait past the router's intermediate 303 refresh document.
                expect(owner.get_by_role("heading", name="For you · First look")).to_be_visible()
                expect(owner.locator("article")).to_have_count(1 - i)
        case.excluded_papers()
        assert marks.clean(case.f.text[FID]) == BASE
        assert inspect_inbox(guest, status=401) == {"error": "Not signed in"}
        assert inspect_inbox(reviewer, status=404) == {"error": "Not found"}
        assert inspect_inbox(member) == {"waiting": [], "yours": [], "errors": []}
        assert inspect_inbox(member, API + "?count=1") == {"waiting": 0}
        assert [r["summary"] for r in inspect_inbox(other)["waiting"]] == ["Other paper only"]
        for page in (guest, member, other, reviewer):
            reply = inspect_inbox(page, "/edit" + detail(case.ticket), 401 if page == guest else 404)
            assert set(reply) == {"error"} and SUMMARY not in str(reply)
        for page in (guest, member, other):
            visit(page, PROPOSAL, 404)
            assert SUMMARY not in page.content()
        visit(member, PANEL)
        expect(member.get_by_text("Nothing is waiting for you.")).to_be_visible()
        expect(member.locator(".for-you-row, .fy-start")).to_have_count(0)
        check(member, "unrelated member")
        view = inspect_inbox(owner)
        assert not view["errors"] and "WLF" not in str(view) and "Other paper only" not in str(view)
        assert [r["summary"] for r in view["waiting"]] == [SUMMARY, SECOND]
        assert [r["tid"] for r in view["review_order"]] == [case.ticket, case.second]
        assert inspect_inbox(owner, API + "?count=1") == {"waiting": 2}
        assert inspect_inbox(owner, "/edit" + detail(case.ticket, WLF), 403) == {"error": "Paper unavailable"}
        owner.get_by_role("link", name="Review proposals after the first look and choose which edits to accept").click()
        expect(owner.locator(".for-you-row span")).to_have_text([SUMMARY, SECOND])
        check(owner, "author inbox")
        host = start(owner, 2)
        expect(host.locator("h4")).to_have_text(SUMMARY)
        expect(host).not_to_contain_text(SECOND)
        expect(host.locator(".rq-diff ins")).to_have_text("green")
        expect(host.locator(".plabel")).to_have_text(["Current", "Proposed"])
        for name, key in (("Next edit", "N"), ("Skip for now", "S")):
            expect(button(host, name)).to_have_attribute("aria-keyshortcuts", key)
        choice = host.get_by_role("combobox", name="Decision")
        expect(choice).to_have_attribute("aria-keyshortcuts", "A R D")
        expect(button(host, "Save decision")).to_be_visible()
        check(owner, "one at a time")
        owner.keyboard.press("n")
        expect(host.locator(".rq-diff")).to_contain_text("Another small bird.")
        owner.keyboard.press("d")
        expect(choice).to_have_value("decline")
        owner.keyboard.press("Escape")
        expect(choice).to_have_value("")
        expect(choice).to_be_focused()
        host.locator("h3").focus()
        owner.keyboard.press("s")
        expect(host.locator("h4")).to_have_text(SECOND)
        expect(host).not_to_contain_text(SUMMARY)
        expect(host).to_contain_text("Conflict. Accepting adds a paragraph beside the current one.")
        check(owner, "second proposal")
        packet = decide(owner, host, "r", "return", REASON)
        assert packet["proposal"] == case.second and packet["status"] == "returned"
        expect(host).to_contain_text("1 done · 1 skipped · 1 remaining")
        button(host, "Back to the list").click()
        expect(owner.locator(".for-you-row")).to_have_count(1)
        host = start(owner, 1)
        expect(host.locator("h4")).to_have_text(SUMMARY)
        packet = decide(owner, host, "a", "accept", CONFIRM)
        assert packet["proposal"] == case.ticket and packet["status"] == "accepted"
        expect(host.locator(".rq-step")).to_contain_text("1 of 2 open")
        expect(choice).to_have_attribute("aria-keyshortcuts", "A D")
        packet = decide(owner, host, "d", "decline", NOTE)
        assert packet["proposal"] == case.ticket and packet["status"] == "rejected"
        expect(host).to_contain_text("1 done · 0 skipped · 0 remaining")
        button(host, "Back to the list").click()
        expect(owner.get_by_role("heading", name="Nothing waiting for review")).to_be_visible()
        check(owner, "empty queue")
        assert inspect_inbox(owner, API + "?count=1") == {"waiting": 0}
        assert case.f.text[FID] == BASE.replace("blue", "green")
        writer = participant(case.x.writer)
        visit(writer, PROPOSAL)
        expect(writer.locator("main")).to_contain_text("Accepted in part")
        expect(writer.locator("main")).to_contain_text(NOTE)
        expect(writer.locator("main")).not_to_contain_text(REASON)
        check(writer, "sender receipt")


def invited_reviews(browser, width, theme, script):
    from playwright.sync_api import expect
    with ExitStack() as stack:
        case, participant, check = session(stack, browser, width, theme, script)
        case.admit()
        case.excluded_papers()
        case.invitations()
        owner, reviewer, outside, unasked = map(participant, (
            case.owner, case.reviewer, case.x.second, case.unasked))
        assert not inspect_inbox(reviewer)["waiting"]
        visit(owner, PANEL)
        host = start(owner, 2)
        expect(host.locator("h4")).to_have_text(SUMMARY)
        with owner.expect_popup() as popup:
            host.get_by_role("link", name="Read the proposal and advice").click()
        proposal = popup.value
        expect(proposal).to_have_url(ORIGIN + PROPOSAL)
        proposal.get_by_role("combobox", name="Reviewer").select_option(label="Ash")
        button(proposal, "Ask someone to look").click()
        expect(proposal.locator("aside")).to_contain_text("Ash · Waiting")
        check(proposal, "invitation")

        row, = inspect_inbox(reviewer)["waiting"]
        assert (row["tid"], row["state"], row["number"]) == (case.ticket, "asked", 1)
        assert inspect_inbox(reviewer, "/edit" + detail(case.ticket), 404) == {"error": "Not found"}
        assert not inspect_inbox(outside)["waiting"]
        visit(outside, PROPOSAL, 404)
        assert not inspect_inbox(unasked)["waiting"]
        visit(unasked, PROPOSAL)
        expect(unasked.locator("aside [name=summary]")).to_have_count(0)
        visit(reviewer, PANEL)
        expect(reviewer.locator(".for-you-row")).to_have_count(1)
        expect(reviewer.locator(".fy-start")).to_have_count(0)
        check(reviewer, "reviewer inbox")
        reviewer.get_by_role("button", name="Give a second opinion").click()
        expect(reviewer).to_have_url(ORIGIN + PROPOSAL)
        expect(reviewer.locator(".decision button")).to_have_count(0)

        def review(page, verdict, summary):
            aside = page.locator("aside")
            aside.get_by_role("combobox", name="Your review").select_option(label=verdict)
            aside.get_by_role("textbox", name="Summary").fill(summary)
            check(page, "review form")
            button(aside, "Submit review").click()
            article = page.locator(".timeline article").filter(has_text=summary)
            expect(article.locator(".verdict")).to_have_text("Round 1 · " + verdict)
            expect(aside.get_by_role("textbox", name="Summary")).to_have_count(0)

        review(reviewer, "Needs changes", NOTE)
        assert not inspect_inbox(reviewer)["waiting"]
        proposal.reload()
        expect(proposal.locator(".timeline")).to_contain_text(NOTE)
        review(proposal, "Looks right", CONFIRM)
        expect(proposal.locator(".decision")).to_contain_text("1 review says Looks right")
        expect(proposal.locator(".decision")).to_contain_text("1 says Needs changes")
        check(proposal, "recorded reviews")
        case.check_reviews()
        proposal.close()

        # Advice changes the revision. Reopen before exercising the separate
        # author decision, then verify both private verdicts survived it.
        visit(owner, PANEL)
        host = start(owner, 2)
        expect(host.locator("h4")).to_have_text(SUMMARY)
        decide(owner, host, "r", "return", REASON)
        expect(host.locator("h4")).to_have_text(SECOND)
        visit(owner, PROPOSAL)
        expect(owner.locator(".timeline .verdict")).to_have_text(
            ["Round 1 · Needs changes", "Round 1 · Looks right"])
        check(owner, "returned proposal")


def main():
    from playwright.sync_api import sync_playwright
    scratch = ROOT.parent / "osos-scratch-step2-browser"
    created = not scratch.exists()
    scratch.mkdir(exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=scratch) as tmp, patch.dict(os.environ, TMPDIR=tmp):
            script = bundle()
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                try:
                    for width in (375, 1366):
                        for theme in ("light", "dark"):
                            for run in (author, invited_reviews):
                                run(browser, width, theme, script)
                                print("PASS", width, theme, run.__name__, flush=True)
                finally:
                    browser.close()
    finally:
        if created:
            scratch.rmdir()


if __name__ == "__main__":
    main()
