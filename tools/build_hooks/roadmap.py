"""Release-time views of the public inventory. No network or browser scripting."""
from datetime import datetime, timedelta, timezone
from html import escape
from itertools import product
from pathlib import Path
import sys
from urllib.parse import urlencode

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools import board_sync as board

BASE = "/en/roadmap/"
FORGE = "/git" + board.REPO
AREAS = {"contribute": "Contribute", "organize": "Organize", "people": "People",
         "learn": "Learn", "video": "Video", "release": "Release", "infra": "Infrastructure"}
STEPS = {"Step 1": "Private proposals", "Step 2": "Review queue", "Step 3": "Invited work",
         "Step 4": "Reader reports", "Step 5": "Visibility", "Step 6": "More channels"}


def issue_numbers(snapshot):
    """Use only the validated number from the export, never its title, state or HTML."""
    numbers = {}
    seen = set()
    for item in snapshot:
        number = item["number"]
        board.require(type(number) is int and number > 0 and number not in seen
                      and item["id"] not in numbers, "Invalid issue reference")
        numbers[item["id"]] = number
        seen.add(number)
    return numbers


def card(row, numbers, group):
    number = numbers.get(row["id"])
    title = escape(row["title"])
    if number:
        href = f"{FORGE}/issues/{number}"
    else:
        # A builder can submit work before integration assigns an issue.
        href = FORGE + "/issues?" + urlencode(dict(state="all", q=row["title"]))
        title += " (find issue)"
    meta = [row["milestone"], AREAS[row["area"]], row.get("type", "task").title()]
    if row.get("priority"):
        meta.append(row["priority"].upper())
    if group != "owner":
        meta.append(row["owner"].title())
    if group != "status":
        meta.append(board.COLUMNS[row["status"]])
    return (f'<li><a href="{escape(href)}">{title}</a>'
            f'<small>{escape(" · ".join(meta))}</small></li>')


def listing(rows, numbers, group):
    if not rows:
        return '<p class="rm-empty">No matching work.</p>'
    return '<ul>' + ''.join(card(r, numbers, group) for r in rows) + '</ul>'


def columns(rows, group, names, numbers):
    result = []
    for key, name in names.items():
        subset = [r for r in rows if r[group] == key]
        active, done = subset, []
        if group == "owner":
            active = [r for r in subset if r["status"] != "done"]
            done = [r for r in subset if r["status"] == "done"]
        more = ""
        if len(active) > 5:
            label = "more open" if group == "owner" else "more"
            more = (f'<details><summary>{len(active)-5} {label}</summary>'
                    f'{listing(active[5:], numbers, group)}</details>')
            active = active[:5]
        if done:
            more += (f'<details><summary>{len(done)} done</summary>'
                     f'{listing(done, numbers, group)}</details>')
        result.append(f'<div class="rm-lane"><h3>{escape(name)} <span>{len(subset)}</span></h3>'
                      f'{listing(active, numbers, group) if active or not more else ""}{more}</div>')
    return '<div class="rm-lanes">' + ''.join(result) + '</div>'


def short(day):
    return day.strftime("%d %b").lstrip("0")


def timeline(rows, dates):
    # Inclusive days, with the same scale even when filtering the rows.
    points = [d for name in board.MILESTONES for d in dates[name].values()]
    result = []
    if points:
        first, last = min(points), max(points)
        days = (last - first).days + 1
        # Pad to whole intervals so the labels, grid and bars align exactly.
        step = (days + 4) // 5
        count = (days + step - 1) // step
        days = step * count
        ticks = [first + timedelta(days=step*i) for i in range(count)]
        labels = ''.join(f'<span style="width:{100/count}%">{short(d)}</span>' for d in ticks)
        result.append(f'<div class="rm-axis"><b>{first.year}'
                      f'{" – " + str(last.year) if last.year != first.year else ""}</b>'
                      f'<div>{labels}</div></div>')
    for milestone in board.MILESTONES:
        subset = [r for r in rows if r["milestone"] == milestone]
        if not subset:
            continue
        done = sum(r["status"] == "done" for r in subset)
        percent = round(100 * done / len(subset))
        span = dates[milestone]
        bar, window = "", "Unscheduled"
        if span:
            start, end = min(span.values()), max(span.values())
            offset = 100 * (start - first).days / days
            width = 100 * ((end - start).days + 1) / days
            window = (f"{short(start)} – {short(end)}" if len(span) == 2 else
                      ("From " if "start" in span else "Due ") + short(start))
            bar = (f'<div class="rm-track" style="background-size:{100/count}% 100%" aria-hidden="true">'
                   f'<div style="margin-left:{offset:.4f}%;width:{width:.4f}%">'
                   f'<i style="width:{percent}%"></i></div></div>')
        name = milestone + (" · " + STEPS[milestone] if milestone in STEPS else "")
        result.append(f'<div class="rm-milestone"><div><strong>{escape(name)}</strong>'
                      f'<small>{window}</small></div>{bar}'
                      f'<div class="rm-score"><strong>{percent}%</strong>'
                      f'<small>{done} of {len(subset)} done</small></div></div>')
    return '<div class="rm-chart">' + ''.join(result) + '</div>'


