#!/usr/bin/env python3
"""Project addresses and project homes (docs/CONNECTIONS.md sections 1-2).

  project_pages.py DIST           /en/<slug>/ and /fa/<slug>/ for every project of site/map/graph.yml that has no page of its
                                  own at that address become redirects: /en/<slug>/ to the project home /en/projects/<slug>/,
                                  /fa/<slug>/ to the project's page (as before).
  project_pages.py homes DIST     write /en/projects/<slug>/index.html for every project from DIST/api/doors.json
                                  (run after tools/doors.py; the hook tools/build_hooks/zz-doors.sh does both).
The home is plain HTML (works without JavaScript): head, the seven doors, connected projects, more, the Say box.
Stdlib + PyYAML."""
import html, json, os, sys, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ladder
import deliverables

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPECIAL = {"qa": "questions"}   # project slugs whose page is not a project page file
STATUS = {"active": "Active", "idea": "Idea", "proposal": "Proposal", "done": "Done"}
E = html.escape


def redirect_page(lang, url, title):
    t = E(title)
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>{t} · OSOS</title>'
            f'<meta name="robots" content="noindex"><link rel="canonical" href="{url}">'
            f'<meta http-equiv="refresh" content="0; url={url}"></head>'
            f'<body><p>Going to <a href="{url}">{t}</a>.</p></body></html>')


def redirects(dist):
    g = yaml.safe_load(open(os.path.join(ROOT, "site/map/graph.yml")))
    made = []
    for p in g["projects"]:
        slug = p["slug"]
        page = p.get("page")
        tgt = SPECIAL.get(slug) or (os.path.splitext(os.path.basename(page))[0] if page else None)
        for lang in ("en", "fa"):
            d = f"{dist}/{lang}/{slug}"
            f = f"{d}/index.html"
            url = f"/en/projects/{slug}/" if lang == "en" else (f"/{lang}/{tgt}/" if tgt else None)
            if not url or (lang == "fa" and not os.path.exists(f"{dist}/{lang}/{tgt}/index.html")):
                continue
            if os.path.exists(f):
                old = open(f, encoding="utf-8", errors="replace").read()
                if 'http-equiv="refresh"' not in old[:2000]:
                    continue    # a real page of its own (the project overview): keep it
            elif tgt == slug:
                continue
            os.makedirs(d, exist_ok=True)
            open(f, "w").write(redirect_page(lang, url, p.get("title", slug)))
            made.append(f"/{lang}/{slug}/ -> {url}")
    print("project addresses:", len(made)); [print("  " + m) for m in made]


def home_body(slug, e, all_, dist=None):
    b = []
    b.append(f'<p class="crumb"><a href="/en/projects/">‹ Projects</a><span class="t"> › {E(e["title"])}</span></p>')
    b.append(f'<h1>{E(e["title"])}</h1>')
    meta = [f'<span class="pill">{E(STATUS.get(e.get("status"), e.get("status") or ""))}</span>', '<span>AI draft, not reviewed</span>']
    if e.get("last"):
        l = e["last"]
        meta.append(f'<span>Last change <a href="{E(l["url"])}">{E(l["date"])}</a></span>')
    if e.get("who"):
        if e.get("blind"):
            meta.append("<span>Who: " + ", ".join(E(w.get("role") or "reviewer") for w in e["who"]) + " (names hidden during blind review)</span>")
        else:
            meta.append("<span>Who: " + ", ".join(f'<a href="/en/people/{E(w["id"])}/">{E(w.get("name") or w["id"])}</a>' + (f' ({E(w["role"])})' if w.get("role") else "") for w in e["who"]) + "</span>")
    b.append('<p class="meta">' + " ".join(meta) + "</p>")
    if e.get("goal"):
        b.append(f'<p class="goal">{E(e["goal"])}</p>')
    rd = next((d for d in e["doors"] if d["id"] == "read" and d["state"] == "ok"), None)
    items = deliverables.load(slug)
    todo = sum(1 for i in items if i["status"] in ("ready", "sent_back"))
    if todo:   # the one next action: what is waiting to be checked comes first
        b.append(f'<p class="lad-open"><a class="lad-btn" href="#deliverables">{todo} ready to test \u203a</a></p>')
        if rd:
            b.append(f'<p class="lad-also"><a href="{E(rd["url"])}">Read the plain explanation \u203a</a></p>')
    elif rd:
        b.append(f'<p class="lad-open"><a class="lad-btn" href="{E(rd["url"])}">Read the plain explanation \u203a</a></p>')
    b.append("<!-- ladder --><!-- /ladder -->")   # the depth ladder of this project's package, filled by tools/ladder.py
    b.append('<h2 id="doors" class="sr">The seven doors</h2><ul class="doorlist">')
    shown = ladder.technical_door_ids(slug, e["doors"], dist)   # Code, History, Costs are in the technical record: one link each
    for d in e["doors"]:
        if d["state"] != "ok" or (rd and d is rd) or d["id"] in shown:   # the next-action button above is the Read door
            continue
        if d["state"] == "ok":
            b.append(f'<li><a class="door" href="{E(d["url"])}" data-door="{d["id"]}"><span class="dn">{E(d["label"])}</span><span class="df">{E(d.get("fact", ""))}</span><span class="go" aria-hidden="true">›</span></a></li>')
    b.append("</ul>")
    grey = [d["label"].lower() for d in e["doors"] if d["state"] != "ok"]
    if grey:    # missing parts collapse into one quiet line, never a list of apologies
        b.append(f'<p class="notyet">Not yet: {E(", ".join(grey))}.</p>')
    b.append(f'<p class="aid2"><a href="/explore/#/map?focus={E(slug)}">See on the map</a></p>')
    rel = e.get("related") or []
    if rel:
        b.append('<h2>Connected projects</h2><ul class="plain">')
        for r in rel:
            o = all_.get(r["project"])
            if o:
                b.append(f'<li>{E(r.get("label") or "related")}: <a href="{E(o["home"])}">{E(o["title"])}</a></li>')
        b.append("</ul>")
    more = []
    for d in e["doors"]:
        for a in d.get("also") or []:
            more.append(f'<li><a href="{E(a["url"])}">{E(a["label"])}</a> <span class="muted">({E(d["label"])})</span></li>')
    if more:
        b.append('<h2>More</h2><ul class="plain">' + "".join(more) + "</ul>")
    b.append(f'<h2>Say something about this project</h2><div id="saybox"><p class="ainote">Writing to the author opens soon; for now the author reads every message by hand.</p></div>')
    return "\n".join(b)


def homes(dist):
    doors = json.load(open(os.path.join(dist, "api/doors.json"), encoding="utf-8"))
    tpl = open(os.path.join(ROOT, "shell/project.html"), encoding="utf-8").read()
    n = 0
    for slug, e in doors["projects"].items():
        d = os.path.join(dist, "en/projects", slug)
        os.makedirs(d, exist_ok=True)
        page = (tpl.replace("{{TITLE}}", E(e["title"])).replace("{{SLUG}}", E(slug))
                .replace("{{DESC}}", E((e.get("goal") or "")[:200])).replace("{{BODY}}", home_body(slug, e, doors["projects"], dist)))
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page)
        n += 1
    print("project homes:", n)


if __name__ == "__main__":
    if sys.argv[1] == "homes":
        homes(sys.argv[2])
    else:
        redirects(sys.argv[1])
