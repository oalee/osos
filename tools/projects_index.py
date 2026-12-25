"""Public Research and Problems indexes. Input cards have passed the release screen."""
from html import escape as e
import re

import brand
import items_index as items
import papers
import problems
import project_pages


def controls(lang, research, finder):
    fa = lang == "fa"
    if research:
        label = "جست‌وجوی پروژه‌ها" if fa else "Search projects"
        kind = ""
    else:
        label = "جست‌وجوی مسئله‌ها و ایده‌ها" if fa else "Search problems and ideas"
        kind = (f'<label>{"نوع" if fa else "Kind"}<select name="kind">'
                f'<option value="">{"هر دو" if fa else "Both"}</option>'
                f'<option value="problem">{"مسئله‌ها" if fa else "Problems"}</option>'
                f'<option value="idea">{"ایده‌ها" if fa else "Ideas"}</option></select></label>')
    return (f'<form hidden role="search" class="list-filters" autocomplete="off">'
            f'<label>{label}<input type="search" name="q" dir="auto" maxlength="160"></label>{kind}'
            f'<label>{"وضعیت" if fa else "State"}<select name="state">'
            f'<option value="">{"همه" if fa else "All"}</option></select></label>'
            '<label hidden class="group"><input type="checkbox" name="group" value="problem">'
            f'{"گروه‌بندی بر پایهٔ مسئله" if fa else "Group by problem"}</label></form>'
            f'<p class="list-links ds-note"><a data-finder href="{finder}">'
            f'{"فیلتر‌های بیشتر" if fa else "More filters"}</a></p>'
            '<p class="ds-note" role="status" tabindex="-1"></p>')


def page(lang, research, finder, body, lead=""):
    fa = lang == "fa"
    title = ("پژوهش" if fa else "Research") if research else items.label(lang, "problems")
    section = "projects" if research else "problems"
    desc = ("چه کسی روی چه چیزی کار می‌کند؟" if fa else "Who is working on what?") if research else (
        "مسئله‌ها و ایده‌هایی برای حل آن‌ها" if fa else "Explore problems and ideas for solving them.")
    styles = '<link rel="stylesheet" href="/en/_app/ds.css"><link rel="stylesheet" href="/en/_app/listings.css">'
    head = problems.head(title, desc, lang, "", section).replace("</head>", styles + "</head>")
    tabs = papers.research_tabs(lang, section) if research else ""
    if research:
        footer = items.anchor(f"/{lang}/questions/", items.label(lang, "questions"))
    else:
        platform = problems.words(lang)["list"]
        footer = '<span id="area-platform">' + items.anchor(
            platform["platform_url"], "مسئله‌های این سامانه" if fa else "Problems with this platform") + '</span>'
    return (head + f'<main id="main" class="ds listings" data-list="{section}"><div class="ds-wrap">'
            f'<h1>{title}</h1>{tabs}{lead}' + controls(lang, research, finder) + body +
            f'<div data-results hidden></div><nav class="list-pages" aria-label="{"صفحه‌ها" if fa else "Pages"}"></nav>'
            f'<p class="ds-note">{footer}</p>'
            '</div></main><script src="/en/_app/listings.js"></script>' + problems.foot(lang))


def problem_links(key, graph, ds, lang):
    """Only direct problem addresses, never inferred through another idea or project."""
    field = "works_on" if graph[key]["kind"] == "project" else "addresses"
    links = []
    for target in dict.fromkeys(graph[key].get(field, ())):
        if target in ds:
            d = ds[target]
            links.append(items.anchor(f'/{lang}/problems/{d["id"]}/', items.local(d, "title", lang)))
    if not links:
        return ""
    label = "مسئله" if lang == "fa" else ("Problem" if len(links) == 1 else "Problems")
    return f'<p class="ds-note related">{label} · ' + ' · '.join(links) + '</p>'


def entry(kind, url, title, summary, state, links, extra="", part=False):
    heading = "h2" if kind == "project" else "h3"
    return (f'<article class="ds-card" data-kind="{kind}" data-state="{e(state)}"{" data-part" if part else ""}>'
            f'<span class="ds-state">{e(state)}</span><{heading}><a href="{e(url)}" dir="auto">{e(title)}</a></{heading}>'
            f'<p dir="auto">{e(summary)}</p>{extra}{links}</article>')


