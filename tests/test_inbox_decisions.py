"""Offline CJ-05+06. Scratch handlers, private stores and static browser fixtures."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import test_collab_inbox as base
from test_collab_inbox import API, FID, OWNER, READER, ROOT, server
import decisions
from say import join_requests, receipts, report_form
from say_fixture import request
from tools import contribute_page

POST = API + "/decide"
FORM = "application/x-www-form-urlencoded"
FIREFOX = os.getenv("FIREFOX")


class Decisions(unittest.TestCase):
    call = base.Inbox.call
    restart = base.Inbox.restart
    seed = base.Inbox.seed

    def setUp(self):
        base.Inbox.setUp(self)
        users = {u["id"]: dict(u, token_hash=server.auth.h(u["id"]), revoked=False) for u in (OWNER, READER)}
        server.auth.USERS.write_text(json.dumps(dict(users=users, sessions={})))
        self.cfg["features"].update(inbox_decisions=True, reader_reports=True, inbox_invites=True)
        self.pending = Path(join_requests.DEFAULT_PENDING)
        self.enterContext(patch.object(decisions.say, "PENDING", str(self.pending)))
        self.enterContext(patch.dict(os.environ, OSOS_MADE_BY="person"))
        self.clock = self.enterContext(patch.object(decisions, "now"))
        self.at(6, 1)
        self.restart()
        self.store.privacy_ready = lambda: True
        self.store.reports.scan = lambda _: False

    def at(self, hour, minute=0, day=18):
        self.clock.return_value = datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)

    def flush(self):
        decisions.deliver(self.store, server.Api)

    def notes(self, n=14, same=14):
        self.codes = [receipts.issue() for _ in range(n)]
        rows = []
        for i, code in enumerate(self.codes):
            target = "/en/papers/example/#p-" + str(max(0, i - same + 1))
            rows.append(dict(project="note", private=True, id=f"o-{i:012x}", kind="wording",
                             text="Fixture typo", old="recieve", new="receive", part=target, target=target,
                             receipt_hash=receipts.digest(code), time="2026-12-01",
                             ai_model="Draft model" if i == 0 else "", metoo=i > 0))
        self.write(rows)
        return rows

    def write(self, rows):
        self.pending.write_text("".join(json.dumps(r) + "\n" for r in rows))

    def status(self, code, lang="en"):
        status, body = request("/say?status", urlencode(dict(code=code, lang=lang)).encode(), content_type=FORM)
        self.assertEqual(status, 200)
        return body.decode()

    def decision(self, row, action="accept", note="", reason="", user=None):
        detail = self.call(API + "?group=" + row["group"], *([user] if user else []))
        self.assertIn(action, detail["actions"])
        return dict(group=row["group"], opened=detail["opened"], action=action, note=note, reason=reason)

    def test_scale_and_boundaries(self):
        rows = self.notes(400)
        start = time.perf_counter()
        view = self.call()
        self.assertLess(time.perf_counter() - start, 1)
        self.assertEqual((view["total"], len(view["waiting"]), view["late"]), (400, 387, 400))
        group = max(view["waiting"], key=lambda r: r["size"])
        self.assertEqual((group["size"], group["ai"], group["lane"]), (14, 1, "Quick"))
        self.assertNotIn("receipt", json.dumps(view))
        self.assertEqual(self.call(API + "?count=1"), {"waiting": 400})
        payload = self.decision(group)
        rows[0]["text"] = "Changed"
        self.write(rows)
        self.call(POST, body=payload, code=409)
        rows[0]["kind"] = "source"
        rows[1]["version"] = 2
        rows[2]["lang"] = "fa"
        rows[3]["anchor"] = "other"
        rows[4]["part"] = "/en/papers/W%254CF/"
        rows[5].update(old="not", new="now")
        self.write(rows)
        view = self.call()
        self.assertEqual(view["total"], 399)
        self.assertNotIn("W%25", json.dumps(view))
        largest = max(view["waiting"], key=lambda r: r["size"])
        self.assertEqual((largest["size"], largest["lane"]), (9, "Needs reading"))
        self.assertIn("Needs reading", {r["lane"] for r in view["waiting"]})

    def test_group_undo_and_two_batches(self):
        self.notes()
        before = self.status(self.codes[0])
        row, = self.call()["waiting"]
        decline = self.decision(row, "decline")
        self.call(POST, body=decline, code=400)
        decision = self.decision(row, note="We changed the wording.")
        self.call(POST, body=decision)
        self.call(POST, body=decision, code=409)
        self.assertEqual(self.call()["waiting"], [])
        self.restart()
        self.at(17, 59)
        self.flush()
        self.assertEqual(before, self.status(self.codes[0]))
        undo = {"undo": self.call()["undo"][0]["operation"]}
        self.call(POST, body=undo)
        self.at(18)
        self.flush()
        self.assertEqual(before, self.status(self.codes[0]))
        self.assertFalse(self.pending.with_name("outcomes.jsonl").exists())
        self.assertEqual(self.call()["next"], "06:00")
        self.call(POST, body=decision)
        undo = {"undo": self.call()["undo"][0]["operation"]}
        self.at(5, 59, 19)
        self.flush()
        self.assertEqual(before, self.status(self.codes[0]))
        self.at(6, 0, 19)
        self.call(POST, body=undo, code=409)
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda _: self.flush(), range(2)))
        self.assertFalse(self.pending.read_text())
        lines = self.pending.with_name("outcomes.jsonl").read_text().splitlines()
        self.assertEqual(len(lines), 14)
        for code, line in zip(self.codes, lines):
            self.assertEqual(json.loads(line)["date"], "2026-12-19")
            body = self.status(code)
            self.assertIn("We changed the wording.", body)
            self.assertIn("2026-12-19", body)
            self.assertNotRegex(body, r"o-[0-9a-f]{12}|/home/|T\d\d:\d\d|Fixture typo")
        self.assertIn("۲۰۲۶-۱۲-۱۹", self.status(self.codes[0], "fa"))

    def test_author_only(self):
        self.notes(1)
        row, = self.call()["waiting"]
        decision = self.decision(row)
        self.call("/inbox/", user=None, code=404)
        self.call(user=None, code=401)
        self.call(POST, user=None, body=decision, code=401)
        self.call(POST, body=dict(decision, opened="forged"), code=403)
        self.call(POST, body=decision, origin="elsewhere.test", code=403)
        for user in [READER, dict(OWNER, ai=True), dict(OWNER, flags={"ai": True}),
                     dict(OWNER, local=True), dict(OWNER, guest=True), dict(OWNER, role="agent")]:
            self.call(POST, user=user, body=decision, code=403)
        self.assertFalse(self.call(user=READER)["waiting"])
        for identity in ("agent", "AI", ""):
            with patch.dict(os.environ, OSOS_MADE_BY=identity):
                self.call(POST, body=dict(decision, made_by="person"), code=403)
                self.call(POST, body=decision, code=403)
        del os.environ["OSOS_MADE_BY"]
        self.call(POST, body=decision, code=403)
        self.cfg["features"]["inbox_decisions"] = False
        self.call(POST, body=decision, code=404)
        self.assertNotIn("lanes", self.call())

    def test_revocation_and_withdrawal(self):
        self.notes(2)
        row, = self.call()["waiting"]
        self.call(POST, body=self.decision(row))
        receipts.lookup(self.pending, self.codes[0], undo=True, can_withdraw=True)
        self.at(18)
        self.flush()
        self.assertEqual(self.call()["total"], 1)
        self.call(POST, body=self.decision(self.call()["waiting"][0]))
        self.at(6, 0, 19)
        server.auth.USERS.write_text(json.dumps(dict(users={"owner": dict(OWNER, revoked=True)})))
        self.flush()
        self.assertFalse(self.pending.with_name("outcomes.jsonl").exists())

    def test_reports(self):
        codes = [receipts.issue() for _ in range(14)]
        for i, code in enumerate(codes):
            self.store.reports.submit(str(i), slug=server.reader_reports.PAPER, lang="en", version=1,
                                      anchor="p-intro-1", problem="Private fixture", receipt_hash=receipts.digest(code))
        row, = self.call()["waiting"]
        self.assertEqual(row["size"], 14)
        self.assertEqual(row["lane"], "Needs reading")
        self.call(POST, body=self.decision(row, "decline", " "), code=400)
        self.call(POST, body=self.decision(row, "decline", "Already fixed."))
        self.assertEqual(report_form.status(self.store.reports, codes[0])["state"], "sent")
        self.at(18)
        self.flush()
        for code in codes:
            result = report_form.status(self.store.reports, code)
            self.assertEqual(result["state"], "declined")
            self.assertEqual(result["outcome"], dict(note="Already fixed.", date="2026-12-18"))

    def test_editor_pinned_decision(self):
        thread = dict(uid="writer", author="Linden", created=base.WHEN, status="open")
        self.seed([dict(thread, kind="change", id="change1", suggestions=["s11111"], summary="Update", claims=[]),
                   dict(thread, kind="suggestion", id="s11111", change="change1", para=1, mark=None,
                        new_plain="Proposed wording")])
        row, = self.call()["waiting"]
        self.assertEqual(row["lane"], "Changes")
        self.call(POST, body=self.decision(row, "decline", "Missing evidence."))
        self.assertEqual(self.call(user=READER)["yours"][0]["state"], "sent")
        self.at(18)
        self.flush()
        self.assertEqual(self.call(user=READER)["yours"][0]["reason"], "Missing evidence.")

    def claim(self, code, expected):
        body = urlencode(dict(code=code)).encode()
        raw = (f"POST /api/join/claim HTTP/1.0\r\nHost: fixture.test\r\nOrigin: https://fixture.test\r\n"
               f"Content-Type: {FORM}\r\nContent-Length: {len(body)}\r\n\r\n")
        h = self.handler.__new__(self.handler)
        h.rfile, h.wfile = BytesIO(raw.encode() + body), BytesIO()
        h.client_address = ("fixture", 0)
        h.handle_one_request()
        header = h.wfile.getvalue().split(b"\r\n\r\n")[0]
        self.assertEqual(int(header.split()[1]), expected)
        self.assertNotIn(code.encode(), header)
        if expected in (302, 303):
            self.assertIn(b"Set-Cookie:", header)

    def test_platform_invitation_and_count(self):
        dbpath = self.home / "accounts.sqlite"
        server.accounts.migrate(server.auth.USERS, dbpath, platform_accounts=True)
        self.enterContext(patch.object(server.accounts, "DB", str(dbpath)))
        with server.accounts.connect(write=True) as db:
            db.execute("UPDATE accounts SET handle='fixture',display_name='Finch' WHERE id='owner'")
            db.execute("INSERT INTO sessions(digest,uid,expires) VALUES(?,?,?)",
                       (server.auth.h("scratch"), "owner", time.time() + 120))
        self.enterContext(patch.object(self.handler, "session_cookie", return_value="scratch"))
        self.enterContext(patch.object(server.account_ui, "cookie", return_value="scratch"))
        owner = server.auth.user_for_cookie("scratch")
        join_requests.CONFIG.write_text('{"enabled":true}')
        queue = join_requests.Inbox(self.pending)
        code = receipts.issue()
        queue.submit(dict(pen="Applicant", area="Methods", text="Fixture offer", contact=""),
                     "paper", receipts.digest(code))
        self.notes()
        self.assertEqual(self.call("/api/me", owner)["waiting"], 15)
        row = next(r for r in self.call(user=owner)["waiting"] if r["kind"] == "join")
        decision = self.decision(row, "invite", user=owner)
        self.call(POST, owner, decision)
        self.assertEqual(self.call("/api/me", owner)["waiting"], 14)
        platform = receipts.issue()
        queue.submit(dict(pen="Volunteer", area="Design", text="Fixture offer", contact=""),
                     "platform", receipts.digest(platform))
        row = next(r for r in self.call(user=owner)["waiting"] if r["kind"] == "join")
        self.call(POST, owner, self.decision(row, "invite", user=owner))
        self.at(18)
        self.flush()
        self.assertIn("Open your invitation", self.status(code))
        self.claim(code, 303)
        self.claim(platform, 303)
        with server.accounts.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM invites WHERE uid IS NULL").fetchone()[0], 1)
            self.assertEqual(db.execute("""SELECT count(*) FROM invites JOIN roles USING(uid)
                                          WHERE role='reviewer' AND project='One'""").fetchone()[0], 2)

    def test_invite(self):
        join_requests.CONFIG.write_text('{"enabled":true}')
        queue = join_requests.Inbox(self.pending)
        code = receipts.issue()
        queue.submit(dict(pen="Applicant", area="Methods", text="Please let me help.", contact="Private"),
                     "paper", receipts.digest(code))
        row, = self.call()["waiting"]
        self.assertEqual(row["lane"], "Private")
        self.assertNotIn("Private", str(self.call(API + "?group=" + row["group"])))
        self.call(POST, body=self.decision(row, "invite"))
        self.assertNotIn("Open your invitation", self.status(code))
        self.claim(code, 410)
        self.at(18)
        self.flush()
        page = self.status(code)
        self.assertIn("Open your invitation", page)
        self.assertNotIn("Applicant", page)
        self.assertNotIn(receipts.digest(code), page)
        new, = [u for u in server.auth.listing() if u["name"] == "Applicant"]
        self.assertEqual((new["role"], new["roots"]), ("reviewer", ["One"]))
        self.claim(code, 302)
        self.claim(code, 410)

    @unittest.skipUnless(FIREFOX, "needs local Firefox")
    def test_render_400(self):
        from PIL import Image
        self.notes(400, 1)
        data = self.call()
        review = self.call(API + "?group=" + data["waiting"][0]["group"])
        src = ROOT / "editor/src"
        style = (src / "style.css").read_text() + (src / "inbox.css").read_text()
        script = (src / "inbox.mjs").read_text().replace("export function", "function")
        helper = (ROOT / "tests/inbox_fixture.js").read_text().split("(async ()")[0]
        fixture = (ROOT / "tests/inbox_decisions_fixture.js").read_text()
        page = self.home / "review.html"
        page.write_text(f'<!doctype html><meta charset="utf-8"><style>{style}</style><body><script>'
                        f'const queue={json.dumps(data)}, review={json.dumps(review)};'
                        f'{helper}\n{script}\n{fixture}</script>')
        for width in (375, 1366):
            with self.subTest(width=width):
                profile = self.home / str(width)
                profile.mkdir()
                shot = profile / "page.png"
                with subprocess.Popen([FIREFOX, "--no-remote", "--headless", "--profile", str(profile),
                                "--window-size", f"{width},812", "--screenshot", str(shot), page.as_uri()],
                               cwd=self.home, env=dict(os.environ, HOME=str(self.home),
                                   XDG_RUNTIME_DIR=str(self.home), MOZ_HEADLESS="1", MOZ_CRASHREPORTER_DISABLE="1")) as browser:
                    for _ in range(150):
                        if browser.poll() is not None or (shot.exists() and shot.read_bytes().endswith(b"IEND\xaeB`\x82")):
                            break
                        time.sleep(.1)
                    if browser.poll() is None:
                        browser.terminate()
                        try:
                            browser.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            browser.kill()
                with Image.open(shot) as im:
                    self.assertEqual(im.getpixel((2, 2))[:3], (23, 219, 120))

    def test_public_hook(self):
        dist = self.home / "public"
        contribute_page.build(dist)
        self.assertTrue((dist / "contribute/status/index.html").exists())
        for path in dist.rglob("*"):
            self.assertNotIn("inbox", path.name)
            if path.is_file():
                self.assertNotRegex(path.read_text(), "api/inbox|/inbox/|decisions.sqlite|fy-work")
        self.assertNotIn("editor/src/inbox", (ROOT / "build-sites.sh").read_text())


if __name__ == "__main__":
    unittest.main()
