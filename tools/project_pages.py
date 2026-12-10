#!/usr/bin/env python3
"""Project addresses: make /en/<slug>/ and /fa/<slug>/ lead to each project's page for every project in
site/map/graph.yml that has no page of its own at that address (static redirect pages).
Usage: project_pages.py DIST   (run after the reader output is merged into DIST)."""
import os, sys, html, yaml
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPECIAL = {"qa": "questions"}   # project slugs whose page is not a project page file

def main(dist):
    g = yaml.safe_load(open(os.path.join(ROOT, "site/map/graph.yml")))
    made = []
    for p in g["projects"]:
        slug = p["slug"]
        page = p.get("page")
        tgt = SPECIAL.get(slug) or (os.path.splitext(os.path.basename(page))[0] if page else None)
        if not tgt:
            continue
        for lang in ("en", "fa"):
            if not os.path.exists(f"{dist}/{lang}/{tgt}/index.html"):
                continue
            d = f"{dist}/{lang}/{slug}"
            if os.path.exists(f"{d}/index.html") or tgt == slug:
                continue
            os.makedirs(d, exist_ok=True)
            url = f"/{lang}/{tgt}/"
            title = html.escape(p.get("title", slug))
            open(f"{d}/index.html", "w").write(
                f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>{title} · OSOS</title>'
                f'<meta name="robots" content="noindex"><link rel="canonical" href="{url}">'
                f'<meta http-equiv="refresh" content="0; url={url}"></head>'
                f'<body><p>Going to <a href="{url}">{title}</a>.</p></body></html>')
            made.append(f"/{lang}/{slug}/ -> {url}")
    print("project addresses:", len(made)); [print("  " + m) for m in made]

if __name__ == "__main__":
    main(sys.argv[1])
