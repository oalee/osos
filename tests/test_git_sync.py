"""Private copy intake. Run with python3 -B tests/test_git_sync.py."""
from contextlib import nullcontext
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT.parent / "osos-scratch-gitsync"
sys.path.insert(0, str(ROOT / "editor"))
import server
import git_sync as sync

USER = dict(id="member", account="sky", name="Sky", roles={"River": "reviewer"})
AUTHOR = "Sky <sky@users.osos.invalid>"
BASE, ONE, TIP = [c * 40 for c in "abc"]
EXTERNAL = "https://git.example.org/sky/river.git"
START = "River\n\nWater\n"
FIRST = "Stream\n\nWater\n"
LAST = "Brook\n\nWater\n"


class Copy(unittest.TestCase):
    def setUp(self):
        self.row = dict(uid="member", slug="river", repo="/fixture/copy.git", base=BASE)
        self.copy = dict(uid="member", id="abc123", slug="river", root="River", kind="paper",
                         dir="/fixture/abc123", root_path="/fixture/released/river", doc="river.md", base="local")
        self.space = dict(label="River", slug="river", kind="paper", main=Path("/fixture/main"),
                          path=Path("/fixture/mirror"), doc="river.md", docs=["river.md"], released_version=2)
        self.store = Mock(cfg=dict(features=dict(git_sync=True), forge_host="git.example.test",
                                   git_copies={"abc123": self.row}), projects={}, blind=set(), private=set(),
                          roots={"River": self.space["main"]},
                          proposals=dict(dir=Path("/fixture"), spaces={"River": self.space}))
        self.store.my_copy.return_value = ("Sky copy", self.copy)
        self.store.resolve.return_value = (None, None, Path(self.copy["dir"]) / "river.md")
        self.store.document.return_value = START
        self.store.save.return_value = dict(version="saved")
        self.store.thread_list.return_value = []
        self.enterContext(patch.object(sync.proposals, "locked", return_value=nullcontext()))
        self.enterContext(patch.object(sync.copy_update, "read_revision", return_value=START))
        self.release = self.enterContext(patch.object(sync.proposals, "released_text", return_value="Lake\n\nWater\n"))
        self.git_command = sync.forge.git
        self.git = self.enterContext(patch.object(sync.forge, "git", side_effect=self.read))
        self.author = AUTHOR

    def read(self, repo, cmd, *args):
        rev = args[-1]
        if cmd == "rev-parse":
            return "true\n" if rev == "--is-bare-repository" else TIP + "\n"
        if cmd == "ls-tree":
            return f"100644 blob {ONE}\tpaper.md\n"
        if cmd == "cat-file":
            if args[0] == "blob":
                return {BASE: START, ONE: FIRST, TIP: LAST}[rev.split(":")[0]]
            if args[0] == "-t":
                return "commit\n"
            who = self.author if rev == ONE else AUTHOR
            parent = BASE if rev == ONE else ONE
            return f"tree {TIP}\nparent {parent}\nauthor {who} 1 +0000\ncommitter {who} 1 +0000\n\nPrivate\n"
        self.assertEqual(cmd, "diff")
        return "diff --git a/paper.md b/paper.md\n--- a/paper.md\n+++ b/paper.md\n@@ -1 +1 @@\n-River\n+Stream\n"

    def run_sync(self, **kw):
        data = dict(label="Sky copy", version="last", source="copy")
        return sync.sync(self.store, USER, data | kw, server.SAVE_LOCK, server.Api)

    def test_preview_conflict_then_only_private_save(self):
        plan = self.run_sync()
        self.assertEqual(plan["count"], 2)
        self.assertEqual(plan["both"], [dict(n=1, mine="Brook", paper="Lake")])
        self.store.save.assert_not_called()
        result = self.run_sync(preview=plan["preview"])
        self.assertEqual(result["text"], LAST)
        self.store.save.assert_called_once_with("Sky copy/river.md", LAST, "last", None, USER)
        self.store.send_change.assert_not_called()
        self.store.change_decide.assert_not_called()

    def test_off_wrong_owner_wlf_and_private(self):
        self.assertFalse(json.loads((ROOT / "editor/config.json").read_text())["features"]["git_sync"])
        for target, key, value in [(self.store.cfg["features"], "git_sync", 1),
                                    (self.row, "uid", "other"), (self.space, "wlf_text", True),
                                    (self.space, "main", Path("/fixture/wlf")),
                                    (self.copy, "kind", "plain"), (self.copy, "uid", "other")]:
            with patch.dict(target, {key: value}), self.assertRaises(server.Api):
                self.run_sync()
        self.store.private.add("River")
        with self.assertRaises(server.Api):
            self.run_sync()
        self.git.assert_not_called()

    def test_external_only_verified(self):
        with self.assertRaises(server.Api):
            self.run_sync(source="external")
        self.row["verified_external"] = dict(repo="/fixture/verified.git", url=EXTERNAL)
        info = sync.binding(self.store, USER, self.copy)[2]
        self.assertEqual(info, dict(url="https://git.example.test/sky/river.git", author=AUTHOR, external=True))
        self.run_sync(source=EXTERNAL, repo="/ignored")
        self.assertTrue(all(call.args[0] == Path("/fixture/verified.git") for call in self.git.call_args_list))

    def test_stale_release_and_concurrent_edit(self):
        preview = self.run_sync()["preview"]
        self.release.return_value = START
        with self.assertRaises(server.Api):
            self.run_sync(preview=preview)
        self.store.document.return_value = "Different\n"
        with self.assertRaises(server.Api):
            self.run_sync()
        self.store.save.assert_not_called()

    def test_panel(self):
        node = os.environ.get("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Node required for the copy panel")
        subprocess.run([node, ROOT / "tests/git_sync.mjs"], check=True)

    def test_wrong_remote_or_changed_tree(self):
        self.row["verified_external"] = dict(repo="/fixture/verified.git", url=EXTERNAL)
        with self.assertRaises(server.Api):
            self.run_sync(source=EXTERNAL.replace("sky", "other"))
        self.git.assert_not_called()
        self.git.side_effect = lambda repo, cmd, *args: (
            f"120000 blob {ONE}\tpaper.md\n" if cmd == "ls-tree" and args[0] == ONE
            else self.read(repo, cmd, *args))
        with self.assertRaises(server.Api):
            self.run_sync()
        self.store.save.assert_not_called()

    def test_object_limits_and_deadline(self):
        for command, output in [("blob", "x" * (sync.patch_mail.LIMIT + 1)), ("-t", "tag\n")]:
            def fake(repo, cmd, *args):
                if cmd == "cat-file" and args[0] == command:
                    return output
                return self.read(repo, cmd, *args)
            self.git.side_effect = fake
            with self.assertRaises(server.Api):
                self.run_sync()
        self.git.side_effect = self.read
        with patch.object(sync.time, "monotonic", side_effect=[0, 0, 16]), self.assertRaises(server.Api):
            self.run_sync()
        self.store.save.assert_not_called()

    def test_no_transport_or_inherited_environment(self):
        with patch.object(sync.forge.subprocess, "Popen", side_effect=ValueError) as proc:
            with self.assertRaises(ValueError):
                self.git_command("/fixture", "ls-tree", BASE)
        self.assertEqual(proc.call_args.kwargs["env"]["GIT_ALLOW_PROTOCOL"], "")
        self.assertNotIn("HOME", proc.call_args.kwargs["env"])
        self.assertFalse(proc.call_args.kwargs.get("shell"))

    def test_intermediate_identity(self):
        self.author = "Someone <someone@example.test>"
        with self.assertRaises(server.Api):
            self.run_sync()
        self.store.save.assert_not_called()


