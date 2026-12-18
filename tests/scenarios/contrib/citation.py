"""Send both a citation in the text and the evidence for the proposed claim."""
from .invited import submit


def run(ctx):
    submit(ctx, reference=True)
