"""Generate one unlisted English preview from the public build only."""
from html import escape
from pathlib import Path
import json
import re
import sys

from bs4 import BeautifulSoup
import yaml

from build_hooks import browse_previews
import brand
import idea_map
import items_index
import problems
import scale_build
import topbar_nav

ROOT = Path(__file__).resolve().parents[1]
PAPER = "/en/papers/open-science-civic-tech/"
LESSON = "/en/what-is-open-science/"
DOI = "https://doi.org/10.7554/eLife.83889"


def copy():
    return brand.expand(yaml.safe_load((ROOT / "site/landing-next.yml").read_text()))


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


def tiles(counts):
    def total(n, noun):
        return f"{n} {noun}{'' if n == 1 else 's'}"

    for slug, (title, icon) in zip(problems.ROOTS, problems.CARDS, strict=True):
        ideas, projects = counts[slug]
        yield f'''<li><a href="/en/problems/{slug}/">
        <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor"
          stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="{icon}"/></svg>
        <h3>{escape(title)}</h3><span>{total(ideas, "idea")}<i> · </i><span>{total(projects, "project")}</span></span>
        </a></li>'''


def page(words, paragraph, counts):
    t = {k: escape(v) for k, v in words.items() if isinstance(v, str)}
    claim = t["claim"]
    edit = t["edit"]
    action = f'<a class="try" href="#check">{t["action"]} <span aria-hidden="true">→</span></a>'
    frames = [
        f'<blockquote><mark>{claim}</mark></blockquote><a href="{paragraph}">Read the paragraph</a>',
        f'''<blockquote>“{t["excerpt"]}”</blockquote>
        <a href="{DOI}">Source 12 · eLife · {t["source"]}</a>''',
        f'<blockquote><del><span>Original</span><span>{claim}</span></del> <ins><span>Proposed</span>{edit}</ins></blockquote>',
        f'<blockquote>{edit}</blockquote><strong>Accepted in this demo · v2 still public</strong>',
        f'''<blockquote><mark>{edit}</mark></blockquote>
        <strong>Demo only · v2 → <b>v3</b></strong><br><a href="{PAPER}versions/">See actual editions</a>'''
    ]
    steps = "".join(f'''<li><div class="frame"><h3>{i:02} / {escape(step["title"])}</h3>
        {frame}<p>{escape(step["note"])}</p></div></li>'''
        for i, (step, frame) in enumerate(zip(words["steps"], frames, strict=True), 1))
    levels = "".join(f'''<li><h3>{escape(level)}</h3><blockquote>“{escape(quote)}”</blockquote>
        {f'<small>{t["attribution"]}</small>' if level == "Research" else ""}</li>'''
        for level, quote in words["levels"])
    events = "".join(f'''<li><strong>{escape(when)}</strong><h3>{escape(who)}</h3>
        <p>{escape(what)}</p></li>''' for when, who, what in words["events"])
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{t["headline"]} {t["accent"]} · {t["brand"]}</title>
{topbar_nav.THEME}
<link rel="stylesheet" href="/en/_app/landing-next.css">
<script defer src="/en/_app/landing-next.js"></script>
</head><body>
<main class="next" data-pagefind-ignore>
<section class="hero scene">
<div class="wrap">
<p class="label">{t["brand"]}</p>
<h1>{t["headline"]} <span>{t["accent"]}</span></h1>
<p class="lead">{t["lead"]}</p>
{action}
<figure class="paper">
<figcaption><a href="{paragraph}">{t["paper"]}</a><span>{t["draft"]} · v2</span></figcaption>
<blockquote cite="{paragraph}">{t["context"]} <br><mark>{claim}</mark></blockquote>
</figure></div>
</section>
<section class="problem scene">
<div class="wrap split">
<div><h2>{t["problem"]}</h2><p class="lead">{t["gap"]}</p></div>
<div class="pdf" aria-hidden="true"><b>PDF</b><p>{claim}</p><strong>Final</strong></div>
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
<div class="meter"><span>v2</span><i></i><b>Demo v3</b></div>
<blockquote><span class="context">{t["context"]}</span>
<del>{claim}</del> <ins>{edit}</ins></blockquote>
</div>
<ol class="steps">{steps}</ol></div>
</div></section>
<section class="levels scene">
<div class="wrap"><h2>{t["learn"]}</h2><p class="lead">{t["depth"]}</p>
<ul class="trio">{levels}</ul>
<a href="{LESSON}#the-short-answer">Read the lesson</a>
<a href="/en/learn/">{t["learn_action"]} →</a></div>
</section>
<section class="collective scene">
<div class="wrap"><h2>{t["together"]}</h2><p class="lead">{t["vision"]}</p>
<ul class="tiles">{"".join(tiles(counts))}</ul>
<div class="team"><span aria-hidden="true"><b>MK</b><b>JL</b><b>AR</b><b>AI</b></span>
<p>{t["example"]}</p></div>
<a href="/en/problems/">{t["problems_action"]} →</a></div>
</section>
<section class="close scene">
<div class="wrap"><h2>{t["future"]}</h2><p class="lead">{t["history"]}</p>
<ol class="trio">{events}</ol>
{action}
<p><a href="/git/osos/osos/projects/1">{t["board"]}</a></p>
<p class="today">{t["today"]}</p></div>
</section>
<footer><a href="/en/how-it-works/">{t["how"]}</a><span>{t["credit"]}</span></footer>
</main></body></html>
'''


def build(dist):
    def read(route):
        return (dist / route.strip("/") / "index.html").read_text()
    words = copy()
    out = dist / "en/landing-next"
    # Retire a stale trial on incremental rebuilds, without blocking a real release.
    try:
        paragraph = sources(read(PAPER), read(LESSON), words)
        html = page(words, paragraph, problem_counts(dist))
    except (FileNotFoundError, ValueError) as exc:
        (out / "index.html").unlink(missing_ok=True)
        print(f"Skipping landing preview ({exc})", file=sys.stderr)
        return
    out.mkdir(parents=True, exist_ok=True)
    assets = dist / "en/_app"
    assets.mkdir(parents=True, exist_ok=True)
    for name in ("landing-next.css", "landing-next.js"):
        (assets / name).write_bytes((ROOT / "shell" / name).read_bytes())
    (out / "index.html").write_text(html)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
