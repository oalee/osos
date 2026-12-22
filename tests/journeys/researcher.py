"""First look, sequential editorial decisions, then the sender's private credit."""
from unittest.mock import patch

from walk import button, configure, review, run
import proposals
from test_open_step1 import CREDIT

EVIDENCE = "Field guide, plate seven"
CLAIM = "The guide describes two birds at the site."


def fixture(stack):
    case = review.Step2()
    stack.callback(case.doCleanups)
    # Give the proposal returned for clarification a source via the normal form validator.
    validate = proposals.check_form

    def sourced(data, keys, warn):
        if data.get("summary") == review.SECOND:
            data = dict(data, wording_only=False, claims=[
                dict(statement=CLAIM, evidence="source", source=EVIDENCE, paragraphs=[keys[0]])])
        return validate(data, keys, warn)

    with patch.object(proposals, "check_form", sourced):
        case.setUp()
    configure(case.f)
    return case


def exercise(w):
    from playwright.sync_api import expect
    script = review.bundle()
    case = fixture(w.stack)

    def serve(path, req):
        return review.respond(case.f, script, path, req)

    author, sender = (w.page(client, serve) for client in (case.owner, case.x.writer))
    w.open(author, review.ACCOUNT, "Open First look with two held submissions")
    for number, summary in enumerate((review.SUMMARY, review.SECOND)):
        item = author.locator("article").filter(has_text=summary)
        w.click(item.get_by_role("radio", name="Send to the author for review"), "Admit " + summary,
                "Passing first look only sends work to review.")
        with patch.object(review.server.review, "now", return_value=review.sent_at(number)):
            w.click(button(item, "Confirm decision"), "Confirm screening")
            expect(author.get_by_role("heading", name="For you · First look")).to_be_visible()
            expect(author.locator("article")).to_have_count(1 - number)
    w.click(author.get_by_role("link", name="Review proposals after the first look and choose which edits to accept"),
            "Open the editor inbox")
    w.click(button(author, "Read proposals one at a time (2)"), "Start sequential review")
    host = author.locator(".fy-review")
    expect(host.locator(".rq-diff ins")).to_have_text("green")
    w.capture(author, "comparison")

    def decide(choice, why):
        host.locator('[name=decision]').select_option(choice)
        host.locator('[name=reason]').fill(why)
        w.step("Choose " + choice + " and explain the decision")
        with author.expect_response("**/api/changedecide") as reply:
            w.click(button(host, "Save decision"), "Save decision")
        assert reply.value.ok

    decide("accept", review.CONFIRM)
    expect(host.locator(".rq-step")).to_contain_text("1 of 2 open")
    expect(host.locator('option[value="return"]')).to_have_count(0)
    decide("decline", review.NOTE)
    expect(host.locator("h4")).to_have_text(review.SECOND)
    expect(host).to_contain_text(CLAIM)
    expect(host).to_contain_text(EVIDENCE)
    w.step("Compare the second proposal with its supporting reference")
    decide("return", "Please explain how you identified the second bird.")
    expect(host).to_contain_text("Releasing a new version is a separate step")
    w.step("Reach end of review", "No release or public credit preview from the queue.")
    w.capture(author, "end")
    assert review.inspect_inbox(author, review.API + "?count=1") == {"waiting": 0}
    assert case.f.text[review.FID] == review.BASE.replace("blue", "green")
    w.open(sender, review.PROPOSAL, "Sender reopens the numbered proposal")
    expect(sender.locator("main")).to_contain_text(CREDIT)
    expect(sender.locator("main")).to_contain_text(review.NOTE)
    w.step("Verify partial acceptance, private credit and reason")
    w.capture(sender, "credit")


if __name__ == "__main__":
    run("researcher", exercise)
