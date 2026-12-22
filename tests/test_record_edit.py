"""Offline account HTTP, SQLite and static record fixtures. No sockets or working copies."""
from datetime import datetime, timedelta, timezone
import json
import os
from unittest.mock import patch
import unittest

from bs4 import BeautifulSoup
import test_open_signup as signup
import test_public_copies
from test_platform import Browser, ROOT
import record_edit as records
from say import record_pages as pages

WHY = "This makes the dates easier to check."
REASON = "The new wording matches our notes."
PARTS = dict(title="Rainfall", summary="Watch the rain.", body="Measure weekly.", needs="A gauge")
URL = pages.ROUTE
INBOX = "/account/for-you/"


def entry(kind, key, age=10):
    return dict(kind=kind, writer="Alder", url=f"/en/{kind}s/{key}/",
                created=(datetime.now(timezone.utc)-timedelta(days=age)).isoformat(),
                versions=[dict(parts=PARTS)])


class Review(signup.SignupFixture):
    account = test_public_copies.Copies.account

    def setUp(self):
        super().setUp()
        self.writer, self.a = self.account("alder")
        self.sender, self.b = self.account("brook")
        self.other, self.c = self.account("cedar")
        self.catalogue = {}
        self.cfg = self.store.cfg
        self.cfg["features"]["record_proposals"] = True
        self.cfg["record_owners"] = {}
        for key, kind in zip(("river", "lake", "cloud", "bank", "ford", "pond"),
                             ("idea", "problem", "question", "project", "idea", "idea")):
            self.catalogue[key] = entry(kind, key)
            self.cfg["record_owners"][key] = dict(author=self.writer)
        self.db.execute("INSERT INTO roles VALUES(?,'project:bank','maintainer')", (self.writer,))
        self.enterContext(patch.object(pages, "catalogue", return_value=self.catalogue))
        self.enterContext(patch.object(pages, "settings", return_value=self.cfg))

    def get(self, browser, path, status=200):
        code, headers, body = browser.send(path)
        self.assertEqual(code, status, body[:300])
        self.assertEqual(headers["Cache-Control"], "no-store")
        return BeautifulSoup(body, "html.parser")

    def form(self, browser, path, select):
        doc = self.get(browser, path)
        node = doc.select_one(select)
        self.assertIsNotNone(node, doc.text)
        form = node.find_parent("form")
        self.assertEqual(form["action"], URL)
        return {x["name"]:x.get("value", x.text) for x in form.select("input,textarea")}

    def post(self, browser, fields, status=303, **kw):
        code, headers, body = browser.send(URL, dict(fields, **kw))
        self.assertEqual(code, status, body[:350])
        return headers.get("Location")

    def send(self, key="river", browser=None, **kw):
        browser = browser or self.b
        fields = self.form(browser, records.address(key)+"&new", '[name=op]')
        return self.post(browser, fields, **dict(dict(why=WHY, title="River levels"), **kw))

    def act(self, browser, path, op, **kw):
        return self.post(browser, self.form(browser, path, f'[name=op][value="{op}"]'), **kw)

    def decide(self, path, part, op, browser=None, **kw):
        browser = browser or self.a
        fields = self.form(browser, path, f'[name=part][value="{part}"]')
        return self.post(browser, fields, op=op, **dict(dict(reason=REASON), **kw))

    def journey(self, capture):
        def show(name, who, path, expected):
            doc = self.get(who, path)
            self.assertIn(expected, doc.text)
            self.assertEqual((doc.html["lang"], doc.html["dir"]), ("en", "ltr"))
            for control in doc.select("textarea,select,input:not([type=hidden])"):
                self.assertIsNotNone(control.find_parent("label"))
            self.assertNotIn(self.sender, str(doc))
            capture(name, str(doc), "editor/account.css")
            return doc

        show("write", self.b, records.address("river")+"&new", "Send to maintainer")
        path = self.send(summary="Rain in July.", body="Read the gauge daily.")
        self.assertEqual(path, records.address("river", 1))
        show("held", self.b, path, "Held for a first look")
        self.assertIn("Held for a first look", self.get(self.b, INBOX).text)
        self.assertIn("Waiting for you · 1", self.get(self.a, INBOX).text)
        self.get(self.c, path, 404)
        self.act(self.a, path, "admit")
        doc = show("review", self.a, path, "Sent, waiting")
        self.assertEqual(len(doc.select("select")), 3)
        stale = self.form(self.a, path, '[name=part][value=title]')
        self.decide(path, "title", "accept")
        self.post(self.a, stale, 409, op="accept", reason=REASON)
        self.decide(path, "summary", "decline", reason="", status=400)
        self.decide(path, "summary", "decline")
        self.decide(path, "body", "return", reason="Please specify when.")
        self.assertIn("Returned to you", self.get(self.b, INBOX).text)
        show("returned", self.b, path, "Please specify when.")
        self.assertEqual(path, self.act(self.b, path, "send", why=WHY, body="Read the gauge at noon."))
        self.assertIn("Round 2", self.get(self.a, path).text)
        self.decide(path, "body", "accept")
        doc = show("decided", self.b, path, "Accepted in part")
        self.assertIn("Please specify when.", doc.text)
        self.assertIn(REASON, doc.text)
        self.assertNotIn("Take this proposal back", doc.text)
        self.assertEqual(len(show("inbox", self.b, INBOX, "Accepted in part").select(f'a[href="{path}"]')), 1)
        history = records.address("river") + "&history"
        doc = show("history", self.b, history, "History (3)")
        for label in ("Written by Alder", "Improved by Brook", "Accepted by Alder", "Proposed by Brook", WHY, REASON):
            self.assertIn(label, doc.text)
        diff = show("compare", self.c, records.address("river")+"&compare=1&to=3", "Compare")
        self.assertIn("noon.", diff.text)
        self.assertNotIn("July", diff.text)
        self.assertTrue(diff.ins and diff.find("del"))

    def test_journey(self):
        self.journey(lambda *args: None)

    def test_guards(self):
        self.assertIs(json.loads((ROOT/"editor/config.json").read_text())["features"]["record_proposals"], False)
        url = records.address("river") + "&new"
        self.assertEqual(Browser(self.handler).send(url)[0], 303)
        fields = self.form(self.b, url, "[name=op]")
        self.assertEqual(self.b.send(URL, dict(fields, csrf="bad"))[0], 403)
        for flag in (False, 1, "true"):
            self.cfg["features"]["record_proposals"] = flag
            self.get(self.b, url, 404)
            self.post(self.b, fields, 404)
            self.assertNotIn("Propose a change", pages.released("/en/ideas/river/", "idea", str)[1])
        self.cfg["features"]["record_proposals"] = True
        for bad in (dict(wlf_text=True), dict(url="/en/ideas/wlf/"), dict(blind=True), dict(kind="paper")):
            with patch.dict(self.catalogue["river"], bad):
                self.get(self.a, url, 404)
                self.post(self.b, fields, 404)
        self.post(self.b, fields, 400, why=WHY)
        self.post(self.b, fields, 400, title="Changed", why="x")
        for value in ("/home/secret", "I-204", "@private", self.writer, "WLF"):
            self.post(self.b, fields, 422, why=WHY, title=value)
        self.post(self.b, fields, 403, op="edit", body="My edit")
        self.store.privacy_ready = lambda: False
        self.post(self.b, fields, 503, why=WHY, title="Changed")

    def test_grants_and_no_ai(self):
        path = self.send("bank")
        self.act(self.a, path, "admit")
        decision = dict(self.form(self.a, path, "[name=part]"), op="accept", reason=REASON)
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.post(self.a, decision, 403)
        self.db.execute("UPDATE accounts SET ai=1 WHERE id=?", (self.writer,))
        self.post(self.a, decision, 403)
        self.db.execute("UPDATE accounts SET ai=0 WHERE id=?", (self.writer,))
        self.db.execute("DELETE FROM roles WHERE uid=?", (self.writer,))
        self.post(self.a, decision, 404)
        self.get(self.a, path, 404)
        self.assertNotIn("Proposal 1", self.get(self.a, INBOX).text)
        self.assertEqual(self.db.execute("SELECT count(*) FROM record_versions").fetchone()[0], 1)

    def test_first_author_and_self_review(self):
        self.catalogue["lake"] = entry("problem", "lake", age=6)
        fields = self.form(self.a, records.address("lake"), "[name=op]")
        self.assertEqual(fields["op"], "edit")
        history = self.post(self.a, fields, summary="Today.")
        self.assertIn("Version 2", self.get(self.b, history).text)
        later = self.form(self.a, records.address("lake"), "[name=op]")
        self.catalogue["lake"] = entry("problem", "lake", age=7)
        self.post(self.a, later, 403, summary="After the week.")
        path = self.send("lake", self.a)
        self.act(self.a, path, "admit")
        decision = dict(self.form(self.a, path, "[name=part]"), op="accept", reason=REASON)
        self.cfg["record_owners"]["lake"]["maintainers"] = [self.other]
        self.post(self.a, decision, 403)
        self.decide(path, "title", "accept", browser=self.c)
        self.assertIn("Accepted by Cedar", self.get(self.b, history).text)
        path = self.send("cloud", self.a)
        self.decide(path, "title", "accept")
        self.assertIn("Accepted by the proposer", self.get(self.c, records.address("cloud")+"&history").text)

    def test_limits_withdrawal_and_credit(self):
        path = self.send()
        self.act(self.b, path, "withdraw")
        doc = self.get(self.b, path)
        self.assertIn("Taken back", doc.text)
        self.assertNotIn(WHY, doc.text)
        path = self.send()
        self.assertTrue(path.endswith("proposal=2"))
        self.act(self.a, path, "admit")
        self.send("lake")
        self.send("bank")
        self.send("pond")
        self.send("ford", status=429)
        self.db.execute("UPDATE intake SET created=created-90000")
        self.send("ford", status=429)
        self.decide(path, "title", "accept")
        self.send("ford")

    def test_recheck_privacy_and_removal(self):
        path = self.send()
        self.act(self.a, path, "admit")
        self.store.privacy_warn = lambda text: text == WHY
        self.decide(path, "title", "accept", status=422)
        self.store.privacy_warn = lambda text: False
        self.db.execute("UPDATE intake SET state='removed' WHERE kind='record'")
        self.get(self.a, path, 404)
        self.assertNotIn("Proposal 1", self.get(self.b, INBOX).text)

    def test_first_look_decline_and_week_boundary(self):
        path = self.send()
        self.act(self.a, path, "dismiss", reason="", status=400)
        self.act(self.a, path, "dismiss", reason=REASON)
        self.assertIn(REASON, self.get(self.b, path).text)
        self.assertIn("Not accepted", self.get(self.b, INBOX).text)
        for key in ("lake", "cloud", "bank", "ford"):
            self.send(key)
        self.db.execute("UPDATE accounts SET created=created-604800 WHERE id=?", (self.sender,))
        self.send("pond")

    def test_conflict_and_decline(self):
        path = self.send()
        self.act(self.a, path, "admit")
        self.send(status=409)
        other = self.send(browser=self.c, title="Flood levels")
        self.act(self.a, other, "admit")
        self.decide(other, "title", "accept")
        self.decide(path, "title", "accept", status=409)
        self.decide(path, "title", "decline")
        doc = self.get(self.b, path)
        self.assertIn("Not accepted", doc.text)
        self.assertIn(REASON, doc.text)
        self.assertNotIn("Improved by Brook", doc.text)

    def test_page_hooks(self):
        import items_index as items
        import project_pages as projects
        from items_fixture import generate
        for key in ("river", "lake", "cloud"):
            entry_ = self.catalogue[key]
            row = next(generate(kind=entry_["kind"]))
            row.update(url=entry_["url"], title=PARTS["title"])
            detail = dict(people=[], body="Old", original=row["title"], links=[], days=[], record={})
            source = '<main><h1>Question</h1><div id="question-tools"></div></main>' if key == "cloud" else ""
            html = items.item_page(None, row, detail, "en", source)
            self.assertIn("Propose a change", html)
            self.assertIn("Measure weekly.", html)
            self.assertNotIn("Propose a change", items.item_page(
                None, row, dict(detail, discussion_excluded=True), "en", source))
        data = dict(title="Original", doors=[])
        row = dict(q="Old question", st="Active", f="research", src="", problems=[], n=[])
        with patch.object(projects.project_story, "render", return_value=""):
            html = projects.home_body("bank", data, {}, row=row)
            self.assertIn("Propose a change", html)
            self.assertIn("Measure weekly.", html)
            self.assertNotIn("Propose a change", projects.home_body("bank", dict(data, blind=True), {}, row=row))

    def test_public_projection(self):
        for key, entry_ in self.catalogue.items():
            parts, panel = pages.released(entry_["url"], entry_["kind"], str)
            self.assertEqual(parts, PARTS)
            self.assertIn('href="/account/records/?record='+key, panel)
            self.assertNotIn(self.writer, panel)
        path = self.send(body="Rejected wording.")
        self.act(self.a, path, "admit")
        self.decide(path, "title", "accept")
        self.decide(path, "body", "decline")
        public = self.catalogue["river"]
        self.assertNotIn("Brook", pages.released(public["url"], "idea", str)[1])
        public["versions"] = records.versions(self.db, "river", public, AssertionError)
        parts, panel = pages.released(public["url"], "idea", str)
        self.assertEqual(parts["title"], "River levels")
        self.assertIn("Improved by", panel)
        self.assertIn("Compare with version", panel)
        self.assertNotIn("Rejected wording", panel)
        self.assertNotIn(self.sender, panel)


if __name__ == "__main__":
    unittest.main()
