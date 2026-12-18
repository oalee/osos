#!/usr/bin/env python3
"""Local operator commands for fictional open-science reviewers."""
import argparse
from contextlib import closing
import json
import os
import re
from pathlib import Path
import secrets
import sqlite3

import yaml
import invite
from invite import auth
import comments
import marks
import proposals
import review

LABEL = "Open science paper"
SLUG = "open-science-civic-tech"
DOC = SLUG + "-paper.md"
FID = LABEL + "/" + DOC
PEOPLE = invite.ROOT / "site/people"


def create(n):
    if n < 1:
        raise SystemExit("Choose a positive number.")
    taken = {u["name"] for u in auth.load()["users"].values()}
    template = yaml.safe_load((PEOPLE / "linden-dunmore.yml").read_text())
    while n:
        def word():
            return ''.join(secrets.choice("lan ri ven sol dar mir kel tor avi noa fen".split())
                           for _ in range(3)).title()
        name = word() + " " + word()
        slug = name.lower().replace(" ", "-")
        path = PEOPLE / (slug + ".yml")
        if name in taken or path.exists():
            continue
        with path.open("x") as out:
            yaml.safe_dump(dict(template, id=slug, display_name=name), out, allow_unicode=True)
        uid, _ = auth.create(name, "reviewer", [LABEL], FID)
        with auth.edit() as data:
            data["users"][uid]["test_account"] = True
        print("Created", name)
        taken.add(name)
        n -= 1


def reviewers():
    return [u for u in auth.load()["users"].values() if auth.test_account(u)]


def links(path):
    # A hash cannot recover an old link. Rotate in place to preserve ownership.
    users = [u for u in reviewers() if not u.get("account") and not u["revoked"] and not auth.expired(u)]
    if not users:
        raise SystemExit("No active test reviewers.")
    if path.resolve().is_relative_to(invite.ROOT):
        raise SystemExit("Choose a new private file outside the checkout.")
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as out:
        os.fchmod(out.fileno(), 0o600)
        for u in users:
            invite.write_link(out, u["name"], auth.renew(u["id"], test_only=True))


def cleanup(cfg, apply=False):
    """Run offline with exclusive access. Leave decided work and public Git alone."""
    rd = Path(cfg["review_dir"])
    root = next(Path(r["path"]) for r in cfg["roots"] if r["label"] == LABEL)
    ids = {u["id"] for u in reviewers()}
    base = rd / "threads"
    directory = base / FID
    pending = []
    threads = review.Threads(rd, initialize=False)
    for t in threads.load(FID).values():
        if t.get("uid") in ids and t["status"] == "open":
            print(t["kind"], t["id"])
            pending.append(t["id"])
    if apply and pending:
        threads = review.Threads(rd)
        records = threads.load(FID)
        draft = marks.Draft(rd, FID, root / DOC)
        old = draft.read(lambda *_: ("", True))
        for key in pending:
            t = records[key]
            if t["status"] != "open" or t.get("uid") not in ids:
                raise RuntimeError("Review changed. Run cleanup again.")
            if t["kind"] == "suggestion":
                t.update(status="rejected", reason="Test finished")
            elif t["kind"] != "change":
                t.update(status="resolved")
            t.update(closed=review.now(), closed_by="Test cleanup")
        for key in pending:
            proposals.refresh(records, key)
        new = proposals.unmark(old, [k for k in pending if records[k]["kind"] == "suggestion"])

        def remove_comments(match):
            ids = review.ID_MARK.findall(match[0])
            if not any(key in pending for key in ids):
                return match[0]
            if match[5] is not None:
                keep = "".join("{>>" + key + "<<}" for key in ids if key not in pending)
                return "{==" + match[5] + "==}" + keep if keep else match[5]
            return "" if match[7] in pending else match[0]

        new = review.RE.sub(remove_comments, new)
        if marks.clean(old) != marks.clean(new):
            raise RuntimeError("Review manually. Cleanup would change the paper.")
        if new != old:
            draft.snapshot(new)
        threads.write(FID, records, "Test cleanup", "Close test reviews")
    for path in (directory / "paragraphs").glob("*.json"):
        row = json.loads(path.read_text())
        if row.get("test_account") and row["state"] == "open":
            print("paragraph", row["kind"], row["id"])
            if apply:
                row.update(state="resolved", decision=dict(author="Test cleanup", time=review.now()))
                comments.save(base, path, row, "Test cleanup")
    db = rd / "reader-reports/reports.sqlite"
    if db.exists():
        uri = db.resolve().as_uri() + ("?mode=rw" if apply else "?mode=ro")
        with closing(sqlite3.connect(uri, uri=True)) as conn, conn:
            for i, body in conn.execute("SELECT rowid,body FROM reports WHERE state='waiting'").fetchall():
                if json.loads(body).get("test_account"):
                    print("report", i)
                    if apply:
                        conn.execute("UPDATE reports SET state='declined' WHERE rowid=? AND state='waiting'", (i,))
    for label, copy in proposals.load(rd).items():
        if copy.get("root") == LABEL and copy["uid"] in ids:
            print("copy", label)
            copies = Path(cfg["proposals"].get("dir") or rd.parent / "osos-copies").resolve()
            if (not re.fullmatch(r"[a-f0-9]{6}", copy["id"]) or "/" in label
                    or Path(copy["dir"]).resolve() != copies / copy["id"]
                    or Path(copy["root_path"]).resolve() != copies / "_mirror" / SLUG
                    or not copy["branch"].startswith("copy/")):
                raise SystemExit("Unexpected copy location. Inspect the registry.")
            if apply and not proposals.discard(rd, label):
                raise SystemExit("Could not discard copy")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    new = sub.add_parser("create")
    new.add_argument("n", type=int)
    new.add_argument("--out", type=Path, help="Create platform accounts with passwords in a new private file")
    for command in ("links", "reset"):
        sub.add_parser(command).add_argument("--out", type=Path, required=True)
    clean = sub.add_parser("cleanup")
    clean.add_argument("--config", type=Path, default=invite.ROOT / "editor/config.json")
    clean.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.cmd == "create":
        if args.out:
            import account_fixtures
            return account_fixtures.create(args.n, args.out)
        if auth.accounts.enabled():
            parser.error("Use --out on a platform database")
        create(args.n)
    elif args.cmd == "cleanup":
        cleanup(json.loads(args.config.read_text()), args.apply)
    else:
        links(args.out)


if __name__ == "__main__":
    main()
