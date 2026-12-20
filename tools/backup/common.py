"""Private, local backup format and checks. AI draft, not reviewed by a person."""
from collections import Counter
from contextlib import closing
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tarfile


def require(ok):
    if not ok:
        raise ValueError("backup check failed")


def path(value):
    p = Path(value)
    require(p.is_absolute() and p.resolve(strict=True) == p and not excluded(p.name))
    return p


def enabled(name):
    return os.getenv("OSOS_" + name + "_ENABLED") == "1"


def run(action, operation):
    os.umask(0o077)
    if not enabled(action) or os.getenv("OSOS_BACKUP_REMOTE") or os.getenv("BACKUP_REMOTE"):
        sys.exit("Disabled. Only explicitly enabled local operations are supported.")
    try:
        operation()
    except Exception:
        # Never forward a database error, private pathname or child process output.
        sys.exit(action.lower() + " failed")


def excluded(name):
    lower = name.lower()
    return (lower in {"invites.local.txt", ".privacy-words.txt", "users.local.json",
                      "collab.secret", "sessions", "sessions.json", ".env", ".ssh",
                      "sandbox", "osos-sandbox", "practice", "__pycache__", "node_modules"}
            or re.search(r"(^|[._-])tokens?([._-]|$)", lower)
            or lower.endswith((".secret", ".pem")))


def passfile():
    key = path(os.environ["OSOS_BACKUP_PASSFILE"])
    info = key.stat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not info.st_mode & 0o077)
    return key


def crypt(source, target, key, *, decrypt=False):
    """Use a separate descriptor for the passphrase. No keyring or agent."""
    secret = os.pread(key.fileno(), 1026, 0).removesuffix(b"\n")
    require(32 <= len(secret) <= 1024 and all(33 <= c <= 126 for c in secret))
    os.lseek(key.fileno(), 0, os.SEEK_SET)
    args = ["gpg", "--no-options", "--batch", "--no-autostart", "--no-keyring",
            "--no-random-seed-file", "--no-symkey-cache", "--pinentry-mode", "loopback",
            "--passphrase-fd", str(key.fileno()), "--status-fd", "2", "--output", "-"]
    if decrypt:
        args += ["--decrypt"]
    else:
        args += ["--s2k-count", "65011712", "--cipher-algo", "AES256", "--symmetric"]
    result = subprocess.run(args, stdin=source, stdout=target, stderr=subprocess.PIPE,
                            pass_fds=(key.fileno(),), check=True,
                            env={"PATH": os.environ["PATH"], "GNUPGHOME": "/nonexistent"})
    status = result.stderr.splitlines()
    if decrypt:
        require(status.count(b"[GNUPG:] GOODMDC") == 1
                and status.count(b"[GNUPG:] DECRYPTION_OKAY") == 1)
    else:
        require(b"[GNUPG:] END_ENCRYPTION" in status)


def git(*args):
    env = dict(PATH=os.environ["PATH"], GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file", GIT_NO_LAZY_FETCH="1",
               GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1")
    return subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], env=env,
                          stdin=subprocess.DEVNULL, capture_output=True, check=True).stdout


def refs(repo):
    return dict(line.split(" ", 1)[::-1] for line in
                git("-C", repo, "show-ref").decode().splitlines())


def verify_bundle(bundle, mirror, expected):
    git("clone", "--mirror", bundle, mirror)
    git("-C", mirror, "fsck", "--full", "--strict")
    require(refs(mirror) == expected)


def check_db(db):
    require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            and db.execute("SELECT 1 FROM sqlite_schema WHERE type='table' LIMIT 1").fetchone())


def database(name):
    return Path(name).suffix.lower() in {".db", ".sqlite", ".sqlite3"}


def check_data(root, files):
    repositories = set()
    for name in files:
        p = root / name
        if database(name):
            with closing(sqlite3.connect(p.as_uri() + "?immutable=1&mode=ro", uri=True)) as db:
                check_db(db)
        if p.name == "HEAD" and (p.parent.name.endswith(".git") or
                                 (p.parent / "objects").is_dir()):
            repositories.add(p.parent)
    for p in root.rglob("*.git"):
        require(p in repositories)
    if (root / "forge").exists():
        require(any(p.is_relative_to(root / "forge") for p in repositories))
    for repo in repositories:
        git("--git-dir", repo, "fsck", "--full", "--strict")


def safe(name):
    p = Path(name)
    require(p.parts and p.as_posix() == name and not p.is_absolute()
            and ".." not in p.parts and not any(map(excluded, p.parts))
            and p.name not in {"alternates", "http-alternates", "commondir"})
    return p


def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(root):
    files = {}
    for p in root.rglob("*"):
        require(not p.is_symlink())
        if p.is_dir():
            continue
        name = p.relative_to(root).as_posix()
        safe(name)
        with p.open("rb") as src:
            files[name] = digest(src)
    counts = dict(Counter(name.split("/")[0] for name in files))
    require({"main.bundle", "accounts.db", "editor", "coordination"} <= counts.keys())
    return {"files": files, "counts": counts}


def pack(root, manifest, stream):
    with tarfile.open(fileobj=stream, mode="w") as tar:
        # Keep directory structure and executable bits, omit host ownership and times.
        for item in [root, *sorted(root.rglob("*"))]:
            info = tarfile.TarInfo(("data" / item.relative_to(root)).as_posix())
            if item.is_dir():
                info.type = tarfile.DIRTYPE
                info.mode = 0o700
                tar.addfile(info)
            else:
                details = item.stat()
                info.size = details.st_size
                info.mode = 0o700 if details.st_mode & 0o100 else 0o600
                with item.open("rb") as src:
                    tar.addfile(info, src)
        encoded = json.dumps(manifest, sort_keys=True).encode()
        info = tarfile.TarInfo("manifest.json")
        info.size = len(encoded)
        tar.addfile(info, BytesIO(encoded))


def unpack(stream, work):
    # Decryption must finish successfully before parsing any archive member.
    with tarfile.open(fileobj=stream, mode="r:") as tar:
        for member in tar:
            name = safe(member.name)
            require(name.parts[0] == "data" or member.name == "manifest.json")
            out = work / name
            if member.isdir():
                out.mkdir()
            else:
                require(member.isreg())
                with tar.extractfile(member) as src, out.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
                out.chmod(0o700 if member.mode & 0o100 else 0o600)
    manifest = json.loads((work / "manifest.json").read_bytes())
    require(manifest["version"] == 1 and manifest["inventory"] == inventory(work / "data"))
    return manifest
