"""Correct the plain summary while preserving the English paper."""
from .public import CIVIC, Walk


def run(ctx):
    w = Walk(ctx, 'fa', 'papers/' + CIVIC)
    w.require('#paper-summary')
    w.require(f'a[href="/en/papers/{CIVIC}/#reading"]')
    w.follow('/fa/contribute/#plain')
    assert not w.has('#paper, a[href^="/edit/"]')
    w.missing('#plain form, #plain a[href*="summary"]', 'SUMMARY · original summary and revision target lost')
