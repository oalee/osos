"""Offline drills. Only synthetic stores and a synthetic site build are used."""
from contextlib import closing
import io
import json
import os
from pathlib import Path, PurePosixPath
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import call, patch

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools/backup"
sys.path.insert(0, str(TOOLS))
import backup
import common
import restore

SECRET = b"private fixture content"
PASSPHRASE = b"only-synthetic-this-is-a-test-passphrase"
THREAD = "editor/review/threads/draft.yml"
SITE = b"""#!/bin/sh
set -eu
test "$OSOS_STAGING" = "$PWD/site/_build/staging"
test -z "${OSOS_BACKUP_PASSFILE-}"
mkdir -p "$OSOS_STAGING/html/en"
cp index.html "$OSOS_STAGING/html/en/"
echo ok > "$OSOS_STAGING/.build-ok"
"""


def command(script, env, *args):
    result = subprocess.run([sys.executable, "-B", TOOLS / script, *args],
                            env={"PATH": os.environ["PATH"], **env}, capture_output=True)
    for secret in (SECRET, PASSPHRASE):
        if secret in result.stdout + result.stderr:
            raise AssertionError("diagnostic disclosed fixture data")
    return result


def populate(db):
    db.execute("CREATE TABLE grants(profile)")
    db.execute("CREATE TABLE sessions(digest)")
    db.execute("INSERT INTO grants VALUES (?)", (SECRET,))
    db.execute("INSERT INTO sessions VALUES ('expired')")
    db.commit()


def memory(data=b""):
    f = os.fdopen(os.memfd_create("fixture"), "w+b", buffering=0)
    f.write(data)
    f.seek(0)
    return f


class Tree(PurePosixPath):
    """Just enough of Path to exercise the tar writer and extractor entirely in RAM."""
    items = {}

    def rglob(self, pattern):
        return (p for p in self.items if self in p.parents and p.match(pattern))

    def mkdir(self):
        if self in self.items:
            raise FileExistsError
        self.items[self] = None

    def open(self, mode):
        if mode == "rb":
            return io.BytesIO(self.read_bytes())
        assert mode == "xb" and self not in self.items and self.parent.is_dir()

        class Writer(io.BytesIO):
            def close(stream):
                if not stream.closed:
                    self.items[self] = stream.getvalue()
                super().close()

        return Writer()

    def read_bytes(self):
        return self.items[self]

    def is_dir(self):
        return self in self.items and self.items[self] is None

    def is_file(self):
        return self in self.items and not self.is_dir()

    def is_symlink(self):
        return False

    def stat(self):
        return SimpleNamespace(st_size=len(self.read_bytes()), st_mode=0o600)

    def chmod(self, mode):
        assert mode == 0o600

    def resolve(self):
        return self

    def exists(self):
        return self in self.items


