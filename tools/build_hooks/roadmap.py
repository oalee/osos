"""Static plan and progress views, enhanced locally by roadmap.js."""
from datetime import datetime, timedelta, timezone
from html import escape
from itertools import product
from pathlib import Path
import re
import sys
from urllib.parse import urlencode

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools import board_sync as board, status_page

PLAN = "/en/roadmap/"
BASE = PLAN + "work/"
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


def listing(rows, numbers, group, render=card):
    if not rows:
        return '<p class="rm-empty">No matching work.</p>'
    return '<ul>' + ''.join(render(r, numbers, group) for r in rows) + '</ul>'


def columns(rows, group, names, numbers, render=card):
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
                    f'{listing(active[5:], numbers, group, render)}</details>')
            active = active[:5]
        if done:
            more += (f'<details><summary>{len(done)} done</summary>'
                     f'{listing(done, numbers, group, render)}</details>')
        result.append(f'<div class="rm-lane"><h3>{escape(name)} <span>{len(subset)}</span></h3>'
                      f'{listing(active, numbers, group, render) if active or not more else ""}{more}</div>')
    return '<div class="rm-lanes">' + ''.join(result) + '</div>'


def short(day):
    return day.strftime("%d %b").lstrip("0")


def timeline(rows, dates, milestones=None):
    platform = milestones is None
    if platform:
        milestones = board.MILESTONES
    # Inclusive days, with the same scale even when filtering the rows.
    points = [d for name in milestones for d in dates[name].values()]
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
    for milestone in milestones:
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
        name = milestone + (" · " + STEPS[milestone] if platform and milestone in STEPS else "")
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
<title>Work · Platform roadmap</title>{robots}
<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/roadmap.css">
</head><body><main class="rm" id="top">
<header><p>Updated {short(today)} {today.year} · <a href="{FORGE}/projects/1">Forgejo board</a></p>
<h1>Work</h1>
<a href="{PLAN}">Back to the roadmap</a>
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


STATES = {"planned": "Planned", "in-progress": "In progress", "waiting": "Waiting", "done": "Done"}
FIELDS = ("item", "theme", "state", "start", "target", "owner")


def keyed(rows):
    result = {}
    for row in rows:
        key = row["id"]
        board.require(re.fullmatch(r"[a-z][a-z0-9-]*", key) and key not in result,
                      "Invalid or duplicate roadmap key")
        result[key] = row
    return result


def overview(plan, year):
    quarters = []
    for i, q in enumerate(plan["quarters"], 1):
        board.require(q["id"] == f"{year}-Q{i}")
        results = "".join(f'<li>{escape(r)}</li>' for r in q["results"])
        months = ("Jan – Mar", "Apr – Jun", "Jul – Sep", "Oct – Dec")[i-1]
        quarters.append(f"""<article>
<h3><span>Q{i} <small>{months}</small></span>{escape(q["title"])}</h3>
<p>{escape(q["goal"])}</p><strong>Results</strong><ul>{results}</ul>
<div class="rp-gate"><strong>◆ Gate</strong>{escape(q["gate"])}</div></article>""")
    themes = "".join(f"""<li class="rp-c{int(t['color'])}"><h3>{escape(t['title'])}</h3>
{escape(t['outcome'])}</li>""" for t in plan["themes"])
    return f"""<header>
<nav aria-label="Roadmap"><a href="#plan">Explore the plan ↓</a>
<a href="#later">Later</a><a href="{BASE}">Work</a></nav>
<h1>Roadmap <span>{year}</span></h1>
<p class="rp-vision">{escape(plan['vision'])}</p>
<p><strong>Capacity</strong> · {escape(plan['capacity'])}</p>
<a href="/en/projects/osos/">Platform status and how to help</a></header>
<section><h2>The year by quarter</h2>
<div class="rp-quarters">{''.join(quarters)}</div></section>
<section><h2>Six outcomes</h2><ul class="rp-outcomes">{themes}</ul></section>"""


def axis(first, end, today):
    """Use one inclusive day scale for every zoom, including the December lead-in."""
    days = (end - first).days + 1
    marks, lines = [], []

    def mark(offset, kind, label):
        position = f' style="left:{100*offset/days:.5f}%"'
        marks.append(f'<span class="rp-{kind}"{position}>{label}</span>')
        lines.append(f'<span class="rp-{kind}"{position}></span>')
    for offset in range(days):
        day = first + timedelta(days=offset)
        if day.day == 1:
            if day.month in (1, 4, 7, 10):
                label = f'Q{day.month // 3 + 1} · {day:%b} {day.year}'
                kind = 'quarter'
            else:
                label = day.strftime("%b ’%y" if offset == 0 else "%b")
                kind = 'month'
            mark(offset, kind, label)
        if day.day in (8, 15, 22):
            mark(offset, "week", short(day))
    now = (today - first).days
    hidden = "" if 0 <= now < days else " hidden"
    if now > days * .9:
        hidden += " data-end"
    marker = f'<span class="rp-now" style="left:{100*now/days:.5f}%"{hidden}>'
    return f"""<div class="rp-axis"><b>{end.year} plan</b>
<div class="rp-grid" aria-hidden="true">{''.join(marks)}{marker}<b>Today</b></span></div></div>
<div class="rp-grid" aria-hidden="true">{''.join(lines)}{marker}</span></div>"""


