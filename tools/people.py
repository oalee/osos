#!/usr/bin/env python3
"""OSOS public profiles: site/people/<id>.yml + the record -> DIST/api/people.json  (run after tools/api.py and tools/finances.py).

  people.py [DIST]     default DIST site/_build/staging/html. Reads DIST/api/finances.json and DIST/api/records.json.

Generated from the record, not invented: commits per project repository (Git), pages (files in site/projects/<slug>/),
records in the decision log by kind (graph), estimated hours (finances.json). Only `about` is written by the person.
Fields the person hides in `show` are left out of the JSON. Only display_name is published, never a real name.
"""
from collections import Counter, defaultdict
import datetime, json, os, re, subprocess, sys
from pathlib import Path
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand
import credit_labels
import finances as fin  # noqa: E402
from paper_history import PRIVATE  # noqa: E402


def count_commits(repo):
    try:
        return int(subprocess.run(["git", "-C", repo, "rev-list", "--count", "HEAD"], capture_output=True, text=True, timeout=30).stdout.strip() or 0)
    except Exception:
        return None


def pages(slug):
    d = os.path.join(ROOT, "site", "projects", slug)
    return sum(1 for r, _, fs in os.walk(d) for f in fs if f.endswith(".md")) if os.path.isdir(d) else 0


def public_text(value):
    """Use the manuscript history redactions for prose from older public YAML too."""
    return re.sub(r"\b(?:[ucsx][0-9a-f]{6,}|[A-Z]+-\d+)\b", "…", PRIVATE.sub("…", value), flags=re.I) if value else value


def withheld(row):
    return (any(row.get(k) for k in ("blind", "private", "draft", "withdrawn"))
            or row.get("visibility", "public") != "public"
            or row.get("status") in ("blind", "private", "withdrawn"))


def catalogue(site):
    """Same public project and paper sources as doors.py and papers.py, before their hooks."""
    def read(path):
        return (yaml.safe_load(path.read_text()) or {}) if path.exists() else {}

    graph = read(site/"map/graph.yml")
    projects = {p["slug"]: p for p in graph.get("projects", [])}
    papers = brand.expand(read(site/"map/papers.yml"))
    for path in (site/"projects").glob("*/paper.yml"):
        papers[path.parent.name] = read(path)
    blocked = {slug for slug, row in projects.items() if withheld(row)}
    for slug, row in papers.items():
        # This released paper uses "draft" for the reader-facing AI notice.
        # Keep boolean draft gates and every other visibility check intact.
        if (slug == "open-science-civic-tech" and slug in projects
                and isinstance(row.get("draft"), str) and row["draft"].startswith("Draft, written with AI")):
            row = dict(row, draft=False)
        if withheld(row):
            blocked.add(slug)

    def allowed(slug):
        return (isinstance(slug, str) and re.fullmatch("[a-z][a-z0-9-]*", slug)
                and public_text(slug) == slug and "wlf" not in slug and slug not in blocked
                and (not projects or slug in projects))

    return projects, papers, allowed


