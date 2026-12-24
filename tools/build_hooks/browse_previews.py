"""Publish grouped directories after the item, project and optional scale passes. AI draft."""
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
import project_pages
import projects_index
import scale_build
from scale_places import FIELDS, subjects

HEADINGS = {"idea": "By the problem they address", "question": "By what they ask about",
            "project": "By what they work on"}
LEVELS = {"open-science": "Open science", "world": "In the world", "project": "In a project"}
FA_HEADINGS = {"idea": "بر اساس مسئله‌ای که به آن می‌پردازند", "question": "بر اساس موضوع پرسش"}
FA_KINDS = {"idea": "ایده", "question": "پرسش", "problem": "مسئله", "paper": "مقاله"}
FA_LEVELS = {"open-science": "علم باز", "world": "در جهان", "project": "در یک پروژه"}
FA_STATES = {"open": "باز", "active": "فعال", "done": "انجام‌شده", "aside": "کنارگذاشته‌شده"}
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
                if row.get("title_fa"):
                    translated = scale_build.project(dict(row, title=row["title_fa"],
                                                          summary=row.get("summary_fa", "")), papers=True)
                    if translated:
                        card["title_fa"] = translated["title"]
                        card["summary_fa"] = translated["summary"]
                        card["languages"] = row["languages"]
                cards[key] = card
    for card in cards.values():
        if not re.fullmatch(r"/en/(?:[a-z0-9-]+/)+", card["url"]):
            raise ValueError("Unsafe list destination")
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


def area_name(card, lang):
    area = items_index.AREAS.get(card.get("area"))
    if area:
        return items_index.local(area, "title", lang)
    return "هنوز حوزه‌ای ندارد" if lang == "fa" else "No area yet"


def link(card, lang):
    if lang == "fa":
        return items_index.item_link({"title_fa": "", "languages": ["en"], **card}, lang)
    return f'<a href="{escape(card["url"])}">{escape(card["title"])}</a>'


def pages(url, entries, lang="en", more=None):
    prev, following, label, of = ("قبلی", "بعدی", "صفحه‌ها", "از") if lang == "fa" else ("← Previous", "Next →", "Pages", "of")
    for start in range(0, len(entries) or 1, LIMIT):
        def address(offset):
            if not offset:
                return url
            return (more or url) + f"page/{offset // LIMIT + 1}/"

        nav = []
        if start:
            nav.append(f'<a rel="prev" href="{address(start - LIMIT)}">{prev}</a>')
        if start + LIMIT < len(entries):
            nav.append(f'<a rel="next" href="{address(start + LIMIT)}">{following}</a>')
        if nav:
            caption = f'{start + 1}–{min(start + LIMIT, len(entries))} {of} {len(entries)}'
            nav.insert(1 if start else 0, items_index.persian(caption) if lang == "fa" else caption)
        yield address(start), entries[start:start + LIMIT], (
            f'<nav class="trail" aria-label="{label}">' + " · ".join(nav) + '</nav>' if nav else "")


def finder_url(base):
    if base == "/en/projects/":
        return project_pages.vurl("en", "kind", "")
    if base == "/fa/projects/":
        return base + "view/kind-all/"
    return base + "browse/all/"


