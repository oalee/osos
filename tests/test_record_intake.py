"""Private English intake over the real HTTP handler, using in-memory accounts and fixtures."""
import json
import os
import sqlite3
import unittest
from unittest.mock import Mock, patch

from bs4 import BeautifulSoup
import test_record_edit as base
import test_record_links
from say_fixture import request
from say import record_writing as writing, server as say
import record_intake as intake

TITLE = "We need a personal teacher"
TEXT = "The teacher could explain the same result in different languages."
HINT = "This sounds like an idea. Which problem does it address?"
CHECKS = dict.fromkeys(("safe", "kind", "level", "parent"), "yes")


class Intake(base.signup.SignupFixture):
    account = base.Review.account
    get = base.Review.get
    add = test_record_links.Links.add

    def setUp(self):
        super().setUp()
        self.writer, self.a = self.account("alder")
        self.sender, self.b = self.account("brook")
        self.other, self.c = self.account("cedar")
        self.reader = base.Browser(self.handler)
        self.cfg = self.store.cfg
        self.cfg["record_owners"] = {}
        self.catalogue = {}
        for key, kind in (("lake", "problem"), ("cloud", "question"), ("bank", "project"),
                          ("ford", "idea"), ("pool", "problem")):
            self.add(key, kind)
        self.db.execute("INSERT INTO roles VALUES(?,'project:bank','maintainer')", (self.sender,))
        self.enterContext(patch.object(base.pages, "catalogue", return_value=self.catalogue))
        self.cfg["follow_release_api"] = str(base.ROOT)
        papers = {k:dict(url=f"/en/papers/{k}/", title="Published study") for k in ("first","private","blind","wlf")}
        self.enterContext(patch.object(intake.links.following, "read_release", return_value=dict(papers=papers)))
        self.cfg["features"].update(record_proposals=True, record_links=False)
        self.cfg["record_stewards"] = []
        self.enterContext(patch.object(say, "limited", return_value=False))
        self.enterContext(patch.object(say, "open_kinds", return_value={"problem", "idea"}))
        self.settings = {}
        self.enterContext(patch.object(say.notes, "settings", return_value=self.settings))
        self.enterContext(patch.object(writing, "QUESTIONS", Mock()))
        writing.QUESTIONS.read_text.return_value = "ask_enabled: true"
        self.enterContext(patch.object(intake.scale_live, "LIVE", Mock()))
        intake.scale_live.LIVE.is_file.return_value = False
        for key in ("access", "understand", "check", "lost"):
            self.add(key, "problem")
            self.catalogue[key]["level"] = "open-science"
        self.catalogue["understand"]["versions"][0]["parts"]["title"] = "Science is hard to understand"
        self.catalogue["ford"]["versions"][0]["parts"]["title"] = "A personal teacher"
        self.catalogue["bank"]["versions"][0]["parts"]["title"] = "Personal teacher training"
        self.catalogue["cloud"]["versions"][0]["parts"]["title"] = "Who needs a teacher?"
        self.catalogue["pool"]["area"] = "education"

    def fields(self, doc, op):
        node = doc.select_one(f'input[name=op][value="{op}"]')
        self.assertIsNotNone(node, doc.text)
        form = node.find_parent("form")
        self.assertEqual(form["action"], base.URL)
        return {x["name"]: x["value"] for x in form.select("input[type=hidden]")}

    def post(self, who, doc, op, status=200, **kw):
        code, headers, body = who.send(base.URL, self.fields(doc, op) | kw)
        self.assertEqual(code, status, body[:400])
        self.assertEqual(headers["Cache-Control"], "no-store")
        if status == 303:
            return headers["Location"]
        return BeautifulSoup(body, "html.parser")

    def start(self, kind="problem", title=TITLE):
        page = self.get(self.b, writing.address(kind))
        self.assertIsNone(page.select_one("textarea"))
        return self.post(self.b, page, "place", title=title)

    def draft(self, kind="problem", key="understand", **kw):
        return self.post(self.b, self.start(kind), "place", kind=kind, search="", part_of=key, **kw)

    def send(self, kind="problem", key="understand", status=303):
        return self.post(self.b, self.draft(kind, key), "submit-item", status, body=TEXT)

    def stored(self):
        return [(state, json.loads(raw)["placement"]) for state, raw in
                self.db.execute("SELECT state,payload FROM intake WHERE kind='new-record' ORDER BY rowid")]

    def test_title_lookup_and_optional_kind_hint(self):
        doc = self.start()
        self.assertEqual(doc.text.count(HINT), 1)
        self.assertLess(doc.text.index("Is it one of these?"), doc.text.index("Is this something wrong"))
        self.assertLess(doc.text.index(HINT), doc.text.index("What is it part of?"))
        self.assertFalse(doc.select("textarea"))
        matches = [a["href"] for a in doc.select('a[aria-label^="Add to it"]')]
        self.assertEqual(set(matches), {base.records.address(k)+"&new" for k in ("ford", "bank", "cloud")})
        self.assertIsNotNone(self.get(self.b, matches[0]).select_one('textarea[name="body"]'))
        for label in ("A platform for sharing results", "AN AI THAT explains papers"):
            self.assertIn(HINT, self.start(title=label).text)
        self.assertNotIn(HINT, self.start("idea").text)
        self.assertNotIn(HINT, self.start(title="Many people cannot understand science").text)
        self.assertFalse(self.stored())
        draft = self.post(self.b, doc, "place", kind="idea", search="", part_of="understand")
        self.assertIn("Addresses", draft.text)
        self.post(self.b, draft, "submit-item", 303, body=TEXT)
        self.send()
        self.assertEqual(self.stored()[0][1]["addresses"], ["understand"])
        self.assertEqual(self.stored()[1][1]["parent"], "understand")

    def test_search_roots_area_and_project_membership(self):
        doc = self.start()
        self.assertEqual(len(doc.select('[name=part_of][required]')), 7)
        self.assertIn("Your projects", doc.text)
        self.assertIn("Education", doc.text)
        self.assertNotIn("education", [v["value"] for v in doc.select("[name=part_of]")])
        for extra in (dict(area="education"), dict(search="POOL")):
            found = self.post(self.b, doc, "place", kind="problem", refresh="yes", **extra)
            self.assertEqual([x["value"] for x in found.select('[name=part_of]')], ["pool"])
        self.db.execute("DELETE FROM roles WHERE project='project:bank'")
        self.assertNotIn("Your projects", self.start().text)
        self.db.execute("INSERT INTO project_members VALUES('bank',?)", (self.sender,))
        self.assertIn("Your projects", self.start().text)
        self.send("question", "bank")
        place = self.stored()[0][1]
        self.assertEqual((place["level"], place["project"]), ("project", "bank"))
        self.assertNotIn("parent", place)

    def test_question_about_idea_and_paper(self):
        doc = self.start("question", "Published study")
        self.assertIn("paper%3Dfirst", str(doc))
        self.send("question", "paper-first")
        self.send("question", "ford")
        self.send("question", "cloud")
        self.assertEqual(self.stored()[0][1]["asked-about"], ["paper-first"])
        self.assertEqual(self.stored()[0][1]["level"], "project")
        self.assertEqual(self.stored()[1][1]["asked-about"], ["ford"])
        self.assertEqual(self.stored()[2][1]["parent"], "cloud")

    def test_server_validation_privacy_and_stale_selection(self):
        doc = self.start()
        for key in ("", "education", "ford", "cloud", "paper-private", "paper-blind", "paper-wlf", "new"):
            self.post(self.b, doc, "place", 400, kind="problem", part_of=key, search="")
        draft = self.draft()
        for fields in (dict(parent="other"), dict(level="world"), dict(project="bank"), dict(body="")):
            self.post(self.b, draft, "submit-item", 400, **(dict(body=TEXT) | fields))
        self.post(self.b, draft, "submit-item", 422, body="Internal I-073")
        self.catalogue["understand"]["level"] = "world"
        self.post(self.b, draft, "submit-item", 409, body=TEXT)
        self.cfg["record_owners"]["understand"]["private"] = True
        self.post(self.b, draft, "submit-item", 400, body=TEXT)
        self.assertNotIn("Science is hard to understand", self.start(title="Science is hard").text)
        self.assertFalse(self.stored())

    def test_first_look_checks_and_access(self):
        path = self.send("idea")
        self.assertIn("Held for a first look", self.get(self.b, path).text)
        self.assertIn(path, str(self.get(self.a, base.INBOX)))
        self.get(self.c, path, 404)
        self.assertNotIn(TITLE, self.get(self.c, base.INBOX).text)
        review = self.get(self.a, path)
        self.assertEqual(len(review.select("input[type=checkbox][required]")), 4)
        self.assertIn("Kind · Idea", review.text)
        self.assertIn("Level · Open science", review.text)
        self.assertIn("Science is hard to understand", review.text)
        for key in CHECKS:
            self.post(self.a, review, "admit-item", 400, **(CHECKS | {key:"no"}))
        self.post(self.a, review, "admit-item", 303, **CHECKS)
        self.post(self.a, review, "admit-item", 409, **CHECKS)
        self.send()
        self.assertEqual([s for s,p in self.stored()], ["screened", "screened"])
        self.post(self.a, self.get(self.a, path), "accept-item", 303, reason="This would help learners.")
        self.assertIn("Accepted. Publication is a separate step.", self.get(self.b, path).text)
        self.assertFalse(self.db.execute("SELECT * FROM record_versions").fetchall())

    def test_revocation_withdrawal_and_decline(self):
        path = self.send()
        review = self.get(self.a, path)
        self.cfg["record_owners"]["understand"]["author"] = self.other
        self.post(self.a, review, "admit-item", 404, **CHECKS)
        self.post(self.b, self.get(self.b, path), "withdraw-item", 303)
        self.get(self.c, path, 404)
        path = self.send()
        self.post(self.c, self.get(self.c, path), "dismiss-item", 303, reason="This belongs under language.")
        self.assertIn("This belongs under language.", self.get(self.b, path).text)
        self.send()
        self.send(status=429)
        self.assertEqual([s for s,p in self.stored()], ["withdrawn", "declined", "held"])

    def test_switches_sessions_and_pauses(self):
        self.assertIn(writing.address("idea"), str(self.get(self.b, "/account/")))
        self.assertNotIn("?raise=", str(self.get(self.b, "/account/?lang=fa")))
        self.assertEqual(self.reader.send(writing.address("idea"))[0], 303)
        draft = self.draft()
        self.assertEqual(self.b.send(base.URL, dict(op="place"))[0], 403)
        say.open_kinds.return_value = {"idea"}
        self.post(self.b, draft, "submit-item", 404, body=TEXT)
        writing.QUESTIONS.read_text.return_value = "ask_enabled: false"
        self.get(self.b, writing.address("question"), 404)
        self.settings["paused_until"] = "2099-01-01"
        self.get(self.b, writing.address("idea"), 404)
        self.settings.clear()
        with patch.dict(os.environ, OSOS_MADE_BY="agent"):
            self.get(self.b, writing.address("idea"), 403)
        self.cfg["features"]["record_proposals"] = False
        self.get(self.b, writing.address("idea"), 404)
        self.assertFalse(self.stored())

    def test_indexed_lookup_and_bounded_picker(self):
        import scale_build
        for n in range(2500):
            key = "river" + str(n)
            self.add(key, "problem")
        self.catalogue["river2499"]["versions"][0]["parts"]["title"] = "Distant river crossing"
        index = sqlite3.connect(":memory:")
        scale_build.compile_index(index, [
            dict(url="/en/ideas/ford/", title="New teacher", kind="idea", languages=["en"],
                 state="open", needs=[], topics=[], created="", updated=""),
            dict(url="/en/problems/unlisted/", title="New teacher", kind="problem", languages=["en"],
                 state="open", needs=[], topics=[], created="", updated="")])
        intake.scale_live.LIVE.is_file.return_value = True
        intake.scale_live.LIVE.resolve.return_value.as_uri.return_value = "file:///fixture"
        statements = []
        self.db.set_trace_callback(statements.append)
        with patch.object(sqlite3, "connect", return_value=index) as connect:
            doc = self.start(title="New teacher")
            connect.assert_called_once_with("file:///fixture?mode=ro&immutable=1", uri=True)
        intake.scale_live.LIVE.is_file.return_value = False
        self.assertNotIn("unlisted", str(doc))
        self.assertLessEqual(len(doc.select("[name=part_of]")), 25)
        self.assertLess(len(statements), 200)
        doc = self.post(self.b, doc, "place", kind="problem", search="Distant riv", refresh="yes")
        self.assertEqual([x["value"] for x in doc.select("[name=part_of]")], ["river2499"])
        self.assertIn("Distant river crossing", self.start(title="Distant river crossing").find("li").text)

    def test_hidden_and_superseded_records(self):
        self.catalogue["cloud"]["hidden"] = True
        self.cfg["record_owners"]["ford"]["blind"] = True
        self.store.projects["Private"] = "bank"
        self.db.execute("INSERT INTO record_routes VALUES('lake','/en/problems/lake/',NULL,NULL)")
        self.db.execute("INSERT INTO paper_blocks VALUES(?,'record:pool')", (self.sender,))
        doc = self.start("question")
        for key in ("cloud", "ford", "bank", "lake", "pool"):
            self.assertNotIn(self.catalogue[key]["url"], str(doc))
            self.assertFalse(doc.select(f'[name=part_of][value="{key}"]'))
            self.post(self.b, doc, "place", 400, kind="question", search="", part_of=key)

    def test_project_child_and_first_look_revalidation(self):
        self.catalogue["lake"].update(level="project", project="bank")
        path = self.send("idea", "lake")
        place = self.stored()[0][1]
        self.assertEqual((place["level"], place["project"], place["addresses"]), ("project", "bank", ["lake"]))
        review = self.get(self.a, path)
        self.catalogue["lake"].update(level="world")
        self.post(self.a, review, "admit-item", 409, **CHECKS)
        self.assertEqual(self.stored()[0][0], "held")
        self.assertIsNone(self.db.execute("SELECT checked_by FROM record_submissions").fetchone()[0])

    def test_no_self_review_and_steward_fallback(self):
        self.cfg["record_stewards"] = [self.other]
        self.cfg["record_owners"]["understand"]["author"] = self.sender
        path = self.send()
        review = self.get(self.c, path)
        self.assertNotIn("Send to review", self.get(self.b, path).text)
        self.post(self.c, review, "admit-item", 303, **CHECKS)
        self.assertEqual(self.db.execute("SELECT checked_by FROM record_submissions").fetchone()[0], self.other)
        self.cfg["record_owners"]["understand"]["author"] = self.writer
        self.get(self.c, path, 404)
        self.post(self.a, self.get(self.a, path), "dismiss-item", 303, reason="Please check the title.")

    def test_switch_change_between_steps_and_escaped_search(self):
        doc = self.start()
        self.settings.update(contribution_meter=True, kind_pauses={"ask": "2099-01-01"})
        self.get(self.b, writing.address("question"), 404)
        say.open_kinds.return_value = {"problem"}
        self.post(self.b, doc, "place", 404, kind="idea", search="", part_of="understand")
        empty = self.post(self.b, doc, "place", kind="problem", refresh="yes", search='"><script>bad()</script>')
        self.assertIn("No items found", empty.text)
        self.assertFalse(empty.select("script"))
        self.assertNotIn(TITLE, str(empty.select("a")))
        self.assertFalse(self.stored())

    def test_inherited_project_must_be_public(self):
        self.catalogue["lake"].update(level="project", project="bank")
        draft = self.draft("problem", "lake")
        self.cfg["record_owners"]["bank"]["private"] = True
        self.post(self.b, draft, "submit-item", 400, body=TEXT)
        self.assertNotIn("Lake study", self.start(title="Lake").text)
        self.assertFalse(self.stored())

    def test_off_keeps_original_writer(self):
        with patch.object(say.notes, "EDITOR", Mock()), patch.object(say, "store") as save:
            say.notes.EDITOR.read_text.return_value = '{"features":{"record_proposals":false}}'
            code, _ = request("/say", json.dumps(dict(project="problems", part="new",
                              kind="newproblem", title=TITLE, text=TEXT)).encode())
            self.assertEqual(code, 200)
            save.assert_called_once()

    def test_old_writers_cannot_skip_placement(self):
        with patch.object(say.notes, "EDITOR", Mock()), patch.object(say, "store") as save:
            say.notes.EDITOR.read_text.return_value = json.dumps({"features": self.cfg["features"]})
            for project, kind in (("open", "problem"), ("open", "idea"), ("problems", "newproblem")):
                code, body = request("/say", json.dumps(dict(project=project, part="new", kind=kind,
                                                            title=TITLE, text=TEXT)).encode())
                self.assertEqual(code, 409, body)
                self.assertEqual(json.loads(body)["url"], writing.address(kind.removeprefix("new")))
            save.assert_not_called()


if __name__ == "__main__":
    unittest.main()
