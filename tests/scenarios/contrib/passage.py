"""An invited mobile reader asks about a quote and checks the author's reply."""


def run(ctx):
    from common import journey, position, thread
    thread(ctx, phone=True)
    # The opener resolved it. The author sees that state and can reopen it.
    author = ctx.pages[0]
    position(author, "Spring Water")
    panel = journey.discussion(author)
    card = panel.locator("article").filter(has_text="Which water?")
    card.locator("summary").filter(has_text="Resolved").click()
    journey.discussion_action(author, panel, "Reopen")
    # The panel builds a new, collapsed card after each decision.
    card.locator("summary").filter(has_text="Open").click()
    journey.discussion_action(author, panel, "Resolve")
    card.locator("summary").filter(has_text="Resolved").click()
    card.get_by_role("button", name="Reopen", exact=True).wait_for()
