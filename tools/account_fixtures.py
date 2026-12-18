"""Private credentials for fictional reviewers in an upgraded scratch store."""
import json
import os
from pathlib import Path
import secrets
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "editor"))
import accounts
import identity


def write_private(path, value):
    if path.resolve().is_relative_to(ROOT):
        raise SystemExit("Choose a private file outside the checkout.")
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(value + "\n")


def create(n, out, db_path=None):
    if n < 1:
        raise SystemExit("Choose a positive number.")
    if not (db_path or accounts.DB):
        raise SystemExit("Use an upgraded scratch database.")
    with accounts.connect(db_path, write=True) as db:
        if not accounts.platform(db):
            raise SystemExit("Migrate the scratch database first.")
        users = {}
        words = "lan ri ven sol dar mir kel tor avi noa fen".split()
        for _ in range(n):
            name = " ".join("".join(secrets.choice(words) for _ in range(3)).title() for _ in range(2))
            handle = name.lower().replace(" ", "-")
            password = identity.secret()
            uid = identity.grant(db, "reviewer", ["Open science paper"])
            identity.provision(db, uid, handle, name, password, test=True)
            db.execute("UPDATE accounts SET projects=? WHERE id=?", ('["open-science-civic-tech"]', uid))
            users[handle] = password
        write_private(out, json.dumps(users))
