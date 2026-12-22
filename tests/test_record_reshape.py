"""Reorganize synthetic English records via real account handlers and in-memory SQLite."""
import json
import os
import sqlite3
import sys
import unittest
from unittest.mock import patch

import test_record_merge as merge
import test_record_edit as base
import record_edit as edit
import record_merge as changes
import record_merge_ui as ui
import discuss
import record_watch
from say import record_maintenance, record_structure, record_pages as pages

WHY = "This is a way to help people learn."
HOME = ui.ROUTE + "?record=tutor"
OLD = "/en/problems/tutor/"
FACT = dict(text="Tutoring helps learners.", source="A published study", checked=False)


class ReshapeFixture(base.signup.SignupFixture):
    account = base.Review.account
    get = base.Review.get
    form = merge.Structure.form
    post = merge.Structure.post
    decide = merge.Structure.decide
    history = merge.Structure.history

    def setUp(self):
        super().setUp()
        self.writer, self.a = self.account("alder")
        self.sender, self.b = self.account("brook")
        self.lead, self.c = self.account("cedar")
        self.steward, self.d = self.account("dusk")
        self.cfg = self.store.cfg
        self.cfg["features"]["record_proposals"] = True
        self.cfg["record_stewards"] = [self.steward]
        self.cfg["record_owners"] = {}
        self.catalogue = {}
        for key, kind in (("tutor","problem"), ("access","problem"), ("language","problem"),
                          ("training","project"), ("books","idea"), ("why","question")):
            entry = base.entry(kind, key)
            entry["versions"][0]["parts"] = dict(base.PARTS, title=key.title(), body="Teach each learner.")
            self.catalogue[key] = dict(entry, level="world")
            self.cfg["record_owners"][key] = dict(author=self.lead if key == "access" else self.writer,
                                                  topic="education")
        self.catalogue["tutor"]["facts"] = [FACT]
        self.catalogue["language"]["parent"] = "tutor"
        self.db.execute("INSERT INTO roles VALUES(?,'project:training','maintainer')", (self.lead,))
        self.enterContext(patch.object(pages, "catalogue", return_value=self.catalogue))
        self.enterContext(patch.object(pages, "settings", return_value=self.cfg))
        self.enterContext(patch.object(record_maintenance, "catalogue", return_value=self.catalogue))

    def send(self, op="retype", key="tutor", status=303, **kw):
        data = self.form(self.b, ui.ROUTE + "?record=" + key, f'[value="{op}"][name=op]')
        fields = {"move": dict(parent="access"), "retype": dict(kind="idea", addresses="access"),
                  "relevel": dict(level="project", project="training")}
        return self.post(self.b, data, status, **(dict(why=WHY) | fields[op] | kw))


