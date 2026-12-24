"""Run tests/run_collab_walk.sh or python3 -B tests/pw_collab_journey.py
with cached editor/node_modules, Node, Playwright and Chromium. --offline runs
the same fixture through Store without sockets or browser dependencies.
No target URL is accepted. Screenshots go to a fresh temporary directory.
"""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
EDITOR = ROOT / "editor"
sys.path[:0] = [str(EDITOR), str(ROOT / "tools")]
LABEL, SLUG, DOC = "River paper", "river-study", "river.md"
FID = LABEL + "/" + DOC
TEXT = """# River study

## Abstract

Water flows through the narrow channel into the river.

Several observers recorded the direction of the current.

## Method

The field team measured depth at the bridge.
"""
WHY = "Keep the original wording here."


class Fixture:
    def __init__(self, work, *, label=LABEL, slug=SLUG, doc=DOC, reports=False, live=False):
        self.live = live
        self.slug, self.fid = slug, label + "/" + doc
        self.work = work
        words = work / "words"
        words.write_text("fixtureblocked\n")
        for key in list(os.environ):
            if key.startswith(("OSOS_", "GIT_")):
                del os.environ[key]
        os.environ.update(OSOS_EDITOR_USERS=str(work / "users.json"),
                          OSOS_PRIVACY_LISTS=str(words), OSOS_EDITOR_FORCE_REMOTE="1",
                          GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                          GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
                          GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid")
        import server
        self.repo = work / "repo"
        self.path = self.repo / "site/projects" / slug / doc
        self.path.parent.mkdir(parents=True)
        self.path.write_text(TEXT)
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-qm", "Fixture paper. AI draft, not reviewed by a person.")
        # Bring across switches only. All paths, accounts and ports are local fixtures.
        config = dict(
            osos_root=str(self.repo), reader_reports=reports,
            roots=[dict(label=label, path=str(self.path.parent))],
            review_dir=str(work / "review"), paragraph_comments=True, collab_start=False,
            proposals=dict(dir=str(work / "copies"), allow=[label],
                           papers={label: dict(slug=slug, doc=doc)}))
        if live:
            config["features"] = json.loads((EDITOR / "config.json").read_text())["features"]
        self.store = server.Store(config)
        assert self.store.review_papers.keys() == {label}

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True)

    def render(self):
        import papers
        accepted = self.git("show", "HEAD:" + self.path.relative_to(self.repo).as_posix())
        return f'<div id="paper-bar" data-paper="{self.slug}"></div><article id="reading">' + (
            papers.manuscript(accepted) + '</article><script src="/bar.js"></script>')

    def check_credit(self):
        body = self.git("log", "-1", "--grep=^Change: accept$", "--format=%B")
        for line in ("Suggested-by: Dana Reviewer", "Change-request: ", "Made-by: person"):
            assert line in body, line
        html = self.render()
        assert "Firstly" in html and "Secondly" not in html and "{>>" not in html
        assert WHY not in html and FID not in html and str(self.work) not in html


def invite(name, role):
    import auth
    return auth.create(name, role, [LABEL], start=FID)[1]


