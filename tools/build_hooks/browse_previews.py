"""Unlinked English browsing previews. Run after the items hook. AI draft."""
from collections import defaultdict
from html import escape
import json
from pathlib import Path
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import idea_map
import items_index
import problems
import scale_build
from scale_places import FIELDS, subjects

HEADINGS = {"idea": "By the problem they address", "question": "By what they ask about",
            "project": "By what they work on"}
LEVELS = {"open-science": "Open science", "world": "In the world", "project": "In a project"}
ROOTS = tuple("problem/" + slug for slug in problems.ROOTS)
LIMIT = 20


def public_cards(graph, items, projects, papers, nodes):
    """Apply the browser's release screening to members and subjects alike."""
    keys = {(r["kind"], items_index.public_id(k)): k for k, r in graph.items()}
    cards = {}
    for rows in (items, projects, papers):
        for row in rows:
            key = keys.get((row["kind"], row["id"]))
            if key is None:
                continue
            card = scale_build.project(row, papers=True)
            if card:
                card["area"] = nodes.get(key, {}).get("area") or row.get("area")
                cards[key] = card
    for card in cards.values():
        if not re.fullmatch(r"/en/(?:[a-z0-9-]+/)+", card["url"]):
            raise ValueError("Unsafe preview destination")
    return cards


def placements(graph, cards):
    """Count each item once per explicit subject or wider problem."""
    groups = {kind: defaultdict(set) for kind in FIELDS}
    branches = {root: set() for root in ROOTS}
    for key in cards:
        kind = graph[key]["kind"]
        if kind not in FIELDS:
            continue
        _, owners = subjects(graph, cards, key)
        for owner in owners or {None}:
            groups[kind][owner].add(key)
            if owner in branches:
                branches[owner].add(key)
    return groups, branches


def area_name(card):
    return items_index.AREAS.get(card.get("area"), {}).get("title", "No area yet")


def link(card):
    return f'<a href="{escape(card["url"])}">{escape(card["title"])}</a>'


def pages(url, entries):
    for start in range(0, len(entries) or 1, LIMIT):
        def address(offset):
            return url + (f"page/{offset // LIMIT + 1}/" if offset else "")

        nav = []
        if start:
            nav.append(f'<a rel="prev" href="{address(start - LIMIT)}">← Previous</a>')
        if start + LIMIT < len(entries):
            nav.append(f'<a rel="next" href="{address(start + LIMIT)}">Next →</a>')
        if nav:
            nav.insert(1 if start else 0, f'{start + 1}–{min(start + LIMIT, len(entries))} of {len(entries)}')
        yield address(start), entries[start:start + LIMIT], (
            '<nav class="trail" aria-label="Pages">' + " · ".join(nav) + '</nav>' if nav else "")


def document(title, body):
    head = problems.head(title, "Browse proposed connections to open science.", "en", "")
    head = re.sub(r'<link rel="alternate"[^>]+>', '<meta name="robots" content="noindex">', head)
    styles = ('<link rel="stylesheet" href="/en/_app/problems-preview.css">'
              '<link rel="stylesheet" href="/en/_app/browse-preview.css">')
    return (head.replace("</head>", styles + "</head>") +
            f'<main class="levels browse-preview"><header><h1 class="ol-h1">{escape(title)}</h1>'
            '<p class="quiet">Preview · AI draft, awaiting human review</p></header>' +
            body + '</main><script src="/en/_app/browse-preview.js"></script>' + problems.foot())


def controls(keys, graph, cards):
    fields = ['<label>Search this page<input type="search" placeholder="Search by title"></label>']
    for label, values in (
        ("Level", {LEVELS[graph[k]["level"]] for k in keys}),
        ("Area", {area_name(cards[k]) for k in keys}),
        ("State", {cards[k]["state"].capitalize() for k in keys}),
    ):
        options = "".join(f'<option>{escape(v)}</option>' for v in sorted(values))
        fields.append(f'<label>{label}<select><option value="">All {label.lower()}s</option>{options}</select></label>')
    return '<div class="filters" hidden>' + "".join(fields) + '</div><p role="status"></p>'


