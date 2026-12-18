"""A phone designer has a reproducible layout problem."""
from .public import area


def run(ctx):
    w, item = area(ctx, 'design', 'fa')
    w.require('#platform details[data-state=off] .note')
    w.missing(item + ' a, #platform form', 'UX · no way to send a usability finding')
