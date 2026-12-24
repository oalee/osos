#!/usr/bin/env python3
"""Plan offline, reconcile a public project board, or snapshot managed issues.

Use plan/apply/export --project SLUG (default osos). Each work.yml is a
canonical inventory list or absent. Project rows can use links: [project],
owner: unassigned, type: question/error, ai_draft: true and named milestones.
Run export after apply to resolve issue numbers on the next static build.
"""
import argparse
import base64
from datetime import date
import http.client
from http.cookies import SimpleCookie
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlencode

import yaml

if __package__:
    from . import mirror_projects as mirror, privacy_scan
else:
    import mirror_projects as mirror
    import privacy_scan

ROOT = Path(mirror.ROOT)
INVENTORY = ROOT / "site/projects/osos/work.yml"
EXPORT = ROOT / "docs/board/issues.yml"
REPO = "/osos/osos"
BOARD = "Building OSOS"
COLUMNS = {"waiting-author": "Waiting on the author", "ready": "Ready",
           "in-progress": "In progress", "in-review": "In review", "done": "Done"}
MILESTONES = [f"Step {i}" for i in range(1, 7)] + ["Organize at scale", "Researcher pull requests"]
FACETS = {"owner": "claude codex author".split(),
          "area": "contribute organize people learn video release infra".split(),
          "kind": "build fix rehearse design decision".split()}
OPTIONAL = {"type": ["bug", "feature", "task", "decision"], "priority": ["p1", "p2", "p3"]}
ALL_FACETS = FACETS | OPTIONAL
LABELS = {f"{field}:{name}": color
          for field, color in zip(ALL_FACETS, ("7957a8", "21766a", "285a9b", "a04858", "916018"))
          for name in ALL_FACETS[field]}
PLAN = re.compile(r"Milestone: ([A-Za-z0-9 -]+)(?: · Start: ([0-9-]+))?(?: · Due: ([0-9-]+))?")
TEXT = ("title", "goal", "why", "done-when")
MARK = re.compile(r"<!-- osos-board:([A-Z][A-Z0-9+-]{0,49}) -->")
PRIVATE = re.compile(r"wlf|localhost|password|passwd|secret|api[ _-]?key|bearer|token|"
                     r"private key|gh[pousr]_|github_pat_|\bsk-|[a-z0-9]{28,}", re.I)


class BoardError(ValueError):
    """Only fixed messages and locally constructed request paths are safe to print."""


class ForgeError(BoardError):
    def __init__(self, status, method, path):
        self.status = status
        super().__init__(f"Forgejo {method} {path} returned {status}")


def require(ok, message="Invalid or private board content"):
    if not ok:
        raise BoardError(message)


def screen(text):
    # Linked worktrees normally have no local list. Delegate all matching to
    # the existing scanner, including its normalization and project lists.
    primary = ROOT / ".privacy-words.txt"
    sibling = ROOT.parent / "osos" / primary.name
    if not os.getenv("OSOS_PRIVACY_LISTS") and not primary.exists() and sibling.exists():
        if sibling not in privacy_scan.LISTS:
            privacy_scan.LISTS.append(sibling)
    require(any(p.is_file() and p.stat().st_size for p in privacy_scan.LISTS),
            "Privacy scanner needs a configured list")
    require(not privacy_scan.scan(text))


def plain(value):
    # Only prose here. All links are constructed separately from allowlisted
    # records and tracked design documents. No inline URLs, HTML or mentions.
    require(isinstance(value, str) and value.strip() == value and value)
    require(re.fullmatch(r"[A-Za-z0-9 ,.'’?!()_-]+", value)
            and not re.search(r"\.(?! |$)", value) and not PRIVATE.search(value))


def visible(entry):
    return (not any(entry.get(k) for k in ("private", "blind", "hidden", "wlf_text"))
            and entry.get("public", True) is True and entry.get("visibility", "public") == "public"
            and entry.get("status") not in ("private", "blind", "hidden", "draft"))


