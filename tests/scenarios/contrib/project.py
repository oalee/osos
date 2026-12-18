"""Move from a saved proposal to a project request."""
from .public import ROOT, Walk, closed


def run(ctx):
    closed('proposal')
    template = (ROOT/'docs/proposal-template.md').read_text()
    assert 'Online submission is closed' in template and '## 1.' in template and '## 8.' in template
    w = Walk(ctx)
    w.follow('#tracks')
    w.missing('main form, main a[href*="start-a-project"]', 'PROJECT · no public proposal handoff')