def research(lang, graph, cards, ds, rows, finder):
    fa = lang == "fa"
    t = project_pages.STR[lang]
    translations = items.read("site/project-cards.fa.yml") if fa else {}
    papers_by_project = {graph[k]["project"]: c for k, c in cards.items() if graph[k]["kind"] == "paper"}
    out = []
    def order(row):
        return row["st"] in ("Done", "Paused"), bool(row["p"]), not row.get("by")

    # A part of a study (Taiwan's 1922 SMS inside Taiwan's digital democracy) is listed inside its study, not beside it.
    # Its own card stays in the page for search: listings.js shows a part only when the reader searches.
    shown = {row["s"] for row in rows if row["k"] == "project" and row["s"] in cards}
    parts = {}
    for row in rows:
        if row["s"] in shown and row["p"] in shown:
            parts.setdefault(row["p"], []).append(row["s"])

    def name(key):
        return translations.get(key, {}).get("title", cards[key]["title"])

    for row in sorted(rows, key=order):
        key = row["s"]
        if key not in shown:
            continue
        card = cards[key]
        local = translations.get(key, {})
        title = local.get("title", card["title"])
        question = local.get("question") or brand.expand(row.get("q") or card["summary"])
        state = t["st_" + project_pages.state_key(row["st"])]
        extra = []
        if row.get("by"):
            extra.append(f'<p class="ds-note">{"افراد" if fa else "People"} · <bdi>{e(row["by"])}</bdi></p>')
        needs = [t["n_" + n["k"]] for n in row["n"] if "n_" + n["k"] in t]
        if needs:
            text = ("، " if fa else ", ").join(dict.fromkeys(needs))
            extra.append(f'<p class="ds-note">{"نیاز" if fa else "Needs"} · {e(text)}</p>')
        paper = papers_by_project.get(key)
        if paper:
            url = paper["url"].replace("/en/", f"/{lang}/", 1)
            extra.append('<p>' + items.anchor(url, "خواندن مقاله" if fa else "Read paper") + '</p>')
        if parts.get(key):
            count = items.number(len(parts[key]), lang)
            label = (f"{count} بخش" if fa else f"{count} part{'' if len(parts[key]) == 1 else 's'}")
            li = "".join('<li>' + items.anchor(cards[k]["url"].replace("/en/", f"/{lang}/", 1), name(k)) + '</li>'
                         for k in sorted(parts[key], key=name))
            extra.append(f'<details class="parts"><summary>{label}</summary><ul>{li}</ul></details>')
        url = card["url"].replace("/en/", f"/{lang}/", 1)
        out.append(entry("project", url, title, question, state, problem_links(key, graph, ds, lang), "".join(extra),
                         part=row["p"] in shown))
    return page(lang, True, finder, '<div data-overview class="listing-grid">' + "".join(out) + '</div>',
                paper_strip(lang, graph, cards))


def paper_strip(lang, graph, cards):
    """The papers first, from the same records as /papers/ (each project's paper.yml, then site/map/papers.yml): a researcher
    looking for a paper should not have to page through projects to find it."""
    from pathlib import Path
    import yaml
    fa = lang == "fa"
    root = Path(__file__).resolve().parents[1]
    titles = {p["slug"]: p["title"] for p in yaml.safe_load((root / "site/map/graph.yml").read_text())["projects"]}
    records = {f.parent.name: yaml.safe_load(f.read_text()) for f in sorted((root / "site/projects").glob("*/paper.yml"))}
    records.update(yaml.safe_load((root / "site/map/papers.yml").read_text()) or {})
    li = []
    for slug, p in records.items():
        title = p.get("title_fa") if fa and p.get("title_fa") else p.get("title") or titles.get(slug, slug)
        title = re.sub(r"\bOSOS\b|اوسوس", lambda _: brand.name(lang), brand.expand(title))
        url = p.get("url") or f"/en/papers/{slug}/"
        url = url.replace("/en/", f"/{lang}/", 1)
        status = p.get("status", "")
        status = status if len(status) <= 40 else "AI draft"
        meta = "" if fa else f'<span>{e(p.get("type", ""))} · {e(status)}</span>'
        li.append(f'<li><a href="{e(url)}" dir="auto"><b>{e(title)}</b>{meta}</a></li>')
    if not li:
        return ""
    return (f'<section class="paper-strip" aria-labelledby="papers-h"><h2 id="papers-h">{"مقاله‌ها" if fa else "Papers"}</h2>'
            f'<ul>{"".join(li)}</ul><p class="ds-note">{items.anchor(f"/{lang}/papers/", "همهٔ مقاله‌ها، نسخه‌ها و ارجاع" if fa else "All papers, versions and how to cite")}</p></section>'
            f'<h2 class="studies-h">{"پروژه‌ها" if fa else "Projects"}</h2>')


def problems_home(lang, graph, cards, ds, tree, groups, finder):
    fa = lang == "fa"

    def wording(text):
        return re.sub(r"\bOSOS\b", lambda _: brand.name(lang), text)

    def title(key):
        return wording(items.local(cards[key], "title", lang))

    linked = {ds[k]["id"]: [items.anchor(items.href(cards[x], lang), title(x)) for x in sorted(keys, key=title)]
              for k, keys in groups.items() if k in ds}
    overview = problems.problem_list(tree, linked, lang)
    narrower = "".join(problems.problem_card(d, lang, linked.get(d["id"])) for d in ds.values()
                       if d["level"] == "open-science" and d.get("parent"))
    ideas = []
    keys = [k for k in cards if graph[k]["kind"] == "idea"]
    state = {"open": "پیشنهادشده" if fa else "Proposed", "done": "انجام‌شده" if fa else "Done",
             "aside": "کنارگذاشته‌شده" if fa else "Set aside", "active": "در حال انجام" if fa else "In progress"}
    for key in sorted(keys, key=lambda k: (not graph[k].get("addresses"), title(k))):
        card = cards[key]
        summary = items.local(card, "summary", lang)
        if summary == items.local(card, "title", lang):
            note = tree.bank["ideas"].get(key.split("/")[-1], {})
            summary = note.get("sentence_fa" if fa else "sentence", summary)
        summary = wording(summary)
        ideas.append(entry("idea", items.href(card, lang), title(key), summary, state[card["state"]],
                           problem_links(key, graph, ds, lang)))
    more = (f'<details data-ideas><summary>{items.label(lang, "ideas")}</summary>'
            '<div class="listing-grid">' + "".join(ideas) + '</div></details>') if ideas else ""
    return page(lang, False, finder, f'<div data-overview>{overview}</div>{more}<template>{narrower}</template>')
