"""A student wants to mark one explanation as unclear."""
from .public import Walk


def run(ctx):
    w = Walk(ctx, 'fa')
    w.follow('/fa/faq/')
    w.require('article.faqitem p')
    w.missing('article button, article a[href*="unclear"]', 'QA · no one-tap unclear mark')
