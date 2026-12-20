"""Private subscriptions against two snapshots of the public release."""
import json

from e2e_journey import READ, SLUG

BASE = "/account/following/"
PERSON = "/en/people/cedar/"
PROBLEM = "/en/problems/river/"
TITLE = "River observations"
QUESTION = "Where should we measure depth?"
TARGETS = (("Papers", TITLE, READ), ("People", "Cedar", PERSON), ("Problems", QUESTION, PROBLEM))
ACCEPTED = "Change accepted · Cedar"
VERSION = "New version · 3"


def snapshot(updated):
    # FOLLOW-01 consumes approved public credits and Atom, never pending proposals.
    import for_you
    work = [dict(kind="accepted", project=SLUG, date="2026-12-02")] if updated else []
    api = {
        "projects": dict(projects=[dict(slug=SLUG, title="River survey")]),
        "papers": dict(papers={SLUG: dict(url=READ, title=TITLE)}),
        "people": dict(people=[dict(id="cedar", display_name="Cedar", work=work)]),
        "items": [dict(kind="problem", id="river", url=PROBLEM, title=QUESTION,
                       created="2026-12-01", project=[], counts={})],
        "qa": dict(questions=[]),
    }
    feed = f"en/feeds/{SLUG}.atom"
    entries = ""
    if updated:
        entries = (f'<entry><title>Version 3</title><id>{for_you.ORIGIN}{READ}versions/#v3</id>'
                   f'<updated>2026-12-03T12:00:00Z</updated><link href="{for_you.ORIGIN}{READ}versions/"/></entry>')
    files = {f"api/{key}.json": json.dumps(value) for key, value in api.items()}
    files[feed] = (f'<feed xmlns="http://www.w3.org/2005/Atom"><id>{for_you.ORIGIN}/{feed}</id>'
                   f'{entries}</feed>')
    return files


def journey(participant, capture, signup, public, origin):
    from playwright.sync_api import expect

    def stage(updated):
        for name, body in snapshot(updated).items():
            path = public / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body)

    def link(page, name):
        scope = page if name == "For you" else page.locator(".following")
        scope.get_by_role("link", name=name, exact=True).click()

    def public_output():
        result = {}
        for path in (READ, "/api/people.json", "/api/items.json", "/api/papers.json"):
            response = guest.request.get(origin + path)
            assert response.status == 200, path
            result[path] = response.body()
        return result

    def private():
        expect(other.locator(".following")).to_contain_text("Following (0)")
        expect(other.locator(".update")).to_have_count(0)
        response = guest.request.get(origin + BASE, max_redirects=0)
        assert response.status == 303 and "/account/login/" in response.headers["location"]
        assert guest.request.get(origin + "/edit/api/following?url=" + READ).status in (401, 403)

    stage(False)
    reader, other, guest = (participant() for _ in range(3))
    for page, name in ((reader, "Brook"), (other, "Cedar")):
        page.goto(origin + "/account/signup/")
        signup(page, name)
        expect(page).to_have_url(origin + "/account/")
        link(page, "For you")
        expect(page.locator("h1")).to_have_text("For you")
    capture(reader, "empty")
    before = public_output()
    link(reader, "Discover")
    for category, title, _ in TARGETS:
        link(reader, category)
        reader.get_by_role("button", name="Follow " + title, exact=True).click()
        expect(reader.get_by_role("button", name="Unfollow " + title, exact=True)).to_be_visible()
    link(reader, "Following (3)")
    capture(reader, "saved")
    link(reader, "Updates")
    updates = reader.locator(".update")
    expect(updates).to_have_count(1)
    expect(updates).to_contain_text(QUESTION)
    other.reload()
    private()
    assert public_output() == before
    stage(True)
    released = public_output()
    response = reader.reload()
    assert "no-store" in response.headers["cache-control"]
    expect(updates.locator("span")).to_have_text([VERSION, ACCEPTED, "Updated"])
    expect(updates.nth(0).locator("a")).to_have_attribute("href", READ + "versions/")
    expect(updates.nth(1).locator("a")).to_have_attribute("href", READ)
    capture(reader, "released")
    other.reload()
    private()
    capture(other, "separate-member")
    for remaining, (_, title, _) in zip((2, 1, 0), TARGETS):
        link(reader, f"Following ({remaining + 1})")
        reader.get_by_role("button", name="Unfollow " + title, exact=True).click()
        expect(reader.locator(".following")).to_contain_text(f"Following ({remaining})")
        link(reader, "Updates")
        expect(updates).to_have_count(remaining)
        if remaining:
            expect(updates.first).to_contain_text(ACCEPTED if remaining == 2 else QUESTION)
    reader.reload()
    expect(reader.locator(".following")).to_contain_text("Following (0)")
    assert public_output() == released
    capture(reader, "unfollowed")