class Offline(unittest.TestCase):
    def setUp(self):
        Tree.items = {}
        self.source = Tree("/source")
        self.target = Tree("/restore")
        self.source.mkdir()
        self.target.mkdir()
        for d in ("editor", "editor/review", "editor/review/threads", "coordination"):
            (self.source / d).mkdir()
        for f in ("main.bundle", "accounts.db", THREAD, "coordination/notes.md"):
            Tree.items[self.source / f] = SECRET

    def test_off_and_no_remote(self):
        for script, action in (("backup.py", "BACKUP"), ("restore.py", "RESTORE")):
            for env in ({}, {"OSOS_" + action + "_ENABLED": "1", "OSOS_BACKUP_REMOTE": "1"}):
                result = command(script, env)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"Disabled", result.stderr)

    def test_encrypted_restore(self):
        with closing(sqlite3.connect(":memory:")) as src, closing(sqlite3.connect(":memory:")) as dst:
            populate(src)
            backup.snapshot(src, dst, accounts=True)
            self.assertEqual(src.execute("SELECT COUNT(*) FROM sessions").fetchone(), (1,))
            Tree.items[self.source / "accounts.db"] = dst.serialize()
        manifest = dict(version=1, inventory=common.inventory(self.source))
        with memory() as tar, memory() as encrypted, memory(PASSPHRASE) as key, memory() as plain:
            common.pack(self.source, manifest, tar)
            tar.seek(0)
            common.crypt(tar, encrypted, key)
            encrypted.seek(0)
            self.assertNotIn(SECRET, encrypted.read())
            encrypted.seek(0)
            common.crypt(encrypted, plain, key, decrypt=True)
            plain.seek(0)
            self.assertEqual(common.unpack(plain, self.target), manifest)
            with memory(b"x" * 40) as wrong, memory() as out:
                encrypted.seek(0)
                with self.assertRaises(subprocess.CalledProcessError):
                    common.crypt(encrypted, out, wrong, decrypt=True)
            encrypted.truncate(40)
            encrypted.seek(0)
            with self.assertRaises(subprocess.CalledProcessError):
                common.crypt(encrypted, plain, key, decrypt=True)
        self.assertEqual((self.target / "data" / THREAD).read_bytes(), SECRET)
        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize((self.target / "data/accounts.db").read_bytes())
            common.check_db(db)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sessions").fetchone(), (0,))
            self.assertEqual(db.execute("SELECT profile FROM grants").fetchone(), (SECRET,))

    def test_missing_thread_digest_and_counts(self):
        listing = common.inventory(self.source)
        for i, change in enumerate(("digest", "counts", "missing")):
            with self.subTest(change=change):
                if change == "counts":
                    listing["counts"]["editor"] = 2
                elif change == "missing":
                    listing["counts"]["editor"] = 1
                    del Tree.items[self.source / THREAD]
                else:
                    Tree.items[self.source / THREAD] = b"changed"
                stream = io.BytesIO()
                common.pack(self.source, dict(version=1, inventory=listing), stream)
                stream.seek(0)
                target = self.target / str(i)
                target.mkdir()
                with self.assertRaises(ValueError):
                    common.unpack(stream, target)
                Tree.items[self.source / THREAD] = SECRET

    def test_links_traversal_and_exclusions(self):
        for name, kind in (("data/file", tarfile.SYMTYPE), ("data/file", tarfile.LNKTYPE),
                           ("data/../file", tarfile.REGTYPE), ("/data/file", tarfile.REGTYPE)):
            stream = io.BytesIO()
            with tarfile.open(fileobj=stream, mode="w") as tar:
                info = tarfile.TarInfo(name)
                info.type = kind
                tar.addfile(info)
            stream.seek(0)
            with self.assertRaises(ValueError):
                common.unpack(stream, self.target)
        for name in ("invites.local.txt", ".privacy-words.txt", "api-token.json", "tokens",
                     "users.local.json", "collab.secret", "practice", "sandbox"):
            self.assertTrue(common.excluded(name))

    def test_build_requires_fresh_output(self):
        Tree.items[self.source / "build-sites.sh"] = SITE
        with patch.object(restore.subprocess, "run") as child, self.assertRaises(ValueError):
            restore.build(self.source)
        self.assertEqual(child.call_args.kwargs["cwd"], self.source)
        self.assertEqual(child.call_args.kwargs["env"]["OSOS_STAGING"], "/source/site/_build/staging")

    def test_require_exact_refs_before_build(self):
        manifest = {"inventory": {"files": []}, "refs": {"refs/heads/main": "a" * 40}}
        mirror = self.target / "main.git"
        with patch.dict(os.environ, OSOS_RESTORE_COMMIT="b" * 40), \
                patch.object(common, "git") as git, patch.object(restore, "build") as build:
            git.return_value = b"a" * 40 + b" refs/heads/main\n"
            with self.assertRaises(ValueError):
                restore.verify(self.target, manifest)
            self.assertIn(call("-C", mirror, "fsck", "--full", "--strict"), git.call_args_list)
            os.environ["OSOS_RESTORE_COMMIT"] = "a" * 40
            manifest["refs"]["refs/tags/paper/v1"] = "c" * 40
            with self.assertRaises(ValueError):
                restore.verify(self.target, manifest)
            build.assert_not_called()

    def test_forge_must_include_a_checked_repository(self):
        forge = self.source / "forge"
        forge.mkdir()
        with self.assertRaises(ValueError):
            common.check_data(self.source, [])
        repo = forge / "paper.git"
        repo.mkdir()
        Tree.items[repo / "HEAD"] = b"ref: refs/heads/main\n"
        with patch.object(common, "git", side_effect=subprocess.CalledProcessError(1, "git")) as git:
            with self.assertRaises(subprocess.CalledProcessError):
                common.check_data(self.source, ["forge/paper.git/HEAD"])
            git.assert_called_once_with("--git-dir", repo, "fsck", "--full", "--strict")

    def test_reject_empty_database(self):
        with closing(sqlite3.connect(":memory:")) as db, closing(sqlite3.connect(":memory:")) as dst:
            with self.assertRaises(ValueError):
                backup.snapshot(db, dst, accounts=True)


