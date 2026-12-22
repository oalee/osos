#!/usr/bin/env python3
"""Build a public v2 snapshot. Default to counts. Pipe --sql to psql -X -v ON_ERROR_STOP=1."""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from osos_records.loader import Loader, lst
from say.request_guard import PRIVATE_DETAIL, public_record


EXCLUDE = re.compile(r"wlf|wom[ae]n[\s,،-]+life[\s,،-]+freedom|زن[\s،]+زندگی[\s،]+آزادی|"
                     r"\S+@\S+|(?:^|/)(?:private|internal|drafts?|unpublished)(?:/|$)", re.I)
LEVELS = {"open-science", "world", "project"}


def safe(value):
    return isinstance(value, str) and not (EXCLUDE.search(value) or PRIVATE_DETAIL.search(value))


def public(row):
    return (public_record(row) and not row.get("former") and not row.get("unpublished")
            and row.get("audience") not in ("private", "internal", "restricted")
            and row.get("status") not in ("internal", "unlisted", "unpublished"))


def visible(row):
    return public(row) and not EXCLUDE.search(str(row))


def read(path):
    return yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else {}


class PublicLoader(Loader):
    def load_graph_links(self, graph):
        # The legacy normalizer discards visibility on individual edges.
        super().load_graph_links({k: [r for r in graph.get(k, []) if visible(r)]
                                  for k in ("project_links", "links")})

    def add(self, rid, kind, row, file, **fields):
        # Nested proposals with their own audience must not create public edges.
        if kind == "problem" and file.startswith("site/problems/"):
            row["proposals"] = [p for p in row.get("proposals") or []
                                if isinstance(p, dict) and visible(p)]
        return super().add(rid, kind, row, file, **fields)


def profiles(site, blocked):
    people = {}
    directory = site / "people"
    for path in sorted([*directory.glob("*.yml"), *directory.glob("agents/*.yml")]):
        row = read(path)
        key = row.get("id", path.stem)
        name = row.get("display_name")
        # A public pen may also work on withheld projects. Never copy those memberships or bio.
        if (not public(row) or not safe(key) or not safe(name)
                or not re.fullmatch("[a-z][a-z0-9-]*", key) or not name
                or not (row.get("show") or {}).get("display_name", True)
                or (row.get("projects") and all(p in blocked for p in row["projects"]))):
            continue
        if key in people or (path.parent.name == "agents" and not row.get("ai")):
            raise ValueError("ambiguous public identity")
        model = row.get("model")
        people[key] = dict(id=key, kind="ai" if row.get("ai") else "human", display_name=name,
                           model=model if row.get("ai") and safe(model) else None)
    return people


def credit(row, people):
    mark = str(row.get("made_by", "")).strip()
    match = re.fullmatch(r"ai:\s*(claude|codex)(-[a-z0-9.-]+)?", mark, re.I)
    key = match[1].lower() if match else mark
    author = people.get(key)
    result = {}
    if author and (not match or author["kind"] == "ai"):
        result["made_by"] = key
        if match and match[2]:
            result["model"] = match[1] + match[2]
    for field in ("checked_by", "on_behalf_of"):
        who = row.get(field)
        if isinstance(who, str) and people.get(who, {}).get("kind") == "human":
            result[field] = who
    return result


def versions(root, slug):
    def git(*args):
        return subprocess.check_output(["git", "-C", root, *args], text=True).strip()

    if (root / ".git").exists():
        for tag in git("tag", "--list", f"paper/{slug}/v*").splitlines():
            if re.fullmatch(rf"paper/{re.escape(slug)}/v[1-9][0-9]*", tag):
                yield dict(paper_id="paper/" + slug, tag=tag,
                           git_commit=git("rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}"))


def card(key, kind, row, people):
    title = row.get("title")
    if not (safe(key) and safe(kind) and title and safe(title) and visible(row)):
        return None
    texts = []
    for lang, suffix in (("en", ""), ("fa", "_fa")):
        name = row.get("title" + suffix)
        summary = next((row.get(k + suffix) for k in
                        ("sentence", "summary", "plain", "statement", "goal", "definition")
                        if safe(row.get(k + suffix))), None)
        if name and safe(name):
            texts.append(dict(lang=lang, title=name, summary=summary))
    status = row.get("status") or row.get("stage")
    return dict(id=key, kind=kind, level=row.get("level") if row.get("level") in LEVELS else None,
                status=status if safe(status) else None, texts=texts, **credit(row, people))


def check_sources(root):
    # The loader walks per-kind directories. Refuse even ignored, untracked
    # YAML there, so a local draft cannot become a new public card.
    paths = ["site/map/*.yml", "site/people/*.yml", "site/problems/*.yml", "site/personas.yml",
             "site/projects/*/paper.yml", "site/projects/*/deliverables.yml", "site/projects/*/videos.yml",
             "site/qa/qa/*.yml", "site/projects/osos/research/*.yml", "site/decisions.md",
             "site/explorations.md", "projects/repos.yml"]
    git = ["git", "-C", root]
    if (subprocess.run([*git, "diff", "--quiet", "HEAD", "--", *paths]).returncode
            or subprocess.check_output([*git, "ls-files", "--others", "--", *paths])):
        raise ValueError("use a clean checkout of committed public sources")


