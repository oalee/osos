"""A supervisor needs an assistant confined to drafts, with model attribution."""


def run(ctx):
    from .delivery import verify
    import proposals
    from common import RICH
    reviewer = ctx.sign()
    reviewer.wait_for_selector(RICH + ' p')
    # No credential is issued. Probe whether a model-less disclosure passes validation.
    form = proposals.check_form(dict(summary='Draft', wording_only=True, ai=True), [], lambda _: False)
    # Human disclosures and scoped assistant access have distinct model rules.
    assert not form['ai_model']
    verify('assisted-access')
