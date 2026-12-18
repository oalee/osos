"""A supervisor needs an assistant confined to drafts, with model attribution."""


def run(ctx):
    import proposals
    from common import RICH
    reviewer = ctx.sign()
    reviewer.wait_for_selector(RICH + ' p')
    # No credential is issued. Probe whether a model-less disclosure passes validation.
    form = proposals.check_form(dict(summary='Draft', wording_only=True, ai=True), [], lambda _: False)
    if not form['ai_model']:
        ctx.gaps.append('AGENT · model optional and no supervised draft grant')
    else:
        raise AssertionError('Verify the full assistant handoff after attribution becomes mandatory')
