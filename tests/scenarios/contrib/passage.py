"""An invited mobile reader asks about a quote and checks the author's reply."""


def run(ctx):
    from common import journey, position, thread
    thread(ctx, phone=True)
    # Resolution is an author action. The shared case also probes reviewer resolution.
    if ctx.gaps == ['Only authors can resolve paragraph comments']:
        ctx.gaps[0] = 'THREAD · only authors can resolve paragraph comments'
        author = ctx.pages[0]
        position(author, "Spring Water")
        panel = journey.discussion(author)
        card = panel.locator("article").filter(has_text="Which water?")
        card.locator("summary").click()
        journey.discussion_action(author, panel, "Resolve")
        card.locator("summary").filter(has_text="Resolved").click()
        card.get_by_role("button", name="Reopen", exact=True).wait_for()
