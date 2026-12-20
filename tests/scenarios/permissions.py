"""A reviewer cannot read WLF, bad links explain why, and an agent cannot accept a proposal."""
from urllib.parse import quote
from playwright.sync_api import expect
import auth


def run(ctx):
    b = ctx.sign()
    wlf = ctx.f.work / "denied"
    wlf.mkdir()
    (wlf / "private.md").write_text("Fixture sentinel")
    ctx.f.store.roots["WLF paper"] = wlf
    path = ctx.origin + "/api/file?id=" + quote("WLF paper/private.md")
    response = b.request.get(path)
    assert response.status == 403 and "Fixture sentinel" not in response.text()
    a = ctx.sign("Ola Owner")
    response = a.request.post(ctx.origin + "/api/changedecide",
                              headers={"Authorization": "Bearer agent.fixture", "X-OSOS-Editor": "1", "Origin": ctx.origin},
                              data={"id": ctx.f.fid, "status": "accepted", "tids": ["s12345"]})
    assert response.status == 403 and "draft-only" in response.text()
    b.click("#btn-more")
    b.get_by_text("Sign out", exact=True).click()
    b.wait_for_selector("#btn-more", state="detached")
    assert b.request.get(ctx.origin + "/api/me").status == 401
    uid, link = auth.create("Revoked Reviewer", "reviewer", ["Open science paper"])
    auth.revoke(uid)
    for key, reason in [("invalidFixture", "not valid"), (link, "revoked")]:
        p = ctx.page()
        assert p.goto(ctx.origin + "/i/" + key).status == 410
        expect(p.locator("body")).to_contain_text(reason)
        assert p.request.get(ctx.origin + "/api/me").status == 401
