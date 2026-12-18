"""Offline recovery drill using synthetic state only."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import recovery as r


def fixture(base):
    repo = base / "repo"
    r.git("init", "-q", "-b", "main", repo)
    (repo / "draft.md").write_text("{==test==}{>>c1234<<}")
    r.git("-C", repo, "add", "draft.md")
    r.git("-C", repo, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
          "commit", "-qm", "AI draft, not reviewed by a person.")
    r.git("-C", repo, "branch", "review")
    for tag in ("v1", "v2"):
        r.git("-C", repo, "tag", "paper/open-science-civic-tech/" + tag)
    source = base / "export"
    groups, files = r.inventory(r.DEFAULT)
    for name in files:
        p = source / name
        p.parent.mkdir(parents=True, exist_ok=True)
        if name.endswith(".bundle"):
            r.git("-C", repo, "bundle", "create", p, "--all")
        elif name in groups["threads"]:
            p.write_text(json.dumps({"kind": "comment", "extra": {
                "doc": p.parent.name, "thread": {"id": p.stem, "messages": [{"text": "test"}]}}}))
        elif name in groups["drafts"]:
            shutil.copyfile(repo / "draft.md", p)
        elif name.endswith(".tar"):
            subprocess.run(["tar", "-cf", p, "-C", repo, "draft.md"], check=True)
        else:
            p.write_text('{"paper":"reviewer"}' if name.endswith(".json") else "fixture")
    return source


class Drill(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.source = fixture(self.base)
        self.manifest = self.base / "manifest"
        r.run("seal", self.source, self.manifest)

    def cli(self, action):
        return subprocess.run([sys.executable, "-B", ROOT / "tools/recovery.py",
                               action, self.source, self.manifest,
                               "--scratch-parent", self.base], capture_output=True)

    def test_restore_and_missing_thread(self):
        before = set(self.base.iterdir())
        self.assertEqual(self.cli("verify").returncode, 0)
        self.assertEqual(self.cli("restore").returncode, 0)
        self.assertEqual(before, set(self.base.iterdir()))
        thread = self.source / "review/paper.review/threads/draft.md/c1234.yml"
        thread.unlink()
        self.assertEqual(self.cli("restore").returncode, 1)
        self.manifest.unlink()
        self.assertEqual(self.cli("seal").returncode, 1)
        self.assertFalse(self.manifest.exists())

    def test_integrity(self):
        for name in ("editor/grants.json", "records/site/map/graph.yml",
                     "build/releases/example/html/fa/index.html", "repos/project.bundle"):
            path = self.source / name
            data = path.read_bytes()
            path.write_bytes(data + b"x")
            with self.assertRaises(ValueError):
                r.run("restore", self.source, self.manifest)
            path.write_bytes(data)
        path.unlink()
        path.symlink_to(self.manifest)
        with self.assertRaises(ValueError):
            r.run("restore", self.source, self.manifest)

    def test_missing_tag_before_seal(self):
        r.git("-C", self.base / "repo", "bundle", "create",
              self.source / "repos/platform.bundle", "main")
        with self.assertRaises(ValueError):
            r.run("seal", self.source, self.base / "new")

    def test_backup(self):
        repo = self.base / "repo"
        deploy = repo / "deploy"
        deploy.mkdir()
        (repo / "tools").mkdir()
        shutil.copyfile(ROOT / "tools/recovery.py", repo / "tools/recovery.py")
        shutil.copyfile(r.DEFAULT, deploy / "recovery.json")
        script = deploy / "backup.sh"
        shutil.copyfile(ROOT / "deploy/backup.sh", script)
        forge = self.base / "dump"
        r.git("clone", "--bare", repo, forge / "repos/project.git")
        (forge / "forgejo-db.sql").write_text("SELECT 1;")
        archive = shutil.make_archive(str(self.base / "forge"), "zip", forge)
        # Both executables are local stubs. The fake ciphertext is a plain tar.
        for name, body in {
            "docker": 'if [ "$1" = cp ]; then cp "$DUMP" "$4"; fi',
            "gpg": 'while [ "$1" != -o ]; do shift; done; if [ "$3" = -d ]; then cp "$4" "$2"; else cp "$3" "$2"; fi'
        }.items():
            stub = self.base / name
            stub.write_text("#!/bin/sh\n" + body + "\n")
            stub.chmod(0o700)
        backups = self.base / "backups"
        env = dict(PATH=str(self.base) + ":" + os.environ["PATH"], DUMP=archive,
                   BACKUP_DIR=str(backups), BACKUP_EXPORT=str(self.source), BACKUP_GPG_RECIPIENT="fixture",
                   BACKUP_EXTRA=str(self.base / "absent"))
        def backup(*args):
            return subprocess.run(["sh", script, *args], env=env, capture_output=True)
        made = backup()
        self.assertEqual(made.returncode, 0, made.stderr)
        self.assertIn("ok: false", (deploy / "backup/status.yml").read_text())
        restored = backup("--restore-test")
        self.assertEqual(restored.returncode, 0, restored.stderr)
        (self.base / "gpg").write_text("#!/bin/sh\nexit 1\n")
        self.assertEqual(backup("--verify").returncode, 0)
        self.assertNotEqual(backup("--restore-test").returncode, 0)
        next(backups.glob("*.gpg")).write_bytes(b"broken")
        self.assertNotEqual(backup("--verify").returncode, 0)


if __name__ == "__main__":
    unittest.main()