def document(base, path, title, body, lang):
    section = base.split("/")[2]
    fa = lang == "fa"
    desc = "پیوندهای علم باز را ببینید." if fa else "Browse connections to open science."
    head = problems.head(title, desc, lang, "", section)
    if path != base:
        head = re.sub(r'<link rel="alternate"[^>]+>', '', head)
    styles = '<link rel="stylesheet" href="/en/_app/problems-preview.css">'
    classes = "levels"
    script = "problems-preview"
    if section != "problems":
        styles += '<link rel="stylesheet" href="/en/_app/browse-preview.css">'
        classes += " browse-preview"
        script = "browse-preview"
    if fa:
        script += ".fa"
        # Older WebKit can lay out an entire Persian sentence as one word.
        # Add break opportunities only in visible text, keeping title search and URLs intact.
        def wrap(match):
            text = match[0]
            if len(text) > 24 and re.search(r"[آ-ی]", text):
                return text.replace(" ", " <wbr>")
            return text

        body = re.sub(r"(?<=>)[^<>]+(?=<)", wrap, body)
    actions = ""
    if path == base:
        finder = finder_url(base)
        # Bookmark and item return URLs still select the original paged finder.
        # Native fragments on the new page (including area-platform) take priority.
        head += ('<script>function restoreFinder(){if(location.search || '
                 '(location.hash && !document.getElementById(location.hash.slice(1))))'
                 f'location.replace("{finder}"+location.search+location.hash)}}'
                 'addEventListener("hashchange",restoreFinder);'
                 'addEventListener("DOMContentLoaded",restoreFinder)</script>')
        label = "جست‌وجو و همهٔ فیلتر‌ها" if fa else "Search and all filters"
        actions = f'<p class="quiet"><a href="{finder}">{label}</a></p>'
    return (head.replace("</head>", styles + "</head>") +
            f'<main id="main" class="{classes}"><header><h1 class="ol-h1">{escape(title)}</h1>{actions}</header>' +
            body + f'</main><script src="/en/_app/{script}.js"></script>' + problems.foot(lang))


