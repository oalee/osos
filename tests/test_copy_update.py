"""FP-06 offline acceptance. Synthetic sessions and manuscripts, no editor process."""
from contextlib import ExitStack, nullcontext
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "editor"))
import server
import copy_update as update
import proposals


def merge3(*texts):
    # Exercise Store.merge3 and git merge-file without a disk fixture on Linux.
    if not hasattr(os, "memfd_create"):
        return server.Store.merge3(None, *texts)
    with ExitStack() as stack:
        def file_for(name):
            fd = os.memfd_create(name)
            stack.callback(os.close, fd)
            return Path(f"/proc/{os.getpid()}/fd/{fd}")

        directory = {name: file_for(name) for name in ("mine", "base", "disk")}
        class Folder:
            def __truediv__(self, name):
                return directory[name]

        with patch.object(server.tempfile, "TemporaryDirectory", return_value=nullcontext(Folder())), \
                patch.object(server, "Path", side_effect=lambda folder: folder):
            return server.Store.merge3(None, *texts)


class Paragraphs(unittest.TestCase):
    def test_controls(self):
        node = os.environ.get("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Node required for the chooser")
        subprocess.run([node, str(ROOT / "tests/copy_update.mjs")], check=True)

    def test_adjacent_edits_and_markup(self):
        plan = update.Plan("A\n\nB\n", "**A**\n\nB\n", "A\n\n[ب](https://example.test/)\n")
        self.assertEqual([len(plan.report[k]) for k in ("paper", "mine", "both")], [1, 1, 0])
        self.assertEqual(plan.finish([], merge3), "**A**\n\n[ب](https://example.test/)\n")
        self.assertEqual(update.Plan("A\n\nB", "A  \n\nB", "A\n\nC").finish([], merge3), "A  \n\nC")

    def test_release_pin_and_raw_revision(self):
        sp = dict(main=Path("/fixture"), label="Paper", doc="doc.md", slug="paper", released_version=3)
        with patch.object(proposals, "_git") as git:
            git.return_value = subprocess.CompletedProcess([], 0, stdout="Released\n")
            self.assertEqual(proposals.released_text(sp), "Released\n")
            git.assert_called_once_with(sp["main"], "show", "refs/tags/paper/paper/v3:./doc.md", check=False)
            git.return_value = subprocess.CompletedProcess([], 1)
            with self.assertRaises(proposals.Refused):
                proposals.released_text(sp)
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout=b"raw\r\n")):
            self.assertEqual(update.read_revision(dict(dir="/fixture", doc="doc.md"), "save"), "raw\r\n")

    def test_add_remove_and_same_edit(self):
        plan = update.Plan("A\n\nB\n\nC", "A\n\nC", "A\n\nB\n\nC\n\nD")
        self.assertEqual(plan.finish([], merge3), "A\n\nC\n\nD")
        self.assertEqual(update.Plan("A", "B", "B").finish([], merge3), "B")

    def test_delete_edit_and_multiline(self):
        plan = update.Plan("A\n\nB\nC", "A", "A\n\nB\nD")
        self.assertEqual(plan.finish(["mine"], merge3), "A")
        self.assertEqual(plan.finish(["paper"], merge3), "A\n\nB\nD")
        plan = update.Plan("A\nB\nC", "A1\nB\nC", "A\nB\nC2")
        self.assertEqual(len(plan.report["both"]), 1)
        self.assertEqual(plan.finish([{"text": "A1\nB\nC2"}], merge3), "A1\nB\nC2")

    def test_multiple_choices(self):
        plan = update.Plan("A\n\nB", "C\n\nD", "E\n\nF")
        self.assertEqual(plan.finish(["paper", "mine"], merge3), "E\n\nD")
        for bad in (None, {}, ["mine"], ["mine", "both"], ["mine", {"text": "a\n\nb"}]):
            with self.assertRaises(ValueError):
                plan.finish(bad, merge3)

    def test_moves_and_git_conflicts_are_never_saved(self):
        base, mine, moved = "A\n\nB\n\nC\n", "A\n\nB2\n\nC\n", "B\n\nA\n\nC\n"
        for x, y in ((mine, moved), (moved, mine)):
            with self.assertRaises(update.Unmatched):
                update.Plan(base, x, y)
        with self.assertRaises(update.Unmatched):
            update.Plan("A", "B", "C").finish(["paper"], lambda *args: ("<<<<<<<", 1))