def public_projects():
    """Only public graph entries backed by a known public repository.
    Several parts share the parent repository. Never sync into that parent.
    """
    projects = yaml.safe_load((ROOT / "site/map/graph.yml").read_text())["projects"]
    mirrors = yaml.safe_load((ROOT / "projects/repos.yml").read_text())
    config = json.loads((ROOT / "editor/config.json").read_text())
    hidden = set(config.get("private_roots", [])) | set(config.get("blind_roots", []))
    papers = (config.get("proposals") or {}).get("papers", {})
    blocked = {config.get("projects", {}).get(label) for label in hidden}
    blocked.update(meta.get("slug") for label, meta in papers.items()
                   if label in hidden or not visible(meta))
    blocked.update(p["slug"] for p in projects if not visible(p))
    blocked.discard(None)
    repos = {"osos/osos"} | {"osos/" + name for name, spec in mirrors.items() if visible(spec)}
    return {p["slug"]: p for p in projects if p["slug"] not in blocked and p.get("repo") in repos
            and p.get("nested_in") not in blocked
            and re.fullmatch("[a-z0-9][a-z0-9-]*", p["slug"])
            and "wlf" not in p["slug"] and "wlf" not in p["repo"]}


def project_file(slug, name):
    folder = ROOT / "site/projects" / slug
    path = folder / name
    require(folder.resolve() == folder and not path.is_symlink())
    return path


def export_path(slug):
    return EXPORT if slug == "osos" else project_file(slug, "issues.yml")


def board_title(slug):
    return BOARD if slug == "osos" else "Project work"


def links(row, slug="osos"):
    if slug != "osos" and row["links"] == ["project"]:
        return f"[Project]({mirror.PUBLIC}/en/projects/{slug}/)"
    record, doc = row["links"]
    require(re.fullmatch(r"[IDQ]-[0-9]{3}", record)
            and re.fullmatch(r"docs/(?:design|system)/[a-z0-9-]+\.md", doc)
            and (ROOT / doc).is_file())
    return (f"[{record}]({mirror.PUBLIC}/en/record/osos-{record.lower()}/) · "
            f"[Design]({mirror.PUBLIC}/git/osos/osos/src/branch/main/{doc})")


def body(row, slug="osos"):
    # Forgejo has one milestone slot. Preserve the long-term milestone in
    # the issue when the slot is occupied by a week, including on export.
    plan = ""
    if any(k in row for k in ("iteration", "start", "due")):
        plan = "Milestone: " + row["milestone"]
        for key in ("start", "due"):
            if key in row:
                plan += f" · {key.title()}: {row[key]}"
        plan += "\n\n"
    draft = " · AI draft, not reviewed by a person." if row.get("ai_draft") else ""
    return (f"**Goal**\n\n{row['goal']}\n\n**Why**\n\n{row['why']}\n\n"
            f"**Done when**\n\n{row['done-when']}\n\n{plan}{links(row, slug)}{draft}\n\n"
            f"<!-- osos-board:{row['id']} -->")


def label_set(slug):
    if slug == "osos":
        return LABELS
    return LABELS | {"owner:unassigned": "7957a8", "type:error": "a04858", "type:question": "a04858"}


def labels(row):
    return [f"{k}:{row[k]}" for k in ALL_FACETS if k in row]


def week_day(week, day):
    require(isinstance(week, str) and re.fullmatch(r"[0-9]{4}-W[0-9]{2}", week))
    try:
        return date.fromisocalendar(int(week[:4]), int(week[-2:]), day)
    except ValueError:
        raise BoardError("Invalid ISO week") from None


def calendar(rows, slug="osos"):
    """Dates belong to the whole milestone. Declare once or repeat consistently."""
    dates = {name: {} for name in MILESTONES} if slug == "osos" else {}
    for row in rows:
        if "iteration" in row:
            week = row["iteration"]
            dates[week] = dict(start=week_day(week, 1), due=week_day(week, 7))
        span = dates.setdefault(row["milestone"], {})
        for key in ("start", "due"):
            if key in row:
                value = row[key]
                require(type(value) is date or isinstance(value, str))
                try:
                    parsed = date.fromisoformat(str(value))
                except ValueError:
                    raise BoardError("Invalid milestone date") from None
                require(str(value) == parsed.isoformat() and span.setdefault(key, parsed) == parsed,
                        "Invalid or conflicting milestone dates")
        require(span.get("start", date.min) <= span.get("due", date.max), "Reversed milestone dates")
    return dates


