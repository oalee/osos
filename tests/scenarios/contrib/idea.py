"""A student wants to record an idea for an existing problem."""
from .public import FLAGS, Walk, closed


def run(ctx):
    closed('idea')
    assert FLAGS['ideas_live'] and not FLAGS['live']
    w = Walk(ctx, route='problems')
    w.require('.pl-card a[href^="/en/problems/"]')
    w.missing('main form, main a[href*="do=idea"]', 'IDEA · browsing is open but idea submission is off')
