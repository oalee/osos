"""Review a specific version, with more than one finding."""
from .public import CIVIC, Walk


def run(ctx):
    w = Walk(ctx, route='papers/' + CIVIC)
    w.follow('#paper-versions')
    w.require('#paper-versions [data-pdf]')
    w.missing('form, main a[href*="review"]', 'PEER · no whole-paper review submission on a version')
