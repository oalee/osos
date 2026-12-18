"""Offline release fixtures. AI draft, not reviewed by a person."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import release as r


real_tags = r.tags


def pdf(text):
    return sp.check_output(["ps2pdf", "-", "-"], input=(
        "%!PS\n/Helvetica findfont 14 scalefont setfont 50 600 moveto "
        f"({text}) show showpage\n").encode())


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        store = root / "site/_build/rehearsal"
        store.mkdir(parents=True)
        self.enterContext(patch.multiple(r, ROOT=root, STORE=store, POLICY=root))
        self.enterContext(patch.dict(os.environ, OSOS_MADE_BY="agent", OSOS_RELEASE_GATE="1"))
        (root / "tools").mkdir()
        shutil.copy(ROOT / "tools/release_filter.sh", root / "tools")
        sp.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", root / "person.key"], check=True)
        (root / "allowed_signers").write_text("person "+(root / "person.key.pub").read_text())
        self.commit = "a"*40
        self.tag = "paper/test/v1"
        self.refs = {self.tag: dict(commit=self.commit, object="b"*40)}
        self.enterContext(patch.object(r, "tags", side_effect=lambda: self.refs.copy()))
        self.git = self.enterContext(patch.object(r, "git", side_effect=lambda *a: {
            "status": "", "symbolic-ref": "refs/heads/main"}.get(a[0], self.commit)))
        (root / "printed.json").write_text(json.dumps({
            "html/papers/test/v1.pdf": hashlib.sha256(b"Correct words\n\x0c").hexdigest()}))
        build = root / "build-sites.sh"
        build.write_text("""#!/bin/sh
set -eu
cp -r fixture "$OSOS_STAGING"
echo "$OSOS_RUN_ID" > "$OSOS_STAGING/.build-run"
""")
        build.chmod(0o700)
        base = root / "fixture"
        html = base / "html"
        for folder in ("en/field", "fa", "api/papers/test", "papers/test"):
            (html / folder).mkdir(parents=True)
        (base / "variants").mkdir()
        (base / ".build-ok").touch()
        (html / "en/index.html").write_text('<html lang="en"><body>Hi</body></html>')
        (html / "fa/index.html").write_text('<html lang="fa" dir="rtl"><body>سلام</body></html>')
        for name, field in zip(("graph", "records", "projects", "qa"),
                               ("nodes", "records", "projects", "questions")):
            (html / f"api/{name}.json").write_text(json.dumps({"commit": "aaaaaaa", field: [{}]}))
        (html / "api/papers/test/versions.json").write_text(json.dumps(
            dict(versions=[dict(tag=self.tag, commit=self.commit)])))
        self.printed = html / "papers/test"
        self.write_pdf(self.printed, "Correct words")

    def write_pdf(self, folder, text):
        data = pdf(text)
        for name in ("latest", "v1"):
            (folder / (name+".pdf")).write_bytes(data)

    def build(self):
        before = set(r.STORE.iterdir())
        r.prepare()
        path, = set(r.STORE.iterdir()) - before
        self.assertFalse((path / "output/html/en/field").exists())
        return path

    def sign(self, path):
        with patch.dict(os.environ, OSOS_MADE_BY="person"):
            r.approve(path)

    def pushes(self):
        return [c.args for c in self.git.call_args_list if c.args[0] == "push"]

    def test_tag_selection(self):
        names = ["paper/test/v1", "paper/test/draft", "paper/wlf-propaganda/v2", "other"]
        with patch.object(r, "git", side_effect=["\n".join("refs/tags/"+n for n in names),
                                                 "b"*40, self.commit]):
            self.assertEqual(real_tags(), self.refs)

    def test_poison(self):
        self.write_pdf(self.printed, "Wrong words")
        with self.assertRaisesRegex(ValueError, "printed text"):
            r.prepare()
        self.assertFalse(list(r.STORE.glob("*/manifest.json")))
        self.assertFalse(self.pushes())

    def test_approval_and_refs(self):
        path = self.build()
        with self.assertRaises(ValueError):
            r.approve(path)
        with self.assertRaises(ValueError):
            r.promote(path.name, True)
        self.sign(path)
        folder = path / "output/html/papers/test"
        original_pdf = (folder / "v1.pdf").read_bytes()
        self.write_pdf(folder, "Poison")
        with self.assertRaisesRegex(ValueError, "printed text"):
            r.promote(path.name, True)
        for name in ("latest", "v1"):
            (folder / (name+".pdf")).write_bytes(original_pdf)
        manifest = path / "manifest.json"
        original = manifest.read_bytes()
        manifest.write_bytes(original+b" ")
        with self.assertRaises(sp.CalledProcessError):
            r.promote(path.name, True)
        manifest.write_bytes(original)
        with patch.dict(os.environ, OSOS_RELEASE_GATE="0"), self.assertRaises(ValueError):
            r.promote(path.name, True)
        self.assertFalse(self.pushes())
        r.promote(path.name, True)
        self.assertEqual(self.pushes(), [
            ("push", "--atomic", "--no-follow-tags", remote, self.commit+":refs/heads/main",
             "b"*40+":refs/tags/"+self.tag) for remote in ("forge", "github")])

    def test_rollback(self):
        first = self.build()
        self.sign(first)
        r.promote(first.name)
        second = self.build()
        self.sign(second)
        r.promote(second.name)
        html = first / "output/html"
        for name, bad in [("fa/index.html", b"broken"), ("papers/test/v1.pdf", pdf("Wrong words")),
                          ("en/index.html", b'<html lang="en"><body>changed</body></html>')]:
            path = html / name
            backup = path.read_bytes()
            path.write_bytes(bad)
            with self.assertRaises(ValueError):
                r.promote()
            self.assertEqual(r.current(), second.name)
            path.write_bytes(backup)
        with patch.dict(self.refs, {self.tag: {}}), self.assertRaises(ValueError):
            r.promote()
        r.promote()
        self.assertEqual(r.current(), first.name)
        self.assertFalse(self.pushes())


if __name__ == "__main__":
    unittest.main()
