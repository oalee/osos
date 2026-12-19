"""Offline platform account administration. Use a stopped, private snapshot."""
import argparse
import json
import yaml
from contextlib import closing
import tempfile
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
import proposals


def issue_invitation(db, role, projects):
    """Call inside the caller's write transaction. Only the digest persists."""
    if (role not in ("reader", "reviewer", "co_writer", "author", "maintainer")
            or any(not p or p.strip() != p or proposals.forbidden(p)
                   or (p == "*" and role != "author") for p in projects or ())):
        raise ids.Refused
    uid = ids.grant(db, role, projects) if projects else None
    code = ids.secret()
    db.execute("INSERT INTO invites VALUES(?,?,?)", (ids.digest(code), uid, time.time()+86400))
    return uid, code


def export(db, repo):
    """Dedicated profile checkout only. Never publish or push."""
    def git(*args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        return subprocess.check_output(["git", "-C", repo, "-c", "core.hooksPath=/dev/null",
                                        "-c", "commit.gpgsign=false", *args], text=True, env=env)
    if Path(git("rev-parse", "--show-toplevel").strip()) != repo or git("status", "--porcelain"):
        raise ValueError("Use a clean dedicated checkout")
    for uid, handle, name, about, fa, test, deleted, listed, created, ai, removed in db.execute(
            """SELECT id,handle,display_name,about,about_fa,test,deleted,listed,created,ai,removed
               FROM accounts LEFT JOIN self_registered ON uid=id
               WHERE dirty AND NOT pending AND (uid IS NULL OR admitted OR removed)
                 AND (NOT disabled OR removed OR deleted)"""):
        if not ids.valid_handle(handle) or not ids.public(name, 60):
            raise ValueError("Invalid public account")
        path = repo/"site/people"/(handle+".yml")
        if path.is_symlink() or (path.exists() and path.stat().st_nlink != 1) or path.resolve().parent != repo.resolve()/"site/people":
            raise ValueError("Unsafe profile destination")
        existing = yaml.safe_load(path.read_text()) if path.exists() else {}
        if path.exists() and (not isinstance(existing, dict) or existing.get("id") != handle):
            raise ValueError("Invalid profile destination")
        curated = path.exists() and not existing.get("platform_account")
        if curated and (existing.get("id") != handle or not ids.account_names.owns(db, uid, handle)):
            raise ValueError("Reserved profile")
        roles = ids.public_roles(db, uid)
        _, left, prefs = ids.settings(db, uid)
        data = dict(id=handle, platform_account=True, display_name=name, pseudonym=True, former=bool(deleted),
                    about=ids.biography(about), about_fa=ids.biography(fa), listed=bool(listed),
                    projects=sorted(roles), roles=roles, test=bool(test), ai=bool(ai),
                    joined=time.strftime("%Y-%m", time.gmtime(created)),
                    role="Test account" if test else "Contributor",
                    show=dict(commits=True, pages=False, records=False, hours=False, finances=False))
        if curated:
            # Keep editorial visibility settings and the static reservation.
            data.pop("platform_account")
            data.update({k: existing[k] for k in ("show", "role", "pseudonym") if k in existing})
        if left:
            data["left"] = left
            data["show"].update(active=False, hours=False, finances=False)
        if prefs:
            data["languages"] = [lang for lang in ("en", "fa") if prefs.get(lang)]
            data["show"].update(active=not prefs.get("hide_active"), comments=not prefs.get("hide_comments"),
                                hours=prefs.get("hours", False), finances=prefs.get("finances", False))
        if removed or (deleted and name == ids.FORMER):
            if path.exists():
                git("rm", "-q", "--", str(path))
        else:
            path.write_text(yaml.safe_dump(data, allow_unicode=True))
            git("add", "--", str(path))
        if git("diff", "--cached", "--name-only"):
            git("-c","user.name=OSOS Platform","-c","user.email=platform@invalid",
                "commit","-q","-m",f"Profile credited to {name}\n\nAI draft, not reviewed by a person.", "--", str(path))
        if not removed:
            db.execute("UPDATE accounts SET dirty=0 WHERE handle=?", (handle,))


def preview(source, target):
    """Run the actual mapper against an isolated copy, including schema validation."""
    with tempfile.TemporaryDirectory() as work:
        clone = Path(work) / "preview.db"
        if source:
            accounts.migrate(source, clone, platform_accounts=True)
        else:
            with closing(sqlite3.connect(clone)) as db:
                if target.exists():
                    with closing(sqlite3.connect(target.resolve().as_uri()+"?mode=ro", uri=True)) as old:
                        old.backup(db)
                else:
                    accounts.initialize(db)
            with accounts.connect(clone, True) as db:
                ids.upgrade(db)
        with accounts.connect(clone) as db:
            total = db.execute("SELECT count(*) FROM accounts").fetchone()[0]
            usable = db.execute("SELECT count(*) FROM invites WHERE expires IS NULL OR expires>?", (time.time(),)).fetchone()[0]
    print(f"Dry run, {total} accounts, {usable} setup codes. Initial upgrade expires sessions. Spent links require renewal.")


def rename(db, account, handle, owners=None):
    row = db.execute("""SELECT id,profile FROM accounts JOIN grants ON uid=id
                        WHERE handle=? AND NOT deleted AND NOT pending""", (account,)).fetchone()
    if not row or not ids.valid_handle(handle):
        raise ids.Refused
    uid, raw = row
    grant = json.loads(raw)
    if grant["id"] != uid or not ids.person(db, uid):
        raise ids.Refused
    if owners:
        # A reviewed private index from before signup, never a current pen name.
        if json.loads(owners.read_text()).get(handle) != uid:
            raise ids.Refused
        ids.bind_profile(db, uid, handle)
    page = ids.claim_page(db, uid, handle)
    name = ids.public(page["display_name"], 40)
    if not (ids.account_names.reserve(db, uid, handle, handle=True)
            and ids.account_names.reserve(db, uid, name)):
        raise ids.Refused
    db.execute("""UPDATE accounts SET handle=?,display_name=?,login_name=?,dirty=1 WHERE id=?""",
               (handle, name, ids.account_names.login_key(name), uid))
    db.execute("DELETE FROM sessions WHERE uid=?", (uid,))
    grant.update(account=handle, name=name)
    db.execute("UPDATE grants SET profile=? WHERE uid=?", (json.dumps(grant), uid))


def main():
    import account_fixtures
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["migrate","create-author","invite","testusers","export","rename"])
    parser.add_argument("--account", help="Current handle on the stopped store")
    parser.add_argument("--to-profile", help="Existing public profile id")
    parser.add_argument("--owners", type=Path, help="Private JSON mapping profile ids to verified migration grant keys")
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
    if a.command == "rename":
        if not a.account or not a.to_profile:
            parser.error("--account and --to-profile required")
        try:
            if a.apply:
                with accounts.connect(a.db, True) as db:
                    rename(db, a.account, a.to_profile, a.owners)
            else:
                with closing(sqlite3.connect(":memory:")) as db:
                    with closing(sqlite3.connect(a.db.resolve().as_uri()+"?mode=ro", uri=True)) as source:
                        source.backup(db)
                    rename(db, a.account, a.to_profile, a.owners)
        except (ValueError, sqlite3.IntegrityError):
            parser.error("Profile claim refused. Check ownership, account state and name reservations.")
        print("Applied" if a.apply else "Dry run", a.account, "->", a.to_profile)
        return
    if a.command == "migrate":
        if not a.apply:
            return preview(a.source, a.db)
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
        if not accounts.platform(db):
            parser.error("Migrate the snapshot first")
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

        _, code = issue_invitation(db, "author" if author else a.role,
                                   (a.project or ["*"]) if author else a.project)
        account_fixtures.write_private(a.out, a.origin.rstrip("/")+"/edit/i/"+code if author else code)


if __name__ == "__main__":
    main()
