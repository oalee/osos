"""A reader wants to support an existing problem without posting another copy."""
from .public import Walk, closed


def run(ctx):
    closed('metoo')
    w = Walk(ctx, route='problems')
    w.follow('/en/problems/results-that-do-not-replicate/')
    w.require('[data-slot=metoo]')
    w.missing('main [data-kind=metoo], main a[href*="metoo"]', 'PROBLEM · me too is off')
