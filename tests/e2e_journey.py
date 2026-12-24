"""One disposable case of tests/e2e_journey.sh. No external URL or service settings."""
from contextlib import contextmanager
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from types import SimpleNamespace
from urllib.parse import urlencode

from journey_input import Controls, check_names

ROOT = Path(__file__).resolve().parents[1]
WORK = Path("/work")
HOST = "127.0.0.1:9443"
ORIGIN = "https://" + HOST
LABEL = "Open science paper"
SLUG = "open-science-civic-tech"
DOC = SLUG + "-paper.md"
FID = LABEL + "/" + DOC
READ = f"/en/papers/{SLUG}/"
FIRST = "/edit" + READ + "changes/1/"
SECOND = FIRST.replace("/1/", "/2/")
PASSWORD = "a temporary fixture phrase"
REVISE = "Please specify the observation time."
DECLINE = "Keep the original description of the observers."
PAPER_OBSERVERS = "Three observers recorded the direction of the current."
COPY_OBSERVERS = "Local observers recorded the direction of the current."
COMBINED = "Three local observers recorded the direction of the current."
ERRORS = "/account/errors/"
FIXES = "/edit/api/error-fixes"
ANCHOR = "p-method-1"
REPORT_FORM = ERRORS + "?paragraph=" + ANCHOR
ORIGINAL = "The field team measured depth at the bridge."
CORRECTED = "The field team measured depth at the weir."
RETRACT = "I misread the instrument number."
REPORT = "The location in the field log differs from this description."
SOURCE = "River notebook page seven"
ANSWER = "We corrected the measurement location to the weir."
PAPER = """# River observations

## Abstract

Water flows through the narrow channel into the river.

Several observers recorded the direction of the current.

## Method

The field team measured depth at the bridge.
"""

# No admin listener, host trust changes, HTTP redirects or proxy to a live port.
CADDY = """{
	admin off
	persist_config off
	skip_install_trust
	auto_https disable_redirects
}
https://127.0.0.1:9443 {
	bind 127.0.0.1
	tls internal
	handle_path /edit/* {
		reverse_proxy 127.0.0.1:9140 {
			header_up X-Forwarded-Prefix /edit
		}
	}
	@account path /account/* /api/me
	handle @account {
		reverse_proxy 127.0.0.1:9140
	}
	handle {
		root * /work/public
		file_server
	}
}
"""


def configuration(step, work):
    # Only the named rehearsal has an exact set of switches. Fail closed if
    # the prose or the registry changes. Never inherit live roots or flags.
    if step not in ("step1", "step2", "step4", "step5", "fp14"):
        raise ValueError("Unknown rehearsal")
    plan = (ROOT / "docs/design/opening-plan.md").read_text()
    order = plan.split("## Recommended opening order\n", 1)[1]
    first = order.split("\n1. **", 1)[1].split("\n2. **", 1)[0]
    enabled = set(re.findall(r"`([a-z_]+)`", first))
    if enabled != {"open_copies", "proposal_pages", "proposal_rounds"} or "open signup" not in first:
        raise ValueError("Review the opening plan before running step1")
    papers = {LABEL: dict(slug=SLUG, doc=DOC, released_version=2)}
    if step == "fp14":
        # A new member can already update their own copy under open_copies.
        enabled.update(("inbox", "proposal_inbox", "paper_release"))
    if step == "step2":
        import e2e_step2 as queue
        rehearsal = plan.split("### Step 2 rehearsal", 1)[1].split("## Editor inventory", 1)[0]
        if "enable `inbox` and `review_session`" not in rehearsal:
            raise ValueError("Review the opening plan before running step2")
        enabled.update("inbox review_session proposal_checks proposal_inbox release_status".split())
        papers[queue.LABEL] = dict(slug=queue.SLUG, doc=DOC, released_version=2)
    if step == "step4":
        pilot = plan.split("## Step 4 rehearsal", 1)[1].split("\n## ", 1)[0]
        if "`error_pilot`" not in pilot or "| `error_pilot` | on |" not in plan:
            raise ValueError("Review the opening plan before running step4")
        enabled.add("error_pilot")
    extra = {}
    if step == "step5":
        if "follow released work privately" not in order or "| `following` | on |" not in plan:
            raise ValueError("Review the opening plan before running step5")
        enabled.add("following")
        extra["follow_release_api"] = str(work / "public/api")
    registry = json.loads((ROOT / "editor/config.json").read_text())["features"]
    if not enabled <= registry.keys():
        raise ValueError("Missing rehearsal switch")
    return dict(**extra, signup="open", features={key: key in enabled for key in registry},
                osos_root=str(work / "repo"), review_dir=str(work / "review"),
                roots=[dict(label=k, path=str(work / "repo/site/projects" / v["slug"]))
                       for k, v in papers.items()],
                collab_start=False, collab_port=9141,
                proposals=dict(dir=str(work / "copies"), allow=list(papers), wlf_text=False, papers=papers))


def accounts_fixture(db, labels=(LABEL,)):
    import accounts
    import identity
    accounts.initialize(db)
    identity.upgrade(db)
    uid = identity.grant(db, "author", labels)
    identity.provision(db, uid, "river-editor", "Willow", PASSWORD)


def discovery(theme):
    import papers
    wrapper = f"""<!doctype html><html lang="en" dir="ltr" data-theme="{theme}">
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="/topbar.css"><link rel="stylesheet" href="/look.css">
<link rel="stylesheet" href="/papers.css"><script defer src="/topbar.js"></script>
<body class="rp-page"><main class="rp rp-index">"""
    card = papers.paper_card(SLUG, dict(title="River observations", url=READ, questions=[],
        summary="Measuring a river.", type="Paper", status="Draft", project="/en/projects/"), "en")
    return {"/en/": wrapper + "<h1>OSOS</h1></main></body></html>",
            "/en/papers/": wrapper + "<h1>Papers</h1>" + card + "</main></body></html>"}