def url(area, kind):
    return BASE if not area and not kind else f'{BASE}{area or "all"}-{kind or "all"}/'


def filters(area, kind):
    def group(title, choices, selected, link):
        items = []
        for key, label in {"": "All", **choices}.items():
            current = ' aria-current="true"' if key == selected else ""
            items.append(f'<a href="{link(key)}#filters"{current}>{label}</a>')
        return f'<div><b>{title}</b>{"".join(items)}</div>'
    types = {k: k.title() for k in board.OPTIONAL["type"]}
    return (group("Area", AREAS, area, lambda a: url(a, kind))
            + group("Type", types, kind, lambda t: url(area, t)))


def page(source, dates, numbers, today, area="", kind=""):
    rows = [r for r in source if (not area or r["area"] == area)
            and (not kind or r.get("type", "task") == kind)]
    rows.sort(key=lambda r: (r.get("priority", "p4"), r["title"].casefold()))
    year, n, _ = today.isocalendar()
    week = f"{year}-W{n:02}"
    monday = board.week_day(week, 1)
    current = [r for r in rows if r.get("iteration") == week]
    bugs = [r for r in rows if r.get("type") == "bug" and r["status"] != "done"]
    statuses = {k: v for k, v in board.COLUMNS.items()
                if k != "waiting-author" or any(r["status"] == k for r in current)}
    owners = ["author", "claude", "codex"]
    owners.extend(sorted({r["owner"] for r in source} - set(owners)))
    people = {o: o.title() for o in owners}
    def issues(n):
        return f"{n} issue" if n == 1 else f"{n} issues"

    robots = '<meta name="robots" content="noindex">' if area or kind else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Platform roadmap</title>{robots}
<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/roadmap.css">
</head><body><main class="rm" id="top">
<header><p>Updated {short(today)} {today.year} · <a href="{FORGE}/projects/1">Forgejo board</a></p>
<h1>Roadmap</h1>
<nav aria-label="Work views"><a href="#milestones">Milestones</a>
<a href="#iteration">This iteration ({len(current)})</a>
<a href="#people">By person</a> <a href="#bugs">Bugs ({len(bugs)})</a></nav></header>
<nav id="filters" aria-label="Filter work">{filters(area, kind)}</nav>
<section id="milestones"><h2>Milestones</h2>
<p>{issues(len(rows))} in this view. Bars show estimated dates. Solid fill shows the share completed.</p>
{timeline(rows, dates) if rows else '<p>No matching milestones.</p>'}
</section>
<section id="iteration"><h2>This iteration</h2>
<p>{week} · {short(monday)} – {short(monday+timedelta(days=6))} · {issues(len(current))}</p>
{columns(current, 'status', statuses, numbers) if current else '<p>No matching issues this week.</p>'}
</section>
<section id="people"><h2>By person</h2>
<p>All weeks, including unscheduled work. Claude and Codex are AI assistants.</p>
{columns(rows, 'owner', people, numbers)}</section>
<section id="bugs"><h2>Bugs</h2><p>Open reports across all weeks</p>
{listing(bugs, numbers, 'bug') if bugs else '<p>No matching open bugs.</p>'}</section>
<p><a href="#filters">Change filters</a> · <a href="#top">Back to top</a></p>
<p class="ai-line">AI draft, not reviewed by a person. Dates are planning estimates.</p>
</main></body></html>"""


def build(dist, today=None):
    if not (dist / "en").is_dir():
        return
    today = today or datetime.now(timezone.utc).date()
    rows = board.inventory()
    dates = board.calendar(rows)
    numbers = issue_numbers(yaml.safe_load(board.EXPORT.read_text()))
    css = dist / "en/_app/roadmap.css"
    css.parent.mkdir(parents=True, exist_ok=True)
    css.write_text((board.ROOT / "shell/roadmap.css").read_text())
    # One small, bookmarkable page per combination, including empty results.
    for area, kind in product(["", *AREAS], ["", *board.OPTIONAL["type"]]):
        path = dist / url(area, kind).strip("/") / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page(rows, dates, numbers, today, area, kind))


if __name__ == "__main__":
    build(Path(sys.argv[1]))
