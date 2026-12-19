"""Find similar problems before raising a new one."""
from .public import Walk, closed


def run(ctx):
    closed('problem')
    w = Walk(ctx, 'fa', 'problems')
    w.require('.pl-card a[href^="/fa/problems/"]')
    w.require('.pl-closed a[href="/fa/decisions/#opening-writing"]')
    w.gated('main form, [href*="newproblem"]', 'problem')
