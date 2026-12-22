"""Offline account routes and proposal lifecycle hooks, with no listener or disk store."""
import json
import os
import time
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import test_open_signup as signup
import test_public_copies
from test_platform import Browser, ROOT, identity, server
import account_ui
import auth
import contributions
import record_maintain as care
from say import record_maintenance as pages

WHY = "I can check the measurements."
Api = server.Api


class Maintenance(signup.SignupFixture):
    account = test_public_copies.Copies.account

    def setUp(self):
        super().setUp()
        self.writer, self.a = self.account("alder")
        self.reader, self.b = self.account("brook")
        self.helper, self.c = self.account("cedar")
        self.steward, self.d = self.account("delta")
        self.guest = Browser(self.handler)
        self.cfg = self.store.cfg
        self.cfg["features"]["record_adopt"] = True
        self.cfg["record_stewards"] = [self.steward]
        self.cfg["record_owners"] = {}
        self.entries = {}
        for key, kind in zip(("river", "lake", "cloud", "bank"), ("idea", "problem", "question", "project")):
            self.entries[key] = dict(kind=kind, writer="Alder", url=f"/en/{kind}s/{key}/",
                                     versions=[dict(parts=dict(title="Rainfall"))])
            self.cfg["record_owners"][key] = dict(author=self.writer, topic="rain")
        self.enterContext(patch.object(pages, "catalogue", return_value=self.entries))
        self.now = time.time()
        self.enterContext(patch("time.time", side_effect=lambda: self.now))
        self.db.execute("UPDATE sessions SET expires=?", (self.now+400*care.DAY,))
        self.db.execute("INSERT INTO roles VALUES(?,'project:bank','maintainer')", (self.reader,))
        self.credit(self.helper)

    def credit(self, uid):
        self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload)
            VALUES(?,?,'record:lake','record',?,0,'credited','{}')""", ("credit"+uid, uid, self.now))

    def get(self, browser, key="river", code=200):
        status, headers, body = browser.send(pages.address(key))
        self.assertEqual(status, code, body[:300])
        self.assertEqual(headers["Cache-Control"], "no-store")
        for private in (self.writer, self.reader, self.helper, self.steward, "/home/", "/tmp/"):
            self.assertNotIn(private, body)
        return BeautifulSoup(body, "html.parser")

    def fields(self, browser, op, key="river"):
        doc = self.get(browser, key)
        node = doc.select_one(f'input[name=op][value="{op}"], select[name=op] option[value="{op}"]')
        self.assertIsNotNone(node, doc.text)
        form = node.find_parent("form")
        self.assertEqual(form["action"], pages.ROUTE)
        return dict({x["name"]: x.get("value", "") for x in form.select("input")}, op=op, reason=WHY)

    def post(self, browser, op, key="river", code=303, **kw):
        fields = self.fields(browser, op, key)
        status, headers, body = browser.send(pages.ROUTE, dict(fields, **kw))
        self.assertEqual(status, code, body[:300])
        if code == 303:
            self.assertEqual(headers["Location"], pages.address(key))

    def leads(self, key="river"):
        return care.maintainers(self.db, self.cfg, key, Api)

    def send(self, key="river", number=1, fix=None, uid=None, held=False):
        uid = uid or self.reader
        ticket = key + str(number)
        self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload)
            VALUES(?,?,?,'record',?,0,?,'{}')""", (ticket, uid, "record:"+key, self.now,
                                                 "held" if held else "screened"))
        care.track(self.db, self.cfg, key, number, ticket, "held" if held else "open", Api, fix=fix)
        return ticket

    def session(self, browser):
        cookie = browser.jar[account_ui.SESSION]
        return auth.user_for_cookie(cookie), cookie, Api

    def journey(self, capture):
        def show(label, browser, expected):
            doc = self.get(browser)
            self.assertIn(expected, doc.text)
            self.assertEqual((doc.html["lang"], doc.html["dir"]), ("en", "ltr"))
            for control in doc.select("textarea,input:not([type=hidden])"):
                self.assertIsNotNone(control.find_parent("label"))
            capture(label, str(doc), "editor/account.css")

        show("owner", self.a, "I step back")
        self.post(self.a, "step")
        show("vacant", self.c, "Adopt this record")
        self.post(self.c, "ask")
        show("notice", self.guest, WHY)
        show("answer", self.a, "Object to adoption")
        self.post(self.a, "object", reason="I want another reviewer.")
        self.assertEqual(care.queue_size(self.db), 1)
        self.now += care.WEEK
        show("decision", self.d, "Save decision")
        self.post(self.d, "grant", reason="Cedar has reviewed the results.")
        show("adopted", self.guest, "Maintained by Cedar")
        self.assertIn("Written by Alder", self.get(self.guest).text)
        self.assertEqual(care.queue_size(self.db), 0)

    def test_journey(self):
        self.journey(lambda *_: None)

    def test_switch_address_and_safe_projection(self):
        self.assertFalse(json.loads((ROOT/"editor/config.json").read_text())["features"]["record_adopt"])
        self.cfg["features"]["record_adopt"] = False
        self.get(self.a, code=404)
        self.assertEqual(self.a.send(pages.ROUTE, {})[0], 404)
        self.cfg["features"]["record_adopt"] = True
        with patch.object(pages, "addresses", return_value={"/en/ideas/river/": ("river", False)}):
            html = pages.more("/en/ideas/river/", str)
            self.assertIn("No maintainer.", html)
            self.assertIn(pages.address("river"), html)
            self.assertNotIn(self.writer, html)
            self.assertEqual(pages.more("/fa/ideas/river/", str), "")
        for key in ("wlf", "river&record=lake", "x123456", "../river", "river%2F", "i-001"):
            self.get(self.a, key, 404)
        for attr in ("blind", "wlf_text", "private"):
            with patch.dict(self.cfg["record_owners"]["river"], {attr: True}):
                self.get(self.guest, code=404)
        for path in ("/en/ideas/wlf-propaganda/", "/home/secret", "/en/ideas/i-027/"):
            with patch.dict(self.entries["river"], url=path):
                self.get(self.a, code=404)
        self.assertFalse(pages.public("Alder /tmp/notes"))
        self.assertEqual(account_ui.destination(pages.address("lake"), "", self.store), pages.address("lake"))

    def test_leads_and_self_review(self):
        self.assertEqual(self.leads(), {self.writer})
        self.assertEqual(self.leads("bank"), {self.reader})
        self.post(self.b, "name", key="bank", handle="cedar")
        self.assertEqual(care.project_leads(self.db, "project:bank"), {self.reader, self.helper})
        self.post(self.b, "step", key="bank")
        self.assertEqual(self.leads("bank"), {self.helper})
        self.assertEqual(self.leads(), {self.writer})
        self.send(uid=self.writer)
        care.authorize(self.db, self.cfg, "river", 1, *self.session(self.a))
        self.post(self.a, "name", handle="brook")
        with self.assertRaises(Api):
            care.authorize(self.db, self.cfg, "river", 1, *self.session(self.a))
        self.post(self.a, "name", handle="cedar")
        self.assertEqual(len(self.leads()), 3)
        self.assertNotIn("Add a maintainer", self.get(self.a).text)
        self.post(self.b, "step")
        self.assertEqual(self.leads(), {self.writer, self.helper})

    def test_wait_and_reopen(self):
        self.send(fix="typo")
        self.now += 30*care.DAY-1
        self.assertEqual(self.leads(), {self.writer})
        self.now += 1
        self.assertEqual(care.projection(self.db, self.cfg, "river", Api), {"maintained":False})
        self.send(number=2)
        self.now += 60*care.DAY-1
        self.leads()
        self.assertEqual(care.status(self.db, "river", 1), "open")
        self.now += 1
        self.leads()
        self.assertEqual(care.status(self.db, "river", 1), "undecided")
        self.assertEqual(care.status(self.db, "river", 2), "open")
        with self.assertRaises(Api):
            care.reopen(self.db, self.cfg, "river", 1, *self.session(self.c))
        care.reopen(self.db, self.cfg, "river", 1, *self.session(self.b))
        self.assertEqual(care.status(self.db, "river", 1), "open")
        self.assertEqual(list(care.topic_queue(self.db, self.cfg, "rain", *self.session(self.c))), [])

    def test_small_fix_authorization(self):
        self.send(fix="typo")
        self.send(number=2)
        self.send("lake", fix="dead-link")
        self.send("cloud", held=True)
        self.assertFalse(care.accepted(self.db, self.reader))
        self.assertEqual(list(care.topic_queue(self.db, self.cfg, "rain", *self.session(self.c))), [])
        self.now += 30*care.DAY
        self.assertEqual(set(care.topic_queue(self.db, self.cfg, "rain", *self.session(self.c))),
                         {("river", 1, "typo"), ("lake", 1, "dead-link")})
        self.assertEqual(list(care.topic_queue(self.db, self.cfg, "other", *self.session(self.c))), [])
        care.authorize(self.db, self.cfg, "river", 1, *self.session(self.c))
        care.authorize(self.db, self.cfg, "cloud", 1, *self.session(self.c), first_look=True)
        with (patch.dict(self.cfg["features"], record_proposals=True),
              patch.object(care.features, "NAMES", (*care.features.NAMES, "record_proposals"))):
            doc = self.get(self.c)
            self.assertIn("Give a proposal its first look", doc.text)
            self.assertIn("Review a dead link in this topic", doc.text)
            self.assertNotIn("Review a dead link in this topic", self.get(self.guest).text)
        for key, n, who in (("river", 2, self.c), ("cloud", 1, self.c), ("river", 1, self.a)):
            with self.assertRaises(Api):
                care.authorize(self.db, self.cfg, key, n, *self.session(who))
        self.credit(self.reader)
        with self.assertRaises(Api):
            care.authorize(self.db, self.cfg, "river", 1, *self.session(self.b))
        self.db.execute("UPDATE intake SET state='removed' WHERE ticket='river1'")
        with self.assertRaises(Api):
            care.authorize(self.db, self.cfg, "river", 1, *self.session(self.c))

    def test_uncontested_and_old_wait(self):
        self.send()
        self.now += 30*care.DAY
        self.post(self.c, "ask")
        self.post(self.a, "answer", reason="I welcome this.")
        self.now += care.WEEK-1
        self.assertFalse(self.leads())
        self.now += 1
        self.assertEqual(self.leads(), {self.helper})
        self.assertEqual(self.leads(), {self.helper})
        self.now += 30*care.DAY
        self.assertFalse(self.leads())

    def test_contested_denial_and_expiry(self):
        self.post(self.a, "step")
        self.post(self.c, "ask")
        self.post(self.a, "object")
        self.now += 8*care.DAY
        self.assertFalse(self.leads())
        self.post(self.d, "decline", reason="We need separate reviewers.")
        self.assertFalse(self.leads())
        self.assertIn("Not accepted", self.get(self.guest).text)
        self.post(self.c, "ask")
        self.db.execute("UPDATE accounts SET disabled=1 WHERE id=?", (self.helper,))
        self.now += care.WEEK
        self.assertFalse(self.leads())
        self.assertNotIn("Adoption request", self.get(self.guest).text)

    def test_stale_ai_and_spoofing(self):
        fields = self.fields(self.a, "step")
        self.assertEqual(self.a.send(pages.ROUTE, dict(fields, csrf="bad"))[0], 403)
        self.assertEqual(self.a.send(pages.ROUTE, fields, origin="https://else.invalid")[0], 403)
        self.assertEqual(self.a.send(pages.ROUTE, dict(fields, reason="see /home/secret"))[0], 400)
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.assertEqual(self.a.send(pages.ROUTE, fields)[0], 403)
        self.db.execute("UPDATE accounts SET ai=1 WHERE id=?", (self.reader,))
        self.post(self.a, "name", code=400, handle="brook")
        self.post(self.a, "step")
        self.assertEqual(self.a.send(pages.ROUTE, fields)[0], 409)
        ask = self.fields(self.c, "ask")
        self.assertEqual(self.a.send(pages.ROUTE, dict(fields, op="ask", revision=ask["revision"],
                                                    accepted="true", role="author"))[0], 403)
        self.db.execute("DELETE FROM sessions WHERE uid=?", (self.helper,))
        self.assertEqual(self.c.send(pages.ROUTE, ask)[0], 403)

    def test_reopen_held_first_look(self):
        ticket = self.send(held=True)
        self.now += 90 * care.DAY
        doc = self.get(self.b)
        self.assertIn("Proposal 1 · Not decided", doc.text)
        self.assertNotIn("Not decided", self.get(self.guest).text)
        self.assertEqual(self.db.execute("SELECT state FROM intake WHERE ticket=?", (ticket,)).fetchone()[0],
                         "dormant")
        with patch.object(contributions, "QUEUE", 0):
            self.post(self.b, "reopen", code=503)
        self.post(self.b, "reopen")
        self.assertEqual(care.status(self.db, "river", 1), "held")
        self.assertNotIn("Reopen proposal", self.get(self.b).text)
        with self.assertRaises(Api):
            care.authorize(self.db, self.cfg, "river", 1, *self.session(self.c))

    def test_paper_credit_and_exclusions(self):
        self.post(self.a, "step")
        threads = {"change": dict(kind="change", status="decided", uid=self.reader),
                   "one": dict(kind="suggestion", status="partial", account_credit=True,
                               uid=self.reader, change="change")}
        for label in ("Blind", "WLF", "Private"):
            self.threads[label + "/paper.md"] = threads
        self.assertNotIn("Ask to adopt", self.get(self.b).text)
        self.threads["First/paper.md"] = threads
        self.assertIn("Ask to adopt", self.get(self.b).text)
        self.assertTrue(care.accepted(self.db, self.reader))
        self.post(self.b, "ask")
        with patch.dict(self.cfg, record_stewards=[self.reader, self.writer]):
            self.post(self.a, "object")
            self.now += care.WEEK
            self.assertNotIn("Save decision", self.get(self.b).text)
            self.assertNotIn("Save decision", self.get(self.a).text)

    def test_upgrade_block_and_pressure_recovery(self):
        identity.upgrade(self.db)
        self.send(fix="dead-link")
        self.now += 30 * care.DAY
        self.db.execute("INSERT INTO paper_blocks VALUES(?, 'record:river')", (self.helper,))
        self.get(self.c, code=403)
        self.assertFalse(list(care.topic_queue(self.db, self.cfg, "rain", *self.session(self.c))))
        self.cfg["record_steward_limit"] = 0
        self.db.execute("INSERT INTO safety_cases(ref,phase) VALUES('fixture','waiting')")
        self.assertEqual(care.queue_size(self.db), 1)
        self.db.execute("UPDATE accounts SET created=?", (self.now,))
        self.assertEqual(care.intake_policy(self.db, self.cfg, self.writer, "record", Api)[0],
                         contributions.NEW_DAILY // 2)
        self.db.execute("UPDATE safety_cases SET phase='closed'")
        self.assertEqual(care.intake_policy(self.db, self.cfg, self.writer, "record", Api)[0],
                         contributions.NEW_DAILY)

    def test_intake_pressure_and_first_look(self):
        user = self.session(self.b)[0]
        def admit(kind):
            return contributions.admit(self.db, user, "record:river", kind, {}, Api, record_cfg=self.cfg)
        for _ in range(3):
            self.assertTrue(admit("new-record")[1])
        with self.assertRaises(Api):
            admit("new-record")
        self.now += 2*care.DAY
        ticket, held = admit("record")
        self.assertTrue(held)
        self.db.execute("UPDATE intake SET state='screened' WHERE ticket=?", (ticket,))
        self.assertFalse(admit("record")[1])
        self.assertTrue(admit("record-link")[1])
        self.assertFalse(care.accepted(self.db, self.reader))
        self.now += 2*care.DAY
        merge, _ = admit("merge")
        with self.assertRaises(Api):
            merge, _ = admit("merge")
        care.merge_status(self.db, merge, contested=True)
        self.cfg["record_steward_limit"] = 0
        self.assertEqual(care.queue_size(self.db), 1)
        with patch.object(contributions, "NEW_DAILY", 4), self.assertRaises(Api):
            admit("record")
        care.merge_status(self.db, merge, closed=True)
        self.assertEqual(care.queue_size(self.db), 0)
        self.db.execute("UPDATE intake SET state='credited' WHERE ticket=?", (ticket,))
        self.assertFalse(admit("record")[1])
        self.assertEqual(care.intake_policy(self.db, self.cfg, self.reader, "merge", Api),
                         (contributions.DAILY, False))


if __name__ == "__main__":
    unittest.main()
