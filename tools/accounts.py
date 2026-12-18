"""Offline platform account administration. Use a stopped, private snapshot."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
from urllib.parse import urlsplit
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "editor"))
import accounts
import identity as ids
import account_fixtures


def export(db, repo):
    """Dedicated profile checkout only. Never publish or push."""
    import yaml
    def git(*args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        return subprocess.check_output(["git", "-C", repo, "-c", "core.hooksPath=/dev/null",
                                        "-c", "commit.gpgsign=false", *args], text=True, env=env)
    if Path(git("rev-parse", "--show-toplevel").strip()) != repo or git("status", "--porcelain"):
        raise ValueError("Use a clean dedicated checkout")
    for uid, handle, name, about, fa, test, deleted in db.execute(
            "SELECT id,handle,display_name,about,about_fa,test,deleted FROM accounts WHERE dirty AND NOT pending"):
        if not ids.HANDLE.fullmatch(handle) or not ids.public(name, 60):
            raise ValueError("Invalid public account")
        path = repo/"site/people"/(handle+".yml")
        if path.is_symlink() or (path.exists() and path.stat().st_nlink != 1) or path.resolve().parent != repo.resolve()/"site/people":
            raise ValueError("Unsafe profile destination")
        if path.exists() and not yaml.safe_load(path.read_text()).get("platform_account"):
            raise ValueError("Reserved profile")
        data = dict(id=handle, platform_account=True, display_name=name, pseudonym=True, former=bool(deleted),
                    about=about, about_fa=fa, projects=ids.public_projects(db, uid), test=bool(test),
                    role="Test account" if test else "Contributor",
                    show=dict(commits=True, pages=False, records=False, hours=False, finances=False))
        if deleted and name == ids.FORMER:
            if path.exists():
                git("rm", "-q", "--", str(path))
        else:
            path.write_text(yaml.safe_dump(data, allow_unicode=True))
            git("add", "--", str(path))
        if git("diff", "--cached", "--name-only"):
            git("-c","user.name=OSOS Platform","-c","user.email=platform@invalid",
                "commit","-q","-m",f"Profile credited to {name}\n\nAI draft, not reviewed by a person.", "--", str(path))
        db.execute("UPDATE accounts SET dirty=0 WHERE handle=?", (handle,))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["migrate","create-author","invite","testusers","export"])
    parser.add_argument("--db", default=accounts.DB, type=Path)
    parser.add_argument("--source", type=Path, help="legacy JSON snapshot for new database")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--repo", type=Path)
    parser.add_argument("--origin", default="https://ososcience.duckdns.org")
    parser.add_argument("--project", action="append", help="Editor root label, repeatable")
    parser.add_argument("--role", choices=["reader", "reviewer", "author", "maintainer"], default="reviewer")
    a = parser.parse_args()
    if not a.db:
        parser.error("--db or OSOS_EDITOR_DB required")
    if a.command == "migrate":
        if not a.apply:
            if a.source:
                count = len(json.loads(a.source.read_text())["users"])
            elif a.db.exists():
                with sqlite3.connect(a.db.resolve().as_uri()+"?mode=ro", uri=True) as db:
                    count = db.execute("SELECT count(*) FROM grants").fetchone()[0]
            else:
                count = 0
            print(f"Dry run, {count} grants. Upgrade expires sessions. Spent links require renewal.")
            return
        if a.source:
            accounts.migrate(a.source, a.db, platform_accounts=True)
        elif not a.db.exists():
            os.close(os.open(a.db, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
            with accounts.connect(a.db, True) as db:
                accounts.initialize(db)
        with accounts.connect(a.db, True) as db:
            ids.upgrade(db)
        return
    if a.command == "testusers":
        if not a.out:
            parser.error("--out required")
        return account_fixtures.create(2, a.out, a.db)
    with accounts.connect(a.db, True) as db:
        if a.command == "export":
            if not a.repo:
                parser.error("--repo required")
            return export(db, a.repo.resolve())
        if not a.out:
            parser.error("--out required")
        author = a.command == "create-author"
        origin = urlsplit(a.origin)
        if author and (origin.scheme != "https" or not origin.hostname or origin.username is not None
                       or origin.path.strip("/") or origin.query or origin.fragment):
            parser.error("Use an HTTPS origin")

        uid = ids.grant(db, "author", a.project or ["*"]) if author else None
        if not author and a.project:
            uid = ids.grant(db, a.role, a.project)
        code = ids.secret()
        db.execute("INSERT INTO invites VALUES(?,?,?)", (ids.digest(code), uid, time.time()+86400))
        account_fixtures.write_private(a.out, a.origin.rstrip("/")+"/edit/i/"+code if author else code)


if __name__ == "__main__":
    main()
