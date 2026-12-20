#!/usr/bin/env python3
"""Seal one local recovery version. AI draft, not reviewed by a person."""
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import sys
import tempfile

from common import (check_data, check_db, crypt, database, digest, excluded, git,
                    inventory, pack, passfile, path, refs, require, run, safe, verify_bundle)


def snapshot(source, dest, accounts=False):
    # The same online backup API as sqlite3 .backup, including committed WAL pages.
    source.backup(dest)
    dest.execute("PRAGMA journal_mode=DELETE")
    if accounts and dest.execute(
            "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='sessions'").fetchone():
        dest.execute("PRAGMA secure_delete=ON")
        with dest:
            dest.execute("DELETE FROM sessions")
        dest.execute("VACUUM")
    check_db(dest)


def copy_file(src, dst, accounts=False):
    require(src.is_file() and not src.is_symlink())
    # Local clones can share Git objects. Other hard links could alias excluded files.
    require(src.stat().st_nlink == 1 or any(
        p.name == "objects" and p.parent.name.endswith(".git") for p in src.parents))
    if accounts or database(dst.name):
        with closing(sqlite3.connect(src.as_uri() + "?mode=ro", uri=True)) as source, \
                closing(sqlite3.connect(dst)) as dest:
            snapshot(source, dest, accounts)
    else:
        shutil.copy(src, dst, follow_symlinks=False)


def collect(src, dst, *, notes=False):
    dst.mkdir()
    with os.scandir(src) as entries:
        for entry in entries:
            name = entry.name
            if excluded(name) or name.endswith(".key") or (notes and not name.endswith(".md")):
                continue
            if src.name.endswith(".git") and name == "worktrees":
                # This host's registrations hold absolute paths. Save the branches
                # and the actual copy directories separately.
                continue
            safe(name)
            item = Path(entry.path)
            require(not entry.is_symlink())
            if entry.is_dir():
                require(not notes)
                collect(item, dst / name)
            elif name == ".git":
                # Never follow linked worktree pointers to the original host.
                continue
            elif name.endswith(("-wal", "-shm", "-journal")) and database(name.rsplit("-", 1)[0]):
                require(item.with_name(name.rsplit("-", 1)[0]).is_file())
            else:
                copy_file(item, dst / name)


def capture(data, config, sources):
    data.mkdir()
    print("Checking Git bundle", file=sys.stderr)
    repo = sources["repo"]
    require(git("-C", repo, "rev-parse", "--show-toplevel").strip() == os.fsencode(repo))
    heads = refs(repo)
    require("refs/heads/main" in heads)
    git("-C", repo, "bundle", "create", data / "main.bundle", "--all")
    require(refs(repo) == heads)
    verify_bundle(data / "main.bundle", data.parent / "check.git", heads)
    print("Copying private stores and checking inventory", file=sys.stderr)
    copy_file(sources["accounts"], data / "accounts.db", accounts=True)
    collect(sources["coordination"], data / "coordination", notes=True)
    (data / "editor").mkdir()
    for label, src in sources.items():
        if label.startswith("editor/") or label == "forge":
            collect(src, data / label)
    listing = inventory(data)
    for label in sources.keys() - {"repo", "accounts"}:
        require(any(name.startswith(label + "/") for name in listing["files"]))
    for name in config["required"]:
        require(name in listing["files"])
    check_data(data, listing["files"])
    return dict(version=1, inventory=listing, refs=heads)


def inputs(config, work, dest, key):
    require({"repo", "accounts", "editor", "coordination", "required"} <= config.keys()
            <= {"repo", "accounts", "editor", "coordination", "required", "forge"})
    require(config["editor"] and isinstance(config["required"], list))
    sources = {k: path(config[k]) for k in ("repo", "accounts", "coordination")}
    for label, value in config["editor"].items():
        require(re.fullmatch("[a-z][a-z0-9_-]*", label))
        sources["editor/" + label] = path(value)
    if "forge" in config:
        sources["forge"] = path(config["forge"])
    for label, src in sources.items():
        require(src.is_file() if label == "accounts" else src.is_dir())
        for other in (work, dest, key):
            require(not other.is_relative_to(src) and not src.is_relative_to(other))
    require(all(a == b or not a.is_relative_to(b) for a in sources.values() for b in sources.values())
            and len(set(sources.values())) == len(sources))
    return sources


def backup():
    dest = path(os.environ["OSOS_BACKUP_DEST"])
    work = path(os.environ["OSOS_BACKUP_WORK"])
    key = passfile()
    require(dest.is_dir() and work.is_dir() and not work.is_relative_to(dest)
            and not dest.is_relative_to(work) and not key.is_relative_to(dest)
            and not key.is_relative_to(work))
    config = json.loads(path(os.environ["OSOS_BACKUP_CONFIG"]).read_bytes())
    sources = inputs(config, work, dest, key)
    with tempfile.TemporaryDirectory(dir=work) as folder:
        tmp = Path(folder)
        data = tmp / "data"
        manifest = capture(data, config, sources)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        name = f"osos-{stamp}-{secrets.token_hex(8)}.tar.gpg"
        print("Encrypting local archive", file=sys.stderr)
        # Plaintext never touches the destination. Publish without replacing a version.
        with tempfile.TemporaryFile(dir=tmp) as plain, key.open("rb") as secret, \
                tempfile.NamedTemporaryFile(dir=dest, suffix=".partial") as encrypted:
            pack(data, manifest, plain)
            plain.seek(0)
            crypt(plain, encrypted, secret)
            os.fsync(encrypted.fileno())
            encrypted.seek(0)
            checksum = digest(encrypted)
            os.link(encrypted.name, dest / name)
    print(name, "sha256", checksum, "main", manifest["refs"]["refs/heads/main"],
          "files", len(manifest["inventory"]["files"]), "forge", "forge" in sources)


if __name__ == "__main__":
    run("BACKUP", backup)
