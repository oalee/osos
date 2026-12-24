"""Offline proposals on a scratch paper. Only the PDF worker is stubbed."""
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from test_latex_write import fixture, author, LABEL, FID


def archive(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, value in files.items():
            z.writestr(name, value)
    return out.getvalue()


class Proposals(unittest.TestCase):
    def setUp(self):
        env = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(env)))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s = fixture(Path(tmp.name))
        import server
        import latex_propose as tex
        import latex_papers
        self.server, self.tex, self.papers = server, tex, latex_papers
        self.error = server.Api
        self.s.cfg["features"].update(proposal_pages=True, proposal_rounds=True, proposal_checks=True)
        self.owner = author("Mira Chen")[0]
        self.user = server.auth.redeem(server.auth.create("Rae Kim", "reviewer", [LABEL], start=FID)[1])[0]
        self.root = self.s.roots[LABEL]
        self.base = (self.root / "main.tex").read_text()
        self.edited = self.base.replace("sunrise", "dawn").replace("three", "several")
        self.fid = tex.review_id(LABEL)
        self.version = self.request("start")["version"]
        self.compile = self.enterContext(patch.object(tex.tex_compile, "compile_project", return_value={}))
        self.crops = self.enterContext(patch.object(tex.tex_compile, "passages", return_value=["a"*64]*10))

    def request(self, action, actor=None, **data):
        return self.server.latex_write.request(self.s, actor or self.user, dict(action=action, id=FID, **data), self.error)

    def save(self, text, name="main.tex"):
        self.version = self.request("draft", version=self.version, name=name, text=text)["version"]

    def send(self):
        return self.request("propose", version=self.version, title="Clarify timing", summary="Compare the field notes.")

    def load(self):
        th = self.s.threads.load(self.fid)
        change = next(t for t in th.values() if t["kind"] == "change")
        return th, change, self.tex.proposals.parts(th, change)

    def decide(self, action, user=None, revision=None):
        who = user or self.owner
        th, change, rows = self.load()
        value = revision or self.server.proposal_page.stamp(self.s, who, self.fid, change, rows)
        self.tex.decide(self.s, who, LABEL, th, change,
                        dict(action=action, revision=value, reason="Checked against field notes."),
                        self.error, self.server.require_decider)
        return value

    def test_blocks_and_exact_edits(self):
        body = ("One\nline\n \n\\begin{table*}\n\n\\begin{center}\n\n% \\end{table*}\n"
                "\\end{center}\n\n\\end{table*}\n\nThree\n")
        units = list(self.tex.blocks(body))
        self.assertEqual(len(units), 3)
        self.assertEqual("".join(v for _, v in units), body)
        self.assertEqual(len(list(self.tex.blocks("\\begin{document}\nA\n\nB\n\\end{document}"))), 2)
        addition, = self.tex.edits("notes.tex", "A", "A\n\nB")
        self.assertEqual((addition["offset"], addition["new_plain"]), (1, "\n\nB"))
        for before, after in [(body, "New\n\n"+body), (body, ""), ("", body), ("A\n\nB", "X\n\nY\n\nZ"),
                              ("A\n\nA\n\nB\n", "A\n\nB\n"), ("A\r\n\r\nB", "C\r\n\r\nB")]:
            result = before
            for row in reversed(list(self.tex.edits("main.tex", before, after))):
                i = row["offset"]
                result = result[:i] + row["new_plain"] + result[i+len(row["old_plain"]):]
            self.assertEqual(after, result)

    def test_citations_and_rounds(self):
        self.save(self.edited + r"\citep[see][p. 2]{fieldnotes,missing}")
        self.compile.side_effect = [{}, {"error": {"line": 2}}]
        self.assertEqual(self.send()["number"], 1)
        self.assertEqual(self.load()[1]["submissions"][0]["checks"],
                         dict(citations=False, build=False, privacy=True))
        self.decide("return")
        self.save(self.edited + "\\cite{fieldnotes} % \\cite{unknown}\n")
        self.compile.side_effect = None
        self.assertEqual(self.send()["number"], 1)
        th, change, rows = self.load()
        self.assertEqual(change["sent"], 2)
        self.assertTrue(all(change["submissions"][1]["checks"].values()))
        self.assertNotEqual(change["submissions"][0]["parts"], change["submissions"][1]["parts"])
        html = self.tex.render(self.s, self.owner, LABEL, th, change, "checks", "/")
        self.assertIn("1 of 3", html)
        self.assertIn("3 of 3", html)
        self.assertEqual(self.compile.call_count, 4)
        self.assertNotIn("pull request", html)

    def test_threads_and_partial_acceptance(self):
        name = "sections/results.tex"
        original = (self.root / name).read_text()
        self.save(original.replace("middle crossing", "second crossing"), name)
        self.save(self.edited)
        fid = LABEL + "/" + name
        self.s.thread_action(fid, self.user, dict(action="new", tid="c12345", quote="middle",
                                                startAt=original.index("middle"), text="Which crossing?"))
        self.send()
        self.s.thread_action(fid, self.owner, dict(action="reply", tid="c12345", text="The second."))
        self.s.thread_action(fid, self.owner, dict(action="resolve", tid="c12345"))
        th, change, rows = self.load()
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[2]["editor_threads"], ["c12345"])
        self.assertEqual(rows[0]["editor_threads"], [])
        html = self.tex.render(self.s, self.owner, LABEL, th, change, "discussion", "/")
        for value in ("Which crossing?", "The second.", "Resolved"):
            self.assertIn(value, html)
        old = self.decide("accept-0")
        with self.assertRaises(self.error):
            self.decide("accept-1", revision=old)
        self.decide("accept-1")
        self.decide("decline-2")
        self.assertEqual((self.root / name).read_text(), original)
        self.assertEqual((self.root / "main.tex").read_text(), self.edited)
        th, change, _ = self.load()
        self.assertEqual(self.tex.proposals.outcome(th, change), ("partial", 2, 3))

    def test_shared_quote_and_later_thread(self):
        edited = self.edited.replace("at dawn", "at dawn on Tuesday")
        self.save(edited)
        values = dict(action="new", tid="c12345", quote="dawn", startAt=edited.index("dawn"),
                      text="Check the time.", draft_version=self.version)
        with self.assertRaises(self.error):
            self.s.thread_action(FID, self.user, dict(values, draft_version="stale"))
        self.s.thread_action(FID, self.user, values)
        thread = self.s.threads.load(FID)["c12345"]
        self.assertNotIn("Tuesday", str(thread))
        self.assertEqual((thread["before"], thread["after"]), ("", ""))
        self.send()
        self.s.thread_action(FID, self.owner, dict(action="new", tid="c23456", quote="three",
                             startAt=self.base.index("three"), text="How many crossings?"))
        th, change, _ = self.load()
        html = self.tex.discussion(self.s, LABEL, th, change)
        self.assertIn("How many crossings?", html)
        self.assertIn("Check the time.", html)

    def test_copy_and_permissions(self):
        version = self.version
        self.save(self.edited)
        self.assertEqual(self.request("source", name="main.tex", draft="yes")["text"], self.edited)
        self.assertEqual(self.request("source", name="main.tex")["text"], self.base)
        with self.assertRaises(self.error):
            self.request("draft", name="main.tex", text="older", version=version)
        with self.assertRaises(self.error):
            self.request("source", self.owner, name="main.tex", draft="yes")
        with self.assertRaises(self.error):
            self.request("add", name="a.tex")
        with self.assertRaises(self.error):
            self.s.save(FID, self.edited, None, None, self.user, force=True)
        self.send()
        for actor in (self.user, dict(self.owner, ai=True), dict(self.owner, role="agent")):
            with self.assertRaises(self.error):
                self.decide("accept-all", actor)
        with patch.dict(os.environ, OSOS_MADE_BY="ai"), self.assertRaises(self.error):
            self.decide("accept-all")
        self.assertEqual((self.root / "main.tex").read_text(), self.base)
        self.decide("accept-all")
        self.assertEqual((self.root / "main.tex").read_text(), self.edited)

    def test_fail_closed(self):
        self.save(self.edited.replace("dawn", "fixtureblocked"))
        with self.assertRaises(self.error):
            self.send()
        self.compile.assert_not_called()
        self.save(self.edited)
        with patch.object(self.s, "privacy_ready", return_value=False), self.assertRaises(self.error):
            self.send()
        self.s.cfg["reviewer_hide"] = {LABEL: ["*.bib"]}
        with self.assertRaises(self.error):
            self.request("tree")
        self.s.cfg["reviewer_hide"] = {}
        for u in (dict(roots=[]), dict(disabled=True), dict(ai=True), dict(expires=1)):
            with self.assertRaises(self.error):
                self.request("proposals", dict(self.user, **u))
        self.s.cfg["features"]["latex_write"] = False
        with self.assertRaises(self.error):
            self.send()
        self.s.cfg["features"]["latex_write"] = True
        self.s.projects[LABEL] = "WLF"
        with self.assertRaises(self.error):
            self.send()
        self.assertFalse(self.s.threads.load(self.fid))

    def test_stale(self):
        self.save(self.edited)
        with self.assertRaises(self.error):
            self.tex.propose(self.s, self.user, dict(id=FID, action="propose", version=self.version,
                             title="Timing", summary="Compare notes."), self.error, refresh=lambda: None)
        self.assertFalse(self.s.threads.load(self.fid))
        self.send()
        (self.root / "refs.bib").write_text("Later revision")
        with self.assertRaises(self.error):
            self.decide("accept-all")
        self.assertEqual((self.root / "main.tex").read_text(), self.base)
        self.assertTrue(self.request("start")["stale"])

    def test_import(self):
        self.s.proposals = dict(dir=self.root.parent / "copies")
        self.s.cfg["features"]["latex_import"] = True
        user = dict(self.owner, account=True, roles={})
        files = {"main.tex": self.base, "sections/results.tex": "Results.", "refs.bib": "% Example\n"}
        raw = archive({"archive/"+k: v for k, v in files.items()})
        with patch.object(self.papers.contributions, "copy_budget"):
            url = self.papers.screen(self.s, user, "", dict(zip=raw), str, None, self.error)
        label, = self.s.tex_owners
        root = self.s.roots[label]
        self.assertEqual(subprocess.check_output(["git", "rev-list", "--count", "HEAD"], cwd=root).strip(), b"1")
        self.assertTrue(self.s.can_open(user, label))
        self.assertFalse(self.s.can_open(dict(user, id="other", roles={"*": "author"}), label))
        self.assertIn("Open project", self.papers.screen(self.s, user, url.split("?")[1], None, str, None, self.error)[1])
        self.assertEqual(self.s.read(label+"/main.tex", user=user)["text"], self.base)
        self.s.tex_owners.clear()
        del self.s.latex[label], self.s.roots[label]
        self.papers.restore(self.s)
        self.assertTrue(self.s.can_open(user, label))
        for bad in ("WLF.tex", "02_ptc.tex", "../file.tex", ".git/test.tex", "x.sh"):
            with self.assertRaises(ValueError):
                self.papers.native_files(archive({"main.tex": self.base, bad: "bad"}))

    def test_legacy_draft(self):
        self.s.proposals = dict(dir=self.root.parent / "copies")
        self.s.cfg["features"]["latex_import"] = True
        user = dict(self.owner, account=True, roles={})
        with patch.object(self.papers.contributions, "copy_budget"):
            key = self.papers.create(self.s, user, ("# River\n\nMeasurements.", "", {}, []))
            item = self.papers.papers.projects(self.s)[key]
            revision = self.papers.papers.revision(item)
            self.papers.screen(self.s, user, "", dict(draft=key, revision=revision, open_project="1"),
                               str, None, self.error)
        self.assertEqual(self.papers.papers.revision(item), revision)
        label, = self.s.tex_owners
        self.assertIn("Measurements.", (self.s.roots[label] / "main.tex").read_text())


if __name__ == "__main__":
    unittest.main()