class Directory:
    def __init__(self, kind, graph, cards, groups, branches, ds):
        self.kind = kind
        self.title = kind.title() + "s"
        self.base = f"/en/{kind}s-preview/"
        self.graph = graph
        self.cards = cards
        self.groups = groups
        self.ds = ds
        self.roots = {root: {k for k in keys if graph[k]["kind"] == kind} for root, keys in branches.items()}

    def ordered(self, keys):
        return sorted(keys, key=lambda k: (area_name(self.cards[k]) if self.kind == "idea" else "",
                                           self.cards[k]["title"].casefold(), k))

    def rows(self, keys, index):
        out = [f'<ul id="group-{index}">']
        for k in keys:
            card = self.cards[k]
            area = escape(area_name(card))
            level = escape(LEVELS[self.graph[k]["level"]])
            state = escape(card["state"].capitalize())
            out.append(f'<li data-area="{area}" data-state="{state}" data-level="{level}">'
                       f'<span class="quiet">{area}</span>{link(card)}</li>')
        return "".join(out) + "</ul>"

    def root_cards(self):
        out = ['<h2>Why science is not open yet</h2><div class="roots">']
        for root, (label, icon) in zip(ROOTS, problems.CARDS):
            d = self.ds[root]
            n = len(self.roots[root])
            noun = self.kind if n == 1 else self.kind + "s"
            url = self.base + d["id"] + "/"
            out.append(f'<a class="root" href="{url}"><div class="symbol" aria-hidden="true">'
                       '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
                       f'stroke-linecap="round" stroke-linejoin="round"><path d="{icon}"/></svg><span>→</span></div>'
                       f'<h3>{escape(label)}</h3><p>{escape(d.get("card") or d["summary"])}</p>'
                       f'<div class="counts">{"All " if n > LIMIT else ""}{n} {noun}</div></a>')
        return "".join(out) + ('</div><p class="quiet">Each card counts items with a public link to that problem '
                               'or to a narrower problem. Each item counts once per card.</p>')

    def counted(self, url, heading, keys):
        for path, chunk, nav in pages(url, self.ordered(keys)):
            body = (f'<p class="trail"><a href="{self.base}">← Back to {self.title.lower()}</a></p>'
                    f'<h2>{heading} ({len(keys)})</h2>' + controls(chunk, self.graph, self.cards))
            body += self.rows(chunk, 0) if chunk else f'<p>No {self.kind}s yet.</p>'
            yield path, document(self.title, body + nav)

    def area_links(self, url, label, keys):
        by_area = defaultdict(list)
        for key in keys:
            area = self.cards[key].get("area")
            by_area[area if area in items_index.AREAS else "other"].append(key)
        if len(by_area) < 2:
            return ""
        links = []
        for area, members in by_area.items():
            name = escape(area_name(self.cards[members[0]]))
            path = url + "area/" + area + "/"
            yield from self.counted(path, label + " · " + name, members)
            links.append(f'<a href="{path}">{name} ({len(members)})</a>')
        return '<p class="breakdown">' + " · ".join(links) + '</p>'

    def render(self):
        for root, keys in self.roots.items():
            yield from self.counted(self.base + self.ds[root]["id"] + "/", link(self.cards[root]), keys)

        def order(subject):
            if subject in ROOTS:
                return (0, ROOTS.index(subject))
            if subject is None:
                return (2, "")
            priority = ("problem", "paper", "idea").index(self.graph[subject]["kind"])
            return (1, priority, self.cards[subject]["title"].casefold(), subject)

        for path, subjects, nav in pages(self.base, sorted(self.groups, key=order)):
            sections = []
            shown = set()
            for index, subject in enumerate(subjects):
                keys = self.ordered(self.groups[subject])
                n = len(keys)
                label = link(self.cards[subject]) if subject else "No link yet"
                if subject and self.kind != "idea":
                    label = f'<small>{self.graph[subject]["kind"].title()}</small>' + label
                action = ""
                areas = ""
                if n > LIMIT:
                    url = self.base + "group/" + (self.cards[subject]["url"][4:] if subject else "unlinked/")
                    yield from self.counted(url, label, keys)
                    action = f'<a class="all" href="{url}">All {n} →</a>'
                    if self.kind == "idea":
                        areas = yield from self.area_links(url, label, keys)
                    keys = keys[:3]
                elif n > 3:
                    action = f'<button hidden class="all" aria-expanded="false" aria-controls="group-{index}">All {n}</button>'
                shown.update(keys)
                sections.append(f'<section class="area" data-count="{n}"><div class="subject">'
                                f'<h3>{label} <span>({n})</span></h3>{areas}</div>'
                                + self.rows(keys, index) + action + '</section>')
            note = ""
            if any(len(self.groups[subject]) > LIMIT for subject in subjects):
                note = ('<p class="quiet scope">Filters search the examples on this page. '
                        'Open a group of more than 20 to see the rest.</p>')
            body = (self.root_cards() + f'<h2>{HEADINGS[self.kind]}</h2>' +
                    note + controls(shown, self.graph, self.cards) + "".join(sections) + nav)
            yield path, document(self.title, body)


def build(dist):
    def read(name):
        return json.loads((dist / "api" / (name + ".json")).read_text())

    errors = []
    source = idea_map.load_graph()
    graph = idea_map.placement_graph(source, errors)
    if errors:
        raise ValueError(errors)
    ds = {"problem/" + d["id"]: d for _, d in problems.problems()}
    nodes = {n["id"]: n for n in read("graph-views")["nodes"] if n["kind"] in ("project", "idea")}
    blind = {p["slug"] for p in source["projects"] if p.get("blind")}
    doors = {k: v for k, v in read("doors")["projects"].items() if k not in blind}
    projects = scale_build.project_rows(read("projects-rows"), doors, {})
    papers = scale_build.paper_rows(dist, doors)
    # The classic API omits the personal teacher idea and several narrower
    # problems. Use the same canonical rows as the placement-enabled browser.
    rows = []
    items_index.collect(dist, rows)
    cards = public_cards(graph, rows, projects, papers, nodes)
    groups, branches = placements(graph, cards)
    for kind in FIELDS:
        # A shell-only rebuild may have fewer groups or shorter page runs.
        directory = dist / "en" / (kind + "s-preview")
        if directory.is_dir():
            shutil.rmtree(directory)
        for path, html in Directory(kind, graph, cards, groups[kind], branches, ds).render():
            items_index.write(dist, path, html)
    for name in ("browse-preview.css", "browse-preview.js"):
        items_index.write(dist, "/en/_app/" + name, (items_index.ROOT / "shell" / name).read_text())


if __name__ == "__main__":
    build(Path(sys.argv[1]))
