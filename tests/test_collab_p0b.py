"""Offline collaboration journey. Scratch repositories and in-memory HTTP only."""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "editor"), str(ROOT / "tools")]
tmp = tempfile.TemporaryDirectory()
fixture = Path(tmp.name)
(fixture / "words").write_text("blockedfixture\n")
os.environ.update(OSOS_EDITOR_USERS=str(fixture / "users.json"), OSOS_PRIVACY_LISTS=str(fixture / "words"))
os.environ.pop("OSOS_EDITOR_DB", None)
import server
import paper_lists

FID = "Paper/sample.md"
TEXT = "# Example\n\nAlpha and beta.\n\nThe other paragraph is here.\n"
OWNER = dict(id="owner", role="author", roots=["Paper"], name="Blue Bird")
REVIEWER = dict(id="reviewer", role="reviewer", roots=["Paper"], name="Green Lake")
WORK = "/api/paper-work?paper=study"
WAIT = "/api/paper-waiting?paper=study"
PANEL = "/api/comments?id=Paper%2Fsample.md&discussion=1"


class Paper(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        home = Path(directory.name)
        self.root = home / "repo"
        self.path = self.root / "site/projects/study/sample.md"
        self.path.parent.mkdir(parents=True)
        self.path.write_text(TEXT)
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-qm", "Start")
        self.flags = dict(issue_lists=True, paragraph_comments=True, co_writers=True, public_waiting_count=True)
        self.cfg = dict(features=self.flags, review_dir=str(home / "review"),
                        roots=[dict(label="Paper", path=str(self.path.parent))],
                        proposals=dict(dir=str(home / "copies"), allow=["Paper"],
                                       papers=dict(Paper=dict(slug="study", doc="sample.md", released_version=1))))
        self.reload()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", self.root, "-c", "user.name=Fixture",
                                        "-c", "user.email=fixture@example.invalid", *args], text=True)

    def reload(self):
        self.store = server.Store(self.cfg)
        self.handler = server.make_handler(self.store, 1234, "fixture.test")

    def call(self, url, user=REVIEWER, data=None, code=200):
        body = json.dumps(data).encode() if data else b""
        method = "POST" if data else "GET"
        request = (f"{method} {url} HTTP/1.0\r\nHost: fixture.test\r\nOrigin: https://fixture.test\r\n"
                   f"X-OSOS-Editor: 1\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n").encode()
        h = self.handler.__new__(self.handler)
        h.rfile, h.wfile = io.BytesIO(request + body), io.BytesIO()
        h.client_address = ("fixture", 0)
        h.user = lambda: user
        h.handle_one_request()
        headers, payload = h.wfile.getvalue().split(b"\r\n\r\n")
        self.assertIn(b"Cache-Control: no-store", headers)
        self.assertEqual(int(headers.split()[1]), code, payload)
        return json.loads(payload)

    def test_roles(self):
        flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
        self.assertTrue(flags["issue_lists"])
        self.assertFalse(flags["paragraph_comments"])
        self.assertFalse(flags["co_writers"])
        self.assertEqual(self.call("/api/me", OWNER)["paper_work"], {FID: "study"})
        writer = dict(OWNER, id="second", roles={"Paper": "co_writer"}, role="co_writer")
        for user in [OWNER, writer]:
            self.assertEqual(self.call(WORK, user), dict(mode="shared", resume=None))
        self.assertEqual(self.call(WORK)["mode"], "copy")
        self.flags["co_writers"] = False
        for u in [writer, dict(OWNER, roles={"Paper": "reader"}), dict(OWNER, flags=dict(ai=True)),
                  dict(OWNER, revoked=True), dict(REVIEWER, roots=[]), dict(OWNER, guest=True)]:
            self.call(WORK, u, code=404)
        self.call(WORK + "-other", code=404)
        self.call(WORK, None, code=401)
        self.flags["public_waiting_count"] = False
        self.call(WAIT, None, code=404)
        self.call(WORK, OWNER)
        self.flags["public_waiting_count"] = True
        self.flags["issue_lists"] = False
        for route in [WORK, WAIT]:
            self.call(route, None, code=404)
        self.flags.update(issue_lists=True, co_writers=True)
        self.store.proposals["spaces"]["Paper"]["slug"] = "wlf-propaganda"
        for route in (WORK, WAIT):
            self.call(route.replace("study", "wlf-propaganda"), OWNER, code=404)
        self.call(PANEL, OWNER, code=403)

    def test_resume_and_projection(self):
        c = self.store.copy_start(REVIEWER)
        self.assertNotEqual(c["start"], FID)
        modified = TEXT.replace("beta", "gamma").replace("other", "privateDeclined")
        self.store.save(c["start"], modified, self.store.read(c["start"])["version"], None, REVIEWER)
        self.store.flush(c["start"])
        self.assertEqual(self.call(WORK)["resume"], {"saved": 2})
        status = self.store.copy_status(REVIEWER, c["copy"])
        sent = self.store.send_change(REVIEWER, dict(copy=c["copy"], fingerprint=status["fingerprint"],
                                                     summary="privateSummary", wording_only=True))
        self.assertEqual(self.call(WORK)["resume"]["open"], 2)
        self.assertEqual(self.call(WAIT, None), {"waiting": 0})
        self.assertIsNone(self.call(WORK, dict(REVIEWER, id="other"))["resume"])
        threads = self.store.threads.load(FID)
        a, b = threads[sent["id"]]["suggestions"]
        decision = dict(tids=[a], status="accepted")
        with self.assertRaises(server.Api):
            self.store.change_decide(FID, dict(OWNER, ai=True), decision)
        self.store.change_decide(FID, OWNER, decision)
        self.assertEqual(self.call(WAIT, None), {"waiting": 0})
        self.store.change_decide(FID, OWNER, dict(tids=[b], status="rejected", reason="privateReason"))
        self.assertEqual(self.call(WORK)["resume"], dict(open=0, accepted=1, declined=1))
        self.assertEqual(self.call(WAIT, None), {"waiting": 0})
        self.assertIn("privateReason", str(self.store.proposal_status(REVIEWER, sent["id"])))
        self.store.copy_discard(REVIEWER, c["copy"])
        self.assertEqual(self.call(WORK)["resume"]["accepted"], 1)
        people = self.root / "site/people"
        people.mkdir()
        (people / "lake.yml").write_text("display_name: Green Lake\n")
        (self.root / "site/reader-questions.yml").write_text(
            "papers: {study: {q: {paragraph: p-intro-1, en: ['Why?'], fa: [چرا؟]}}}")
        dist = self.root / "dist"
        for lang in ("en", "fa"):
            folder = dist / lang / "papers/study"
            folder.mkdir(parents=True)
            (folder / "index.html").write_text(''.join(f'<a data-tab="{k}" href="/">Tab</a>'
                for k in ("errors", "changes", "questions")) + '<div id="paper-versions"></div>')
        activity = dict(counts=dict(changes={}), life={})
        paper_lists.build(self.root, dist, "study", {"source": "sample.md"}, activity)
        self.assertEqual(activity["counts"]["changes"]["total"], 1)
        for lang, question in (("en", "Why?"), ("fa", "چرا؟")):
            html = (dist / lang / "papers/study/index.html").read_text()
            for item in (question, "Green Lake", "paper-waiting", "paper-errors", "paper-changes"):
                self.assertIn(item, html)
            for item in ("privateSummary", "privateReason", "privateDeclined", sent["id"], FID, str(self.root)):
                self.assertNotIn(item, html)

    def test_discussion(self):
        self.store.copy_start(REVIEWER)
        p = self.call(PANEL)["paragraphs"][0]
        self.call("/api/thread", OWNER, dict(id=FID, action="new", type="error", tid="c12345",
                                             quote="Alpha", text="Inline report"))
        self.store.save(FID, TEXT.replace("Alpha", "{==Alpha==}{>>c12345<<}"),
                        self.store.read(FID)["version"], None, OWNER)
        self.store.flush(FID)
        data = dict(id=FID, action="create", paragraph=p["id"], text="Quoted words", quote="beta", kind="comment")
        t = self.call("/api/comments", REVIEWER, data)["threads"][0]
        self.call("/api/comments", OWNER, dict(id=FID, action="reply", thread=t["id"], text="Owner reply"))
        self.call("/api/thread", REVIEWER, dict(id=FID, action="reply", tid="c12345", text="Reviewer reply"))
        self.call("/api/thread", REVIEWER, dict(id=FID, action="resolve", tid="c12345"), 403)
        decision = dict(id=FID, action="resolve", thread=t["id"])
        self.call("/api/comments", dict(REVIEWER, id="other"), decision, 403)
        self.call("/api/comments", REVIEWER, decision)
        self.call("/api/comments", dict(OWNER, flags=dict(ai=True)), data, 403)
        self.call("/api/comments", REVIEWER, dict(data, quote="Private copy only"), 400)
        self.call("/api/comments", OWNER, dict(data, kind="error", text="Whole paragraph", quote=p["text"]))
        self.reload()
        panel = self.call(PANEL)["threads"]
        self.assertEqual(len(panel), 3)
        self.assertEqual({t["anchor"] for t in panel}, {"p-intro-1"})
        self.assertEqual({r["text"] for t in panel for r in t["replies"]}, {"Owner reply", "Reviewer reply"})
        self.assertTrue(next(t for t in panel if t["text"] == "Quoted words")["mine"])
        report = self.call(WORK + "&list=1")["threads"][0]
        self.assertEqual(report["kind"], "error")
        self.assertNotIn("uid", str(panel))
        self.store.save(FID, TEXT, self.store.read(FID)["version"], None, OWNER)
        self.assertIsNone(self.call(WORK + "&list=1")["threads"][0]["anchor"])
        self.flags["paragraph_comments"] = False
        self.reload()
        self.call(PANEL, code=404)


