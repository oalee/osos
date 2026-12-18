"""Find the private return route without disclosing a receipt."""
from .public import Walk


def run(ctx):
    w = Walk(ctx, 'fa')
    w.follow('#leave')
    w.require('a[href="/fa/contribute/rules/"]')
    w.missing('#leave form, main a[href*="withdraw"], main a[href*="appeal"]', 'RETURN · no lookup, withdrawal or appeal control')