def public_page(theme, text=PAPER, *, pilot=False):
    import papers
    article = papers.paragraph_actions(papers.manuscript(text), READ)
    hub = f'<div id="paper-bar" data-paper="{SLUG}"></div>'
    if pilot:
        import paper_workspace
        paper = dict(url=READ, project="/en/projects/", code_url="/en/code/", summary="Measuring a river.")
        hub = papers.hub(WORK / "public", SLUG, paper, "en", {}, set(), article)
    html = f"""<!doctype html>
<html lang="en" dir="ltr" data-theme="{theme}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>River observations</title>
<link rel="stylesheet" href="/topbar.css">
<link rel="stylesheet" href="/look.css"><link rel="stylesheet" href="/papers.css">
<link rel="stylesheet" href="/paper-bar.css">
<body class="rp-page"><main class="rp rp-paper"><h1>River observations</h1>
{hub}
<article id="reading">{article}</article></main>
<script src="/bar.js"></script></body></html>"""
    return paper_workspace.copy_links(html, SLUG, "en") if pilot else html


def release(store, theme, text, version):
    # Simulate the output of an approved release in the disposable public tree.
    # The manuscript and the note queue are never sources for public answers.
    public = WORK / "public"
    article = public / READ.strip("/") / "index.html"
    article.parent.mkdir(parents=True, exist_ok=True)
    pilot = store.cfg["features"]["error_pilot"]
    article.write_text(public_page(theme, text, pilot=pilot))
    if pilot:
        import paper_repo
        nav = paper_repo.tabs(SLUG, dict(url=READ), 'en', 'issues', dict(issues=0, proposals=0, history=0))
        nav = nav.replace(' aria-label=', f' data-feed="fixes" data-edition="{version}" data-issues="0" aria-label=')
        issues = article.parent / "issues/index.html"
        issues.parent.mkdir(exist_ok=True)
        issues.write_text(f'<html lang="en"><meta charset="utf-8"><link rel="stylesheet" href="/papers.css">'
                          f'<main class="rp">{nav}<section id="repo-issues"></section></main>'
                          '<script src="/en/_app/paper-repo.js"></script></html>')
    feed = public / "api/papers" / SLUG / "activity.json"
    feed.parent.mkdir(parents=True, exist_ok=True)
    activity = dict(schema_version=1, slug=SLUG, version=dict(number=version),
                    tab_urls=dict(read=READ), propose_url=("/edit/#paper=" if pilot else "/edit/#fork=") + SLUG)
    feed.write_text(json.dumps(activity))
    store.proposals["spaces"][LABEL]["released_version"] = version
    store.cfg["proposals"]["papers"][LABEL]["released_version"] = version
    (WORK / "config.json").write_text(json.dumps(store.cfg))


