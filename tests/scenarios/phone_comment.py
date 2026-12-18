"""Mira starts and resolves the anchored discussion from a phone."""
from common import thread


def run(ctx):
    thread(ctx, phone=True)
