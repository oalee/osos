"""Both authors insert words at the same place before exchanging edits. Both copies and the saved text agree."""
from common import together


def run(ctx):
    together(ctx, conflict=True)
