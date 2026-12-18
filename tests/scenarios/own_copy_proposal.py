"""Mira changes two paragraphs in her copy. Only the paragraph the author accepts goes public."""
from common import propose


def run(ctx):
    propose(ctx, 'split')
