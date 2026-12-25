"""Offline Git and author fixtures. No server, personal configuration or image required."""
import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(tempfile.gettempdir()) / "osos-latex-write-tests"
sys.path.insert(0, str(ROOT / "editor"))
LABEL = "River study"
FID = LABEL + "/main.tex"
PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="


def fixture(work):
    for k in list(os.environ):
        if k.startswith(("OSOS_", "GIT_")):
            del os.environ[k]
    words = work / "words"
    words.write_text("fixtureblocked\n")
    os.environ.update(OSOS_EDITOR_USERS=str(work / "users.json"), OSOS_EDITOR_FORCE_REMOTE="1",
                      OSOS_PRIVACY_LISTS=str(words), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                      GIT_AUTHOR_NAME="Mira Chen", GIT_AUTHOR_EMAIL="fixture@example.invalid",
                      GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid")
    import server
    server.auth.USERS = work / "users.json"
    server.privacy_scan.LISTS = [words]  # module stays loaded across isolated fixtures
    repo = work / "paper"
    shutil.copytree(ROOT / "tests/latex_paper", repo)
    for args in (["init", "-qb", "main"], ["add", "."], ["commit", "-qm", "Start river study"]):
        subprocess.run(["git", *args], cwd=repo, check=True)
    return server.Store(dict(osos_root=str(repo), features=dict(latex_write=True),
                             roots=[dict(label=LABEL, path=str(repo), latex_main="main.tex")],
                             review_dir=str(work / "review"), collab_start=False))


def author(name):
    import auth
    return auth.redeem(auth.create(name, "author", [LABEL], start=FID)[1])


class Paper(unittest.TestCase):
    def setUp(self):
        saved = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(saved)))
        SCRATCH.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=SCRATCH)
        self.addCleanup(tmp.cleanup)
        self.s = fixture(Path(tmp.name))
        import server
        self.api = server.Api
        self.tex = server.latex_write
        self.user = author("Alex Reed")[0]
        self.root = self.s.roots[LABEL]

    def request(self, action, **data):
        return self.tex.request(self.s, self.user, dict(action=action, id=FID, **data), self.api)

    def test_isolation(self):
        # Live: LaTeX writing is on only for the synthetic sample project; the private study is never a LaTeX root.
        live = json.loads((ROOT / "editor/config.json").read_text())
        tex_roots = [r["label"] for r in live["roots"] if r.get("latex_main")]
        self.assertEqual(tex_roots, ["LaTeX sample"] if live["features"].get("latex_write") else tex_roots)
        self.assertFalse(any("WLF" in label for label in tex_roots))
        for change in (dict(roots=[]), dict(role="reviewer"), dict(ai=True), dict(guest=True)):
            with self.assertRaises(self.api):
                self.s.read(FID, user=dict(self.user, **change))
        self.s.cfg["features"]["latex_write"] = False
        for action in ("tree", "add", "compile", "sync", "pdf", "rename", "upload"):
            with self.assertRaises(self.api):
                self.request(action)
        with self.assertRaises(self.api):
            self.s.collab_load(FID)
        self.assertFalse(self.s.list(self.user))
        self.s.cfg["features"]["latex_write"] = True
        self.s.projects[LABEL] = "WLF paper"
        self.assertFalse(self.s.list(self.user))
        with self.assertRaises(self.api):
            self.request("compile")
        with self.assertRaises(self.api):
            self.s.collab_load(FID)

    def test_files(self):
        self.assertEqual(len(self.s.list(self.user)), 4)
        (self.root / "escape").symlink_to(self.root.parent)
        for name in ("../secrets.tex", ".git/a.tex", "escape/test.tex", "main.tex", "WLF.tex",
                     "02_ptc.tex", "wlf-data.tex", "/a.tex", "a.py", "-x.tex", "a//b.tex", "a\\b.tex"):
            with self.assertRaises(self.api, msg=name):
                self.request("add", name=name)
        self.request("add", name="sections/draft.tex")
        self.request("rename", old="sections/draft.tex", name="sections/test.tex")
        self.request("add", name="format.cls")
        self.request("upload", name="figures/flow.png", data=PNG)
        self.assertEqual((self.root / "figures/flow.png").read_bytes(), base64.b64decode(PNG))
        with self.assertRaises(self.api):
            self.request("upload", name="a.jpg", data=PNG)
        tree = self.request("tree")
        self.assertIn("figures/flow.png", tree["files"])
        self.assertIn("sections/test.tex", tree["files"])
        self.assertNotIn("sections/draft.tex", tree["files"])
        self.assertEqual(subprocess.check_output(["git", "status", "--porcelain"], cwd=self.root), b"?? escape\n")

    def test_review(self):
        f = LABEL + "/sections/results.tex"
        before = self.s.read(f, user=self.user)
        def post(action, **kw):
            return self.s.thread_action(f, self.user, dict(action=action, tid="c12345", **kw))["threads"][0]
        quote = "middle crossing"
        start = before["text"].index(quote)
        t = post("new", text="Which crossing?", quote=quote, startAt=start)
        self.assertTrue(t["revision"])
        self.assertEqual(before["text"], self.s.read(f)["text"])
        self.s.save(f, "Extra\n" + before["text"], before["version"], None, self.user)
        self.assertEqual(post("reply", text="The second.")["startAt"], start + 6)
        self.assertEqual(post("resolve")["status"], "resolved")
        self.request("rename", old="sections/results.tex", name="new.tex")
        self.assertEqual(len(self.s.threads.load(LABEL + "/new.tex")["c12345"]["messages"]), 2)
        self.assertFalse(self.s.threads.load(f))
        new = LABEL + "/new.tex"
        commits = self.s.history(new, self.user)["commits"]
        first, last = commits[-1]["hash"], commits[0]["hash"]
        self.assertEqual(self.s.read(new, first, self.user)["text"], before["text"])
        self.assertEqual(self.s.compare(new, first, last, self.user)["changes"][0]["after"], "Extra")
        self.assertEqual(self.s.blame(new, self.user)["paragraphs"][1]["author"], "Mira Chen")

    def test_save(self):
        f = self.s.collab_load(FID)
        self.s.collab_write(FID, f["text"]+"\n% mean_speed\n", f["version"], f["text"], [self.user["id"]])
        history = self.s.history(FID, self.user)["commits"]
        self.assertEqual(len(history), 2)
        diff = self.s.compare(FID, history[1]["hash"], history[0]["hash"], self.user)
        self.assertEqual(diff["changes"][-1]["after"], "% mean_speed")
        self.assertEqual(self.s.blame(FID, self.user)["paragraphs"][-1]["author"], "Alex Reed")

    def test_aliases_and_lost_anchor(self):
        (self.root / "other").mkdir()
        (self.root / "other/.git").mkdir()
        (self.root / "other/hidden.tex").write_text("private")
        (self.root / "linked.tex").symlink_to(self.root / "main.tex")
        for path in ["other/hidden.tex", "linked.tex"]:
            self.assertNotIn(path, self.request("tree")["files"])
            with self.assertRaises(self.api):
                self.s.collab_load(LABEL + "/" + path)
        text = "One shared sentence. Two shared examples."
        data = dict(startAt=4, quote="shared")
        t = dict(quote="shared", **self.tex.anchor(text, data, None, self.api))
        self.assertEqual(self.tex.locate(t, text), 4)
        self.assertIsNone(self.tex.locate(t, "shared and shared"))
        self.assertIsNone(self.tex.locate(t, "gone"))

    def test_queue(self):
        c = self.tex.tex_compile
        from concurrent.futures import Future
        shared = Future()
        shared.set_result("already running")
        with patch.dict(c._JOBS, {i: shared for i in range(c.WORKERS + 4)}):
            self.assertEqual(c.queued(0, self.fail), "already running")
            with self.assertRaises(c.Unavailable):
                c.queued("next", self.fail)
        def fail():
            raise c.Unavailable()
        with self.assertRaises(c.Unavailable):
            c.queued("failing", fail)
        self.assertEqual(c.queued("retry", lambda: 1), 1)

    def test_concurrent_authors(self):
        peer = author("Mira Chen")[0]
        f = self.s.collab_load(FID)
        self.s.collab_write(FID, f["text"]+"% revised together", f["version"], f["text"],
                            [peer["id"], self.user["id"]])
        row = self.s.blame(FID, self.user)["paragraphs"][-1]
        self.assertIn("Mira Chen", row["author"])
        self.assertIn("Alex Reed", row["author"])
        self.assertEqual(self.s.history(FID, self.user)["commits"][0]["author"], row["author"])
        import time
        self.s.tex_writers[LABEL + "/refs.bib"] = {peer["id"]: time.monotonic()}
        with self.assertRaises(self.api):
            self.request("rename", old="refs.bib", name="sources.bib")

    def test_build(self):
        c = self.tex.tex_compile
        def build(folder, files, main):
            folder.mkdir(parents=True)
            result = dict(hash=folder.name)
            (folder / "result.json").write_text(json.dumps(result))
            (folder / "paper.pdf").write_bytes(b"%PDF")
            return result
        with patch.object(c, "_build", side_effect=build) as run:
            a = self.request("compile")
            self.assertEqual(self.request("compile"), a)
            self.assertEqual(run.call_count, 1)
            self.assertEqual(self.request("pdf", **a), b"%PDF")
            self.request("add", name="new.bib")
            with self.assertRaises(self.api):
                self.request("pdf", **a)
            with self.assertRaises(self.api):
                self.request("sync", **a, file="main.tex", line=1)
            self.assertNotEqual(self.request("compile"), a)
        error = c.diagnostic("./a.tex:12: Undefined control sequence.", "main.tex", ["a.tex"])
        self.assertEqual((error["file"], error["line"]), ("a.tex", 12))
        with patch.object(c.subprocess, "run") as call:
            call.return_value.returncode = 0
            c.container(self.root, ["test"])
            args = call.call_args.args[0]
            for option, value in (("--network", "none"), ("--memory", "1g")):
                self.assertEqual(args[args.index(option)+1], value)
            self.assertIn("--read-only", args)
            self.assertIn("osos-tex", args)
            self.assertIn("-no-shell-escape", c._SCRIPT)
            self.assertEqual(call.call_args.kwargs["timeout"], 60)


if __name__ == "__main__":
    unittest.main()