def resources(item, theme, inventory, numbers):
    doc = "docs/" + item.get("design", theme["design"]) + ".md"
    board.require(re.fullmatch(r"docs/(?:design|system)/[a-z0-9-]+\.md", doc)
                  and (board.ROOT / doc).is_file(), "Missing roadmap design")
    links = [f'<a href="{FORGE}/src/branch/main/{doc}">Design document</a>']
    refs = item.get("board", [])
    for ref in [refs] if isinstance(refs, str) else refs:
        if ref in numbers:
            n = numbers[ref]
            links.append(f'<a href="{FORGE}/issues/{n}">Board issue #{n}</a>')
        else:
            title = inventory.get(ref, item)["title"]
            query = urlencode(dict(state="all", q=title))
            links.append(f'<a href="{FORGE}/issues?{escape(query)}">Find board issue</a>')
    if not refs:
        links.append(f'<a href="{FORGE}/projects/1">Work board</a>')
    return " · ".join(links)


def item_link(item):
    return f'<a href="#item={item["id"]}">{escape(item["title"])}</a>'


def detail(item, theme, owner, items, inventory, numbers):
    def related(keys):
        return "".join(item_link(items[k]) for k in keys) or "None"

    key = item["id"]
    blocked = [k for k, other in items.items() if key in other.get("depends", [])]
    note = f'<p>{escape(item["note"])}</p>' if item.get("note") else ""
    if item.get("gate"):
        progress = status_page.gate_result(item, "en") or "not measured yet"
        note += f'<p>Result so far · {escape(progress)}</p>'
    return f"""<article class="rp-detail" id="item={key}" tabindex="-1">
<a class="rp-return" href="#plan">Back to plan</a>
<p>{escape(theme['title'])} · {escape(item['quarter'].replace('-', ' '))}</p>
<h2>{escape(item['title'])}</h2>
<h3>Outcome</h3><p>{escape(theme['outcome'])}</p>
<dl><dt>State</dt><dd>{STATES[item['state']]}{' · ◆ Gate' if item.get("gate") else ''}</dd>
<dt>Start</dt><dd>{item['start']:%d %b %Y}</dd><dt>Target</dt><dd>{item['target']:%d %b %Y}</dd>
<dt>Owner</dt><dd>{owner}</dd></dl>{note}
<h3>Depends on</h3><div>{related(item.get("depends", []))}</div>
<h3>Blocks</h3><div>{related(blocked)}</div>
<p>{resources(item, theme, inventory, numbers)}</p></article>"""


