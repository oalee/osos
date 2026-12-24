"""One read-only OSOS probe. See docs/system/05-safe-copy.md. AI draft."""
if __package__:
    from . import brand
else:
    import brand
import argparse
from html import escape
from datetime import datetime, timezone
from http.client import HTTPSConnection, HTTPException
import json
from pathlib import Path
import re
import shutil
import ssl
from typing import Protocol

import yaml


SLUG = "open-science-civic-tech"
PDF = f"/papers/{SLUG}/latest.pdf"
ACTIVITY = f"/api/papers/{SLUG}/activity.json"
MARKERS = {
    "/en/": (b'<html lang="en"', b"landing-next.css"),
    "/fa/": (b'<html lang="fa" dir="rtl"', b"landing-next.css"),
    "/en/papers/": (b"<h1>Papers</h1>", SLUG.encode()),
    f"/en/papers/{SLUG}/": (f'data-paper="{SLUG}"'.encode(), b'id="reading"'),
    PDF: (b"%PDF-",),
    ACTIVITY: (),
    "/edit/": (f"The {escape(brand.EN)} writing space (invite only)".encode(),),
    "/git/": (b'class="osos-back"', b"/git/assets/"),
}


class AlertAdapter(Protocol):
    def notify(self, failed: tuple[str, ...]) -> None:
        """Receive failed check names only. Delivery and escalation are adapter policy."""


def probe(host, path):
    """None requests just a verified handshake. No cookies, proxy or redirects."""
    conn = HTTPSConnection(host, timeout=6, context=ssl.create_default_context())
    try:
        if path is None:
            conn.connect()
            return ssl.cert_time_to_seconds(conn.sock.getpeercert()["notAfter"])
        conn.request("GET", path)
        with conn.getresponse() as response:
            limit = 5 if path == PDF else 512 * 1024
            return response.status, response.read(limit) if response.status == 200 else b""
    finally:
        conn.close()


def matches(path, body):
    if path == PDF:
        return body.startswith(b"%PDF-")
    if path == ACTIVITY:
        data = json.loads(body)
        return (isinstance(data, dict) and data.get("schema_version") == 1
                and data.get("slug") == SLUG and isinstance(data.get("counts"), dict)
                and isinstance(data["counts"].get("versions"), dict))
    return all(marker in body for marker in MARKERS[path])


def age_seconds(now, stamp):
    when = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
    return (now - when.replace(tzinfo=timezone.utc)).total_seconds()


def check(args, now, adapter: AlertAdapter | None = None):
    checks = {}

    def record(name, ok, **details):
        checks[name] = {"ok": ok, **details}

    for path in MARKERS:
        try:
            status, body = probe(args.host, path)
            try:
                valid = status == 200 and matches(path, body)
            except (ValueError, RecursionError):
                valid = False
            record(path, valid, http=status, marker=valid)
        except (OSError, HTTPException, ValueError):
            record(path, False, error="HTTPS request failed")

    try:
        days = (probe(args.host, None) - now.timestamp()) // 86400
        record("tls", days >= 14, days_left=int(days))
    except (OSError, HTTPException, KeyError, ValueError):
        record("tls", False, error="certificate unavailable or untrusted")

    try:
        usage = shutil.disk_usage(args.disk)
        free = 100 * usage.free / usage.total
        record("disk", free >= 20, free_percent=round(free, 2))
    except (OSError, ZeroDivisionError):
        record("disk", False, error="disk unavailable")

    try:
        evidence = yaml.safe_load(args.backup.read_text(encoding="utf-8"))
        age = age_seconds(now, evidence["last_run"]) / 3600
        record("backup", 0 <= age <= 36, age_hours=round(age, 2))
    except (OSError, ValueError, TypeError, KeyError, yaml.YAMLError, RecursionError):
        record("backup", False, error="missing or invalid backup evidence")

    services = ("editor", "say")
    try:
        snapshot = json.loads(args.services.read_bytes())
        age = age_seconds(now, snapshot["at"])
        for name in services:
            active = snapshot.get(name) == "active"
            record(name, active and 0 <= age <= 600, active=active, age_seconds=int(age))
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        for name in services:
            record(name, False, error="missing or invalid service snapshot")

    failed = tuple(name for name, result in checks.items() if not result["ok"])
    if failed and adapter is not None:
        adapter.notify(failed)
    return {"at": now.isoformat(), "ok": not failed, "checks": checks}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, help="HTTPS hostname only")
    parser.add_argument("--services", required=True, type=Path, help="read-only status JSON")
    parser.add_argument("--backup", required=True, type=Path, help="backup status YAML")
    parser.add_argument("--disk", type=Path, default=Path("."))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[a-zA-Z0-9.-]+", args.host):
        parser.error("expected a hostname without scheme, credentials, port or path")
    report = check(args, datetime.now(timezone.utc))
    if args.json:
        print(json.dumps(report))
    else:
        print(report["at"], "healthy" if report["ok"] else "unhealthy")
        for name, result in report["checks"].items():
            details = " ".join(f"{k}={v}" for k, v in result.items() if k != "ok")
            print("OK" if result["ok"] else "FAIL", name, details)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
