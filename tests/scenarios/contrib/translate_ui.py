"""A native speaker finds a mistranslated UI label."""
from .public import area


def run(ctx):
    w, item = area(ctx, 'farsi', 'fa')
    w.require('.resources .tasks a[href="/fa/contribute/tasks/"]')
    w.missing(item + ' a, #platform form', 'LANG · no UI string correction path')