class Directory:
    def __init__(self, kind, graph, cards, groups, branches, ds, lang="en"):
        self.kind = kind
        self.lang = lang
        self.fa = lang == "fa"
        self.title = items_index.label(lang, kind + "s")
        self.base = f"/{lang}/{kind}s/"
        # Keep /page/N/ for the original finder and slug paths for individual records.
        self.more = self.base + "by-subject/"
        self.graph = graph
        self.cards = cards
        self.groups = groups
        self.ds = ds
        self.roots = {root: {k for k in keys if graph[k]["kind"] == kind} for root, keys in branches.items()}

    def ordered(self, keys):
        return sorted(keys, key=lambda k: (area_name(self.cards[k], self.lang) if self.kind == "idea" else "",
                                           items_index.local(self.cards[k], "title", self.lang).casefold(), k))

    def attributes(self, key):
        card = self.cards[key]
        level = self.graph[key]["level"]
        return ((FA_LEVELS if self.fa else LEVELS)[level], area_name(card, self.lang),
                FA_STATES[card["state"]] if self.fa else card["state"].capitalize())

    def controls(self, keys):
        search, hint = ("جست‌وجو در این صفحه", "جست‌وجو در عنوان") if self.fa else ("Search this page", "Search by title")
        fields = [f'<label>{search}<input type="search" placeholder="{hint}"></label>']
        labels = ("سطح", "حوزه", "وضعیت") if self.fa else ("Level", "Area", "State")
        attrs = [self.attributes(k) for k in keys]
        for i, label in enumerate(labels):
            values = sorted({a[i] for a in attrs})
            options = "".join(f'<option>{escape(v)}</option>' for v in values)
            any_label = "همه" if self.fa else f"All {label.lower()}s"
            fields.append(f'<label>{label}<select><option value="">{any_label}</option>{options}</select></label>')
        return '<div class="filters" hidden>' + "".join(fields) + '</div><p role="status"></p>'

    def rows(self, keys, index):
        out = [f'<ul id="group-{index}">']
        for k in keys:
            level, area, state = map(escape, self.attributes(k))
            out.append(f'<li data-area="{area}" data-state="{state}" data-level="{level}">'
                       f'<span class="quiet">{area}</span>{link(self.cards[k], self.lang)}</li>')
        return "".join(out) + "</ul>"

    def counted(self, url, heading, keys):
        for path, chunk, nav in pages(url, self.ordered(keys), self.lang):
            back = "بازگشت به " if self.fa else "← Back to "
            body = (f'<p class="trail"><a href="{self.base}">{back}{self.title.lower()}</a></p>'
                    f'<h2>{heading} ({items_index.number(len(keys), self.lang)})</h2>' + self.controls(chunk))
            empty = "هنوز موردی نیست." if self.fa else f"No {self.kind}s yet."
            body += self.rows(chunk, 0) if chunk else f'<p>{empty}</p>'
            yield path, document(self.base, path, self.title, body + nav, self.lang)

    def area_links(self, url, label, keys):
        by_area = defaultdict(list)
        for key in keys:
            area = self.cards[key].get("area")
            by_area[area if area in items_index.AREAS else "other"].append(key)
        if len(by_area) < 2:
            return ""
        links = []
        for area, members in by_area.items():
            name = escape(area_name(self.cards[members[0]], self.lang))
            path = url + "area/" + area + "/"
            yield from self.counted(path, label + " · " + name, members)
            links.append(f'<a href="{path}">{name} ({items_index.number(len(members), self.lang)})</a>')
        return '<p class="breakdown">' + " · ".join(links) + '</p>'

    def render(self):
        for root, keys in self.roots.items():
            yield from self.counted(self.more + self.ds[root]["id"] + "/", link(self.cards[root], self.lang), keys)

        def order(subject):
            if subject in ROOTS:
                return (0, ROOTS.index(subject))
            if subject is None:
                return (2, "")
            priority = ("problem", "paper", "idea").index(self.graph[subject]["kind"])
            return (1, priority, self.cards[subject]["title"].casefold(), subject)

        unlinked = "هنوز پیوندی ندارد" if self.fa else "No link yet"
        for path, subjects, nav in pages(self.base, sorted(self.groups, key=order), self.lang, self.more):
            sections = []
            shown = set()
            for index, subject in enumerate(subjects):
                keys = self.ordered(self.groups[subject])
                n = len(keys)
                label = link(self.cards[subject], self.lang) if subject else unlinked
                if subject and self.kind != "idea":
                    kind = self.graph[subject]["kind"]
                    label = f'<small>{FA_KINDS[kind] if self.fa else kind.title()}</small>' + label
                total = items_index.number(n, self.lang)
                all_label = "همهٔ" if self.fa else "All"
                action = ""
                areas = ""
                if n > LIMIT:
                    url = self.more + "group/" + (self.cards[subject]["url"][4:] if subject else "unlinked/")
                    yield from self.counted(url, label, keys)
                    action = f'<a class="all" href="{url}">{all_label} {total} →</a>'
                    if self.kind == "idea":
                        areas = yield from self.area_links(url, label, keys)
                    keys = keys[:3]
                elif n > 3:
                    action = f'<button hidden class="all" aria-expanded="false" aria-controls="group-{index}">{all_label} {total}</button>'
                shown.update(keys)
                anchor = ' id="unlinked"' if subject is None else ''
                sections.append(f'<section class="area"{anchor} data-count="{n}"><div class="subject">'
                                f'<h3>{label} <span>({total})</span></h3>{areas}</div>'
                                + self.rows(keys, index) + action + '</section>')
            note = ""
            if any(len(self.groups[subject]) > LIMIT for subject in subjects):
                note = ('<p class="quiet scope">فیلتر‌ها فقط نمونه‌های این صفحه را جست‌وجو می‌کنند. برای دیدن بقیه، گروه را باز کنید.</p>' if self.fa else
                        '<p class="quiet scope">Filters search the examples on this page. '
                        'Open a group of more than 20 to see the rest.</p>')
            if None in self.groups and None not in subjects:
                last = (len(self.groups) - 1) // LIMIT + 1
                n = items_index.number(len(self.groups[None]), self.lang)
                note += f'<p class="trail"><a href="{self.more}page/{last}/#unlinked">{unlinked} ({n})</a></p>'
            heading = (FA_HEADINGS if self.fa else HEADINGS)[self.kind]
            body = (f'<h2>{heading}</h2>' +
                    note + self.controls(shown) + "".join(sections) + nav)
            yield path, document(self.base, path, self.title, body, self.lang)


