"""Find an open need, compare browser and account follows, and check intake."""
from functools import cache
import json
from pathlib import Path
import subprocess
import sys

from walk import CONFIG, FLAGS, button, configure, feed, public, run
from problem_pages import DETAIL, INDEX, TOPIC


@cache
def pages():
    script = Path(__file__).with_name("problem_pages.py")
    return json.loads(subprocess.check_output([sys.executable, "-B", str(script)]))


def fixture(stack):
    html, record = pages()
    case = feed.step.Members()
    stack.callback(case.doCleanups)
    case.setUp()
    configure(case.x)
    case.x.data["items"] = [record]
    if not CONFIG.get("follow_release_api"):
        case.x.store.cfg.pop("follow_release_api")
    return case, html


def exercise(w):
    from playwright.sync_api import expect
    case, html = fixture(w.stack)
    page = w.page(case.reader, lambda path, req: public(case.x, html, path, req))
    w.open(page, INDEX, "Browse Problems")
    w.click(page.locator(f'main a[href="{TOPIC}"]'), "Choose Hard to check")
    expect(page.locator(".problem-projects")).to_contain_text("Explaining propaganda")
    w.click(page.locator('.prail a[href="#proposals"]'), "Look for ideas under Proposals")
    w.click(page.locator(".ai-suggestions summary"), "Inspect AI suggestions")
    expect(page.locator("#proposals .pk-list a").first).to_be_visible()
    w.click(page.locator('.prail a[href="#results"]'), "Find related projects")
    w.click(page.locator("#results .project-cards summary"), "Inspect help needed")
    expect(page.locator("#results")).to_contain_text("Help needed")
    w.click(page.locator(f'#problem a[href="{DETAIL}"]'), "Choose the narrower replication problem",
            "The broad topic has no browser Follow menu.")
    w.click(page.locator('.actions a[href="#needs"]'), "Check what help is open")
    expect(page.locator("#needs")).to_contain_text("By invitation")
    expect(page.locator(".actions")).to_contain_text("Report an error in the Open science paper")
    w.click(page.locator(".actions details summary"), "Inspect Follow and the public feed")
    expect(page.locator('.actions a[href$="results-that-do-not-replicate.atom"]')).to_be_visible()
    w.click(button(page, "Follow in this browser"), "Follow on this device",
            "Browser follows are separate from the signed-in account.")
    expect(button(page, "Stop following in this browser")).to_be_visible()
    expect(page.locator(".follow-note a")).to_have_attribute("href", "/en/problems/browse/all/?tab=following")
    w.capture(page, "follow")
    page.reload()
    w.step("Reload to check persistence")
    w.click(page.locator(".actions details summary"), "Reopen browser Follow")
    expect(page.locator("[data-follow]")).to_have_attribute("aria-pressed", "true")
    w.click(page.locator('.prail a[href="#proposals"]'), "Check whether an idea can be submitted")
    expect(page.locator("#proposals")).to_contain_text("can’t send a proposal")
    assert not FLAGS["project_join"]
    w.capture(page, "ideas")
    w.click(page.locator(".ob-account summary"), "Open the account menu")
    w.click(page.locator(f'.ob-account a[href="{feed.BASE}"]'), "Check account Following")
    if CONFIG.get("follow_release_api"):
        expect(page.locator(".following")).to_contain_text("Following (0)")
        assert not feed.account_export(page)["followed_pages"]
    else:
        expect(page.locator("h1")).to_contain_text("Following is temporarily unavailable")
        expect(page.get_by_role("link", name="Your account")).to_be_visible()
        w.step("Find the recovery link", "The switch is on but no release catalogue is configured.")
    w.capture(page, "account")


if __name__ == "__main__":
    run("contributor", exercise)
