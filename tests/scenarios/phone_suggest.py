"""Mira submits a sourced suggestion from a phone. Check the author’s decision and credit."""
from common import propose


def run(ctx):
    propose(ctx, phone=True)
