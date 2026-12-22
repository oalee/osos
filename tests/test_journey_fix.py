"""Offline member journey. The HTTP parser, grants and proposal writers run on memory fixtures."""
from contextlib import nullcontext
from datetime import datetime, timezone
import json
import os
import re
from pathlib import Path
import shutil
import sqlite3
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import test_public_copies as copies
import test_open_signup as signup
from test_platform import Browser, ROOT, PERSON, server, auth
import contributions
import decisions
import proposals

PAGE = "/en/papers/first/changes/1/"
FID = "First/paper.md"
BASE = "A blue bird.\n\nAnother bird."
REASON = "Please check the colour."


def soup(html):
    return BeautifulSoup(html, "html.parser")


class Member(unittest.TestCase):
    def setUp(self):
        f = self.f = copies.Copies()
        self.addCleanup(f.doCleanups)
        f.setUp()
        os.environ.pop("OSOS_MADE_BY", None)
        f.flags.update(proposal_pages=True, proposal_rounds=True, proposal_inbox=True)
        s = self.store = f.store
        s.roots["Copy by Brook"] = Path(f.c["dir"])
        s.secret = "fixture"
        s.roots["Copy by Brook"] = Path(f.c["dir"])  # SEC-OPEN: a copy is opened only through its registered folder
        s.flush = lambda *a, **kw: "saved"
        s.report_author = lambda user: False
        s.paragraph_comments = False
        self.owner, self.writer = f.editor, f.writer
        self.user = auth.user_for_cookie(f.writer.session)
        f.text[FID] = BASE
        f.releases[2] = BASE
        self.enterContext(patch.object(Path, "is_dir", return_value=True))
        self.enterContext(patch.object(Path, "is_file", return_value=True))
        self.enterContext(patch.object(server, "git", side_effect=lambda *a, **kw: SimpleNamespace(stdout=f.head)))
        self.enterContext(patch.object(server.inbox, "record"))
        self.enterContext(patch.object(auth, "load", return_value={"users": {}}))

    def submit(self, colour):
        f = self.f
        f.head = colour
        draft = f.drafts[colour] = f"A {colour} bird.\n\nAnother small bird."
        units = proposals.units(BASE, draft, str, "paper.md")
        self.store._copy_units = lambda *a: (units, [("paper.md", BASE, draft, 0)])
        data = dict(action="send", copy="Copy by Brook", title="Bird colours", summary="Colour correction",
                    wording_only=True, fingerprint=proposals.fingerprint("start", [u["key"] for u in units]))
        response = self.writer.send("/api/copy", data, prefix="/edit", editor=True)
        self.assertEqual(response[0], 200, response[2])
        return json.loads(response[2])

    def moderate(self, ticket, operation="accept", handle="brook", status=303):
        result = self.owner.post("inbox", project="First", operation=operation, handle=handle,
                                 reason="", ticket=ticket)
        self.assertEqual(result[0], status, result[2])
        if status != 303:
            self.assertIn("text/html", result[1]["Content-Type"])
            self.assertTrue(soup(result[2]).h1)

    def test_first_look_diff_authority_and_account_links(self):
        ticket = self.submit("green")["id"]
        page = soup(self.owner.send("/account/inbox/")[2])
        self.assertEqual(page.article.select_one("del").text, "blue")
        self.assertEqual(page.article.select_one("ins").text, "green")
        self.assertNotIn("[]", page.text)
        self.assertNotIn("@@", page.text)
        self.assertFalse(page.article.select_one('[name="reason"]').has_attr("required"))
        self.moderate(ticket, "decline", status=403)
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.moderate(ticket, status=403)
        with self.assertRaises(server.Api):
            server.require_decider(auth.PersonSession(auth.user_for_cookie(self.owner.session), ai=True), FID)
        self.moderate(ticket)
        self.assertIn("Sent, waiting", self.writer.send("/account/inbox/")[2])
        with patch.dict(self.f.flags, public_copies=False):
            self.assertEqual(self.writer.send(PAGE)[0], 200)
            self.assertEqual(self.f.b.send(PAGE)[0], 404)
        self.assertTrue(json.loads(self.owner.send("/api/me")[2])["can_decide"])
        self.assertNotIn("#fork=first", self.owner.send("/account/")[2])
        self.assertNotIn('href="make/"', self.owner.send(copies.URL)[2])
        account = soup(self.writer.send("/account/")[2])
        self.assertEqual(account.select_one('[href*="#fork=first"]').bdi.text, "First")
        self.assertEqual(account.select_one('[href="/account/report/"]').parent.name, "p")

    def test_return_in_for_you_then_resend_and_accept_in_part(self):
        ticket = self.submit("green")["id"]
        self.moderate(ticket)
        owner = auth.user_for_cookie(self.owner.session)
        s = self.store
        self.f.flags.update(inbox=True, inbox_decisions=True)
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.executescript("""CREATE TABLE scheduled(operation PRIMARY KEY, actor, session, day, slot,
            members, action, reason, note);
            CREATE TABLE delivered(operation PRIMARY KEY, actor, day, action, members);""")
        clock = datetime(2026, 12, 19, 20, tzinfo=timezone.utc)
        with (patch.object(decisions, "journal", return_value=nullcontext(db)),
              patch.object(decisions, "now", return_value=clock) as now,
              patch.object(decisions.say, "answer_days", return_value=7)):
            view = decisions.present(s, owner)
            self.assertEqual((view["next_day"], view["next"]), ("2026-12-20", "06:00"))
            row, = view["waiting"]
            detail = decisions.present(s, owner, row["group"])
            self.assertIn("return", detail["actions"])
            job = dict(action="return", group=row["group"], opened=detail["opened"], reason="", note="")
            with self.assertRaises(ValueError):
                decisions.submit(s, owner, job, self.owner.session)
            decisions.submit(s, owner, dict(job, note=REASON), self.owner.session)
            now.return_value = datetime(2026, 12, 20, 6, tzinfo=timezone.utc)
            decisions.deliver(s, server.Api)
        self.assertEqual(self.f.text[FID], BASE)
        status = s.copy_status(self.user, "Copy by Brook")
        self.assertEqual(status["request"]["reason"], REASON)
        self.assertEqual({row["state"] for row in status["changes"]}, {"returned"})
        self.assertEqual(len(status["outstanding"]), 2)
        for path in (PAGE, "/account/inbox/"):
            self.assertIn(REASON, self.writer.send(path)[2])
        again = self.submit("red")
        self.assertEqual((again["id"], again["sent"], again["number"], again["held"]), (ticket, 2, 1, False))
        self.assertEqual(contributions.waiting(self.f.db, {"First"}), [])
        self.assertIn("Round 2", self.writer.send(PAGE + "?tab=rounds")[2])
        threads = self.f.threads[FID]
        first, second = proposals.parts(threads, threads[ticket])
        s.change_decide(FID, owner, dict(tids=[first["id"]], status="accepted"))
        s.change_decide(FID, owner, dict(tids=[second["id"]], status="rejected", reason="No evidence."))
        for path in (PAGE, "/account/inbox/"):
            self.assertIn("Accepted in part", self.writer.send(path)[2])
        self.assertIn("No evidence.", self.writer.send(PAGE)[2])
        self.assertEqual(self.f.text[FID], "A red bird.\n\nAnother bird.")
        self.assertFalse(s.can_open(self.user, "First"))

    def test_public_discussion_is_separate_and_moderated(self):
        _, other = self.f.account("fern")
        ticket = self.submit("green")["id"]
        self.moderate(ticket)
        self.f.threads[FID][ticket]["messages"] = [dict(t="2026-12-19", who="Owner", text="Private advice")]
        status, headers, missing = other.send(PAGE, prefix="/edit")
        self.assertIn(f'href="/edit{PAGE}"', missing)
        self.assertEqual(status, 404)
        self.assertIn("text/html", headers["Content-Type"])
        self.f.share()
        self.assertIn("/edit/en/papers/first/copies/look/", self.owner.send("/account/inbox/")[2])
        self.assertEqual(json.loads(self.owner.send("/api/me")[2])["moderation"], 1)
        self.f.flags["inbox"] = True
        view = server.inbox.project(self.store, auth.user_for_cookie(self.owner.session))
        self.assertEqual(view["first_looks"], [dict(slug="first", count=1)])
        self.f.approve()
        for suffix in ("copy/brook/", "copy/brook/compare/"):
            self.assertIn(f'href="/edit{PAGE}"', other.send(copies.URL + suffix, prefix="/edit")[2])
        self.assertNotIn("copies/look/", self.owner.send("/account/inbox/")[2])
        url = PAGE + "?tab=discussion"
        self.assertIsNone(soup(other.send(url)[2]).textarea)
        self.assertEqual(other.send(url, dict(action="comment", text="Closed"))[0], 404)
        self.assertFalse(json.loads((ROOT / "editor/config.json").read_text())["features"]["proposal_comments"])
        self.f.flags.update(proposal_comments=True)
        html = other.send(url)[2]
        self.assertNotIn("Private advice", html)
        self.assertNotIn("Colour correction", html)
        revision = soup(html).select_one('input[name="revision"]')["value"]
        data = dict(action="comment", revision=revision, text="Check the species.")
        self.assertEqual(other.send(url, data, origin="https://else.invalid")[0], 403)
        post = other.send(url, data, prefix="/edit")
        self.assertEqual(post[1]["Location"], "/edit" + url)
        self.assertIn("Held for a first look", other.send(url)[2])
        self.assertNotIn(data["text"], self.writer.send(url)[2])
        row, = contributions.waiting(self.f.db, {"First"})
        self.moderate(row[0], handle="fern")
        self.assertIn(data["text"], self.writer.send(url)[2])
        self.assertNotIn(data["text"], self.f.b.send(url)[2])
        self.f.share("private")
        self.assertEqual(other.send(url, data)[0], 404)


