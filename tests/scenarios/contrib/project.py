"""Move from a saved proposal to a project request."""
from .public import ROOT, Walk, closed


def run(ctx):
    closed('proposal')
    template = (ROOT/'docs/proposal-template.md').read_text()
    assert 'Online submission is closed' in template and '## 1.' in template and '## 8.' in template
    w = Walk(ctx)
    w.follow('#tracks')
    w.require('[data-action="project"][data-state="off"] a[href="/en/start-a-project/"]')
    w.gated('main form, main a[href*="/say"][href*="proposal"]', 'project')
