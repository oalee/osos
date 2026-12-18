"""Translate an FAQ answer, keeping its citation."""
from .public import Walk


def run(ctx):
    w = Walk(ctx, 'fa')
    w.follow('/fa/faq/')
    w.require('article.faqitem a[href="/fa/decisions/"]')
    w.missing('article form, article a[href*="translat"]', 'ANSWER · no paired translation review')
