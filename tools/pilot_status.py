"""Private, one-shot pilot report. Supply closed, consistent snapshots only."""
import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import socket
import sqlite3
import time

GIB = 1024**3
DAY = 86400


def database(db, now, hours):
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA query_only=ON")
    db.execute("PRAGMA temp_store=MEMORY")
    today = int(now // DAY)
    days = dict.fromkeys(range(today - 6, today + 1), 0)
    for day, count in db.execute("""
        SELECT CAST(created/86400 AS INTEGER), count(*)
        FROM accounts JOIN self_registered ON id=uid
        WHERE created BETWEEN ? AND ? AND test=0 AND ai=0 GROUP BY 1
    """, ((today - 6) * DAY, now)):
        days[day] = count
    held, reports, oldest, newest = db.execute("""
        SELECT count(*), count(*) FILTER(WHERE kind='report'), min(created), max(created)
        FROM intake WHERE state='held'
    """).fetchone()
    if held and not 0 < oldest <= newest <= now:
        raise ValueError
    age = now - oldest if held else 0
    # Fixed counters only. A blocked backoff key cannot tell us how many retries failed.
    hits, = db.execute("""
        SELECT coalesce(sum(max(0, count - CASE
            WHEN key='signup:all' THEN 60 WHEN key GLOB 'signup:*' THEN 8
            WHEN key='reports' THEN 40 WHEN key GLOB 'report:*' THEN 3
            WHEN key='start:all' THEN 250 WHEN key GLOB 'start:*' THEN 12
            ELSE 60 END)), 0)
        FROM attempts WHERE until>? AND (key GLOB 'signup:*' OR key GLOB 'start:*' OR key='reports'
            OR key GLOB 'report:*' OR (length(key)=64 AND key NOT GLOB '*[^0-9a-f]*'))
    """, (now,)).fetchone()
    return [
        *[(f"signups_{time.strftime('%Y-%m-%d', time.gmtime(day * DAY))}", count, count >= 50)
          for day, count in days.items()],
        ("held_submissions", held - reports, False),
        ("held_reports", reports, False),
        ("moderation_backlog", held, held >= 500),
        ("oldest_held_seconds", int(age), age >= hours * 3600),
        ("active_rate_limit_hits", hits, hits >= 10),
    ]


def accounts(path, now, hours):
    for suffix in ("-wal", "-journal"):
        if os.path.lexists(str(path) + suffix):
            raise ValueError
    size = path.stat().st_size
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        return [("accounts_bytes", size, size >= GIB), *database(db, now, hours)]


def copies(path):
    registry = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(registry, dict):
        raise ValueError
    papers = Counter()
    for entry in registry.values():
        if not isinstance(entry, dict) or not entry.get("root"):
            raise ValueError
        if entry.get("kind") == "paper":
            papers[entry["root"]] += 1
    peak = max(papers.values(), default=0)
    return [("open_copies", len(registry), False), ("peak_copies_per_paper", peak, peak >= 20)]


def backup(path, now):
    stamps = re.findall(r'^last_run: "(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)"$',
                        path.read_text(encoding="utf-8"), re.M)
    stamp, = stamps
    age = now - datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    return [("last_backup_utc", stamp, age < 0 or age >= 36 * 3600)]


def release(link, now):
    if not re.fullmatch(r"releases/\d{8}-\d{6}", os.readlink(link)) or not link.is_dir():
        raise ValueError
    switched = link.lstat().st_mtime
    return [("last_release_utc", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(switched)),
             switched > now)]


def disk(path):
    total, _, free = shutil.disk_usage(path)
    return [("disk_free_bytes", free, free < max(5 * GIB, total / 10))]


def repository(path, number):
    def fail(error):
        raise error

    if path.is_symlink() or not path.is_dir():
        raise ValueError
    size = sum((Path(root) / name).lstat().st_size
               for root, _, files in os.walk(path, onerror=fail) for name in files)
    return [(f"repo_{number}_bytes", size, size >= 10 * GIB)]


def service(name, port):
    with socket.create_connection(("127.0.0.1", port), timeout=2):
        return [(name, "up", False)]


def report(args, now):
    rows = []

    def check(label, probe, *inputs):
        try:
            rows.extend(probe(*inputs))
        except (OSError, sqlite3.Error, ValueError, TypeError, OverflowError, RecursionError):
            rows.append((label, "unavailable", True))

    check("disk", disk, args.disk)
    for number, path in enumerate(args.repo, 1):
        check(f"repo_{number}", repository, path, number)
    check("accounts_and_moderation", accounts, args.accounts, now, args.review_hours)
    check("copies", copies, args.copies)
    check("backup", backup, args.backup, now)
    check("release", release, args.live_link, now)
    check("editor", service, "editor", 8130)
    check("collab", service, "collab", 8131)
    for name, value, red in rows:
        print("RED" if red else "   ", name, value)
    return int(any(red for _, _, red in rows))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="enable one local check including TCP probes")
    for option in ("disk", "accounts", "copies", "backup", "live-link"):
        parser.add_argument("--" + option, type=Path, required=True)
    parser.add_argument("--repo", type=Path, action="append", required=True)
    parser.add_argument("--review-hours", type=int, required=True)
    args = parser.parse_args(argv)
    if not args.check or args.review_hours <= 0:
        parser.error("requires --check and a positive review target")
    return report(args, time.time())


if __name__ == "__main__":
    raise SystemExit(main())
