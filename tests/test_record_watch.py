"""Private follows, the released History boundary and SCALE-LIVE, entirely in memory."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sqlite3
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import test_follow01 as follow
from test_record_edit import entry, PARTS
from test_scale_live import Memory, build, live
from test_platform import Browser, ROOT
import auth
import for_you
import record_watch as watch
from say import record_watch as projection, record_pages as pages

URL = follow.PROBLEM
QUESTION = "/en/questions/shade/"
NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
DAY = 86400


class Watch(follow.SignupFixture):
    toggle = follow.Following.toggle
    page = follow.Following.page
    feed = follow.Following.feed

    def setUp(self):
        super().setUp()
        self.user = self.join()
        self.uid = self.user["id"]
        self.store.cfg.update(follow_release_api="/fixture/api", record_owners={"soil":dict(author=self.uid)})
        self.flags = self.store.cfg["features"]
        self.flags.update(following=True, record_watch=True)
        self.entries = [(3, "Version 2"), (8, "Change accepted"), (9, "Error report made public")]
        self.records = {key: entry(kind, key) for key, kind in
                        (("soil", "problem"), ("garden", "idea"), ("shade", "question"), ("first", "project"))}
        self.record = self.records["soil"]
        self.record.update(created=(NOW-timedelta(days=10)).isoformat(), first_look=True)
        self.versions = self.record["versions"]
        self.data = dict(projects=dict(projects=[dict(slug="first", title="First project")]),
                         papers=dict(papers=dict(first=dict(url=follow.PAPER, title="Paper title"))),
                         people=dict(people=[]), qa=dict(questions=[]),
                         items=[follow.item(r["kind"], k.capitalize(), r["url"], "2026-12-01")
                                for k,r in self.records.items() if k != "first"])
        self.enterContext(patch.object(pages, "settings", return_value=self.store.cfg))
        self.enterContext(patch.object(pages, "catalogue", return_value=self.records))
        self.enterContext(patch.object(pages, "ROOT", Memory("/source")))
        self.enterContext(patch.object(Memory, "files", {}))
        self.enterContext(patch.object(for_you.Release, "read", lambda _, name: self.data[name]))
        self.enterContext(patch.object(Path, "resolve", lambda path, **kw: path))
        self.enterContext(patch.object(Path, "read_bytes", self.feed))
        self.dist = Memory("/fixture")
        self.clock = self.enterContext(patch.object(watch, "time", return_value=NOW.timestamp()))
        self.edges = []
        self.release()

    def release(self):
        for r in self.records.values():
            path = self.dist / r["url"].strip("/") / "index.html"
            path.write_text(pages.released(r["url"], r["kind"], str)[1])
        (pages.ROOT/"site/record-links.json").write_text(json.dumps(self.edges))
        counts, addresses = projection.links(self.dist)
        self.data["record-watch"] = projection.histories(self.dist, addresses)
        return counts

    def position(self):
        return watch.positions(self.db, self.uid).get(URL)

    def status(self, url=URL, browser=None, code=200):
        return self.request(browser or self.b, "following?url="+url, status=code)

    def seen(self, n, code=200, browser=None, url=URL):
        return self.request(browser or self.b, "following", dict(url=url, action="seen", version=n), code)

    def advance(self):
        for i in range(3):
            self.versions.append(dict(parts=dict(PARTS, summary=str(i)), by="Linden", accepted="Mira",
                                      day="2026-12-02", reason="Do not copy this."))
        self.release()
        self.toggle(URL)
        self.clock.return_value += DAY*16
        for i in range(3):
            self.versions.append(dict(parts=dict(PARTS, summary="After "+str(i)), by="Linden", accepted="Mira",
                                      day="2026-12-19"))
        self.versions[-1]["merged"] = "Slow null reviews"
        self.edges = [dict(source="garden", target="soil", relation="addresses", why="Fresh evidence.",
                           location="Third paragraph", accepted=self.clock.return_value-1)]
        self.release()

    def test_english_words_and_marker(self):
        with (ROOT/"shell/record-watch.js").open() as f:
            control = f.read()
        with (ROOT/"editor/record-watch-waits-for-farsi.json").open() as f:
            words = json.load(f)
        self.assertTrue(set(re.findall(r"accountWord\('([^']+)'", control)) <= set(words))
        for r in self.records.values():
            html = pages.released(r["url"], r["kind"], str)[1]
            self.assertEqual(html.count("data-record-version"), 1)
            self.assertNotIn(self.uid, html)
            self.assertIn('lang="en" dir="ltr"', html)
        self.assertTrue(json.loads(self.b.send("/api/me")[2])["record_watch"])

    def test_link_only_and_withdrawal(self):
        self.toggle(URL)
        self.clock.return_value += DAY
        self.edges = [dict(source="garden", target="soil", relation="addresses", why="Fresh evidence.",
                           location="Third paragraph", accepted=self.clock.return_value-1)]
        self.release()
        self.assertEqual(self.status()["watch"]["addresses"], 1)
        self.edges.clear()
        self.release()
        self.assertEqual(self.status()["watch"], {"version":1})
        self.assertNotIn("New idea addressing", self.page())

    def test_strip_and_mark(self):
        self.advance()
        self.toggle(URL)
        before = self.position()
        result = self.status()["watch"]
        self.assertEqual(result, dict(previous=4, version=7, days=16, merged=["Slow null reviews"],
                                     waiting=0, addresses=1, parts=dict(summary=dict(by="Linden", accepted="Mira"))))
        self.assertEqual(self.status()["watch"], result)
        self.assertEqual(self.position(), before)
        for version in (4, 8, True, "7", -1):
            self.seen(version, 409)
        self.seen(7)
        self.assertEqual(self.status()["watch"], {"version":7})
        self.assertEqual(self.position()[0], 7)
        self.versions.pop()
        self.release()
        self.seen(6, 409)
        self.assertEqual(self.position()[0], 7)

    def test_switch_and_upgrade(self):
        with (ROOT/"editor/config.json").open() as f:
            flags = json.load(f)["features"]
        self.assertFalse(flags["record_watch"] or flags["record_new_slots"])
        self.flags["record_watch"] = False
        self.toggle(URL)
        self.assertEqual(self.status(), {"following": True})
        self.assertIsNone(self.position())
        self.seen(1, 404)
        self.assertNotIn("data-record-version", pages.released(URL, "problem", str)[1])
        self.assertIsNone(projection.ranking(self.store.cfg, self.dist))
        self.flags["record_watch"] = True
        self.assertEqual(self.status()["watch"], dict(version=1))
        self.assertIsNone(self.position())
        self.seen(1)
        self.flags["following"] = False
        self.seen(1, 404)
        self.status(code=404)

    def test_isolation_and_removal(self):
        other = Browser(self.handler)
        who = self.join(other, name="Other reader", handle="other-reader")
        self.advance()
        self.assertEqual(self.status(browser=other), dict(following=False))
        self.seen(7, 404, other)
        self.toggle(URL, browser=other)
        self.seen(7, browser=other)
        self.assertEqual(self.position()[0], 4)
        self.toggle(URL, "unfollow")
        self.assertIsNone(self.position())
        self.seen(7, 404)
        self.assertIn(URL, watch.positions(self.db, who["id"]))
        self.db.execute("UPDATE accounts SET deleted=1 WHERE id=?", (who["id"],))
        self.assertFalse(watch.positions(self.db, who["id"]))

    def test_visibility_and_authority(self):
        self.advance()
        for row in self.data["items"]:
            row["private"] = True
        self.status(code=404)
        self.seen(7, 404)
        self.assertNotIn("Soil", self.page())
        self.data["items"][0]["private"] = False
        self.assertEqual(self.b.send(follow.API, dict(url=URL, action="seen", version=7),
                                    origin="https://else.invalid", prefix="/edit", editor=True)[0], 403)
        self.assertEqual(self.position()[0], 4)
        self.data["items"].append(follow.item("idea", "Blocked", "/en/ideas/wlf/", "2026-11-01"))
        self.flags.update(record_proposals=True, record_new_slots=True)
        self.toggle("/en/ideas/wlf/", status=404)
        self.seen(1, 404, url="/en/ideas/wlf/")
        self.assertFalse(for_you.enabled(self.store, auth.PersonSession(dict(self.user, ai=True))))
        self.b.jar.clear()
        self.seen(7, 401)

    def test_group_before_paging(self):
        self.advance()
        for url in (QUESTION, follow.PAPER, follow.PROJECT, follow.IDEA):
            self.toggle(url)
        self.assertIn("Shade", self.page("?view=question"))
        with patch.object(for_you, "PAGE", 2):
            first = self.page()
            second = self.page("?page=2")
        self.assertEqual(first.count("Soil"), 1)
        self.assertIn("New version · 7", first)
        self.assertIn("New idea addressing this problem", first)
        self.assertIn("Error reported", first)
        self.assertIn("Change accepted", first)
        self.assertEqual((first+second).count("Paper title"), 1)
        self.assertIn("Page 2 of 2", second)
        self.assertNotIn("private-key", first+second)
        self.assertEqual(self.position()[0], 4)

    def test_proposals_private_and_grouped(self):
        self.advance()
        self.flags["record_proposals"] = True
        for n in (1, 2):
            other = Browser(self.handler)
            uid = self.join(other, name="Reader "+chr(96+n), handle="reader-"+chr(96+n))["id"]
            self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload)
                             VALUES(?,?,'record:soil','record',0,0,'screened','{}')""", (str(n), uid))
            self.db.execute("INSERT INTO record_proposals VALUES('soil',?,?,?,'open',1,'{}')", (n, uid, str(n)))
        self.toggle(URL, browser=other)
        self.assertEqual(self.status()["watch"]["waiting"], 2)
        self.assertNotIn("waiting", self.status(browser=other)["watch"])
        body = self.b.send("/account/for-you/")[2]
        self.assertEqual(body.count("Rainfall"), 1)
        self.assertIn("Proposal 2", body)
        self.assertNotIn(">Soil<", body)
        self.assertEqual(len(BeautifulSoup(body, "html.parser").select("li:has(a[href*='proposal='])")), 1)
        self.assertIn("New version · 7", body)
        self.db.execute("UPDATE intake SET state='removed'")
        self.assertEqual(self.status()["watch"]["waiting"], 0)

    def test_release_projection(self):
        self.advance()
        edge = self.edges[0]
        for extra in (dict(why=" "), dict(location=""), dict(state="withdrawn"), dict(private=True),
                      dict(source="wlf"), dict(accepted=False), dict(relation="built-on")):
            self.edges = [dict(edge, **extra)]
            self.assertFalse(self.release())
        self.edges = [edge, edge]
        self.assertEqual(self.release()[URL], 1)
        self.assertEqual(self.release()[follow.IDEA], 1)
        for private in (self.uid, "Do not copy", "Third paragraph", "/fixture", "Fresh evidence", "summary="):
            self.assertNotIn(private, json.dumps(self.data["record-watch"]))
        self.versions[-1]["merged"] = "/home/private"
        with self.assertRaises(ValueError):
            self.release()

    def test_scale_fields(self):
        self.advance()
        row = dict(kind="problem", url=URL, title="Soil", state="open", languages=["en"], needs=[], topics=[])
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        build.compile_index(db, [row], projection.ranking(self.store.cfg, self.dist))
        rank = live.query(db, dict(kind="problem"))["rows"][0]["ranking"]
        self.assertEqual(rank, dict(last_accepted="2026-12-19", open_need=True, evidenced_links=1,
                                    answering_maintainer=True, reserved_new=False, reserved_share=0, rotation=None))

    def test_reservation_boundaries(self):
        def rank(days, first=True, offset=0):
            e = dict(self.record, first_look=first, created=(NOW-timedelta(days=days)).isoformat())
            return projection.signals(dict(url=URL, state="closed"), e, NOW+timedelta(days=offset), True)
        for age in (-1, 14, 15):
            self.assertFalse(rank(age)["reserved_new"])
        self.assertFalse(rank(1, False)["reserved_new"])
        self.assertTrue(rank(13.99)["reserved_new"])
        self.assertEqual(rank(1)["reserved_share"], 0.2)
        self.assertFalse(rank(1)["open_need"])
        self.assertNotEqual(rank(1)["rotation"], rank(1, offset=1)["rotation"])
        self.assertEqual(rank(1), rank(1))


if __name__ == "__main__":
    unittest.main()
