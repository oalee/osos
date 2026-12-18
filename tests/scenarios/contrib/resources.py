"""Offer time privately, without posting contact details into an open record."""
from .public import Walk, closed


def run(ctx):
    closed('offer')
    w = Walk(ctx, 'fa', 'about')
    w.require('a[href="/fa/finances/"]')
    w.follow('/fa/contribute/')
    w.follow('#ask')
    w.missing('#ask form, main a[href*="offer"]', 'RESOURCE · no confidential in-kind offer')
