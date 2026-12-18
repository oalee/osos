"""An invited mobile reader asks about a quote and checks the author's reply."""


def run(ctx):
    from common import thread
    thread(ctx, phone=True)
    # Resolution is an author action. The shared case also probes reviewer resolution.
    if ctx.gaps == ['Only authors can resolve paragraph comments']:
        ctx.gaps[0] = 'THREAD · only authors can resolve paragraph comments'
        author = ctx.pages[0]
        author.locator('#toolbar').get_by_text('Paragraph comments', exact=True).click()
        panel = author.get_by_role('dialog', name='Paragraph comments')
        panel.get_by_role('button', name='Resolve', exact=True).click()
        panel.get_by_role('button', name='Reopen', exact=True).wait_for()
