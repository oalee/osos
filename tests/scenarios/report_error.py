"""A signed-out reader flags a specific paragraph privately. The author sees it in Reader reports."""
from playwright.sync_api import expect


def run(ctx):
    reader = ctx.page()
    reader.goto(ctx.reading)
    reader.click("#p-abstract-1 button.pb-report")
    reader.fill(".pb-dialog textarea", "Check the channel width.")
    with reader.expect_response("**/api/reader-reports") as sent:
        reader.get_by_text("Send privately", exact=True).click()
    assert sent.value.status == 201
    reader.get_by_text("Close", exact=True).click()
    a = ctx.sign("Ola Owner")
    a.click("#btn-reports")
    expect(a.locator(".reader-card")).to_contain_text("Check the channel width.")
    assert a.locator(".reader-card a").get_attribute("href").endswith("#p-abstract-1")
    assert "channel width" not in ctx.f.render()
