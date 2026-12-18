"""A Farsi phone reader checks existing answers before asking."""
from .public import QA, Walk


def run(ctx):
    w = Walk(ctx, 'fa')
    w.follow('#plain')
    w.follow('/fa/faq/')
    w.require('article.faqitem small')
    w.require('section a[href="/fa/questions/"]')
    assert QA['ask_enabled'] is False
    w.missing('form[data-question]', 'QA · question intake is off')
