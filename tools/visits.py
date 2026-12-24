#!/usr/bin/env python3
"""Aggregate filtered Caddy JSON lines and render the public totals. See docs/design/visits.md."""
import argparse
from collections import Counter
from datetime import date, timedelta
from html import escape, unescape
import json
from pathlib import Path
import re
import sys
import tempfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "site/finances/visits.yml"
PAGE = re.compile(r"/(?:en|fa)/(?:[A-Za-z0-9_-]+/)*")
FIELDS = {"day", "page", "reader", "status", "logger", "level", "msg"}


def key(row):
    day, page = row.get("day"), row.get("page")
    if not isinstance(page, str) or not PAGE.fullmatch(page) or not isinstance(day, str):
        raise ValueError
    parsed = date.fromisoformat(day)
    if parsed.isoformat() != day:
        raise ValueError
    return parsed, page


def load(path):
    counts = Counter()
    if not path.exists():
        return counts
    rows = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"day", "page", "count"}:
            raise ValueError
        pair = key(row)
        if pair in counts or type(row["count"]) is not int or row["count"] < 1:
            raise ValueError
        counts[pair] = row["count"]
    return counts


def aggregate(lines, dist):
    """Only accept the filtered format. Never copy a path from arbitrary request data."""
    if not all((dist / lang / "index.html").is_file() for lang in ("en", "fa")):
        raise ValueError
    public = {"/" + p.parent.relative_to(dist).as_posix() + "/"
              for lang in ("en", "fa") for p in (dist / lang).rglob("index.html") if p.is_file()}
    counts = Counter()
    for line in lines:
        try:
            event = json.loads(line)
            if (not isinstance(event, dict) or event.keys() - FIELDS
                    or event.get("reader") != "1" or event.get("status") not in (200, 304)):
                continue
            day, page = key(event)
            if page in public:
                counts[day, page] += 1
        except (ValueError, RecursionError):
            # A partial final line or malformed request must never appear in diagnostics.
            continue
    return counts


def update(path, counts):
    # A complete rolling snapshot overlaps earlier imports. Keep the highest
    # observed total for each day/page, including days that have rolled away.
    merged = load(path) | counts
    rows = [dict(day=day.isoformat(), page=page, count=n) for (day, page), n in sorted(merged.items())]
    data = yaml.safe_dump(rows, sort_keys=False)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as out:
        out.write(data)
    Path(out.name).replace(path)


def page_link(dist, page):
    path = dist / page[1:] / "index.html"
    if not path.is_file():
        return None
    with path.open(encoding="utf-8") as source:
        title = re.search(r"<title[^>]*>(.*?)</title>", source.read(65536), re.I | re.S)
    lang = page[1:3]
    text = unescape(title[1]).split(" · ")[0].strip() if title else ""
    text = re.sub(r"\b[IPQD]-\d{3,}\b", "", text, flags=re.I).strip(" ·:–-")
    label = text or ("Page" if lang == "en" else "صفحه")
    return f'<a href="{page}" lang="{lang}" dir="auto">{escape(label)}</a> <bdi>{lang.upper()}</bdi>'


def section(counts, dist, lang):
    fa = lang == "fa"

    def number(value):
        return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")) if fa else str(value)

    def table(caption, rows):
        cells = "".join(f'<tr><th scope="row" class="src">{label}</th>'
                        f'<td class="n">{number(n)}</td></tr>' for label, n in rows)
        return f'<table class="fin-t"><caption>{caption}</caption><tbody>{cells}</tbody></table>'

    title = "بازدید از صفحه‌ها" if fa else "Page visits"
    note = ("هر بار بارگذاری صفحه یک بازدید است. بدون ثبت نشانی اینترنتی یا کوکی می‌شماریم. برخی ربات‌ها حذف می‌شوند."
            if fa else "Each page load counts, including repeat visits. "
            "These are counted without addresses or cookies; bots partly excluded.")
    body = "هنوز اندازه‌گیری نشده است." if fa else "Not measured yet."
    if counts:
        latest = max(day for day, _ in counts)
        first = latest - timedelta(days=latest.weekday() + 7 * 7)
        weeks, pages = Counter(), Counter()
        for (day, page), n in counts.items():
            if day >= first:
                weeks[day - timedelta(days=day.weekday())] += n
                pages[page] += n
        top = []
        for page, n in sorted(pages.items(), key=lambda pair: (-pair[1], pair[0])):
            link = page_link(dist, page)
            if link:
                top.append((link, n))
            if len(top) == 5:
                break
        through = f'<bdi dir="ltr">{number(latest)}</bdi>'
        body = (f"تا {through}، حداکثر هشت هفته. داده‌های هر هفته ممکن است ناقص باشد." if fa
                else f"Up to eight weeks through {through}. Weeks may be partial. Only recorded visits are shown.")
        body += table("بازدید هفتگی، از دوشنبه به وقت جهانی" if fa else "Visits per week starting Monday (UTC)",
                      [(f'<bdi dir="ltr">{number(day)}</bdi>', weeks[day]) for day in sorted(weeks, reverse=True)])
        if top:
            body += table("پربازدیدترین صفحه‌های موجود" if fa else "Top pages still available · visits", top)
    return (f'<section id="visits" class="fin-top" aria-labelledby="visits-title">'
            f'<h2 id="visits-title">{title}</h2><p>{note}</p>{body}</section>')


def render(dist, counts):
    for lang in ("en", "fa"):
        path = dist / lang / "finances/index.html"
        html = path.read_text(encoding="utf-8")
        block = section(counts, dist, lang)
        old = re.search(r'<section id="visits".*?</section>', html, re.S)
        if old:
            html = html[:old.start()] + block + html[old.end():]
        else:
            intro = re.search(r'<p class="lead">.*?</p>', html, re.S)
            if not intro:
                raise ValueError
            html = html[:intro.end()] + block + html[intro.end():]
        path.write_text(html, encoding="utf-8")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--ledger", type=Path, default=LEDGER)
    commands = cli.add_subparsers(dest="command", required=True)
    count = commands.add_parser("count", help="read one complete snapshot of filtered JSON lines from stdin")
    count.add_argument("--dist", type=Path, default=ROOT / "site/_build/html")
    commands.add_parser("render").add_argument("dist", type=Path)
    args = cli.parse_args(argv)
    try:
        if args.command == "count":
            update(args.ledger, aggregate(sys.stdin.buffer, args.dist))
        else:
            render(args.dist, load(args.ledger))
    except (OSError, ValueError, yaml.YAMLError, RecursionError):
        sys.exit("visits: check the public build, aggregate file and input format")


if __name__ == "__main__":
    main()
