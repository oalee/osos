"""Mira uses Persian controls to suggest an edit in English. The author accepts and Mira receives credit."""
from common import propose


def run(ctx):
    propose(ctx, fa=True)