def offline(f):
    import auth
    import comments
    import server
    s = f.store

    def sign(name, role):
        user, cookie = auth.redeem(invite(name, role))
        assert auth.user_for_cookie(cookie)["id"] == user["id"]
        return user

    owner = sign("Ola Owner", "author")
    peer = sign("Ari Writer", "author")
    rev = sign("Dana Reviewer", "reviewer")
    base = s.read(FID, user=owner)
    for user, before, after in [(owner, "depth", "water depth"), (peer, "bridge", "old bridge")]:
        current = s.read(FID, user=user)
        s.collab_write(FID, current["text"].replace(before, after), current["version"],
                       current["text"], [user["id"]])
    s.flush()
    assert "water depth at the old bridge" in f.render()
    assert not comments.available(s, dict(rev, roots=[]))

    def post(user, **data):
        return comments.request(s, user, dict(id=FID, **data), True, server.Api)["threads"][0]

    row = comments.paragraphs(f.path.read_text())[0]
    t = post(rev, action="create", kind="error", paragraph=row["id"],
             quote="narrow channel", text="Check this description.")
    post(owner, action="reply", thread=t["id"], text="Checked.")
    assert post(owner, action="resolve", thread=t["id"])["state"] == "resolved"
    copy = s.copy_start(rev)
    doc = s.read(copy["start"], user=rev)
    edited = doc["text"].replace("Water flows", "{++Firstly, ++}Water flows").replace(
        "Several observers", "{++Secondly, ++}Several observers")
    s.save(copy["start"], edited, doc["version"], None, rev)
    status = s.copy_status(rev, copy["copy"])
    sent = s.send_change(rev, dict(copy=copy["copy"], fingerprint=status["fingerprint"],
                                  summary="Clarify order", wording_only=True, ai=False))
    assert "Firstly" not in f.render()
    changes = sorted((t for t in s.thread_list(FID) if t.get("change") == sent["id"]),
                     key=lambda t: t["para"])
    s.seen_file.write_text(json.dumps({rev["id"]: {copy["start"]: "2000-01-01"}}))
    a, b = changes
    s.change_decide(FID, owner, dict(status="accepted", tids=[a["id"]]))
    s.change_decide(FID, owner, dict(status="rejected", tids=[b["id"]], reason=WHY))
    f.check_credit()
    notice = s.since(rev, copy["start"])
    assert notice["mine"]["accepted"] == notice["mine"]["declined"] == 1
    assert notice["reasons"] == [WHY]
    rows = s.proposal_status(rev, sent["id"])["paragraphs"]
    assert [r["state"] for r in rows] == ["accepted", "declined"] and rows[1]["reason"] == WHY
    assert any(p["author"] == rev["name"] for p in s.blame(FID, rev)["paragraphs"])
    oldest = s.history(FID, owner)["commits"][-1]
    old = s.read(FID, rev=oldest["hash"], user=owner)
    now = s.read(FID, user=owner)
    s.save(FID, old["text"], now["version"], now["text"], owner)
    s.flush()
    assert f.path.read_text() == base["text"] and "Firstly" not in f.render()
    marked = TEXT.replace("narrow channel", "{==narrow channel==}{>>c12345<<}")
    s.save(FID, marked, s.read(FID, user=rev)["version"], TEXT, rev)
    s.thread_action(FID, rev, dict(action="new", type="error", quote="narrow channel",
                                  tid="c12345", text="Check width."))
    s.thread_action(FID, owner, dict(action="reply", tid="c12345", text="Checked."))
    s.thread_action(FID, owner, dict(action="resolve", tid="c12345"))
    issue = next(t for t in s.thread_list(FID) if t["id"] == "c12345")
    assert issue["type"] == "error" and issue["status"] == "resolved"
    assert issue["quote"] == "narrow channel" and f.path.read_text() == TEXT
    print("PASS offline fixture through restore and selection report")


def build(f):
    import server
    server.STATIC = f.work / "static"
    shutil.copytree(EDITOR / "static", server.STATIC)
    cmd = shlex.split(json.loads((EDITOR / "package.json").read_text())["scripts"]["build"])
    cmd[0] = str(EDITOR / "node_modules/.bin/esbuild")
    cmd[cmd.index("--outfile=static/app.js")] = "--outfile=" + str(server.STATIC / "app.js")
    subprocess.run(cmd, check=True, cwd=EDITOR)
    words = json.loads((EDITOR / "writer.yml").read_text())
    return (ROOT / "shell/paper-bar.js").read_text().replace("/*WRITER_WORDS*/null", json.dumps(words))


