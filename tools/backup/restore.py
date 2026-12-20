#!/usr/bin/env python3
"""Restore a selected version into a fresh private directory and test its build."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from common import check_data, crypt, digest, git, passfile, path, require, run, unpack, verify_bundle


def build(repo):
    stage = repo / "site/_build/staging"
    script = repo / "build-sites.sh"
    require(script.is_file() and not script.is_symlink() and stage.resolve() == stage
            and not stage.exists() and not stage.with_suffix(".new").exists())
    home = repo.parent / "build-home"
    home.mkdir()
    env = dict(PATH=os.environ["PATH"], HOME=str(home), TMPDIR=str(home),
               OSOS_STAGING=str(stage), PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([script], cwd=repo, env=env, check=True, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for name in (".build-ok", "html/en/index.html"):
        p = stage / name
        require(p.resolve() == p and p.is_file() and p.stat().st_size)


def verify(work, manifest):
    print("Checking databases and repositories", file=sys.stderr)
    data = work / "data"
    check_data(data, manifest["inventory"]["files"])
    mirror = work / "main.git"
    verify_bundle(data / "main.bundle", mirror, manifest["refs"])
    expected = os.environ["OSOS_RESTORE_COMMIT"]
    require(manifest["refs"]["refs/heads/main"] == expected)
    repo = work / "site-source"
    git("clone", "--no-local", "--branch", "main", mirror, repo)
    require(git("-C", repo, "rev-parse", "HEAD").decode().strip() == expected)
    print("Building restored site", file=sys.stderr)
    build(repo)


def restore():
    require(len(sys.argv) == 3)
    archive = path(sys.argv[1])
    require(archive.is_file())
    target = Path(sys.argv[2])
    require(target.name not in {"", ".", ".."} and path(target.parent) == target.parent)
    key = passfile()
    target.mkdir(mode=0o700)
    try:
        print("Checking archive and inventory", file=sys.stderr)
        with archive.open("rb") as src, key.open("rb") as secret, \
                tempfile.TemporaryFile(dir=target) as plain:
            require(digest(src) == os.environ["OSOS_RESTORE_SHA256"])
            src.seek(0)
            crypt(src, plain, secret, decrypt=True)
            plain.seek(0)
            manifest = unpack(plain, target)
        verify(target, manifest)
    except BaseException:
        shutil.rmtree(target)
        raise
    print("restore verified", len(manifest["inventory"]["files"]), "files")


if __name__ == "__main__":
    run("RESTORE", restore)
