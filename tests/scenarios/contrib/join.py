"""A new reader looks for private access without supplying an email address."""
from .public import FLAGS, Walk, config


def run(ctx):
    w = Walk(ctx, 'fa', 'about')
    w.follow('/fa/contribute/')
    w.follow('#ask')
    w.require('#ask [data-join] li')
    assert config('say/join.json')['enabled'] is False
    assert not any(FLAGS['ask_to_join'].values())
    w.missing('#ask form', 'JOIN · request and private reply are off')
