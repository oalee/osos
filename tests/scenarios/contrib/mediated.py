"""A person who already knows the author wants the author to record their idea."""
from .public import Walk


def run(ctx):
    w = Walk(ctx)
    w.follow('#ask')
    w.require('[data-join] li:last-child')
    w.missing('main form, main a[href*="consent"]', 'PROXY · no receipt or credit approval for a relayed idea')
