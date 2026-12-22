"""Follow a member's private report to a reasoned decision without a release."""
from walk import PAPER, button, paper_fixture, pilot, public, run

ANCHOR = "p-1-5"
REPORT = "Does the design case already show that the proposal works?"
SOURCE = "Section six describes the early implementation."
ANSWER = "The case describes implementation. Section eight proposes a test, with no results yet."


def exercise(w):
    from playwright.sync_api import expect
    f = paper_fixture(w.stack)

    def serve(path, req):
        return public(f, {PAPER: f.article}, path, req)

    reader, author = (w.page(client, serve) for client in (f.reader, f.author_browser))
    w.open(reader, PAPER + "#" + ANCHOR, "Open a shared paragraph as a member")
    menu = reader.locator("#report-" + ANCHOR)
    w.click(menu.locator("summary"), "Open Contribute",
            "The report action is inside the paragraph menu.")
    w.capture(reader, "menu")
    w.click(menu.locator('a[href^="/account/errors/"]'), "Report an error")
    expect(reader.locator("blockquote")).to_contain_text("does not report")
    reader.fill("textarea[name=text]", REPORT)
    reader.fill("input[name=source]", SOURCE)
    w.step("Describe the concern and cite the section. Keep anonymous credit.")
    w.click(button(reader, "Send privately"), "Send privately")
    expect(reader.locator("article")).to_contain_text("Waiting for review")
    receipt = reader.locator('[role=status] strong')
    code = receipt.inner_text()
    assert code and code not in reader.url
    w.capture(reader, "receipt", [receipt])
    w.open(author, pilot.URL, "Author opens Paper error reports in a separate session")
    expect(author.locator("article")).to_contain_text(SOURCE)
    expect(author.locator('[value="accept"]')).to_have_count(0)
    author.locator('form:has([value="decline"]) textarea').fill(ANSWER)
    w.click(button(author, "Decline"), "Author explains why the passage stands")
    expect(author.locator("article")).to_have_count(0)
    w.click(reader.get_by_role("link", name="All my reports"), "Return without entering the receipt",
            "The account already lists the decision. A receipt narrows the list.")
    expect(reader.locator("article")).to_contain_text(ANSWER)
    reader.fill("input[name=code]", code)
    w.click(button(reader, "Check status"), "Check the receipt separately")
    expect(reader.locator("article")).to_contain_text("Declined")
    expect(reader.locator("article")).to_contain_text(ANSWER)
    assert code not in reader.url and ANSWER not in f.article
    w.step("Read the private reason")
    w.capture(reader, "decision")


if __name__ == "__main__":
    run("reader", exercise)
