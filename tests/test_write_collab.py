"""Private editor fixtures. Run python3 -B tests/test_write_collab.py."""
import json
import os
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_fp0304 as fx
import comments
import mentions
import part_maintainers
import server


class Together(unittest.TestCase):
    def setUp(self):
        f = self.fixture = fx.Loop()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.store = f.store
        self.fid = fx.FID

    def test_suggestion_reason_and_later_typing(self):
        s = self.store
        tid = "s12345"
        def marked(word):
            return "{~~Bird~>" + word + "~~}{>>s12345<<}."
        self.fixture.paper = marked("Ro")
        s.note_threads(self.fid, "Bird.", marked("Ro"), fx.SENDER)
        action = dict(action="explain", tid=tid, text="Name the species.")
        for other in (fx.OWNER, dict(fx.SENDER, ai=True)):
            with self.assertRaises(server.Api):
                s.thread_action(self.fid, other, action)
        with self.assertRaises(server.Api):
            s.thread_action(self.fid, fx.SENDER, dict(action, text="a"*501))
        s.thread_action(self.fid, fx.SENDER, action)
        self.fixture.paper = marked("Robin")
        s.note_threads(self.fid, marked("Ro"), self.fixture.paper, fx.SENDER)
        row, = s.thread_list(self.fid, self.fixture.paper)
        self.assertEqual((row["author"], row["new"], row["suggestion_reason"]),
                         ("Meadow", "Robin", action["text"]))
        self.assertNotIn(action["text"], self.fixture.paper)
        for other in (fx.SENDER, dict(fx.OWNER, ai=True)):
            with self.assertRaises(server.Api):
                s.decide_many(self.fid, other, [(tid, "accepted", None)])
        decision = [(tid, "rejected", "Species unknown.")]
        with self.assertRaises(server.Api) as error:
            s.decide_many(self.fid, fx.OWNER, decision, {tid: "{~~Bird~>Ro~~}"})
        self.assertEqual(error.exception.code, 409)
        result = s.decide_many(self.fid, fx.OWNER, decision, {tid: "{~~Bird~>Robin~~}"})
        row, = result["threads"]
        self.assertEqual(row["reason"], "Species unknown.")
        self.assertEqual(row["suggestion_reason"], action["text"])
        with self.assertRaises(server.Api):
            s.thread_action(self.fid, fx.SENDER, action)

    def test_compare_any_two_visible_saves(self):
        s = self.store
        first, middle, last = "a"*40, "b"*40, "c"*40
        docs = {first: "---\ntitle: Private\n---\n\nOne.\n\n{==Two==}{>>c12345<<}.",
                middle: "One.\n\nTwo.", last: "One.\n\nThree."}
        s.history = lambda fid, user: dict(commits=[dict(hash=h) for h in docs])
        s.vcs = lambda label, path: (path.parent, [], path.name)
        def git(*args, **kwargs):
            return SimpleNamespace(stdout=docs[args[-1].split(":")[0]], returncode=0)
        def compare(before, after, code=200):
            url = f"/api/diff?id={self.fid}&base={before}&rev={after}"
            return json.loads(self.fixture.call(fx.SENDER, url, code=code))
        with patch.object(server, "git", side_effect=git):
            self.assertEqual(compare(first, last), dict(changes=[dict(before="Two.", after="Three.")]))
            self.assertEqual(compare(last, first), dict(changes=[dict(before="Three.", after="Two.")]))
            self.assertEqual(compare(first, middle), dict(changes=[]))
            compare("d"*40, last, 404)
            compare(first, "HEAD", 404)
            docs[first] = "\n\n".join(f"Row {i}" for i in range(50))
            self.assertEqual(len(compare(first, last)["changes"]), 50)
            s.projects["One"] = "wlf-propaganda"
            compare(first, last, 403)

    def test_owners_are_current_scoped_pen_names(self):
        s = self.store
        s.cfg["part_grants"] = {"oak": {self.fid: ["Methods", "Results"]}}
        user = dict(fx.SENDER, id="oak", name="Oak", roles={"One":"reviewer"}, account="private")
        text = "## Methods\n\nHere.\n\n## Results\n\n## Results"
        with patch.object(server.accounts, "enabled", return_value=True), patch.object(
                mentions, "people", return_value=[user]):
            def owners():
                return part_maintainers.owners(s, self.fid, text)
            self.assertEqual(owners(), {})
            self.fixture.flags["part_maintainers"] = True
            self.assertEqual(owners(), {"Methods": ["Oak"]})
            for update in (dict(revoked=True), dict(ai=True), dict(blocked_papers=["One"]),
                           dict(roles={}), dict(guest=True)):
                with patch.dict(user, update):
                    self.assertEqual(owners(), {})
            s.review_papers["One"]["slug"] = "wlf-propaganda"
            self.assertEqual(owners(), {})

    def test_paragraph_move_edit_and_ambiguity(self):
        quote = "narrow channel"
        original, = comments.paragraphs("Water flows through the narrow channel.")
        thread = dict(quote=quote, paragraph=original["id"])
        def match(text):
            return comments.locate(thread, comments.paragraphs(text))
        self.assertEqual(match("New.\n\nWater flows through the narrow channel."), ("p-intro-2", "exact"))
        self.assertEqual(match("Here is a narrower channel."), ("p-intro-1", "fuzzy"))
        self.assertEqual(match("A narrow channel.\n\nAnother narrow channel."), (None, "lost"))


class Clients(unittest.TestCase):
    def test_peer_updates(self):
        node = os.getenv("NODE") or shutil.which("node")
        modules = Path(os.getenv("NODE_PATH", fx.ROOT / "editor/node_modules"))
        build = modules / ".bin/esbuild"
        if not node or not build.exists():
            self.skipTest("Needs Node and cached editor dependencies")
        code = subprocess.check_output([build, "tests/write_collab.mjs", "--bundle", "--platform=node",
                                        "--loader:.css=empty"], cwd=fx.ROOT, env=dict(os.environ, NODE_PATH=str(modules)))
        subprocess.run([node], input=code, check=True, timeout=15)

    @unittest.skipUnless(os.getenv("OSOS_WRITE_BROWSER") == "1", "Opt in to the local Playwright fixture")
    def test_browsers(self):
        subprocess.run(["python3", "-B", "tests/pw_write_collab.py"], cwd=fx.ROOT, check=True)


if __name__ == "__main__":
    unittest.main()