def views(plan, inventory, numbers, today):
    themes, items = keyed(plan["themes"]), keyed(plan["items"])
    first, end = plan["horizon"]["from"], plan["horizon"]["practical_until"]
    days = (end - first).days + 1
    for it in items.values():
        board.require(it["theme"] in themes and it["state"] in STATES
                      and first <= it["start"] <= it["target"] <= end
                      and set(it.get("depends", [])) <= items.keys(), "Invalid roadmap item")
    lanes, rows, details = [], [], []
    for theme_id, theme in themes.items():
        name = escape(theme["title"])
        bars = []
        for key, it in items.items():
            if it["theme"] != theme_id:
                continue
            start, target = it["start"], it["target"]
            left = (start - first).days / days * 100
            width = ((target - start).days + 1) / days * 100
            state = it["state"]
            owner = escape(it.get("owner", "Unassigned"))
            attrs = (f'data-key="{key}" data-theme="{theme_id}" data-state="{state}" '
                     f'class="rp-c{int(theme["color"])}"')
            gate = ' <b class="rp-flag">◆ Gate</b>' if it.get("gate") else ""
            status = f'<span class="rp-status">{STATES[state]}</span>'
            bars.append(f"""<a href="#item={key}" {attrs}>
<span class="rp-label">{escape(it['title'])}{gate}
<small>{status} · {short(start)} {start.year} – {short(target)} {target.year}</small></span>
<span class="rp-track" aria-hidden="true"><i style="left:{left:.5f}%;width:{width:.5f}%"></i></span></a>""")
            rows.append(f"""<tr {attrs}><th scope="row">{item_link(it)}{gate}</th>
<td>{name}</td><td>{status}</td><td data-date="{start}">{short(start)} {start.year}</td>
<td data-date="{target}">{short(target)} {target.year}</td><td>{owner}</td></tr>""")
            details.append(detail(it, theme, owner, items, inventory, numbers))
        lanes.append(f'<section><h3>{name} <small>{len(bars)}</small></h3>{"".join(bars)}</section>')
    headings = "".join(f'<th scope="col" data-sort="{k}">{k.title()}</th>' for k in FIELDS)
    options = "".join(f'<option value="{k}">{escape(t["title"])}</option>' for k, t in themes.items())
    states = "".join(f'<option value="{k}">{v}</option>' for k, v in STATES.items())
    board_cols = "".join(f'<section data-column="{k}"><h3>{v}</h3><div></div></section>'
                         for k, v in STATES.items())
    later = "".join(f"""<li data-theme="{r['theme']}"><strong>{escape(themes[r['theme']]['title'])}</strong>
{escape(r['title'])}</li>""" for r in plan["later"])
    return f"""<section id="plan" tabindex="-1">
<h2>Explore the plan</h2>
<p>Dates are targets. A ◆ gate marks a condition for moving ahead.</p>
<nav class="rp-static"><a href="#timeline">Timeline</a> · <a href="#table">Table</a></nav>
<div class="rp-tools" hidden>
<div role="tablist" aria-label="Plan view">
<button role="tab" id="tab-timeline" aria-controls="timeline">Timeline</button>
<button role="tab" id="tab-table" aria-controls="table">Table</button>
<button role="tab" id="tab-board" aria-controls="board">Board</button></div>
<label>Group by <select id="group"><option value="theme">Theme</option>
<option value="state">State</option><option value="owner">Owner</option>
<option value="none">None</option></select></label>
<label>Theme <select id="theme"><option value="">All themes</option>{options}</select></label>
<label>State <select id="state"><option value="">All states</option>{states}</select></label>
<button id="clear" hidden>Clear filters</button></div>
<p id="count" role="status"></p>
<div id="timeline"><h3 class="rp-static">Timeline</h3>
<div class="rp-zoom" role="group" aria-label="Timeline zoom" hidden>
<button data-zoom="month">Month</button><button data-zoom="quarter">Quarter</button>
<button data-zoom="year">Year</button><span id="jump" role="group" aria-label="Jump to quarter" hidden>
<button>Q1</button><button>Q2</button><button>Q3</button><button>Q4</button></span>
<button id="today">Today</button></div>
<div class="rp-scroll" role="region" aria-label="Timeline by date" tabindex="0">
<div class="rp-canvas" data-first="{first}" data-days="{days}">
{axis(first, end, today)}
<div class="rp-lanes">{''.join(lanes)}</div></div></div></div>
<div id="table"><h3 class="rp-static">Table</h3>
<div class="rp-scroll" role="region" aria-label="Plan table" tabindex="0">
<table aria-label="Roadmap items"><thead><tr>{headings}</tr></thead><tbody>{''.join(rows)}</tbody></table>
</div></div>
<div id="board" hidden>{board_cols}</div></section>
<section id="later"><h2>Later · {plan['horizon']['to'].year}</h2>
<p>Possible directions. We’ll revisit these at the end of {end.year}.</p>
<ul>{later}</ul></section>
<div id="item-details">{''.join(details)}</div>
<dialog id="drawer" aria-labelledby="item-title"><button id="close">Close</button><div></div></dialog>"""


def roadmap(plan, rows, numbers, today):
    year = plan["horizon"]["practical_until"].year
    content = views(plan, {r["id"]: r for r in rows}, numbers, today)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Roadmap · {year}</title>
<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/ds.css">
<link rel="stylesheet" href="/en/_app/roadmap.css">
<script defer src="/en/_app/roadmap.js"></script>
</head><body class="ds-page"><div class="ds"><main class="rp" id="top">
{overview(plan, year)}{content}
<footer><a href="#top">Back to top</a> · <a href="{BASE}">Work</a>
<p class="ai-line">AI draft, not reviewed by a person. Plan updated {plan['today']:%d %b %Y}.</p></footer>
</main></div></body></html>"""


def build(dist, today=None):
    # Keep the translated reader page. MyST requires identical link targets
    # in both languages, so add the language-specific destination here.
    fa = dist / "fa/roadmap/index.html"
    if fa.is_file():
        source = fa.read_text()
        link = '<p><a href="/fa/projects/osos/">وضعیت سامانه و راه‌های کمک</a></p>'
        if "</h1>" in source and link not in source:
            fa.write_text(source.replace("</h1>", "</h1>" + link, 1))
    if not (dist / "en").is_dir():
        return
    today = today or datetime.now(timezone.utc).date()
    rows = board.inventory()
    dates = board.calendar(rows)
    numbers = issue_numbers(yaml.safe_load(board.EXPORT.read_text()))
    css = dist / "en/_app/roadmap.css"
    css.parent.mkdir(parents=True, exist_ok=True)
    css.write_text((board.ROOT / "shell/roadmap.css").read_text())
    (css.parent / "roadmap.js").write_text((board.ROOT / "shell/roadmap.js").read_text())
    plan = yaml.safe_load((board.ROOT / "docs/board/roadmap.yml").read_text())
    home = dist / PLAN.strip("/")
    home.mkdir(parents=True, exist_ok=True)
    home.joinpath("index.html").write_text(roadmap(plan, rows, numbers, today))
    # One small, bookmarkable page per combination, including empty results.
    for area, kind in product(["", *AREAS], ["", *board.OPTIONAL["type"]]):
        path = dist / url(area, kind).strip("/") / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page(rows, dates, numbers, today, area, kind))


if __name__ == "__main__":
    build(Path(sys.argv[1]))
