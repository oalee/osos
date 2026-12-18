"""An experienced contributor looks for the scope of a proposed role."""
from .public import Walk


def run(ctx):
    w = Walk(ctx)
    w.follow('#platform')
    w.require('#platform [data-state=proposed] .note')
    w.missing('#platform [data-state=proposed] a, #platform form', 'ROLE · no scoped stewardship offer')
