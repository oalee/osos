"""A stranger needs to flag a missing source at an English paragraph."""
from .public import CIVIC, Walk, config


def run(ctx):
    w = Walk(ctx, route='papers/' + CIVIC)
    assert config('editor/config.json')['features']['reader_reports'] is False
    w.require('[data-tab=errors][href*="do=error"]')
    w.follow('/en/contribute/?do=error&on=%2Fen%2Fpapers%2F' + CIVIC + '%2F')
    w.require('#sheet-fix [data-action=source][data-state=off] a')
    w.missing('#sheet-fix form, #sheet-fix [href^="/say"]', 'REPORT · signed-out reports are off')
