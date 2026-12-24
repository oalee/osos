"""Browser actions shared by the desktop, phone and Persian runs."""
import json
import re
import shutil
import time
from unittest.mock import patch

from playwright.sync_api import expect
import auth
import pw_collab_journey as journey

RICH = "#rich .ProseMirror"
REVIEWER = "Mira Halloway"
SOURCE = "River observations, page 4"


class Session:
    def __init__(self, pw, fixture, origin, shots):
        self.pw, self.f, self.origin, self.shots = pw, fixture, origin, shots
        self.reading = origin + "/en/papers/" + fixture.slug + "/"
        self.pages, self.gaps = [], []

    def page(self, phone=False, fa=False):
        browser = self.pw.chromium.launch()
        p = browser.new_page(viewport=dict(width=390 if phone else 1440, height=844),
                             locale="fa-IR" if fa else "en-US", has_touch=phone)
        self.pages.append(p)
        p.set_default_timeout(10000)
        p.context.route("**/*", lambda r: r.continue_()
                        if r.request.url.startswith(self.origin + "/") else r.abort())
        p.add_init_script("localStorage.setItem('osos-editor-view','rich')")
        return p

    def sign(self, name=REVIEWER, **options):
        role = "reviewer" if name == REVIEWER else "author"
        p = self.page(**options)
        _, key = auth.create(name, role, ["Open science paper"], self.f.fid)
        p.goto(self.origin + "/i/" + key)
        p.wait_for_selector(RICH + " p")
        if role == "reviewer":
            p.click("#welcome button")
            expect(p.locator("#btn-name")).to_contain_text("حساب آزمایشی" if options.get("fa") else "Test account")
        return p

    def capture(self):
        for i, p in enumerate(self.pages):
            if not p.is_closed():
                p.screenshot(path=self.shots / f"browser-{i}.png")

    def main_clean(self):
        import marks
        accepted = False
        for rev in self.f.git("rev-list", "--reverse", "main").splitlines():
            text = self.f.git("show", rev + ":" + str(self.f.path.relative_to(self.f.repo)))
            assert text == marks.clean(text)
            accepted |= "Change: accept" in self.f.git("log", "-1", "--format=%B", rev)
            if not accepted:
                assert "Firstly" not in text


def position(p, match):
    p.locator(RICH + " > p").filter(has_text=match).first.click()
    p.keyboard.press("Home")


def together(ctx, conflict=False):
    a, b = ctx.sign("Ola Owner"), ctx.sign("Ari Writer")
    for p in (a, b):
        expect(p.locator("#live-ind")).to_have_text("Live")
    position(a, "Water flows")
    position(b, "Water flows" if conflict else "Several observers")
    # Hold both outgoing updates until both browsers have edited the same base.
    if conflict:
        for p in (a, b):
            p.evaluate("""() => {
                const send = WebSocket.prototype.send, queue = [];
                WebSocket.prototype.send = function(data) { queue.push([this, data]); };
                window.release = () => {
                    WebSocket.prototype.send = send;
                    for (const [ws, data] of queue) send.call(ws, data);
                    return queue.length;
                };
            }""")
    start = time.monotonic()
    a.keyboard.insert_text("Today ")
    b.keyboard.insert_text("Here ")
    if conflict:
        for p in (a, b):
            assert p.evaluate("release()") > 0
    deadline = start + (12 if conflict else 2)
    for p, peer in [(a, "Ari Writer"), (b, "Ola Owner")]:
        def remaining():
            return max(1, int(1000 * (deadline - time.monotonic())))
        for word in ("Today", "Here"):
            expect(p.locator(RICH)).to_contain_text(word, timeout=remaining())
        expect(p.locator("#people .av:not(.me)").first).to_be_visible(timeout=remaining())
        marker = p.locator("#bars .pbar").first
        expect(marker).to_be_visible(timeout=remaining())
        expect(marker).to_contain_text(peer, timeout=remaining())
        assert time.monotonic() <= deadline
    text = a.inner_text(RICH)
    assert text == b.inner_text(RICH)
    assert text.count("Today ") == text.count("Here ") == 1
    assert "Water flows through the narrow channel into the river." in text
    for _ in range(60):
        saved = ctx.f.path.read_text()
        if "Today " in saved and "Here " in saved:
            break
        time.sleep(.1)
    assert saved.replace("Today ", "").replace("Here ", "").strip() == journey.TEXT.strip()
    assert saved.count("Today ") == saved.count("Here ") == 1


def profile(f):
    import credit_labels
    import people
    folder = f.repo / "site/people"
    folder.mkdir(exist_ok=True)
    for slug in ("mira-halloway", "linden-dunmore"):
        shutil.copy(journey.ROOT / ("site/people/" + slug + ".yml"), folder)
    dist = f.repo / "site/_build/html"
    # Public data now leaves test accounts out; the scenarios still check their credit counts.
    with patch.object(people, "ROOT", str(f.repo)), patch.object(people.fin, "repo_of", return_value=str(f.repo)), \
            patch.object(credit_labels, "is_test", return_value=False):
        people.main([str(dist)])
    return {p["display_name"]: p for p in json.loads((dist / "api/people.json").read_text())["people"]}


