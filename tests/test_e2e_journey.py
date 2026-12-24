"""Offline checks for the Docker rehearsal. No services, sockets or disk database."""
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import unittest
from unittest.mock import Mock, call, patch
from urllib.parse import urlencode

import e2e_journey as walk
import test_copy_update
import test_err_pilot
import test_journey_fix
import test_open_step1
from test_journey_fix import Browser, PAGE, soup
from test_open_signup import SignupFixture, proposals

RUNNER = walk.ROOT / "tests/e2e_journey.sh"


class Keyboard(unittest.TestCase):
    def test_matrix(self):
        # Exercise the actual dispatch without creating files or starting Docker.
        script = RUNNER.read_text().split("rows=()", 1)[1]
        stub = """
        mkdir() { return 0; }
        docker() { echo "case ${@: -4}"; }
        failed=0
        """
        for step in ("step1", "step2", "step4", "step5", "fp14"):
            result = subprocess.check_output(["bash", "-c", stub + script, "bash", step], text=True)
            cases = [line.split()[1:] for line in result.splitlines() if line.startswith("case ")]
            expected = [[step, width, theme] for width in ("375", "1366") for theme in ("light", "dark")]
            if step == "step1":
                expected += [[step, width, theme, "keys"] for width in ("375", "1366") for theme in ("light", "dark")]
            self.assertEqual(cases, expected)

    def test_unnamed_control_fails_even_among_named_controls(self):
        page = Mock()
        session = page.context.new_cdp_session.return_value
        nodes = [dict(ignored=False, role=dict(value="link"), name=dict(value="Make your copy")),
                 dict(ignored=True, role=dict(value="button"))]
        session.send.return_value = dict(nodes=nodes)
        walk.check_names(page, "paper")
        nodes.append(dict(ignored=False, role=dict(value="textbox"), name=dict(value=" ")))
        with self.assertRaisesRegex(AssertionError, "copy.*textbox"):
            walk.check_names(page, "copy")
        self.assertEqual(session.detach.call_count, 2)

    def test_keyboard_input_and_trapped_focus(self):
        controls = walk.Controls(keys=True)
        target = Mock(spec=["page", "evaluate", "input_value", "is_checked"])
        target.evaluate.side_effect = [False, True, True, True]
        target.is_checked.side_effect = [False, True]
        target.input_value.side_effect = ["AB", "New"]
        keyboard = target.page.keyboard
        with patch.dict("sys.modules", {"playwright.sync_api": Mock()}):
            controls.write(target, "New")
            controls.check(target)
            controls.activate(target)
            self.assertEqual(keyboard.method_calls, [
                call.press("Tab"), call.press("ArrowLeft"), call.press("ArrowLeft"),
                call.press("Shift+ArrowRight"), call.press("Shift+ArrowRight"),
                call.type("New"), call.press("Space"), call.press("Enter")])
            target.evaluate.side_effect = None
            target.evaluate.return_value = False
            with self.assertRaisesRegex(AssertionError, "Tab could not reach"):
                controls.activate(target)