def redirect_ideas(lang):
    target = f"/{lang}/problems/?kind=idea"
    html = project_pages.redirect_page(lang, target, items_index.label(lang, "ideas"))
    # Keep old bookmarks with advanced filters on their original finder.
    script = (f'<script>const params=new URLSearchParams(location.search);'
              'if(location.hash || Array.from(params.keys()).some(k=>k!=="q"))'
              f'location.replace("/{lang}/ideas/browse/all/"+location.search+location.hash);'
              f'else location.replace("{target}"+(params.size?"&"+params:""))</script>')
    return html.replace('<meta http-equiv', script + '<meta http-equiv').replace("Going to ", "")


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
    data = read("projects-rows")
    projects = scale_build.project_rows(data, doors, {})
    papers = scale_build.paper_rows(dist, doors)
    # The classic API omits the personal teacher idea and several narrower
    # problems. Use the same canonical rows as the placement-enabled browser.
    rows = []
    items_index.collect(dist, rows)
    cards = public_cards(graph, rows, projects, papers, nodes)
    groups, branches = placements(graph, cards)
    tree = problems.Tree(list(ds.values()), [])
    for lang in ("en", "fa"):
        base = f"/{lang}/problems/"
        preserve_finder(dist, base)
        items_index.write(dist, base, projects_index.problems_home(
            lang, graph, cards, ds, tree, groups["idea"], finder_url(base)))
        research = f"/{lang}/projects/"
        preserve_finder(dist, research)
        items_index.write(dist, research, projects_index.research(
            lang, graph, cards, ds, data["rows"], finder_url(research)))
        ideas = f"/{lang}/ideas/"
        preserve_finder(dist, ideas)
        items_index.write(dist, ideas, redirect_ideas(lang))
        for kind in FIELDS:
            if lang == "fa" and kind == "project":
                continue
            listing = Directory(kind, graph, cards, groups[kind], branches, ds, lang)
            if kind == "question":
                preserve_finder(dist, listing.base)
            old = f"/en/{kind}s-preview/"
            # Shell rebuilds may shorten a paginated group. Retire obsolete comparison
            # pages too, so no old preview can keep serving stale data or broken links.
            prior = set((dist / old.strip("/")).rglob("index.html")) if lang == "en" else set()
            # Only clear the dedicated grouped subtree. Siblings include real records and filters.
            folder = dist / listing.more.strip("/")
            if (folder / "index.html").is_file():
                raise ValueError(f"Record conflicts with grouped directory {listing.more}")
            if folder.is_dir():
                shutil.rmtree(folder)
            for path, html in listing.render():
                if path != listing.base or kind == "question":
                    items_index.write(dist, path, html)
                if lang == "en":
                    suffix = path.removeprefix(listing.more) if path != listing.base else ""
                    prior.discard(dist / (old + suffix).strip("/") / "index.html")
                    items_index.write(dist, old + suffix, project_pages.redirect_page(lang, path, listing.title))
            for stale in prior:
                stale.write_text(project_pages.redirect_page(lang, listing.base, listing.title))

    write_assets(dist)


def write_assets(dist):
    """Use the same filter logic for both languages, including dynamic result counts."""
    items_index.write(dist, "/en/_app/browse-preview.css", (items_index.ROOT / "shell/browse-preview.css").read_text())
    for asset in ("listings.css", "listings.js"):
        items_index.write(dist, "/en/_app/" + asset, (items_index.ROOT / "shell" / asset).read_text())
    for name, source in (("browse-preview", "shell/browse-preview.js"), ("problems-preview", "site/problems/preview.js")):
        script = (items_index.ROOT / source).read_text()
        if name == "browse-preview":
            items_index.write(dist, f"/en/_app/{name}.js", script)
        for english, farsi in (("Show fewer", "نمایش کمتر"), ("All ", "همهٔ "),
                               ("No matches on this page.", "در این صفحه موردی پیدا نشد."),
                               ("No problems match these filters.", "با این فیلتر‌ها مسئله‌ای پیدا نشد.")):
            script = script.replace(repr(english), repr(farsi))
        # Keep machine-readable data-count numeric, localize visible counts after filtering too.
        script = script.replace(" + count + ", " + Number(count).toLocaleString('fa') + ")
        script = script.replace(" + (active ? matches.length : group.dataset.count) + ",
                                " + Number(active ? matches.length : group.dataset.count).toLocaleString('fa') + ")
        script = re.sub(r"('همهٔ ' \+ )(\w+\.length)", r"\1\2.toLocaleString('fa')", script)
        items_index.write(dist, f"/en/_app/{name}.fa.js", script)


def preserve_finder(dist, base):
    """Keep the original page, including any optional SCALE-LIVE enhancement."""
    source = dist / base.strip("/") / "index.html"
    html = source.read_text()
    if 'class="levels' not in html and 'data-list="' not in html and 'http-equiv="refresh"' not in html:
        items_index.write(dist, finder_url(base), html)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
