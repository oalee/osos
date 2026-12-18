"""Check whether the source really supports an answer."""
from .public import CIVIC, Walk


def run(ctx):
    w = Walk(ctx, 'fa', 'papers/' + CIVIC)
    w.follow('/fa/papers/' + CIVIC + '/questions/')
    w.require('article a[href*="#p-"]')
    w.missing('article form, article a[href*="challenge"]', 'CHECK · no verdict tied to the cited claim')
