"""Offline editor handler, scratch review history and 375px inbox checks."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "editor"))
import server
import features
import inbox
from say import join_requests

FIREFOX = os.environ.get("FIREFOX")
WHEN = "2026-01-01T10:00:00+0000"
OWNER = dict(id="owner", name="Finch", role="author", roots=["*"])
READER = dict(id="writer", name="Linden", role="reviewer", roots=["One"], flags={"test": True})
OTHER = dict(READER, id="other", name="Dana", flags={})
FID = "One/paper.md"
API = "/api/inbox"


def inbox_script(src):
    """Inline the same local modules for Firefox's file-only fixture."""
    spec = (src.parent / "decision.json").read_text()
    form = (src / "decision.mjs").read_text().split("export {spec};", 1)[1]
    inbox_src = (src / "inbox.mjs").read_text().split("from './decision.mjs';", 1)[1]
    return f"const spec = {spec};\n" + (form + inbox_src).replace("export function", "function")


class Inbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = self.home = Path(tmp.name)
        self.enterContext(patch.object(server.accounts, "DB", None))
        self.enterContext(patch.object(server.auth, "USERS", home / "users.json"))
        self.enterContext(patch.object(server.privacy_scan, "LISTS", []))
        server.auth.USERS.write_text(json.dumps(dict(users={"writer": READER, "owner": OWNER})))
        self.enterContext(patch.multiple(join_requests, DEFAULT_PENDING=str(home / "pending.jsonl"),
                                         CONFIG=home / "join.json"))
        self.labels = ["One", "Two", "Three", "Four", "Five"]
        roots, papers = [], {}
        for label in self.labels + ["WLF paper"]:
            path = home / label
            path.mkdir()
            (path / "paper.md").write_text("The first paragraph.\n")
            roots.append(dict(label=label, path=str(path)))
            papers[label] = dict(doc="paper.md", slug=server.reader_reports.PAPER if label == "One" else label.lower())
        subprocess.run(["git", "init", "-q", str(home / "One")], check=True)
        self.cfg = dict(roots=roots, review_dir=str(home / "review"), osos_root=str(home),
                        proposals=dict(allow=list(papers), papers=papers, dir=str(home / "copies")),
                        features=dict(inbox=True, inbox_invited=True))
        self.restart()

    def restart(self):
        self.store = server.Store(self.cfg)
        self.handler = server.make_handler(self.store, 1777, "fixture.test")

    def call(self, path=API, user=OWNER, body=None, code=200, origin="fixture.test"):
        method = "POST" if body is not None else "GET"
        data = json.dumps(body).encode() if body is not None else b""
        raw = (f"{method} {path} HTTP/1.0\r\nHost: fixture.test\r\nOrigin: https://{origin}\r\n"
               f"X-OSOS-Editor: 1\r\nContent-Type: application/json\r\nContent-Length: {len(data)}\r\n\r\n")
        h = self.handler.__new__(self.handler)
        h.rfile, h.wfile = io.BytesIO(raw.encode() + data), io.BytesIO()
        h.client_address = ("fixture", 0)
        h.user = lambda: user
        h.handle_one_request()
        header, payload = h.wfile.getvalue().split(b"\r\n\r\n", 1)
        self.assertIn(b"Cache-Control: no-store", header)
        self.assertEqual(int(header.split()[1]), code, payload[:200])
        if code == 302:
            return header
        return json.loads(payload)

    def seed(self, rows, fid=FID):
        path = self.store.threads.legacy(fid)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(t) + "\n" for t in rows))

    def test_switches(self):
        cfg = json.loads((ROOT / "editor/config.json").read_text())
        self.assertEqual(set(cfg["features"]), set(features.NAMES))
        self.assertTrue(cfg["features"]["inbox"] and cfg["features"]["inbox_invited"])
        self.assertFalse(cfg["features"]["inbox_decisions"])
        # Exercise the closed rollout explicitly, independent of the live pilot.
        cfg["features"].update(inbox=False, inbox_invited=False)
        self.assertFalse(cfg["proposals"]["wlf_text"])
        self.assertFalse(json.loads((ROOT / "say/join.json").read_text())["enabled"])
        chip = yaml.safe_load((ROOT / "site/chipin.yml").read_text())
        self.assertFalse(chip["live"] or chip["open_writing"]["live"] or chip["wlf_text"] or chip["ask_to_join"]["live"])
        self.cfg.update(features=cfg["features"], reader_reports=True, paragraph_comments=True)
        self.restart()
        self.assertEqual(self.call("/api/me")["features"], dict(cfg["features"], join=False, **{"proposals.wlf_text": False}))
        for path in (API, "/api/comments", "/api/reader-reports", "/api/reader-reports/inbox",
                     "/api/join/inbox", "/api/reader-reports/appeal"):
            self.call(path, code=404)
            self.call(path, body={}, code=404)
        self.call(API + "/read", body={}, code=404)
        self.call("/inbox/", code=404)
        self.assertFalse((self.store.review_dir / "outcomes.sqlite").exists())
        self.cfg["features"]["inbox"] = "true"
        self.call(code=404)
        self.cfg["features"]["inbox"] = True
        self.call(user=READER, code=404)
        self.assertTrue(self.call("/api/me")["inbox_available"])
        self.assertIn(b"Location: ../?inbox=1&lang=fa", self.call("/inbox/?lang=fa", code=302))
        self.call("/inbox/", user=None, code=404)
        self.call("/inbox/", user=READER, code=404)
        self.call(user=None, code=401)
        for key in ("local", "sandbox", "guest", "revoked"):
            self.call(user=dict(OWNER, **{key: True}), code=404)

    def test_wlf_and_ai(self):
        self.cfg["features"] = dict.fromkeys(features.NAMES, True)
        self.cfg["proposals"]["wlf_text"] = True
        join_requests.CONFIG.write_text('{"enabled":true}')
        self.restart()
        fid = "WLF paper/paper.md"
        self.seed([dict(uid="writer", id="c55555", kind="comment", created=WHEN, status="open")], fid)
        self.assertNotIn("WLF", json.dumps(self.call()))
        for route in ("inbox", "collab/auth", "collab/load", "collab/disk", "comments", "file",
                      "proposal", "copy", "join/inbox", "reader-reports", "reader-reports/inbox"):
            self.call("/api/" + route + "?id=W%254CF%20paper%2Fpaper.md", code=403)
        for route in ("thread", "changedecide", "changeundo", "decide", "comments", "guest",
                      "inbox/read", "save", "presence", "copy"):
            self.call("/api/" + route, body=dict(id=fid, action="decide"), code=403)
        self.store.projects["One"] = "wlf-propaganda"
        self.call(API + "?id=One%2Fpaper.md&proposal=one", code=403)
        self.assertFalse(self.store.report_author(OWNER))
        for ai in (dict(OWNER, flags={"ai": True}), dict(OWNER, ai=True), dict(OWNER, role="agent")):
            self.call(user=ai, code=404)
            for route in ("thread", "changedecide", "decide", "comments", "join/inbox", "reader-reports/inbox"):
                self.call("/api/" + route, ai, dict(id="Two/paper.md", action="decide", status="accepted", ai=False), 403)
            with self.assertRaises(server.Api):
                server.require_decider(ai)

    def test_oldest_preview_and_revocation(self):
        for i, label in enumerate(self.labels):
            rows = []
            for n in range(20):
                base = dict(uid="writer", author="Linden", created=f"2026-01-{20-n:02}T00:00:0{i}+0000", status="open")
                tid = f"proposal{n}"
                sids = [f"s{n:04}{j}" for j in range(2)]
                rows.append(dict(base, kind="change", id=tid, suggestions=sids, summary=f"Note {n}", claims=[]))
                rows.extend(dict(base, kind="suggestion", id=sid, change=tid, para=j, new_plain="Submitted")
                            for j, sid in enumerate(sids, 1))
            self.seed(rows + rows[:3], label + "/paper.md")
        with patch.object(self.store, "read", side_effect=AssertionError("opened a paper")):
            data = self.call()
            self.assertEqual(data["errors"], [])
            self.assertEqual(len(data["waiting"]), 100)
            row = data["waiting"][0]
            self.assertEqual((row["fid"], row["tid"], row["count"], row["test"]), (FID, "proposal19", 2, True))
            detail = API + "?" + urlencode(dict(id=row["fid"], proposal=row["tid"]))
            self.assertEqual(self.call(detail)["paragraphs"][1]["after"], "Submitted")
        scoped = dict(OWNER, roles=dict.fromkeys(self.labels[1:], "author"))
        self.assertEqual(self.call(API + "?count=1", scoped), {"waiting": 80})
        self.call(detail, scoped, code=404)
        self.call(detail, READER, code=404)
        self.assertEqual(self.call(user=OTHER), dict(waiting=[], yours=[], errors=[]))
        self.cfg["reviewer_hide"] = {"One": ["paper.md"]}
        self.assertEqual(self.call(user=READER)["yours"], [])
        self.assertFalse((self.store.review_dir / "outcomes.sqlite").exists())

    def test_private_note_model(self):
        from say import notes
        self.cfg["features"]["reader_reports"] = True
        self.restart()
        values = notes.validate(dict(text="Private words", ai="yes", model="Model 2.5"))
        with patch.object(notes, "scan"), patch.object(notes, "enabled", return_value={"error"}):
            code = notes.submit(join_requests.DEFAULT_PENDING, "en", "error", notes.PAPER + "#p-intro-1", values)
            data = self.call()
            self.assertEqual(data["waiting"][0]["ai_model"], "Model 2.5")
            self.assertNotIn(code, json.dumps(data))
            self.assertNotIn("Private words", json.dumps(data))
            self.assertFalse(self.call(user=READER)["waiting"])

    def test_moderation_and_failure(self):
        self.cfg["features"]["reader_reports"] = True
        self.restart()
        join_requests.CONFIG.write_text('{"enabled":true}')
        queue = join_requests.Inbox(join_requests.DEFAULT_PENDING)
        queue.submit(dict(pen="Private applicant", area="Topic", text="Not public", contact="Secret"), "paper")
        self.store.reports.scan = lambda _: False
        self.store.reports.submit("visitor", slug=server.reader_reports.PAPER, lang="en", version=1,
                                  anchor="p-intro-1", problem="Private report")
        data = self.call()
        self.assertEqual({r["kind"] for r in data["waiting"]}, {"report", "join"})
        self.assertNotRegex(json.dumps(data), "Private|Secret|Not public")
        with patch.object(self.store.reports, "pending_metadata", side_effect=OSError("/private/path")):
            self.assertEqual(self.call()["errors"], ["reports"])
            self.assertEqual(self.call(API + "?count=1"), {})
            self.assertEqual(self.call(user=READER), dict(waiting=[], yours=[], errors=[]))
        self.seed([])
        self.store.threads.legacy(FID).write_text("{")
        self.assertIn("reviews", self.call()["errors"])
        self.assertNotIn(server.reader_reports.PAPER, self.call("/api/me")["pending_reviews"])

    def test_events(self):
        private = "Private copy text"
        base = dict(uid="writer", author="Linden", created=WHEN, status="open", kind="suggestion", new=private)
        self.seed([dict(base, id="s11111"), dict(base, id="s22222")])
        self.assertEqual(len(self.call()["waiting"]), 2)
        decision = dict(id=FID, items=[dict(tid="s11111", status="accepted", reason="Clearer"),
                                       dict(tid="s22222", status="rejected", reason="Missing source")])
        with patch.object(server.review, "now", return_value=WHEN):
            self.call("/api/decide", OWNER, decision)
            self.call("/api/decide", OWNER, decision)
        with closing(sqlite3.connect(self.store.review_dir / "outcomes.sqlite")) as db:
            events = db.execute("SELECT details FROM outcomes").fetchall()
            self.assertEqual(len(events), 2)
            self.assertNotIn(private, str(events))
        self.restart()
        self.assertEqual(self.call()["waiting"], [])
        with ThreadPoolExecutor(2) as pool:
            a, b = pool.map(lambda _: self.call(user=READER)["yours"], range(2))
        self.assertEqual(a, b)
        self.assertEqual({e["reason"] for e in a}, {"Clearer", "Missing source"})
        self.assertEqual([e["read"] for e in a], [False, False])
        body = {"event": a[0]["event"]}
        for user in (OTHER, dict(READER, roots=["Two"])):
            self.call(API + "/read", user, body, 404)
        self.call(API + "/read", READER, body, 403, origin="elsewhere.test")
        for _ in range(2):
            self.assertTrue(self.call(API + "/read", READER, body)["read"])
        self.restart()
        self.assertEqual([e["read"] for e in self.call(user=READER)["yours"]], [True, False])

    def test_round_and_copy_discard(self):
        copy = dict(uid="writer", root="One", doc="paper.md", dir=str(self.home), kind="paper", created=WHEN)
        server.proposals._save(self.store.review_dir, {"Copy": copy})
        self.assertEqual(self.call(user=READER)["yours"][0]["state"], "draft")
        self.assertEqual(self.call(user=OTHER)["yours"], [])
        server.proposals._save(self.store.review_dir, {"Copy": dict(copy, change="change1")})
        base = dict(uid="writer", author="Linden", created=WHEN, status="open")
        self.seed([dict(base, kind="change", id="change1", suggestions=["s11111", "s22222"], summary="Update", claims=[]),
                   dict(base, kind="suggestion", id="s11111", change="change1", para=1, mark=None),
                   dict(base, kind="suggestion", id="s22222", change="change1", para=2, status="accepted",
                        closed=WHEN, closed_by="Finch", reason="Clearer")])
        self.assertIn("sent", {r["state"] for r in self.call(user=READER)["yours"]})
        blocked = self.home / "words"
        blocked.write_text("fixtureblocked\n")
        packet = dict(id=FID, status="rejected", reason="fixtureblocked", tids=["s11111"])
        self.call("/api/changedecide", OWNER, packet, 422)
        self.enterContext(patch.object(server.privacy_scan, "LISTS", [blocked]))
        self.call("/api/changedecide", OWNER, packet, 422)
        self.call("/api/changedecide", OWNER, dict(id=FID, status="rejected", reason="Needs a source", tids=["s11111"]))
        server.proposals._save(self.store.review_dir, {})
        self.restart()
        rows = self.call(user=READER)["yours"]
        self.assertEqual({r["reason"] for r in rows}, {"Needs a source", "Clearer"})
        self.assertEqual({r["partial"] for r in rows}, {"1/2"})
        self.assertEqual(self.call()["waiting"], [])

    def test_replies(self):
        self.cfg["features"]["paragraph_comments"] = True
        self.restart()
        self.store.privacy_warn = lambda _: False
        self.call("/api/thread", READER, dict(id=FID, action="new", tid="c11111", text="Private message"))
        pid = self.call("/api/comments?id=One%2Fpaper.md")["paragraphs"][0]["id"]
        thread = self.call("/api/comments", READER, dict(id=FID, action="create", paragraph=pid, text="Private post"))["threads"][0]
        self.assertNotIn("uid", thread)
        self.assertTrue(all(r["test"] for r in self.call()["waiting"]))
        self.call("/api/thread", OWNER, dict(id=FID, action="reply", tid="c11111", text="Private answer"))
        self.call("/api/comments", OWNER, dict(id=FID, action="reply", thread=thread["id"], text="Private answer"))
        data = self.call(user=READER)
        self.assertEqual({r["kind"] for r in data["waiting"]}, {"comment", "paragraph"})
        self.assertEqual([r["state"] for r in data["yours"]], ["reply", "reply"])
        self.assertNotIn("Private", json.dumps(data))
        self.assertEqual(self.call(user=OTHER)["yours"], [])
        self.cfg["features"]["paragraph_comments"] = False
        self.restart()
        self.assertEqual(len(self.call(user=READER)["yours"]), 1)


    @unittest.skipUnless(FIREFOX, "needs local Firefox")
    def test_phone(self):
        from PIL import Image
        src = ROOT / "editor/src"
        style = (src / "style.css").read_text() + (src / "inbox.css").read_text()
        script = inbox_script(src)
        fixture = (ROOT / "tests/inbox_fixture.js").read_text()
        for lang in ("en", "fa"):
            with self.subTest(lang=lang):
                page = self.home / f"{lang}.html"
                shot = page.with_suffix(".png")
                profile = self.home / lang
                profile.mkdir()
                page.write_text(f'<!doctype html><html lang="{lang}"><meta charset="utf-8">'
                                f'<style>{style}</style><body><script>{script}\n{fixture}</script>')
                # Some headless builds linger after writing the complete image.
                with subprocess.Popen([FIREFOX, "--no-remote", "--headless", "--profile", str(profile),
                                "--window-size", "375,812", "--screenshot", str(shot), page.as_uri()],
                               cwd=self.home, env=dict(os.environ, HOME=str(self.home),
                                   XDG_RUNTIME_DIR=str(self.home), MOZ_HEADLESS="1", MOZ_CRASHREPORTER_DISABLE="1")) as browser:
                    for _ in range(150):
                        if browser.poll() is not None or (shot.exists() and shot.read_bytes().endswith(b"IEND\xaeB\x60\x82")):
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


if __name__ == "__main__":
    unittest.main()
