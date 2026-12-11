#!/usr/bin/env python3
"""Append an activity entry for the dev workbench.

Usage:
  log.py <who> <status: running|done|failed|review> <ticket or -> "<what>" [link]
  log.py --sweep [hours]        close 'running' rows older than N hours (default 2) as stale

Rules
- A new entry from <who> closes that agent's earlier open 'running' rows: same who + same ticket;
  and when the new entry has no ticket ('-'), every open 'running' row of that who.
- Every call also sweeps open 'running' rows older than the stale limit (env WORKBENCH_STALE_HOURS,
  default 2): they become status 'closed', stale true, ended set. 0 turns the sweep off.
- The file is changed under an exclusive fcntl lock on <activity>.lock, so parallel writers lose nothing.
- Env WORKBENCH_ACTIVITY overrides the file (default: activity.json next to this script).
"""
import json, sys, datetime, os, tempfile, fcntl
from pathlib import Path

DEFAULT_FILE = Path(__file__).resolve().parent / "activity.json"
STALE_HOURS = 2.0


def _now():
    return datetime.datetime.now().astimezone()


def _load(f):
    if not f.exists() or not f.read_text().strip():
        return []
    try:
        data = json.loads(f.read_text())
    except ValueError as e:
        raise SystemExit(f"{f}: not valid JSON ({e}); fix it by hand, nothing was written")
    if not isinstance(data, list):
        raise SystemExit(f"{f}: expected a JSON list")
    return data


def _write(f, data):
    fd, tmp = tempfile.mkstemp(dir=f.parent)
    try:
        os.write(fd, json.dumps(data, ensure_ascii=False, indent=1).encode())
    finally:
        os.close(fd)
    os.replace(tmp, f)


def sweep_stale(data, now, hours):
    """close open running rows older than `hours`; returns how many"""
    if not hours or hours <= 0:
        return 0
    n = 0
    for e in data:
        if e.get("status") == "running" and not e.get("ended"):
            try:
                t = datetime.datetime.fromisoformat(e["time"])
                if t.tzinfo is None:
                    t = t.astimezone()
            except (KeyError, ValueError):
                continue
            if (now - t).total_seconds() > hours * 3600:
                e["status"] = "closed"; e["stale"] = True; e["ended"] = now.isoformat(timespec="seconds"); n += 1
    return n


def log(who, status, ticket, what, link=None, file=None, now=None, stale_hours=None):
    f = Path(file) if file else Path(os.environ.get("WORKBENCH_ACTIVITY") or DEFAULT_FILE)
    now = now or _now()
    if stale_hours is None:
        stale_hours = float(os.environ.get("WORKBENCH_STALE_HOURS", STALE_HOURS))
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(str(f) + ".lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        data = _load(f)
        stamp = now.isoformat(timespec="seconds")
        sweep_stale(data, now, stale_hours)
        for e in data:
            if e.get("who") == who and e.get("status") == "running" and not e.get("ended"):
                if ticket == "-" or e.get("ticket") == ticket:
                    e["status"] = "closed"; e["ended"] = stamp
        row = {"time": stamp, "who": who, "status": status, "ticket": None if ticket == "-" else ticket, "what": what, "link": link}
        data.append({k: v for k, v in row.items() if v is not None})
        _write(f, data)
    return data


def sweep(hours=STALE_HOURS, file=None, now=None):
    f = Path(file) if file else Path(os.environ.get("WORKBENCH_ACTIVITY") or DEFAULT_FILE)
    with open(str(f) + ".lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        data = _load(f)
        n = sweep_stale(data, now or _now(), hours)
        if n:
            _write(f, data)
    return n


def main(argv):
    if argv and argv[0] == "--sweep":
        print(sweep(float(argv[1]) if len(argv) > 1 else STALE_HOURS), "stale row(s) closed")
        return 0
    if len(argv) < 4:
        print(__doc__, file=sys.stderr)
        return 2
    log(argv[0], argv[1], argv[2], argv[3], argv[4] if len(argv) > 4 else None)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
