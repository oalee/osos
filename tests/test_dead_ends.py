"""Offline public release, account and public-copy boundaries. AI draft."""
import json
import subprocess
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import yaml

from test_open_signup import SignupFixture, ROOT
import test_public_copies
import test_fp0304 as papers
import account_queue
import auth
import dead_end_proposals as editor
import proposal_page
from tools import board_sync, dead_ends as records

SLUG = "qa"
URL = editor.ROUTE + "?project=" + SLUG
DATA = dict(tried="Counting replies", why="Measure interest", happened="We counted duplicates",
            rules_out="Using raw totals", who="Study team", evidence="https://example.org/study",
            date="2026-12-10", draft="ai", consent="yes")


def html(text):
    return BeautifulSoup(text, "html.parser")


class Public(unittest.TestCase):
    def test_exact_seed_coverage(self):
        projects = board_sync.public_projects()
        for slug in projects:
            self.assertTrue(board_sync.project_file(slug, "dead-ends.yml").is_file())
        graph = yaml.safe_load((ROOT / "site/map/graph.yml").read_text())
        attempts = {"/en/explorations/#" + r["id"].lower(): r["decided"][:10]
                    for r in graph["explorations"] if r["outcome"] == "dropped"}
        videos = yaml.safe_load((ROOT / "site/projects/video-explanations/videos.yml").read_text())
        attempts.update({f'/en/video/{v["id"]}/#vp-ver-h': str(ver["date"]) for v in videos["videos"]
                         for ver in v["versions"] if ver["state"] == "rejected"})
        rows = [r for s in ("osos", "video-explanations") for r in records.load(s)]
        self.assertEqual({r["evidence"][0]: r["date"] for r in rows}, attempts)
        self.assertTrue(all(r["ai_draft"] and r["fa"] for r in rows))

    def test_validation(self):
        row = records.load("osos")[0]
        for edit in (dict(who=""), dict(why="I-067"), dict(date="bad"), dict(uid="bad"),
                     dict(ai_draft=1), dict(fa={}), dict(tried="/home/local"), dict(evidence=[])):
            with self.assertRaises(ValueError):
                records.validate(row | edit)
        for link in ("//attacker.invalid/", "javascript:alert(1)", "https://a@b.invalid",
                     "/account/inbox/", "https://localhost/", "/home/unknown/", "/en/../private/",
                     "https://example.org/?private=yes", "https://example.org/\\@hidden"):
            with self.assertRaises(ValueError):
                records.validate(row | dict(evidence=[link]))

    def test_release(self):
        for lang in ("en", "fa"):
            doc = html(records.index({"osos": records.load("osos"), "qa": []},
                                     {"osos": "Platform", "qa": "Answers"}, lang, True, False))
            self.assertEqual(len(doc.select("article")), 9)
            self.assertEqual(len(doc.select("option")), 3)
            self.assertIn(records.LABELS[lang]["draft"], doc.article.text)
            self.assertEqual(doc.html["dir"], "rtl" if lang == "fa" else "ltr")
            self.assertIsNotNone(doc.select_one("#propose"))
            self.assertNotIn("E-003", doc.text)


