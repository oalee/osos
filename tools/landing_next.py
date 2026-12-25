"""Build both home pages from the public paper, lesson and problem index."""
from html import escape
from pathlib import Path
import json
import re
import sys

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from postbuild import redirect_page
from build_hooks import browse_previews
import brand
import idea_map
import items_index
import problems
import scale_build
import topbar_nav

PAPER = "/en/papers/open-science-civic-tech/"
LESSON = "/en/what-is-open-science/"
DOI = "https://doi.org/10.7554/eLife.83889"
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def copy(lang="en"):
    return brand.expand(yaml.safe_load((ROOT / "site/landing.yml").read_text())["home"][lang])


def sources(reader, lesson, t):
    """Fail closed if a cited sentence moves, changes or loses its evidence."""
    doc = BeautifulSoup(reader, "html.parser")
    cited = [p for p in doc.select("#reading > p[id]") if p.find("a", href="#ref-12")]
    matches = [p for p in cited if p.get_text().strip() == t["context"] + " " + t["claim"]]
    ref = doc.select_one("#reading > #ref-12")
    section = matches[0].find_previous(["h2", "h3"]) if matches else None
    pdf = doc.select_one("a[data-pdf]")
    if (not pdf or pdf.get("href") != "/papers/open-science-civic-tech/v2.pdf"
            or len(matches) != 1 or not re.fullmatch(r"p-3-\d+", matches[0]["id"])
            or not section or section.get("id") != "s-3-3"
            or not any(p["id"].startswith("p-1-") and f'"{t["excerpt"]}"' in p.text for p in cited)
            or not ref or t["source"] not in ref.text or not ref.find("a", href=DOI)):
        raise ValueError("Recheck section 3.3 and the quotation of eLife in the introduction")
    learn = BeautifulSoup(lesson, "html.parser")
    if not learn.find(id="the-short-answer") or any(
            quote not in learn.get_text() for _, quote in t["levels"]):
        raise ValueError("Recheck the three quotations from Learn")
    return PAPER + "#" + matches[0]["id"]


def problem_counts(dist):
    """Match the later /en/problems/ build, including explicit links to narrower problems."""
    source = idea_map.load_graph()
    errors = []
    graph = idea_map.placement_graph(source, errors)
    if errors:
        raise ValueError(errors)
    api = dist / "api"
    doors = json.loads((api / "doors.json").read_text())["projects"]
    blind = {p["slug"] for p in source["projects"] if p.get("blind")}
    public = {slug: door for slug, door in doors.items() if slug not in blind}
    projects = scale_build.project_rows(json.loads((api / "projects-rows.json").read_text()), public, {})
    rows = []
    items_index.collect(dist, rows)
    # Paper cards and area labels cannot contribute to either total.
    cards = browse_previews.public_cards(graph, rows, projects, (), {})
    groups, _ = browse_previews.placements(graph, cards)
    return {slug: (len(groups["idea"]["problem/" + slug]), len(groups["project"]["problem/" + slug]))
            for slug in problems.ROOTS}


def tiles(counts, lang, words):
    def total(n, noun):
        if lang == "fa":
            return f"{n} {escape(words[noun])}".translate(FA_DIGITS)
        return f"{n} {noun}{'' if n == 1 else 's'}"

    titles = words["problem_titles"] if lang == "fa" else [title for title, _ in problems.CARDS]
    for slug, title, (_, icon) in zip(problems.ROOTS, titles, problems.CARDS, strict=True):
        ideas, projects = counts[slug]
        yield f'''<li><a href="/{lang}/problems/{slug}/">
        <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor"
          stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="{icon}"/></svg>
        <h3>{escape(title)}</h3><span>{total(ideas, "idea")}<i> · </i><span>{total(projects, "project")}</span></span>
        </a></li>'''


