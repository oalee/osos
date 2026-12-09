#!/usr/bin/env python3
"""Write <dist>/llms.txt in the llmstxt.org format (absolute URLs, one-line descriptions). Standard library only.
Page titles and descriptions come from site/_build/html/en/<slug>.json when present, else from the fallbacks below."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = os.environ.get("SITE_URL", "https://ososcience.duckdns.org").rstrip("/")

SECTIONS = [
    ("Start here", [
        ("en/", "OSOS home: what the platform is and where to begin"),
        ("en/what-is-science/", "Start here: what science is, in plain language"),
        ("en/what-is-open-science/", "Plain-language introduction to open science"),
        ("en/what-is-open-source/", "Plain-language introduction to open source"),
        ("en/open-source-open-science/", "Why both: how OSOS joins open science and open source"),
        ("en/vision/", "The long-term vision: living knowledge, open review, five schools of open science together"),
        ("en/roadmap/", "Roadmap with the current phase, what is done and what is next"),
    ]),
    ("Projects", [
        ("en/projects/", "All projects"),
        ("en/osos-overview/", "Project #0, OSOS the platform: overview"),
        ("en/osos-paper/", "Project #0: paper"),
        ("en/wlf-overview/", "Project #1, Woman Life Freedom propaganda: overview"),
        ("en/wlf-explainer/", "Project #1: plain-language explainer"),
        ("en/wlf-paper/", "Project #1: full paper (draft, revised in the open)"),
        ("en/wlf-method/", "Project #1: method"),
        ("en/wlf-data/", "Project #1: data and code"),
        ("en/wlf-process-log/", "Project #1: process log"),
    ]),
    ("Ideas & decisions", [
        ("en/decisions/", "Public record of questions (Q), problems (P), ideas (I) and decisions (D), each with its sources"),
        ("git/osos/osos/commits/branch/main", "Read-only Git history of the site (every page version)"),
    ]),
    ("How it works", [
        ("en/how-it-works/", "How OSOS is built and run"),
        ("en/provenance/", "AI provenance: which model and prompt made each page"),
        ("en/translations/", "Translation status of every page"),
        ("en/start-a-project/", "How to start a project"),
        ("en/contribute/", "How to contribute"),
        ("en/code-of-conduct/", "Code of conduct"),
        ("versions.json", "Machine-readable Git version history of every page, with links to each version"),
        ("nav.json", "Machine-readable page tree, project tabs and related records"),
    ]),
    ("Farsi", [
        ("fa/", "Farsi home (the whole site is mirrored under /fa/, right-to-left)"),
        ("fa/wlf-explainer/", "Farsi explainer for project #1"),
        ("fa/roadmap/", "Farsi roadmap"),
        ("fa/translations/", "Farsi translation status (AI drafts are marked until a person reviews them)"),
    ]),
]


def main(dist):
    lines = ["# OSOS: Open Source Open Science", "",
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
                    title = json.load(open(jp, encoding="utf-8"))["frontmatter"]["title"]
                except Exception:
                    pass
            elif path in ("en/", "fa/"):
                title = {"en/": "OSOS home", "fa/": "OSOS home in Farsi"}[path]
            lines.append("- [%s](%s/%s): %s" % (title, SITE_URL, path, desc))
        lines.append("")
    open(os.path.join(dist, "llms.txt"), "w", encoding="utf-8").write("\n".join(lines))
    print("llms.txt written")


main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "site/_build/html"))
