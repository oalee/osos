"""Offer time privately, without posting contact details into an open record."""
from .public import Walk, closed


def run(ctx):
    closed('offer')
    w = Walk(ctx, 'en', 'about')
    w.require('a[href="/en/finances/"]')
    w.follow('/en/contribute/')
    w.follow('#ask')
    w.research('resources')