def propose(ctx, outcome="accept", phone=False, fa=False):
    a, b = ctx.sign("Ola Owner"), ctx.sign(phone=phone, fa=fa)
    expect(b.locator(RICH)).to_contain_text("Water flows")
    if outcome == "split":
        b.click("#btn-propose")
    else:
        b.goto(ctx.reading.replace("/en/", "/fa/") if fa else ctx.reading)
        link = b.locator("#p-abstract-1 .pb-suggest a")
        expect(link).to_have_attribute("href", re.compile(r"^/edit/#suggest="))
        if fa:
            expect(link).to_have_attribute("href", re.compile(r"&lang=fa$"))
        link.click()
        expect(b.locator("#rich .reading-target")).to_contain_text("Water flows")
    b.wait_for_selector("#btn-propose.primary")
    if fa:
        expect(b.locator("html")).to_have_attribute("lang", "fa")
        expect(b.locator("html")).to_have_attribute("dir", "rtl")
        expect(b.locator(RICH)).to_have_css("direction", "ltr")
        expect(b.locator("#btn-propose")).to_have_text("این تغییرها را پیشنهاد کنید")
        expect(b.locator("#reading-back")).to_have_text("بازگشت به مقاله")
        expect(b.locator("#btn-more")).to_have_text("بیشتر")
        expect(b.locator("#mode-switch [data-mode=suggest]")).to_have_text("پیشنهاد")
    position(b, "Water flows")
    b.keyboard.type("Firstly, ")
    if outcome == "split":
        position(b, "Several observers")
        b.keyboard.type("Secondly, ")
    b.click("#btn-propose")
    if fa:
        expect(b.locator("#fr-send")).to_have_text("این تغییرها را پیشنهاد کنید")
        expect(b.locator(".cl-ev option:checked")).to_have_text("منبع یا پیوند")
    b.fill("#fr-summary", "Clarify the sequence")
    for field in b.locator(".cl-stmt").all():
        field.fill("The water flows first")
    for field in b.locator(".cl-src").all():
        field.fill(SOURCE)
    b.click("#fr-send")
    with b.expect_popup() as popup:
        b.click(".proposal-link")
    status = popup.value
    ctx.pages.append(status)
    expect(status.locator(".proposal-diff ins").first).to_contain_text("Firstly")
    if fa:
        expect(status.locator("html")).to_have_attribute("dir", "rtl")
        expect(status.locator("#proposal-status h1")).to_have_text("وضعیت پیشنهاد")
        expect(status.locator(".versions")).to_contain_text("متن پیشنهادی")
    assert "Firstly" not in ctx.f.render()
    ctx.main_clean()
    a.reload()
    a.click("#btn-changes")
    expect(a.locator(".chhead")).to_contain_text("Test account")
    expect(a.locator(".chsum")).to_contain_text("Clarify the sequence")
    expect(a.locator(".chclaims").first).to_contain_text(SOURCE)
    expect(a.locator(".chpara .ad").first).to_contain_text("Firstly")
    a.screenshot(path=ctx.shots / "review.png")
    if outcome != "decline":
        with a.expect_response("**/api/changedecide") as response:
            form = a.locator(".chpara form.decision").first
            form.locator("select").select_option(label="Accept")
            form.locator("textarea").fill("The evidence supports this edit.")
            form.locator("button").click()
        assert response.value.ok
    if outcome != "accept":
        if not a.is_visible("#changes-box"):
            a.click("#btn-changes")
        form = a.locator(".chpara form.decision").first
        form.locator("select").select_option(label="Decline")
        form.locator("textarea").fill(journey.WHY)
        with a.expect_response("**/api/changedecide") as response:
            form.locator("button").click()
        assert response.value.ok
        status.reload()
        expect(status.locator("section[data-state=declined]")).to_contain_text(journey.WHY)
    ctx.main_clean()
    if outcome == "decline":
        assert "Firstly" not in ctx.f.render()
        return
    b.goto(ctx.reading)
    expect(b.locator("#reading")).to_contain_text("Firstly")
    expect(b.locator("#reading")).not_to_contain_text("Secondly")
    assert "Suggested-by: " + REVIEWER in ctx.f.git("log", "main", "--format=%B", "--grep=^Change: accept$")
    profiles = profile(ctx.f)
    assert profiles[REVIEWER]["contributions"]["accepted"] == 1
    assert profiles["Linden Dunmore"]["contributions"]["accepted"] == 0


def thread(ctx, phone=False):
    a, b = ctx.sign("Ola Owner"), ctx.sign(phone=phone)

    position(b, "Water flows")
    b.keyboard.press("Control+Shift+ArrowRight")
    selection = b.evaluate("getSelection().toString().trim()")
    assert selection == "Water"
    panel = journey.discussion(b)
    expect(panel.locator("blockquote")).to_have_text(selection)
    panel.get_by_label("Start a thread").fill("Which water?")
    panel.get_by_role("button", name="Send comment", exact=True).click()
    expect(panel.locator("article")).to_contain_text("Which water?")
    panel.get_by_text("Close", exact=True).click()
    position(a, "Water flows")
    panel = journey.discussion(a)
    expect(panel.locator("blockquote").first).to_have_text("Water flows through the narrow channel into the river.")
    panel.locator("summary").first.click()
    expect(panel.locator("article")).to_contain_text("Test account")
    panel.get_by_label("Reply", exact=True).fill("From the spring.")
    journey.discussion_action(a, panel, "Reply")
    expect(panel.locator("article")).to_contain_text("From the spring.")
    panel.get_by_text("Close", exact=True).click()
    position(a, "Water flows")
    a.keyboard.type("Spring ")
    a.keyboard.press("Control+s")
    for _ in range(50):
        if "Spring Water" in ctx.f.path.read_text():
            break
        time.sleep(.1)
    expect(b.locator(RICH)).to_contain_text("Spring Water", timeout=12000)
    position(b, "Spring Water")
    panel = journey.discussion(b)
    card = panel.locator("article")
    card.locator("summary").first.click()
    expect(card).to_contain_text("From the spring.")
    expect(card.locator("blockquote")).to_have_text(selection)
    resolve = card.get_by_text("Resolve", exact=True)
    expect(resolve).to_be_visible()
    journey.discussion_action(b, panel, "Resolve")
    expect(card).to_contain_text("Resolved")