def snapshot(root=ROOT):
    check_sources(root)
    site = root / "site"
    loader = PublicLoader(str(root))
    store = loader.load()
    graph = read(site / "map/graph.yml")
    bank = read(site / "map/ideas.yml")
    hidden = set(bank.get("hidden", []))
    papers = read(site / "map/papers.yml")
    for path in sorted((site / "projects").glob("*/paper.yml")):
        slug = path.parent.name
        if safe(slug):
            papers[slug] = read(path)
    blocked = {slug for slug, p in store.projects.items() if not safe(slug) or not visible(p)}
    for slug, p in papers.items():
        # This released reader's AI notice repeats its public status (tools/scale_build.py).
        draft = p.get("draft")
        if (slug == "open-science-civic-tech" and isinstance(draft, str)
                and draft.startswith("Draft, written with AI") and draft.rstrip(".") == p.get("status")):
            p["draft"] = False
        if not visible(p):
            blocked.add(slug)
    while True:
        children = {s for s, p in store.projects.items() if p.get("parent") in blocked
                    or p.get("nested_in") in blocked}
        if children <= blocked:
            break
        blocked |= children

    people = profiles(site, blocked)
    items, edges, tags = {}, {}, []
    placements = {r["id"]: r for r in graph.get("question_placements", [])}
    # Some normalised children (claims, videos, deliverables) lose the
    # visibility flags of the enclosing file. Recheck that boundary too.
    excluded_files = set()
    for file in {f for f, _ in store.where.values() if f.startswith("site/projects/")}:
        parent = read(root / file)
        if isinstance(parent, dict) and (not public(parent) or parent.get("project") in blocked):
            excluded_files.add(file)

    def canonical(ref):
        return loader.nid(str(ref).replace("problems/", "problem/", 1))

    def connect(source, relation, target, state="recorded", row=None):
        a, b = canonical(source), canonical(target)
        if a in items and b in items and safe(relation):
            provenance = credit(row or {}, people)
            edges[a, relation, b] = dict(source=a, relation=relation, target=b, state=state,
                                         made_by=provenance.get("made_by"), model=provenance.get("model"))

    for rid, record in store.records.items():
        key = canonical(rid)
        kind = record["kind"]
        raw = store.raw[rid]
        file = store.where[rid][0]
        if (kind in ("issue", "person") or not safe(file) or file in excluded_files or not visible(raw)
                or not public(record) or (kind == "discussion" and raw["id"] not in items)
                or rid in hidden or rid.split("/")[-1] in hidden
                or record["scope"] in blocked or raw.get("project") in blocked
                or any(file.startswith(f"site/projects/{s}/") for s in blocked)
                or (kind == "project" and raw["slug"] in blocked)):
            continue
        extra = store.lists["ideas_yml"].get(rid[5:], {}) if rid.startswith("osos/") else {}
        placement = placements.get(rid, {})
        if not visible(extra) or not visible(placement) or placement.get("project") in blocked:
            continue
        row = {**raw, **placement, "title": extra.get("title") or record.get("title"), "status": record.get("status"),
               "sentence": record.get("sentence")}
        item = card(key, kind, row, people)
        if item:
            items[key] = item

    for slug, row in papers.items():
        key = "paper/" + slug
        if slug in blocked or "project/" + slug not in items or not re.fullmatch("[a-z0-9-]+", slug):
            continue
        item = card(key, "paper", dict(row, level="project"), people)
        if item:
            items[key] = item
            tags.extend(versions(root, slug))
            connect(key, "reports-on", slug)

    for link in store.links:
        connect(link["from"], link["type"], link["to"])
    for rid, raw in store.raw.items():
        if canonical(rid) not in items:
            continue
        row = {**raw, **placements.get(rid, {})}
        for field in ("parent", "project", "works_on", "asked_about", "serves", "blocks"):
            for target in lst(row.get(field)):
                if not isinstance(target, str):
                    continue
                if store.records[rid]["kind"] == "problem" and field in ("parent", "serves") and "/" not in target:
                    target = "problem/" + target
                connect(rid, "part-of" if field in ("parent", "project") else field.replace("_", "-"), target)
    # Explicit human rejections also suppress earlier suggested addresses.
    decisions = {(r["idea"], r["problem"]): r for r in
                 read(site / "map/idea-problem-links.yml").get("links", [])}
    for local, note in store.lists["ideas_yml"].items():
        for slug in note.get("proposed_addresses", []):
            decisions.setdefault((local, slug), {"state": "proposed"})
    for (local, slug), row in decisions.items():
        src, dst = "osos/" + local, "problem/" + slug
        edges.pop((src, "addresses", dst), None)
        if visible(row) and (row["state"] == "proposed" or
                             (row["state"] == "accepted" and row.get("accepted_by") == "person")):
            connect(src, "addresses", dst, row["state"], row)

    if not items:
        raise ValueError("refusing an empty snapshot")
    return dict(people=list(people.values()), items=list(items.values()), links=list(edges.values()), versions=tags)


def emit(data, out):
    print(r"""\set ON_ERROR_STOP on
BEGIN;
SET LOCAL search_path = v2, pg_catalog;
LOCK TABLE v2.item IN SHARE ROW EXCLUSIVE MODE;
CREATE TEMP TABLE incoming (doc jsonb) ON COMMIT DROP;
COPY incoming FROM STDIN WITH (FORMAT csv);""", file=out)
    csv.writer(out, lineterminator="\n").writerow([json.dumps(data, ensure_ascii=False, separators=(",", ":"))])
    print(r"\.", file=out)
    print((ROOT / "core/import.sql").read_text(), file=out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sql", action="store_true", help="emit a transaction for a dedicated v2 mirror")
    args = parser.parse_args()
    data = snapshot()
    if args.sql:
        emit(data, sys.stdout)
    else:
        print({k: len(v) for k, v in data.items()})
