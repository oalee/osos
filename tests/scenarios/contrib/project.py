"""Move from a saved proposal to a project request."""
from . import delivery
from .public import ROOT, Walk, closed


def run(ctx):
    closed('proposal')
    template = (ROOT/'docs/proposal-template.md').read_text()
    assert 'Online submission is closed' in template and '## 1.' in template and '## 8.' in template
    w = Walk(ctx)
    w.follow('#tracks')
    # CONTRIB-AUDIT made the English start-a-project door public; the delivery check must pass.
    assert w.has('main a[href*="start-a-project"]'), 'Project door missing'
    delivery.verify("project")
