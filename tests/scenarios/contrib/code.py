"""Choose a sized task, find setup instructions and try to send a small patch."""
from .public import ROOT, area


def run(ctx):
    w, _ = area(ctx, 'code')
    w.require('a[href$="README.md"]')
    w.require('a[href$="CONTRIBUTING.md"]')
    assert 'Private code submissions are **OFF**' in (ROOT/'CONTRIBUTING.md').read_text()
    w.follow('/en/contribute/tasks/')
    # The English tasks page lists only starter edits now; code tasks stay in the developer guide.
    w.require('main h1')
    w.gated('main form, main a[href*="pulls"]', 'code')
