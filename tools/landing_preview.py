"""English-only landing trials. Read the finished public paper, never an editor draft."""
from html import escape
import os
from pathlib import Path
import re
import sys

from bs4 import BeautifulSoup
import yaml

import how_page
import paper_workspace
import topbar_nav


ROOT = Path(__file__).resolve().parents[1]
SLUG = "open-science-civic-tech"
PAPER = f"/en/papers/{SLUG}/"
DOI = "https://doi.org/10.7554/eLife.83889"


def evidence(reader, words):
    """Resolve the current paragraph, DOI and optional action from the same build.

    The citation in 3.3 follows the preceding sentence. The shorter quotation
    of the editors comes from the introduction, also citing reference 12.
    """
    doc = BeautifulSoup(reader, "html.parser")
    cited = [p for p in doc.select("#reading > p[id^=p-]") if p.select_one('a[href="#ref-12"]')]
    claims = [p for p in cited if words["claim"] in p.get_text()]
    intro = [p for p in cited if p["id"].startswith("p-1-")]
    section = claims[0].find_previous(["h2", "h3"]) if claims else None
    ref = doc.select_one("#reading > #ref-12")
    if (len(claims) != 1 or not re.fullmatch(r"p-3-\d+", claims[0]["id"])
            or not section or section.get("id") != "s-3-3"
            or not any(f'"{words["excerpt"]}"' in p.get_text() for p in intro)
            or not ref or words["source"] not in ref.get_text()
            or not ref.find("a", href=DOI)):
        raise ValueError("Check the landing trials against section 3.3, the introduction and source 12")
    anchor = claims[0]["id"]
    copy = paper_workspace.copy_url(SLUG, "en", anchor)
    if not doc.find("a", attrs={"data-copy": anchor, "href": copy}):
        copy = None
    return PAPER + "#" + anchor, DOI, copy


def link(url, label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def opening(key, t, links):
    paragraph, doi, copy = links
    design = t["designs"][key]
    prompt = escape(design["prompt"])
    claim = f'“{escape(t["claim"])}”'
    excerpt = f'“{escape(t["excerpt"])}”'
    read = link(paragraph, t["paragraph"])
    source = link(doi, t["source"])
    if key == "a":
        example = f'''<div class="lp-claim">
<p class="ol-kicker">{escape(t["draft"])}</p>
<h1>{claim}</h1>{read}</div>
<div class="lp-source">
<h2>{prompt}</h2>
<p>{escape(design["context"].format(excerpt=t["excerpt"]))}</p>
<p class="lp-cite">{escape(t["citation"])}</p>{source}</div>'''
    else:
        example = f'''<h1 class="ol-h1">{prompt}</h1>
<div class="lp-pair">
<div class="lp-claim">
<h2 class="ol-kicker">{escape(t["draft"])}</h2>
<p>{escape(t["paper"])}</p>
<blockquote cite="{escape(paragraph)}">{claim}</blockquote>{read}</div>
<div class="lp-source">
<h2 class="ol-kicker">{escape(t["citation"])}</h2>
<p>{escape(design["context"])}</p>
<blockquote cite="{escape(doi)}">{excerpt}</blockquote>{source}</div>
</div><p class="lp-question">{escape(t["compare"])}</p>'''
    action = link(copy, t["copy"]) if copy else ""
    return f'''<section class="lp-example">{example}
<div class="lp-action"><p>{escape(t["check"])}</p>{action}</div></section>'''


def page(key, lang, t, links, home, how):
    design = t["designs"][key]
    system = home["system"]
    paths = [part["link"] for part in home["open"]["parts"][:3]] + [home["contribute"]]
    ways = "".join(f'<li>{link(item["href"], item["text"])}</li>' for item in paths)
    other = "".join(link(f"/{lang}/preview/landing-{k}/", d["label"])
                    for k, d in t["designs"].items() if k != key)
    return f'''<!doctype html>
<html lang="{lang}" dir="{escape(t["dir"])}">
<head><meta charset="utf-8">{topbar_nav.THEME}
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<link rel="canonical" href="/{lang}/">
<title>{escape(design["title"])} · {escape(design["label"])} · {escape(home["title"])}</title>
<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/{how_page.diagram_css(how["design"])}">
<link rel="stylesheet" href="/en/_app/landing-preview.css">
</head><body>
<main class="lp lp-{key}" data-pagefind-ignore>
<div class="lp-mast"><span>{escape(home["kicker"])}</span><strong>{escape(design["label"])}</strong></div>
{opening(key, t, links)}
<section class="lp-system" aria-labelledby="system">
<h2 id="system">{escape(system["h"])}</h2>
{how_page.gloss(how_page.diagram(how, lang), lang)}
{link(system["links"][1]["href"], system["links"][1]["text"])}
</section>
<section class="lp-ways" aria-labelledby="ways">
<h2 id="ways">{escape(t["ways"])}</h2>
<ul>{ways}<li>{link(f"/{lang}/#video", t["film"])}</li></ul>
</section>
<nav class="lp-trials" aria-label="{escape(t["trials"])}">
{link(f"/{lang}/", t["live"])}{other}{link("/versions/#p-landing", t["versions"])}
</nav>
<p class="ol-ai">{escape(home["foot_note"])}</p>
</main></body></html>
'''


def build(dist):
    """Keep regular builds unchanged, including incremental shell rebuilds."""
    lang = "en"
    outputs = {k: dist / lang / "preview" / f"landing-{k}" / "index.html" for k in ("a", "b")}
    css = "landing-preview.css"
    style = dist / "en/_app" / css
    if os.getenv("OSOS_LANDING_PREVIEW") != "1":
        for path in (*outputs.values(), style):
            if path.is_file():
                path.unlink()
        return
    t = yaml.safe_load((ROOT / "site/landing-preview.yml").read_text())[lang]
    home = yaml.safe_load((ROOT / "site/landing.yml").read_text())["home"][lang]
    how = how_page.config()[lang]
    reader = dist / PAPER.strip("/") / "index.html"
    links = evidence(reader.read_text(), t)
    style.write_text((ROOT / "shell" / css).read_text())
    for key, path in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page(key, lang, t, links, home, how))


if __name__ == "__main__":
    build(Path(sys.argv[1]))
