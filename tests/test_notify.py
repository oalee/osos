"""Offline account notifications. Real SQLite schema in memory, no mail or sockets."""
from email.message import Message
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "editor"), str(ROOT)]
import account_ui
import accounts
import auth
import features
import identity
import notify

NOW = "2026-12-19T13:00:00+00:00"
UID = "internal-recipient"
LABEL = "Fixture paper"


class Notifications(unittest.TestCase):
    def setUp(self):
        db = self.db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("PRAGMA foreign_keys=ON")
        accounts.initialize(db)
        identity.upgrade(db)
        self.enterContext(patch.object(accounts, "DB", ":memory:"))
        self.enterContext(patch.object(accounts, "connect", lambda **kw: db))
        self.enterContext(patch.object(identity, "EMAIL", True))
        self.enterContext(patch.dict(os.environ, OSOS_SMTP_FROM="sender@example.invalid",
            OSOS_SMTP_HOST="mail.invalid", OSOS_DIGEST_RECIPIENTS='{"robin":"reader@example.invalid"}'))
        self.enterContext(patch.object(notify.smtplib, "SMTP_SSL", side_effect=AssertionError))
        db.execute("INSERT INTO grants VALUES(?,?,?)", (UID, "fixture", json.dumps(dict(id=UID, revoked=False))))
        db.execute("INSERT INTO accounts(id,handle,display_name,email,created) VALUES(?,?,?,?,0)",
                   (UID, "robin", "Robin", "reader@example.invalid"))
        db.execute("INSERT INTO sessions(digest,uid,expires) VALUES(?,?,?)", (auth.h("fixture"), UID, 1e12))
        self.user = auth.PersonSession(identity.person(db, UID))
        self.rows = {}
        paper = dict(label=LABEL, slug="example", doc="paper.md", docs=["paper.md"], kind="paper",
                     main=ROOT, released_version=1)
        self.flags = dict(notifications=True, email_digest=True, proposal_pages=True, open_copies=True,
                          inbox=True, inbox_invited=True, review_requests=True)
        self.store = SimpleNamespace(cfg=dict(features=self.flags, public_host="site.invalid"),
            review_papers={LABEL: paper}, proposals=dict(spaces={LABEL: paper}), blind=set(), private=set(),
            projects={}, roots={LABEL: ROOT}, lock=threading.RLock(), paragraph_comments=True,
            can_open=lambda *_: True, hidden_for=lambda *_: False, resolve=lambda *_: None,
            threads=SimpleNamespace(load=lambda _: self.rows))
        self.enterContext(patch.object(notify.inbox, "paragraphs", return_value=[]))

    def intake(self, ticket, kind="proposal", state="accepted", uid=UID, parent=None):
        self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,state,parent,created,first,payload)
            VALUES(?,?,?,?,?,?,100,0,'{}')""", (ticket, uid, LABEL, kind, state, parent))

    def change(self, owner=UID):
        self.rows["change-secret"] = dict(id="change-secret", kind="change", number=1, uid=owner,
            status="decided", suggestions=["part"], created=NOW, title="Private wording", submissions=[])
        self.rows["part"] = dict(id="part", kind="suggestion", status="accepted", closed=NOW)
        return self.rows["change-secret"]

    def kinds(self):
        return sorted(row["kind"] for row in notify.events(self.store, self.user).values())

    def page(self, url=notify.ROUTE, data=None, csrf=True):
        headers = Message()
        nonce = "n"*43
        headers["Cookie"] = f"{account_ui.SESSION}=fixture; {account_ui.CSRF}={nonce}"
        headers["Host"] = "site.invalid"
        raw = b""
        if data is not None:
            headers["Origin"] = "https://site.invalid"
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            if csrf:
                data["csrf"] = account_ui.csrf(nonce, "fixture", "notifications")
            raw = urlencode(data).encode()
            headers["Content-Length"] = str(len(raw))
        result = []
        req = SimpleNamespace(path=url, headers=headers, command="POST" if data is not None else "GET",
                              rfile=BytesIO(raw), member_budget=lambda *_: None,
                              send=lambda code, body, *a, **kw: result.extend([code, body]))
        account_ui.page(req, urlparse(url), self.store, Exception)
        return result

    def test_settings_page_and_header(self):
        self.flags["inbox"] = self.flags["open_copies"] = False
        code, raw = self.page("/account/")
        self.assertEqual(code, 200)
        for key in (*notify.KINDS, "digest"):
            self.assertIn(f'name="{key}"'.encode(), raw)
        self.flags["open_copies"] = True
        self.intake("declined", state="declined")
        self.store.can_open = lambda *_: False
        headers = Message()
        headers["Cookie"] = account_ui.SESSION + "=fixture"
        req = SimpleNamespace(headers=headers, path="/api/me", send=lambda code, body, **kw: body)
        self.assertEqual(account_ui.me(req, self.store)["unread"], 1)
        del headers["Cookie"]
        self.assertNotIn("unread", account_ui.me(req, self.store))

    def test_invited_replies(self):
        self.flags["inbox_invited"] = False
        self.user["roles"][LABEL] = "reviewer"
        self.rows["comment"] = dict(id="comment", kind="comment", status="open", uid=UID,
                                    messages=[dict(uid="other", who="Other", t=NOW)])
        self.change()
        self.assertEqual(self.kinds(), ["accepted", "reply"])
        self.assertFalse(dict(notify.inbox.allowed(self.store, self.user)))

    def test_defaults(self):
        cfg = json.loads((ROOT / "editor/config.json").read_text())
        self.assertEqual(set(cfg["features"]), set(features.NAMES))
        self.store.cfg = cfg
        self.assertEqual(self.page()[0], 404)
        self.assertFalse(notify.enabled(self.store, self.user))
        self.assertFalse(notify.mail_enabled(self.store))
        self.assertFalse(notify.initialized(self.db))

    def test_copy_and_page(self):
        change = self.change()
        self.assertEqual(self.kinds(), [])
        self.intake("change-secret")
        self.assertEqual(self.kinds(), ["accepted"])
        code, raw = self.page()
        self.assertEqual(code, 200)
        html = raw.decode()
        for word in (UID, str(ROOT), "change-secret", "Private wording"):
            self.assertNotIn(word, html)
        self.assertIn('role="status"', html)
        self.assertIn("/edit/en/papers/example/changes/1/", html)
        self.assertIn(">Accepted</a>", html)
        key = re.search('name="read" value="([a-f0-9]{64})"', html)[1]
        self.assertEqual(self.page(data={"read": key}, csrf=False)[0], 403)
        self.assertEqual(self.page(data={"read": key})[0], 303)
        self.assertIn(b"Unread \xc2\xb7 0", self.page()[1])
        self.rows["part"]["status"] = "rejected"
        self.assertEqual(self.kinds(), ["declined"])
        self.assertIn(b">Not accepted</a>", self.page()[1])
        change.update(status="returned", submissions=[dict(n=1, returned=dict(at=NOW))])
        self.assertEqual(self.kinds(), ["returned"])
        self.assertIn(b">Returned to you</a>", self.page()[1])
        self.assertEqual(self.page(data={"read": "all"})[0], 303)
        self.assertEqual(notify.unread(notify.events(self.store, self.user)), 0)
        self.user["blocked_papers"] = [LABEL]
        self.assertEqual(self.kinds(), [])

    def test_scoped_review(self):
        change = self.change("other")
        self.user["roles"] = {LABEL: "author"}
        self.assertEqual(self.kinds(), ["proposal"])
        change.update(status="held")
        self.assertEqual(self.kinds(), [])
        change.update(status="open", requests=[dict(recipient=UID, at=NOW, event="private", ai=False)])
        self.user["roles"][LABEL] = "reviewer"
        self.assertEqual(self.kinds(), ["request"])
        self.store.private.add(LABEL)
        self.assertEqual(self.kinds(), [])
        self.store.private.clear()
        self.store.review_papers[LABEL]["wlf_text"] = True
        self.assertEqual(self.kinds(), [])
        self.store.review_papers[LABEL]["wlf_text"] = False
        self.user["roles"].clear()
        self.assertEqual(self.kinds(), [])

    def test_replies_and_preferences(self):
        self.db.execute("INSERT INTO grants VALUES('other','other','{}')")
        self.db.execute("INSERT INTO accounts(id,created) VALUES('other',0)")
        self.intake("parent", "comment")
        self.intake("self", "reply", parent="parent")
        self.intake("child", "reply", "held", "other", "parent")
        self.assertEqual(self.kinds(), [])
        self.db.execute("UPDATE intake SET state='accepted' WHERE ticket='child'")
        self.assertEqual(self.kinds(), ["reply"])
        self.assertEqual(self.page(data=dict(save="yes", declined="yes"))[0], 303)
        self.intake("first", state="declined")
        self.assertEqual(self.kinds(), ["declined"])
        self.user["revoked"] = True
        self.assertEqual(self.kinds(), [])

    def subscribe(self, cadence="daily"):
        notify.update(self.store, self.user, dict(save="yes", accepted="yes", digest=cadence))
        self.intake("change-secret")
        self.change()

    def due(self):
        self.db.execute("UPDATE notification_settings SET due=0 WHERE cadence IS NOT NULL")
        self.db.commit()

    def test_digest(self):
        for cadence in notify.PERIOD:
            with self.subTest(cadence=cadence):
                sent = []
                self.subscribe(cadence)
                self.assertAlmostEqual(self.db.execute("SELECT due FROM notification_settings").fetchone()[0],
                                       notify.time.time()+notify.PERIOD[cadence], delta=2)
                notify.send_due(self.store, sent.append)
                self.assertFalse(sent)
                self.due()
                notify.send_due(self.store, sent.append)
                self.due()
                notify.send_due(self.store, sent.append)
                self.assertEqual(len(sent), 1)
                msg = sent[0]
                self.assertIn(cadence, msg["Subject"])
                self.assertEqual(msg.get_content_type(), "text/plain")
                body = msg.get_content()
                self.assertIn("accepted", body)
                for word in (UID, "Private wording", "change-secret", LABEL):
                    self.assertNotIn(word, body)
                link = msg["List-Unsubscribe"].strip("<>")
                self.assertIn(link, body)
                self.assertIn(b'<form method="post">', self.page(link)[1])
                self.assertEqual(notify.settings(self.db, UID)[1], cadence)
                def stop(url):
                    return self.page(url, {"List-Unsubscribe": "One-Click"}, csrf=False)
                self.assertEqual(stop(link + "&key=duplicate")[0], 200)
                self.assertEqual(stop(link.split("?")[0] + "?key=" + "a"*43)[0], 200)
                self.assertEqual(notify.settings(self.db, UID)[1], cadence)
                self.assertEqual(stop(link)[0], 200)
                self.assertEqual(stop(link)[0], 200)
                self.assertIsNone(notify.settings(self.db, UID)[1])
                self.db.execute("DELETE FROM intake")
                self.db.execute("DELETE FROM notification_state")
                self.rows.clear()

    def test_headers_are_single_addresses(self):
        self.subscribe()
        self.due()
        sent = []
        for bad in ("user@example.invalid\r\nCC: other@example.invalid", "a@a.invalid,b@b.invalid",
                    "Display <reader@example.invalid>", "name@host..invalid"):
            with patch.dict(os.environ, OSOS_SMTP_FROM=bad, OSOS_DIGEST_RECIPIENTS=json.dumps({"robin":bad})):
                self.assertFalse(notify.confirmed(self.user, bad))
                notify.send_due(self.store, sent.append)
        with patch.dict(self.store.cfg, public_host="site.invalid/extra"):
            notify.send_due(self.store, sent.append)
        self.assertFalse(sent)

    def test_unsubscribe_transport(self):
        import server
        from test_sec_recheck import post
        self.subscribe()
        self.due()
        sent = []
        notify.send_due(self.store, sent.append)
        link = urlparse(sent[0]["List-Unsubscribe"].strip("<>"))
        path = link.path + "?" + link.query
        handler = server.make_handler(self.store, 0, "test.invalid")
        def submit(*headers):
            return post(handler, path, b"List-Unsubscribe=One-Click", *headers,
                        content_type="application/x-www-form-urlencoded")[0]
        for header in ("Origin: https://other.invalid", "Cookie: unrelated=yes", "Sec-Fetch-Site: cross-site"):
            self.assertEqual(submit(header), 403)
            self.assertEqual(notify.settings(self.db, UID)[1], "daily")
        self.assertEqual(submit(), 200)
        self.assertIsNone(notify.settings(self.db, UID)[1])

    def test_paper_and_document_binding(self):
        self.subscribe()
        self.due()
        sent = []
        paper = self.store.review_papers[LABEL]
        for mismatch in (dict(label="Other"), dict(doc="other.md")):
            with patch.dict(self.store.review_papers, {LABEL: dict(paper, **mismatch)}):
                self.assertEqual(self.kinds(), [])
                notify.send_due(self.store, sent.append)
                self.due()
        self.assertFalse(sent)

    def test_access_at_delivery(self):
        self.subscribe()
        self.due()
        sent = []
        with patch.dict(os.environ, OSOS_SMTP_HOST=""):
            notify.send_due(self.store, sent.append)
        with patch.dict(os.environ, OSOS_DIGEST_RECIPIENTS="{}"):
            notify.send_due(self.store, sent.append)
        self.db.execute("INSERT INTO paper_blocks(uid,project) VALUES(?,?)", (UID, LABEL))
        notify.send_due(self.store, sent.append)
        self.assertFalse(sent)
        self.db.execute("UPDATE accounts SET email='other@example.invalid'")
        self.assertIsNone(notify.settings(self.db, UID)[1])


if __name__ == "__main__":
    unittest.main()