class FullDrill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = ROOT.parent / "osos-scratch-backup01"
        if not cls.scratch.exists():
            if not os.access(cls.scratch.parent, os.W_OK):
                raise unittest.SkipTest("BACKUP-01 sibling scratch directory unavailable")
            cls.scratch.mkdir(mode=0o700)
            cls.addClassCleanup(cls.scratch.rmdir)

    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=self.scratch)
        self.addCleanup(temp.cleanup)
        base = self.base = Path(temp.name)
        for label in ("repo", "dest", "work", "notes", "forge", "review/threads"):
            (base / label).mkdir(parents=True)
        self.repo = repo = base / "repo"
        common.git("init", "-b", "main", repo)
        (repo / "build-sites.sh").write_bytes(SITE)
        (repo / "build-sites.sh").chmod(0o700)
        (repo / "index.html").write_text("<html>fixture site</html>")
        self.commit()
        common.git("-C", repo, "tag", "paper/fixture/v1")
        common.git("-C", repo, "branch", "review")
        common.git("clone", "--bare", repo, base / "forge/test.git")
        (base / "notes/CODEX.md").write_bytes(SECRET)
        (base / "notes/ignored.log").write_bytes(SECRET)
        (base / "review/threads/draft.yml").write_bytes(SECRET)
        db = sqlite3.connect(base / "original.db")
        self.addCleanup(db.close)
        db.execute("PRAGMA journal_mode=WAL")
        populate(db)
        (base / "phrase").write_bytes(PASSPHRASE + b"\n")
        (base / "phrase").chmod(0o600)
        config = dict(repo=repo, accounts=base / "original.db", editor={"review": base / "review"},
                      coordination=base / "notes", forge=base / "forge", required=[THREAD])
        (base / "inputs.json").write_text(json.dumps(config, default=str))
        self.env = {"OSOS_BACKUP_ENABLED": "1", "OSOS_RESTORE_ENABLED": "1",
                    "OSOS_BACKUP_PASSFILE": str(base / "phrase"),
                    "OSOS_BACKUP_CONFIG": str(base / "inputs.json"),
                    "OSOS_BACKUP_DEST": str(base / "dest"), "OSOS_BACKUP_WORK": str(base / "work")}

    def commit(self):
        common.git("-C", self.repo, "add", ".")
        common.git("-C", self.repo, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                   "commit", "-m", "AI draft, not reviewed by a person.")

    def seal(self):
        result = command("backup.py", self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        name, _, sha, _, commit, *_ = result.stdout.decode().split()
        archive = self.base / "dest" / name
        self.assertNotIn(SECRET, archive.read_bytes())
        self.assertEqual(archive.stat().st_mode & 0o777, 0o600)
        self.assertFalse(list((self.base / "work").iterdir()))
        return archive, dict(self.env, OSOS_RESTORE_SHA256=sha, OSOS_RESTORE_COMMIT=commit)

    def test_versions_wal_refs_and_build(self):
        archive, env = self.seal()
        (self.base / "review/threads/draft.yml").write_bytes(b"later")
        newer, _ = self.seal()
        self.assertNotEqual(newer, archive)
        target = self.base / "restore"
        result = command("restore.py", env, archive, target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(common.refs(target / "main.git"), common.refs(self.repo))
        self.assertEqual((target / "data" / THREAD).read_bytes(), SECRET)
        self.assertFalse((target / "data/coordination/ignored.log").exists())
        self.assertTrue((target / "data/forge/test.git/HEAD").exists())
        with closing(sqlite3.connect(target / "data/accounts.db")) as db:
            self.assertEqual(db.execute("SELECT profile FROM grants").fetchone(), (SECRET,))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sessions").fetchone(), (0,))
        self.assertNotEqual(command("restore.py", env, archive, target).returncode, 0)
        self.assertEqual((target / "data" / THREAD).read_bytes(), SECRET)
        archive.write_bytes(archive.read_bytes()[:-10])
        self.assertNotEqual(command("restore.py", env, archive, self.base / "bad").returncode, 0)
        self.assertFalse((self.base / "bad").exists())

    def test_no_incomplete_version(self):
        thread = self.base / "review/threads/draft.yml"
        (thread.parent / "other.yml").write_bytes(SECRET)
        thread.unlink()
        self.assertNotEqual(command("backup.py", self.env).returncode, 0)
        thread.symlink_to(self.base / "notes/CODEX.md")
        self.assertNotEqual(command("backup.py", self.env).returncode, 0)
        self.assertFalse(list((self.base / "dest").iterdir()))

    def test_failed_build_and_wrong_commit(self):
        (self.repo / "build-sites.sh").write_text("#!/bin/sh\nexit 1\n")
        self.commit()
        archive, env = self.seal()
        target = self.base / "restore"
        for settings in (dict(env, OSOS_RESTORE_COMMIT="0" * 40), env):
            self.assertNotEqual(command("restore.py", settings, archive, target).returncode, 0)
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
