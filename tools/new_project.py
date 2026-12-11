#!/usr/bin/env python3
"""Open a new OSOS project: a folder in the main Git repository.

Usage: python3 tools/new_project.py --title "Plain title" --summary "What and why" [--topics a,b] [--status idea] [--slug x] [--by "name"]

Creates site/projects/<slug>/<slug>.md (the project page, with project.yml-style front matter),
registers it in site/map/graph.yml, site/myst.yml (hidden page) and site/projects.md.
Prints the slug. Nothing is published until ./publish.sh runs (the coordinator or the dashboard does that).
"""
import argparse, datetime, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
STATUSES = {"idea", "proposal", "active", "paused", "done"}


def slugify(t):
    s = re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")
    return s[:48].strip("-") or "project"


def q(s):
    return json.dumps(s, ensure_ascii=False)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--title", required=True)
    a.add_argument("--summary", required=True)
    a.add_argument("--topics", default="")
    a.add_argument("--status", default="idea")
    a.add_argument("--slug")
    a.add_argument("--by", default="the author")
    o = a.parse_args()
    title, summary = o.title.strip(), " ".join(o.summary.split())
    if not title or len(title) > 120 or not summary or len(summary) > 1200:
        sys.exit("title (1-120 chars) and summary (1-1200 chars) are required")
    if o.status not in STATUSES:
        sys.exit(f"status must be one of {sorted(STATUSES)}")
    slug = slugify(o.slug or title)
    topics = [slugify(t) for t in o.topics.split(",") if t.strip()]
    # block list: po4a (translation step of the build) rejects inline lists in front matter
    topics_block = "".join("\n    - " + t for t in topics) if topics else " []"
    d = SITE / "projects" / slug
    graph = (SITE / "map" / "graph.yml").read_text()
    if d.exists() or re.search(rf"\{{slug: {re.escape(slug)},", graph):
        sys.exit(f"a project with slug '{slug}' already exists")
    today = datetime.date.today().isoformat()
    d.mkdir(parents=True)
    (d / f"{slug}.md").write_text(f"""---
title: {q(title)}
project:
  slug: {slug}
  status: {o.status}
  topics:{topics_block}
  opened: {today}
  opened_by: {q(o.by)}
  reviewed: false
---

# {title}

{summary}

**Status:** {o.status} · **Opened:** {today} · **Slug:** `{slug}` · [Show in map](https://ososcience.duckdns.org/explore/#/map?focus={slug})

This project was just opened. Everything on this page can change; every change is kept in Git.

## What is wanted and why

{summary}

## Next steps

- Explain the idea in plain words.
- Name who it is for and what would help.
- List first deliverables.
""")
    tpl = ROOT / "tools" / "project_template"   # the rest of the package: placeholders and empty lists (tools/check_project.py)
    for f in sorted(tpl.iterdir()):
        body = f.read_text().replace("{title}", title.replace(chr(34), chr(92) + chr(34))).replace("{by}", o.by)
        (d / f.name.replace("SLUG", slug)).write_text(body)
    entry = (f"  - {{slug: {slug}, page: {q(f'projects/{slug}/{slug}.md')}, title: {q(title)}, "
             f"status: {o.status}, repo: null, goal: {q(summary[:300])}, topics: {json.dumps(topics)}}}\n")
    graph = graph.replace("project_links:\n", entry + "project_links:\n", 1)
    (SITE / "map" / "graph.yml").write_text(graph)
    myst = (SITE / "myst.yml").read_text()
    anchor = '        - title: "Proposals"\n'
    if anchor not in myst:
        sys.exit("could not find the Proposals entry in site/myst.yml")
    myst = myst.replace(anchor, f'        - title: {q(title)}\n          hidden: true\n          file: projects/{slug}/{slug}.md\n' + anchor, 1)
    (SITE / "myst.yml").write_text(myst)
    pm = (SITE / "projects.md").read_text()
    pm = pm.replace("## Proposals and ideas\n\n", f"## Proposals and ideas\n\n- [{title}](projects/{slug}/{slug}.md)\n", 1)
    (SITE / "projects.md").write_text(pm)
    print(slug)


if __name__ == "__main__":
    main()
