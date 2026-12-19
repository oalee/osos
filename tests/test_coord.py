"""Offline scheduler tests. Each queue file is an anonymous memory fixture."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, nullcontext
import os
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools/coord"))
import builder
import coord

FAKES = HERE / "fixtures/coord"


class QueueTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        files = {}
        mutex = threading.Lock()
        folder = Path("/memory/osos-coordination")

        def fixture(path, mode="r", **kwargs):
            if folder not in path.parents:
                raise AssertionError(path)
            with mutex:
                if path not in files:
                    if mode == "r":
                        raise FileNotFoundError(path)
                    fd = os.memfd_create("queue-test")
                    stack.callback(os.close, fd)
                    files[path] = fd
                elif mode == "x":
                    raise FileExistsError(path)
                return open(f"/proc/self/fd/{files[path]}", mode.replace("x", "w"), **kwargs)

        def replace(path, new):
            with mutex:
                files[new] = files.pop(path)

        for attr, value in dict(COORD=folder, TASKS=folder/"tasks", LOGS=folder/"logs",
                                HALT=folder/"CODEX-LIMIT").items():
            stack.enter_context(patch.object(coord, attr, value))
        stack.enter_context(patch.object(Path, "open", fixture))
        stack.enter_context(patch.object(Path, "replace", replace))
        stack.enter_context(patch.object(Path, "exists", lambda p: p in files))
        stack.enter_context(patch.object(Path, "is_dir", lambda p: p == folder/"builder-home"))
        stack.enter_context(patch.dict(os.environ, PATH=str(FAKES) + ":/usr/bin"))
        (coord.TASKS/"COMMON.md").write_text("COMMON FIXTURE")
        # No real model, worktree or namespace needed. Exercise real CLI argv
        # construction and only execute our two absolute fixture programs.
        command = builder.Work.command
        self.calls = []
        self.prepared = []
        def prepare(work):
            self.prepared.append(work.name)
            work.path = FAKES

        def local_command(work, role, effort):
            argv = command(work, role, effort)
            self.calls.append((work.name, role))
            pos = argv.index("/agent")
            exe = argv[pos - 1]
            assert Path(exe) == FAKES/role
            return [exe] + argv[argv.index("/agent", pos + 1)+1:]

        stack.enter_context(patch.object(builder, "git", return_value="/memory/osos/.git"))
        stack.enter_context(patch.object(builder.Work, "prepare", prepare))
        stack.enter_context(patch.object(builder.Work, "scratch", return_value=nullcontext()))
        stack.enter_context(patch.object(builder.Work, "command", local_command))
        self.finish = stack.enter_context(patch.object(builder.Work, "finish", return_value="abc..def"))

    def task(self, name, owner="claude", dep="", body="Build locally"):
        (coord.TASKS/(name + ".md")).write_text(f"""---