class Join(signup.SignupFixture):
    def test_taken_name_suggests_another(self):
        self.join()
        b = Browser(self.handler)
        status, _, text = b.post("signup", **dict(PERSON, handle="different"))
        self.assertEqual(status, 400)
        form = soup(text)
        self.assertIn("pen name is taken", form.text)
        name = form.select_one('[name="name"]')["value"]
        self.assertTrue(name and name != PERSON["name"])
        self.join(b, name=name, handle=form.select_one('[name="handle"]')["value"])


class Interface(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "JavaScript fixture requires Node")
    def test_inbox_shortcut_diff_paper_entry_and_counts(self):
        subprocess.run(["node", ROOT / "tests/journey_fix.mjs"], check=True)

    def test_phone_changes(self):
        css = (ROOT / "editor/src/style.css").read_text()
        phone = css.split("@media (max-width: 699px) {", 1)[1]
        selectors = re.findall(r"([^{}]+){[^{}]*display:\s*none[^{}]*}", phone)
        self.assertFalse(any("#btn-changes" in rule for rule in selectors))
        self.assertIn("#top:has(#btn-changes:not([hidden])) { flex-wrap: wrap;", phone)
        self.assertRegex(phone, r"#btn-changes \{[^}]*min-height: 44px")

    def test_docker_delivery_sources(self):
        from scenarios.contrib import delivery
        from scenarios import run
        self.assertIn("write-collab", run.CASES)
        self.assertEqual(len(delivery.CHECKS), 22)
        script = (ROOT / "tests/scenarios/docker.sh").read_text()
        subprocess.run(["bash", "-n"], input=script, text=True, check=True)
        args = script.split("git archive HEAD ", 1)[1].split("|", 1)[0].strip()
        paths = subprocess.check_output(["bash", "-c", "printf '%s\\n' " + args], text=True).splitlines()
        self.assertIn("tests/pw_write_collab.py", paths)
        for path in paths:
            self.assertTrue((ROOT / path).exists(), path)
        for module in {check[0] for check in delivery.CHECKS.values()} | {
                "test_fp0304", "test_platform", "test_open_signup", "say_fixture", "test_cjp1"}:
            self.assertIn("tests/" + module + ".py", paths)
        for fixture in ("site/people-of-science.yml", "site/qa/qa", "site/people", "site/contribute.yml"):
            self.assertIn(fixture, paths)
        for dep in ("bs4", "soupsieve", "typing_extensions.py"):
            self.assertIn("/deps/" + dep + ":ro", script)
        self.assertIn("--network none", script)


if __name__ == "__main__":
    unittest.main()
