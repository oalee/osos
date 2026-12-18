"""An invited mobile reader asks about a quote and checks the author's reply."""


def run(ctx):
    from common import thread
    thread(ctx, phone=True)
