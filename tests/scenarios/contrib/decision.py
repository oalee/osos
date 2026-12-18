"""A reader wants to object to a platform change before a decision."""
from .public import Walk, closed


def run(ctx):
    closed('reason')
    w = Walk(ctx)
    w.follow('#platform')
    w.require('#platform aside ol li')
    w.require('#platform aside a[href$="CONTRIBUTING.md"]')
    w.missing('aside form, aside a[href*="discuss"]', 'REASON · public objection and reply loop is off')
