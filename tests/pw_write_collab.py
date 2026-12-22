"""Two independent Chromium sessions. Only the local River fixture can be opened.

From the committed checkout with cached osos-pw and editor/node_modules
(or NODE_PATH pointing to that cache), run offline with a fresh scratch root:

    export TMPDIR=/home/al/claude/osos-scratch-pwfix
    mkdir -p "$TMPDIR"
    bash tests/scenarios/docker.sh --case write-collab

The runner mounts scratch storage and runs this case by default too.
Inside the prepared image, run python3 -B tests/pw_write_collab.py.
"""
import os
import re
from pathlib import Path
import tempfile
import time

import pw_collab_journey as journey


def drive(pw, fixture, origin):
    from playwright.sync_api import expect
    expect.set_options(timeout=20000)
    browsers = []
    errors = []

    def sign(name, width, theme):
        browser = pw.chromium.launch()
        browsers.append(browser)
        page = browser.new_page(viewport=dict(width=width, height=820), color_scheme=theme,
                                has_touch=width == 375)
        page.context.route("**/*", lambda route: route.continue_()
                           if route.request.url.startswith(origin + "/") else route.abort())
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(origin + "/i/" + journey.invite(name, "author"))
        expect(page.locator("#live-ind")).to_have_text("Live")
        expect(page.get_by_role("textbox", name="Rich text")).to_be_visible()
        return page

    def expect_selection(page, word):
        # wait_for_function uses eval, blocked by the editor CSP.
        deadline = time.monotonic() + 30
        while True:
            selected = page.evaluate("getSelection().toString()")
            if selected == word:
                return
            if time.monotonic() >= deadline:
                raise AssertionError(f"Expected selection {word!r}, got {selected!r}")
            time.sleep(0.05)

    def select(page, word):
        expect(page.locator("#rich .ProseMirror")).to_contain_text(word)
        page.locator("#rich .ProseMirror").evaluate("""(root, word) => {
          root.focus();
          const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
          while (walker.nextNode()) {
            const node = walker.currentNode, i = node.data.indexOf(word);
            if (i < 0) continue;
            getSelection().setBaseAndExtent(node, i, node, i + word.length);
            document.dispatchEvent(new Event('selectionchange'));
            return;
          }
          throw Error('Missing fixture word');
        }""", word)
        expect_selection(page, word)

    def drawer(page):
        opener = page.locator(".review-list-open")
        opener.focus()
        page.keyboard.press("Enter")
        panel = page.get_by_role("dialog", name="Review", exact=True)
        expect(panel).to_be_visible()
        expect(panel.get_by_role("button", name="Close")).to_be_focused()
        return panel

    try:
        desktop = sign("Ola Owner", 1366, "light")
        phone = sign("Ari Writer", 375, "dark")
        for page in [desktop, phone]:
            for theme in ("light", "dark"):
                page.evaluate("theme => document.documentElement.dataset.theme = theme", theme)
                panel = drawer(page)
                assert panel.evaluate("el => el.scrollWidth <= el.clientWidth")
                expect(page.get_by_role("dialog")).to_have_count(1)
                expect(panel.locator("#review-rule")).to_contain_text("Public posts wait for a person")
                close = panel.get_by_role("button", name="Close", exact=True)
                def check_close():
                    assert close.evaluate("""button => {
                        const r = button.getBoundingClientRect();
                        return r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight &&
                          r.height >= 44 && r.width >= 44 &&
                          document.elementFromPoint(r.right - 4, r.top + r.height / 2) === button;
                    }""")
                check_close()
                threads = panel.get_by_role("tab", name="Threads", exact=True)
                suggestions = panel.get_by_role("tab", name="Suggestions", exact=True)
                page.keyboard.press("Tab")
                expect(threads).to_be_focused()
                draft = panel.get_by_label("Write to everyone in this document")
                draft.fill("Keep this draft")
                threads.focus()
                for key, tab in [("ArrowRight", suggestions), ("Home", threads),
                                 ("End", suggestions), ("ArrowLeft", threads)]:
                    page.keyboard.press(key)
                    expect(tab).to_be_focused()
                    expect(tab).to_have_attribute("aria-selected", "true")
                    pane = panel.get_by_role("tabpanel")
                    expect(pane).to_have_accessible_name(tab.inner_text())
                    assert pane.evaluate("el => el.scrollWidth <= el.clientWidth")
                    check_close()
                expect(draft).to_have_value("Keep this draft")
                draft.fill("")
                page.keyboard.press("Escape")
                expect(page.locator(".review-list-open")).to_be_focused()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.locator(".review-list-open").evaluate("el => el.getBoundingClientRect().right <= innerWidth")
        select(phone, "narrow channel")
        expect(desktop.locator(".rich-caret .flag")).to_have_text("Ari Writer")
        expect(desktop.locator(".rich-selection").first).to_be_visible()
        expect(desktop.locator("#people")).to_have_accessible_name(re.compile(r"(?=.*Ola Owner)(?=.*Ari Writer)"))
        panel = journey.discussion(phone)
        expect(panel.locator("blockquote").first).to_have_text("narrow channel")
        panel.get_by_label("Start a thread").fill("Check the width.")
        journey.discussion_action(phone, panel, "Send comment")
        expect(panel.locator("article")).to_contain_text("Check the width.")
        panel.get_by_text("Close", exact=True).click()
        expect(desktop.locator(".thread-quote")).to_have_text("narrow channel")
        select(desktop, "Water")
        desktop.keyboard.press("ArrowLeft")
        desktop.keyboard.type("Today ")
        desktop.keyboard.press("Control+s")
        expect(phone.locator("#rich")).to_contain_text("Today Water")
        expect(desktop.locator("#status-text")).to_contain_text("All changes saved")
        fixture.store.flush()
        drawer(desktop).get_by_text("Jump to text", exact=True).click()
        expect_selection(desktop, "narrow channel")
        drawer(desktop).get_by_text("Open thread", exact=True).click()
        thread = desktop.get_by_role("dialog", name="Review", exact=True)
        thread.get_by_label("Reply", exact=True).fill("Measured twice.")
        journey.discussion_action(desktop, thread, "Reply")
        expect(thread.locator("article")).to_contain_text("Measured twice.")
        thread.get_by_text("Close", exact=True).click()
        drawer(phone).get_by_text("Open thread", exact=True).click()
        thread = phone.get_by_role("dialog", name="Review", exact=True)
        expect(thread.locator("article")).to_contain_text("Measured twice.")
        journey.discussion_action(phone, thread, "Resolve")
        expect(thread.locator("article")).to_contain_text("Resolved")
        thread.get_by_text("Close", exact=True).click()
        expect(phone.locator(".thread-quote")).to_have_count(0)
        desktop.locator("#mode-switch [data-mode=suggest]").click()
        for word, replacement, accept in [("depth", "height", False), ("bridge", "weir", True)]:
            select(desktop, word)
            desktop.keyboard.type(replacement)
            desktop.keyboard.press("Control+s")
            expect(phone.locator(".sg-add")).to_have_text(replacement)
            desktop.locator("#rich-margin .explain").click()
            dialog = desktop.get_by_role("dialog", name="Reason for this suggestion")
            dialog.locator("textarea").fill("Match the field notes.")
            dialog.get_by_role("button", name="OK").click()
            phone.locator(".review-open").tap()
            expect(phone.get_by_role("tab", name="Suggestions", exact=True)).to_have_attribute("aria-selected", "true")
            card = phone.locator("#sheet .card.suggest")
            expect(card).to_contain_text("Ola Owner")
            expect(card).to_contain_text("Match the field notes.")
            assert card.evaluate("el => el.getBoundingClientRect().right <= innerWidth")
            form = card.locator("form.decision")
            choice = form.get_by_role("combobox")
            expect(choice.locator("option")).to_have_text(["Choose a decision", "Accept", "Decline"])
            choice.select_option(label="Accept" if accept else "Decline")
            choice.focus()
            phone.keyboard.press("Tab")
            why = form.get_by_label("Why? Write at least one sentence.")
            expect(why).to_be_focused()
            why.fill("Matches the notes." if accept else "Depth was recorded.")
            phone.keyboard.press("Tab")
            expect(form.get_by_role("button", name="Save decision")).to_be_focused()
            phone.keyboard.press("Enter")
            expect(phone.locator("#toast.show")).to_contain_text("Accepted" if accept else "Not accepted")
            expect(desktop.locator(".sg-add")).to_have_count(0)
            expect(desktop.locator("#rich")).to_contain_text(replacement if accept else word)
            expect(phone.locator("#status-text")).to_contain_text("All changes saved")
            phone.locator("#sheet-close").tap()
        fixture.store.flush()
        phone.locator("#btn-more").tap()
        phone.locator(".modal.more").get_by_text("History", exact=True).click()
        phone.locator(".compare-open").tap()
        expect(phone.get_by_label("Before", exact=True)).to_be_focused()
        phone.get_by_label("Before", exact=True).select_option(index=2)
        expect(phone.locator(".plainchanges")).to_contain_text("weir")
        assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth")
        phone.close()
        expect(desktop.locator(".rich-caret")).to_have_count(0)
        assert not errors, errors
    finally:
        for browser in browsers:
            browser.close()


def run():
    scratch = Path(os.environ["TMPDIR"]).resolve()
    if scratch.name not in {"osos-scratch-wordstidy", "osos-scratch-writecollab", "osos-scratch-review-panel", "osos-scratch-pwfix"} or not scratch.is_dir():
        raise RuntimeError("Set TMPDIR to a dedicated WORDS-TIDY, PW-FIX, WRITE-COLLAB or REVIEW-PANEL scratch directory.")
    with tempfile.TemporaryDirectory(dir=scratch) as root:
        fixture = journey.Fixture(Path(root))
        fixture.store.cfg["features"] = dict(rich_carets=True, paragraph_comments=True)
        journey.browser(fixture, drive)


if __name__ == "__main__":
    run()