def validate(rows, slug="osos"):
    require(isinstance(rows, list) and (rows or slug != "osos"))
    seen = set()
    for r in rows:
        required = {*TEXT, *FACETS, "id", "status", "milestone", "links"}
        extra = {*OPTIONAL, "iteration", "start", "due"}
        if slug != "osos":
            extra.add("ai_draft")
        require(isinstance(r, dict) and required <= set(r) <= required | extra)
        require("ai_draft" not in r or r["ai_draft"] is True)
        require(MARK.fullmatch(f"<!-- osos-board:{r['id']} -->") and r["id"] not in seen
                and not PRIVATE.search(r["id"]))
        seen.add(r["id"])
        for key in TEXT:
            plain(r[key])
        require(r["status"] in COLUMNS)
        if slug == "osos":
            require(r["milestone"] in MILESTONES)
        else:
            plain(r["milestone"])
            require(re.fullmatch("[A-Za-z][A-Za-z0-9 -]{0,69}", r["milestone"]))
        require(all(label in label_set(slug) for label in labels(r)))
        require(isinstance(r["links"], list) and (len(r["links"]) == 2 or
                slug != "osos" and r["links"] == ["project"]))
        require(not PRIVATE.search(" ".join(r["links"])))
    calendar(rows, slug)
    screen("\n".join(r["title"] + "\n" + body(r, slug) for r in rows))
    screen(yaml.safe_dump(rows))


def inventory(slug="osos", *, catalog=None):
    if slug == "osos":
        path = INVENTORY
    else:
        require(slug in (public_projects() if catalog is None else catalog), "Project unavailable")
        path = project_file(slug, "work.yml")
        if not path.exists():
            return []
    raw = path.read_text()
    screen(raw)
    rows = yaml.safe_load(raw)
    validate(rows, slug)
    # Comments, hidden duplicate keys and alternate encodings would otherwise
    # evade checks on the parsed values while still entering public Git.
    require(raw == dump(rows), "Use canonical board YAML")
    return rows


def dump(rows):
    return yaml.safe_dump(rows, sort_keys=False, width=110)


class Forge:
    """Loopback only. No redirects, proxies, persisted cookies or error bodies."""

    def __init__(self, slug="osos"):
        require(slug in public_projects(), "Project unavailable")
        self.slug = slug
        self.repo = "/osos/" + slug
        self.password = mirror.admin_secret()
        require(self.password, "Missing forge login")
        self.cookies = SimpleCookie()
        self.csrf = ""

    def request(self, method, path, data=None, *, web=False, form=False):
        headers = {}
        if web:
            headers["Cookie"] = "; ".join(c.key + "=" + c.value for c in self.cookies.values())
            headers["X-Csrf-Token"] = self.csrf
            headers["Origin"] = mirror.PUBLIC
            headers["Host"] = mirror.PUBLIC.split("//")[1]
        else:
            auth = f"{mirror.ADMIN}:{self.password}".encode()
            headers["Authorization"] = "Basic " + base64.b64encode(auth).decode()
            path = "/api/v1/repos" + self.repo + path
        payload = None
        if data is not None:
            payload = (urlencode(data) if form else json.dumps(data)).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
        conn = http.client.HTTPConnection("127.0.0.1", 3001, timeout=30)
        try:
            conn.request(method, path, payload, headers)
            reply = conn.getresponse()
            raw = reply.read()
            if web:
                for cookie in reply.headers.get_all("Set-Cookie", []):
                    self.cookies.load(cookie)
                if method == "POST" and reply.status in (302, 303):
                    return ""
            if not 200 <= reply.status < 300:
                raise ForgeError(reply.status, method, path)
            return raw.decode() if web else (json.loads(raw) if raw else None)
        finally:
            conn.close()

    def page(self, path):
        from bs4 import BeautifulSoup
        doc = BeautifulSoup(self.request("GET", path, web=True), "html.parser")
        csrf = doc.select_one('input[name="_csrf"], meta[name="_csrf"]')
        if csrf:
            self.csrf = csrf.get("value") or csrf["content"]
        return doc

    def post(self, path, **fields):
        # Forgejo 15 checks cross-site requests statelessly and no longer puts _csrf in its forms
        return self.request("POST", path, dict(fields, _csrf=self.csrf) if self.csrf else fields, web=True, form=True)

    def login(self):
        doc = self.page("/user/login")
        require(self.csrf or doc.select_one('form[action$="/user/login"]'), "Missing login form")
        self.post("/user/login", user_name=mirror.ADMIN, password=self.password)