class Proposals(SignupFixture):
    account = test_public_copies.Copies.account

    def setUp(self):
        super().setUp()
        self.owner_id, self.owner = self.account("maple")
        self.uid, self.member = self.account("willow")
        self.other_id, self.other = self.account("brook")
        self.db.execute("INSERT INTO roles VALUES(?,'project:qa','author')", (self.owner_id,))
        self.db.execute("INSERT INTO roles VALUES(?,'project:osos','author')", (self.other_id,))
        self.store.cfg["features"]["dead_end_proposals"] = True

    def get(self, browser, path=URL):
        status, _, text = browser.send(path)
        self.assertEqual(status, 200, text[:400])
        return html(text)

    def form(self, browser, name):
        tag = self.get(browser).select_one(f'input[value="{name}"]' if name != "ticket" else "input[name=ticket]")
        return {field["name"]: field["value"] for field in tag.find_parent("form").select('input[type="hidden"]')}

    def send(self):
        fields = self.form(self.member, "send") | DATA
        self.assertEqual(self.member.send(editor.ROUTE, fields)[0], 303)
        return fields

    def test_route_and_input(self):
        self.assertEqual(self.b.send(URL)[0], 303)
        self.assertEqual(self.get(self.member, URL+"&lang=fa").html["dir"], "rtl")
        for slug in ["wlf-propaganda", "missing", "../other"]:
            self.assertEqual(self.member.send(editor.ROUTE + "?project=" + slug)[0], 404)
        form = self.form(self.member, "send") | DATA
        for edit in (dict(why="a@private"), dict(consent=""), dict(evidence="/home/name"),
                     dict(who="<script>"), dict(draft="unknown"), dict(csrf="wrong")):
            self.assertIn(self.member.send(editor.ROUTE, form | edit)[0], (400, 403, 422))
        self.store.cfg["features"]["dead_end_proposals"] = False
        self.assertEqual(self.member.send(URL)[0], 404)
        self.assertEqual(self.member.send(editor.ROUTE, form)[0], 404)
        self.assertEqual(self.db.execute("select count(*) from intake").fetchone()[0], 0)

    def test_private_until_owner_accepts_and_applies(self):
        form = self.send()
        self.assertEqual(self.member.send(editor.ROUTE, form)[0], 409)
        self.assertNotIn(DATA["tried"], self.get(self.other).text)
        self.assertIn(DATA["tried"], self.get(self.owner).text)
        self.assertEqual(list(account_queue.member_rows(self.store, auth.user_for_cookie(self.owner.session)))[0].waiting, 1)
        accept = self.form(self.owner, "ticket") | dict(op="accept", reason="Evidence checked")
        forged = accept | dict(csrf=self.form(self.other, "send")["csrf"])
        self.assertEqual(self.other.send(editor.ROUTE, forged)[0], 403)
        self.db.execute("DELETE FROM roles WHERE uid=?", (self.owner_id,))
        self.assertEqual(self.owner.send(editor.ROUTE, accept)[0], 403)
        self.db.execute("INSERT INTO roles VALUES(?,'project:qa','author')", (self.owner_id,))
        self.assertEqual(self.owner.send(editor.ROUTE, accept)[0], 303)
        self.assertEqual(self.owner.send(editor.ROUTE, accept)[0], 409)
        self.assertIn("Accepted for release", self.get(self.member).text)
        status, headers, diff = self.owner.send(editor.ROUTE, self.form(self.owner, "patch"))
        self.assertEqual(status, 200)
        self.assertIn("+++ b/site/projects/qa/dead-ends.yml", diff)
        subprocess.run(["git", "apply", "--check", "-"], cwd=ROOT, input=diff, text=True, check=True)
        self.assertNotIn("Evidence checked", diff)
        self.assertNotIn(self.uid, diff)
        addition = "\n".join(line[1:] for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++"))
        row = records.validate(yaml.safe_load(addition)[0])
        self.assertEqual(row["tried"], DATA["tried"])
        self.assertTrue(row["ai_draft"])

    def test_no_self_approval_or_test_credit(self):
        token = self.send()["csrf"]
        accept = self.form(self.owner, "ticket") | dict(op="accept", reason="Evidence checked")
        self.db.execute("INSERT INTO roles VALUES(?,'project:qa','author')", (self.uid,))
        csrf = self.get(self.member).select_one("input[name=csrf]")
        # No decision form on your own item. A forged request is denied too.
        self.assertIsNone(csrf)
        self.assertEqual(self.member.send(editor.ROUTE, accept | dict(csrf=token))[0], 403)
        self.db.execute("UPDATE accounts SET test=1 WHERE id=?", (self.uid,))
        self.assertEqual(self.owner.send(editor.ROUTE, accept)[0], 403)

    def test_declined_record_stays_private(self):
        self.send()
        form = self.form(self.owner, "ticket") | dict(op="decline", reason="Needs stronger evidence")
        self.assertEqual(self.owner.send(editor.ROUTE, form)[0], 303)
        self.assertIn(form["reason"], self.get(self.member).text)
        self.assertNotIn(form["reason"], self.get(self.other).text)
        self.assertNotIn("patch", str(self.get(self.owner)))
        self.assertEqual(json.loads(self.b.send(editor.ROUTE + "?public=en")[2]), {"records": []})


class Declines(unittest.TestCase):
    def test_public_reason_and_revocation(self):
        f = papers.Loop()
        self.addCleanup(f.doCleanups)
        f.setUp()
        cid = f.send(title="A clearer comparison")["id"]
        change = f.store.threads.rows[cid]
        f.flags["public_copies"] = True
        f.copy.update(visibility="public", public_head=f.copy["head"])
        f.store.projects["One"] = SLUG
        f.store.change_decide(papers.FID, papers.OWNER,
                              dict(tids=change["suggestions"], status="rejected", reason="Confidential review"))
        def public(lang="en"):
            return proposal_page.public_declines(f.store, lang, papers.server.Api)
        self.assertEqual(public(), [])
        data = f.form(papers.OWNER, "explain-decline", reason="No comparable sample")
        f.call(papers.SENDER, papers.PAGE, data, 403)
        f.call(papers.OWNER, papers.PAGE, data | dict(reason="privateword"), 422)
        f.call(papers.OWNER, papers.PAGE, data, 303)
        for lang in ("en", "fa"):
            row, = public(lang)
            self.assertEqual(row["project"], SLUG)
            self.assertIn(data["reason"], row["html"])
            self.assertIn(f"/edit/{lang}/papers/sample/changes/1/", row["html"])
            self.assertIn("A clearer comparison", row["html"])
            self.assertNotIn("Confidential review", row["html"])
            self.assertNotIn(change["id"], row["html"])
        self.assertIn(data["reason"], f.call(None))
        self.assertNotIn("Confidential review", f.call(None))
        for flag in ("blind", "private"):
            with patch.object(f.store, flag, {"One"}):
                self.assertEqual(public(), [])
        with patch.dict(f.store.threads.rows[change["suggestions"][0]], closed="2026-12-24"):
            self.assertEqual(public(), [])
        f.copy.update(public_head="different")
        self.assertEqual(public(), [])
        f.copy.update(public_head=f.copy["head"], visibility="private")
        self.assertEqual(public(), [])


if __name__ == "__main__":
    unittest.main()