class Journey(unittest.TestCase):
    def test_isolated_step_and_public_fixture(self):
        cfg = walk.configuration("step1", walk.WORK)
        self.assertEqual({k for k, v in cfg["features"].items() if v}, set(test_open_step1.FLAGS))
        self.assertEqual(cfg["proposals"]["allow"], [walk.LABEL])
        self.assertFalse(cfg["proposals"]["wlf_text"])
        self.assertNotIn("/home/", json.dumps(cfg))
        self.assertNotIn("public_host", cfg)
        with self.assertRaises(ValueError):
            walk.configuration("unknown", walk.WORK)
        for theme in ("light", "dark"):
            pages = walk.discovery(theme)
            self.assertTrue(soup(pages["/en/"]).select_one('script[src="/topbar.js"]'))
            self.assertEqual(soup(pages["/en/papers/"]).select_one(".rp-row h2 a")["href"], walk.READ)
            page = soup(walk.public_page(theme))
            self.assertEqual(page.html["data-theme"], theme)
            self.assertTrue(page.select_one('link[rel="stylesheet"][href="/topbar.css"]'))
            self.assertEqual(page.select_one("#paper-bar")["data-paper"], walk.SLUG)
            self.assertEqual(len(page.select('#reading p[id^="p-"]')), 3)
            menu = page.select_one(f"#{walk.ANCHOR} + .rp-note")
            for kind in ("source", "ask", "problem"):
                choice = menu.select_one(f'a[href*="do={kind}"]')
                self.assertIn("Off for now", choice.text)
                self.assertTrue(choice["href"].startswith("/en/contribute/"))
            self.assertNotIn(walk.FID, str(page))
            self.assertNotIn(str(walk.WORK), str(page))

    def test_cli_fails_closed_before_docker(self):
        subprocess.run(["bash", "-n", RUNNER], check=True)
        for args in [[], ["step3", "shots"], ["fp14", "../other"], ["step2", ".."], ["step2", "/"], ["step1", ".."], ["step1", "/"],
                     ["step5", "../other"], ["step4", "../other"], ["step4", "/"], ["step4", "shots:other"]]:
            self.assertEqual(subprocess.run([RUNNER, *args], capture_output=True).returncode, 2)

    @unittest.skipUnless(shutil.which("caddy"), "No local Caddy binary")
    def test_proxy_adapts_without_installing_trust_or_listening(self):
        data = json.loads(subprocess.check_output(
            ["caddy", "adapt", "--config", "-", "--adapter", "caddyfile"],
            input=walk.CADDY, text=True))
        self.assertTrue(data["admin"]["disabled"])
        servers = list(data["apps"]["http"]["servers"].values())
        self.assertEqual([s["listen"] for s in servers], [[walk.HOST]])
        self.assertIn("127.0.0.1:9140", str(servers))
        self.assertIn("X-Forwarded-Prefix", str(servers))
        self.assertNotIn("8130", str(data))

    def fixture(self, step):
        f = test_err_pilot.Pilot() if step == "step4" else SignupFixture()
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.db.close()
        f.db = sqlite3.connect(":memory:")
        self.addCleanup(f.db.close)
        store = f.store
        store.cfg = cfg = walk.configuration(step, Path("/fixtures"))
        walk.accounts_fixture(f.db, cfg["proposals"]["allow"])
        store.roots = {r["label"]: Path(r["path"]) for r in cfg["roots"]}
        store.proposals = proposals.cfg_of(cfg, None, store.review_dir)
        store.review_papers = store.proposals["spaces"]
        store.paper_labels = set(store.review_papers)
        return f

    def test_signed_out_copy_signup_and_moderator_login(self):
        f = self.fixture("step1")
        store = f.store
        entry = json.loads(f.b.send("/api/me?paper=" + walk.SLUG)[2])
        self.assertTrue(entry["may_copy"])
        self.assertFalse(entry["signed_in"])
        target = f"/edit/?do=copy&paper={walk.SLUG}&lang=en"
        url = "/account/?" + urlencode(dict(lang="en", next=target))
        signup = soup(f.b.send(url)[2]).select_one('form[action="/account/signup/"]')
        self.assertEqual(signup.select_one("[name=next]")["value"], target)
        preview = {el["name"]: el["value"] for el in signup.select("input")}
        _, _, details = f.b.send(signup["action"], dict(preview, name="Brook"))
        self.assertTrue(soup(details).select_one("label:has([name=answer]) bdi"))
        status, _, text = f.b.post("signup", name="Brook", handle="", password=walk.PASSWORD,
                                   next=target, confirm=False)
        self.assertEqual(status, 200)
        confirm = soup(text).select_one('form[action="/account/confirm/"]')
        fields = {el["name"]: el["value"] for el in confirm.select("input")}
        with patch.object(store, "copy_start") as start:
            status, headers, _ = f.b.send("/account/confirm/", fields)
            self.assertEqual((status, headers["Location"]), (303, target))
            self.assertEqual(start.call_args.kwargs, dict(paper=walk.SLUG, resume=True))
        owner = Browser(f.handler)
        status, headers, _ = owner.post("login", handle="river-editor", password=walk.PASSWORD)
        self.assertEqual((status, headers["Location"]), (303, "/account/"))
        self.assertEqual(owner.send("/account/inbox/")[0], 200)

    def test_step5_private_release(self):
        import e2e_step5 as feed
        f = self.fixture("step5")
        cfg = f.store.cfg
        self.assertEqual({k for k, v in cfg["features"].items() if v},
                         {*test_open_step1.FLAGS, "following"})
        root = Path(cfg["follow_release_api"]).parent
        self.assertEqual(root, Path("/fixtures/public"))
        reader = f.join(name="Brook", handle="brook")
        other, guest = Browser(f.handler), Browser(f.handler)
        cedar = f.join(other, name="Cedar", handle="cedar")
        self.assertEqual(soup(f.b.send("/account/")[2]).find("a", href=feed.BASE).text, "For you")
        files = feed.snapshot(False)
        self.enterContext(patch.object(Path, "resolve", lambda path, **kw: path))
        self.enterContext(patch.object(Path, "read_text", lambda p: files[str(p.relative_to(root))]))
        self.enterContext(patch.object(Path, "read_bytes", lambda p: p.read_text().encode()))

        def screen(query="", browser=f.b):
            status, headers, body = browser.send(feed.BASE + query)
            self.assertEqual(status, 200)
            self.assertIn("no-store", headers["Cache-Control"])
            for hidden in (reader["id"], cedar["id"], str(root)):
                self.assertNotIn(hidden, body)
            page = soup(body)
            self.assertEqual(page.h1.text, "For you")
            return page

        def submit(view, label, url):
            form = screen("?view=" + view).find("button", attrs={"aria-label": label}).parent
            fields = {e["name"]: e["value"] for e in form.select("[name]")}
            self.assertEqual(fields["url"], url)
            self.assertEqual(f.b.send(form["action"], fields)[0], 303)

        for view, (_, title, url) in zip(("paper", "person", "problem"), feed.TARGETS):
            submit(view, "Follow " + title, url)
        self.assertEqual([a.text for a in screen().select(".update a")], [feed.QUESTION])
        files.update(feed.snapshot(True))
        self.assertEqual([e.text for e in screen().select(".update span")],
                         [feed.VERSION, feed.ACCEPTED, "Updated"])
        self.assertIn("Following (0)", screen("?view=saved", other).text)
        self.assertFalse(screen(browser=other).select(".update"))
        self.assertEqual(guest.send(feed.BASE)[0], 303)
        self.assertIn(guest.send("/api/following?url=" + walk.READ, prefix="/edit")[0], (401, 403))
        for (_, title, url), expected in zip(feed.TARGETS, ([feed.ACCEPTED, "Updated"], ["Updated"], [])):
            submit("saved", "Unfollow " + title, url)
            self.assertEqual([e.text for e in screen().select(".update span")], expected)
        self.assertIn("Following (0)", screen().text)

    def test_step4_released_paragraph_and_private_decision(self):
        f = self.fixture("step4")
        cfg = f.store.cfg
        self.assertEqual({k for k, v in cfg["features"].items() if v},
                         {*test_open_step1.FLAGS, "error_pilot"})
        self.assertFalse(cfg["proposals"]["wlf_text"])
        self.assertEqual(list(f.store.review_papers), [walk.LABEL])
        f.reader, other, owner = (Browser(f.handler) for _ in range(3))
        for browser, name in ((f.reader, "Brook"), (other, "Cedar")):
            self.assertEqual(browser.post("signup", name=name, handle="", password=walk.PASSWORD)[0], 200)
        self.assertEqual(owner.post("login", handle="river-editor", password=walk.PASSWORD)[0], 303)
        self.assertIn(walk.ERRORS, owner.send("/account/")[2])

        def stage(text, version):
            f.version = f.store.review_papers[walk.LABEL]["released_version"] = version
            for theme in ("light", "dark"):
                f.article = walk.public_page(theme, text, pilot=True)
                page = soup(f.article)
                self.assertEqual(page.html["data-theme"], theme)
                actions = page.find(id="report-" + walk.ANCHOR)
                self.assertEqual(actions.select_one("[data-copy]")["data-copy"], walk.ANCHOR)
                self.assertTrue(actions.select_one(f'a[href="{walk.REPORT_FORM}"]'))
                self.assertNotIn(walk.REPORT, f.article)
                self.assertNotIn(walk.SOURCE, f.article)
                self.assertNotIn(walk.FID, f.article)

        def submit(text, status=200, **extra):
            fields = f.fields(f.reader, "submit", walk.REPORT_FORM)
            data = dict(fields, text=text, source=walk.SOURCE, byline="yes", **extra)
            return f.visit(f.reader, data=data, status=status)

        def lookup(browser, code, status=200):
            return f.visit(browser, data=dict(f.fields(browser, "lookup"), code=code), status=status)

        stage(walk.PAPER, 2)
        f.reader.jar.clear()
        status, headers, _ = f.reader.send(walk.REPORT_FORM)
        self.assertEqual(status, 303)
        login = f.visit(f.reader, headers["Location"]).select_one('form[action^="/account/login/"]')
        fields = {i["name"]: i["value"] for i in login.select('input[type="hidden"]')}
        self.assertEqual(fields["next"], walk.REPORT_FORM)
        status, headers, _ = f.reader.send(login["action"], dict(fields, handle="brook", password=walk.PASSWORD))
        self.assertEqual((status, headers["Location"]), (303, walk.REPORT_FORM))
        self.assertEqual(f.visit(f.reader, walk.REPORT_FORM).blockquote.text, walk.ORIGINAL)
        sent = submit(walk.RETRACT, ai="yes", model="Fixture model")
        withdrawn = sent.select_one("[role=status] strong").text
        f.visit(f.reader, data=f.fields(f.reader, "withdraw"))
        self.assertIn("Withdrawn", lookup(f.reader, withdrawn).text)
        for field in ("quote", "text", "credit", "ai_model", "source"):
            self.assertNotIn(field, json.loads(f.queue))
        receipt = submit(walk.REPORT).select_one("[role=status] strong").text
        self.assertNotEqual(withdrawn, receipt)
        self.assertNotIn(receipt, f.queue)
        self.assertFalse(f.visit(other).article)
        lookup(other, receipt, 404)
        self.assertEqual(f.fixes(), dict(version=2, fixes=[]))
        for text in (walk.REPORT, "blockedword", "<bad>"):
            submit(text, 400)
        self.assertIn("Too many reports", submit("Another report", 429).text)
        self.assertEqual(f.db.execute("SELECT kind, state, payload FROM intake").fetchall(),
                         [("error", "recorded", "{}")] * 2)
        queue = f.visit(owner)
        self.assertEqual(len(queue.select("article")), 1)
        self.assertIn(walk.REPORT, queue.text)
        self.assertNotIn("Confirm fix", queue.text)
        stage(walk.PAPER.replace(walk.ORIGINAL, walk.CORRECTED), 3)
        self.assertFalse(f.fixes()["fixes"])
        review = f.visit(owner)
        for text in (walk.ORIGINAL, walk.CORRECTED, walk.SOURCE):
            self.assertIn(text, review.text)
        decision = dict(f.fields(owner, "accept"), answer=walk.ANSWER)
        f.visit(owner, data=decision)
        self.assertEqual(f.fixes(), dict(version=3, fixes=[dict(
            anchor=walk.ANCHOR, reported=2, version=3, answer=walk.ANSWER, credit="Brook")]))
        stage(walk.PAPER, 2)
        self.assertFalse(f.fixes()["fixes"])
        receipt_page = lookup(f.reader, receipt)
        self.assertIn("Fixed in version 3", receipt_page.text)
        self.assertIn(walk.ANSWER, receipt_page.text)
        self.assertNotIn("Withdraw report", receipt_page.text)

    def test_step4_withdrawal_does_not_restore_daily_allowance(self):
        f = self.fixture("step4")
        f.reader = Browser(f.handler)
        f.join(f.reader, name="Brook", handle="brook")
        f.article = walk.public_page("light", pilot=True)
        for _ in range(5):
            f.send(walk.REPORT_FORM)
            f.visit(f.reader, data=f.fields(f.reader, "withdraw"))
        # A new visitor address removes the per-minute constraint. The same
        # member's rolling quota must still stop the sixth submission.
        with patch.object(f.handler, "client", return_value="192.0.2.4"):
            self.assertIn("24 hours", f.send(walk.REPORT_FORM, status=429).text)
        self.assertEqual([json.loads(r)["status"] for r in f.queue.splitlines()], ["withdrawn"] * 5)

    def review_through_partial_acceptance(self, step):
        case = test_open_step1.Opening()
        self.addCleanup(case.doCleanups)
        case.setUp()
        f = case.fixture
        f.store.cfg["features"].update(walk.configuration(step, walk.WORK)["features"])
        f.f.sp["released_version"] = 2
        # Rehearse the same manuscript and ordering as the browser. The
        # transport, Git snapshots and private file store are in memory.
        fid = test_open_step1.FID
        f.f.text[fid] = f.f.releases[2] = walk.PAPER
        def submit(text, summary):
            f.f.head = str(len(f.f.drafts))
            f.f.drafts[f.f.head] = text
            edits = proposals.units(walk.PAPER, text, f.store.plain, "paper.md")
            f.store._copy_units = lambda *args: (edits, [("paper.md", walk.PAPER, text, 0)])
            data = dict(action="send", copy="Copy by Brook", title=summary, summary=walk.REASONS[summary],
                        wording_only=True, affects=["wording"], claims=[], ai=False,
                        fingerprint=proposals.fingerprint("start", [u["key"] for u in edits]))
            status, _, body = f.writer.send("/api/copy", data, prefix="/edit", editor=True)
            self.assertEqual(status, 200, body)
            return json.loads(body)

        initial = walk.PAPER.replace("Water flows", "Today water flows").replace(
            "Several observers", "Local observers")
        first = submit(initial, "Clarify the observations")
        self.assertTrue(first["held"])
        self.assertEqual(first["paragraphs"], 2)
        self.assertEqual(f.owner.send(PAGE)[0], 404)
        queue = soup(f.owner.send("/account/inbox/")[2])
        self.assertIn(walk.REASONS["Clarify the observations"], queue.article.text)
        self.assertIn("Held for a first look", soup(f.writer.send("/account/")[2]).select_one("#submissions").text)
        if step == "fp14":
            held = soup(f.writer.send("/account/for-you/")[2])
            self.assertEqual(held.text.count("Held for a first look"), 1)
            self.assertIn("Waiting for you · 0", held.text)
            self.assertNotIn("update=1", str(held))
        f.moderate(first["id"])
        review = 'a[href^="/edit/inbox/"]' if step == "fp14" else 'a[href="/edit/?lang=en#review=first"]'
        label = "Review proposals" if step == "fp14" else "Review edits"
        self.assertIn(label, soup(f.owner.send("/account/inbox/")[2]).select_one(review).text)
        self.assertIsNone(soup(f.writer.send("/account/inbox/")[2]).select_one(review))
        if step == "fp14":
            code, _, body = f.owner.send("/api/inbox", prefix="/edit", editor=True)
            self.assertEqual(code, 200)
            view = json.loads(body)
            self.assertFalse(view["errors"])
            row, = view["waiting"]
            self.assertEqual((row["number"], row["slug"], row["summary"]),
                             (1, "first", "Clarify the observations"))
        form = soup(f.owner.send(PAGE)[2]).select_one('form:has([value="return"])')
        self.assertEqual(f.owner.send(PAGE, dict(action="return", reason=walk.REVISE,
                         revision=form.select_one("[name=revision]")["value"]))[0], 303)
        self.assertIn(walk.REVISE, f.writer.send("/account/")[2])
        self.assertIn("send the next round from your copy", f.writer.send(PAGE)[2])
        if step == "fp14":
            returned = soup(f.writer.send("/account/for-you/")[2])
            self.assertEqual(len(returned.select(f'.queue a[href="/edit{PAGE}"]')), 1)
            self.assertIn("Waiting for you · 1", returned.text)
            self.assertEqual(json.loads(f.writer.send("/api/me")[2])["waiting"], 1)
        submitted = initial.replace("Today water", "At noon water")
        second = submit(submitted, "Specify the time")
        self.assertEqual((second["held"], second["id"], second["number"], second["sent"]),
                         (False, first["id"], 1, 2))
        page = soup(f.owner.send(PAGE + "?tab=rounds")[2])
        for evidence in ("Round 1", "Round 2", walk.REVISE, "At noon", "Review in editor"):
            self.assertIn(evidence, page.text)
        threads = f.f.threads[fid]
        accept, decline = proposals.parts(threads, threads[first["id"]])
        case.decide(accept, "accepted")
        case.decide(decline, "rejected", walk.DECLINE)
        accepted = walk.PAPER.replace("Water flows", "At noon water flows")
        self.assertEqual(f.f.text[fid].strip(), accepted.strip())
        receipt = f.writer.send(PAGE)[2]
        for evidence in ("Accepted in part", walk.DECLINE, "Accepted edits credited to Brook."):
            self.assertIn(evidence, receipt)
        return f, submit, first, submitted, accepted

    def test_fp12_private_copy_update_without_a_submission(self):
        f = test_journey_fix.Member()
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.f.flags.update(inbox=True, public_copies=False, copy_updates=False)
        self.assertFalse(f.store.can_open(f.user, "First"))

        def updates(browser=f.writer):
            code, headers, body = browser.send("/account/for-you/")
            self.assertEqual(code, 200)
            self.assertEqual(headers["Cache-Control"], "no-store")
            return soup(body).select('.queue a[href*="update=1"]')

        link, = updates()
        self.assertEqual(link["href"], "/edit/?lang=en&update=1#fork=first")
        for label in ("Update my copy", "First", "version 4", "2 versions behind"):
            self.assertIn(label, link.text)
        for private in (f.f.uid, "Copy by Brook", "paper.md", "/fixtures", f.f.c["branch"]):
            self.assertNotIn(private, str(link))
        self.assertEqual(json.loads(f.writer.send("/api/me")[2])["waiting"], 0)
        self.assertFalse(updates(f.owner))
        self.assertFalse(updates(f.f.account("cedar")[1]))
        for flag in ("proposal_inbox", "proposal_pages", "open_copies"):
            with patch.dict(f.f.flags, {flag: False}):
                self.assertFalse(updates())
        for value in (None, True, 0, 4, 5):
            with patch.dict(f.f.c, base_version=value):
                self.assertFalse(updates())
        with patch.dict(f.f.sp, wlf_text=True):
            self.assertFalse(updates())
        with patch.object(proposals, "load", return_value={}):
            self.assertFalse(updates())
        with patch.object(proposals, "load", side_effect=proposals.Refused("private detail")):
            page = soup(f.writer.send("/account/for-you/")[2])
            self.assertIn("Waiting for you · 0", page.text)
            self.assertIn("couldn’t check your copies", page.text)
            self.assertNotIn("private detail", page.text)
            self.assertEqual(json.loads(f.writer.send("/api/me")[2])["waiting"], 0)
        f.f.db.execute("INSERT INTO paper_blocks VALUES(?, 'First')", (f.f.uid,))
        self.assertFalse(updates())

    def test_fp14_member_for_you_and_conflicting_update(self):
        f, _, _, submitted, accepted = self.review_through_partial_acceptance("fp14")
        self.assertEqual({k for k, v in f.f.flags.items() if v},
                         {*test_open_step1.FLAGS, "inbox", "proposal_inbox", "paper_release"})
        self.assertFalse(f.store.can_open(f.user, "First"))
        member = soup(f.writer.send("/account/")[2])
        queue = member.find("a", string="For you")["href"]
        code, headers, body = f.writer.send(queue)
        self.assertEqual(code, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        page = soup(body)
        self.assertIn("Waiting for you · 0", page.text)
        link, = page.select(f'.queue a[href="/edit{PAGE}"]')
        self.assertIn("Accepted in part", link.text)
        receipt = soup(f.writer.send(PAGE)[2])
        self.assertIn("#copy=first", receipt.find("a", string="Revise my copy")["href"])
        _, stranger = f.f.account("cedar")
        code, _, body = stranger.send(queue)
        self.assertEqual(code, 200)
        self.assertNotIn("/edit" + PAGE, body)
        self.assertEqual(stranger.send(PAGE)[0], 404)

        # Model repository storage. Keep the real account checks, copy writer,
        # paragraph matching and Git merge.
        released = accepted.replace("Several observers", "Three observers")
        copy = "Copy by Brook"
        document = copy + "/paper.md"
        f.f.text[document] = submitted
        f.f.text[test_open_step1.FID] = f.f.releases[3] = released
        f.f.sp["released_version"] = 3
        behind = soup(f.writer.send(queue)[2])
        self.assertIn("Waiting for you · 0", behind.text)
        update_link, = behind.select('.queue a[href*="update=1"]')
        self.assertIn("1 version behind", update_link.text)
        self.assertEqual(len(behind.select(f'.queue a[href="/edit{PAGE}"]')), 1)
        revisions = {"start": walk.PAPER, "v3": released}
        update = test_copy_update.update
        self.enterContext(patch.object(update, "read_revision", side_effect=lambda c, rev: revisions[rev]))
        self.enterContext(patch.object(update, "saved_revision", side_effect=["draft", "merged"]))
        self.enterContext(patch.object(proposals, "mirror_sync", return_value="v3"))
        f.store.merge3 = test_copy_update.merge3
        f.store.thread_list = lambda *args: []

        def request(action, browser=f.writer, status=200, **details):
            data = dict(label=copy, action=action, **details)
            code, headers, body = browser.send("/api/copyupdate", data, prefix="/edit", editor=True)
            self.assertEqual(code, status, body)
            self.assertEqual(headers["Cache-Control"], "no-store")
            return json.loads(body)

        request("preview", stranger, 404)
        preview = request("preview")
        both, = preview["both"]
        self.assertEqual((preview["version"], both["paper"], both["mine"]),
                         (3, walk.PAPER_OBSERVERS, walk.COPY_OBSERVERS))
        token = preview["fingerprint"]
        request("finish", status=400, fingerprint=token, choices=[])
        self.assertEqual(f.f.text[document], submitted)
        result = request("finish", fingerprint=token, choices=[dict(text=walk.COMBINED)])
        self.assertEqual(result["text"], released.replace(walk.PAPER_OBSERVERS, walk.COMBINED))
        self.assertEqual(f.f.text[document], result["text"])
        self.assertEqual(f.f.c["base_version"], 3)
        self.assertNotIn("update=1", f.writer.send(queue)[2])
        self.assertEqual(f.f.text[test_open_step1.FID], released)
        self.assertNotIn(walk.COMBINED, f.writer.send(PAGE)[2])
        request("preview", status=409)

    def test_mixed_review_second_hold_and_private_comments(self):
        f, submit, first, _, accepted = self.review_through_partial_acceptance("step1")
        threads = f.f.threads[test_open_step1.FID]
        next_send = submit(accepted.replace("The field team", "The river team"), "Name the field team")
        self.assertTrue(next_send["held"])
        self.assertNotEqual(first["id"], next_send["id"])
        self.assertNotIn(next_send["id"], threads)
        f.moderate(next_send["id"])
        self.assertEqual(threads[next_send["id"]]["number"], 2)
        self.assertEqual(soup(f.owner.send(PAGE.replace("/1/", "/2/"))[2]).h1.text,
                         "Name the field team")
        other = f.f.b
        other.post("signup", name="Cedar", handle="", password=walk.PASSWORD)
        self.assertEqual(json.loads(other.send("/api/me")[2])["handle"], "cedar")
        self.assertEqual(other.send(PAGE)[0], 404)
        self.assertEqual(other.send(PAGE, dict(action="comment", text="When?"))[0], 404)
        data = dict(id="First/paper.md", action="create", text="When?")
        self.assertEqual(other.send("/api/comments", data, prefix="/edit", editor=True)[0], 404)
        self.assertNotIn("When?", f.owner.send("/account/inbox/")[2])


if __name__ == "__main__":
    unittest.main()
