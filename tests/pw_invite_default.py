"""Invite sessions with every collaboration switch off and no accounts table behave as before.

Run like pw_collab_journey.py (Node, Playwright, cached editor/node_modules). One scratch editor, no target URL.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pw_collab_journey as journey


def main():
    from playwright.sync_api import sync_playwright, expect
    with tempfile.TemporaryDirectory(prefix="invite-default-") as directory:
        f = journey.Fixture(Path(directory))
        import accounts, features
        s = f.store
        # Repository defaults: every switch off, no account database.
        s.paragraph_comments = False
        assert accounts.DB is None, "an accounts table exists"
        shipped = json.loads((journey.EDITOR / "config.json").read_text())
        assert not any(features.enabled(shipped, n) for n in features.NAMES)

        def drive(origin):
            rich = "#rich .ProseMirror"
            with sync_playwright() as pw:
                expect.set_options(timeout=15000)

                def sign(name, role):
                    page = pw.chromium.launch().new_page(viewport={"width": 1440, "height": 940})
                    page.context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(origin + "/") else r.abort())
                    page.add_init_script("localStorage.setItem('osos-editor-view','rich')")
                    page.goto(origin + "/i/" + journey.invite(name, role))
                    page.wait_for_selector(rich + " p")
                    if role == "reviewer":
                        page.click("#welcome button")
                    return page

                rev, owner = sign("Dana Reviewer", "reviewer"), sign("Ola Owner", "author")
                # Open paper and suggest.
                expect(rev.locator(rich)).to_contain_text("Water flows")
                rev.locator(rich + " > p").filter(has_text="Water flows").click()
                rev.keyboard.press("Home")
                rev.keyboard.type("Firstly, ")
                expect(rev.locator("#rich .sg-add").first).to_contain_text("Firstly")
                # Comment is the single inline flow: no paragraph Discussion panel.
                rev.locator(rich + " > p").filter(has_text="Several observers").click()
                rev.keyboard.press("Home")
                for _ in range(len("Several")):
                    rev.keyboard.press("Shift+ArrowRight")
                rev.locator("#toolbar").get_by_role("button", name="Comment", exact=True).click()
                assert not rev.get_by_role("dialog", name="Review", exact=True).count(), "paragraph panel opened with switch off"
                rev.fill(".draft-in", "Which observers?")
                rev.keyboard.press("Enter")
                expect(rev.locator(".card:not(.draft):not(.suggest)").filter(has_text="Which observers?").first).to_contain_text("Which observers?")
                # Author sees the paper and the same Comment control, still inline.
                expect(owner.locator(rich)).to_contain_text("Water flows")
                owner.locator(rich + " > p").filter(has_text="field team").click()
                owner.locator("#toolbar").get_by_role("button", name="Comment", exact=True).click()
                assert not owner.get_by_role("dialog", name="Review", exact=True).count()
                # Switched-off routes answer as before: nothing public, no inbox, no paragraph threads, no WLF paper.
                for page in (rev, owner):
                    for path, bad in (("/inbox/", {200}), ("/api/inbox?count=1", {200}),
                                      ("/api/comments?paper=" + f.slug, {200}),
                                      ("/api/paper-work?paper=wlf-propaganda", {200})):
                        status = page.request.get(origin + path, max_redirects=0).status
                        assert status not in bad, (path, status)
            print("PASS invite sessions behave as before with all switches off")

        journey.serve(f, drive)


if __name__ == "__main__":
    main()
