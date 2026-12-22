"""Private per-follow reading position. Only public, release-pinned versions advance it."""
from datetime import datetime, timezone
from time import time

import features
from say import record_pages as pages


def enabled(store):
    return features.enabled(store.cfg, "record_watch") and features.enabled(store.cfg, "following")


def positions(db, uid):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='record_watch'").fetchone():
        return {}
    return {url: (version, opened) for url, version, opened in db.execute(
        "SELECT url,version,opened FROM record_watch WHERE uid=?", (uid,))}


def remember(db, uid, url, version, *, initial=False):
    db.execute("""CREATE TABLE IF NOT EXISTS record_watch(
        uid TEXT, url TEXT, version INTEGER NOT NULL, opened REAL NOT NULL, PRIMARY KEY(uid,url),
        FOREIGN KEY(uid,url) REFERENCES following(uid,url) ON DELETE CASCADE ON UPDATE CASCADE)""")
    db.execute("""INSERT INTO record_watch VALUES(?,?,?,?)
        ON CONFLICT(uid,url) DO UPDATE SET version=excluded.version, opened=excluded.opened
        WHERE NOT ? AND excluded.version>=record_watch.version""", (uid, url, version, time(), initial))


def waiting(store, user, url):
    """Reuse the proposal inbox's role, account block and withdrawal checks."""
    if not features.enabled(store.cfg, "record_proposals"):
        return 0
    import record_edit
    for key, entry in pages.catalogue().items():
        if entry["url"] == url:
            return sum(bool(due) for due, *_ in record_edit.inbox(store, user, only=key))
    return 0


def strip(store, user, history, url, previous):
    version = len(history["changes"]) + 1
    result = dict(version=version)
    if not previous or previous[0] > version:
        return result
    seen, opened = previous
    changes = history["changes"][seen-1:]
    # Keep the latest credit per part. History retains every intermediate decision.
    parts = {}
    merges = []
    for change in changes:
        for part in change["parts"]:
            if part in pages.PARTS:
                parts[part] = {k: change[k] for k in ("by", "accepted")
                               if change.get(k) and pages.safe(change[k])}
        if change.get("merged") and pages.safe(change["merged"]):
            merges.append(change["merged"])
    links = sum(when > opened for when in history["addresses"])
    due = waiting(store, user, url)
    if changes or links or due:
        result.update(previous=seen, days=max(0, int((time()-opened)//86400)),
                      parts=parts, merged=merges[-3:], addresses=links, waiting=due)
    return result


def group(events, release, saved, positions, event_type):
    """Collapse before paging. Retain the newest timestamp and distinct kinds of activity."""
    for url in sorted(saved & release.history.keys()):
        history = release.history[url]["changes"]
        last = positions.get(url)
        if history and (not last or last[0] < len(history)+1):
            day = history[-1]["day"]
            stamp = datetime.fromisoformat(day).replace(tzinfo=timezone.utc).isoformat()
            events.append(event_type(stamp, url, "version", url, release.targets[url][1], str(len(history)+1)))
        addresses = release.history[url]["addresses"]
        if addresses and (not last or max(addresses) > last[1]):
            stamp = datetime.fromtimestamp(max(addresses), timezone.utc).isoformat()
            events.append(event_type(stamp, url, "addresses", url, release.targets[url][1]))
    groups = {}
    for row in sorted(set(events), key=lambda e: (e.utc(), e.key, e.kind, e.url), reverse=True):
        url = row.url
        if row.kind == "version" and url.endswith("/versions/"):
            slug = url.split("/")[-3]
            url = release.papers.get(slug, url)
        groups.setdefault(url, []).append(row)
    return groups