class Reshape(ReshapeFixture):
    def test_move_two_votes_and_redirect(self):
        self.assertIn("Move, retype or relevel", pages.released(OLD, "problem", str)[1])
        doc = self.get(self.b, edit.address("tutor") + "&new")
        self.assertIn(HOME, [a.get("href") for a in doc.select("a")])
        path = self.send("move")
        self.assertIn("Move", self.get(self.c, base.INBOX).text)
        self.get(self.d, path, 404)
        self.decide(self.a, path, "tutor")
        self.assertFalse(self.history("tutor"))
        self.assertEqual(changes.current_url(self.db, OLD), OLD)
        self.decide(self.c, path, "access")
        candidate = changes.release_candidate(self.db, 1)
        self.assertEqual(set(candidate), {"tutor"})
        self.assertEqual(candidate["tutor"]["parent"], "access")
        self.assertEqual(candidate["tutor"]["facts"], [FACT])
        self.assertIn("Move under Access", self.get(self.a, edit.address("tutor") + "&history").text)
        self.catalogue.update(candidate)
        self.assertEqual(record_structure.redirects(), {OLD:"/en/problems/access/tutor/"})
        self.assertTrue(changes.linkable(self.db, "tutor"))
        self.assert_redirect(candidate["tutor"]["url"])

    def test_retype_retains_credit_followers_discussion_and_children(self):
        entry = self.catalogue["tutor"]
        parts = entry["versions"][0]["parts"]
        entry["versions"].append(dict(parts=parts, day="2026-12-01", by="Elm", accepted="Alder"))
        self.db.execute("CREATE TABLE following(uid TEXT,url TEXT,PRIMARY KEY(uid,url))")
        self.db.execute("INSERT INTO following VALUES(?,?)", (self.sender, OLD))
        record_watch.remember(self.db, self.sender, OLD, 1)
        discuss.upgrade(self.db)
        self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload)
            VALUES('fixture',?,'*','discussion',1,0,'accepted',?)""",
                        (self.sender, json.dumps(dict(url=OLD, text="Evidence"))))
        self.db.execute("INSERT INTO discussion_posts(ticket,url,shown) VALUES('fixture',?,1)", (OLD,))
        self.db.execute("INSERT INTO discussion_follows VALUES(?,1,1)", (self.lead,))
        path = self.send()
        self.get(self.c, path, 404)
        self.assertIn("Linked child", self.get(self.a, path).text)
        self.decide(self.a, path, "tutor", reason=base.REASON)
        new = "/en/ideas/tutor/"
        self.assertEqual(changes.current_url(self.db, OLD), new)
        self.assertEqual(self.db.execute("SELECT url FROM following").fetchall(), [(new,)])
        self.assertEqual(self.db.execute("SELECT url,version FROM record_watch").fetchall(), [(new,1)])
        self.assertEqual(self.db.execute("SELECT url FROM discussion_posts").fetchone()[0], new)
        self.assertEqual(self.db.execute("SELECT root FROM discussion_follows").fetchone()[0], 1)
        payload = self.db.execute("SELECT payload FROM intake WHERE ticket='fixture'").fetchone()[0]
        self.assertEqual(json.loads(payload), dict(url=new, text="Evidence"))
        result = changes.release_candidate(self.db, 1)
        self.assertNotIn(self.sender, json.dumps(result))
        idea, child = result["tutor"], result["language"]
        self.assertEqual((idea["kind"], idea["url"], idea["evidence"]), ("idea", new, [FACT]))
        self.assertFalse(idea["facts"])
        self.assertEqual(idea["addresses"], ["access", "language"])
        self.assertEqual(child["kind"], "problem")
        self.assertIsNone(child["parent"])
        self.assertEqual(child["related"], ["tutor"])
        self.assertEqual(idea["versions"][:-1], entry["versions"])
        self.catalogue.update(result)
        self.cfg["features"]["record_proposals"] = False
        self.assertEqual(record_structure.redirects("problem"), {OLD:new})
        text, html = pages.released(new, "idea", str)
        self.assertEqual(text, parts)
        for word in ("Alder", "Elm", "Brook", WHY, base.REASON, "Retype", FACT["text"],
                     FACT["source"], "Not checked", "Language", "Access"):
            self.assertIn(word, html)
        self.assertIn(new, pages.released(child["url"], "problem", str)[1])
        self.assertNotIn(self.writer, html)
        self.assertNotIn("/home/", html)
        self.assert_redirect(new)

    def assert_redirect(self, new):
        from items_fixture import generate
        sys.path.insert(0, str(base.ROOT/"tools"))
        self.addCleanup(sys.path.pop, 0)
        import item_service
        import items_index
        rows = {"tutor":dict(next(iter(generate(1))), id="tutor", url=OLD, kind="problem", languages=["en"])}
        detail = {"tutor":dict(links=[], proposed=set())}
        record_structure.items(rows, detail)
        items_index.duplicates(rows.values(), {r["url"]:detail[k] for k,r in rows.items()})
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        item_service.compile_index(db, sorted(rows.values(), key=lambda r:r["updated"], reverse=True))
        self.assertEqual(item_service.Reader(db)._get(OLD), (301, "text/plain", new))

    def test_relevel_project_lead_and_return_to_world(self):
        path = self.send("relevel")
        self.assertIn("Relevel", self.get(self.c, base.INBOX).text)
        self.post(self.a, self.form(self.a, path, "[name=side]"), 403,
                  side="training", reason=WHY, op="accept")
        self.decide(self.c, path, "training")
        self.assertFalse(self.history("tutor"))
        self.decide(self.a, path, "tutor")
        candidate = changes.release_candidate(self.db, 1)["tutor"]
        self.assertEqual((candidate["level"], candidate["project"]), ("project","training"))
        path = self.send("relevel", level="world", project="access")
        self.decide(self.a, path, "tutor")
        self.decide(self.c, path, "training")
        result = changes.release_candidate(self.db, 2)
        self.catalogue.update(result)
        latest = result["tutor"]
        self.assertIsNone(latest["project"])
        self.assertEqual(latest["level"], "world")
        for old in (OLD, candidate["url"]):
            self.assertEqual(changes.current_url(self.db, old), latest["url"])
            self.assertEqual(record_structure.redirects()[old], latest["url"])

    def test_revocation_and_replay(self):
        path = self.send("relevel")
        form = self.form(self.a, path, "[name=side]")
        self.decide(self.c, path, "training")
        self.post(self.a, form, 409, reason=WHY, op="accept")
        self.db.execute("DELETE FROM roles WHERE project='project:training'")
        self.decide(self.a, path, "tutor", 409)
        self.assertFalse(self.history("tutor"))

    def test_move_then_retype_before_publication(self):
        path = self.send("move", key="language")
        self.decide(self.a, path, "language")
        self.decide(self.c, path, "access")
        # A stale catalogue still lists Language as a child of Tutor.
        path = self.send()
        self.decide(self.a, path, "tutor")
        result = changes.release_candidate(self.db, 2)
        self.assertEqual(list(result), ["tutor"])
        self.assertEqual(result["tutor"]["addresses"], ["access"])
        self.assertEqual(self.history("language")[-1]["placement"]["parent"], "access")

    def test_merge_then_retype_retains_both_old_addresses(self):
        self.cfg["features"]["record_merge"] = True
        self.catalogue["alias"] = base.entry("problem", "alias")
        self.cfg["record_owners"]["alias"] = dict(author=self.lead, topic="education")
        path = merge.Structure.send(self, "merge", key="alias", keeper="tutor")
        self.decide(self.c, path, "alias")
        self.decide(self.a, path, "tutor")
        self.catalogue.update(changes.release_candidate(self.db, 1))
        path = self.send()
        self.decide(self.a, path, "tutor")
        self.catalogue.update(changes.release_candidate(self.db, 2))
        url = self.catalogue["tutor"]["url"]
        self.assertEqual(record_structure.redirects(), {OLD:url, "/en/problems/alias/":url})
        self.assertIn("Also asked as", pages.released(url, "idea", str)[1])
        self.assertEqual(changes.current_url(self.db, "/en/problems/alias/"), url)

    def test_child_failure_rolls_back_every_record_and_redirect(self):
        path = self.send()
        self.db.execute("""CREATE TRIGGER stop_child BEFORE INSERT ON record_versions
            WHEN NEW.record='language' BEGIN SELECT RAISE(ABORT,'interrupted'); END""")
        with patch("sys.stderr"):
            self.decide(self.a, path, "tutor", 500)
        self.assertFalse(self.history("tutor"))
        self.assertFalse(self.history("language"))
        self.assertEqual(changes.current_url(self.db, OLD), OLD)
        self.assertFalse(self.db.execute("SELECT 1 FROM proposal_credit").fetchone())
        self.db.execute("DROP TRIGGER stop_child")
        self.decide(self.a, path, "tutor")
        self.assertEqual(len(self.history("tutor")), 2)
        self.assertEqual(len(self.history("language")), 2)
        self.assertTrue(self.db.execute("SELECT 1 FROM proposal_credit WHERE uid=?", (self.sender,)).fetchone())

    def test_private_project_and_unreviewed_evidence(self):
        self.store.projects["Blind"] = "training"
        self.send("relevel", status=404)
        self.catalogue["tutor"]["facts"] = [dict(FACT, source="/home/notes")]
        self.send(status=409)
        self.catalogue["tutor"]["facts"] = [FACT]
        path = self.send()
        self.decide(self.a, path, "tutor")
        self.db.execute("""UPDATE record_versions SET snapshot=json_set(snapshot,'$.placement.uid','secret')
                           WHERE record='tutor' AND number=2""")
        with self.assertRaises(ValueError):
            changes.release_candidate(self.db, 1)

    def test_other_kinds_and_fixed_roots(self):
        path = self.send(key="books", kind="question", addresses="")
        self.decide(self.a, path, "books")
        self.assertEqual(changes.release_candidate(self.db, 1)["books"]["kind"], "question")
        form = self.form(self.b, HOME, "[value=retype]")
        self.catalogue["tutor"]["level"] = "open-science"
        self.post(self.b, form, 400, op="retype", kind="idea", addresses="access", why=WHY)
        self.assertIsNone(self.get(self.b, HOME).select_one("[value=retype]"))

    def test_unmaintained_and_declined(self):
        self.cfg["features"]["record_adopt"] = True
        path = self.send()
        self.get(self.d, path, 404)
        self.db.execute("UPDATE record_care SET leads='[]' WHERE record='tutor'")
        self.get(self.a, path, 404)
        self.decide(self.d, path, "tutor", op="decline")
        self.assertFalse(self.history("tutor"))
        path = self.send()
        self.decide(self.d, path, "tutor")
        self.assertEqual(self.history("tutor")[-1]["accepted"], "Dusk")

    def test_invalid_and_stale(self):
        self.send("move", status=400, parent="language")
        self.send("move", status=400, parent="books")
        self.send("move", status=400, parent="tutor")
        self.send("relevel", status=400, project="access")
        self.send("relevel", status=400, level="open-science")
        self.send(status=400, kind="problem")
        self.send(status=400, addresses="books")
        self.send(status=400, why="")
        self.send(status=422, why="Read /home/notes.")
        self.catalogue["access"]["wlf_text"] = True
        self.send(status=404)
        self.catalogue["access"]["wlf_text"] = False
        path = self.send()
        self.catalogue["language"].pop("parent")
        self.decide(self.a, path, "tutor", 409)
        self.assertFalse(self.history("tutor"))

    def test_switches_and_human_decisions(self):
        cfg = json.loads((base.ROOT/"editor/config.json").read_text())
        self.assertFalse(cfg["features"]["record_proposals"])
        self.get(self.a, HOME + "&split", 404)
        path = self.send()
        data = self.form(self.a, path, "[name=side]")
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.post(self.a, data, 403, op="accept", reason=WHY)
        self.cfg["features"].update(record_merge=True, record_proposals=False)
        self.assertIsNone(self.get(self.a, HOME).select_one("[value=retype]"))
        self.get(self.a, path, 404)
        self.post(self.a, data, 404, op="accept", reason=WHY)
        self.post(self.a, data, 404, op="move", parent="access", why=WHY)
        self.assertFalse(self.history("tutor"))


if __name__ == "__main__":
    unittest.main()
