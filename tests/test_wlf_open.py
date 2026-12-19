"""Offline manuscript policy. Only the public checker script is reused, with synthetic words."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "editor"))
import proposals as p

CHECKER = p.WLF_ROOT / "privacy-check.sh"
DOC = "paper/wlf-paper-1-introduction.md"


class Manuscript(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.repo = self.work / "osos-projects/wlf-propaganda"
        self.repo.mkdir(parents=True)
        guard = patch.object(p, "WLF_ROOT", self.repo)
        guard.start()
        self.addCleanup(guard.stop)
        self.script = self.repo / "privacy-check.sh"
        if CHECKER.is_file():
            shutil.copyfile(CHECKER, self.script)
        else:
            self.script.write_text("""grep -qiFf privacy-words.txt candidate.txt && exit 1
echo 'word 1: 0 file(s)'
echo 'Privacy gate: all 0.'
""")
        self.words = self.repo / "privacy-words.txt"
        self.words.write_text("SyntheticAccount\n")
        self.write(DOC)

    def write(self, doc, text="Clean prose.\n"):
        target = self.repo / doc
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        return target

    def config(self, doc=DOC, enabled=True, root=None):
        cfg = {"roots": [{"label": "Paper", "path": str(root or self.repo)}],
               "proposals": {"allow": ["Paper"], "papers": {"Paper": {"slug": "paper", "doc": doc}}}}
        if enabled is not None:
            cfg["proposals"]["wlf_text"] = enabled
        return p.cfg_of(cfg, None, self.work / "review")

    def test_opt_in_only(self):
        for doc in [DOC, "paper/wlf-overview.md", "paper/wlf-explainer.md", "paper/wlf-method.md",
                    *("latex/sections/" + name for name in p.WLF_SECTIONS)]:
            self.write(doc)
            for flag in (None, False, "true", 1):
                self.assertIsNone(self.config(doc, flag))
            self.assertEqual(self.config(doc)["spaces"]["Paper"]["docs"], [doc])
        self.assertTrue(self.config(Path(DOC).name, root=self.repo / "paper"))

    def test_denials(self):
        for doc in ("data/notes.md", "study/notes.md", "code/notes.md", "paper/wlf-data.md",
                    "paper/wlf-paper.md", "paper/wlf-paper-1.MD", "paper/WLF-method.md",
                    "paper/wlf-paper-%2e%2e.md", "paper/wlf-paper-%252f.md",
                    "latex/sections/tweets.tex", "latex/sections/affiliation_wordclouds.tex",
                    "latex/sections/06_images_affiliation.tex", "latex/sections/hashtag_labels.tex",
                    "latex/sections/other_wordcloud.tex", "latex/sections/appendix.tex"):
            self.write(doc)
            for flag in (False, True):
                self.assertIsNone(self.config(doc, flag), doc)
        for doc in ("study/../" + DOC, "./" + DOC, str(self.repo / DOC), DOC.replace("/", "//"),
                    DOC.replace("/", "\\"), DOC.replace("/", "%2f"), "paper/../" + DOC):
            self.assertIsNone(self.config(doc), doc)
        alias = self.work / "alias"
        alias.symlink_to(self.repo / "study")
        self.assertIsNone(self.config("notes.md", root=alias))
        self.assertTrue(p.forbidden("%2577%254c%2546"))

    def test_recheck_links_and_source(self):
        space = self.config()["spaces"]["Paper"]
        for text in ("SyntheticACCOUNT", "@fixture", "binary\0text"):
            self.write(DOC, text)
            self.assertIsNone(self.config())
            with self.assertRaises(p.Refused):
                p.mirror_sync(space)
        src = self.repo / DOC
        src.unlink()
        src.symlink_to(self.write("data/hidden.md"))
        self.assertIsNone(self.config())
        with self.assertRaises(p.Refused):
            p.pre_accept(space, self.repo, DOC, "Clean")

    def test_acceptance(self):
        space = self.config()["spaces"]["Paper"]
        p.pre_accept(space, self.repo, DOC, "Revised")
        merged = p.apply("{~~before~>SyntheticAccount~~}{>>s123456<<}", {"s123456": True})
        self.assertEqual(merged, "SyntheticAccount")
        for text in (merged, "@example", "a\0b"):
            with self.assertRaises(p.Refused) as exc:
                p.pre_accept(space, self.repo, DOC, text)
            self.assertNotIn(text, str(exc.exception))
        with self.assertRaises(p.Refused):
            p.pre_accept(None, self.repo, DOC, "Revised")
        self.words.unlink()
        self.assertIsNone(self.config())
        self.words.write_text("fixture\n")
        for body in ("exit 0", "echo error >&2; echo 'word 1: 0 file(s)'; echo 'Privacy gate: all 0.'"):
            self.script.write_text(body)
            self.assertIsNone(self.config())

    def test_decision_stops_before_save(self):
        with patch.dict(os.environ, {"OSOS_EDITOR_USERS": str(self.work / "users.json"),
                                     "OSOS_PRIVACY_LISTS": str(self.words)}):
            import server
        store = Mock()
        store.proposals = self.config()
        store.cfg = {}
        mark = "{~~before~>SyntheticAccount~~}{>>s123456<<}"
        src = self.write(DOC, mark)
        store.resolve.return_value = ("Paper", self.repo, src)
        store.review_papers = {}
        store.document.side_effect = lambda fid, path: path.read_text()
        store.threads.load.return_value = {"s123456": {"kind": "suggestion", "change": "x",
                                                      "status": "open", "mark": p.mark_of(mark, "s123456")}}
        with patch.object(server, "require_decider"), self.assertRaises(server.Api) as exc:
            server.Store.change_decide(store, "Paper/" + DOC, {}, {"status": "accepted", "tids": ["s123456"]})
        self.assertEqual(exc.exception.code, 403)
        self.assertEqual(src.read_text(), mark)
        store.save.assert_not_called()
        self.assertIsNone(server.Store.space_for(store, {"id": "person", "role": "reviewer"}))

    def test_isolated_copy(self):
        self.write("data/hidden.md")
        pc = self.config()
        sp = pc["spaces"]["Paper"]
        p.mirror_sync(sp)
        _, copy, _ = p.create(self.work / "review", pc, sp["path"], "Paper", "u", "Test", sp)
        self.assertEqual(p._git(copy["dir"], "ls-files").stdout, DOC + "\n")
        old = sp["path"]
        p.mirror_sync(sp)
        self.assertNotEqual(old, sp["path"])
        self.assertFalse((self.repo / ".git").exists())


if __name__ == "__main__":
    unittest.main()
