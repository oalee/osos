"""Local editor store owner commands for temporary reviewer invitations."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import time

import accounts
import auth
import proposals


def create(args):
    cfg = json.loads(args.config.read_text())
    matches = [r for r in cfg["roots"] if r["label"] == args.root]
    if len(matches) != 1 or args.root == "*" or not args.root.strip():
        raise ValueError("Choose one configured root")
    path = matches[0]["path"]
    if args.root in proposals.wlf.SECTIONS or proposals.forbidden(args.root, path, Path(path).resolve()):
        raise ValueError("WLF guest access is forbidden")
    if args.days <= 0 or not args.note.strip():
        raise ValueError("Provide positive days and a nonempty note")
    host = cfg.get("public_host", "ososcience.duckdns.org")
    expires = time.time() + args.days * 86400
    # Reserve a new private file before issuing any grant. Never follow a symlink.
    fd = os.open(args.out, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    uid = None
    try:
        with os.fdopen(fd, "w") as out:
            os.fchmod(fd, 0o600)
            uid, token = auth.create_guest(roots=[args.root], expires=expires, note=args.note)
            out.write(f"https://{host}/edit/i/{token}\n")
    except BaseException:
        if uid:
            auth.revoke(uid)
        args.out.unlink(missing_ok=True)
        raise
    print(uid)


def listing():
    for user in auth.load()["users"].values():
        if user.get("guest"):
            row = {k: user.get(k) for k in ("id", "created", "expires", "note", "revoked")}
            row["root"] = ", ".join(user["roots"])
            print(json.dumps(row, ensure_ascii=False))


def revoke(uid):
    with auth.edit() as data:
        guests = {k: u for k, u in data["users"].items() if u.get("guest")}
        if uid is not None and uid not in guests:
            raise ValueError("Unknown guest")
        targets = {uid} if uid is not None else {k for k, u in guests.items() if auth.expired(u)}
        for key in targets:
            guests[key]["revoked"] = True
        data["sessions"] = {k: s for k, s in data["sessions"].items() if s["uid"] not in targets}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("create")
    new.add_argument("--config", type=Path, default=auth.HERE / "config.json")
    new.add_argument("--root", required=True)
    new.add_argument("--days", type=int, required=True)
    new.add_argument("--note", required=True)
    new.add_argument("--out", type=Path, required=True)
    commands.add_parser("list")
    commands.add_parser("revoke").add_argument("id")
    commands.add_parser("revoke-expired")
    args = parser.parse_args()
    store = Path(accounts.DB or auth.USERS)
    try:
        owner = store if store.exists() else store.parent
        if owner.stat().st_uid != os.geteuid():
            parser.error("Only the editor store owner can run this command")
        if args.command == "create":
            create(args)
        elif args.command == "list":
            listing()
        else:
            revoke(getattr(args, "id", None))
    except (OSError, sqlite3.Error, KeyError, OverflowError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