def items(api, route):
    page = 1
    while True:
        sep = "&" if "?" in route else "?"
        batch = api.request("GET", f"{route}{sep}limit=50&page={page}")
        if not batch:
            break
        yield from batch
        page += 1


def managed(api):
    issues = {}
    for issue in items(api, "/issues?type=issues&state=all"):
        content = issue.get("body") or ""
        if issue.get("pull_request") or "<!-- osos-board:" not in content:
            continue
        ids = MARK.findall(content)
        require(len(ids) == 1 and content.count("<!-- osos-board:") == 1
                and ids[0] not in issues, "Ambiguous issue marker")
        issues[ids[0]] = issue
    return issues


def project(api, create):
    # Forgejo 15 provides project controls through its session web API.
    projects = api.repo + "/projects"
    title = board_title(api.slug)
    api.login()

    def find():
        found = set()
        page = 1
        while True:
            doc = api.page(f"{projects}?state=all&page={page}")
            for a in doc.select("a[href]"):
                match = re.fullmatch(r"(?:/git)?" + projects + r"/(\d+)/?", a["href"])
                if match and a.get_text(strip=True) == title:
                    found.add(int(match[1]))
            if not doc.select_one(f'a[rel="next"], .pagination a[href*="page={page + 1}"]'):
                break
            page += 1
        require(len(found) <= 1, "Duplicate project")
        return found.pop() if found else None

    number = find()
    if not number and create:
        api.post(projects + "/new", title=title, template_type=0, card_type=0)
        number = find()
    require(number, "Board unavailable. Check login and project access")
    return f"{projects}/{number}"


def read_board(api, path, empty_ok=False):
    doc = api.page(path + "?state=all")
    columns, cards = {}, {}
    for col in doc.select(".project-column"):
        title = col.select_one(".project-column-title-text, .project-column-title-label") or col.select_one(
            ".project-column-title, .project-column-header h3")
        edit = col.select_one("[data-modal-project-column-title-input]")
        name = edit["data-modal-project-column-title-input"] if edit else title.get_text(strip=True)
        require(name not in columns, "Duplicate board column")
        columns[name] = int(col["data-id"])
        for card in col.select(".issue-card[data-issue]"):
            cards[int(card["data-issue"])] = name
    require(columns or empty_ok, "Cannot read project columns")
    for default in ("Uncategorized", "Uncategorised"):   # Forgejo 15 always shows its default column; cards there get moved
        if default in columns and len(columns) > 1 and not any(v == default for v in cards.values()):
            del columns[default]
    return columns, cards


