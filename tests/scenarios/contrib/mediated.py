"""A person who already knows the author wants the author to record their idea."""
from .public import Walk


def run(ctx):
    w = Walk(ctx)
    w.follow('#ask')
    w.require('[data-join] li:last-child')
    w.research('mediated')