def page(words, paragraph, counts, lang="en"):
    fa = lang == "fa"
    direction, arrow, left, right = ("rtl", "←", "«", "»") if fa else ("ltr", "→", "“", "”")
    font = '<link rel="stylesheet" href="/assets/vazirmatn.css">' if fa else ""
    lesson = "/fa/what-is-open-science/" if fa else LESSON + "#the-short-answer"
    editions = f"/{lang}/papers/open-science-civic-tech/versions/"
    badges = ("م", "س", "ر", "AI") if fa else ("MK", "JL", "AR", "AI")

    def step_number(n):
        number = f"{n:02}"
        return number.translate(FA_DIGITS) if fa else number

    t = {k: escape(v) for k, v in words.items() if isinstance(v, str)}
    claim = t["claim"]
    edit = t["edit"]
    action = f'<a class="try" href="#check">{t["action"]} <span aria-hidden="true">{arrow}</span></a>'
    frames = [
        f'<blockquote><mark>{claim}</mark></blockquote><a href="{paragraph}">{t["paragraph"]}</a>',
        f'''<blockquote>{left}{t["excerpt"]}{right}</blockquote>
        <a href="{DOI}">{t["citation"]} · {t["source"]}</a>''',
        f'<blockquote><del><span>{t["original"]}</span><span>{claim}</span></del> <ins><span>{t["proposed"]}</span>{edit}</ins></blockquote>',
        f'<blockquote>{edit}</blockquote><strong>{t["accepted"]}</strong>',
        f'''<blockquote><mark>{edit}</mark></blockquote>
        <strong>{t["demo_only"]} · {t["edition"]} {arrow} <b>{t["next_edition"]}</b></strong><br><a href="{editions}">{t["versions"]}</a>'''
    ]
    steps = "".join(f'''<li><div class="frame"><h3>{step_number(i)} / {escape(step["title"])}</h3>
        {frame}<p>{escape(step["note"])}</p></div></li>'''
        for i, (step, frame) in enumerate(zip(words["steps"], frames, strict=True), 1))
    levels = "".join(f'''<li><h3>{escape(level)}</h3><blockquote>{left}{escape(quote)}{right}</blockquote>
        {f'<small>{t["attribution"]}</small>' if i == 2 else ""}</li>'''
        for i, (level, quote) in enumerate(words["levels"]))
    records_link = f'<a href="/{lang}/dead-ends/">{t["records_link"]}</a>'
    walls = "".join(f'''<li><h3>{escape(name)}</h3><p>{escape(today)}</p>
        <p class="here"><b>{t["here"]}:</b> {escape(here)}{(" " + records_link) if link == ["dead-ends"] else ""}</p></li>'''
        for name, today, here, *link in words["walls"])
    events = "".join(f'''<li><strong>{escape(when)}</strong><h3>{escape(who)}</h3>
        <p>{escape(what)}</p></li>''' for when, who, what in words["events"])
    return f'''<!doctype html>
<html lang="{lang}" dir="{direction}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{t["lead"]}">
<link rel="alternate" hreflang="en" href="/en/">
<link rel="alternate" hreflang="fa" href="/fa/">
<title>{t["headline"]} {t["accent"]} · {t["brand"]}</title>
{topbar_nav.THEME}{font}
<link rel="stylesheet" href="/en/_app/landing-next.css">
<script defer src="/en/_app/landing-next.js"></script>
</head><body>
<main class="next" id="hero" data-landing="next">
<section class="hero scene">
<div class="wrap">
<p class="label">{t["brand"]}</p>
<h1>{t["headline"]} <span>{t["accent"]}</span></h1>
<p class="lead">{t["lead"]}</p>
{action}
<figure class="paper">
<figcaption><a href="{paragraph}">{t["paper"]}</a><span>{t["draft"]} · {t["edition"]}</span></figcaption>
<blockquote cite="{paragraph}">{t["context"]} <br><mark>{claim}</mark></blockquote>
</figure></div>
</section>
<section class="problem scene">
<div class="wrap">
<h2>{t["problem"]}</h2><p class="lead">{t["gap"]}</p>
<ul class="walls">{walls}</ul>
</div></section>
<section id="check" tabindex="-1" aria-labelledby="change">
<div class="wrap">
<div class="intro">
<p class="label">{t["demo"]}</p>
<h2 id="change">{t["change"]}</h2>
<p class="lead">{t["explain"]}</p>
</div>
<div class="walk">
<div class="revision paper" aria-hidden="true">
<div class="meter"><span>{t["edition"]}</span><i></i><b>{t["demo_edition"]}</b></div>
<blockquote><span class="context">{t["context"]}</span>
<del>{claim}</del> <ins>{edit}</ins></blockquote>
</div>
<ol class="steps">{steps}</ol></div>
</div></section>
<section class="levels scene" id="open-science" data-glossary>
<div class="wrap"><h2>{t["learn"]}</h2><p class="lead">{t["depth"]}</p>
<ul class="trio">{levels}</ul>
<a href="{lesson}">{t["lesson"]}</a>
<a id="video" href="/{lang}/video/osos-pilot-layman/">{t["video"]}</a>
<a href="/{lang}/learn/">{t["learn_action"]} <span aria-hidden="true">{arrow}</span></a></div>
</section>
<section class="collective scene">
<div class="wrap"><h2>{t["together"]}</h2><p class="lead">{t["vision"]}</p>
<ul class="tiles">{"".join(tiles(counts, lang, words))}</ul>
<div class="team"><span aria-hidden="true">{"".join(f"<b>{badge}</b>" for badge in badges)}</span>
<p>{t["example"]}</p></div>
<a href="/{lang}/problems/">{t["problems_action"]} <span aria-hidden="true">{arrow}</span></a></div>
</section>
<section class="close scene">
<div class="wrap"><h2>{t["future"]}</h2><p class="lead">{t["history"]}</p>
<ol class="trio">{events}</ol>
{action}
<p><a href="/git/osos/osos/projects/1">{t["board"]}</a></p>
<p class="today">{t["today"]} <a href="/{lang}/contribute/">{t["contribute"]}</a></p></div>
</section>
<footer><a href="/{lang}/how-it-works/">{t["how"]}</a><span>{t["credit"]}</span></footer>
</main></body></html>
'''


def redirect(dist, lang, slug="landing-draft"):
    out = Path(dist) / lang / slug
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(redirect_page(f"/{lang}/", escape(brand.name(lang))))


def build(dist):
    def read(route):
        return (dist / route.strip("/") / "index.html").read_text()

    # A stale example must fail the hook before either home page is replaced.
    en = copy()
    paragraph = sources(read(PAPER), read(LESSON), en)
    counts = problem_counts(dist)
    pages = {lang: page(words, paragraph, counts, lang)
             for lang, words in (("en", en), ("fa", copy("fa")))}

    # Keep the original Farsi reader once per base build, as build-sites.sh
    # already does for English. A shell-only rebuild starts with our own page.
    reader = dist / "fa/index.html"
    if reader.is_file() and "data-landing=" not in reader.read_text():
        archive = dist / "fa/about-osos/index.html"
        archive.parent.mkdir(parents=True, exist_ok=True)
        reader.replace(archive)

    assets = dist / "en/_app"
    assets.mkdir(parents=True, exist_ok=True)
    for name in ("landing-next.css", "landing-next.js"):
        (assets / name).write_bytes((ROOT / "shell" / name).read_bytes())
    for lang, html in pages.items():
        (dist / lang).mkdir(parents=True, exist_ok=True)
        (dist / lang / "index.html").write_text(html)
        redirect(dist, lang)
    redirect(dist, "en", "landing-next")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
