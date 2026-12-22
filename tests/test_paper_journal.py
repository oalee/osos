"""Offline, private civic pilot. Run with python3 -B tests/test_paper_journal.py."""
import multiprocessing as mp
import os
from pathlib import Path
import signal
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import paper_workspace
import paper_journal as j
import proposals as p


def race(work, barrier, request):
    barrier.wait(timeout=10)
    try:
        work.apply(**request)
    except p.Refused as exc:
        if exc.code == 409:
            sys.exit(9)
        raise


def crash(work, request, repo):
    write = j.write

    def stop_after_commit(path, *args):
        result = write(path, *args)
        if path == repo:
            os.kill(os.getpid(), signal.SIGKILL)
        return result

    with patch.object(j, "write", stop_after_commit):
        work.apply(**request)


class Pilot(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "pilot"
        self.users = {name: {"read", "propose", "decide"} for name in ("one", "two", "writer")}
        self.work = paper_workspace.scratch_workspace(self.root, self.grants, enabled=True)
        self.original = self.work.read("writer")["text"]
        self.body = self.original.replace("## Abstract", "## [دقیق  text](https://example.org/a)")
        self.body = self.body.replace("## Lay summary", "## New  summary")
        self.ctx = mp.get_context("fork")

    def grants(self, uid, slug):
        self.assertEqual(slug, j.SLUG)
        return self.users.get(uid, set())

    def submit(self, op="send", body=None):
        state = self.work.read("writer")
        self.work.apply("writer", op, state["paper"], state["review"], "submit",
                        body=body or self.body, reviewer="one", metadata={"ai": True, "evidence": "needs"})

    def request(self, uid="one", thread="send"):
        state = self.work.read(uid)
        items = state["threads"][thread]["items"]
        choices = {k: dict(before=u["before"], after=u["after"], status="accepted") for k, u in items.items()}
        return dict(uid=uid, op="accept-"+uid, paper=state["paper"], review=state["review"],
                    kind="decide", choices=choices, reason="Checked against source", thread=thread)

    def verify(self, request):
        result = self.work.apply(**request)
        self.assertEqual(result, self.work.apply(**request))
        state = self.work.read("writer")
        self.assertEqual(state["text"], self.body)
        thread = state["threads"]["send"]
        self.assertEqual(thread["claim_review"], "pending")
        self.assertEqual(len(thread["credits"]), 2)
        for key, credit in thread["credits"].items():
            self.assertEqual(credit, dict(uid="writer", operation=request["op"], words=request["choices"][key]["after"]))
        self.assertEqual(self.work.inbox("writer"), [dict(event=request["op"], thread="send", kind="decide")])
        for repo in [self.work.paper, self.work.review]:
            log = j.git(repo, "log", "--format=%B")
            self.assertEqual(log.count("Operation: "+request["op"]), 1)

    def test_race(self):
        self.submit()
        requests = [self.request(u) for u in ("one", "two")]
        barrier = self.ctx.Barrier(2)
        workers = [self.ctx.Process(target=race, args=(self.work, barrier, r)) for r in requests]
        for proc in workers:
            proc.start()
        for proc in workers:
            proc.join(15)
        codes = [proc.exitcode for proc in workers]
        self.assertCountEqual(codes, [0, 9])
        self.verify(requests[codes.index(0)])

    def kill_and_replay(self, repo):
        self.submit()
        request = self.request()
        proc = self.ctx.Process(target=crash, args=(self.work, request, repo))
        proc.start()
        proc.join(15)
        self.assertEqual(proc.exitcode, -signal.SIGKILL)
        with sqlite3.connect(self.root / "private.sqlite") as db:
            self.assertEqual(db.execute("SELECT count(*) FROM journal WHERE result IS NULL").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM inbox WHERE recipient='writer'").fetchone()[0], 0)
        self.work = j.Workspace(self.root, self.grants, enabled=True)
        self.verify(request)

    def test_between_commits(self):
        self.kill_and_replay(self.work.paper)

    def test_before_completion(self):
        self.kill_and_replay(self.work.review)

    def test_drift_mixed_and_revocation(self):
        self.submit()
        request = self.request()
        for change in (dict(paper="stale"), dict(review="stale")):
            with self.assertRaises(p.Refused):
                self.work.apply(**{**request, **change})
        first, second = sorted(request["choices"].values(), key=lambda c: c["before"])
        words = first["after"]
        first["after"] = words.replace("  ", " ")
        with self.assertRaises(p.Refused):
            self.work.apply(**request)
        first["after"] = words
        second["status"] = "rejected"
        self.users["one"].remove("decide")
        with self.assertRaises(p.Refused):
            self.work.apply(**request)
        self.users["one"].add("decide")
        self.work.apply(**request)
        state = self.work.read("writer")
        self.assertEqual(state["text"], self.original.replace(first["before"], words))
        thread = state["threads"]["send"]
        self.assertEqual(len(thread["credits"]), 1)
        self.assertEqual(thread["claim_review"], "pending")
        with self.assertRaises(p.Refused):
            self.work.apply(**{**request, "reason": "other"})
        with self.assertRaises(p.Refused):
            self.work.inbox("two", "accept-one")
        self.users.pop("writer")
        with self.assertRaises(p.Refused):
            self.work.inbox("writer", "accept-one")

    def test_lost_and_discarded(self):
        self.submit()
        other = self.original.replace("## Abstract", "## Other")
        self.submit("other", other)
        self.work.apply(**self.request())
        req = self.request("two", "other")
        state = self.work.read("writer")
        item, = state["threads"]["other"]["items"].values()
        self.assertEqual(item["warning"], "Lost its place")
        with self.assertRaisesRegex(p.Refused, "Lost its place"):
            self.work.apply(**req)
        self.work.apply("writer", "drop", state["paper"], state["review"], "discard", thread="other")
        p.wipe(self.root.parent / "practice")
        self.assertEqual(self.work.recover("writer", "other"), other)
        with self.assertRaises(p.Refused):
            self.work.recover("two", "other")
        self.assertEqual(self.work.read("writer")["text"], self.body)
        self.assertIsNone(p.locate(["A", "A"], dict(kind="sub", quote="A")))

    def test_default_off_and_exclusion(self):
        with self.assertRaises(p.Refused):
            paper_workspace.scratch_workspace(self.root, self.grants)
        with self.assertRaises(p.Refused):
            j.Workspace(self.root / "WLF", self.grants, enabled=True, seed="x")

    def test_discard_worktree(self):
        rd = self.root / "copies"
        source = self.root / "source"
        source.mkdir()
        (source / j.DOC).write_text(self.original)
        mirror = rd / "_mirror" / j.SLUG
        space = dict(kind="paper", label="Civic", main=source, path=mirror,
                     slug=j.SLUG, doc=j.DOC, docs=[j.DOC])
        p.mirror_sync(space)
        label, copy, _ = p.create(rd, {"dir": rd}, mirror, "Civic", "writer", "Pen", space)
        folder = Path(copy["dir"])
        (folder / j.DOC).write_text(self.body)
        with self.assertRaises(p.Refused):
            self.work.discard_copy("two", label, copy["id"])
        self.assertTrue(self.work.discard_copy("writer", label, copy["id"]))
        self.assertFalse(folder.exists())
        p.wipe(rd)
        self.assertEqual(j.revision(mirror, "refs/discarded/"+copy["start"]), copy["start"])
        self.assertEqual(self.work.recover_copy("writer", copy["id"]), self.body.encode())
        with self.assertRaises(p.Refused):
            self.work.recover_copy("two", copy["id"])

    def test_insert_and_delete(self):
        self.body = self.original.replace("## Abstract", "## Abstract\n\nExtra paragraph.").replace("## Lay summary\n\n", "")
        self.submit()
        self.verify(self.request())


if __name__ == "__main__":
    unittest.main()
