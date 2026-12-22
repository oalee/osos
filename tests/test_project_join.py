"""Offline account, release and project fixtures. No listener or filesystem database."""
import ast
import json
import os
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup
from test_open_signup import SignupFixture, Browser, ROOT, identity
import test_public_copies
import account_ui
import auth
import features
import project_join as project
from say import join_requests as joins

sys.path.insert(0, str(ROOT / "tools"))
import project_pages
import contribution_door

URL = joins.PROJECT_ROUTE
FIRST = URL + "?project=first"
PLAN = "I can check the dates."
REASON = "We need help checking dates."


class Participation(SignupFixture):
    account = test_public_copies.Copies.account

    def setUp(self):
        super().setUp()
        self.lid, self.lead = self.account("maple")
        self.uid, self.reader = self.account("willow")
        self.other_id, self.other = self.account("beech", "author")
        self.db.execute("INSERT INTO roles VALUES(?,'project:first','maintainer')", (self.lid,))
        self.db.execute("INSERT INTO roles VALUES(?,'project:second','author')", (self.other_id,))
        self.flags = self.store.cfg["features"]
        self.flags["project_join"] = True
        self.rows = [dict(slug="first", title="Collecting review dates"),
                     dict(slug="second", title="Testing water quality")]
        self.store.cfg.update(project_join_projects=["first", "second"], follow_release_api="/fixture/api")
        self.enterContext(patch.object(Path, "resolve", lambda path, **kw: path))
        self.enterContext(patch.object(project.following, "read_release", self.release))

    def release(self, path, name):
        self.assertEqual((str(path), name), ("/fixture/api", "projects"))
        return dict(projects=self.rows)

    def get(self, browser, path=FIRST, code=200):
        status, headers, body = browser.send(path)
        self.assertEqual(status, code, body[:500])
        self.assertEqual(headers["Cache-Control"], "no-store")
        for value in (self.uid, self.lid, self.other_id, "/fixture", "project:first"):
            self.assertNotIn(value, body)
        return BeautifulSoup(body, "html.parser")

    def fields(self, browser, op, path=FIRST):
        form = self.get(browser, path).select_one(f'input[name=op][value="{op}"]').find_parent("form")
        self.assertEqual(form["action"], URL)
        return {x["name"]: x["value"] for x in form.select('input[type="hidden"]')}

    def post(self, browser, data, code=303, **kw):
        status, headers, body = browser.send(URL, data, **kw)
        self.assertEqual(status, code, body[:500])
        if code == 303:
            self.assertEqual(headers["Location"], URL + "?project=" + data["project"])

    def add(self, public=True, what="Collect review dates"):
        data = dict(self.fields(self.lead, "add"), what=what, done="Every journal has a date.")
        if public:
            data["all"] = "yes"
        self.post(self.lead, data)

    def ask(self):
        data = dict(self.fields(self.reader, "ask"), plan=PLAN)
        self.post(self.reader, data)
        return data

    def decision(self, state="accepted"):
        return dict(self.fields(self.lead, "answer"), decision=state, reason=REASON)

    def test_gate_and_project_home(self):
        config = json.loads((ROOT / "editor/config.json").read_text())
        self.assertIs(config["features"]["project_join"], False)
        self.assertEqual(config["project_join_projects"], [])
        row = dict(s="first", src="", f="", q="", n=[], st="Active", problems=[])
        entry = dict(doors=[], title="Collecting review dates")
        def link():
            with patch.object(contribution_door.notes, "EDITOR") as config:
                config.read_text.return_value = json.dumps(self.store.cfg)
                return project_pages.overview(row, entry)
        self.assertIn(FIRST, link())
        entry["blind"] = True
        self.assertNotIn(URL, link())
        entry["blind"] = False
        data = self.fields(self.reader, "ask")
        for value in ("true", 1, None, False):
            self.flags["project_join"] = value
            self.assertNotIn(URL, link())
            self.get(self.reader, code=404)
            self.post(self.reader, data, 404)
            self.assertEqual(project.member_ids(self.db, self.store, "first"), set())

    def test_release_and_login_return(self):
        status, headers, _ = Browser(self.handler).send(FIRST)
        self.assertEqual(status, 303)
        self.assertEqual(parse_qs(urlparse(headers["Location"]).query)["next"], [FIRST])
        self.assertEqual(account_ui.destination(FIRST, "", self.store), FIRST)
        for path in (FIRST + "&project=first", FIRST + "/..", URL + "?project=%77lf", URL + "?project=missing"):
            self.assertFalse(account_ui.destination(path, "", self.store))
            self.get(self.reader, path, 404)
        for key in ("blind", "private", "withdrawn", "wlf_text"):
            with patch.dict(self.rows[0], {key: True}):
                self.get(self.reader, code=404)
        self.store.projects["Blind"] = "first"
        self.get(self.reader, code=404)
        self.store.projects.clear()
        self.rows.clear()
        self.get(self.reader, code=404)

    def test_wlf_and_aliases(self):
        self.flags.update(dict.fromkeys(features.NAMES, True))
        data = self.fields(self.lead, "add")
        for slug in ("wlf", "wlf-propaganda", "with-wlf", "alias"):
            self.rows.append(dict(slug=slug, title="Another project"))
            self.store.cfg["project_join_projects"].append(slug)
            self.store.projects["WLF"] = slug
            self.get(self.lead, URL + "?project=" + slug, 404)
            self.post(self.lead, dict(data, project=slug, what="Check dates", done="Dates checked."), 404)
            self.assertFalse(project.member_ids(self.db, self.store, slug))

    def test_task_credit_and_membership(self):
        self.add()
        self.add(False, "Check the notes")
        self.post(self.reader, self.fields(self.reader, "take"))
        self.post(self.reader, self.fields(self.reader, "finish"))
        self.assertIn("Willow · You · Helper", self.get(self.reader).text)
        self.assertNotIn("Take task", self.get(self.reader).text)
        self.assertEqual(project.member_ids(self.db, self.store, "first"), {self.lid})
        ask = self.fields(self.reader, "ask")
        self.post(self.reader, dict(ask, plan="", task="1"))
        self.assertIn("Task · Collect review dates", self.get(self.lead).text)
        self.post(self.lead, self.decision())
        page = self.get(self.reader)
        self.assertIn("Willow · You · Member", page.text)
        self.assertIn("Take task", page.text)
        self.assertNotIn("Ask to join", page.text)
        self.post(self.reader, self.fields(self.reader, "take"))
        self.post(self.reader, self.fields(self.reader, "finish"))
        self.assertIn("Willow · You · Member", self.get(self.reader).text)
        self.assertEqual(project.member_ids(self.db, self.store, "first"), {self.lid, self.uid})
        self.assertEqual(project.lead_ids(self.db, self.store, "first"), {self.lid})
        self.assertEqual(project.member_ids(self.db, self.store, "second"), {self.other_id})
        self.assertFalse(auth.user_for_cookie(self.reader.session)["roles"])
        self.assertNotIn(REASON, self.get(self.other).text)
        self.db.execute("UPDATE accounts SET disabled=1 WHERE id=?", (self.uid,))
        self.assertEqual(project.member_ids(self.db, self.store, "first"), {self.lid})

    def test_ownership_races_and_project_isolation(self):
        self.add()
        self.add(False)
        data = self.fields(self.reader, "take")
        other = self.fields(self.other, "take")
        self.post(self.other, dict(other, task="2"), 409)
        self.post(self.other, dict(other, project="second"), 409)
        self.post(self.reader, data)
        self.post(self.other, other, 409)
        self.post(self.other, dict(other, op="finish"), 409)
        self.post(self.other, dict(self.fields(self.other, "ask"), task=data["task"], plan=""), 400)
        self.post(self.reader, dict(self.fields(self.reader, "ask"), project="second", task=data["task"], plan=""), 400)
        finish = self.fields(self.reader, "finish")
        self.post(self.reader, finish)
        self.post(self.reader, finish, 409)
        self.post(self.reader, data, 409)

    def test_no_answer_means_still_waiting(self):
        ask = self.ask()
        self.post(self.reader, ask, 409)
        sent = time.time() - joins.WAIT
        self.db.execute("UPDATE project_requests SET sent=?", (sent + 60,))
        self.assertIn("Sent, waiting", self.get(self.reader).text)
        self.db.execute("UPDATE project_requests SET sent=?", (sent,))
        for browser in (self.reader, self.lead):
            self.assertIn("No answer yet", self.get(browser).text)
            page = self.get(browser, "/account/for-you/")
            self.assertIn(FIRST, str(page))
            self.assertNotIn(PLAN, page.text)
        self.assertIn("1 waiting", self.get(self.lead, "/account/for-you/").text)
        self.assertNotIn(PLAN, self.get(self.other).text)
        self.assertNotIn("No answer yet", self.get(self.other).text)
        answer = self.decision("declined")
        self.post(self.lead, answer)
        self.post(self.lead, dict(answer, decision="accepted"), 409)
        page = self.get(self.reader)
        self.assertIn("Not accepted", page.text)
        self.assertIn(REASON, page.text)
        self.assertNotIn("No answer yet", page.text)
        self.assertNotIn(self.uid, project.member_ids(self.db, self.store, "first"))
        self.ask()
        self.post(self.lead, self.decision())
        self.assertIn("Accepted", self.get(self.reader).text)

    def test_authority_and_replay(self):
        self.ask()
        decision = self.decision()
        for browser in (self.reader, self.other):
            csrf = self.get(browser).select_one("[name=csrf]")
            if not csrf:
                csrf = self.get(browser, URL + "?project=second").select_one("[name=csrf]")
            self.post(browser, dict(decision, csrf=csrf["value"]), 403)
        self.post(self.lead, dict(decision, reason=" "), 422)
        self.post(self.lead, dict(decision, decision=""), 400)
        self.post(self.lead, dict(decision, role="author"), 400)
        self.post(self.lead, dict(decision, csrf="bad"), 403)
        self.post(self.lead, decision, 403, origin="https://invalid.example")
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.post(self.lead, decision, 403)
        self.db.execute("UPDATE accounts SET ai=1 WHERE id=?", (self.lid,))
        self.post(self.lead, decision, 403)
        self.db.execute("UPDATE accounts SET ai=0 WHERE id=?", (self.lid,))
        self.db.execute("DELETE FROM roles WHERE uid=?", (self.lid,))
        self.post(self.lead, decision, 403)
        self.assertFalse(project.member_ids(self.db, self.store, "first"))

    def test_block_and_session_rechecked(self):
        self.ask()
        data = self.decision()
        self.db.execute("INSERT INTO paper_blocks VALUES(?,'project:first')", (self.uid,))
        self.post(self.lead, data, 409)
        self.get(self.reader, code=403)
        self.db.execute("DELETE FROM paper_blocks")
        actor = auth.user_for_cookie(self.lead.session)
        self.db.execute("DELETE FROM sessions WHERE uid=?", (self.lid,))
        with patch.object(auth, "user_for_cookie", return_value=actor):
            self.post(self.lead, data, 403)
        self.assertEqual(self.db.execute("SELECT decision FROM project_requests").fetchone(), (None,))

    def test_upgrade_deletion_and_stale_answers(self):
        self.add()
        self.post(self.reader, self.fields(self.reader, "take"))
        self.post(self.reader, dict(self.fields(self.reader, "ask"), plan=PLAN, task=""))
        answer = self.decision()
        identity.upgrade(self.db)
        self.assertIn(PLAN, self.get(self.lead).text)
        self.db.execute("UPDATE accounts SET deleted=1 WHERE id=?", (self.uid,))
        self.assertIn("Take task", self.get(self.other).text)
        self.post(self.other, dict(self.fields(self.other, "ask"), plan=PLAN))
        self.post(self.lead, answer, 409)
        self.post(self.lead, self.decision())
        self.db.execute("UPDATE accounts SET deleted=1 WHERE id=?", (self.other_id,))
        self.assertIsNone(self.db.execute("SELECT 1 FROM project_members").fetchone())
        self.assertFalse(self.db.execute("PRAGMA foreign_key_check").fetchall())

    def test_labels_and_translation_queue(self):
        self.add()
        self.ask()
        for browser in (self.lead, self.reader, self.other):
            doc = self.get(browser)
            self.assertEqual((doc.html["lang"], doc.html["dir"]), ("en", "ltr"))
            self.assertFalse(doc.select("[tabindex],script"))
            for control in doc.select("select,input:not([type=hidden])"):
                self.assertTrue(control.find_parent("label").get_text(strip=True))
        queue = set(json.loads((ROOT / "editor/project-join-waits-for-farsi.json").read_text()))
        tree = ast.parse((ROOT / "editor/project_join_ui.py").read_text())
        labels = {n.args[0].value for n in ast.walk(tree) if isinstance(n, ast.Call)
                  and isinstance(n.func, ast.Name) and n.func.id == "t"}
        self.assertFalse(labels - queue)
        self.assertIn(project_pages.STR["en"]["tasks"], queue)

    def test_validation(self):
        data = self.fields(self.reader, "ask")
        for plan in ("", "Hello", "   "):
            self.post(self.reader, dict(data, plan=plan), 400)
        for plan in ("Use P-023", "Read /home/example", "Send @private", "Use file:notes"):
            self.post(self.reader, dict(data, plan=plan), 422)
        data = dict(self.fields(self.lead, "add"), what="Check dates", done="")
        self.post(self.lead, data, 422)
        self.post(self.lead, dict(data, done="Done.", what="a"*121), 400)
        self.post(self.reader, dict(data, csrf=self.fields(self.reader, "ask")["csrf"]), 403)
        self.add(what="<script> & " + "x"*100)
        page = self.get(self.reader)
        self.assertFalse(page.select("script"))
        self.assertIn("<script> &", page.text)
        self.store.privacy_ready = lambda: False
        self.post(self.lead, dict(data, done="Done."), 503)


if __name__ == "__main__":
    unittest.main()
