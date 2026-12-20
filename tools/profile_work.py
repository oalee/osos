"""Credit links from the public build. Never resolve a person from a byline."""
import json
import re
from pathlib import Path

import items_index as items
from people import public_text, withheld
from say import paper_reports


def attach(members, nodes, records, reports):
    people = {p["id"]: p for p in members if p.get("profile_work")}
    authors, selected = {}, {}
    for node in nodes:
        if node["kind"] == "person" and not withheld(node):
            match = re.fullmatch(r"site/people/([a-z][a-z0-9-]*)\.yml", node.get("file") or "")
            if match and match[1] in people:
                authors[node["id"]] = people[match[1]]
                if node.get("author"):
                    # The graph defaults some unattributed ideas to the author.
                    # Only their curated selection belongs on the profile.
                    selected[match[1]] = set(node.get("lead", ()))
    public = {r["id"]: r for r in records
              if r.get("id") and r.get("scope") and not withheld(r)}
    for node in nodes:
        if node["kind"] != "idea" or withheld(node) or node.get("by_how") == "kept":
            continue
        record = public.get(node["id"])
        if not record:
            continue
        handle = (record.get("fields") or {}).get("Contributor")
        person = people.get(handle) if isinstance(handle, str) else authors.get(node.get("by"))
        if not person or not person.get("profile_records"):
            continue
        if person["id"] in selected and node["id"] not in selected[person["id"]]:
            continue
        if not any(p["slug"] == record["scope"] for p in person["projects"]):
            continue
        uid = items.public_id(node["id"])
        title = items.CONFIG["titles"].get(uid, [node["title"]])[0]
        if title and public_text(title) == title:
            person.setdefault("ideas", []).append(dict(title=title, url=f"/en/ideas/{uid}/",
                ai=str(node.get("made_by", "")).lower().startswith("ai")))

    # A reviewer may choose a named byline without agreeing to link accounts.
    # Only use a stable address explicitly included in the approved snapshot.
    for slug, spec in reports.items():
        if not paper_reports.public_paper(slug):
            continue
        for version, sheets in spec.get("versions", {}).items():
            if not re.fullmatch("[1-9][0-9]{0,5}", version):
                continue
            for sheet in sheets:
                if sheet.get("credit") != "named" or withheld(sheet):
                    continue
                person = people.get(sheet.get("profile"))
                if not person or person.get("test") or person.get("ai") or sheet.get("pen") != person["display_name"]:
                    continue
                for project in person["projects"]:
                    if project["slug"] == slug and project.get("paper"):
                        person.setdefault("reviews", []).append(dict(title=project["paper"]["title"],
                            version=version, url=f"/en/papers/{slug}/versions/#v{version}"))


def enrich(dist, members):
    api = Path(dist) / "api"

    def read(file, key):
        path = api / file
        return json.loads(path.read_text())[key] if path.exists() else []

    attach(members, read("graph-views.json", "nodes"), read("records.json", "records"),
           paper_reports.load("OSOS_APPROVED_REPORTS"))
