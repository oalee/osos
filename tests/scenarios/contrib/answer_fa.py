"""A bilingual researcher wants to correct a sourced Farsi answer."""
from .public import CIVIC, Walk


def run(ctx):
    w = Walk(ctx, 'fa', 'papers/' + CIVIC)
    w.follow('/fa/papers/' + CIVIC + '/questions/')
    w.require('article.faqitem p a[href^="/en/papers/"]')
    w.missing('article textarea, article a[href*="edit"]', 'ANSWER · no answer revision for review')
