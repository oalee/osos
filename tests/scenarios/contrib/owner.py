"""Decide two paragraphs separately, then find work beyond the current paper."""
import re


def run(ctx):
    from common import propose
    propose(ctx, 'split')
    author = ctx.pages[0]
    author.reload()
    author.wait_for_selector('#rich .ProseMirror p')
    if not author.get_by_text(re.compile(r'^(Inbox|For you)\b')).count():
        ctx.gaps.append('INBOX · no common view of waiting contributions across projects')
    else:
        raise AssertionError('Check permissions and outcomes across stores before retiring INBOX')
