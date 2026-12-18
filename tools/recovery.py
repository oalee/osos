"""Offline recovery of a frozen local export. AI draft, not reviewed by a person."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Protocol

import yaml


class RemoteStorage(Protocol):
    """Implement only after independent storage and key custody are approved."""
    def put_encrypted(self, archive: Path, sha256: str) -> str: ...
    def checksum(self, version: str) -> str: ...
    def download(self, version: str, destination: Path) -> None: ...


REMOTE: RemoteStorage | None = None
DEFAULT = Path(__file__).resolve().parents[1] / "deploy/recovery.json"
REPOS = {"platform", "projects", "review"}
GROUPS = REPOS | set("forge editor grants drafts threads records queue assets releases withdrawals".split())


def require(condition):
    if not condition:
        raise ValueError("incomplete or inconsistent recovery set")


def inventory(path):
    groups = json.loads(path.read_text())
    require(set(groups) == GROUPS)
    files = set()
    for group, entries in groups.items():
        require(entries and isinstance(entries, dict if group in REPOS else list))
        for name in entries:
            p = Path(name)
            require(not p.is_absolute() and '..' not in p.parts and name == p.as_posix()
                    and name not in files and p.name and p.name not in
                    {'invites.local.txt', '.privacy-words.txt', 'users.local.json'})
            files.add(name)
            if group in REPOS:
                require(isinstance(entries[name], list) and entries[name])
    return groups, files


def fingerprint(root, files):
    require(root.is_dir() and not root.is_symlink())
    found = {}
    for folder, dirs, names in os.walk(root, onerror=raise_error):
        for name in dirs + names:
            p = Path(folder, name)
            require(not p.is_symlink())
        for name in names:
            p = Path(folder, name)
            key = p.relative_to(root).as_posix()
            require(key in files and p.is_file() and p.stat().st_nlink == 1)
            require(p.stat().st_size or key.endswith('.jsonl'))
            with p.open('rb') as stream:
                found[key] = hashlib.file_digest(stream, "sha256").hexdigest()
    require(found.keys() == files)
    return found


def raise_error(error):
    raise error


def git(*args):
    return subprocess.run(["git", *args], env=dict(PATH=os.environ["PATH"],
                          GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                          GIT_ALLOW_PROTOCOL="file"), check=True,
                          capture_output=True, text=True).stdout


def check_state(root, groups, scratch):
    refs = {}
    for group in sorted(REPOS):
        for name, required in groups[group].items():
            bundle = (root / name).absolute()
            repo = scratch / str(len(refs))
            git("clone", "--mirror", bundle, repo)
            git("-C", repo, "fsck", "--full", "--strict")
            heads = dict(line.split()[::-1] for line in git("-C", repo, "show-ref").splitlines())
            require(set(required) <= heads.keys())
            refs[name] = heads
    for name in groups["threads"]:
        path = root / name
        if name.endswith(".threads.jsonl"):
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            require(rows and all(row["id"] for row in rows))
        else:
            record = yaml.safe_load(path.read_text())
            extra = record["extra"]
            require(record["kind"] == "comment" and extra["thread"]["id"] == path.stem
                    and name.endswith("/" + extra["doc"] + "/" + path.name))
    for group in ("editor", "grants"):
        for name in groups[group]:
            require(json.loads((root / name).read_text()))
    return refs


def run(action, source, manifest, policy=DEFAULT, parent=None):
    groups, files = inventory(policy)
    hashes = fingerprint(source, files)
    if action != "seal":
        expected = json.loads(manifest.read_text())
        require(expected["files"] == hashes and expected["inventory"] == groups)
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        scratch = Path(tmp)
        root = source
        if action == "restore":
            root = scratch / "state"
            for name in files:
                dest = root / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source / name, dest, follow_symlinks=False)
            require(fingerprint(root, files) == hashes)
        refs = check_state(root, groups, scratch)
        if action == "seal":
            require(not manifest.resolve().is_relative_to(source.resolve()))
            with manifest.open("x") as stream:
                json.dump(dict(files=hashes, inventory=groups, refs=refs), stream, sort_keys=True)
        else:
            require(expected["refs"] == refs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "verify", "restore"))
    parser.add_argument("source", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--inventory", type=Path, default=DEFAULT)
    parser.add_argument("--scratch-parent", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    start = time.monotonic()
    try:
        run(args.action, args.source, args.manifest, args.inventory, args.scratch_parent)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, yaml.YAMLError):
        sys.exit("Recovery check failed")
    print(f"{args.action} passed in {time.monotonic() - start:.2f}s (local only)")
