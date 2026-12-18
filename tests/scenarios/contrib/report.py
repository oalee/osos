"""A stranger needs to flag a missing source at an English paragraph."""
from .public import CIVIC, Walk, config


def run(ctx):
    w = Walk(ctx, route='papers/' + CIVIC)
    assert config('editor/config.json')['features']['reader_reports'] is False
    w.require('[data-tab=errors][href$="#paper"]')
    w.follow('/en/contribute/?paper=' + CIVIC + '#paper')
    w.require('#paper details[data-state=off] .note')
    w.missing('#paper form, #paper [href*="report="]', 'REPORT · signed-out reports are off')
