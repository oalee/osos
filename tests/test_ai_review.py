"""Offline editor flow with in-memory threads and quotas."""
import json
import os
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import Mock, patch

EDITOR = Path(__file__).resolve().parents[1] / "editor"
sys.path.insert(0, str(EDITOR))
import server
import ai_review as ai
import auth
import review

FID = "Paper/article.md"
TEXT = "We sampled in order to compare cohorts."
VERSION = ai.paragraph_restore.version(TEXT)


def person(role, **flags):
    return auth.PersonSession(id=role, role=role, roles={"Paper": role}, **flags)


class Review(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"OSOS_MADE_BY": "person"}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.store = s = object.__new__(server.Store)
        cfg = json.loads((EDITOR / "config.json").read_text())
        s.cfg = dict(features={"ai_review": True}, ai_review=cfg["ai_review"])
        s.lock = server.SAVE_LOCK
        s.private, s.blind, s.projects = set(), set(), {}
        s.review_dir = Path("unused")
        s.review_papers = {"Paper": dict(kind="paper", main=Path("paper"), doc="article.md", slug="article")}
        s.resolve = lambda fid, user: ("Paper", Path("paper"), Path("paper/article.md"))
        s.can_open = s.privacy_ready = lambda *args: True
        s.hidden_for = lambda *args: False
        s.privacy_warn = lambda text: "PRIVATE" in text
        self.text = TEXT
        s.document = lambda *args: self.text
        s.pending, s.undo, s.proposals = {}, {}, {}
        s.nm = lambda *args: "Owner"
        s.flush = lambda *args: "fixture"
        s.save = Mock()
        self.rows = {}
        s.threads = Mock()
        s.threads.load.return_value = self.rows
        s.threads.update.side_effect = lambda fid, fn, *args: fn(self.rows)
        s.thread_list = lambda *args: list(self.rows.values())
        connect = sqlite3.connect
        db = patch.object(ai.sqlite3, "connect", side_effect=lambda path: connect(":memory:"))
        db.start()
        self.addCleanup(db.stop)
        self.user = person("reviewer")

    def ask(self, **kw):
        return ai.request(self.store, self.user, dict(id=FID, version=VERSION, **kw),
                          lambda: self.user, server.Api)

    def decide(self, user, status):
        row = next(r for r in self.rows.values() if r["kind"] == "suggestion")
        sid = row["id"]
        return self.store.change_decide(FID, user, dict(status=status, tids=[sid], version=VERSION,
            shown={sid: row["new"]}, reason="Keep original" if status == "rejected" else ""))

    def test_paper_to_human_acceptance(self):
        result = self.ask()
        self.assertTrue(result["suggested"])
        for field in ai.FIELDS:
            self.assertIn(field, result["report"])
        for row in self.rows.values():
            record = review.thread_record(row, "article", "article.md")
            self.assertEqual(record["provenance"], dict(by="ai", model="Local fixture"))
            self.assertIn(ai.LABEL + " · Local fixture", record["title"])
            self.assertEqual(row["status"], "open")
        for user in (self.user, person("author", ai=True), dict(person("author"))):
            with self.assertRaises(server.Api):
                self.decide(user, "accepted")
        self.store.save.assert_not_called()
        result = self.decide(person("author"), "accepted")
        self.assertEqual(result["text"], "We sampled to compare cohorts.")
        self.store.save.assert_called_once()

    def test_proposal_and_decline(self):
        self.user = person("author")
        self.rows.update(x=dict(kind="change", status="open", made_by="person", submissions=[{}],
                                sent=2, suggestions=["s"], summary="More evidence"),
                         s=dict(kind="suggestion", old_plain="Old", new_plain="New", status="open"))
        fake = ai.LOCAL
        with patch.object(fake, "review", wraps=fake.review) as call:
            result = self.ask(proposal="x")
            call.assert_called_once_with(TEXT, ("More evidence", (("Old", "New"),)), key=None)
        self.assertIn("round 2", result["report"])
        del self.rows["s"]
        self.decide(self.user, "rejected")
        self.store.save.assert_not_called()
        self.assertEqual(self.rows["x"]["status"], "open")
        self.assertEqual(self.rows["d-doc"]["messages"][0]["text"], result["report"])

    def test_no_edit_and_private_metadata(self):
        self.text = "---\nname: PRIVATE\n---\n\nPlain prose."
        result = ai.request(self.store, self.user,
            dict(id=FID, version=ai.paragraph_restore.version(self.text)), lambda: self.user, server.Api)
        self.assertFalse(result["suggested"])
        self.assertEqual(list(self.rows), ["d-doc"])

    def test_scope_and_switch(self):
        cfg = json.loads((EDITOR / "config.json").read_text())
        self.assertFalse(ai.features.enabled(cfg, "ai_review"))
        for user in (None, dict(self.user), person("reader"), person("author", ai=True),
                     person("reviewer", guest=True), person("reviewer", revoked=True)):
            self.assertFalse(ai.allowed(self.store, user, FID))
        for kw in (dict(status="accepted"), dict(proposal="unknown")):
            with self.assertRaises(server.Api):
                self.ask(**kw)
        self.store.projects["Paper"] = "%57LF"
        with self.assertRaises(server.Api):
            self.ask()
        self.store.projects.clear()
        self.store.cfg["features"]["ai_review"] = False
        with self.assertRaises(server.Api):
            self.ask()
        self.assertFalse(self.rows)

    def test_provider_cannot_decide_or_inject(self):
        fake = ai.LOCAL
        for bad in (dict(status="accepted"), dict(edit=dict(old=TEXT, new="{++inject++}")),
                    dict(edit=dict(old=TEXT, new="See A-123.")), dict(Summary="PRIVATE"), dict(Strengths=""), dict(edit=dict(old="Other", new="New"))):
            raw = fake.review(TEXT, None, key=None)
            raw.update(bad)
            with patch.object(fake, "review", return_value=raw), self.assertRaises(server.Api):
                self.ask()
        self.assertFalse(self.rows)

    def test_revocation_and_stale_text(self):
        with self.assertRaises(server.Api):
            ai.request(self.store, self.user, dict(id=FID, version=VERSION), lambda: None, server.Api)
        self.assertFalse(self.rows)
        self.ask()
        self.text += " Additional text."
        with self.assertRaises(server.Api):
            self.decide(person("author"), "accepted")
        self.store.save.assert_not_called()

    def test_gateway_requires_opt_in_key_and_budget(self):
        cfg = self.store.cfg["ai_review"]
        cfg.update(provider="gateway", model="Example", max_request_cents=5, gateway_host="example.invalid")
        with patch.object(ai.http.client, "HTTPSConnection") as factory:
            with self.assertRaises(server.Api):
                self.ask()
            cfg["allow_external"] = True
            with self.assertRaises(server.Api):
                self.ask()
            os.environ.update(OSOS_AI_REVIEW_HOST="example.invalid", OSOS_AI_REVIEW_KEY="fixture")
            with self.assertRaises(server.Api) as exc:
                self.ask()
            self.assertEqual(exc.exception.code, 429)
            factory.assert_not_called()
            cfg["daily_cents"] = 5
            response = factory.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = json.dumps(dict(model="Example",
                review=ai.LOCAL.review(TEXT, None, key=None))).encode()
            result = self.ask()
            self.assertIn(ai.LABEL + " · Example", result["report"])
            args = factory.return_value.request.call_args.args
            self.assertEqual(args[3]["Authorization"], "Bearer fixture")
            self.assertEqual(json.loads(args[2])["max_cents"], 5)
            self.assertNotIn("fixture", json.dumps(self.rows))
            response.read.return_value = json.dumps(dict(model="Example",
                review=dict(ai.LOCAL.review(TEXT, None, key=None), Summary="fixture"))).encode()
            with self.assertRaises(server.Api) as exc:
                self.ask()
            self.assertNotIn("fixture", str(exc.exception))
            self.assertNotIn("fixture", json.dumps(self.rows))
            response.status = 302
            with self.assertRaises(server.Api):
                self.ask()
            self.assertEqual(len(self.rows["d-doc"]["messages"]), 1)

    def test_gateway_requires_independent_pin_and_safe_key(self):
        cfg = self.store.cfg["ai_review"]
        cfg.update(provider="gateway", model="Example", allow_external=True, max_request_cents=1)
        os.environ.update(OSOS_AI_REVIEW_HOST="example.invalid", OSOS_AI_REVIEW_KEY="fixture")
        for host in (None, "other.invalid"):
            cfg["gateway_host"] = host
            with self.assertRaises(server.Api):
                ai.provider_for(cfg, server.Api)
        cfg["gateway_host"] = "example.invalid"
        os.environ["OSOS_AI_REVIEW_KEY"] = "invalid\nkey"
        with self.assertRaises(server.Api):
            ai.provider_for(cfg, server.Api)

    def test_gateway_resolves_once_and_checks_all_addresses(self):
        with patch.object(ai.socket, "getaddrinfo") as resolve, patch.object(ai.socket, "create_connection") as dial:
            destination = ("example.invalid", 443)
            good = (2, 1, 6, "", ("8.8.8.8", 443))
            for ip in ("127.0.0.1", "::1", "10.0.0.1", "169.254.1.1", "ff02::1"):
                resolve.return_value = [good, (2, 1, 6, "", (ip, 443))]
                with self.assertRaises(ValueError):
                    ai.public_connection(destination, 30, None)
            dial.assert_not_called()
            resolve.return_value = [good]
            ai.public_connection(destination, 30, None)
            dial.assert_called_once_with(good[-1], 30, None)

    def test_blocked_paper_and_invalid_budget(self):
        self.user["blocked_papers"] = ["Paper"]
        self.assertFalse(ai.allowed(self.store, self.user, FID))
        self.user.pop("blocked_papers")
        self.store.cfg["ai_review"]["daily_cents"] = 2**53
        with self.assertRaises(server.Api):
            self.ask()

    def test_proposal_changes_during_review(self):
        self.rows.update(x=dict(kind="change", status="open", made_by="person", submissions=[{}],
                                sent=1, suggestions=["s"], summary="Evidence"),
                         s=dict(kind="suggestion", old_plain="Old", new_plain="New", status="open"))
        def refresh():
            self.rows["x"]["sent"] += 1
            return self.user
        with self.assertRaises(server.Api):
            ai.request(self.store, self.user, dict(id=FID, version=VERSION, proposal="x"), refresh, server.Api)
        self.assertNotIn("d-doc", self.rows)

    def test_rolling_limits_and_utc_budget(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        cfg = dict(hourly_per_person=1, hourly_site=2, daily_cents=5)
        def charge(uid, price):
            ai.reserve(db, uid, cfg, price, server.Api)
        with patch.object(ai.time, "time", return_value=80000):
            charge("a", 3)
            for args in (("a", 0), ("b", 3)):
                with self.assertRaises(server.Api):
                    charge(*args)
            charge("b", 2)
            with self.assertRaises(server.Api):
                charge("c", 0)
        with patch.object(ai.time, "time", return_value=84000), self.assertRaises(server.Api):
            charge("a", 1)
        with patch.object(ai.time, "time", return_value=86400):
            charge("a", 5)


if __name__ == "__main__":
    unittest.main()