def git_work(allowed, legacy):
    """One history scan. Keep only the public date, single project and explicit trailer credits."""
    if not (Path(ROOT)/".git").exists():
        return
    if subprocess.run(["git", "-C", ROOT, "rev-parse", "--verify", "--quiet", "HEAD"],
                      stdout=subprocess.DEVNULL).returncode:
        return
    history = subprocess.check_output(
        ["git", "-C", ROOT, "log", "--no-merges", "--name-only", "-z", "--format=%x1e%as%x00%B",
         "--grep=^Change: ", "--", "site/projects"], text=True, errors="replace")
    for entry in history.split("\x1e")[1:]:
        day, message, *paths = entry.split("\0")
        slugs = {p.split("/")[2] for p in paths if p.lstrip().startswith("site/projects/")}
        if len(slugs) != 1 or not allowed(slug := slugs.pop()):
            continue
        body = message.rstrip().removesuffix("AI draft, not reviewed by a person.").rstrip()
        _, sep, block = body.rpartition("\n\n")
        lines = block.splitlines()
        if not sep or not all(": " in line for line in lines):
            continue
        changes = [line[8:] for line in lines if line.startswith("Change: ")]
        if len(changes) != 1:
            continue
        change = changes[0]
        trailers = {tuple(line.split(": ", 1)) for line in lines}
        if any(k.lower() in ("blind", "private", "visibility") and v.lower() not in ("no", "false", "public")
               for k, v in trailers):
            continue
        ai = any((k == "AI-help" and v.startswith("yes")) or
                 (k == "Made-by" and v.lower().startswith("ai")) for k, v in trailers)
        sizes = [int(v) for k, v in trailers if k == "Accepted-words" and re.fullmatch("[1-9][0-9]{0,6}", v)]
        addresses = {v.strip() for k, v in trailers if k == "Account-credit"}
        if addresses:
            if change in ("accept", "comment"):
                count = sizes[0] if change == "accept" and len(addresses) == len(sizes) == 1 else None
                for handle in addresses:
                    yield handle, "accepted" if change == "accept" else "comments", slug, day, ai, count
            continue
        # GAPS-01: no automatic association of old pens with platform accounts.
        for key, pen in trailers:
            handle = legacy.get((slug, pen))
            if handle and change == "accept" and key == "Suggested-by":
                yield handle, "accepted", slug, day, ai, None
        if change in ("accept", "edit", "fix", "correct"):
            for pen in {v for k, v in trailers if k in ("Commented-by", "Reported-by")}:
                if handle := legacy.get((slug, pen)):
                    kind = "report" if ("Reported-by", pen) in trailers and change in ("fix", "correct") else "comments"
                    yield handle, kind, slug, day, ai, None


def contributions(records, profiles, allowed):
    credits = defaultdict(list)
    names = Counter(y["display_name"] for y in profiles.values())
    legacy = {(slug, y["display_name"]): handle for handle, y in profiles.items()
              if not y.get("platform_account") and not y.get("former") and not y.get("ai") and names[y["display_name"]] == 1
              for slug in y.get("projects") or []}
    for handle, kind, slug, day, ai, count in git_work(allowed, legacy):
        if handle in profiles:
            item = dict(kind=kind, project=slug, date=day)
            if kind == "report":
                item.update(kind="comments", report=True)
            if ai:
                item["ai"] = True
            if count:
                item["words"] = count
            credits[handle].append(item)
    for record in records:
        slug = record.get("scope")
        handle = (record.get("fields") or {}).get("Contributor")
        if not isinstance(handle, str) or handle not in profiles or not allowed(slug) or withheld(record):
            continue
        day = str(record.get("date", ""))[:10]
        try:
            datetime.date.fromisoformat(day)
        except ValueError:
            day = ""
        kind = "comments" if record["kind"] == "comment" else "records"
        credits[handle].append(dict(kind=kind, project=slug, date=day))
    return credits


