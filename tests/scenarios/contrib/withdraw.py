"""Find the private return route without disclosing a receipt."""
from .public import Walk


def run(ctx):
    w = Walk(ctx, 'fa')
    w.follow('#leave')
    w.require('a[href="/fa/contribute/rules/"]')
    w.gated('#leave form, main a[href*="withdraw"], main a[href*="appeal"]', 'withdraw')
