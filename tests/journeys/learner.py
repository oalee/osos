"""Follow the idea of testing a proposal from plain words to the study design."""
from walk import PAPER, paper_fixture, public, run


def exercise(w):
    from playwright.sync_api import expect
    f = paper_fixture(w.stack)
    page = w.page(f.reader, lambda path, req: public(f, {PAPER: f.article}, path, req))
    w.open(page, PAPER, "Start at the paper's summary")
    w.click(page.locator(".rp-about > summary"), "Open About this paper")
    w.click(page.locator(".rp-more > summary"), "Open Formats and sources",
            "The reading level is two disclosures down.")
    chooser = page.locator(".rp-more select")
    first = page.locator(".rp-more li").first
    chooser.select_option(value="new")
    w.step("Choose New to the subject", "This sorts links. It does not rewrite the paper.")
    expect(first).to_contain_text("Plain summary")
    w.capture(page, "level")
    w.click(first.locator("a"), "Read the plain example")
    expect(page.locator("#s-lay-summary")).to_be_in_viewport()
    expect(page.locator("#p-lay-summary-1")).to_contain_text("how one could test")
    chooser.select_option(value="background")
    w.step("Choose Some background")
    expect(first).to_contain_text("Research questions")
    w.click(first.locator("a"), "Read the research questions")
    expect(page.locator("#research-questions")).to_be_in_viewport()
    expect(page.locator("#research-questions li").first).to_be_visible()
    chooser.select_option(value="expert")
    w.step("Choose Expert")
    expect(first).to_contain_text("Academic text")
    w.click(first.locator("a"), "Return to the academic text")
    w.click(page.locator(".rp-contents summary"), "Open Sections")
    w.click(page.locator('.rp-contents a[href="#s-8"]'), "Find the proposed evaluation",
            "The summary gives no direct link to the study design.")
    expect(page.locator("#s-8")).to_be_in_viewport()
    expect(page.locator("#p-8-3")).to_contain_text("Real texts")
    w.step("Check what the proposed study would use")
    w.capture(page, "research")


if __name__ == "__main__":
    run("learner", exercise)
