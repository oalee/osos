"""Can reviews be public without an accept or reject verdict?"""
from urllib.parse import parse_qs, urlsplit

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
    guide = page.locator(".rp-evidence")
    expect(guide).to_contain_text("one user")
    w.capture(page, "claims")
    w.click(guide.locator('a[href="#ref-12"]'), "Check the eLife source")
    expect(page.locator(".citepop")).to_contain_text("Peer review without gatekeeping")
    expect(page.locator(".citepop a").first).to_have_attribute("href", "https://doi.org/10.7554/eLife.83889")
    w.capture(page, "source")
    w.click(page.locator(".citepop button"), "Return to the claim")
    expect(guide.locator('a[href="#ref-12"]')).to_be_focused()
    w.click(guide.locator('a[href="#p-3-12"]'), "Find the exact passage")
    example = page.locator("#p-3-12")
    expect(example).to_be_in_viewport()
    expect(example).to_contain_text("eliminating accept/reject decisions")
    actions = page.locator("#report-p-3-12 .rp-feedback")
    expect(actions).to_contain_text("Sign in first")
    expect(actions).to_have_css("opacity", "1")
    expect(actions.get_by_role("link", name="Open an issue")).to_have_attribute("href", "/account/errors/?paragraph=p-3-12")
    signup = urlsplit(actions.locator("[data-copy]").get_attribute("href"))
    assert signup.path == "/account/" and parse_qs(signup.query)["next"][0].endswith("#p-3-12")
    w.click(guide.get_by_role("link", name="How sure?"), "Check the limits")
    expect(page.locator("#p-7-1")).to_be_in_viewport()
    expect(page.locator("#p-7-1")).to_contain_text("conceptual argument")
    w.step("Distinguish a documented example from the untested proposal")
    w.capture(page, "limits")


if __name__ == "__main__":
    run("curious", exercise)
