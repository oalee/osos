"""A reader wants a safety report to go to a moderator privately."""
from .public import Walk, closed


def run(ctx):
    closed('report')
    w = Walk(ctx)
    w.follow('#ask')
    w.require('a[href="/en/code-of-conduct/"]')
    w.missing('#ask form, main a[href*="safety"]', 'SAFETY · report off and independent review unavailable')
