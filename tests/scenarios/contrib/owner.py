"""Decide two paragraphs separately, then find work beyond the current paper."""
from .delivery import verify


def run(ctx):
    from common import propose
    propose(ctx, 'split')
    author = ctx.pages[0]
    author.reload()
    author.wait_for_selector('#rich .ProseMirror p')
    verify('owner')