def setup(api, path):
    columns, cards = read_board(api, path, empty_ok=True)   # Forgejo 15 makes a project with no columns
    names = list(COLUMNS.values())
    if len(columns) == 1 and not cards and next(iter(columns)) in ("", "Uncategorized", "Uncategorised"):
        cid = next(iter(columns.values()))
        api.request("PUT", f"{path}/{cid}", {"title": names[0], "color": ""}, web=True)
        columns, cards = read_board(api, path)
    require(set(columns) <= set(names), "Unexpected project columns")
    for name in names:
        if name not in columns:
            try:
                api.post(path + "/columns/new", title=name, color="")
            except ForgeError as error:
                # Older board forms post directly to the project. Never
                # retry an ambiguous failure that may have created a column.
                if error.status not in (404, 405):
                    raise
                api.post(path, title=name, color="")
    columns, cards = read_board(api, path)
    require(set(columns) == set(names), "Incomplete project board")
    if list(columns) != names:
        order = [{"columnID": columns[name], "sorting": n} for n, name in enumerate(names)]
        api.request("POST", path + "/move", {"columns": order}, web=True)
        columns, cards = read_board(api, path)
        require(list(columns) == names, "Unexpected column order")
    return columns, cards


def ensure(api, route, key, wanted):
    query = "?state=all" if route == "/milestones" else ""
    existing = {}
    for item in items(api, route + query):
        require(item[key] not in wanted or item[key] not in existing, "Ambiguous managed name")
        existing[item[key]] = item
    for name in wanted:
        fields = {}
        if route == "/labels":
            fields["color"] = "#" + wanted[name]
        elif due := wanted[name].get("due"):
            fields["due_on"] = f"{due}T00:00:00Z"
        if name not in existing:
            existing[name] = api.request("POST", route, {key: name, **fields})
        elif "due_on" in fields and (existing[name].get("due_on") or "")[:10] != str(due):
            api.request("PATCH", f"{route}/{int(existing[name]['id'])}", fields)
    return {name: item["id"] for name, item in existing.items()}


def verify_repository(api):
    if api.slug == "osos":
        return
    repo = api.request("GET", "")
    require(repo.get("full_name") == "osos/" + api.slug and repo.get("private") is False
            and not repo.get("archived"), "Public project repository unavailable")


def apply(api, rows):
    validate(rows, api.slug)
    verify_repository(api)
    existing = managed(api)
    path = project(api, True)
    columns, cards = setup(api, path)
    available = label_set(api.slug)
    tags = ensure(api, "/labels", "name", available)
    milestones = ensure(api, "/milestones", "title", calendar(rows, api.slug))
    targets = {}
    for r in rows:
        issue = existing.get(r["id"])
        target = r.get("iteration", r["milestone"])
        fields = dict(title=r["title"], body=body(r, api.slug), milestone=milestones[target])
        wanted = {tags[k] for k in labels(r)}
        if not issue:
            issue = api.request("POST", "/issues", dict(fields, labels=sorted(wanted)))
        else:
            route = f"/issues/{int(issue['number'])}"
            actual = dict(issue, milestone=(issue.get("milestone") or {}).get("id"))
            patch = {k: v for k, v in fields.items() if v != actual[k]}
            if patch:
                api.request("PATCH", route, patch)
            current = {t["id"] for t in issue["labels"] or []}
            wanted.update(current - {tags[k] for k in available})
            if wanted != current:
                api.request("PUT", route + "/labels", {"labels": sorted(wanted)})
        state = "closed" if r["status"] == "done" else "open"
        if issue["state"] != state:
            api.request("PATCH", f"/issues/{int(issue['number'])}", {"state": state})
        iid = int(issue["id"])
        if iid not in cards:
            api.post(f"{api.repo}/issues/projects?issue_ids={iid}", id=int(path.split("/")[-1]))
        targets[iid] = COLUMNS[r["status"]]

    # Send the complete ordered destination list once per changed column.
    for name, cid in columns.items():
        moved = [i for i in targets if targets[i] == name and cards.get(i) != name]
        if moved:
            keep = [i for i in cards if cards[i] == name and targets.get(i, name) == name]
            order = [{"issueID": i, "sorting": n} for n, i in enumerate(keep + moved)]
            api.request("POST", f"{path}/{cid}/move", {"issues": order}, web=True)
    _, final = read_board(api, path)
    require(all(final.get(i) == name for i, name in targets.items()), "Column verification failed")


