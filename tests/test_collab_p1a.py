"""Private editor fixtures. Run python3 -B tests/test_collab_p1a.py offline."""
import json
import os
import unittest
from unittest.mock import patch

import test_collab_p0b as fixture
from test_collab_p0b import ROOT, OWNER, REVIEWER, FID, TEXT, PANEL, WORK, server

LIST = WORK + "&list=1"
ASSIGN = "/api/assignment"
LINK = "/api/proposal-link"
RESTORE = "/api/paragraph-restore"
OTHER = dict(REVIEWER, id="other-member", name="Copper Moon")
AI = dict(OWNER, flags=dict(ai=True))
SWITCHES = {ASSIGN: "assignments", LINK: "proposal_links", RESTORE: "paragraph_restore"}


class Tasks(unittest.TestCase):
    git, call, reload = fixture.Paper.git, fixture.Paper.call, fixture.Paper.reload

    def setUp(self):
        self.enterContext(patch.object(server.accounts, "DB", None))
        self.enterContext(patch.object(server.auth, "USERS", fixture.fixture / "members.json"))
        self.enterContext(patch.object(server.privacy_scan, "LISTS", [fixture.fixture / "words"]))
        fixture.Paper.setUp(self)
        self.flags.update(dict.fromkeys(SWITCHES.values(), True))
        self.users = [OWNER, REVIEWER, OTHER, dict(AI, id="robot"), dict(OTHER, id="visitor", roots=["Elsewhere"])]
        self.write_users()
        self.reload()

    def write_users(self):
        server.auth.USERS.write_text(json.dumps(dict(users={u["id"]: u for u in self.users}, sessions={})))

    def item(self, kind="error", inline=False):
        if inline:
            self.call("/api/thread", OWNER, dict(id=FID, action="new", type=kind, tid="c12345",
                                                 quote="Alpha", text="Check alpha"))
        else:
            p = self.call(PANEL)["paragraphs"][0]
            self.call("/api/comments", OWNER, dict(id=FID, action="create", paragraph=p["id"],
                                                    text="Check alpha", kind=kind))
        return self.row(kind)["item"]

    def row(self, kind="error", user=REVIEWER):
        return next(t for t in self.call(LIST, user)["threads"] if t["kind"] == kind)

    def test_guards(self):
        cfg = json.loads((ROOT / "editor/config.json").read_text())
        self.assertFalse(any(v for k, v in cfg["features"].items() if k not in {"open_copies", "proposal_pages", "proposal_rounds"}))
        for route, key in SWITCHES.items():
            self.assertFalse(cfg["features"][key])
            data = dict(id=FID, action="link", ai=False)
            self.flags[key] = False
            self.call(route, OWNER, data, 404)
            self.flags[key] = True
            self.call(route, AI, data, 403)
            self.call(route, dict(OWNER, roles=dict(Paper="reader")), data, 404)
            self.call(route, dict(REVIEWER, revoked=True), data, 404)
            self.call(route, OWNER, dict(data, id="WLF paper/sample.md"), 403)
            self.store.projects["Paper"] = "wlf-propaganda"
            self.call(route, OWNER, data, 403)
            self.store.projects.clear()
        self.call(RESTORE + "?id=WLF%20paper/sample.md", OWNER, code=403)
        self.call(RESTORE + "?id=Paper/sample.md", AI, code=403)

    def test_rollout(self):
        item = self.item()
        self.flags.update(proposal_links=False, assignments=False, paragraph_restore=False)
        self.call(RESTORE + "?id=Paper/sample.md", OWNER, code=404)
        self.send(item, 404)
        self.assertNotIn("combined", self.call(LIST))
        self.flags["proposal_links"] = True
        cid = self.send(item)
        self.assertNotIn("assignee", self.row())
        self.flags["proposal_links"] = False
        self.assertNotIn("fixes", next(t for t in self.store.thread_list(FID) if t["id"] == cid))
        self.flags.update(proposal_links=True, assignments=True, paragraph_restore=True, issue_lists=False)
        for route in SWITCHES:
            self.call(route, OWNER, dict(id=FID), 404)

    def test_assignment(self):
        item = self.item()
        data = dict(id=FID, item=item, person="me")
        self.call(ASSIGN, REVIEWER, data)
        self.reload()
        row = self.row()
        self.assertTrue(row["assigned_to_me"])
        self.assertFalse(row["mine"])
        self.assertEqual(row["assignee"], REVIEWER["name"])
        self.assertIsNone(self.call(LIST)["people"])
        self.call(ASSIGN, OTHER, data, 403)
        self.call(ASSIGN, OTHER, dict(data, person=None), 403)
        people = self.call(LIST, OWNER)["people"]
        self.assertEqual({p["name"] for p in people}, {u["name"] for u in self.users[:3]})
        handle = next(p["handle"] for p in people if p["name"] == OTHER["name"])
        self.call(ASSIGN, REVIEWER, dict(data, person=handle), 403)
        self.call(ASSIGN, OWNER, dict(data, person="unknown"), 404)
        self.call(ASSIGN, OWNER, dict(data, person=handle))
        self.assertEqual(self.row()["assignee"], OTHER["name"])
        self.assertNotIn(OTHER["id"], json.dumps(self.call(LIST, OWNER)))
        self.call(ASSIGN, OTHER, dict(data, person=None))
        self.assertIsNone(self.row()["assignee"])
        self.call(ASSIGN, OWNER, dict(data, person=handle))
        server.auth.revoke(OTHER["id"])
        self.assertNotIn(OTHER["name"], json.dumps(self.call(LIST, OWNER)))
        self.write_users()
        self.assertIsNone(self.row()["assignee"])
        self.call(ASSIGN, REVIEWER, dict(data, item=self.item("idea", True)))
        self.assertTrue(self.row("idea")["assigned_to_me"])

    def test_platform_role_revocation(self):
        item = self.item("question")
        db = self.root.parent / "accounts.db"
        self.users = [dict(u, revoked=False, spent=True, token_hash="fixture-" + u["id"]) for u in self.users[:3]]
        self.write_users()
        server.accounts.migrate(server.auth.USERS, db, platform_accounts=True)
        with patch.object(server.accounts, "DB", str(db)):
            with server.accounts.connect(write=True) as conn:
                conn.execute("UPDATE accounts SET handle=id,display_name='New pen' WHERE id='reviewer'")
            self.call(ASSIGN, REVIEWER, dict(id=FID, item=item, person="me"))
            self.assertEqual(self.row("question", OWNER)["assignee"], "New pen")
            with server.accounts.connect(write=True) as conn:
                conn.execute("DELETE FROM roles WHERE uid='reviewer'")
            self.assertIsNone(self.row("question", OWNER)["assignee"])

    def send(self, fixes=None, code=200):
        c = self.store.copy_info(REVIEWER)["copy"]
        if not c:
            copy = self.store.copy_start(REVIEWER)
            c = copy["copy"]
            self.store.save(copy["start"], TEXT.replace("beta", "gamma").replace("other", "next"),
                            self.store.read(copy["start"])["version"], None, REVIEWER)
        status = self.store.copy_status(REVIEWER, c)
        data = dict(action="send", copy=c, fingerprint=status["fingerprint"], summary="Clear wording", wording_only=True)
        if fixes:
            data["fixes"] = fixes
        return self.call("/api/copy", REVIEWER, data, code).get("id")

    def decide(self, tids, status="accepted", user=OWNER, code=200):
        return self.call("/api/changedecide", user, dict(id=FID, status=status, tids=tids, reason="Checked"), code)

    def test_cross_paper_even_with_identical_thread_ids(self):
        other = self.path.parent.parent / "second"
        other.mkdir()
        (other / "sample.md").write_text(TEXT)
        self.cfg["roots"].append(dict(label="Second", path=str(other)))
        self.cfg["proposals"]["allow"].append("Second")
        self.cfg["proposals"]["papers"]["Second"] = dict(slug="second", doc="sample.md")
        self.reload()
        owner = dict(OWNER, roots=["*"])
        self.item(inline=True)
        self.call("/api/thread", owner, dict(id="Second/sample.md", action="new", type="error",
                                             tid="c12345", quote="Alpha", text="Second paper"))
        foreign = self.call(LIST.replace("study", "second"), owner)["threads"][0]["item"]
        self.call(ASSIGN, owner, dict(id=FID, item=foreign, person="me"), 404)
        self.send(foreign, 404)
        self.assertNotIn("change", [t["kind"] for t in self.store.thread_list(FID)])
        cid = self.send()
        self.call(LINK, owner, dict(id=FID, item=foreign, proposal=cid, action="link"), 404)
        self.assertNotIn("fixes", self.store.threads.load(FID)[cid])

    def test_partial(self):
        key = self.item()
        self.send("other-paper", 404)
        cid = self.send(key)
        self.reload()
        a, b = self.store.threads.load(FID)[cid]["suggestions"]
        self.assertEqual(self.row()["changes"][0]["id"], cid)
        change = next(t for t in self.store.thread_list(FID) if t["id"] == cid)
        self.assertEqual(change["fixes"], key)
        close = dict(id=FID, proposal=cid, action="close", item=key)
        self.decide([a], user=AI, code=403)
        self.decide([a])
        self.call(LINK, OWNER, close, 409)
        self.decide([b], "rejected")
        self.call(LINK, OWNER, close, 409)
        self.assertEqual(self.row()["state"], "open")
        self.assertFalse(self.row(user=OWNER)["changes"][0]["can_close"])

    def test_declined(self):
        key = self.item("claim")
        cid = self.send(key)
        self.decide(self.store.threads.load(FID)[cid]["suggestions"], "rejected")
        self.call(LINK, OWNER, dict(id=FID, item=key, proposal=cid, action="close"), 409)
        self.assertEqual(self.row("claim")["state"], "open")

    def test_confirm(self):
        key = self.item("question", True)
        cid = self.send()
        link = dict(id=FID, item=key, proposal=cid, action="link")
        self.call(LINK, OTHER, link, 403)
        self.call(LINK, REVIEWER, link)
        self.call(LINK, REVIEWER, link, 409)
        self.decide(self.store.threads.load(FID)[cid]["suggestions"])
        row = self.row("question", OWNER)
        self.assertEqual(row["state"], "open")
        self.assertTrue(row["changes"][0]["can_close"])
        close = dict(link, action="close")
        self.call(LINK, REVIEWER, close, 403)
        self.call(LINK, AI, close, 403)
        self.call(LINK, OWNER, close)
        self.assertEqual(self.row("question")["state"], "resolved")

    def preview(self):
        rev = self.git("rev-parse", "HEAD").strip()
        self.current = TEXT.replace("Alpha and beta.", "New *wording*.").replace("other", "nearby")
        self.path.write_text(self.current)
        self.git("commit", "-qam", "Edit both")
        result = self.call(RESTORE + "?id=Paper/sample.md&rev=" + rev)
        self.assertEqual(len(result["paragraphs"]), 2)
        return dict(id=FID, rev=rev, version=result["version"], n=result["paragraphs"][0]["n"])

    def test_restore(self):
        data = self.preview()
        key = self.item()
        cid = self.call(RESTORE, REVIEWER, dict(data, fixes=key, after="injected", author="fake"))["id"]
        self.reload()
        self.assertEqual(self.path.read_text(), self.current)
        self.assertEqual(self.store.read(FID)["text"], self.current)
        self.assertEqual(self.git("log", "-1", "--format=%s").strip(), "Edit both")
        sid, = self.store.threads.load(FID)[cid]["suggestions"]
        self.decide([sid], user=AI, code=403)
        self.decide([sid], user=REVIEWER, code=403)
        self.decide([sid])
        self.assertEqual(self.path.read_text(), TEXT.replace("other", "nearby"))
        blame = self.store.blame(FID)["paragraphs"]
        self.assertEqual(next(p for p in blame if p["plain"] == "Alpha and beta.")["author"], "Fixture")
        self.assertIn("Suggested-by: Green Lake", self.git("log", "-1", "--format=%B"))
        self.assertEqual(self.row()["state"], "open")
        self.call(LINK, OWNER, dict(id=FID, item=key, action="close", proposal=cid))
        self.assertEqual(self.row()["state"], "resolved")

    def test_restore_preserves_earlier_suggestion_credit_and_exact_gaps(self):
        cid = self.send()
        self.decide(self.store.threads.load(FID)[cid]["suggestions"])
        rev = self.git("rev-parse", "HEAD").strip()
        current = "---\ntitle: Fixture\n---\n\n# Example\n\nReplacement.\n \n\nA neighbour.\n"
        self.path.write_text(current)
        self.git("commit", "-qam", "Revised")
        result = self.call(RESTORE + "?id=Paper/sample.md&rev=" + rev, OTHER)
        row = next(p for p in result["paragraphs"] if p["before"] == "Replacement.")
        data = dict(id=FID, rev=rev, version=result["version"], n=row["n"])
        cid = self.call(RESTORE, OTHER, data)["id"]
        self.decide(self.store.threads.load(FID)[cid]["suggestions"])
        self.assertEqual(self.path.read_text(), current.replace("Replacement.", "Alpha and gamma."))
        restored = next(p for p in self.store.blame(FID)["paragraphs"] if p["plain"] == "Alpha and gamma.")
        self.assertEqual(restored["author"], REVIEWER["name"])
        self.assertIn("Suggested-by: Copper Moon", self.git("log", "-1", "--format=%B"))

    def test_restore_does_not_overwrite_edit_during_acceptance(self):
        cid = self.call(RESTORE, REVIEWER, self.preview())["id"]
        tids = self.store.threads.load(FID)[cid]["suggestions"]
        concurrent = self.current.replace("nearby", "concurrent")
        save = self.store.save

        def race(*args, **kwargs):
            self.path.write_text(concurrent)
            return save(*args, **kwargs)

        with patch.object(self.store, "save", race):
            self.decide(tids, code=409)
        self.assertEqual(self.path.read_text(), concurrent)
        self.assertEqual(self.store.threads.load(FID)[cid]["status"], "open")

    def test_restore_conflicts(self):
        data = self.preview()
        self.call(RESTORE, REVIEWER, dict(data, rev="HEAD"), 404)
        self.call(RESTORE, REVIEWER, dict(data, n=1), 409)
        self.call(RESTORE, REVIEWER, dict(data, version="stale"), 409)
        cid = self.call(RESTORE, REVIEWER, data)["id"]
        tids = self.store.threads.load(FID)[cid]["suggestions"]
        concurrent = self.current.replace("New", "Concurrent")
        self.path.write_text(concurrent)
        self.call(RESTORE, REVIEWER, data, 409)
        self.decide(tids, code=409)
        self.assertEqual(self.path.read_text(), concurrent)
        self.assertEqual(self.store.threads.load(FID)[cid]["status"], "open")
        self.decide(tids, "rejected")
        self.assertEqual(self.path.read_text(), concurrent)


class Client(unittest.TestCase):
    @unittest.skipUnless(os.getenv("FIREFOX") and os.getenv("ESBUILD"),
                         "Set FIREFOX and ESBUILD for the file-only editor test")
    def test_browser(self):
        script = (ROOT / "tests/collab_p1a_browser.js").read_text()
        fixture.Client.run_browser(self, script, "checkTasks")


if __name__ == "__main__":
    unittest.main()