def prepare(step, theme):
    # The shell runs one fresh container per cell. Set paths BEFORE the
    # editor imports the account store or the privacy scanner.
    for key in list(os.environ):
        if key.startswith(("OSOS_", "GIT_")):
            del os.environ[key]
    db = WORK / "accounts.db"
    words = WORK / "fixture-words"
    words.write_text("fixtureblocked\n")
    os.environ.update(OSOS_EDITOR_DB=str(db), OSOS_EDITOR_USERS=str(WORK / "unused.json"),
                      OSOS_EDITOR_FORCE_REMOTE="1", OSOS_PRIVACY_LISTS=str(words),
                      GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                      GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
                      GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid")
    import pw_collab_journey
    import accounts
    import server
    cfg = configuration(step, WORK)
    if step == "fp14":
        # Exercise G4 in this disposable browser fixture only.
        cfg["features"]["paragraph_comments"] = True
    db.touch(exist_ok=False)
    with accounts.connect(write=True) as conn:
        accounts_fixture(conn, cfg["proposals"]["allow"])

    config = WORK / "config.json"
    config.write_text(json.dumps(cfg))
    cfg = json.loads(config.read_text())
    from say import join_requests, notes
    notes.EDITOR = config
    join_requests.DEFAULT_PENDING = str(WORK / "pending.jsonl")
    os.environ["OSOS_NOTE_PUBLIC"] = str(WORK / "public")
    path = Path(cfg["roots"][0]["path"]) / DOC
    text = PAPER
    if step == "step2":
        import e2e_step2 as queue
        text = queue.TEXT
    for root in cfg["roots"]:
        document = Path(root["path"]) / DOC
        document.parent.mkdir(parents=True)
        document.write_text(text)
    if step == "fp14":
        (path.parent / "paper.yml").write_text(json.dumps(dict(source=DOC, title="River observations")))
        profile = WORK / "repo/data/profile.yml"
        profile.parent.mkdir()
        profile.write_text("pseudonym: Willow\n")
        (path.parent / "checks.yml").write_text(json.dumps(dict(checks=[
            dict(kind="proof-needed", state="open", text="Check the depth.", settle="Read the gauge.")])))
    for args in [("init", "-q", "-b", "main"), ("add", "."),
                 ("commit", "-qm", "Fixture paper. AI draft, not reviewed by a person."),
                 *(("tag", f"paper/{p['slug']}/v2") for p in cfg["proposals"]["papers"].values())]:
        subprocess.run(["git", *args], cwd=cfg["osos_root"], check=True)
    store = server.Store(cfg)
    assert list(store.review_papers) == cfg["proposals"]["allow"] and store.privacy_ready()
    public = WORK / "public"
    release(store, theme, text, 2)
    if step in ("step1", "fp14"):
        shutil.copy(ROOT / "shell/topbar.js", public)
        for url, html in discovery(theme).items():
            (public / url.strip("/") / "index.html").write_text(html)
    for css in ("topbar.css", "look.css", "papers.css", "paper-bar.css"):
        shutil.copy(ROOT / "shell" / css, public)
    assets = public / "en/_app"
    assets.mkdir()
    for asset in ("papers.js", "paper-repo.js", "paper-versions.css"):
        shutil.copy(ROOT / "shell" / asset, assets)
    (public / "bar.js").write_text(pw_collab_journey.build(SimpleNamespace(work=WORK)))
    return store, path


@contextmanager
def serve(store):
    import server
    edge = WORK / "Caddyfile"
    edge.write_text(CADDY)
    with ThreadingHTTPServer(("127.0.0.1", 9140), server.make_handler(store, 9140, HOST)) as http:
        threading.Thread(target=http.serve_forever, daemon=True).start()
        try:
            with subprocess.Popen(["caddy", "run", "--config", str(edge)], cwd=WORK) as proxy:
                try:
                    for _ in range(100):
                        if proxy.poll() is not None:
                            raise RuntimeError("Fixture Caddy exited")
                        try:
                            with socket.create_connection(("127.0.0.1", 9443), timeout=1):
                                break
                        except OSError:
                            time.sleep(.1)
                    else:
                        raise TimeoutError("Fixture Caddy did not start")
                    yield
                finally:
                    if proxy.poll() is None:
                        proxy.terminate()
        finally:
            http.shutdown()


def signup(page, name, capture=None, controls=None):
    controls = controls or Controls()
    form = page.locator('form[action^="/account/signup/"]')
    controls.write(form.locator('[name=name]'), name)
    controls.activate(form.get_by_role("button", name="Continue: preview my profile address", exact=True))
    controls.write(form.locator('[name=password]'), PASSWORD)
    question = form.locator("label:has([name=answer]) bdi").inner_text()
    a, b = map(int, question.split("+"))
    controls.write(form.locator('[name=answer]'), str(a + b))
    controls.activate(form.get_by_role("button", name="Join Open Source Science", exact=True))
    controls.check(page.locator("[name=saved]"))
    if capture:
        capture(page, "recovery-confirmation")
    controls.activate(page.get_by_role("button", name="Done", exact=True))


def edit(page, before, after, controls=None):
    (controls or Controls()).edit(page, before, after)


REASONS = {
    "Clarify the observations": "I named the day and observers so readers can place the report.",
    "Specify the time": "I added noon so readers know when we measured.",
    "Count the observers": "The notebook lists three observers.",
    "Name the field team": "I named the river team to distinguish it from the survey team.",
}


def propose(controls, page, summary, capture):
    controls.activate(page.locator("#btn-propose"))
    if controls.keys:
        title = page.locator("#fr-title")
        from playwright.sync_api import expect
        expect(title).to_be_focused()
        page.keyboard.press("Escape")
        title.wait_for(state="hidden")
        expect(page.locator("#btn-propose")).to_be_focused()
        controls.activate(page.locator("#btn-propose"))
    controls.write(page.locator("#fr-title"), summary)
    controls.write(page.get_by_label("What changed and why does it help?", exact=True), REASONS[summary])
    controls.check(page.locator("#fr-wording"))
    capture(page, "send-form")
    with page.expect_response(lambda r: r.request.method == "POST" and
                              r.url == ORIGIN + "/edit/api/copy") as response:
        controls.activate(page.locator("#fr-send"))
    assert response.value.ok, f"Proposal returned {response.value.status}"
    result = response.value.json()
    page.wait_for_selector("#fr-send", state="hidden")
    return result


def first_look(controls, owner, summary, number, capture, *, via_inbox=False):
    from playwright.sync_api import expect
    path = FIRST if number == 1 else SECOND
    assert owner.request.get(ORIGIN + path).status == 404, "Held proposal already numbered"
    if number != 1:
        owner.goto(ORIGIN + "/account/")
    controls.activate(owner.get_by_role("link", name="For you · First look", exact=True))
    item = owner.locator("article").filter(has_text=REASONS[summary])
    controls.check(item.locator('[value="accept"]'))
    controls.write(item.locator('[name="reason"]'), "Ready for review.")
    capture(owner, f"first-look-{number}")
    controls.activate(item.get_by_role("button", name="Confirm decision"))
    expect(item).to_have_count(0)
    if via_inbox:
        controls.activate(owner.locator('a[href^="/edit/inbox/"]'))
        row = owner.locator("dialog.for-you .for-you-row")
        expect(row).to_contain_text(summary)
        capture(owner, "admitted-inbox")
        controls.activate(row)
        expect(owner).to_have_url(ORIGIN + path)
        expect(owner.locator("h1")).to_have_text(summary)
        return owner
    # Enter the paper's actual Changes panel, then follow its numbered link.
    controls.activate(owner.locator(f'a[href="/edit/?lang=en#review={SLUG}"]'))
    link = owner.locator(f'#changes-box a[href="{path}"]')
    expect(link).to_contain_text(summary, timeout=15000)
    with owner.context.expect_page() as popup:
        controls.activate(link)
    numbered = popup.value
    expect(numbered).to_have_url(ORIGIN + path)
    expect(numbered.locator("h1")).to_have_text(summary)
    return numbered


def check_other_member(controls, page, copy, manuscript):
    import comments
    from playwright.sync_api import expect
    page.goto(ORIGIN + "/account/signup/")
    signup(page, "Cedar", controls=controls)
    expect(page).to_have_url(ORIGIN + "/account/")
    assert page.request.get(ORIGIN + "/api/me").json()["handle"] == "cedar"
    file = "/edit/api/file?" + urlencode(dict(id=copy + "/" + DOC))
    assert page.request.get(ORIGIN + file).status in (403, 404)
    assert page.request.get(ORIGIN + FIRST).status == 404
    # Both kinds of comments are closed in step 1. Send real same-origin
    # writes, since a missing button alone says nothing about authorization.
    row = comments.paragraphs(manuscript)[0]
    note = dict(action="create", id=FID, paragraph=row["id"], text="Check the river direction.")
    # The script-free account page forbids page scripts, so send the writes
    # with the browser context's own cookies and a same-origin Origin header.
    status = page.request.post(ORIGIN + "/edit/api/comments", data=note,
                               headers={"Origin": ORIGIN, "X-OSOS-Editor": "1"}).status
    assert status == 404, f"Paragraph comment returned {status}"
    status = page.request.post(ORIGIN + FIRST, form={"action": "comment", "text": "When was this measured?"},
                               headers={"Origin": ORIGIN}).status
    assert status == 404, f"Proposal comment returned {status}"
    page.goto(ORIGIN + READ)
    expect(page.locator("#paper-bar [data-copy]")).to_be_visible()
    expect(page.locator("#reading")).to_contain_text("Water flows")
    public = page.inner_text("body")
    assert all(word not in public for word in ("At noon", "Local observers", DECLINE, REVISE, copy))


def screenshot(page, name):
    page.screenshot(path=f"/shots/{name}.png", full_page=True, animations="disabled",
                    mask=[page.locator("input[type=password], pre[dir=ltr], [role=status] strong, input[name=code]")],
                    timeout=5000)


def error_journey(participant, capture, stage):
    from playwright.sync_api import expect
    from say.request_guard import PRIVATE_DETAIL

    def post(page, button, status=200):
        with page.expect_response(lambda r: r.request.method == "POST" and r.url == ORIGIN + ERRORS) as sent:
            page.get_by_role("button", name=button, exact=True).click()
        assert sent.value.status == status, (button, sent.value.status)
        assert "no-store" in sent.value.headers["cache-control"]

    def report(text):
        reader.goto(ORIGIN + READ + "#" + ANCHOR)
        actions = reader.locator("#report-" + ANCHOR)
        link = actions.get_by_role("link", name="Open an issue")
        expect(link).to_have_attribute("href", REPORT_FORM)
        capture(reader, "paragraph")
        link.click()
        if text == RETRACT:
            expect(reader.locator('form[action^="/account/login/"] [name=next]')).to_have_value(REPORT_FORM)
            reader.fill("[name=handle]", "brook")
            reader.fill("[name=password]", PASSWORD)
            reader.get_by_role("button", name="Sign in", exact=True).click()
        expect(reader).to_have_url(ORIGIN + REPORT_FORM)
        expect(reader.locator("blockquote")).to_have_text(ORIGINAL)
        reader.fill("textarea[name=text]", text)
        reader.fill("input[name=source]", SOURCE)
        if text == RETRACT:
            reader.check("input[name=ai]")
            reader.fill("input[name=model]", "Fixture model")
        reader.check("input[name=byline]")
        capture(reader, "private-report")
        post(reader, "Send privately")
        expect(reader.locator("article")).to_contain_text("Waiting for review")
        code = reader.locator('[role=status] strong').inner_text()
        assert code and code not in reader.url
        capture(reader, "receipt")
        return code

    def lookup(page, code, status=200):
        page.goto(ORIGIN + ERRORS)
        page.fill("input[name=code]", code)
        post(page, "Check status", status)
        assert code not in page.url

    def public(version, fixes):
        with visitor.expect_response(ORIGIN + FIXES) as response:
            visitor.goto(ORIGIN + READ)
        assert response.value.ok
        assert response.value.json() == dict(version=version, fixes=fixes)
        if fixes:
            beside = visitor.locator("#report-" + ANCHOR + " > p")
            expect(beside).to_contain_text(ANSWER)
            expect(beside.locator("bdi")).to_have_text("Brook")
        else:
            expect(visitor.locator("#paper-errors")).to_have_count(0)
            expect(visitor.locator("body")).not_to_contain_text(ANSWER)
        body = visitor.inner_text("body")
        assert not PRIVATE_DETAIL.search(body)
        assert all(secret not in body for secret in (RETRACT, REPORT, SOURCE, receipt, withdrawn, FID, str(WORK)))

    reader, other, owner, visitor = (participant() for _ in range(4))
    for page, name in ((reader, "Brook"), (other, "Cedar")):
        page.goto(ORIGIN + "/account/signup/")
        signup(page, name)
        expect(page).to_have_url(ORIGIN + "/account/")
    # Check that signing back in preserves the exact paragraph on the first attempt.
    reader.context.clear_cookies()
    withdrawn = report(RETRACT)
    lookup(reader, withdrawn)
    post(reader, "Withdraw report")
    lookup(reader, withdrawn)
    expect(reader.locator("article")).to_contain_text("Withdrawn")
    expect(reader.locator("article blockquote")).to_have_count(0)
    capture(reader, "withdrawn")

    receipt = report(REPORT)
    assert receipt != withdrawn
    other.goto(ORIGIN + ERRORS)
    expect(other.locator("article")).to_have_count(0)
    lookup(other, receipt, 404)
    expect(other.locator("body")).not_to_contain_text(REPORT)
    public(2, [])
    capture(visitor, "no-public-reports")

    # The first two sends count even though one was withdrawn. A duplicate
    # and two unsafe attempts consume the rest of the per-visitor window.
    for text, status in [(REPORT, 400), ("fixtureblocked", 400), ("<bad>", 400), ("Another report", 429)]:
        reader.goto(ORIGIN + REPORT_FORM)
        reader.fill("textarea[name=text]", text)
        post(reader, "Send privately", status)
    expect(reader.locator("body")).to_contain_text("Too many reports")
    capture(reader, "rate-limited")

    owner.goto(ORIGIN + "/account/login/")
    owner.fill("[name=handle]", "river-editor")
    owner.fill("[name=password]", PASSWORD)
    owner.get_by_role("button", name="Sign in", exact=True).click()
    expect(owner).to_have_url(ORIGIN + "/account/")
    owner.locator(f'a[href="{ERRORS}"]').first.click()
    queue = owner.locator("article")
    expect(queue).to_have_count(1)
    for text in (ORIGINAL, REPORT, SOURCE, "Brook"):
        expect(queue).to_contain_text(text)
    expect(queue.locator('[value="accept"]')).to_have_count(0)
    capture(owner, "private-review")

    stage(PAPER.replace(ORIGINAL, CORRECTED), 3)
    public(3, [])
    owner.reload()
    for text in (ORIGINAL, CORRECTED):
        expect(queue).to_contain_text(text)
    queue.locator('form:has([value="accept"]) textarea').fill(ANSWER)
    capture(owner, "compare-and-answer")
    post(owner, "Confirm fix and publish answer with credit")
    expect(queue).to_have_count(0)

    public(3, [dict(anchor=ANCHOR, reported=2, version=3, answer=ANSWER, credit="Brook")])
    expect(visitor.locator("#" + ANCHOR)).to_have_text(CORRECTED)
    visitor.locator('[data-tab="issues"]').click()
    panel = visitor.locator("#repo-issues .repo-entry")
    expect(panel.locator("blockquote")).to_contain_text(CORRECTED)
    for text in (ANSWER, "Brook", "reported on version 2"):
        expect(panel).to_contain_text(text)
    expect(panel.locator("a")).to_have_attribute("href", READ + "#" + ANCHOR)
    capture(visitor, "credited-correction")
    stage(PAPER, 2)
    public(2, [])
    lookup(reader, receipt)
    outcome = reader.locator("article")
    for text in ("Accepted", ANSWER, "Fixed in version 3"):
        expect(outcome).to_contain_text(text)
    expect(outcome.locator("button")).to_have_count(0)
    capture(reader, "accepted-receipt")


def update_after_decision(writer, manuscript, stage, capture, participant, owner, controls):
    """FP-14. Two proposers, one human release, then a conflicting copy update."""
    from playwright.sync_api import expect

    other = participant()
    other.goto(ORIGIN + READ)
    other.locator("#paper-bar").get_by_role("link", name="Suggest a change", exact=True).click()
    signup(other, "Cedar")
    expect(other.locator("#rich .ProseMirror")).to_contain_text("Several observers")
    edit(other, "Several observers", "Three observers", controls)
    title = "Count the observers"
    assert propose(controls, other, title, capture)["held"]
    second = first_look(controls, owner, title, 2, capture)
    second.locator('button[value="accept-all"]').click()
    second.get_by_role("link", name="Review the next edition").click()
    expect(second.locator("h1")).to_have_text("Ready for a new edition")
    for item in ("Brook", "Cedar", "Check the depth.", "Read the gauge.", "Three observers", "At noon"):
        expect(second.locator("main")).to_contain_text(item)
    expect(second.locator("main")).not_to_contain_text("Local observers")
    expect(second.locator("ol li")).to_have_count(2)
    capture(second, "author-preview")
    second.get_by_role("checkbox").check()
    fields = second.locator("form").evaluate("form => Object.fromEntries(new FormData(form))")
    second.get_by_role("button", name="Release version 3").click(timeout=75000)
    expect(second.locator("h1")).to_have_text("Released version 3", timeout=75000)
    capture(second, "confirmed-edition")
    headers = {"Origin": ORIGIN}
    again = second.request.post(second.url, form=fields, headers=headers)
    assert again.ok and "Released version 3" in again.text()
    stale = second.request.post(second.url, form=dict(fields, operation="b"*48), headers=headers)
    assert stale.status == 409
    pdf = second.request.get(second.url + "v3.pdf")
    assert pdf.ok and pdf.body().startswith(b"%PDF-")
    second.get_by_role("link", name="Versions", exact=True).click()
    expect(second.locator("#v3")).to_contain_text("Version 3 (latest)")
    text = manuscript.read_text()
    assert PAPER_OBSERVERS in text and COPY_OBSERVERS not in text and "At noon" in text
    assert subprocess.check_output(["git", "show", f"paper/{SLUG}/v3:./{DOC}"],
                                   cwd=manuscript.parent).decode() == text
    stage(text, 3)
    for page, url in ((writer, FIRST), (other, SECOND)):
        page.goto(ORIGIN + url)
        expect(page.locator("main")).to_contain_text("in the paper since version 3")
        page.goto(ORIGIN + "/account/")
        expect(page.locator("#credits")).to_contain_text("in the paper since version 3")
    capture(writer, "edition-credit")

    writer.get_by_role("link", name="For you", exact=True).click()
    expect(writer).to_have_url(re.compile(r"/account/for-you/"))
    row = writer.locator(f'.queue a[href="{FIRST}"]')
    expect(row).to_have_count(1)
    expect(row).to_contain_text("Accepted in part")
    expect(writer.locator("main")).to_contain_text("Waiting for you · 0")
    update = writer.locator(f'.queue a[href="/edit/?lang=en&update=1#fork={SLUG}"]')
    expect(update).to_have_count(1)
    expect(update).to_contain_text("1 version behind")
    capture(writer, "for-you")
    row.click()
    expect(writer.locator("main")).to_contain_text(DECLINE)
    expect(writer.get_by_role("link", name="Revise my copy")).to_be_visible()
    writer.goto(ORIGIN + "/account/for-you/")
    update.click()
    notice = writer.locator("#copybar .copy-update-notice")
    dialog = writer.locator("dialog.copy-update")
    cards = dialog.locator(".update-cards")
    expect(cards).to_have_count(1)
    for wording in (PAPER_OBSERVERS, COPY_OBSERVERS):
        expect(cards).to_contain_text(wording)
    finish = dialog.get_by_role("button", name="Finish the update")
    expect(finish).to_be_disabled()
    capture(writer, "both-changed")
    dialog.get_by_role("button", name="Combine both versions").click()
    dialog.locator("textarea").fill(COMBINED)
    with writer.expect_response("**/api/copyupdate") as saved:
        finish.click()
    assert saved.value.ok
    expected = text.replace(PAPER_OBSERVERS, COMBINED)
    assert saved.value.json()["text"].strip() == expected.strip()
    expect(dialog).to_have_count(0)
    writer.reload()
    expect(notice.get_by_role("button", name="Undo the update")).to_be_visible()
    expect(notice.get_by_role("button", name="Update my copy")).to_have_count(0)
    expect(writer.locator("#rich .ProseMirror")).to_contain_text(COMBINED)
    capture(writer, "updated-copy")
    assert manuscript.read_text() == text
    writer.goto(ORIGIN + "/account/for-you/")
    expect(row).to_have_count(1)
    expect(update).to_have_count(0)
    writer.goto(ORIGIN + READ)
    expect(writer.locator("#reading")).to_contain_text(PAPER_OBSERVERS)
    for private in (COMBINED, COPY_OBSERVERS, DECLINE, REVISE):
        expect(writer.locator("#reading")).not_to_contain_text(private)
    capture(writer, "released-paper")


def journey(browser, width, theme, manuscript, *, step2_store=None, step4_release=None, step5=False,
            fp14_release=None, keys=False):
    from playwright.sync_api import expect
    from say.request_guard import PRIVATE_DETAIL

    # With no shared typing relay the owner's editor can take six seconds
    # to fall back to ordinary saves before opening the Changes panel.
    expect.set_options(timeout=15000)

    def participant():
        context = browser.new_context(viewport=dict(width=width, height=812 if width == 375 else 900),
                                      is_mobile=width == 375, has_touch=width == 375,
                                      color_scheme=theme, locale="en-US", ignore_https_errors=True)
        page = context.new_page()
        page.context.set_default_timeout(15000)
        page.context.route("**/*", lambda route: route.continue_()
                           if route.request.url.startswith(ORIGIN + "/") else route.abort())
        return page

    count = 0

    def capture(page, name):
        nonlocal count
        count += 1
        assert page.evaluate("innerWidth") == width
        if step5:
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
            check_names(page, name)
        elif step4_release:
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
            assert page.evaluate("matchMedia('(prefers-color-scheme: dark)').matches") == (theme == "dark")
            # papers.css inherits its palette from topbar.css. An absent
            # stylesheet would otherwise produce a transparent paper in both modes.
            background = page.evaluate("getComputedStyle(document.body).backgroundColor")
            assert background == ("rgb(20, 23, 26)" if theme == "dark" else "rgb(251, 250, 247)"), name
        else:
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
            check_names(page, name)
        screenshot(page, f"{count:02}-{name}")
        print("PASS", name, flush=True)

    if step4_release:
        return error_journey(participant, capture, step4_release)

    if step5:
        import e2e_step5
        return e2e_step5.journey(participant, capture, signup, WORK / "public", ORIGIN)

    if step2_store:
        import e2e_step2
        return e2e_step2.journey(participant, capture, step2_store, manuscript, width)

    controls = Controls(keys)
    writer = participant()
    writer.goto(ORIGIN + "/en/")
    controls.activate(writer.locator("summary.ob-footh"))
    capture(writer, "site-navigation")
    controls.activate(writer.locator(".ob-foot h2 a[href='/en/papers/']"))
    expect(writer.locator(".rp-row h2")).to_have_text("River observations")
    capture(writer, "papers")
    controls.activate(writer.locator(".rp-row h2 a"))
    link = writer.locator("#paper-bar").get_by_role("link", name="Suggest a change", exact=True)
    expect(link).to_be_visible()
    assert not PRIVATE_DETAIL.search(writer.inner_text("body"))
    capture(writer, "signed-out-paper")
    menu = writer.locator(f"#{ANCHOR} + .rp-note")
    controls.activate(menu.locator("summary"))
    for kind in ("source", "ask", "problem"):
        choice = menu.locator(f'a[href*="do={kind}"]')
        controls.reach(choice)
        expect(choice).to_contain_text("Off for now")
        assert choice.get_attribute("href").startswith("/en/contribute/")
    capture(writer, "paragraph-options")
    controls.activate(menu.locator("summary"))
    controls.activate(link)
    expect(writer.locator('form[action^="/account/signup/"] [name=next]')).to_have_value(
        f"/edit/?do=copy&paper={SLUG}&lang=en")
    capture(writer, "signup")
    signup(writer, "Brook", capture, controls)
    expect(writer.locator("#copybar")).to_contain_text("Your copy of " + LABEL)
    expect(writer.locator("#rich .ProseMirror")).to_contain_text("Water flows")
    copy = writer.request.get(ORIGIN + "/edit/api/me?paper=" + SLUG).json()["proposals"]["copy"]
    assert copy
    from editor_brand import brand
    expect(writer).to_have_title("Your copy · " + brand.EN + " Writing")
    expect(writer.locator("#status-text")).to_contain_text("Last saved by the platform")
    expect(writer.locator("#top #btn-propose.primary")).to_have_text("Propose these changes")
    expect(writer.locator("#copy-nav a")).to_have_text("Back to the paper")
    expect(writer.locator("#copybar .cp-progress")).to_have_text("0 changes so far · Compare with the original")
    capture(writer, "private-copy")

    edit(writer, "Water flows", "Today water flows", controls)
    edit(writer, "Several observers", "Local observers", controls)
    expect(writer.locator("#btn-propose")).to_have_text("Propose 2 changes")
    capture(writer, "two-edits")
    summary = "Clarify the observations"
    held = propose(controls, writer, summary, capture)
    assert held["held"] and held["paragraphs"] == 2
    expect(writer.locator("#cpstate summary")).to_contain_text("Held for a first look")
    expect(writer.locator("#btn-propose")).to_have_text("Check status")
    controls.activate(writer.locator("#btn-propose"))
    expect(writer.locator("#fr-send")).to_have_count(0)
    capture(writer, "sent")
    with writer.context.expect_page() as popup:
        controls.activate(writer.locator("#cpstate .proposal-link"))
    receipt = popup.value
    expect(receipt.locator("#proposal-status")).to_contain_text("decide on each paragraph")
    capture(receipt, "waiting")
    controls.activate(receipt.get_by_role("link", name="Track replies in your account"))
    expect(receipt.locator("#submissions")).to_contain_text(REASONS[summary])
    receipt.close()
    assert manuscript.read_text() == PAPER

    owner = participant()
    owner.goto(ORIGIN + "/account/login/")
    controls.write(owner.locator("[name=handle]"), "river-editor")
    controls.write(owner.locator("[name=password]"), PASSWORD)
    controls.activate(owner.get_by_role("button", name="Sign in", exact=True))
    expect(owner).to_have_url(ORIGIN + "/account/")
    review = first_look(controls, owner, summary, 1, capture, via_inbox=bool(fp14_release))
    if review is not owner:
        owner.close()
    expect(review.locator('nav [aria-current="page"]')).to_have_text("Overview")
    expect(review.locator(".opening")).to_contain_text(REASONS[summary])
    box = review.locator(".decision")
    if fp14_release:
        expect(box).not_to_contain_text("Reviews unavailable")
        expect(box).not_to_contain_text("Checks unavailable")
        expect(review.locator(".proposal-kind")).to_have_count(1)
        expect(review.locator(".opening")).not_to_contain_text("Kind ·")
        controls.activate(review.locator('nav a[href="?tab=changes"]'))
        card = review.locator("article").filter(has_text="Today")
        controls.activate(card.get_by_text("Add a note", exact=True))
        controls.write(card.get_by_label("Note for the proposer"), "The log gives the exact time.")
        wording = "At noon water flows through the narrow channel into the river."
        controls.write(card.get_by_label("Suggested wording"), wording)
        controls.activate(card.get_by_role("button", name="Post note"))
        expect(card.locator(".paragraph-note")).to_contain_text(wording)
        expect(card.get_by_role("button", name="Use this wording")).to_have_count(0)
        capture(review, "paragraph-note")
        controls.activate(review.get_by_role("link", name="Overview"))
    expect(box.get_by_role("button", name="Accept all 2 paragraphs")).to_be_visible()
    controls.write(box.locator("textarea[name=reason]"), REVISE)
    capture(review, "ask-for-changes")
    controls.activate(box.get_by_role("button", name="Ask for changes"))
    expect(review.locator(".timeline")).to_contain_text(REVISE)
    writer.goto(ORIGIN + "/account/")
    expect(writer.locator("#submissions")).to_contain_text(REVISE)
    controls.activate(writer.locator(f'#submissions a[href="{FIRST}"]'))
    expect(writer.locator("main")).to_contain_text(REVISE)
    capture(writer, "returned")
    if fp14_release:
        controls.activate(writer.get_by_role("link", name="Read 1 paragraph note"))
        expect(writer.locator(".paragraph-note")).to_contain_text(wording)
        capture(writer, "suggested-wording")
        controls.activate(writer.get_by_role("button", name="Use this wording"))
        expect(writer.locator("#rich .ProseMirror")).to_contain_text(wording)
        assert manuscript.read_text() == PAPER
    else:
        controls.activate(writer.get_by_role("link", name="Go to my copy"))
    expect(writer.locator("#btn-propose")).to_have_text("Send round 2")
    if not fp14_release:
        edit(writer, "Today water", "At noon water", controls)
    capture(writer, "revise")
    result = propose(controls, writer, "Specify the time", capture)
    assert (result["held"], result["id"], result["number"], result["sent"]) == (False, held["id"], 1, 2)
    assert manuscript.read_text() == PAPER
    review.reload()
    expect(review.locator(".timeline")).to_contain_text("Round 2 · Sent")
    controls.activate(box.get_by_role("button", name="Accept some"))
    expect(review.locator('nav [aria-current="page"]')).to_have_text("What changed 2")
    expect(review.locator('article select[name="action"]')).to_have_count(2)
    if fp14_release:
        expect(review.locator(".paragraph-note")).to_contain_text("on round 1")
        controls.activate(review.get_by_role("button", name="Mark settled"))
        expect(review.locator(".paragraph-note")).to_contain_text("Settled")
    controls.activate(review.locator('a[href="?tab=rounds"]'))
    controls.activate(review.locator("summary").filter(has_text=re.compile(r"^Round 1 ")))
    expect(review.locator('a[href="?tab=checks"]')).to_have_count(0)
    latest, earlier = review.locator("section > div > details").all()
    expect(earlier).to_contain_text(REVISE)
    expect(earlier).to_contain_text(re.compile(r"Asked for changes by Willow · \d{4}-\d{2}-\d{2}"))
    for submission, wording in ((latest, "At noon"), (earlier, "Today")):
        cards = submission.locator(":scope > article")
        expect(cards).to_have_count(2)
        expect(cards.first.locator("ins").first).to_contain_text(wording)
        expect(cards.last.locator("ins").first).to_contain_text("Local")
        expect(cards.last).to_be_visible()
    comparison = latest.locator("details")
    toggle = comparison.get_by_text("What changed since round 1", exact=True)
    expect(comparison.locator("article")).to_be_hidden()
    capture(review, "rounds")
    controls.activate(toggle)
    expect(comparison.locator("article")).to_have_count(1)
    expect(comparison.locator("del")).to_contain_text("Today")
    expect(comparison.locator("ins")).to_contain_text("At noon")
    controls.activate(review.get_by_role("link", name="Review in editor"))
    rows = review.locator("#changes-box .chpara")
    expect(rows).to_have_count(2)
    accept = rows.filter(has_text="At noon").locator("form.decision")
    controls.choose(accept.locator("select"), "Accept")
    controls.write(accept.locator("textarea"), "The log confirms the time.")
    with review.expect_response("**/api/changedecide") as accepted:
        controls.activate(accept.locator("button"))
    assert accepted.value.ok
    expect(rows.locator(".chstate")).to_have_text("Accepted")
    capture(review, "accepted-paragraph")
    reject = rows.filter(has_text="Local observers").locator("form.decision")
    controls.choose(reject.locator("select"), "Decline")
    controls.write(reject.locator("textarea"), DECLINE)
    capture(review, "decline-with-reason")
    with review.expect_response("**/api/changedecide") as declined:
        controls.activate(reject.locator("button"))
    assert declined.value.ok
    expected = PAPER.replace("Water flows", "At noon water flows")
    assert manuscript.read_text().strip() == expected.strip()
    log = subprocess.check_output(["git", "log", "main", "--format=%B"], cwd=manuscript.parent, text=True)
    assert log.splitlines().count("Account-credit: brook") == 1, "Missing or duplicate Git credit"
    assert DECLINE not in log
    writer.reload()
    expect(writer.locator("#cpstate summary")).to_contain_text("Accepted 1 · Not accepted 1 · Sent, waiting 0")
    expect(writer.locator("#cpstate summary")).to_contain_text(DECLINE)
    capture(writer, "copy-outcome")
    writer.goto(ORIGIN + "/account/")
    credit = "Accepted edits credited to Brook."
    expect(writer.locator("#submissions")).to_contain_text(credit)
    capture(writer, "account-credit")
    if fp14_release:
        return update_after_decision(writer, manuscript, fp14_release, capture, participant, review, controls)
    controls.activate(writer.locator(f'#submissions a[href="{FIRST}"]'))
    for evidence in ("Accepted in part", DECLINE, credit):
        expect(writer.locator("main")).to_contain_text(evidence)
    controls.reach(writer.get_by_role("link", name="Revise my copy"))
    capture(writer, "proposal-receipt")

    writer.goto(ORIGIN + READ)
    controls.activate(writer.get_by_role("link", name="My copies and proposals"))
    expect(writer.locator("#submissions")).to_contain_text(DECLINE)
    capture(writer, "returning")
    controls.activate(writer.locator("#copies a").first)
    # The second proposal should not repeat the rejected description.
    edit(writer, "Local observers", "Several observers", controls)
    edit(writer, "The field team", "The river team", controls)
    summary = "Name the field team"
    another = propose(controls, writer, summary, capture)
    assert another["held"] and another["id"] != held["id"]
    expect(writer.locator("#cpstate summary")).to_contain_text("Held for a first look")
    capture(writer, "second-proposal")
    numbered = first_look(controls, review, summary, 2, capture)
    capture(numbered, "second-admitted")
    assert manuscript.read_text().strip() == expected.strip()
    other = participant()
    check_other_member(controls, other, copy, expected)
    capture(other, "comments-closed")


def run(step, width, theme, mode=""):
    if mode and (mode != "keys" or step != "step1" or width not in (375, 1366)):
        raise ValueError("Invalid keyboard case")
    from playwright.sync_api import sync_playwright
    if ROOT != Path("/src") or not Path("/.dockerenv").exists() or not __debug__:
        raise RuntimeError("Run tests/e2e_journey.sh in its isolated container")
    store, manuscript = prepare(step, theme)
    with serve(store), sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            def stage(text, version):
                if step == "fp14":
                    assert store.proposals["spaces"][LABEL]["released_version"] == version
                release(store, theme, text, version)
            journey(browser, width, theme, manuscript, keys=mode == "keys",
                    fp14_release=stage if step == "fp14" else None,
                    step5=step == "step5", step2_store=store if step == "step2" else None,
                    step4_release=stage if step == "step4" else None)
        except Exception:
            # Keep the original assertion even if a page itself has crashed.
            for i, context in enumerate(browser.contexts):
                for j, page in enumerate(context.pages):
                    try:
                        screenshot(page, f"failure-{i}-{j}")
                    except Exception:
                        pass
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    run(sys.argv[1], int(sys.argv[2]), *sys.argv[3:])
