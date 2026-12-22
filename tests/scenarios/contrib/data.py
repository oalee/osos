"""Offer an analysis and provenance without uploading data rows."""
from .public import CIVIC, Walk


def run(ctx):
    w = Walk(ctx, route='papers/' + CIVIC)
    w.require('.rp-more a[href$="/heat_map.py"]')
    w.follow('/en/papers/' + CIVIC + '/results/')
    w.require('ol li bdi')
    w.research('data')
