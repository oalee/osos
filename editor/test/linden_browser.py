"""Offline regression journey. Requires Playwright Chromium and editor dependencies (or NODE_PATH)."""
import os
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

editor = Path(__file__).resolve().parents[1]
modules = Path(os.environ.get("NODE_PATH", editor / "node_modules")).resolve()
name = "Dana Reviewer"
copy = "Copy by Old Alias"
sent = []
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    build = Path(tmp)
    subprocess.run([modules / ".bin/esbuild", editor / "src/main.js", "--bundle",
                    f"--outfile={build}/app.js", "--loader:.woff2=file",
                    "--loader:.woff=file", "--loader:.ttf=file"], check=True)
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 375, "height": 812}, is_mobile=True,
                            has_touch=True, timezone_id="America/New_York", locale="en-US")
    page.set_default_timeout(4000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def fixture(route):
        path = urlsplit(route.request.url).path.split("/")[-1]
        if not path:
            return route.fulfill(path=editor / "static/index.html")
        if path in ("app.js", "app.css"):
            return route.fulfill(path=build / path)
        if path == "copy" and route.request.method == "POST":
            sent.append(route.request.post_data_json)
            return route.fulfill(json={})
        files = [dict(id=root + "/paper.md", root=root, path="paper.md", title="Example")
                 for root in ("Paper", copy)]
        active = files[in_copy]
        data = {
            "me": dict(name=name, role="reviewer", guest=False, id="reviewer", start=active["id"],
                       proposals=dict(kind="paper", of="Paper", doc="paper.md", copy=copy)),
            "files": dict(files=files),
            "file": dict(id=active["id"], text="First paragraph.\n\nSecond paragraph.\n",
                         me_name=name, version="1", threads=[], git=True,
                         last=dict(author="Editor", date="2026-12-18T20:12:00+01:00"),
                         copy=dict(label=copy, of="Paper") if in_copy else None),
            "copy": dict(changes=[dict(key="a", n=1, before="Old", after="New")], outstanding=["a"]),
        }
        route.fulfill(json=data.get(path, {}))

    page.route("**/*", fixture)
    in_copy = False
    page.goto("https://fixture.invalid/edit/")
    page.tap("#welcome button")
    page.evaluate("localStorage.setItem('osos-editor-tip', '1')")
    page.reload()
    expect(page.locator("#tip")).to_be_visible()
    expect(page.locator("#tip")).to_contain_text("You are " + name)
    expect(page.locator("#status-text")).to_contain_text("2:12 PM EST")
    page.locator("#rich .ProseMirror p").nth(1).tap()
    page.get_by_role("button", name="Report an error", exact=True).tap()
    expect(page.locator(".draft.type-error textarea").first).to_be_visible()
    assert page.evaluate("window.__osos.S.draft.quote") == "Second paragraph."
    in_copy = True
    page.goto("https://fixture.invalid/edit/?copy")
    page.tap("#cp-send")
    assert page.title().startswith("Your copy")
    assert "Old Alias" not in page.inner_text("body")
    assert name in page.inner_text(".send")
    assert page.locator(".send label.chk").filter(has_text="wording").count() == 1
    page.fill("#fr-summary", "Make the sentence clearer")
    page.check("#fr-wording")
    expect(page.locator(".claimswrap")).to_be_hidden()
    page.tap("#fr-send")
    expect(page.locator(".send")).to_have_count(0)
    assert sent[0]["wording_only"] and sent[0]["affects"] == ["wording"] and not sent[0]["claims"]
    assert not errors, errors
    browser.close()
print("LINDEN-FIX passed")
