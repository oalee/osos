"""Offline maintainer decisions, using real templates with scratch stores and synthetic people."""
import ast
import json
import sqlite3
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import test_fp0304 as papers
import test_record_edit as edits
import test_record_links as links
import test_record_merge as merges
import test_record_maintain as adoption
import test_project_join as projects
import test_project_start as starts
import decision

ROOT = papers.ROOT
EDITOR = ROOT / "editor"
WORDS = ["Sent, waiting", "Returned to you", "Accepted", "Accepted in part",
         "Not accepted", "Held for a first look", "Taken back"]
ACTIONS = ["Accept", "Ask for changes", "Decline"]
WHY = "Why? Write at least one sentence."
REASON = "Please cite the observation log."


class Decisions(unittest.TestCase):
    def fixture(self, cls):
        case = cls()
        self.addCleanup(case.doCleanups)
        case.setUp()
        return case

    def check_form(self, page, count=1):
        controls = page.select('form:has(textarea[name=reason]):has(select)')
        self.assertEqual(len(controls), count)
        for form in controls:
            select, = form.select("select")
            self.assertTrue(select.has_attr("required"))
            self.assertTrue(select.parent.get_text(strip=True).startswith("Decision"))
            self.assertEqual([o.text for o in select.select("option")], ["Choose a decision", *ACTIONS])
            self.assertFalse(select.option["value"])
            self.assertFalse(select.select("[selected]"))
            reason, = form.select("textarea")
            self.assertEqual(reason["name"], "reason")
            self.assertEqual(reason["dir"], "auto")
            self.assertTrue(reason.has_attr("required"))
            self.assertEqual(reason.find_parent("label").get_text(strip=True), WHY)
            button, = form.select("button")
            self.assertEqual(button.text, "Save decision")
        return controls[0]

    def test_vocabulary_and_template_ownership(self):
        doc = " ".join((ROOT/"docs/design/collaborate-on-records.md").read_text().split())
        self.assertIn(" · ".join(WORDS).replace("Not accepted", "Not accepted: reason"), doc)
        self.assertEqual(list(decision.SPEC["status"].values()), WORDS)
        self.assertEqual(list(decision.SPEC["choices"].values()), ACTIONS)
        self.assertEqual(decision.SPEC["reason"], WHY)
        queue = json.loads((EDITOR/"decision-waits-for-farsi.json").read_text())
        self.assertTrue(set(WORDS + ACTIONS + [WHY]) <= set(queue))
        # Prohibit local copies too. A new synonym must not silently bypass the form.
        forbidden = set(WORDS + ACTIONS + [WHY, "Decline", "Declined", "Rejected", "Reject",
            "Waiting for review", "Waiting for a first look", "Changes requested", "Returned for changes",
            "Record this decision", "Grant adoption", "Decline adoption", "Accept link", "Decline link",
            "Save decision", "Choose a decision", "Send answer"])
        for name in ("record_edit", "record_links_ui", "record_merge_ui", "record_maintain_ui",
                     "project_join_ui", "project_start", "proposal_page", "account_ui", "notify"):
            source = (EDITOR/(name + ".py")).read_text()
            if name not in ("account_ui", "notify"):
                self.assertIn("decisions_ui.form(", source, name)
            for node in ast.walk(ast.parse(source)):
                if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
                    continue
                if name == "account_ui" and not (node.value in WORDS or node.value in
                        {"Waiting for a first look", "Changes requested", "Returned for changes"}):
                    continue  # Other account screens include invitation and moderation actions.
                self.assertNotIn(node.value, forbidden, (name, node.lineno))
                self.assertNotRegex(node.value, r"^Reason for (this|the|your) (answer|decision)")
                if name not in ("account_ui", "proposal_page"):
                    self.assertNotRegex(node.value, r'<(?:textarea|input|select) [^>]*name="(?:reason|decision)"')
        for script in ("main.js", "inbox.mjs", "review-session.mjs", "sentence-review.mjs"):
            source = (EDITOR/"src"/script).read_text()
            self.assertIn("from './decision.mjs'", source)
            for word in WORDS + [WHY, "Reject", "Decline this suggestion", "Choose a decision", "Save decision", "Reason for declining",
                                  "Declined", "Rejected", "Changes requested", "Waiting for review",
                                  "What should the contributor change?", "Reason for declining the other changes"]:
                for quote in ("'", '"', "`"):
                    self.assertNotIn(quote + word + quote, source, script)

    def test_record(self):
        f = self.fixture(edits.Review)
        path = f.send()
        f.act(f.a, path, "admit")
        self.check_form(f.get(f.a, path))
        f.decide(path, "title", "return", reason=REASON)
        self.assertIn("Returned to you", f.get(f.b, path).text)

    def test_link(self):
        f = self.fixture(links.Links)
        path = f.send()
        f.act(f.a, path, "admit")
        page = f.get(f.a, path)
        self.check_form(page)
        self.assertEqual(len(page.select("textarea")), 1)
        old = f.fields(f.a, path, "accept")
        f.act(f.a, path, "return", REASON)
        f.post(f.a, old, 409, reason=REASON)
        self.assertIn("Returned to you", f.get(f.b, path).text)
        self.assertIn(REASON, f.get(f.b, path).text)
        self.assertNotIn(REASON, f.get(f.reader, links.address("lake")).text)
        self.assertNotEqual(path, f.send())

    def test_merge(self):
        f = self.fixture(merges.Structure)
        for path in (merges.HOME, merges.HOME + "&split"):
            why, = f.get(f.b, path).select('textarea[name=why]')
            self.assertEqual(why.find_parent("label").get_text(strip=True), WHY)
        path = f.send()
        self.check_form(f.get(f.a, path))
        f.decide(f.a, path, "rain")
        f.decide(f.c, path, "river", op="return", reason=REASON)
        page = f.get(f.b, path)
        self.assertIn("Returned to you", page.text)
        self.assertIn(REASON, page.text)
        self.assertFalse(f.history("river"))
        self.assertNotEqual(f.send(), path)

    def test_adoption(self):
        f = self.fixture(adoption.Maintenance)
        f.post(f.a, "step")
        f.post(f.c, "ask")
        f.post(f.a, "object")
        f.now += adoption.care.WEEK
        self.check_form(f.get(f.d))
        f.post(f.d, "return", reason=REASON)
        self.assertFalse(f.leads())
        self.assertIn("Returned to you", f.get(f.c).text)
        self.assertIn(REASON, f.get(f.c).text)
        f.post(f.c, "ask")
        self.assertFalse(f.leads())

    def test_project_proposal(self):
        f = self.fixture(starts.Journey)
        query = f.save()
        f.send(query)
        self.check_form(f.get(f.author, query))

    def test_join(self):
        f = self.fixture(projects.Participation)
        f.ask()
        for viewer in (f.reader, f.lead):
            link, = f.get(viewer).select('nav.record-nav a[href="/account/for-you/"]')
            self.assertEqual(link.text, "For you")
        self.check_form(f.get(f.lead))
        data = f.decision("returned")
        f.post(f.lead, dict(data, reason="Why"), 400)
        f.post(f.lead, data)
        f.post(f.lead, dict(data, decision="accepted"), 409)
        self.assertIn("Returned to you", f.get(f.reader).text)
        self.assertNotIn(f.uid, projects.project.member_ids(f.db, f.store, "first"))
        f.ask()

    def test_stored_upgrade(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        path = Path(scratch.name) / "accounts.sqlite"
        db = sqlite3.connect(path)
        self.addCleanup(db.close)
        db.executescript("""PRAGMA foreign_keys=ON;
          CREATE TABLE accounts(id PRIMARY KEY, deleted INTEGER DEFAULT 0);
          INSERT INTO accounts(id) VALUES('lead'),('writer');
          CREATE TABLE project_requests(number INTEGER PRIMARY KEY AUTOINCREMENT,project,uid,
              sent,plan,task,decision CHECK(decision IN ('accepted','declined')),reason,lead,answered);
          INSERT INTO project_requests VALUES (2,'rain','writer',1,'Check it.',NULL,NULL,NULL,NULL,NULL);
          UPDATE sqlite_sequence SET seq=8 WHERE name='project_requests';
          CREATE TRIGGER leave_projects AFTER UPDATE OF deleted ON accounts BEGIN DELETE FROM project_requests; END;""")
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("UPDATE project_requests SET decision='returned'")
        db.rollback()
        db.close()
        projects.joins.upgrade_stored(path)
        db = sqlite3.connect(path)
        self.addCleanup(db.close)
        db.execute("PRAGMA foreign_keys=ON")
        version = db.execute("PRAGMA schema_version").fetchone()
        projects.joins.upgrade_stored(path)
        self.assertEqual(db.execute("PRAGMA schema_version").fetchone(), version)
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("UPDATE project_requests SET decision='unknown',reason='No',lead='lead'")
        db.rollback()
        projects.joins.answer(db, "rain", 2, "lead", "returned", REASON, 3, lambda uid: True)
        projects.joins.ask(db, "rain", "writer", "Check the notes.", None, 4)
        self.assertEqual(db.execute("SELECT max(number) FROM project_requests").fetchone()[0], 9)
        db.execute("UPDATE accounts SET deleted=1 WHERE id='writer'")
        self.assertEqual(db.execute("SELECT number,decision FROM project_requests").fetchall(), [(2, "returned")])

    def test_paper(self):
        f = self.fixture(papers.Loop)
        f.send()
        original = f.paper
        page = BeautifulSoup(f.call(papers.OWNER), "html.parser")
        form = self.check_form(page, 2)
        data = dict(action=form.select("option")[1]["value"], reason=REASON,
                    revision=form.select_one("[name=revision]")["value"])
        f.call(papers.SENDER, data=data, code=403)
        cid = next(r["id"] for r in f.store.threads.rows.values() if r["kind"] == "change")
        for person in (papers.OWNER, papers.SENDER):
            row = next(r for r in f.store.thread_list(papers.FID, f.paper, person) if r["id"] == cid)
            self.assertEqual(row.get("return_revision"), data["revision"] if person == papers.OWNER else None)
        f.call(papers.OWNER, data=dict(data, reason=" "), code=400)
        f.call(papers.OWNER, data=dict(data, reason="privateword"), code=422)
        with patch.dict("os.environ", OSOS_MADE_BY="ai"):
            f.call(papers.OWNER, data=data, code=403)
        self.assertEqual(f.paper, original)
        f.call(papers.OWNER, data=data, code=303)
        f.call(papers.OWNER, data=data, code=409)
        self.assertNotIn('value="return"', f.call(papers.OWNER))
        self.assertIn(REASON, f.call())
        self.assertIn("A blue bird.", f.paper)


if __name__ == "__main__":
    unittest.main()
