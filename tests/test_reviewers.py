"""Offline account routes and grants. SQLite, sessions and manuscript threads stay in memory."""
from contextlib import nullcontext
from email.message import Message
from io import BytesIO
import os
from pathlib import Path
import re
import sqlite3
import sys
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "editor"), str(ROOT)]
import accounts
import account_ui
import advice
import identity
import reviewers

PAPER = "River study"
OTHER = "Lake study"
APPLICATION = dict(operation="apply", paper=PAPER, fields="Water <science>", areas="Methods",
                   conflicts="None", conduct="yes")
NONCE = "a" * 43


class Reviewers(unittest.TestCase):
    def setUp(self):
        db = self.db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("PRAGMA foreign_keys=ON")
        accounts.initialize(db)
        identity.upgrade(db)
        identity.upgrade(db)
        self.ids = {}
        for name, papers in (("Jo", []), ("Sam", [PAPER]), ("Kit", [OTHER]), ("Lee", [])):
            uid = self.ids[name] = identity.grant(db, "author" if papers else "reader", papers)
            db.execute("UPDATE accounts SET handle=?,display_name=? WHERE id=?", (name.lower(), name, uid))
            db.execute("INSERT INTO sessions(digest,uid,expires) VALUES(?,?,?)", (identity.digest(name), uid, time.time()+900))
        for ctx in (patch.dict(os.environ, OSOS_MADE_BY="person"),
                    patch.object(accounts, "DB", "memory"),
                    patch.object(accounts, "connect", lambda **kw: nullcontext(db))):
            ctx.start()
            self.addCleanup(ctx.stop)
        self.flags = dict.fromkeys(("reviewers", "review_requests", "inbox", "inbox_invited", "proposal_pages"), True)
        papers = {label: dict(kind="paper", label=label, slug=label.split()[0].lower(), doc="study.md",
                              docs=["study.md"], released_version=1, main=ROOT)
                  for label in (PAPER, OTHER, "WLF paper")}
        self.rows = {}
        self.store = SimpleNamespace(cfg=dict(features=self.flags), proposals=dict(spaces=papers),
            roots=dict.fromkeys(papers, ROOT), projects={}, blind=set(), private=set(), review_papers=papers,
            threads=SimpleNamespace(load=lambda fid: self.rows), can_open=lambda user, label: True,
            hidden_for=lambda *args: False, nm=lambda u, fid: u["name"], paragraph_comments=False)

    def page(self, name="", data=None, origin="https://fixture.invalid", path=reviewers.ROUTE):
        headers = Message()
        headers["Host"] = "fixture.invalid"
        headers["Cookie"] = f"{account_ui.SESSION}={name}; {account_ui.CSRF}={NONCE}"
        raw = b""
        if data is not None:
            raw = urlencode({"csrf": account_ui.csrf(NONCE, name, "reviewers"), **data}).encode()
            headers["Origin"] = origin
            headers["Content-Length"] = str(len(raw))
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        response = []
        req = SimpleNamespace(command="GET" if data is None else "POST", path=path, headers=headers,
                              member_budget=lambda *args: None, rfile=BytesIO(raw),
                              send=lambda code, body, *a, **kw: response.extend([code, body]))
        account_ui.page(req, urlparse(path), self.store, Exception)
        code, body = response
        return code, body.decode() if isinstance(body, bytes) else ""

    def html(self, name):
        code, html = self.page(name)
        self.assertEqual(code, 200)
        return html

    def revision(self, name):
        return re.search('name="revision" value="(.*?)"', self.html(name))[1]

    def post(self, name, expected=303, **data):
        self.assertEqual(self.page(name, data)[0], expected)

    def apply(self):
        self.post("Jo", **APPLICATION)
        self.assertNotIn("Water", self.html("Sam"))
        rev = self.revision("Jo")
        self.post("Sam", 403, operation="approve", revision=rev)
        self.post("Jo", 400, operation="practice", revision=rev, practice=" ")
        self.post("Jo", operation="practice", revision=rev, practice="Limit to the ten volunteers.")
        return self.revision("Sam")

    def test_account_link_and_keyboard_forms(self):
        self.assertIn(reviewers.ROUTE, self.page("Jo", path="/account/")[1])
        self.assertIn(reviewers.ROUTE, self.page(path="/account/login/")[1])
        self.apply()
        for name in ("Sam", "Lee"):
            html = self.html(name)
            self.assertIn('lang="en" dir="ltr"', html)
            self.assertNotIn("tabindex", html)
            self.assertNotIn("<script", html)
            self.assertEqual(html.count("<form "), html.count('<button type="submit">'))
            self.assertEqual(html.count("<textarea"), len(re.findall(r"<label>[^<]+<textarea", html)))
        self.flags["reviewers"] = False
        self.assertNotIn(reviewers.ROUTE, self.page("Jo", path="/account/")[1])

    def test_public_and_form_guards(self):
        html = self.html("")
        for text in (f"Review for {account_ui.brand.EN}", "Conflicts of interest", "Code of conduct", "Credit", "minutes"):
            self.assertIn(text, html)
        for text in ("<form", str(ROOT), "WLF", self.ids["Sam"], PAPER):
            self.assertNotIn(text, html)
        self.assertNotIn("WLF", self.html("Jo"))
        self.post("Jo", 403, **dict(APPLICATION, paper="WLF paper"))
        self.post("Jo", 403, **dict(APPLICATION, csrf="bad"))
        self.assertEqual(self.page("Jo", APPLICATION, origin="https://foreign.invalid")[0], 403)
        self.flags["reviewers"] = False
        self.assertEqual(self.page()[0], 404)
        self.post("Jo", 404, **APPLICATION)

    def test_question_and_decline(self):
        rev = self.apply()
        self.assertIn("Water &lt;science&gt;", self.html("Sam"))
        self.assertNotIn("Water", self.html("Kit"))
        for who in ("Kit", "Lee", "Jo"):
            self.post(who, 403, operation="approve", revision=rev)
        self.post("Sam", operation="question", revision=rev, question="How would you check bias?")
        self.post("Sam", 409, operation="approve", revision=rev)
        self.assertIn("check bias", self.html("Jo"))
        self.post("Jo", operation="reply", revision=self.revision("Jo"), reply="Compare samples")
        self.assertIn("Compare samples", self.html("Sam"))
        rev = self.revision("Sam")
        self.post("Sam", 400, operation="decline", revision=rev)
        self.post("Sam", operation="decline", revision=rev, reason="Conflict of interest")
        self.assertIn("Conflict of interest", self.html("Jo"))
        self.assertEqual(identity.person(self.db, self.ids["Jo"])["roles"], {})

    @patch("review_session.say.answer_days", return_value=7)
    def test_grant_request_due_history_revocation(self, days):
        rev = self.apply()
        self.post("Sam", operation="approve", revision=rev)
        self.post("Sam", 409, operation="approve", revision=rev)
        uid = self.ids["Jo"]
        self.assertEqual(identity.person(self.db, uid)["roles"], {PAPER: "reviewer"})
        owner = identity.person(self.db, self.ids["Sam"])
        change = dict(kind="change", number=4, status="open", uid=self.ids["Kit"],
                      created="2026-12-30T12:00:00+00:00", requests=[])
        self.assertEqual(advice.choices(self.store, owner, PAPER + "/study.md", change), {"Jo": (uid, False)})
        self.rows["change"] = change
        request = dict(recipient=uid, at=change["created"], ai=False)
        change["requests"] = [request]
        self.assertIn("Due 2027-01-06 UTC", self.html("Jo"))
        self.assertNotIn("Proposal 4", self.html("Lee"))
        request.update(answer="needs", answered=change["created"])
        self.assertIn("Needs changes", self.html("Jo"))
        self.db.execute("DELETE FROM roles WHERE uid=?", (uid,))
        self.assertNotIn("Proposal 4", self.html("Jo"))

    def test_owner_requires_current_file_access(self):
        rev = self.apply()
        for attr, denied in (("can_open", False), ("hidden_for", True)):
            with patch.object(self.store, attr, return_value=denied):
                self.assertNotIn("Water", self.html("Sam"))
                self.post("Sam", 403, operation="approve", revision=rev)
        self.assertFalse(identity.person(self.db, self.ids["Jo"])["roles"])

    def test_recheck_author_and_applicant(self):
        rev = self.apply()
        for name in ("Jo", "Sam"):
            uid = self.ids[name]
            for column in ("ai", "disabled", "pending", "test"):
                self.db.execute(f"UPDATE accounts SET {column}=1 WHERE id=?", (uid,))
                self.post("Sam", 403, operation="approve", revision=rev)
                self.db.execute(f"UPDATE accounts SET {column}=0 WHERE id=?", (uid,))
            self.db.execute("INSERT INTO paper_blocks VALUES(?,?)", (uid, PAPER))
            self.post("Sam", 403, operation="approve", revision=rev)
            self.db.execute("DELETE FROM paper_blocks")
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.post("Sam", 403, operation="approve", revision=rev)
        self.db.execute("DELETE FROM roles")
        self.post("Sam", 403, operation="approve", revision=rev)


if __name__ == "__main__":
    unittest.main()
