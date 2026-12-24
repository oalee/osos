"""375px offline editor rehearsal. Run python3 -B tests/open_step1_browser.py."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

from test_open_step1 import Opening, FID, PAGE, ROOT, REASON, DECLINE, soup
from test_journey_fix import BASE, proposals

SCRATCH = ROOT.parent / "osos-scratch-openstep1"
SRC = ROOT / "editor/src"


def bundle():
    # Mount the production copy bar and both dialogs. Only the surrounding
    # editor, persistence and transport are replaced by the fixture.
    main = (SRC / "main.js").read_text()

    def section(start, end):
        return main[main.index(start):main.index(end, main.index(start))]

    code = """
import {wordParts} from './prose-diff.mjs';
import {ui, lang} from './i18n.js';
import {sentenceResults, sentenceReview} from './sentence-review.mjs';
import {decisionForm, spec as decision} from './decision.mjs';
import writerWords from '../writer.yml';
const words = writerWords[lang];
const S = window.fixture, th = id => S.threads[id];
const flushSave = async () => true, workSlug = () => null, showResume = () => {};
const throwCopy = () => {}, setThreads = () => {}, adopt = () => {};
// Capture the JSON sent by api(). Playwright turns raw undefined fields into Python None.
const fetch = async (path, {body}) => {
  if (body) window.posted = {path, body: JSON.parse(body)};
  return {ok: true, json: async () => body ? S.response : S.status};
};
""" + "".join([
        section("const $ = ", "const S = "),
        section("const PHONE = ", "/** J7:"),
        section("const opening = ", "async function decide("),
        section("const AFFECT_WORDS =", "const paperParams"),
        section("const isPlain =", "/** An invited reviewer"),
        section("function updateProposeUi()", "function updateError("),
        section("const WAITING =", "/** After sending:"),
        section("async function returnProposal(", "// ---- presence"),
        section("function composer(", "function btn("),
        section("function wordMarks(", "function plainChanges("),
        section("function myByline()", "function setName("),
        section("const statusUrl =", "async function proposalPage("),
    ]) + "updateProposeUi();"
    modules = Path(os.environ.get("NODE_PATH", ROOT / "editor/node_modules"))
    return subprocess.check_output([modules / ".bin/esbuild", "--bundle", "--format=iife",
                                    "--loader:.yml=json"], cwd=SRC, input=code, text=True)


def shell(state):
    return ('<!doctype html><html lang="en" dir="ltr"><meta name="viewport" content="width=device-width">'
            '<style>' + (SRC / "style.css").read_text() + '</style><body><div id="app">'
            '<span id="copy-nav"></span><header id="top"><button id="btn-propose"></button><button id="btn-changes"></button></header>'
            '<div id="copybar"></div></div><div id="modal-root"></div><div id="toast"></div>'
            '<script>window.fixture=' + json.dumps(state).replace("<", "\\u003c") + '</script></body></html>')


def rehearse(interact):
    case = Opening()
    case.setUp()
    try:
        f = case.fixture
        ticket = f.submit("green")["id"]
        f.moderate(ticket)
        form = soup(f.owner.send(PAGE)[2]).select_one('[name="revision"]')
        case.assertEqual(f.owner.send(PAGE, dict(action="return", reason=REASON, revision=form["value"]))[0], 303)
        # Simulate the saved revision before opening the real send form.
        draft = "A red bird.\n\nAnother small bird."
        f.f.head = "red"
        units = proposals.units(BASE, draft, str, "paper.md")
        f.store._copy_units = lambda *a: (units, [("paper.md", BASE, draft, 0)])
        def copy():
            return dict(id="Mine/paper.md", copy=dict(label="Copy by Brook", of="First"),
                        me=dict(account="brook", name="Brook", features=f.f.flags,
                                proposals=dict(slug="first", kind="paper", copy_only=True)),
                        threads={}, reading=dict(id="Mine/paper.md", href="/en/papers/first/"),
                        status=f.store.copy_status(f.user, "Copy by Brook"), response=dict(number=1, slug="first"))
        post = interact("resend", copy())
        case.assertEqual(post["path"], "api/copy")
        case.assertNotIn("fixes", post["body"])
        status, _, text = f.writer.send("/api/copy", post["body"], prefix="/edit", editor=True)
        case.assertEqual(status, 200, text)
        result = json.loads(text)
        case.assertEqual((result["id"], result["sent"], result["number"]), (ticket, 2, 1))
        post = interact("decline", dict(id=FID, me=dict(name="Birch", features=f.f.flags),
                                       threads=f.f.threads[FID], presence=[], response=dict(undo=True)))
        case.assertEqual(post["path"], "api/changedecide")
        case.assertEqual(post["body"]["reason"], DECLINE)
        status, _, text = f.owner.send("/api/changedecide", post["body"], prefix="/edit", editor=True)
        case.assertEqual(status, 200, text)
        interact("receipt", copy())
    finally:
        case.doCleanups()


def run(browser, code):
    def interact(action, state):
        page = browser.new_page(viewport=dict(width=375, height=812), has_touch=True)
        page.route("**/*", lambda route: route.abort())
        page.set_default_timeout(5000)
        page.set_content(shell(state))
        page.add_script_tag(content=code)
        try:
            if action == "decline":
                page.tap("#btn-changes")
                form = page.locator(".chpara form.decision").first
                form.locator("select").select_option(label="Decline")
                form.locator("textarea").fill(DECLINE)
                form.locator("button").tap()
                page.wait_for_function("window.posted && window.posted.body.status === 'rejected'")
                page.get_by_role("button", name="Close", exact=True).tap()
            else:
                assert "Your copy of First" in page.inner_text("#copybar")
                assert page.get_attribute("#reading-back", "href") == "/en/papers/first/"
                if action == "receipt":
                    page.wait_for_selector("#cpstate summary")
                    text = page.inner_text("#cpstate summary")
                    assert "Accepted 0 · Not accepted 1 · Sent, waiting 1" in text and DECLINE in text
                    return
                page.wait_for_function("document.querySelector('#btn-propose')?.textContent === 'Send round 2'")
                page.tap("#btn-propose")
                page.fill("#fr-summary", "Correct the colour")
                page.tap("#fr-wording")
                page.tap("#fr-send")
            page.wait_for_function("window.posted && !document.querySelector('.modal')")
            return page.evaluate("window.posted")
        finally:
            page.close()
    rehearse(interact)


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    code = bundle()
    created = not SCRATCH.exists()
    SCRATCH.mkdir(exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            os.environ["TMPDIR"] = tmp
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                run(browser, code)
                browser.close()
    finally:
        if created:
            SCRATCH.rmdir()
    print("PASS 375px resend, decline and receipt")
