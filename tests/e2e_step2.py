"""Step 2, two synthetic papers so five people can each have two waiting proposals."""
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import e2e_journey as walk

LABEL = "Field notes"
SLUG = "field-notes"
NAMES = ("Brook", "Cedar", "Fern", "Hazel", "Maple")
PLACES = ("weir", "mill", "ford", "bend", "pier")
TEXT = walk.PAPER + "".join(f"\nThe gauge at the {place} was read daily.\n" for place in PLACES)
SUMMARY = "Clarify the observations"
CLAIM = "The mill reading was taken at noon."
TITLES = [SUMMARY] + [f"Specify the reading time at the {place}" for place in PLACES[1:]] + [
    f"Clarify the notes at the {place}" for place in PLACES]


def seed(store):
    """Add nine saved submissions alongside Brook's interactive one, all held for first look."""
    import accounts
    import contributions
    import identity
    import proposals
    import server

    with accounts.connect(write=True) as db:
        people = [identity.person(db, db.execute("SELECT id FROM accounts WHERE handle='brook'").fetchone()[0])]
        for name in NAMES[1:]:
            uid = identity.grant(db)
            identity.provision(db, uid, name.lower(), name, walk.PASSWORD)
            people.append(identity.person(db, uid))
        for i, title in enumerate(TITLES[1:], 1):
            user = people[i % 5]
            label = walk.LABEL if i < 5 else LABEL
            space = store.review_papers[label]
            old = f"at the {PLACES[i % 5]} was read daily"
            new = old.replace("daily", "at noon" if i < 5 else "every day")
            draft = TEXT.replace(old, new)
            part, = proposals.units(TEXT, draft, store.plain, walk.DOC)
            claims = [dict(statement=CLAIM, evidence="needs", paragraphs=[part["key"]])] if i == 1 else []
            form = proposals.check_form(dict(summary=title, wording_only=not claims, claims=claims),
                                        [part["key"]], store.privacy_warn)
            payload = dict(title=title, form=form, slug=space["slug"], doc=walk.DOC, base_version=2,
                           base="start", head=f"save-{i}", branch=f"copy/fixture/{i}", copy="Copy by " + user["name"],
                           before=TEXT, after=draft, paragraphs=[{k: part[k] for k in ("key", "n", "before", "after")}])
            _, held = contributions.admit(db, user, label, "proposal", payload, server.Api)
            assert held
        assert db.execute("SELECT count(*), count(DISTINCT uid) FROM intake WHERE state='held'").fetchone() == (10, 5)


def sent_at(index):
    # Admissions can share a second and tie-break by random ticket. Give this
    # fixture a known UTC order, including a proposal past the seven-day target.
    return (datetime.now(timezone.utc) - timedelta(days=9-index)).isoformat(timespec="seconds")