def snapshot(api):
    verify_repository(api)
    path = project(api, False)
    _, cards = read_board(api, path)
    statuses = {v: k for k, v in COLUMNS.items()}
    result = []
    for key, issue in sorted(managed(api).items()):
        # Reconstruct the public fields, never serialize a Forgejo response.
        content = issue["body"].replace("\r\n", "\n")
        parts = content.split("\n\n")
        plan = {}
        milestone = issue["milestone"]["title"]
        if len(parts) == 9:
            match = PLAN.fullmatch(parts.pop(6))
            require(match, "Unexpected milestone information")
            if milestone != match[1]:
                plan["iteration"] = milestone
            milestone = match[1]
            for name, value in zip(("start", "due"), match.groups()[1:]):
                if value:
                    plan[name] = date.fromisoformat(value)
        require(len(parts) == 8)
        record = re.search(r"\[([IDQ]-\d{3})\]", parts[6])
        doc = re.search(r"main/(docs/[^)]+)\)", parts[6])
        if api.slug != "osos" and parts[6].endswith(" · AI draft, not reviewed by a person."):
            plan["ai_draft"] = True
        if api.slug != "osos" and parts[6].startswith("[Project]"):
            refs = ["project"]
        else:
            require(record and doc)
            refs = [record[1], doc[1]]
        row = dict(id=key, title=issue["title"], goal=parts[1], why=parts[3],
                   milestone=milestone, status=statuses[cards[issue["id"]]],
                   links=refs, **plan)
        row["done-when"] = parts[5]
        for facet in ALL_FACETS:
            values = [t["name"].split(":")[1] for t in issue["labels"]
                      if t["name"] in label_set(api.slug) and t["name"].startswith(facet + ":")]
            if values or facet in FACETS:
                require(len(values) == 1, "Missing or ambiguous issue label")
                row[facet] = values[0]
        require(content == body(row, api.slug), "Unexpected issue body")
        require(issue["state"] in ("closed", "open"))
        result.append(dict(number=int(issue["number"]), state=issue["state"], **row))
    validate([{k: v for k, v in item.items() if k not in ("number", "state")} for item in result], api.slug)
    return result


def export(api, target=None):
    target = target or export_path(api.slug)
    text = dump(snapshot(api))
    screen(text)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".yml.new")
    require(not tmp.is_symlink())
    tmp.write_text(text)
    tmp.replace(target)


def plan(rows, source=EXPORT, slug="osos"):
    previous = yaml.safe_load(source.read_text()) if source.exists() else []
    by_id = {i["id"]: i for i in previous}
    print("Offline comparison with last export" if previous else "Offline plan assuming an empty board")
    print("Ensure board", board_title(slug), " / ".join(COLUMNS.values()))
    print("Ensure labels", ", ".join(label_set(slug)))
    print("Ensure milestones", ", ".join(name + (" due " + str(d["due"]) if "due" in d else "")
                                         for name, d in calendar(rows, slug).items()))
    for r in rows:
        old = by_id.get(r["id"])
        state = "closed" if r["status"] == "done" else "open"
        if old and {k: v for k, v in old.items() if k != "number"} == dict(r, state=state):
            continue
        print("Update" if old else "Create", r["id"], "→", COLUMNS[r["status"]], r["title"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=("plan", "apply", "export"), default="plan")
    parser.add_argument("--project", default="osos", metavar="SLUG")
    args = parser.parse_args()
    slug = args.project
    catalog = public_projects()
    require(slug in catalog, "Project unavailable")
    if args.command == "export":
        export(Forge(slug))
        return
    rows = inventory(slug, catalog=catalog)
    if args.command == "plan":
        plan(rows, export_path(slug), slug)
    else:
        apply(Forge(slug), rows)


if __name__ == "__main__":
    try:
        main()
    except BoardError as exc:
        sys.exit(str(exc))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ImportError,
            http.client.HTTPException, yaml.YAMLError) as exc:
        # Never echo request data, response bodies, YAML snippets or credentials.
        sys.exit("Board sync stopped. Check screening, configuration and forge responses. "
                 + type(exc).__name__)