id: {name}
goal: Example
files: [notes.md]
done-when: [Acceptance check]
owner: {owner}
effort: xhigh
depends: [{dep}]
status: open
---
{body}
""")
        return name

    def state(self, name):
        return coord.load(name)[0]["status"]

    def test_summary(self):
        name = self.task("OK")
        with patch.object(sys, "argv", ["coord.py", "drain"]), \
                patch.object(Path, "mkdir"), patch.object(Path, "glob", return_value=[coord.TASKS/"OK.md"]), \
                patch.dict(os.environ, OSOS_COORD_RUN="1"), patch("builtins.print"):
            self.assertEqual(coord.main(), 0)
        self.assertIn("OK ready claude abc..def", (coord.COORD/"CLAUDE.md").read_text())
        self.assertEqual(self.state(name), "ready")

    def test_limit_handoff_requires_review(self):
        result = coord.drain([self.task("LIMIT"), self.task("WAIT", dep="LIMIT")], 2)
        self.assertEqual(self.calls, [("LIMIT", "claude"), ("LIMIT", "codex")])
        self.assertEqual(result["LIMIT"][0], coord.REVIEW)
        self.assertEqual(self.state("WAIT"), "open")
        self.assertEqual(self.prepared, ["LIMIT"])
        log = (coord.LOGS/"LIMIT.log").read_text()
        self.assertIn("fake Claude", log)
        self.assertIn("fake Codex", log)

    def test_both_out_stops_and_persists(self):
        coord.drain([self.task("BOTH"), self.task("NEXT")], 1)
        self.assertEqual(self.state("BOTH"), "blocked")
        self.assertEqual(coord.HALT.read_text(), "BOTH\n")
        coord.drain(["NEXT"], 1)
        self.assertEqual(self.state("NEXT"), "open")
        self.assertEqual(len(self.calls), 2)

    def test_no_guessing_from_text_warnings_or_stderr(self):
        for name in ("BAD", "WARN", "STDERR"):
            coord.drain([self.task(name)], 1)
            self.assertEqual(self.state(name), "blocked")
        self.assertEqual(len(self.calls), 3)
        self.finish.assert_not_called()

    def test_dep_order_and_no_rerun(self):
        tasks = [self.task("FIRST", "codex", "OK"), self.task("OK")]
        coord.drain(tasks, 4)
        coord.drain(tasks, 4)
        self.assertEqual(self.calls, [("OK", "claude"), ("FIRST", "codex")])
        self.assertEqual([self.state(n) for n in tasks], ["ready", "ready"])

    def test_guard_before_worktree(self):
        for i, body in enumerate(("git push origin main", "./publish.sh", "bash deploy/go-live.sh",
                                  "systemctl --user restart osos", "restart the editor")):
            name = self.task(f"G{i}", body=body)
            coord.drain([name], 1)
            self.assertEqual(self.state(name), "blocked")
        (coord.TASKS/"COMMON.md").write_text("Publish this work")
        coord.drain([self.task("COMMONCHECK")], 1)
        self.assertEqual(self.prepared, [])
        with self.assertRaises(ValueError):
            coord.run("../escape", threading.Event())

    def test_running_claim_and_parallel_bound(self):
        barrier = threading.Barrier(3, timeout=5)
        release = threading.Event()
        def finish(_):
            barrier.wait()
            release.wait(5)
            return "revision"
        self.finish.side_effect = finish
        names = [self.task(n, "codex") for n in ("A", "B", "C")]
        with ThreadPoolExecutor() as pool:
            future = pool.submit(coord.drain, names, 2)
            barrier.wait()
            self.assertEqual([self.state(n) for n in names], ["running", "running", "open"])
            self.assertEqual(coord.run("A", threading.Event())[0], "skipped")
            self.finish.side_effect = None
            release.set()
            future.result()
        self.assertEqual(len(self.calls), 3)

    def test_partial_draft_does_not_pass(self):
        coord.drain([self.task("PARTIAL", "codex")], 1)
        self.assertEqual(self.state("PARTIAL"), "blocked")
        self.finish.assert_not_called()

    def test_codex_failure(self):
        coord.drain([self.task("FAIL", "codex")], 1)
        self.assertFalse(coord.HALT.exists())
        self.assertEqual(self.state("FAIL"), "blocked")


class BuilderTests(unittest.TestCase):
    def test_isolation_argv(self):
        with patch.object(builder, "git", return_value="/repo/.git"), \
                patch.object(Path, "exists", return_value=True), patch.object(Path, "is_dir", return_value=True), \
                patch.dict(os.environ, PATH=str(FAKES) + ":/usr/bin"):
            work = builder.Work(Path("/repo"), Path("/queue"), "CHECK")
            argv = work.command("codex", "medium")
        self.assertEqual(argv[0], "/usr/bin/bwrap")
        writable = [argv[i+1] for i, arg in enumerate(argv) if arg == "--bind"]
        self.assertCountEqual(writable, ["/queue/builder-home", "/osos-codex-check", "/osos-scratch-check"])
        for mask in ("publish.sh", ".git", "tools/promote_staging.sh"):
            i = argv.index(str(work.path/mask))
            self.assertEqual(argv[i-2:i], ["--ro-bind", "/dev/null"])
        for mask in ("/usr/bin/systemctl", "/usr/bin/git"):
            i = argv.index(mask)
            self.assertEqual(argv[i-2:i], ["--ro-bind", "/dev/null"])
        self.assertIn(str(work.path/"deploy"), argv)
        self.assertNotIn("/repo", argv)

    def test_trusted_git_handoff(self):
        with patch.object(builder, "git", side_effect=[
                "/repo/.git", "base", "", "refs/heads/codex/unit", "base",
                "?? tests/small.py\0", "", "", "", "", "", "tip"]) as git:
            work = builder.Work(Path("/repo"), Path("/queue"), "UNIT")
            work.prepare()
            self.assertEqual(work.finish(["tests"]), "base..tip UNIT.bundle")
            commands = [c.args for c in git.call_args_list]
            self.assertEqual(commands[2][1:], ("worktree", "add", "-b", "codex/unit", work.path, "base"))
            self.assertEqual(commands[-3][1:], ("bundle", "create", work.bundle, "refs/heads/codex/unit", "^base"))
            self.assertEqual(commands[-2][1:], ("bundle", "verify", work.bundle))

    def test_wrong_ref_and_scope(self):
        for ref in ("main", "codex/unit"):
            with patch.object(builder, "git", side_effect=[
                    "/repo/.git", "refs/heads/" + ref, "base", "?? unrelated\0"]):
                work = builder.Work(Path("/repo"), Path("/queue"), "UNIT")
                work.base = "base"
                with self.assertRaises(ValueError):
                    work.finish(["tests"])


if __name__ == "__main__":
    unittest.main()
