"""Opening Step 5. Real account, editor and safety handlers over synthetic stores."""
from contextlib import nullcontext
from html import unescape
import json
from pathlib import Path
import re
import sqlite3
import unittest
from unittest.mock import patch

import test_cj20 as safety
import test_journey_fix as journey
import test_record_watch as watch
from test_follow01 import BASE, IDEA, PAPER, PERSON, PROJECT, PROBLEM
from test_platform import Browser, PASSWORD, PERSON as READER, ROOT, server
import account_data
import following
import for_you
import inbox
import record_watch

SWITCHES = ("following", "follow_inbox", "record_watch", "public_waiting_count", "public_copies")
DATA = "/account/data/"
COPIES = journey.copies.URL
READ = COPIES + "copy/brook/"
WAIT = "/api/paper-waiting?paper=first"
CHANGES = PAPER + "changes/"
PRIVATE = "Private newer edit."
REPORT_NOTE = "Please check this passage."


class Defaults(unittest.TestCase):
    def test_separate_approvals(self):
        flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
        for key in (*SWITCHES, "own_paper_from_this", "moderation"):
            self.assertIs(flags[key], key == "following", key)   # following live since 2026-12-22 (decision STEP5)


class Members(unittest.TestCase):
    def setUp(self):
        x = self.x = watch.Watch()
        self.addCleanup(x.doCleanups)
        # Keep the generated History fixture but use both real release readers.
        read, assets, exists = Path.read_text, Path.read_bytes, Path.exists
        release_read = for_you.Release.read
        x.setUp()
        self.enterContext(patch.object(for_you.Release, "read", release_read))
        self.enterContext(patch.object(Path, "read_text", lambda p, *a, **kw:
            json.dumps(x.data[p.stem]) if p.parent == Path("/fixture/api") else read(p, *a, **kw)))
        self.enterContext(patch.object(Path, "read_bytes", lambda p:
            x.feed() if p.suffix == ".atom" else assets(p)))
        self.enterContext(patch.object(Path, "exists", lambda p:
            p == x.store.review_dir / "outcomes.sqlite" or exists(p)))
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        self.enterContext(patch.object(inbox, "database", return_value=db))
        self.enterContext(patch.object(inbox, "closing", nullcontext))
        self.enterContext(patch.object(account_data, "closing", nullcontext))
        self.enterContext(patch.object(server.join_requests, "enabled", return_value=False))
        x.store.report_author = lambda user: False
        x.data["people"]["people"].append(dict(id="fern", display_name="Fern", work=[
            dict(kind="accepted", project="first", date="2026-12-01")]))
        self.reader = x.b
        self.other, self.guest = Browser(x.handler), Browser(x.handler)
        x.join(self.other, name="Willow", handle="willow")
        self.flags = x.flags
        self.flags.update(record_watch=False, following=False)

    def api(self, who, path, body=None, code=200):
        return self.x.request(who, path, body, code)

    def export(self, who):
        status, headers, body = who.send(DATA)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        return json.loads(body)

    def legacy(self, url, action="follow", code=200, **extra):
        return self.api(self.reader, "follow", dict(url=url, action=action, **extra), code)

    def events(self, who):
        result = self.api(who, "inbox")
        self.assertFalse(result["errors"])
        return result["following"]

    def test_menu_private_feed_and_unfollow(self):
        x = self.x
        x.page(status=404)
        x.toggle(PAPER, status=404)
        self.flags.update(following=True, inbox=True)
        for who in (self.reader, self.other):
            self.assertTrue(json.loads(who.send("/api/me")[2])["following"])
            menu = journey.soup(who.send("/account/")[2])
            self.assertEqual(menu.find("a", href=BASE).text, "Following")
            self.assertTrue(menu.find("a", href="/account/for-you/"))
        for path in (DATA, BASE):
            self.assertIn("/account/login/", self.guest.send(path)[1]["Location"])
        x.status(browser=self.guest, code=401)
        for url in (PAPER, PROJECT, PERSON, IDEA, PROBLEM):
            x.toggle(url)
            self.assertFalse(x.status(url, self.other)["following"])
        html = x.page()
        self.assertIn("Following (5)", html)
        self.assertIn("Change accepted · Fern", html)
        self.assertNotIn("Fern", x.page(browser=self.other))
        self.assertNotIn("private-key", html)
        self.assertEqual(self.export(self.other)["followed_pages"], [])
        self.assertEqual(len(self.export(self.reader)["followed_pages"]), 5)
        for url in (PAPER, PROJECT, PERSON, IDEA, PROBLEM):
            self.assertFalse(x.toggle(url, "unfollow")["following"])
        self.assertIn("Following (0)", x.page())
        self.assertNotIn('class="update"', x.page())

    def test_release_and_discussion_recheck_on_read(self):
        x = self.x
        self.flags.update(following=True, inbox=True, follow_inbox=True)
        for flag in ("blind", "private", "test_account", "withdrawn", "wlf_text"):
            with patch.dict(x.data["items"][0], {flag: True}):
                self.legacy(PROBLEM, code=404)
                x.toggle(PROBLEM, status=404)
        x.entries.clear()
        x.toggle(PAPER)
        self.assertFalse(self.api(self.reader, "follow?url=" + PAPER)["following"])
        for ticket, state in (("visible", "accepted"), ("waiting", "held")):
            x.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload)
                         VALUES(?,?,'First','comment',1,0,?,?)""",
                         (ticket, x.uid, state, json.dumps(dict(kind="error", text=PRIVATE))))
        self.assertEqual(x.page().count("Error reported"), 1)
        self.assertNotIn(PRIVATE, x.page())
        x.db.execute("INSERT INTO paper_blocks VALUES(?,'First')", (x.uid,))
        self.assertNotIn("Error reported", x.page())
        del x.store.cfg["follow_release_api"]
        x.page(status=503)
        x.toggle(PAPER, status=503)
        x.toggle(PAPER, "unfollow")

    def test_inbox_requires_existing_access(self):
        self.flags.update(follow_inbox=True)
        self.legacy(IDEA, code=404)
        self.flags["inbox"] = True
        self.legacy(IDEA)
        self.x.store.cfg["signup"] = "invite"
        self.assertNotIn("follow_inbox", json.loads(self.reader.send("/api/me")[2]))
        self.legacy(IDEA, code=404)
        self.api(self.reader, "inbox", code=404)

    def test_disappearing_release_stale_seen_and_unfollow(self):
        x = self.x
        self.flags.update(inbox=True, follow_inbox=True)
        self.legacy(PAPER)
        self.legacy(PROBLEM)
        self.assertFalse(self.events(self.reader))
        row = x.data["items"].pop(0)
        row["title"] = "Revised soil"
        x.data["items"].append(row)
        event, = self.events(self.reader)
        self.assertEqual(event["title"], row["title"])
        self.assertFalse(self.events(self.other))
        row["title"] += " again"
        self.legacy(PROBLEM, "seen", 409, revision=event["revision"])
        row["hidden"] = True
        self.assertFalse(self.events(self.reader))
        self.api(self.reader, "follow?url=" + PROBLEM, code=404)
        x.data["items"].remove(row)
        self.assertFalse(self.legacy(PROBLEM, "unfollow")["following"])
        self.assertEqual(self.export(self.reader)["following"], [PAPER])
        x.data["papers"]["papers"]["first"]["title"] = "Released paper"
        event, = self.events(self.reader)
        self.legacy(PAPER, "seen", revision=event["revision"])
        self.assertFalse(self.events(self.reader))
        del x.store.cfg["follow_release_api"]
        self.assertIn("following", self.api(self.reader, "inbox")["errors"])
        self.legacy(PAPER, code=503)
        self.legacy(PAPER, "unfollow")

    def test_history_two_members_and_removal(self):
        x = self.x
        self.flags.update(following=True, record_watch=True)
        x.advance()
        before = x.position()
        self.assertEqual(before[0], 4)
        self.assertEqual(x.status()["watch"]["version"], 7)
        self.assertEqual(x.page().count(">Soil<"), 1)
        self.assertEqual(x.position(), before)
        x.seen(4, 409)
        x.seen(7, 404, self.other)
        x.toggle(PROBLEM, browser=self.other)
        self.assertEqual(x.status(browser=self.other)["watch"], {"version": 7})
        self.assertEqual(x.position(), before)
        x.seen(7)
        self.assertEqual(x.position()[0], 7)
        x.data["items"][0]["withdrawn"] = True
        x.status(code=404)
        x.seen(7, 404)
        self.assertNotIn("Soil", x.page())
        x.toggle(PROBLEM, "unfollow")
        self.assertIsNone(x.position())
        self.assertIn(PROBLEM, self.export(self.other)["record_watch"])

    def test_export_and_delete_both_stores_even_after_rollback(self):
        x = self.x
        self.flags.update(following=True, record_watch=True, follow_inbox=True, inbox=True)
        x.toggle(PROBLEM)
        x.toggle(PROBLEM, browser=self.other)
        self.legacy(PAPER)
        self.api(self.other, "follow", dict(action="follow", url=IDEA))
        self.flags.update(dict.fromkeys(SWITCHES, False))
        data = self.export(self.reader)
        self.assertEqual(data["followed_pages"], [PROBLEM])
        self.assertEqual(data["record_watch"][PROBLEM]["version"], 1)
        self.assertEqual(data["following"], [PAPER])
        self.assertEqual(self.reader.post("delete", current=PASSWORD, name=READER["name"], credit="former")[0], 303)
        self.assertFalse(for_you.subscriptions(x.db, x.uid))
        self.assertFalse(record_watch.positions(x.db, x.uid))
        self.assertFalse(following.subscriptions(x.store, x.uid))
        self.assertEqual(self.reader.send(DATA)[0], 303)
        self.assertEqual(self.export(self.other)["following"], [IDEA])
        self.assertIn(PROBLEM, self.export(self.other)["record_watch"])


class Visibility(unittest.TestCase):
    def setUp(self):
        m = self.member = journey.Member()
        self.addCleanup(m.doCleanups)
        m.setUp()
        f = self.f = m.f
        f.flags.update(own_paper_from_this=False, issue_lists=True, public_waiting_count=True,
                       public_copies=False, moderation=True)
        uid, self.moderator = f.account("pine")
        f.db.execute("INSERT INTO safety_roles VALUES(?,?,1)", (uid, f.mod))
        self.guest = f.b

    def public(self, path, code=200):
        status, headers, body = self.guest.send(path, prefix="/edit")
        self.assertEqual(status, code, (path, body[:100]))
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn("noindex", headers["X-Robots-Tag"])
        for secret in (self.f.uid, self.f.mod, "copy/private", "/fixtures", PRIVATE,
                       REPORT_NOTE, "Colour correction", "Private advice"):
            self.assertNotIn(secret, body)
        return body

    def count(self, n):
        self.assertEqual(json.loads(self.public(WAIT)), {"waiting": n})

    def admit(self):
        ticket = self.member.submit("green")["id"]
        self.count(0)
        self.member.moderate(ticket)
        change = self.f.threads[journey.FID][ticket]
        change["messages"] = [dict(t="2026-12-19", who="Author", text="Private advice")]
        self.assertEqual(change["status"], "open")
        self.count(0)
        return change

    def gone(self):
        for path in (READ, READ+"compare/", READ+"compare/?view=whole", journey.PAGE):
            self.public(path, 404)
        for suffix in ("", "?view=open", "?q=Bro"):
            self.assertNotIn("Brook", self.public(COPIES + suffix))
        self.assertEqual(json.loads(self.public(COPIES+"?view=family")), dict(count=0, total=0, papers=[]))
        self.count(0)

    def test_single_private_change_never_moves_the_public_count(self):
        f = self.f
        for switch in ("issue_lists", "public_waiting_count"):
            with patch.dict(f.flags, {switch: False}):
                self.public(WAIT, 404)
        for slug in ("blind", "private", "wlf"):
            self.public(WAIT.replace("first", slug), 404)
        self.count(0)
        f.threads[journey.FID] = {"legacy": dict(kind="change", status="open")}
        self.count(0)
        with patch.dict(f.flags, public_copies=True):
            self.count(0)
        f.threads[journey.FID].clear()
        self.admit()
        self.public(COPIES, 404)
        f.flags["public_copies"] = True
        self.gone()
        self.assertIn("proposal", f.call("make/", f.writer).split("<fieldset>")[1])
        f.share()
        self.gone()
        f.approve()
        self.count(1)
        self.assertIn("Bird colours", self.public(journey.PAGE))
        self.assertIn("Open proposal", self.public(COPIES+"?view=open"))
        self.assertEqual(json.loads(self.public(CHANGES+"?count=1")), {"open": 0})
        f.share("private")
        self.gone()

    def test_do_not_infer_later_proposal_consent_from_a_public_save(self):
        f = self.f
        f.flags["public_copies"] = True
        ticket = self.member.submit("green")["id"]
        f.share()
        f.approve()
        before = self.public(COPIES)
        self.member.moderate(ticket)
        self.assertEqual(self.public(COPIES), before)
        self.assertNotIn("Brook", self.public(COPIES+"?view=open"))
        self.public(journey.PAGE, 404)
        self.count(0)

    def test_withdraw_before_pass_and_fail_closed_on_scan(self):
        f = self.f
        f.flags["public_copies"] = True
        f.call("own/", f.writer, code=404)
        f.call("look/", f.writer, code=404)
        f.share()
        stamp = f.stamp()
        f.share("private")
        f.call("look/", f.editor, dict(action="pass", stamp=stamp), 409)
        self.gone()
        f.store.privacy_ready = lambda: False
        f.share(code=422)
        f.store.privacy_ready = lambda: True
        f.share()
        f.store.privacy_warn = lambda _: True
        f.call("look/", f.editor, dict(action="pass", stamp=f.stamp()), 422)
        self.gone()

    def test_takedown_drill_anonymous_report_hold_removal_and_rollback(self):
        f = self.f
        self.admit()
        f.flags["public_copies"] = True
        self.gone()
        f.share()
        f.head = "later"
        self.assertIn("green bird", f.call("look/", f.editor))
        f.approve()
        self.assertIn(PRIVATE, f.call("make/compare/?view=whole", f.writer))
        self.count(1)
        page = self.public(READ)
        self.assertIn("green bird", page)
        self.assertIn("green", self.public(READ+"compare/?view=side"))
        self.assertIn("Bird colours", self.public(journey.PAGE))
        url = unescape(re.search('href="([^"]+)">Report this contribution', page)[1])
        fields = safety.fields(self.guest.send(url)[2])
        status, _, receipt = self.guest.send(safety.REPORT, dict(fields, code=safety.NAMES, note=REPORT_NOTE))
        self.assertEqual(status, 200)
        self.assertIn("Report sent privately", receipt)
        self.gone()
        queue = self.moderator.send(safety.QUEUE)[2]
        self.assertIn("Hidden pending review", queue)
        self.assertNotIn(PRIVATE, queue)
        self.assertEqual(self.moderator.send(safety.QUEUE, dict(safety.fields(queue),
                         op="hide", reason=safety.NAMES))[0], 303)
        f.flags["moderation"] = False
        self.gone()
        f.flags["public_copies"] = False
        self.public(READ, 404)
        f.flags["public_copies"] = True
        self.gone()
        f.share("private")
        self.assertIn(PRIVATE, f.call("make/compare/?view=whole", f.writer))


if __name__ == "__main__":
    unittest.main()
