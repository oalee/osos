#!/usr/bin/env python3
"""Write <dist>/llms.txt in the llmstxt.org format (absolute URLs, one-line descriptions). Standard library only.
Page titles and descriptions come from site/_build/staging/html/en/<slug>.json when present, else from the fallbacks below."""
if __package__:
    from . import brand
else:
    import brand
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = os.environ.get("SITE_URL", "https://ososcience.duckdns.org").rstrip("/")

def _project_title(slug):
    """The one project name: its title in site/map/graph.yml."""
    try:
        import yaml
        for x in yaml.safe_load(open(os.path.join(ROOT, "site/map/graph.yml"), encoding="utf-8")).get("projects", []):
            if x.get("slug") == slug: return x.get("title") or slug
    except Exception:
        pass
    return slug

WLF = _project_title("wlf-propaganda")

SECTIONS = [
    ("Start here", [
        ("en/", f"{brand.EN} home: what the platform is and where to begin"),
        ("en/what-is-science/", "What science is, in plain language (one of the Basics pages)"),
        ("en/what-is-open-science/", "Plain-language introduction to open science"),
        ("en/what-is-open-source/", "Plain-language introduction to open source"),
        ("en/open-source-open-science/", "Why both: how we combine open science and open source"),
    ]),
    ("Explore", [
        ("explore/", f"{brand.EN} Explorer: interactive idea map, projects, status and records (web app)"),
        ("en/wiki/", f"Wiki: main scientific topics, each with Wikipedia's summary, a plain version and links to {brand.EN} items"),
        ("en/idea-map/", "Idea map as text: how topics, problems and proposals connect"),
    ]),
    ("Projects and proposals", [
        ("en/projects/", "All projects"),
        ("en/osos-overview/", f"{brand.EN}, the platform: overview"),
        ("en/osos-paper/", f"{brand.EN}: paper"),
        ("en/wlf-overview/", WLF + ": overview"),
        ("en/wlf-explainer/", WLF + ": plain-language explainer"),
        ("en/wlf-paper/", WLF + ": full paper (draft, revised in the open)"),
        ("en/wlf-method/", WLF + ": method"),
        ("en/wlf-data/", WLF + ": data and code"),
        ("en/wlf-process-log/", WLF + ": process log"),
        ("en/wlf-research-methodology/", "Proposal: research methodology for the WLF dataset"),
        ("en/wlf-labelling/", "Proposal: label the WLF tweet dataset"),
        ("en/digital-democracy-iran/", "Proposal: digital democracy under dictatorship, Iran"),
        ("en/video-explanations/", "Proposal: video explanations with AI"),
        ("en/collaborative-editor/", "Proposal: collaborative writing and review editor"),
        ("en/explaining-propaganda/", "Idea: explaining propaganda"),
    ]),
    ("Records and progress", [
        ("en/decisions/", "Public record of questions, problems, ideas and decisions, each with its sources"),
        ("en/explorations/", "Explorations: what was tried, what came of it, what was dropped"),
        ("en/roadmap/", "Roadmap: what is done, what is being done, what is next"),
        ("en/vision/", "The long-term vision"),
        ("git/osos/osos/commits/branch/main", "Read-only Git history of the site (every page version)"),
    ]),
    ("How it works", [
        ("en/how-it-works/", f"How {brand.EN} is built and run"),
        ("en/provenance/", "AI provenance: which model and prompt made each page"),
        ("en/translations/", "Translation status of every page"),
        ("en/start-a-project/", "How to start a project"),
        ("en/contribute/", "How to contribute"),
        ("en/code-of-conduct/", "Code of conduct"),
        ("en/about/", f"About {brand.EN}"),
    ]),
    ("Machine-readable data", [
        ("api/graph.json", "The idea graph: topics, problems, proposals and links (JSON)"),
        ("api/projects.json", "Projects (JSON)"),
        ("api/records.json", "Questions, problems, ideas and decisions (JSON)"),
        ("api/status.json", "Current status of the work (JSON)"),
        ("versions.json", "Git version history of every page, with links to each version"),
        ("nav.json", "Page tree, project tabs and related records"),
    ]),
    ("Farsi", [
        ("fa/", "Farsi home (the whole site is mirrored under /fa/, right-to-left)"),
        ("fa/translations/", "Farsi translation status (AI drafts are marked until a person reviews them)"),
    ]),
]


def main(dist):
    lines = [f"# {brand.EN}", "",
             "> Research written, reviewed, explained and reproduced in the open, in English and Farsi. "
             "Every page shows its AI provenance, its Git history and the questions and decisions behind it. "
             "Testing phase: nothing is verified by a person unless a page says so.", ""]
    for name, items in SECTIONS:
        lines.append("## " + name)
        lines.append("")
        for path, desc in items:
            title = path.strip("/") or "home"
            slug = path.strip("/").split("/")[-1]
            lang = path.split("/")[0]
            jp = os.path.join(dist, lang, slug + ".json") if lang in ("en", "fa") and "/" in path.strip("/") else None
            if jp and os.path.exists(jp):
                try:
                    title = brand.reader_text(json.load(open(jp, encoding="utf-8"))["frontmatter"]["title"])
                except Exception:
                    pass
            elif path in ("en/", "fa/", "explore/"):
                title = {"en/": f"{brand.EN} home", "fa/": f"{brand.EN} home in Farsi", "explore/": f"{brand.EN} Explorer"}[path]
            elif "/" not in path.strip("/") or path.startswith(("api/", "git/")) or path.endswith(".json"):
                title = path.strip("/")
            lines.append("- [%s](%s/%s): %s" % (title, SITE_URL, path, desc))
        lines.append("")
    open(os.path.join(dist, "llms.txt"), "w", encoding="utf-8").write("\n".join(lines))
    print("llms.txt written")


main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "site/_build/staging/html"))