USER = dict(id="owner", name="Sparrow", role="reviewer", roots=["Paper"])
LABEL = "Copy by Sparrow"


class Routes(unittest.TestCase):
    """Use real handlers, authorization, save/version checks and merge. Fake disk and Git history."""
    def setUp(self):
        s = self.store = server.Store.__new__(server.Store)
        s.cfg = {"features": dict.fromkeys(server.features.NAMES, True)}
        s.projects, s.copies, s.pending, s.known = {}, {}, {}, {}
        s.lock = server.SAVE_LOCK
        s.threads = type("Threads", (), {"load": staticmethod(lambda fid: {})})()   # no comment threads in the fixture
        s.review_dir = Path("/fixture/review")
        s.paper_labels, s.review_papers = {"Paper"}, {}
        root = Path("/fixture/copy")
        s.roots = {"Paper": Path("/fixture/paper"), LABEL: root}
        self.sp = dict(kind="paper", label="Paper", slug="paper", doc="doc.md", docs=["doc.md"],
                       main=s.roots["Paper"], path=Path("/fixture/mirror"), released_version=2)
        s.proposals = dict(spaces={"Paper": self.sp})
        self.c = dict(id="one", root="Paper", uid=USER["id"], kind="paper", slug="paper", doc="doc.md",
                      dir=str(root), root_path=str(self.sp["path"]), base="base", base_version=1, branch="copy")
        s.copies[LABEL] = self.c
        self.original = self.text = "My first  \r\n\r\nB\r\n\r\nمال من\r\n"
        self.paper = "A\n\nNew second\n\nPaper wording\n"
        self.history = {"base": "A\n\nB\n\nC\n", "start": self.text}
        self.head = "start"

        def flush(fid=None, **kwargs):
            if s.pending:
                self.head = str(len(self.history))
                self.history[self.head] = self.text
                s.pending.clear()
                return {"hash": self.head}

        def saved(c, text):
            if self.history[self.head] != text:
                raise proposals.Refused("Changed", 409)
            return self.head

        def mirror(sp, *, released):
            self.assertTrue(released)
            self.history["release"] = self.paper
            return "release"

        def registry(rd, label, **changes):
            self.assertEqual(label, LABEL)
            self.c.update(changes)
            return self.c

        s.flush, s.merge3 = flush, merge3
        s.nm = lambda *args: USER["name"]
        s.top = lambda label: root
        s.document = lambda fid, path: self.text
        s.write_document = lambda fid, path, old, text: setattr(self, "text", text)
        s.thread_list = lambda *args: []
        s._copy_units = lambda *args: ([], [])
        self.enterContext(patch.object(Path, "is_dir", return_value=True))
        self.enterContext(patch.object(Path, "is_file", return_value=True))
        self.enterContext(patch.object(server.accounts, "DB", None))
        self.enterContext(patch.object(server.auth, "user_for_cookie", return_value=None))
        self.enterContext(patch.multiple(proposals, load=lambda rd: {LABEL: self.c}, locked=lambda rd: nullcontext(),
                                         update_entry=registry, mirror_sync=mirror, released_text=lambda sp: self.paper))
        self.enterContext(patch.multiple(update, read_revision=lambda c, rev: self.history[rev], saved_revision=saved))
        self.handler = server.make_handler(s, 1777, "fixture.test")

    def call(self, action, code=200, user=USER, **kwargs):
        data = json.dumps(dict({"label": LABEL, "action": action}, **kwargs)).encode()
        raw = ("POST /api/copyupdate HTTP/1.0\r\nHost: fixture.test\r\nOrigin: https://fixture.test\r\n"
               f"X-OSOS-Editor: 1\r\nContent-Type: application/json\r\nContent-Length: {len(data)}\r\n\r\n")
        h = self.handler.__new__(self.handler)
        h.rfile, h.wfile = io.BytesIO(raw.encode() + data), io.BytesIO()
        h.client_address = ("fixture", 0)
        h.user = lambda: user
        h.handle_one_request()
        header, payload = h.wfile.getvalue().split(b"\r\n\r\n", 1)
        self.assertEqual(int(header.split()[1]), code, payload[:200])
        self.assertIn(b"Cache-Control: no-store", header)
        return json.loads(payload)

    def test_choices_and_byte_exact_undo(self):
        for choice, expected in (("paper", "Paper wording"), ("mine", "مال من"), ({"text": "Mixed"}, "Mixed")):
            before = len(self.history)
            preview = self.call("preview")
            self.assertEqual(len(preview["both"]), 1)
            self.assertEqual(self.text, self.original)
            result = self.call("finish", fingerprint=preview["fingerprint"], choices=[choice])
            self.assertEqual(result["text"], f"My first  \r\n\r\nNew second\r\n\r\n{expected}\r\n")
            self.assertEqual(len(self.history), before + 1 + int(before == 2))
            self.assertEqual(self.c["base_version"], 2)
            status = self.store.copy_status(USER, LABEL)
            self.assertNotIn("update", status)
            undo = self.call("undo", save=status["undoUpdate"])
            self.assertEqual(undo["text"].encode(), self.original.encode())
            self.assertEqual((self.c["base"], self.c["base_version"]), ("base", 1))
            self.assertEqual(self.store.copy_status(USER, LABEL)["update"], {"changed": 2, "both": 1})
            self.call("undo", 409, save=status["undoUpdate"])

    def test_no_default_or_marker_or_stale_save(self):
        key = self.call("preview")["fingerprint"]
        for choices in ([], ["unknown"], [{"text": " "}], *([{"text": x}] for x in
                        ("<<<<<<< mine", "=======", ">>>>>>> paper", "||||||| base"))):
            self.call("finish", 400, fingerprint=key, choices=choices)
        self.paper += " changed"
        self.call("finish", 409, fingerprint=key, choices=["mine"])
        key = self.call("preview")["fingerprint"]
        self.text += " edited"
        self.call("finish", 409, fingerprint=key, choices=["mine"])
        self.assertEqual(set(self.history), {"base", "start"})

    def test_keep_only_change_is_still_one_save(self):
        self.paper = "A\n\nB\n\nChanged\n"
        plan = self.call("preview")
        self.call("finish", fingerprint=plan["fingerprint"], choices=["mine"])
        self.assertEqual(self.original, self.text)
        self.assertEqual(self.head, "3")
        self.assertEqual(self.c["base"], "release")
        self.call("undo", save=self.head)
        self.assertEqual(self.head, "4")
        self.assertEqual(self.c["base"], "base")

    def test_finish_without_choices_and_undo_after_full_acceptance(self):
        self.text = self.history["start"] = "A\n\nB\n\nPaper wording\n"
        preview = self.call("preview")
        self.assertEqual(preview["both"], [])
        result = self.call("finish", fingerprint=preview["fingerprint"], choices=[])
        self.assertTrue(result["equal"])
        self.assertEqual(self.paper, self.text)
        self.call("undo", save=self.head)
        self.assertEqual(self.history["start"], self.text)

    def test_moved(self):
        self.paper = "B\n\nA\n\nC\n"
        self.assertTrue(self.call("preview", 409)["unmatched"])
        self.assertEqual(self.text, self.original)

    def test_undo_refuses_later_writes(self):
        key = self.call("preview")["fingerprint"]
        self.call("finish", fingerprint=key, choices=["mine"])
        save = self.head
        self.text = "Later edit"
        self.head = "later"
        self.history[self.head] = self.text
        self.call("undo", 409, save=save)
        self.assertEqual(self.text, "Later edit")

    def test_gates(self):
        cfg = json.loads((ROOT / "editor/config.json").read_text())
        self.assertIs(cfg["features"]["copy_updates"], False)
        self.assertEqual(set(cfg["features"]), set(server.features.NAMES))
        for action in ("preview", "finish", "undo"):
            self.call(action, 401, user=None)
            self.call(action, 404, user=dict(USER, id="stranger"))
            self.call(action, 403, user=dict(USER, flags={"ai": True}))
            self.call(action, 404, label="different")
            with patch.dict(self.sp, wlf_text=True):
                self.call(action, 404)
            with patch.dict(self.store.projects, Paper="wlf-study"):
                self.call(action, 404)
            with patch.dict(self.store.cfg["features"], copy_updates=False):
                self.call(action, 404)
        self.assertEqual(self.text, self.original)


if __name__ == "__main__":
    unittest.main()
