"""Offline, using a scratch private Git history and in-memory HTTP."""
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "editor"))
import server
import comments
import review
import papers

TEXT = "Water flows through the narrow channel into the river."
FID = "Paper/sample.md"


class Anchors(unittest.TestCase):
    def test_renderer(self):
        md = "---\ntitle: Sample\n---\n# Sample\n\nIntro\n\n## 2. Flow\n\n- list\n\n> quote\n\n### Topic\n\n[1] ref\n\n" + TEXT
        rows = comments.paragraphs(md)
        self.assertEqual([r["anchor"] for r in rows], re.findall('<p id="(p-.*?)"', papers.manuscript(md)))
        self.assertEqual(rows, comments.paragraphs(md.replace("Water", "{~~Water~>Oil~~}{>>s12345<<}")))

    def test_moves(self):
        t = dict(quote=TEXT, paragraph=comments.paragraphs(TEXT)[0]["id"])
        for md, expected in [
            ("Earlier.\n\n" + TEXT, ("p-intro-2", "exact")),
            (TEXT.replace("narrow ", "narrow\n\n"), ("p-intro-1", "exact")),
            ("Merged. " + TEXT + " More.", ("p-intro-1", "exact")),
            (TEXT.replace("narrow", "wider"), ("p-intro-1", "fuzzy")),
            ("Unrelated data.", (None, "lost")),
            ("Earlier.\n\n" + TEXT + "\n\n" + TEXT, (None, "lost")),
        ]:
            with self.subTest(md=md):
                self.assertEqual(comments.locate(t, comments.paragraphs(md)), expected)
        t["quote"] = "into the river."
        self.assertEqual(comments.locate(t, comments.paragraphs(TEXT.replace("into", "\n\ninto"))), ("p-intro-2", "exact"))


class HTTP(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root = Path(d.name).resolve()
        self.source = root / "sample.md"
        self.source.write_text(TEXT)
        s = self.store = server.Store.__new__(server.Store)
        s.lock = server.SAVE_LOCK
        s.threads = review.Threads(root / "private")
        s.projects, s.copies, s.cfg, s.blind, s.review_papers = {}, {}, {}, set(), {}
        s.privacy_warn = lambda text: "blocked" in text
        s.paragraph_comments = True
        s.roots = {"Paper": root}
        s.paper_labels = {"Paper"}
        s.review_papers = {"Paper": {}}
        self.space = dict(kind="paper", main=root, doc="sample.md", docs=["sample.md"], slug="sample")
        s.proposals = dict(spaces={"Paper": self.space})
        self.user = dict(id="test", name="Blue Lake", roots=["Paper"], role="reviewer")
        self.handler = server.make_handler(s, 8123, "test.invalid")
        self.handler.user = lambda handler: self.user
        self.new = dict(action="create", paragraph=comments.paragraphs(TEXT)[0]["id"], text="Which river?")

    def call(self, data=None, code=200, counts=False, header=True):
        reply = io.BytesIO()
        payload = json.dumps(dict(data, id=FID)).encode() if data else b""
        method = "POST" if data else "GET"
        query = "" if data else "?paper=sample" if counts else "?id=Paper%2Fsample.md"
        h = "X-OSOS-Editor: 1\r\n" if header else ""
        raw = (f"{method} /api/comments{query} HTTP/1.0\r\nHost: test.invalid\r\nOrigin: https://test.invalid\r\nContent-Type: application/json\r\n{h}"
               f"Content-Length: {len(payload)}\r\n\r\n").encode() + payload

        class Request:
            def makefile(self, *args):
                return io.BytesIO(raw)

            def sendall(self, data):
                reply.write(data)

        self.handler(Request(), ("127.0.0.1", 1), None)
        head, body = reply.getvalue().split(b"\r\n\r\n", 1)
        self.assertIn(b"Cache-Control: no-store", head)
        self.assertEqual(int(head.split()[1]), code, body)
        return json.loads(body)

    def test_permissions(self):
        self.call(self.new, 403, header=False)
        self.call(dict(self.new, text="blocked"), 400)
        self.call(dict(self.new, author="Fake"), 400)  # SEC-OPEN: identity comes from the account only
        self.call(dict(self.new, quote="invented"), 400)
        self.store.paragraph_comments = False
        self.call(self.new, 404)
        self.store.paragraph_comments = True
        self.space["slug"] = "wlf-example"
        self.call(self.new, 403)
        self.space["slug"] = "sample"
        self.store.cfg["reviewer_hide"] = {"Paper": ["*.md"]}
        self.call(self.new, 403)
        self.store.cfg.clear()
        for change in [dict(roots=["Elsewhere"]), dict(guest=True), dict(sandbox=True), dict(role="agent"), dict(id="local")]:
            original = self.user
            self.user = dict(original, **change)
            self.call(self.new, 403)
            self.call(code=403, counts=True)
            self.user = original
        self.user = None
        self.call(code=401, counts=True)
        self.call(self.new, 401)

    def test_thread(self):
        t = self.call(self.new)["threads"][0]
        self.assertEqual(t["author"], "Blue Lake")
        self.assertEqual(self.call(counts=True), {"counts": {"p-intro-1": 1}})
        self.assertEqual(self.source.read_text(), TEXT)
        self.source.write_text("Intro.\n\n" + TEXT)
        self.call(self.new, 409)
        self.assertEqual(self.call(counts=True), {"counts": {"p-intro-2": 1}})
        self.call(dict(action="reply", thread=t["id"], text="More detail"))
        decision = dict(action="resolve", thread=t["id"])
        self.assertNotIn("uid", t)
        self.assertTrue(t["mine"])
        self.user["id"] = "same-pen-different-account"
        self.assertFalse(self.call()["threads"][0]["mine"])
        self.call(decision, 403)
        self.user.update(role="author", name="Paper Author")
        self.call(decision)
        self.assertEqual(self.call(counts=True), {"counts": {}})
        self.source.write_text("Deleted.")
        lost = self.call(dict(decision, action="reopen"))["threads"][0]
        self.assertEqual(lost["match"], "lost")
        self.assertEqual(lost["replies"][0]["author"], "Blue Lake")
        base = self.store.threads.base
        files = list(base.rglob("*.json"))
        self.assertEqual(len(files), 1)
        self.assertEqual(subprocess.check_output(["git", "-C", base, "rev-list", "--count", "HEAD"]).strip(), b"4")
        self.assertEqual(json.loads(files[0].read_text())["paragraph"], t["paragraph"])

    def test_opener_can_resolve_only_their_own_open_thread(self):
        t = self.call(self.new)["threads"][0]
        decision = dict(action="resolve", thread=t["id"])
        self.user.update(id="other")
        self.call(dict(action="reply", thread=t["id"], text="I have an answer"))
        self.call(dict(decision, uid="other", mine=True), 400)  # SEC-OPEN: forged identity is refused
        self.call(decision, 403)
        self.user.update(id="test", name="New pen")
        closed = self.call(decision)["threads"][0]
        self.assertEqual(closed["state"], "resolved")
        self.assertEqual(closed["decision"]["author"], "New pen")
        self.call(decision, 409)
        self.call(dict(decision, action="reopen"), 403)
        self.assertEqual(self.call(counts=True), {"counts": {}})
        path = next(self.store.threads.base.rglob("*.json"))
        legacy = json.loads(path.read_text())
        legacy.pop("uid")
        legacy["state"] = "open"
        path.write_text(json.dumps(legacy))
        self.call(decision, 403)


if __name__ == "__main__":
    unittest.main()
