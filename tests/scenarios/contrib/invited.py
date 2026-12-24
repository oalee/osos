"""One private change from an invited reviewer to a human owner in SCENARIOS-01."""


def submit(ctx, *, reference=False, assistant=False):
    from common import REVIEWER, SOURCE, position
    from playwright.sync_api import expect

    owner, reviewer = ctx.sign('Ola Owner'), ctx.sign()
    reviewer.goto(ctx.reading)
    para = reviewer.locator('#p-abstract-1')
    para.hover()
    toggle = para.locator('.pb-suggest button')
    if toggle.is_visible():
        toggle.click()
    para.locator('.pb-suggest a').click()
    expect(reviewer.locator('#rich .reading-target')).to_contain_text('Water flows')
    reviewer.wait_for_selector('#btn-propose')
    position(reviewer, 'Water flows')
    change = 'River observations (p. 4). ' if reference else 'Firstly, '
    reviewer.keyboard.type(change)
    reviewer.click('#btn-propose')
    reviewer.fill('#fr-summary', 'Cite the observation' if reference else 'Clarify the sequence')
    if reference:
        reviewer.locator('.cl-stmt').fill('Water flows through the channel.')
        reviewer.locator('.cl-src').fill(SOURCE)
    else:
        reviewer.check('#fr-wording')
        assert not reviewer.locator('.cl-stmt').first.is_visible()
    if assistant:
        reviewer.check('#fr-ai')
        reviewer.fill('#fr-aimodel', 'Example Model')
    reviewer.click('#fr-send')
    with reviewer.expect_popup() as popup:
        reviewer.click('.proposal-link')
    status = popup.value
    ctx.pages.append(status)
    expect(status.locator('.proposal-diff ins').first).to_contain_text(change.split()[0].rstrip(","))
    assert change not in ctx.f.render()
    owner.reload()
    expect(owner.locator('#rich .ProseMirror')).to_contain_text('Water flows')
    owner.click('#btn-changes')
    expect(owner.locator('.chpara .ad').first).to_contain_text(change.split()[0].rstrip(","))
    if reference:
        expect(owner.locator('.chclaims').first).to_contain_text(SOURCE)
    else:
        expect(owner.locator('#changes-box')).to_contain_text('Only wording')
    if assistant:
        expect(owner.locator('.chpara .aitag').first).to_have_attribute('title', 'Written with AI: Example Model')
    owner.screenshot(path=ctx.shots/'before-decision.png')
    with owner.expect_response('**/api/changedecide') as decision:
        form = owner.locator(".chpara form.decision").first
        form.locator("select").select_option(label="Accept")
        form.locator("textarea").fill("The evidence supports this edit.")
        form.locator("button").click()
    assert decision.value.ok
    status.reload()
    expect(status.locator('section[data-state=accepted]').first).to_be_visible()
    message = ctx.f.git('log', '-1', '--format=%B', '--grep=^Change: accept$')
    assert 'Suggested-by: ' + REVIEWER in message and 'Made-by: person' in message
    assert ('AI-help: yes (Example Model)' in message) == assistant
    assert change in ctx.f.render()
    ctx.main_clean()