def serve(f, callback):
    import server
    bar = build(f)
    with ThreadingHTTPServer(("127.0.0.1", 0), None) as http:
        port = http.server_port
        origin = f"http://127.0.0.1:{port}"
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            f.store.collab_port = sock.getsockname()[1]

        class Site(server.make_handler(f.store, port, "fixture.invalid")):
            def do_GET(self):
                if self.path in (f"/en/papers/{f.slug}/", f"/fa/papers/{f.slug}/"):
                    lang = self.path.split("/")[1]
                    css = "\n".join((ROOT / "shell" / name).read_text() for name in
                                    ("ds.css", "look.css", "papers.css", "paper.css", "paper-bar.css"))
                    lists = '<div id="paper-lists" hidden></div>' if lang == "fa" else ""
                    html = (f'<!doctype html><html lang="{lang}"><meta charset="utf-8">'
                            '<meta name="viewport" content="width=device-width">'
                            f'<style>{css}</style><body class="rp-page"><main class="rp">'
                            f'<section class="rp-paper"><h1>River study</h1>{lists}{f.render()}'
                            '</section></main></body></html>')
                    return self.send(200, html.encode(), "text/html")
                if self.path == "/bar.js":
                    return self.send(200, bar.encode(), "application/javascript")
                if self.path == f"/api/papers/{f.slug}/activity.json":
                    link = "/edit/#" + quote(f.fid, safe="")
                    return self.send(200, dict(version=dict(number=1), propose_url=link + "&go=propose",
                                               report_url=link + "&raise=error"))
                if self.path.startswith("/edit/"):
                    self.path = self.path[5:]
                super().do_GET()

            def do_POST(self):
                if self.path.startswith("/edit/en/papers/"):
                    # Model TLS termination only for same-origin fixture forms.
                    assert self.headers["Origin"] == origin
                    self.headers.replace_header("Origin", origin.replace("http:", "https:"))
                    self.headers["X-Forwarded-Proto"] = "https"
                    self.headers["X-Forwarded-Prefix"] = "/edit"
                if self.path.startswith("/edit/"):
                    self.path = self.path[5:]
                super().do_POST()

        http.RequestHandlerClass = Site
        threading.Thread(target=http.serve_forever, daemon=True).start()
        env = dict(os.environ, PORT=str(f.store.collab_port), PY=origin,
                   SECRET_FILE=str(f.store.secret_file))
        try:
            with subprocess.Popen([os.environ.get("NODE", "node"), "collab/server.mjs"],
                                  cwd=EDITOR, env=env) as relay:
                try:
                    callback(origin)
                finally:
                    relay.terminate()
                    try:
                        relay.wait(5)
                    except subprocess.TimeoutExpired:
                        relay.kill()
        finally:
            http.shutdown()


def browser(f, scenario=None):
    from playwright.sync_api import sync_playwright

    def start(origin):
        with sync_playwright() as pw:
            (scenario or drive)(pw, f, origin)

    serve(f, start)


def discussion(page, *, shortcut=False):
    if shortcut:
        page.keyboard.press("Control+Alt+m")
    else:
        page.locator("#toolbar").get_by_role("button", name="Comment", exact=True).click()
    return page.get_by_role("dialog", name="Review", exact=True)


def discussion_action(page, panel, name):
    # A copy or live edit can still be saving when the panel opens.
    prompt = json.loads((EDITOR / "writer.yml").read_text())["en"]["confirm"]

    def confirm(dialog):
        if dialog.type == "confirm" and dialog.message == prompt:
            dialog.accept()
        else:
            dialog.dismiss()
            raise AssertionError("Unexpected editor dialog")

    page.on("dialog", confirm)
    try:
        panel.get_by_role("button", name=name, exact=True).click()
    finally:
        page.remove_listener("dialog", confirm)


