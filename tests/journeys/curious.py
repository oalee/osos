"""Can reviews be public without an accept or reject verdict?"""
from walk import PAPER, paper_fixture, public, run


def exercise(w):
    from playwright.sync_api import expect
    f = paper_fixture(w.stack)
    page = w.page(f.b, lambda path, req: public(f, {PAPER: f.article}, path, req))
    w.open(page, PAPER, "Open a shared paper without signing in")
    expect(page.locator("#paper-summary")).to_contain_text("question claims")
    w.click(page.locator("#paper-summary").get_by_role("link", name="In short"), "Read the plain claim")
    expect(page.locator("#s-lay-summary")).to_be_in_viewport()
    expect(page.locator("#p-lay-summary-1")).to_contain_text("Nothing here has been tested on real users")
    w.click(page.locator(".rp-contents summary"), "Open Sections")
    w.click(page.locator('.rp-contents a[href="#s-3"]'), "Find What exists today",
            "The plain explanation does not point to the example or citation.")
    example = page.locator("#p-3-12")
    expect(example).to_contain_text("eliminating accept/reject decisions")
    w.click(example.locator('a[href="#ref-12"]').first, "Check the eLife citation")
    expect(page.locator(".citepop")).to_contain_text("Peer review without gatekeeping")
    w.capture(page, "source")
    w.click(page.locator(".citepop button"), "Return to the passage")
    w.click(page.get_by_role("link", name="Limits", exact=True), "Check the limits")
    expect(page.locator("#s-7")).to_be_in_viewport()
    expect(page.locator("#p-7-1")).to_contain_text("conceptual argument")
    w.step("Distinguish a documented example from the untested proposal",
           "A paper-wide caveat cannot tell us how strong each claim is.")
    w.capture(page, "limits")


if __name__ == "__main__":
    run("curious", exercise)
