"""A person discloses an assistant and a separate human accepts the change."""
from .invited import submit


def run(ctx):
    submit(ctx, assistant=True)