def drive(pw, f, origin, width=1440, shots=None):
    from playwright.sync_api import expect
    shots = shots or Path(tempfile.mkdtemp(prefix="collab-shots-"))
    print("Screenshots", shots, flush=True)
    reading = origin + "/en/papers/river-study/"
    rich = "#rich .ProseMirror"
    expect.set_options(timeout=15000)

    def shot(page, name):
        print(name, flush=True)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
        page.screenshot(path=shots / (name + ".png"), animations="disabled", full_page=True)

    def sign(name, role):
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": 844 if width == 390 else 940},
                                has_touch=width == 390)
        page.context.set_default_timeout(12000)
        page.context.route("**/*", lambda route: route.continue_()
                           if route.request.url.startswith(origin + "/") else route.abort())
        page.add_init_script("localStorage.setItem('osos-editor-view','rich')")
        page.goto(origin + "/i/" + invite(name, role))
        page.wait_for_selector(rich + " p")
        if role == "reviewer":
            page.click("#welcome button")
        return page

    def insert(page, match, text):
        page.locator(rich + " > p").filter(has_text=match).first.click()
        page.keyboard.press("Home")
        page.keyboard.type(text)

    rev = sign("Dana Reviewer", "reviewer")
    rev.goto(reading)
    target = rev.locator("#p-abstract-1")
    expect(target).to_contain_text("Water flows")
    target.locator(".pb-suggest a").wait_for(state="attached")
    if width == 390:
        target.locator(".pb-suggest button").click()
    else:
        target.hover()
    shot(rev, "01-reading")
    owner = sign("Ola Owner", "author")
    peer = sign("Ari Writer", "author")
    for page in (owner, peer):
        expect(page.locator("#live-ind")).to_have_text("Live")
    insert(owner, "field team", "Field notes. ")
    insert(peer, "field team", "Day one. ")
    for page in (owner, peer):
        expect(page.locator(rich)).to_contain_text("Field notes.")
        expect(page.locator(rich)).to_contain_text("Day one.")
        expect(page.locator("#people .av:not(.me)").first).to_be_visible()
        expect(page.locator("#bars .pbar").first).to_be_attached()
    with owner.expect_response("**/api/thread") as saved:
        owner.keyboard.press("Control+s")
    assert saved.value.ok
    message = f.git("log", "-1", "--format=%B")
    for writer in ("Ari Writer", "Ola Owner"):
        assert message.count("Co-authored-by: " + writer + " <") == 1, message
    shot(owner, "02-live")
    if f.live:
        # The checked-in switches use inline marks on the shared manuscript.
        # Resolve the mark before proposing a replacement for the same words.
        peer.locator(rich + " > p").first.click()
        peer.keyboard.press("Home")
        peer.keyboard.press("Control+Shift+ArrowRight")
        peer.keyboard.press("Control+Alt+m")
        peer.fill(".draft-in", "Check this description.")
        peer.keyboard.press("Enter")
        card = peer.locator(".card.type-comment:not(.draft)").filter(has_text="Check this description.")
        expect(card).to_be_visible()
        shot(peer, "02a-comment")
        owner.reload()
        expect(owner.locator("#live-ind")).to_have_text("Live")
        if width == 390:
            owner.click("#toolbar .review-list-open")
        card = owner.locator(".card.type-comment:not(.draft)").filter(has_text="Check this description.")
        card.locator(".reply-in").fill("Checked.")
        owner.keyboard.press("Enter")
        expect(card).to_contain_text("Checked.")
        shot(owner, "02b-reply")
        card.get_by_role("button", name="Resolve", exact=True).click()
        expect(owner.locator("#toast")).to_contain_text("Comment resolved")
        shot(owner, "02c-resolved")
    peer.close()
    target.locator(".pb-suggest a").click()
    expect(rev.locator("#rich .reading-target")).to_contain_text("Water flows")
    expect(rev.locator("#mode-switch [data-mode=suggest].on")).to_be_visible()
    insert(rev, "Water flows", "Firstly, ")
    insert(rev, "Several observers", "Secondly, ")
    expect(rev.locator("#rich .sg-add").first).to_contain_text("Firstly")
    expect(rev.locator("#top #btn-propose.primary")).to_have_text("Propose 2 changes")
    expect(rev.locator("#cp-count")).to_have_text("2 changes so far")
    expect(rev.locator("#toolbar .review-list-open, #copybar button, #paper-tools .resume")).to_have_count(0)
    expect(rev.locator("#copy-nav")).to_have_text("Back to the paper")
    shot(rev, "03-copy")
    if not f.live:
        # Quote saved words even though this paragraph now has a suggested prefix.
        rev.locator(rich + " > p").filter(has_text="Water flows").click()
        rev.keyboard.press("Home")
        for _ in "Firstly, ":
            rev.keyboard.press("ArrowRight")
        for _ in range(8):  # a suggestion boundary can absorb one key press
            if rev.evaluate("getSelection().toString()") == "Water":
                break
            rev.keyboard.press("Shift+ArrowRight")
        panel = discussion(rev)
        expect(panel.locator("blockquote")).to_have_text("Water")
        panel.get_by_label("Start a thread").fill("Check this description.")
        discussion_action(rev, panel, "Send comment")
        expect(panel.locator("article")).to_contain_text("Check this description.")
        shot(rev, "03a-comment")
        panel.get_by_text("Close", exact=True).click()
        owner.locator(rich + " > p").filter(has_text="Water flows").click()
        panel = discussion(owner)
        expect(panel.locator("blockquote").first).to_have_text("Water flows through the narrow channel into the river.")
        card = panel.locator("article").filter(has_text="Check this description.")
        card.locator("summary").click()
        expect(card.locator("blockquote")).to_have_text("Water")
        card.get_by_label("Reply", exact=True).fill("Checked.")
        discussion_action(owner, panel, "Reply")
        expect(card).to_contain_text("Checked.")
        shot(owner, "03b-reply")
        card.locator("summary").click()
        discussion_action(owner, panel, "Resolve")
        expect(card).to_contain_text("Resolved")
        shot(owner, "04-thread")
        panel.get_by_text("Close", exact=True).click()
    rev.click("#btn-propose")
    rev.fill("#fr-summary", "Clarify order")
    rev.check("#fr-wording")
    if f.live:
        rev.fill("#fr-title", "Clarify the order of observations")
    rev.locator("#toast.show").wait_for(state="hidden")
    shot(rev, "04a-send")
    if f.live:
        send = rev.locator("#fr-send")
        expect(send).to_have_text("Check before sending")
        send.click()
        expect(rev.locator("form:has(#fr-send) [role=status] li")).to_have_count(7)
        send.scroll_into_view_if_needed()
        shot(rev, "04b-checks")
        send.click()
        url = origin + "/edit/en/papers/river-study/changes/1/"
        expect(rev).to_have_url(url)
        status = rev
        expect(status.locator(".timeline")).to_contain_text("Check this description.")
        expect(status.locator(".timeline")).to_contain_text("Checked.")
        expect(status.locator(".timeline article").filter(has_text="Check this description.")).to_contain_text("Ari Writer")
        expect(status.locator(".timeline article").filter(has_text="Checked.")).to_contain_text("Ola Owner")
        shot(status, "04c-proposal")
        owner.reload()
        owner.click("#btn-changes")
        expect(owner.locator('.chcard a[href$="/changes/1/"]')).to_be_visible()
        shot(owner, "04d-open-proposal")
        with owner.context.expect_page() as popup:
            owner.locator('.chcard a[href$="/changes/1/"]').click()
        review = popup.value
        expect(review).to_have_url(url)
        expect(review.locator(".timeline")).to_contain_text("Check this description.")
        shot(review, "05-review")
        for step, choice, why in [("a", "Accept", "The evidence supports this edit."), ("b", "Decline", WHY)]:
            review.locator('a[href="?tab=changes"]').first.click()
            form = review.locator('form:has(select[name=action])').first
            form.locator("select").select_option(label=choice)
            form.locator("textarea").fill(why)
            shot(review, "05" + step + "-" + choice.lower())
            with review.expect_response(lambda r: r.request.method == "POST") as decision:
                form.locator("button").click()
            assert decision.value.status == 303, decision.value.status
            expect(review.locator(".timeline")).to_contain_text(why)
        status.reload()
        expect(status.locator(".timeline")).to_contain_text(WHY)
        expect(status.locator(".timeline")).to_contain_text("Check this description.")
    else:
        rev.click("#fr-send")
        expect(rev.locator(".proposal-link")).to_be_visible()
        shot(rev, "04b-sent")
        with rev.context.expect_page() as popup:
            rev.click(".proposal-link")
        status = popup.value
        expect(status.locator(".proposal-diff ins").first).to_contain_text("Firstly")
        shot(status, "04c-proposal")
        owner.reload()
        owner.click("#btn-changes")
        expect(owner.locator(".chpara .ad").first).to_contain_text("Firstly")
        shot(owner, "05-review")
        with owner.expect_response("**/api/changedecide"):
            form = owner.locator(".chpara form.decision").first
            form.locator("select").select_option(label="Accept")
            form.locator("textarea").fill("The evidence supports this edit.")
            shot(owner, "05a-accept")
            form.locator("button").click()
        if not owner.is_visible("#changes-box"):
            owner.click("#btn-changes")
        form = owner.locator(".chpara form.decision").first
        form.locator("select").select_option(label="Decline")
        form.locator("textarea").fill(WHY)
        shot(owner, "05b-decline")
        with owner.expect_response("**/api/changedecide"):
            form.locator("button").click()
        status.reload()
        expect(status.locator("section[data-state=accepted]")).to_contain_text("Firstly")
        expect(status.locator("section[data-state=declined]")).to_contain_text(WHY)
    shot(status, "06-outcome")
    f.check_credit()
    rev.goto(reading)
    expect(rev.locator("#reading")).to_contain_text("Firstly")
    shot(rev, "07-render")
    owner.reload()
    expect(owner.locator("#rich .ProseMirror")).to_contain_text("Firstly")   # History does nothing until a file is open
    if width == 390:
        owner.click("#btn-more")
        owner.locator(".more-row").filter(has_text="Earlier versions").click()
    else:
        owner.click("#btn-history")
    expect(owner.locator(".hdetail h3")).to_be_visible()
    shot(owner, "07a-history")
    owner.click("#btn-who")
    expect(owner.locator(".whodoc")).to_contain_text("Dana Reviewer")
    shared = owner.locator(".whodoc .wp").filter(has_text="field team")
    for writer in ("Ari Writer", "Ola Owner"):
        expect(shared.locator(".wname")).to_contain_text(writer)
    shared.scroll_into_view_if_needed()
    shot(owner, "08-blame")
    owner.click("#btn-who")
    owner.locator(".hrow").last.click()
    expect(owner.locator(".hdetail h3")).to_contain_text("Fixture paper")
    restore = owner.get_by_text("Restore this version", exact=True)
    restore.scroll_into_view_if_needed()
    shot(owner, "08a-old-version")
    restore.click()
    owner.keyboard.press("Control+s")
    # Keep Playwright pumping intercepted requests during the async restore.
    expect(owner.locator("#toast")).to_have_text("Version restored and saved.")
    assert f.path.read_text() == TEXT, "Restore did not persist"
    assert f.git("show", "HEAD:site/projects/river-study/river.md") == TEXT
    owner.reload()
    expect(owner.locator("#live-ind")).to_have_text("Live")
    expect(owner.locator(rich)).to_contain_text("Water flows")
    expect(owner.locator(rich)).not_to_contain_text("Firstly")
    shot(owner, "08b-restored")
    rev.goto(reading)
    owner.locator(rich + " > p").first.click()
    owner.keyboard.press("Home")
    owner.keyboard.press("Control+Shift+ArrowRight")
    if f.live:
        owner.keyboard.press("Control+Alt+m")
        owner.fill(".draft-in", "Check the term.")
        owner.keyboard.press("Enter")
        expect(owner.locator(".card.type-comment:not(.draft)").filter(has_text="Check the term.")).to_be_visible()
    else:
        panel = discussion(owner, shortcut=True)
        expect(panel.locator("blockquote").first).to_have_text("Water")
        panel.get_by_label("Start a thread").fill("Check the term.")
        discussion_action(owner, panel, "Send comment")
        expect(panel.locator("article").filter(has_text="Check the term.")).to_be_visible()
    shot(owner, "09-selection")
    rev.locator("#p-abstract-1 .pb-report").click()
    rev.fill(".draft-in", "Check the width against the source.")
    rev.keyboard.press("Enter")
    expect(rev.locator(".card.type-error:not(.draft)").first).to_contain_text("Check the width")
    shot(rev, "10-error")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--width", type=int, choices=(390, 1440))
    parser.add_argument("--live-switches", action="store_true", help="Use only the feature map from config.json")
    parser.add_argument("--shots", type=Path)
    args = parser.parse_args()
    if args.offline and args.live_switches:
        parser.error("--offline runs the classic Store fixture")
    if not args.offline and not args.width:
        shots = args.shots or Path(tempfile.mkdtemp(prefix="collab-shots-"))
        # Authentication and privacy modules cache fixture paths on import.
        for mode in (("live",) if args.live_switches else ("classic", "live")):
            for width in ("1440", "390"):
                subprocess.run([sys.executable, "-B", __file__, "--width", width,
                                "--shots", str(shots / (mode + "-" + width)),
                                *(["--live-switches"] if mode == "live" else [])], check=True)
    else:
        with tempfile.TemporaryDirectory(prefix="collab-fixture-") as directory:
            fixture = Fixture(Path(directory), live=args.live_switches)
            if args.offline:
                offline(fixture)
            else:
                browser(fixture, lambda *a: drive(*a, width=args.width, shots=args.shots))
                print("PASS", "live switches" if args.live_switches else "classic", args.width)
