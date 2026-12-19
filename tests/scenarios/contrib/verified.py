"""A reader wants to say that the citation supports this statement."""
from .public import CIVIC, Walk


def run(ctx):
    w = Walk(ctx, 'fa', 'papers/' + CIVIC + '/questions')
    w.require('article a[href*="#p-"]')
    w.gated('article button, article a[href*="check"]', 'verified')