class Client(unittest.TestCase):
    @unittest.skipUnless(os.getenv("FIREFOX") and os.getenv("ESBUILD"),
                         "Set FIREFOX and ESBUILD to offline executables, NODE_PATH to cached modules")
    def test_browser(self):
        self.run_browser()

    def run_browser(self, extra="", check="checkComment"):
        from PIL import Image
        import time

        src = ROOT / "editor"
        subprocess.run([os.environ["ESBUILD"], "src/main.js", "--bundle", "--minify", "--format=iife",
                        "--outfile=" + str(fixture / "app.js"), "--loader:.yml=json", "--loader:.css=css",
                        "--loader:.woff2=file", "--loader:.woff=file", "--loader:.ttf=file",
                        "--asset-names=fonts/[name]", "--public-path=./", "--log-level=warning"], check=True, cwd=src)
        html = (src / "static/index.html").read_text()
        script = (ROOT / "tests/collab_browser.js").read_text() + extra
        app = '<script src="app.js"></script>'
        for width, owner in [(375, False), (1366, True)]:
            for lang in ("en", "fa"):
                with self.subTest(width=width, lang=lang):
                    profile = fixture / f"{check}-{lang}-{width}"
                    profile.mkdir()
                    shot, page = profile.with_suffix(".png"), profile.with_suffix(".html")
                    page.write_text(html.replace(app, f"<script>const owner={json.dumps(owner)};{script}</script>"
                                                 + app + f"<script>{check}()</script>"))
                    url = page.as_uri() + f"#paper=study&lang={lang}&anchor=p-intro-2"
                    env = dict(os.environ, HOME=str(fixture), XDG_RUNTIME_DIR=str(fixture),
                               MOZ_HEADLESS="1", MOZ_CRASHREPORTER_DISABLE="1")
                    with subprocess.Popen([os.environ["FIREFOX"], "--headless", "--no-remote", "--profile", str(profile),
                                           "--window-size", f"{width},850", "--screenshot", str(shot), url],
                                          env=env, cwd=fixture, stderr=subprocess.DEVNULL) as browser:
                        for _ in range(150):
                            if browser.poll() is not None or (shot.exists() and shot.read_bytes().endswith(b"IEND\xaeB`\x82")):
                                break
                            time.sleep(.1)
                        if browser.poll() is None:
                            browser.terminate()
                            try:
                                browser.wait(timeout=1)
                            except subprocess.TimeoutExpired:
                                browser.kill()
                    with Image.open(shot) as im:
                        self.assertEqual(im.getpixel((2, 2))[:3], (0, 255, 0))

    def test_client(self):
        node = os.environ.get("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Set NODE for client fixtures")
        subprocess.run([node, "tests/collab_p0b.mjs"], cwd=ROOT, check=True)


if __name__ == "__main__":
    unittest.main()