@unittest.skipUnless(SCRATCH.is_dir() and os.access(SCRATCH, os.W_OK), "requires writable GIT-SYNC sibling")
class Bare(unittest.TestCase):
    def test_local_bare_and_verified_mirror(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as path:
            env = dict(PATH="/usr/bin:/bin", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                       GIT_AUTHOR_NAME="Sky", GIT_AUTHOR_EMAIL="sky@users.osos.invalid",
                       GIT_COMMITTER_NAME="Sky", GIT_COMMITTER_EMAIL="sky@users.osos.invalid")

            def git(*args, data=""):
                return subprocess.check_output(["git", *args], cwd=path, input=data, text=True, env=env).strip()

            git("init", "--bare", "-b", "main")
            def commit(text, parent=None, name="paper.md"):
                blob = git("hash-object", "-w", "--stdin", data=text)
                tree = git("mktree", data=f"100644 blob {blob}\t{name}\n")
                oid = git("commit-tree", tree, *(["-p", parent] if parent else []),
                          "-m", "Fixture\n\nAI draft, not reviewed by a person.")
                git("update-ref", "refs/heads/main", oid)
                return oid

            base = commit(START)
            row = dict(repo=path, base=base, verified_external=dict(repo=path, url=EXTERNAL))
            self.assertEqual(sync.incoming(row, "copy", AUTHOR), (START, [], base))
            tip = commit(LAST, commit(FIRST, base))
            for source in ("copy", EXTERNAL):
                self.assertEqual(sync.incoming(row, source, AUTHOR), (START, [FIRST, LAST], tip))
            self.assertEqual(git("rev-parse", "main"), tip)
            commit("Extra", tip, "other.md")
            with self.assertRaises(ValueError):
                sync.incoming(row, "copy", AUTHOR)


if __name__ == "__main__":
    unittest.main()
