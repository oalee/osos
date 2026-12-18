"""Distinguish cost transparency from an approved support channel."""
from .public import Walk


def run(ctx):
    w = Walk(ctx, route='about')
    w.require('a[href="/en/finances/"]')
    w.missing('form, main a[href*="donat"], main a[href*="support"]', 'MONEY · no approved funding channel')
