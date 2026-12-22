"""Private subscriptions to the approved site's item and paper records."""
import hashlib
import json
from pathlib import Path
import re
import sqlite3

import features
import proposals


def visible(row):
    from say.request_guard import public_record
    return public_record(row) and not row.get("wlf_text") and not proposals.forbidden(row.get("id"))


def read_release(directory, name):
    path = directory / (name + ".json")
    if not path.resolve(strict=True).is_relative_to(directory):
        raise ValueError("Outside release")
    return json.loads(path.read_text())


def enabled(store, user):
    import inbox
    # Subscriptions must never grant access to the inbox itself.
    return bool(user and features.enabled(store.cfg, "follow_inbox") and inbox.available(store, user)
                and not (user.get("flags") or {}).get("disabled") and not user.get("pending"))


def catalogue(store):
    # Only an explicitly configured released API directory. Never read a
    # working checkout, private manuscript, profile or review thread.
    directory = Path(store.cfg.get("follow_release_api") or "")
    if not directory.is_absolute():
        raise ValueError("No release configured")
    directory = directory.resolve(strict=True)
    records = {}

    def add(row, kind, slug=""):
        url = row["url"]
        projects = row.get("project", []) if kind == "item" else []
        if isinstance(projects, str):
            projects = [projects]
        if (not re.fullmatch(r"/en/(?:[a-z0-9][a-z0-9-]*/)+", url)
                or proposals.forbidden(url.lstrip("/"), slug, *projects)
                or not visible(row)):
            return
        if url in records:
            raise ValueError("Ambiguous public record")
        revision = hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()
        records[url] = dict(url=url, kind=kind, title=row["title"], title_fa=row.get("title_fa"),
                            fa=kind == "paper" or "fa" in row.get("languages", []), revision=revision)

    for item in read_release(directory, "items"):
        add(item, "item")
    for slug, paper in read_release(directory, "papers")["papers"].items():
        add(paper, "paper", slug)
    return records


def subscriptions(store, uid):
    import inbox
    if not (store.review_dir / "outcomes.sqlite").exists():
        return {}
    with inbox.closing(inbox.database(store)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='follows'").fetchone():
            return {}
        return dict(db.execute("SELECT url,revision FROM follows WHERE recipient=?", (uid,)))


def events(store, user):
    # One current event per target until opened. GETs never mutate the store.
    saved = subscriptions(store, user["id"])
    if not saved:
        return []
    current = catalogue(store)
    return [current[url] for url in sorted(saved) if url in current and current[url]["revision"] != saved[url]]


def request(store, user, data, post, error):
    import inbox
    if not enabled(store, user):
        raise error(404, "Not found")
    url = data.get("url")
    if not isinstance(url, str) or len(url) > 400:
        raise error(400, "Invalid address")
    url = re.sub("^/fa/", "/en/", url)
    action = data.get("action") if post else "status"
    if action not in ("status", "follow", "unfollow", "seen"):
        raise error(400, "Invalid action")
    uid = user["id"]
    try:
        # A removed record or missing release must not trap a private subscription.
        if action != "unfollow":
            row = catalogue(store).get(url)
            if not row:
                raise error(404, "Not found")
        if action == "status":
            return {"following": url in subscriptions(store, uid)}
        with inbox.closing(inbox.database(store)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS follows(
                recipient TEXT, url TEXT, revision TEXT NOT NULL, PRIMARY KEY(recipient,url))""")
            if action == "unfollow":
                db.execute("DELETE FROM follows WHERE recipient=? AND url=?", (uid, url))
            elif action == "follow":
                db.execute("INSERT OR IGNORE INTO follows VALUES (?,?,?)", (uid, url, row["revision"]))
            else:
                if row["revision"] != data.get("revision"):
                    raise error(409, "Refresh the inbox.")
                db.execute("UPDATE follows SET revision=? WHERE recipient=? AND url=?", (row["revision"], uid, url))
            active = db.execute("SELECT 1 FROM follows WHERE recipient=? AND url=?", (uid, url)).fetchone()
            return {"following": bool(active)}
    except (OSError, sqlite3.Error, KeyError, TypeError, ValueError):
        raise error(503, "Following is temporarily unavailable.")
