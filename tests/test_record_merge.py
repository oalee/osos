"""Offline account routes, private transactions and reviewed public projections."""
import json
import os
import unittest
from unittest.mock import patch

import test_record_edit as base
import record_merge as changes
import record_merge_ui as ui
import discuss
import identity
from say import record_maintenance, record_structure
from say import record_pages as pages

HOME = ui.ROUTE + "?record=rain"
REASON = "Both records describe the same gauge."
SPLIT = dict(title1="Weekly totals", lines1="1, 2", title2="Daily totals", lines2="3")


class Structure(base.signup.SignupFixture):
    account = base.Review.account
    get = base.Review.get

    def setUp(self):
        super().setUp()
        identity.upgrade(self.db)
        self.writer, self.a = self.account("alder")
        self.sender, self.b = self.account("brook")
        self.lead, self.c = self.account("cedar")
        self.steward, self.d = self.account("dusk")
        self.cfg = self.store.cfg
        self.cfg["features"]["record_merge"] = True
        self.cfg["record_stewards"] = [self.steward]
        self.cfg["record_owners"] = {}
        self.catalogue = {}
        for key in ("rain", "river", "lake", "cloud"):
            entry = base.entry("question" if key == "cloud" else "idea", key)
            entry["versions"][0]["parts"] = dict(base.PARTS, title=key.title()+" measurements")
            if key == "river":
                entry["writer"] = "Cedar"
            self.catalogue[key] = entry
            self.cfg["record_owners"][key] = dict(author=self.lead if key == "river" else self.writer,
                                                   topic="water")
        self.enterContext(patch.object(pages, "catalogue", return_value=self.catalogue))
        self.enterContext(patch.object(pages, "settings", return_value=self.cfg))
        self.enterContext(patch.object(record_maintenance, "catalogue", return_value=self.catalogue))
        self.enterContext(patch.object(record_maintenance, "addresses", return_value={}))
        # RECORD-LINK owns this table. Only these columns are used for structural changes.
        self.db.execute("""CREATE TABLE IF NOT EXISTS record_links(number INTEGER PRIMARY KEY,
            source TEXT, target TEXT, relation TEXT, revision INTEGER, state TEXT,
            origin_source TEXT, origin_target TEXT, uid TEXT, ticket TEXT, why TEXT,
            location TEXT, sent REAL, proposer TEXT)""")
        for i, (src, dst, state) in enumerate((
                ("rain","cloud","accepted"), ("cloud","rain","accepted"),
                ("rain","cloud","open"), ("cloud","rain","withdrawn")), 1):
            ticket = f"edge{i}"
            self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload)
                VALUES(?,?,'*','record-link',1,0,'screened','{}')""", (ticket, self.writer))
            self.db.execute("""INSERT INTO record_links(number,source,target,relation,revision,state,
                origin_source,origin_target,uid,ticket,why,location,sent,proposer)
                VALUES(?,?,?,'asked-about',1,?,?,?,?,?,?,?,1,'Alder')""",
                (i,src,dst,state,src,dst,self.writer,ticket,base.WHY,"First result"))

    def form(self, browser, path, selector):
        doc = self.get(browser, path)
        node = doc.select_one(selector)
        self.assertIsNotNone(node, doc.text)
        form = node.find_parent("form")
        self.assertEqual(form["action"], ui.ROUTE)
        return {x["name"]:x.get("value", "") for x in form.select("input,textarea,select")}

    def post(self, browser, data, status=303, **kw):
        code, headers, body = browser.send(ui.ROUTE, dict(data, **kw))
        self.assertEqual(code, status, body[:500])
        return headers.get("Location")

    def send(self, op="merge", key="rain", status=303, **kw):
        path = ui.ROUTE+"?record="+key + ("&split" if op == "split" else "")
        data = self.form(self.b, path, f'[value="{op}"][name=op]')
        defaults = dict(why=REASON)
        defaults.update(dict(keeper="river") if op == "merge" else SPLIT)
        return self.post(self.b, data, status, **(defaults | kw))

    def decide(self, browser, path, side, status=303, **kw):
        data = self.form(browser, path, f'[value="{side}"][name=side]')
        return self.post(browser, data, status, **(dict(op="accept", reason=REASON) | kw))

    def history(self, key):
        return [json.loads(s) for s, in self.db.execute(
            "SELECT snapshot FROM record_versions WHERE record=? ORDER BY number", (key,))]

    def endpoints(self):
        return self.db.execute("SELECT source,target,revision FROM record_links ORDER BY number").fetchall()

    def journey(self, capture):
        def show(name, who, path, text):
            doc = self.get(who, path)
            self.assertIn(text, doc.text)
            self.assertEqual((doc.html["lang"], doc.html["dir"]), ("en","ltr"))
            for field in doc.select("select, textarea, input:not([type=hidden])"):
                self.assertIsNotNone(field.find_parent("label"))
            for secret in (self.writer, self.sender, self.lead, "/home/", "/tmp/"):
                self.assertNotIn(secret, str(doc))
            capture(name, str(doc), "editor/account.css")

        show("write", self.b, HOME, "Propose a merge")
        show("parts", self.b, HOME + "&split", "Add part 3")
        path = self.send()
        self.assertIn(path, [a.get("href") for a in self.get(self.c, base.INBOX).select("a")])
        self.get(self.d, path, 404)
        show("first", self.a, path, "Address to redirect")
        self.decide(self.a, path, "rain")
        self.assertTrue(changes.linkable(self.db, "rain"))
        self.assertFalse(self.history("river"))
        show("second", self.c, path, "Accepted by Alder")
        self.decide(self.c, path, "river")
        self.assertEqual(changes.canonical(self.db, "rain"), "river")
        show("result", self.b, path, "Publication is a separate step.")
        split = self.send("split", "river")
        show("assign", self.c, split, "Keep on parent")
        self.decide(self.c, split, "river", link0="daily-totals")
        show("split", self.b, split, "Accepted by Cedar")
        self.assertFalse(changes.linkable(self.db, "river"))
        self.assertEqual(self.endpoints(), [("daily-totals","cloud",3), ("cloud","river",2),
                                             ("river","cloud",2), ("cloud","rain",1)])
        self.assertEqual(self.history("weekly-totals")[0]["parts"]["body"], "Watch the rain. Measure weekly.")
        self.assertEqual(self.history("daily-totals")[0]["parts"]["body"], "A gauge")

    def test_journey(self):
        self.journey(lambda *_: None)

    def test_consent_replay_and_revocation(self):
        path = self.send()
        stale = self.form(self.c, path, "[name=side]")
        self.decide(self.a, path, "rain", 403, op="bogus")
        self.post(self.a, self.form(self.a, path, "[name=side]"), 403,
                  side="river", reason=REASON, op="accept")
        self.decide(self.a, path, "rain", 400, reason="")
        self.decide(self.a, path, "rain")
        self.post(self.c, stale, 409, reason=REASON, op="accept")
        self.cfg["record_owners"]["rain"]["author"] = self.steward
        self.decide(self.c, path, "river", 409)
        self.assertEqual(self.history("rain"), [])
        self.assertTrue(changes.linkable(self.db, "rain"))

    def test_withdraw_decline_and_limit(self):
        path = self.send()
        self.send(key="lake", status=429)
        self.post(self.b, self.form(self.b, path, '[value=withdraw]'))
        self.assertNotIn(REASON, self.get(self.b, path).text)
        with self.assertRaises(ValueError):
            changes.release_candidate(self.db, 1)
        path = self.send(key="lake")
        self.decide(self.a, path, "lake", op="decline", reason=base.WHY)
        self.assertIn(base.WHY, self.get(self.b, path).text)
        self.assertTrue(changes.linkable(self.db, "lake"))
        self.assertFalse(self.db.execute("SELECT 1 FROM record_requests").fetchone())

    def test_drift_and_bad_split(self):
        for bad in (dict(lines2="2,3"), dict(lines1="1"), dict(lines1="4"),
                    dict(title1="Daily totals"), dict(title1="River"), dict(lines2="",title2="")):
            self.send("split", status=400, **bad)
        path = self.send("split")
        form = self.form(self.a, path, "[name=side]")
        self.decide(self.a, path, "rain", 400, link0="river")
        self.db.execute("UPDATE record_links SET revision=revision+1")
        self.post(self.a, form, 409, op="accept", reason=REASON)
        self.assertFalse(self.history("rain"))
        for n in (1, 2):
            self.db.execute("INSERT INTO record_versions VALUES('rain',?,?)",
                            (n, json.dumps(self.catalogue["rain"]["versions"][0])))
        self.decide(self.a, path, "rain", 409)

    def test_steward_only_for_unmaintained_merge(self):
        self.cfg["features"]["record_adopt"] = True
        path = self.send()
        self.db.execute("UPDATE record_care SET leads='[]' WHERE record='rain'")
        self.get(self.a, path, 404)
        self.decide(self.d, path, "rain")
        self.decide(self.c, path, "river")
        self.assertEqual(changes.canonical(self.db, "rain"), "river")
        path = self.send("split", "lake")
        self.db.execute("UPDATE record_care SET leads='[]' WHERE record='lake'")
        self.get(self.d, path, 404)

    def test_auth_privacy_and_limits(self):
        self.assertFalse(json.loads((base.ROOT/"editor/config.json").read_text())["features"]["record_merge"])
        data = self.form(self.b, HOME, '[value=merge]')
        self.cfg["features"]["record_merge"] = False
        self.get(self.b, HOME, 404)
        self.post(self.b, data, 404)
        self.cfg["features"]["record_merge"] = True
        self.post(self.b, data, 403, csrf="bad")
        self.send(why="See /home/notes.", status=422)
        self.send(keeper="cloud", status=400)
        self.send(keeper="rain", status=400)
        self.catalogue["river"]["wlf_text"] = True
        self.send(status=404)
        self.catalogue["river"]["wlf_text"] = False
        self.catalogue["rain"]["url"] = "/en/ideas/wlf/"
        self.get(self.b, HOME, 404)
        self.catalogue["rain"]["url"] = "/en/ideas/rain/"
        path = self.send()
        fields = self.form(self.a, path, "[name=side]")
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.post(self.a, fields, 403, op="accept", reason=REASON)
        self.db.execute("UPDATE accounts SET ai=1 WHERE id=?", (self.writer,))
        self.post(self.a, fields, 403, op="accept", reason=REASON)

    def test_move_followers_threads_and_history(self):
        old, new = "/en/ideas/rain/", "/en/ideas/river/"
        self.db.execute("CREATE TABLE IF NOT EXISTS following(uid TEXT,url TEXT,PRIMARY KEY(uid,url))")
        self.db.executemany("INSERT INTO following VALUES(?,?)",
                            ((self.writer, old), (self.sender, old), (self.writer, new)))
        self.db.execute("""CREATE TABLE IF NOT EXISTS record_watch(
            uid TEXT, url TEXT, version INTEGER, opened REAL, PRIMARY KEY(uid,url),
            FOREIGN KEY(uid,url) REFERENCES following(uid,url) ON DELETE CASCADE ON UPDATE CASCADE)""")
        self.db.executemany("INSERT INTO record_watch VALUES(?,?,?,1)",
                            ((self.writer,old,8), (self.sender,old,4), (self.writer,new,1)))
        discuss.upgrade(self.db)
        self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload)
            VALUES('fixture',?,'*','discussion',1,0,'accepted',?)""",
                        (self.sender, json.dumps(dict(url=old, text="Evidence"))))
        self.db.execute("INSERT INTO discussion_posts(ticket,url,shown) VALUES('fixture',?,1)", (old,))
        self.db.execute("INSERT INTO discussion_follows VALUES(?,1,1)", (self.lead,))
        self.catalogue["rain"]["versions"].append(dict(parts=dict(base.PARTS, title="Rain dates"),
            by="Elm", day="2026-12-01", accepted="Alder", reason=base.WHY))
        path = self.send()
        self.decide(self.c, path, "river")
        self.decide(self.a, path, "rain")
        self.assertEqual(self.db.execute("SELECT url FROM following").fetchall(), [(new,), (new,)])
        self.assertEqual(self.db.execute("SELECT count(*) FROM moved_follows").fetchone()[0], 2)
        self.assertEqual(self.db.execute("SELECT url,version FROM record_watch").fetchall(), [(new,1), (new,1)])
        self.assertEqual(self.db.execute("SELECT url FROM discussion_posts").fetchone()[0], new)
        self.assertEqual(self.db.execute("SELECT root FROM discussion_follows").fetchone()[0], 1)
        self.assertTrue(json.loads(self.db.execute("SELECT payload FROM intake WHERE ticket='fixture'").fetchone()[0])["merged"])
        self.catalogue.update(changes.release_candidate(self.db, 1))
        self.cfg["features"]["record_merge"] = False
        self.assertEqual(record_structure.redirects(), {old:new})
        html = pages.released(new, "idea", str)[1]
        for word in ("Also asked as", "Rain dates", "Rain measurements", "Alder", "Cedar", "Elm", "Brook", REASON):
            self.assertIn(word, html)
        self.assertNotIn(self.sender, html)
        self.assertNotIn("record-merge", record_maintenance.more(new, str))

    def test_project_leads_and_self_review(self):
        for key in ("rain", "river"):
            self.catalogue[key].update(kind="project", url=f"/en/projects/{key}/")
            self.db.execute("INSERT INTO roles VALUES(?,?,'maintainer')",
                            (self.lead if key == "rain" else self.writer, "project:"+key))
        self.db.execute("INSERT INTO roles VALUES(?,?,'author')", (self.sender, "project:rain"))
        path = self.send()
        self.assertIsNone(self.get(self.b, path).select_one("[name=side]"))
        self.decide(self.c, path, "rain")
        self.decide(self.a, path, "river")
        self.assertEqual(self.history("river")[-1]["merged"], "Rain measurements")

    def test_rollback_and_chain(self):
        path = self.send()
        self.decide(self.c, path, "river")
        self.db.execute("""CREATE TRIGGER stop_append BEFORE INSERT ON record_versions
            BEGIN SELECT RAISE(ABORT,'interrupted'); END""")
        with patch("sys.stderr"):
            self.decide(self.a, path, "rain", 500)
        self.assertTrue(changes.linkable(self.db, "rain"))
        self.assertEqual(self.endpoints()[0], ("rain","cloud",1))
        self.db.execute("DROP TRIGGER stop_append")
        self.decide(self.a, path, "rain")
        path = self.send(key="river", keeper="lake")
        self.decide(self.c, path, "river")
        self.decide(self.a, path, "lake")
        for key in ("rain", "river", "lake"):
            self.catalogue[key]["versions"] = self.history(key)
        self.assertEqual(changes.canonical(self.db, "rain"), "lake")
        self.assertEqual(record_structure.redirects()["/en/ideas/rain/"], "/en/ideas/lake/")
        self.assertEqual(pages.released("/en/ideas/lake/", "idea", str)[1].count("Also asked as"), 2)

    def test_projection_and_permanent_redirect(self):
        import sys
        import sqlite3
        from items_fixture import generate
        sys.path.insert(0, str(base.ROOT/"tools"))
        import item_service
        import items_index
        self.journey(lambda *_: None)
        for key in ("rain","river","daily-totals","weekly-totals"):
            if key not in self.catalogue:
                self.catalogue[key] = base.entry("idea", key)
            self.catalogue[key]["versions"] = self.history(key)
        rows = {k:dict(r, id=k, url=self.catalogue[k]["url"], languages=["en"])
                for k,r in zip(("rain","river"), generate(2))}
        detail = {k:dict(links=[], proposed=set()) for k in rows}
        record_structure.items(rows, detail)
        detail = {r["url"]:detail[k] for k,r in rows.items()}
        items_index.duplicates(rows.values(), detail)
        self.assertEqual(rows["rain"]["status"], "duplicate")
        self.assertEqual(rows["river"]["alias_urls"], ["/en/ideas/rain/"])
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        item_service.compile_index(db, sorted(rows.values(), key=lambda r:r["updated"], reverse=True))
        self.assertEqual(item_service.Reader(db)._get("/en/ideas/rain/"),
                         (301, "text/plain", "/en/ideas/river/"))
        child = rows["weekly-totals"]
        d = dict(detail[child["url"]], siblings=[])
        html = items_index.item_page(None, child, d, "en", "")
        self.assertIn("Part of", html)
        self.assertNotIn(self.sender, html)

    def test_split_release(self):
        self.assertIn("Merge or split", record_maintenance.more("/en/ideas/rain/", str))
        path = self.send("split")
        self.decide(self.a, path, "rain", link1="weekly-totals")
        candidate = changes.release_candidate(self.db, 1)
        self.assertEqual(candidate["weekly-totals"]["writer"], "Alder")
        self.assertNotIn(self.sender, json.dumps(candidate))
        self.catalogue.update(candidate)
        parent = pages.released("/en/ideas/rain/", "idea", str)[1]
        self.assertIn("Split into 2 ideas", parent)
        self.assertIn("Weekly totals", parent)
        self.assertIn("Part of", pages.released("/en/ideas/daily-totals/", "idea", str)[1])
        self.assertNotIn("Merge or split", record_maintenance.more("/en/ideas/rain/", str))
        self.assertEqual(self.endpoints()[1], ("cloud", "weekly-totals", 2))


if __name__ == "__main__":
    unittest.main()