def journey(participant, capture, store, manuscript, width):
    from unittest.mock import patch
    from playwright.sync_api import expect
    import review

    writer = participant()
    writer.goto(walk.ORIGIN + walk.READ)
    writer.locator("#paper-bar").get_by_role("link", name="Suggest a change", exact=True).click()
    walk.signup(writer, NAMES[0])
    expect(writer.locator("#copybar")).to_contain_text("Your copy of " + walk.LABEL)
    walk.edit(writer, "Water flows", "Today water flows")
    walk.edit(writer, "Several observers", "Local observers")
    writer.click("#btn-propose")
    writer.fill("#fr-title", SUMMARY)
    writer.fill("#fr-summary", SUMMARY)
    writer.check("#fr-wording")
    send = writer.locator("#fr-send")
    expect(send).to_have_text("Check before sending")
    with writer.expect_response("**/api/copy") as checked:
        send.click()
    checks = checked.value.json()["checks"]
    assert len(checks) == 7 and all(line["passed"] for line in checks)
    expect(writer.locator('form:has(#fr-send) [role=status] li')).to_have_count(7)
    capture(writer, "sender-checks")
    with writer.expect_response("**/api/copy") as submitted:
        send.click()
    result = submitted.value.json()
    assert result["held"] and result["paragraphs"] == 2
    expect(writer.locator("#cpstate summary")).to_contain_text("Held for a first look")
    seed(store)
    owner = participant()
    owner.goto(walk.ORIGIN + "/account/login/")
    owner.fill("[name=handle]", "river-editor")
    owner.fill("[name=password]", walk.PASSWORD)
    owner.get_by_role("button", name="Sign in", exact=True).click()
    expect(owner).to_have_url(walk.ORIGIN + "/account/")
    owner.goto(walk.ORIGIN + "/account/inbox/")
    expect(owner.locator("article")).to_have_count(10)
    inbox = walk.ORIGIN + "/edit/api/inbox"
    assert not owner.request.get(inbox).json()["waiting"]
    assert writer.request.get(walk.ORIGIN + walk.FIRST).status == 404
    for i, title in enumerate(TITLES):
        item = owner.locator("article").filter(has_text=title)
        if i == 1:
            expect(item).to_contain_text("Add a source, a result or what would show the claim.")
        item.locator('[value="accept"]').check()
        with patch.object(review, "now", return_value=sent_at(i)):
            item.get_by_role("button", name="Confirm decision").click()
            expect(item).to_have_count(0)
    assert manuscript.read_text() == TEXT
    view = owner.request.get(inbox).json()
    assert not view["errors"] and [r["summary"] for r in view["waiting"]] == TITLES
    assert len(view["review_order"]) == 10
    assert owner.request.get(inbox + "?count=1").json() == {"waiting": 10}
    member = writer.request.get(inbox).json()
    assert not member["waiting"] and not member.get("review_order")
    assert CLAIM not in str(member)
    assert writer.request.get(walk.ORIGIN + walk.SECOND).status == 404
    owner.locator('a[href^="/edit/inbox/"]').click()
    panel = owner.locator("dialog.for-you")
    expect(panel.locator(".for-you-row")).to_have_count(10)
    expect(panel.locator(".fy-start")).to_contain_text("(10)")

    def snapshot(name):
        assert panel.evaluate("d => d.scrollWidth <= d.clientWidth"), name
        assert panel.locator("button:visible").evaluate_all(
            "bs => bs.every(b => b.getBoundingClientRect().height >= 44)"), name
        capture(owner, name)

    snapshot("ten-waiting")
    panel.locator(".fy-start").click()
    host = panel.locator(".fy-review")
    expect(host.locator("h4")).to_have_text(SUMMARY)
    expect(host).to_contain_text("First proposal on this paper")
    expect(host).to_contain_text("Past target")
    expect(host.locator(".rq-diff ins").first).to_contain_text("Today")
    left, right = [el.bounding_box() for el in host.locator(".rq-diff .pside").all()]
    assert (left["y"] == right["y"]) == (width > 700)
    snapshot("oldest-first")
    owner.keyboard.press("n")
    expect(host.locator(".rq-diff")).to_contain_text("Local observers")
    owner.keyboard.press("n")
    owner.keyboard.press("a")
    expect(host.locator(".rq-form")).to_be_visible()
    owner.keyboard.press("Escape")
    expect(host.locator('select[name=decision]')).to_have_value("")
    host.locator("h3").focus()
    assert manuscript.read_text() == TEXT

    def confirm(key, reason=None):
        owner.keyboard.press(key)
        form = host.locator(".rq-form")
        expect(form).to_be_visible()
        if reason:
            form.locator("textarea").fill(reason)
        with owner.expect_response("**/api/changedecide") as result:
            owner.keyboard.press("Control+Enter")
        assert result.value.ok, result.value.status
        return result.value.request.post_data_json

    packet = confirm("a", "The log confirms this date.")
    expect(host.locator(".rq-step")).to_contain_text("1 of 2 open")
    expect(host.locator('option[value=return]')).to_have_count(0)
    assert owner.request.post(walk.ORIGIN + "/edit/api/changedecide", data=packet,
                              headers={"Origin": walk.ORIGIN, "X-OSOS-Editor": "1"}).status == 409
    confirm("d", walk.DECLINE)
    expect(host.locator("h4")).to_have_text(TITLES[1])
    expect(host).to_contain_text(CLAIM)
    with owner.context.expect_page() as popup:
        host.get_by_role("link").click()
    detail = popup.value
    detail.locator('a[href="?tab=checks"]').click()
    expect(detail.locator('[data-check=claims]')).to_contain_text("Failed")
    capture(detail, "failed-claim-check")
    detail.close()
    host.locator("h3").focus()
    owner.keyboard.press("s")
    expect(host.locator("h4")).to_have_text(TITLES[2])
    owner.keyboard.press("r")
    form = host.locator(".rq-form")
    form.get_by_label("Reason templates").select_option(label="Source")
    expect(form.locator("textarea")).to_have_value("Please add a source that supports this claim.")
    form.locator("textarea").fill(walk.REVISE)
    snapshot("ask-for-changes")
    with owner.expect_response("**/api/changedecide") as returned:
        form.locator("button[type=submit]").click()
    assert returned.value.ok
    for title in TITLES[3:]:
        expect(host.locator("h4")).to_have_text(title)
        confirm("d", "The observation log supports the original wording.")
    expect(host).to_contain_text("9 done · 1 skipped · 1 remaining")
    host.get_by_role("button", name="Back to the list").click()
    expect(panel.locator(".for-you-row")).to_have_count(1)
    panel.locator(".fy-start").click()
    expect(host).to_contain_text(CLAIM)
    snapshot("skipped-claim")
    assert manuscript.read_text().strip() == TEXT.replace("Water flows", "Today water flows").strip()
    ledger = walk.ORIGIN + "/edit/api/release-status?" + urlencode(dict(id=walk.FID))
    entry, = owner.request.get(ledger).json()["accepted"]
    assert entry["number"] == 1 and entry["version"] is None
    assert writer.request.get(ledger).status == 404
    writer.goto(walk.ORIGIN + "/account/")
    expect(writer.locator("#submissions")).to_contain_text("Accepted in part")
    writer.locator(f'#submissions a[href="{walk.FIRST}"]').click()
    expect(writer.locator("main")).to_contain_text(walk.DECLINE)
    capture(writer, "private-receipt")
    reader = participant()
    reader.goto(walk.ORIGIN + walk.READ)
    expect(reader.locator("#reading")).to_contain_text("Water flows")
    expect(reader.locator("#paper-bar [data-copy]")).to_be_visible()
    assert reader.request.get(inbox).status in (401, 404)
    public = reader.inner_text("body")
    assert all(t not in public for t in
               ("Today water", CLAIM, walk.DECLINE, walk.REVISE, walk.FID, str(walk.WORK), *TITLES))
    capture(reader, "release-unchanged")
