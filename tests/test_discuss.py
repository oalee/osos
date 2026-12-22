"""Public discussion through the real account handler, in memory only."""
import json
import os
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup
from test_open_signup import SignupFixture, Browser, identity, intake, ROOT
from test_follow01 import item, IDEA, PAPER, PROJECT, PROBLEM
import account_ui
import discuss
import for_you
import notify
import safety

QUESTION = "/en/questions/shade/"


class Discussion(SignupFixture):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.object(identity, "encode", return_value="fixture"))
        self.flags = self.store.cfg["features"]
        self.flags.update(proposal_comments=True, moderation=True, notifications=True)
        self.store.cfg["follow_release_api"] = str(ROOT)
        self.items = [item(k, title, url, "2026-01-01") for k, title, url in [
            ("idea", "Try this", IDEA), ("problem", "Soil quality", PROBLEM),
            ("question", "What grows in the shade?", QUESTION)]]
        self.data = dict(items=self.items, people=dict(people=[]),
                         projects=dict(projects=[dict(slug="first", title="A garden")]),
                         papers=dict(papers=dict(first=dict(url=PAPER, title="Field notes"))))
        self.enterContext(patch.object(for_you.Release, "read", lambda _, name: self.data[name]))
        self.user = self.join()
        self.other = Browser(self.handler)
        self.friend = self.join(self.other, name="Robin Green", handle="robin-green")
        self.mod = self.author(scope="*")
        self.anon = Browser(self.handler)
        for b in (self.b, self.other, self.mod):
            self.page(browser=b)

    def page(self, url=QUESTION, browser=None, status=200, **args):
        code, headers, body = (browser or self.b).send(discuss.address(url, **args))
        self.assertEqual(code, status, body[:300])
        self.assertIn("no-store", headers["Cache-Control"])
        return body

    def send(self, op, browser=None, url=QUESTION, status=303, **data):
        b = browser or self.b
        csrf = account_ui.csrf(b.jar[account_ui.CSRF], b.session, "discuss")
        code, headers, body = b.send(discuss.ROUTE, dict(csrf=csrf, on=url, op=op, **data))
        self.assertEqual(code, status, body[:500])
        return headers.get("Location")

    def decide_next(self, status=303):
        ticket, handle, project, *_ = intake.waiting(self.db, {"*", "First"})[0]
        code, _, body = self.mod.post("inbox", project=project, operation="accept", handle=handle, ticket=ticket)
        self.assertEqual(code, status, body[:500])
        return ticket

    def seed(self):
        self.send("create", text="What can I plant?")
        self.decide_next()
        self.send("reply", self.other, post=1, text="Try mint.", quote="yes", version=0)
        self.decide_next()

    def test_moderation_and_first_week(self):
        self.send("create", text="A first thought")
        self.assertNotIn("A first thought", self.page(browser=self.anon))
        draft = BeautifulSoup(self.page(), "html.parser").select_one('[name=draft]')["value"]
        first = intake.waiting(self.db, {"*"})[0][0]
        self.send("revise", draft=draft, text="A better thought")
        self.assertIn("Show in public discussion", self.mod.send("/account/inbox/")[2])
        self.decide(self.mod, "accept", "*", first, 409)
        self.decide_next()
        self.assertIn("A better thought", self.page(browser=self.anon))
        self.send("reply", post=1, text="Held again")
        self.assertNotIn("Held again", self.page(thread=1, browser=self.anon))
        self.comment()
        self.send("create", url=IDEA, text="A thought")
        self.send("create", url=PROJECT, text="Too much", status=429)

    def test_conversation(self):
        self.seed()
        self.send("follow", post=1)
        self.send("reply", self.other, post=2, mention=1, text="It likes shade.")
        self.assertEqual([r["kind"] for r in notify.events(self.store, self.user).values()], ["reply"])
        self.decide_next()
        self.send("answer", post=2, status=403)
        self.send("answer", self.mod, post=2)
        self.send("answer", self.mod, post=2, url=IDEA, status=409)
        self.send("resolve", self.mod, post=1, outcome="Answered", reason="", status=400)
        self.send("resolve", self.mod, post=1, outcome="Answered", reason="We tested this.")
        self.send("reply", post=2, text="Late", status=409)
        html = self.page(thread=1, browser=self.anon)
        for word in ("Marked answer", "We tested this.", "In reply to", "Try mint.", "<blockquote"):
            self.assertIn(word, html)
        self.send("reopen", self.mod, post=1)
        self.send("reply", self.other, post=2, text="Plant in a pot.")
        self.decide_next()
        events = notify.events(self.store, self.user)
        self.assertEqual(sorted(r["kind"] for r in events.values()), ["discussion", "mention", "reply"])
        self.assertNotIn("mint", json.dumps(events))
        self.assertIn("Someone mentioned you", self.b.send(notify.ROUTE)[2])
        self.assertIn("Mentions", self.page(thread=1))
        self.assertEqual(notify.update(self.store, self.user, {"save": "yes", "discussion": "yes"}), "saved")
        self.assertEqual([r["kind"] for r in notify.events(self.store, self.user).values()], ["discussion"])
        self.send("unfollow", post=1)
        self.assertNotIn("discussion", [r["kind"] for r in notify.events(self.store, self.user).values()])
        self.flags["proposal_comments"] = False
        self.assertFalse(notify.events(self.store, self.user))

    def test_edit_quote_and_safety(self):
        self.seed()
        self.send("reply", post=2, text="Thanks!", quote="yes", version=0)
        self.decide_next()
        self.send("edit", post=2, text="Not mine", version=0, status=403)
        self.send("edit", self.other, post=2, text="Try herbs.", version=0)
        self.assertNotIn("Try herbs.", self.page(thread=1))
        self.decide_next()
        html = self.page(thread=1)
        for word in ("Edited", "Try herbs.", "Try mint."):
            self.assertIn(word, html)
        self.send("edit", self.other, post=2, text="Stale", version=0, status=409)
        report = BeautifulSoup(self.b.send("/account/report/?post=discussion-2")[2], "html.parser")
        data = {n["name"]: n["value"] for n in report.form.select("input[type=hidden]") if n.get("value")}
        code, _, body = self.b.send("/account/report/", dict(data, code="names-a-person"))
        self.assertEqual(code, 200, body[:500])
        self.assertIn("Report sent privately", body)
        html = self.page(thread=1, browser=self.anon)
        self.assertNotIn("Try herbs.", html)
        self.assertNotIn("Try mint.", html)
        self.assertIn("Thanks!", html)
        ref, = self.db.execute("SELECT ref FROM safety_cases").fetchone()
        self.assertIn("Try mint.", safety.evidence(self.store, self.db, safety.lookup(self.db, ref)))

    def test_ten_minutes(self):
        self.seed()
        now = discuss.time.time()
        with patch.object(discuss.time, "time", return_value=now + 600):
            self.send("edit", post=1, text="Too late", version=0, status=403)
            self.assertNotIn("Edit within ten minutes", self.page())

    def test_release_and_paragraph(self):
        for url in (IDEA, PROBLEM, QUESTION, PROJECT):
            self.send("create", url=url, text="On this subject.")
            self.decide_next()
            self.assertIn("On this subject.", self.page(url))
        self.assertIn("Choose a paragraph", self.page(PAPER))
        self.send("create", url=PAPER, text="Missing paragraph", status=409)
        anchor = "p-intro-1"
        html = BeautifulSoup(self.page(PAPER, at=anchor), "html.parser")
        self.send("create", url=PAPER, at=anchor, digest=html.select_one("[name=digest]")["value"], text="A note.")
        self.decide_next()
        self.assertIn("A note.", self.page(PAPER, at=anchor))
        self.assertFalse(self.read())
        self.text["First/paper.md"] = "New words."
        self.assertIn("The paragraph changed.", self.page(PAPER))

    def test_direct_paragraph(self):
        anchor = "p-intro-1"

        def view(browser=None, **args):
            return BeautifulSoup(self.page(PAPER, browser=browser, at=anchor, **args), "html.parser")

        guest = view(self.anon)
        login = guest.find("a", string="Sign in to take part")["href"]
        target, = parse_qs(urlparse(login).query)["next"]
        self.assertEqual(target, discuss.address(PAPER, at=anchor))
        self.assertEqual(account_ui.destination(target, "", self.store), target)
        for bad in (target + "&at=p-intro-2", target + "&extra=1", discuss.address(PAPER, at="//evil"),
                    discuss.address(IDEA, at=anchor)):
            self.assertFalse(account_ui.destination(bad, "", self.store))
        self.page(PAPER, at="p-intro-2", status=404)
        doc = view()
        self.assertNotIn("Choose a paragraph", doc.text)
        self.assertEqual(doc.blockquote.text, "Original words.")
        form = doc.select_one("details[open] form")
        self.assertEqual(form.select_one("[name=at]")["value"], anchor)
        fields = dict(url=PAPER, at=anchor, digest=form.select_one("[name=digest]")["value"])
        self.send("create", text="What was measured?", **fields)
        self.assertNotIn("What was measured?", view(self.anon).text)
        self.decide_next()
        self.assertIn("Replies (0)", view().text)
        self.send("reply", self.other, url=PAPER, post=1, text="Rainfall.", version=0)
        self.decide_next()
        self.assertIn("Rainfall.", view(self.anon).text)
        self.assertNotIn("Rainfall.", view(sort="newest").text)
        with patch.dict(self.text, {"First/paper.md": "Different wording."}):
            stale = view()
            self.assertIn("The paragraph changed.", stale.text)
            self.assertNotIn("Rainfall.", stale.text)
            self.send("create", text="About the old version.", status=409, **fields)
        self.send("create", text="Where?", **fields)
        self.decide_next()
        self.assertEqual(len(view().select("section article")), 2)

    def test_follow_controls_and_off_switch(self):
        self.seed()
        self.assertTrue(json.loads(self.anon.send("/api/me")[2])["features"]["discuss"])
        self.assertIn("Follow thread", self.page(thread=1))
        self.flags["notifications"] = False
        self.assertNotIn("Follow thread", self.page(thread=1))
        self.send("follow", post=1, status=404)
        self.flags["proposal_comments"] = False
        self.assertNotIn("discuss", self.anon.send("/api/me")[2])

    def test_scale_and_accessibility(self):
        self.seed()
        self.send("answer", self.mod, post=2)

        def read(**args):
            log = []
            self.db.set_trace_callback(log.append)
            try:
                doc = BeautifulSoup(self.page(**args), "html.parser")
            finally:
                self.db.set_trace_callback(None)
            return doc, len(log)

        _, small_list = read()
        _, small_thread = read(thread=1)
        for n in range(3, 104):
            reply = n < 53
            payload = dict(text="Entry " + str(n), since=1, kind="question", url=QUESTION)
            self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload)
                VALUES(?,?,'*',?,1,0,'accepted',?)""", (str(n), self.friend["id"],
                "discussion-reply" if reply else "discussion", json.dumps(payload)))
            root = 1 if reply else None
            self.db.execute("""INSERT INTO discussion_posts(ticket,url,root,reply_to,shown)
                VALUES(?,?,?,?,1)""", (str(n), QUESTION, root, root))
        doc, large = read()
        self.assertEqual(large, small_list)
        self.assertEqual(len(doc.select("article")), discuss.PAGE)
        self.assertIn("Entry 103", doc.article.text)
        self.assertIn("Next page", doc.text)
        self.assertNotIn("Entry 103", self.page(page=2))
        helpful, count = read(sort="helpful")
        self.assertEqual(count, large)
        self.assertIn("What can I plant?", helpful.article.text)
        self.assertNotIn("Try mint.", helpful.text)
        thread, count = read(thread=1)
        self.assertEqual(count, small_thread)
        self.assertEqual(len(thread.find_all("h3")), discuss.REPLIES)
        self.assertNotIn("Entry 52", thread.text)
        self.assertIn("Entry 52", self.page(thread=1, focus=52))
        self.assertEqual(thread.html["lang"], "en")
        self.assertEqual(thread.html["dir"], "ltr")
        self.assertTrue(thread.select_one("main h1"))
        self.assertTrue(thread.select_one("article details > summary"))
        for control in thread.select("textarea,select,input:not([type=hidden])"):
            self.assertTrue(control.find_parent("label").get_text(strip=True))
        for control in thread.select("button,summary,a"):
            self.assertTrue(control.get_text(strip=True))
            self.assertNotIn("tabindex", control.attrs)

    def test_recheck_on_approval(self):
        self.send("create", text="A message")
        self.flags["proposal_comments"] = False
        self.decide_next(404)
        self.flags["proposal_comments"] = True
        self.store.privacy_ready = lambda: False
        self.decide_next(400)
        self.store.privacy_ready = lambda: True
        self.decide_next()
        self.send("reply", self.other, post=1, text="Before closing")
        self.send("resolve", self.mod, post=1, outcome="Set aside", reason="Wrong topic")
        self.decide_next(409)
        self.assertNotIn("Before closing", self.page(thread=1))
        self.db.execute("UPDATE accounts SET test=1 WHERE id=?", (self.user["id"],))
        self.send("create", text="Test account", status=403)
        self.db.execute("DELETE FROM roles WHERE project='*'")
        self.send("reopen", self.mod, post=1, status=403)

    def test_boundaries(self):
        self.assertFalse(json.loads((ROOT/"editor/config.json").read_text())["features"]["proposal_comments"])
        for flag in ("moderation", "proposal_comments"):
            with patch.dict(self.flags, {flag: False}):
                self.page(status=404)
                self.send("create", text="Off", status=404)
        for url in ("/en/projects/wlf/", "/en/papers/wlf/", "/en/ideas/private/", "../paper.md"):
            self.page(url, status=404)
            self.send("create", url=url, text="No", status=404)
        for key, value in (("project", ["wlf"]), ("discussion_excluded", True), ("private", True)):
            with patch.dict(self.items[0], {key: value}):
                self.page(IDEA, status=404)
        for text in ("@handle", "I-123", "/home/path", "<script>", " ", "x"*2001):
            self.send("create", text=text, status=400)
        self.send("create", text="No", mention=99, status=409)
        self.assertEqual(self.b.send(discuss.ROUTE, dict(on=QUESTION, op="create"))[0], 403)
        self.send("create", text="Keep private.")
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.decide_next(403)
        self.decide_next()
        html = self.page(browser=self.anon)
        for value in (self.user["id"], self.user["account"], "paper.md", "csrf",
                      self.db.execute("SELECT ticket FROM intake").fetchone()[0]):
            self.assertNotIn(value, html)
        self.db.execute("UPDATE accounts SET ai=1 WHERE handle='editorial'")
        self.send("resolve", self.mod, post=1, outcome="Answered", reason="AI", status=403)


if __name__ == "__main__":
    unittest.main()