def main(argv):
    dist = Path(argv[0]) if argv else Path(ROOT)/"site/_build/staging/html"
    api = dist/"api"
    site = Path(ROOT)/"site"

    finances = api/"finances.json"
    fp = {p["slug"]: p for p in json.loads(finances.read_text())["projects"]} if finances.exists() else {}
    source = api/"records.json"
    records = json.loads(source.read_text())["records"] if source.exists() else []
    projects, papers, allowed = catalogue(site)
    profiles = {}
    # Descriptions of the named tools are separate from sign-in profiles and
    # never participate in legacy pen attribution or the human records graph.
    directory = site/"people"
    for path in sorted([*directory.glob("*.yml"), *directory.glob("agents/*.yml")]):
        y = yaml.safe_load(path.read_text()) or {}
        if not y.get("display_name"):
            raise ValueError("Missing display name")
        if not withheld(y) and not (y.get("former") and y["display_name"] == "a former contributor"):
            handle = y.get("id") or path.stem
            if (handle in profiles or (path.parent.name == "agents" and not y.get("ai"))
                    or not re.fullmatch(r"[a-z][a-z0-9-]*", handle) or public_text(handle) != handle):
                raise ValueError("Invalid or duplicate public profile")
            profiles[handle] = y
    credits = contributions(records, profiles, allowed)
    kinds = defaultdict(Counter)
    for record in records:
        if not withheld(record):
            kinds[record.get("scope")][record["kind"]] += 1
    people = []
    for handle, y in profiles.items():
        if credit_labels.is_test(y):
            continue
        show = y.get("show") or {}

        def on(key):
            return show.get(key, True)

        work = [w for w in credits[handle] if on("projects") and on("commits")
                and (w["kind"] != "comments" or on("comments"))]
        counts = Counter(w["kind"] for w in work)
        slugs = dict.fromkeys(s for s in y.get("projects") or [] if on("projects") and allowed(s))
        slugs.update({w["project"]: None for w in work if w["kind"] != "records"})
        projs = []
        for slug in slugs:
            project = projects.get(slug, {})
            f = fp.get(slug, {})
            title = project.get("title") or f.get("title") or slug.replace("-", " ").capitalize()
            p = dict(slug=slug, title=public_text(title), title_fa=public_text(project.get("title_fa")), page=f.get("page"),
                     home=f"/projects/{slug}/", costs=f"/finances/#fin-{slug}")
            if on("commits") and not y.get("platform_account") and (repo := fin.repo_of(slug)):
                p["commits"] = count_commits(repo)
            if on("pages"):
                p["pages"] = pages(slug)
            if on("records"):
                p["records"] = kinds[slug]
            if on("hours") and "hours" in f.get("total", {}):
                p["hours_estimate"] = f["total"]["hours"]
            if slug in papers:
                paper = papers[slug]
                url = paper.get("url", f"/en/papers/{slug}/")
                if re.fullmatch(r"/en/(?:papers/)?[a-z0-9-]+/", url):
                    p["paper"] = dict(title=public_text(paper.get("title", title)),
                                      title_fa=public_text(paper.get("title_fa")), url=url)
            projs.append(p)
        roles = sorted({role for slug, role in (y.get("roles") or {}).items()
                        if slug in slugs and role in ("author", "maintainer", "reviewer", "owner", "reader")})
        joined = str(y.get("joined") or "")[:7]
        out = dict(id=handle, display_name=y["display_name"], pseudonym=bool(y.get("pseudonym")),
                   role=y.get("role") if on("role") else None, roles=roles if on("role") else [],
                   about=y.get("about") if on("about") else None, about_fa=y.get("about_fa") if on("about") else None,
                   languages=[v for v in ("fa", "en") if v in (y.get("languages") or [])] if on("languages") else [],
                   joined=joined if on("joined") and re.fullmatch(r"\d{4}-\d{2}", joined) else "",
                   active=max((w["date"] for w in work), default="") if on("active") else "",
                   projects=projs, finances=on("finances"), ai=bool(y.get("ai")),
                   test=False,
                   former=bool(y.get("former")), listed=bool(y.get("listed", True)),
                   contributions={k: counts[k] for k in ("accepted", "comments", "records")},
                   work=[w for w in work if w["kind"] != "records"])
        # Only a stable, public handle can opt into new credit sources.
        out["profile_work"] = bool(on("projects") and on("commits"))
        out["profile_records"] = bool(out["profile_work"] and on("records"))
        if out["former"] and re.fullmatch(r"\d{4}-\d{2}", str(y.get("left", ""))):
            out["left"] = y["left"]
        if out["ai"]:
            for key in ("model", "run_by"):
                if y.get(key):
                    out[key] = y[key]
        for field in ("display_name", "role", "about", "about_fa", "model", "run_by"):
            if field in out:
                out[field] = public_text(out[field])
        people.append(out)
    data = {"generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "note": "Public profiles generated from the record. Only display_name is published; people choose what is shown.", "people": people}
    api.mkdir(parents=True, exist_ok=True)
    (api/"people.json").write_text(json.dumps(data, ensure_ascii=False))
    print("people: wrote public profiles")


if __name__ == "__main__":
    main(sys.argv[1:])
