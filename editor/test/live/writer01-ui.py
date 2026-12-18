"""Run via python3 -B editor/test/live/run-workspace2a.py --writer01 on a scratch build."""
import os
from playwright.sync_api import expect, sync_playwright

PAGE = "http://127.0.0.1:8240/en/papers/open-science-civic-tech/"
ANCHOR = "#p-abstract-1"


def redeem(context, key):
    page = context.new_page()
    page.goto(os.environ[key])
    page.wait_for_selector("#file-list .file", state="attached")
    return page


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    phone = browser.new_page(viewport={"width": 375, "height": 740}, has_touch=True, is_mobile=True)
    phone.goto(PAGE)
    menu = phone.locator(ANCHOR + " .pb-suggest")
    expect(menu.locator("a")).to_be_hidden()
    menu.locator("button").tap()
    expect(menu.locator("a")).to_be_visible()
    expect(menu.locator("a")).to_have_attribute("href", "/en/contribute/")

    reviewer = browser.new_context()
    page = redeem(reviewer, "URL1")
    page.click("#welcome button")
    page.goto(PAGE)
    for visit in range(2):
        action = page.locator(ANCHOR + " .pb-suggest a")
        action.focus()
        expect(action).to_have_css("opacity", "1")
        action.click()
        expect(page.locator("#copybar.on")).to_be_visible(timeout=20000)
        expect(page.locator("#mode-switch [data-mode=suggest].on")).to_be_visible()
        target = page.locator("#rich .reading-target")
        expect(target).to_contain_text("Open science is usually described")
        expect(target).to_be_in_viewport()
        if not visit:
            copy_url = page.url
            page.click("#reading-back")
            expect(page).to_have_url(PAGE + ANCHOR)
    assert page.url == copy_url
    page.keyboard.type("In brief, ")
    expect(page.locator("#rich .sg-add").first).to_contain_text("In brief")
    page.click("#cp-send")
    page.fill("#fr-summary", "Introduce the abstract")
    page.check("#fr-wording")
    page.click("#fr-send")
    with reviewer.expect_page() as opened:
        page.click(".proposal-link")
    status = opened.value
    row = status.locator("#proposal-status section")
    expect(row).to_have_attribute("data-state", "open")
    expect(row.locator(".proposal-diff ins").first).to_contain_text("In brief")
    expect(row.locator(".versions > div").first).not_to_contain_text("In brief")
    expect(row.locator(".versions > div").last).to_contain_text("In brief")

    owner = redeem(browser.new_context(), "URL0")
    owner.locator('#file-list .file[data-id="Open science paper/open-science-civic-tech-paper.md"]').evaluate("e => e.click()")
    owner.click("#btn-changes")
    with owner.expect_response("**/api/changedecide"):
        owner.click(".ch-accept")
    status.reload()
    expect(row).to_have_attribute("data-state", "accepted")
    browser.close()
