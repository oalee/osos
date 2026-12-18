"""Record a mismatch even when the project has a cited result."""
from .public import CIVIC, Walk


def run(ctx):
    w = Walk(ctx, route='papers/' + CIVIC)
    w.follow('/en/papers/' + CIVIC + '/results/')
    w.require('ol li bdi')
    w.missing('form, main a[href*="reproduce"]', 'REPRO · no rerun instructions and outcome form')
