#!/usr/bin/env python3
"""Project addresses and project homes (docs/CONNECTIONS.md sections 1-2).

  project_pages.py DIST           /en/<slug>/ and /fa/<slug>/ for every project of site/map/graph.yml that has no page of its
                                  own at that address become redirects: /en/<slug>/ to the project home /en/projects/<slug>/,
                                  /fa/<slug>/ to the project's page (as before).
  project_pages.py index DIST     write /en/projects/index.html (the finder: search, three ways in, ten rows, parts folded) and
                                  DIST/api/projects-rows.json (one record per project and proposal; the page's script reads it).
  project_pages.py homes DIST     write /en/projects/<slug>/index.html for every project from DIST/api/doors.json
                                  (run after tools/doors.py; the hook tools/build_hooks/zz-doors.sh does both).
The home is plain HTML (works without JavaScript): head, the seven doors, connected projects, more, the Say box.
Stdlib + PyYAML."""
import glob, html, json, os, re, sys, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ladder
import deliverables
import project_story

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
    story = project_story.render(slug, dist)   # the project's own story (story.yml in its package), if it has one
    btn = False
    if todo:   # the one next action: what is waiting to be checked comes first
        b.append(f'<p class="lad-open"><a class="lad-btn" href="#deliverables">{todo} ready to test \u203a</a></p>')
        if rd and not story:
            b.append(f'<p class="lad-also"><a href="{E(rd["url"])}">Read the plain explanation \u203a</a></p>')
            btn = True
    elif rd and not story:
        b.append(f'<p class="lad-open"><a class="lad-btn" href="{E(rd["url"])}">Read the plain explanation \u203a</a></p>')
        btn = True
    if story:   # the page itself is the plain explanation: the idea, the story, then the depth behind it (no step printed twice)
        b.append("<!-- ladder idea nogo --><!-- /ladder -->" + story + "<!-- ladder paper technical --><!-- /ladder -->")
    else:
        b.append("<!-- ladder --><!-- /ladder -->")   # the depth ladder of this project's package, filled by tools/ladder.py
    b.append('<h2 id="doors" class="sr">More of this project</h2><ul class="doorlist">')
    shown = ladder.technical_door_ids(slug, e["doors"], dist)   # Code, History, Costs are in the technical record: one link each
    for d in e["doors"]:
        if d["state"] != "ok" or (btn and d is rd) or d["id"] in shown:   # the next-action button above is the Read door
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
            if a["label"].startswith("/"):   # an address is not a label: machine files are linked from the technical record
                continue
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


# ---- the finder: /en/projects/ (docs/PLAN-2026-12-11-PROJECTS.md). Rows are data; the page names kinds, never instances.
PAGE = 10        # rows shown at once, then "Ten more"
WAYS = 7         # problems and topics listed as ways in
PARTS = 10       # parts shown under a parent row
NEEDS = [("funding", "Proposals looking for funding"), ("view", "Open for your view"),
         ("check", "Ready to be checked by a person"), ("approved", "Approved lately")]


def state_of(graph_status, has_proposal, items, funded):
    """derived, never guessed: Idea, Proposal, In progress (active), In delivery (k of n approved), Ready to check, Changes requested, Done, Paused"""
    n = len(items)
    k = sum(1 for i in items if i["status"] == "approved")
    if graph_status == "paused":
        return "Paused"
    if n and k == n and graph_status == "done":
        return "Done"
    if any(i["status"] == "ready" for i in items):
        return "Ready to check"
    if any(i["status"] == "sent_back" for i in items):
        return "Changes requested"
    if n and (funded or k or any(i["status"] == "building" for i in items)):
        return f"In delivery, {k} of {n} approved"
    if graph_status == "active":   # work is under way even before deliverables are recorded
        return f"In progress, {k} of {n} approved" if n else "In progress"
    if has_proposal or graph_status == "proposal":
        return "Proposal"
    return "Idea"


def needs_of(state, items, consultation_open):
    out = []
    ready = sum(1 for i in items if i["status"] == "ready")
    back = sum(1 for i in items if i["status"] == "sent_back")
    if ready:
        out.append({"k": "check", "t": f"{ready} ready to test"})
    if back:
        out.append({"k": "check", "t": f"{back} " + ("change requested" if back == 1 else "changes requested")})
    if state == "Proposal":
        out.append({"k": "funding", "t": "funding"})
    if consultation_open:
        out.append({"k": "view", "t": "your view"})
    return out


def top_topics(topics):
    """topic id -> its level-1 ancestors (through broader), from the graph's own topics"""
    by = {t["id"]: t for t in topics}
    def up(i, seen=()):
        t = by.get(i)
        if not t or i in seen:
            return set()
        if t.get("level") == 1 or not t.get("broader"):
            return {i}
        r = set()
        for b in t["broader"]:
            r |= up(b, seen + (i,))
        return r
    return {i: up(i) for i in by}


FAMILIES = ("research", "platform")


def view_fields():
    """slug -> the page's own fields (family, lead, lead_*) from site/map/projects-view.yml (ticket P1)"""
    f = os.path.join(ROOT, "site/map/projects-view.yml")
    try:
        return (yaml.safe_load(open(f, encoding="utf-8")) or {}).get("projects") or {}
    except OSError:
        return {}


def euro_range(texts):
    """(low, high) of the euro amounts written in proposal cost texts, or None. Estimates as written; never added up."""
    nums = [int(m.replace(",", "")) for t in texts for m in re.findall(r"\u20ac\s?([\d,]+)", t or "")]
    return [min(nums), max(nums)] if nums else None


def spent_by_project(dist):
    """slug -> euros spent, the one number of site/finances/tasks.yml (api/finances.json tasks.projects); None = not measured"""
    out = {}
    try:
        fj = json.load(open(os.path.join(dist, "api/finances.json"), encoding="utf-8"))
        for p in (fj.get("tasks") or {}).get("projects") or []:
            out[p["project"]] = p.get("total_eur_excl_server")
    except (OSError, TypeError, ValueError, KeyError):
        pass
    return out


def build_rows(dist=None):
    g = yaml.safe_load(open(os.path.join(ROOT, "site/map/graph.yml"), encoding="utf-8"))
    doors = {}
    if dist and os.path.exists(os.path.join(dist, "api/doors.json")):
        doors = json.load(open(os.path.join(dist, "api/doors.json"), encoding="utf-8"))["projects"]
    tops = top_topics(g.get("topics") or [])
    umbrella = {b for t in g.get("topics") or [] if t.get("level") == 1 for b in t.get("broader") or []
                if any(x["id"] == b and x.get("level") == 1 for x in g["topics"])}   # a level-1 topic that holds other level-1 topics
    ttitle = {t["id"]: t["title"] for t in g.get("topics") or []}
    ptitle = {}
    rows = []
    view = view_fields()
    spent = spent_by_project(dist) if dist else {}
    props = {q["slug"]: q for q in g.get("proposals") or []}
    pparent = {p["slug"]: p.get("nested_in") for p in g["projects"]}
    def proposals_of(slug):
        out = []
        for q in props.values():
            po = q.get("part_of") or ""
            if po.startswith("proposal/") and po.split("/", 1)[1] in props:
                po = props[po.split("/", 1)[1]].get("part_of") or ""
            if po == slug:
                out.append(q)
        return out
    def family_of(slug):
        seen = set()
        while slug and slug not in seen:
            seen.add(slug)
            f = (view.get(slug) or {}).get("family")
            if f:
                return f
            slug = pparent.get(slug)
        return None
    def answer_refs(fm):
        out = []
        for key in ("answers", "answers_indirectly"):
            for a in fm.get(key) or []:
                out.append(a if isinstance(a, str) else a.get("ref"))
        return [r for r in out if r]
    def make(slug, title, status, fm, items, url, parent, topics, last, kind, has_proposal):
        funded = any((f or {}).get("state") in ("committed", "paid") for f in fm.get("funding") or [])
        st = state_of(status, has_proposal, items, funded)
        ans = deliverables.answers(slug) if kind == "project" else [(a if isinstance(a, str) else a.get("ref"), None if isinstance(a, str) else a.get("label")) for a in fm.get("answers") or []]
        first = ans[0][0] if ans else None
        meets = answer_refs(fm)
        for r in meets:
            ptitle[r] = deliverables.record_title(r)
        tp = sorted({a for t in topics for a in tops.get(t, ())})
        tp = [t for t in tp if t not in umbrella] or tp
        rows.append({"s": slug, "t": title, "u": url, "st": st, "p": parent, "d": last or "", "k": kind,
                     "a": deliverables.record_title(first) if first else None, "ar": first, "m": meets, "tp": tp,
                     "n": needs_of(st, items, bool((fm.get("consultation") or {}).get("open"))),
                     "ok": any(i["status"] == "approved" for i in items) or st == "Done",
                     "f": family_of(slug) if kind == "project" else None, "lead": bool((view.get(slug) or {}).get("lead")) and kind == "project",
                     "dl": [sum(1 for i in items if i["status"] == "approved"), len(items)],
                     "mo": ({"s": spent.get(slug), "a": euro_range([q.get("cost") for q in proposals_of(slug)]),
                             "f": sum(1 for f in fm.get("funding") or [] if (f or {}).get("state") in ("committed", "paid"))}
                            if kind == "project" else None),
                     "by": ((doors.get(slug) or {}).get("who") or [{}])[0].get("name"),
                     "src": next((d.get("url") for d in (doors.get(slug) or {}).get("doors", []) if d["id"] == "code" and d["state"] == "ok"), None),
                     "x": title.lower(), "y": " ".join([g_goal.get(slug, ""), " ".join(ttitle.get(t, t) for t in topics)]).lower()})
    g_goal = {p["slug"]: p.get("goal") or "" for p in g["projects"]}
    for p in g["projects"]:
        slug = p["slug"]
        pf = deliverables.proposal_file(slug)
        fm = deliverables.front_matter(pf) if os.path.exists(pf) else {}
        d = doors.get(slug) or {}
        make(slug, p["title"], p.get("status"), fm, deliverables.load(slug), d.get("home") or f"/en/projects/{slug}/",
             p.get("nested_in"), p.get("topics") or [], (d.get("last") or {}).get("date"), "project", os.path.exists(pf))
    for p in g.get("proposals") or []:
        slug = p["slug"]
        pg = os.path.join(ROOT, "site", p.get("page") or "")
        fm = deliverables.front_matter(pg)
        g_goal[slug] = p.get("summary") or ""
        make(slug, p["title"], p.get("status"), fm, [], "/" + os.path.splitext(os.path.basename(p["page"]))[0] + "/",
             None, p.get("about") or [], None, "proposal", True)
    for r in rows:
        r["y"] += " " + " ".join((ptitle.get(m) or "").lower() for m in r["m"])
    return rows, ptitle, ttitle


def lead_card(rows, lang="en"):
    """the one lead project's card fields (design 3.2), also written to api/projects-lead.json for the landing; None when no project leads.
    The title is the study's question (case.yml, case.fa.yml in Farsi), never the formal title."""
    r = next((x for x in rows if x["lead"]), None)
    if not r:
        return None
    v = view_fields().get(r["s"]) or {}
    q = None
    for fn in ([f"case.{lang}.yml"] if lang != "en" else []) + ["case.yml"]:
        f = os.path.join(ROOT, "site/projects", r["s"], fn)
        if os.path.exists(f):
            q = (yaml.safe_load(open(f, encoding="utf-8")) or {}).get("question")
            if q:
                break
    fig = v.get("lead_figure") or {}
    return {"slug": r["s"], "url": r["u"], "title": q or r["t"], "line": v.get("lead_line"), "state": r["st"],
            "figure": ({"url": f"/en/projects/{r['s']}/figures/{fig['file']}", **{k: fig.get(k) for k in ("alt", "caption", "source")}} if fig.get("file") else None),
            "data": v.get("lead_data"), "open": v.get("lead_open"), "needs": v.get("lead_needs"), "watch": v.get("lead_watch"),
            "steps": v.get("lead_steps") or [], "by": r["by"], "src": r["src"]}


def ways(rows, ptitle, ttitle):
    """the three ways in as small lists of entries: problems (most recent activity), topics (most projects)"""
    newest, count = {}, {}
    for r in rows:
        if r["p"]:
            continue
        for m in set(r["m"]):
            count[m] = count.get(m, 0) + 1
            newest[m] = max(newest.get(m, ""), r["d"])
    pr = []
    for kind, folder in (("problem", "problems"), ("requirement", "requirements")):
        for f in sorted(glob.glob(os.path.join(ROOT, "site", folder, "*.yml"))):
            ref = kind + "/" + os.path.splitext(os.path.basename(f))[0]
            pr.append(ref)
    goals = yaml.safe_load(open(os.path.join(ROOT, "site/map/graph.yml"), encoding="utf-8")).get("goals") or []
    pr += ["goal/" + x["id"] for x in goals]
    for ref in pr:
        ptitle.setdefault(ref, deliverables.record_title(ref))
    pr.sort(key=lambda r: (newest.get(r, ""), count.get(r, 0)), reverse=True)
    tc = {}
    for r in rows:
        for t in r["tp"]:
            tc[t] = tc.get(t, 0) + 1
    tp = sorted(tc, key=lambda t: (-tc[t], ttitle.get(t, t)))[:WAYS]
    return ([{"ref": r, "t": ptitle[r], "n": count.get(r, 0)} for r in pr[:WAYS]],
            [{"id": t, "t": ttitle.get(t, t), "n": tc[t]} for t in tp])


def row_html(r, parts=()):
    ans = (f'answers <a class="pa" href="?meets={E(r["ar"])}" data-meets="{E(r["ar"])}">{E(r["a"])}</a>' if r["a"]
           else '<span class="pnone">problem not written yet</span>')
    bits = [ans, f'<span class="ps">{E(r["st"])}</span>']
    if r["n"]:
        bits.append("needs " + " and ".join(E(n["t"]) for n in dict((n["t"], n) for n in r["n"]).values()))
    h = f'<li class="pr"><a class="pt" href="{E(r["u"])}">{E(r["t"])}</a><span class="pm">' + "".join(f"<span>{b}</span>" for b in bits) + "</span>"
    if parts:
        h += (f'<details class="pparts"><summary>{len(parts)} {"part" if len(parts) == 1 else "parts"} \u203a</summary><ul class="pl">'
              + "".join(f'<li class="pr pp"><a class="pt" href="{E(x["u"])}">{E(x["t"])}</a><span class="pm"><span class="ps">{E(x["st"])}</span></span></li>' for x in parts[:PARTS])
              + (f'<li class="pall"><a href="{E(r["u"])}">All parts on the project\u2019s page \u203a</a></li>' if len(parts) > PARTS else "")
              + "</ul></details>")
    return h + "</li>"


def default_rows(rows):
    kids = {}
    for r in rows:
        if r["p"]:
            kids.setdefault(r["p"], []).append(r)
    top = sorted((r for r in rows if not r["p"]), key=lambda r: (r["d"], r["t"]), reverse=True)
    return top, kids


def index_page(rows, pways, tways):
    top, kids = default_rows(rows)
    shown = top[:PAGE]
    lis = "".join(row_html(r, sorted(kids.get(r["s"], []), key=lambda x: x["t"])) for r in shown)
    more = (f'<p class="pmore"><button type="button" id="pj-more">Ten more</button></p>' if len(top) > PAGE else "")
    prob = "".join(f'<li><a href="?meets={E(x["ref"])}" data-meets="{E(x["ref"])}">{E(x["t"])}</a> <span class="pc">{x["n"]} {"project" if x["n"] == 1 else "projects"}</span></li>' for x in pways)
    needs = "".join(f'<li><a href="?needs={k}" data-needs="{k}">{E(t)}</a></li>' for k, t in NEEDS)
    tops = "".join(f'<li><a href="?topic={E(x["id"])}" data-topic="{E(x["id"])}">{E(x["t"])}</a> <span class="pc">{x["n"]} {"project" if x["n"] == 1 else "projects"}</span></li>' for x in tways)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Projects · OSOS</title>
<meta name="description" content="Each project shows the problem it answers, what it delivers, and whether a person has checked it yet. So far no project has been checked by anyone outside the team.">
<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/projects.css">
<script>(function(){{try{{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}}catch(e){{}}document.documentElement.className+=' js';}})();</script>
</head>
<body class="projhome pjfind">
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="ph pj" id="main" data-rows="/api/projects-rows.json">
<h1>Projects</h1>
<p class="lead">Each project shows the problem it answers, what it delivers, and whether a person has checked it yet. So far no project has been checked by anyone outside the team.</p>
<form class="needjs pfind" role="search" onsubmit="return false"><label for="pj-q">Find a project</label>
<input id="pj-q" type="search" name="q" autocomplete="off" enterkeyhint="search" placeholder="A problem, a topic or a name"></form>
<div class="needjs pways">
<section><h2>By the problem it answers</h2><ul>{prob}</ul></section>
<section><h2>By what is needed now</h2><ul>{needs}</ul></section>
<section><h2>By topic</h2><ul>{tops}</ul></section>
</div>
<section aria-live="polite"><h2 id="pj-title">All projects</h2>
<p class="pchip" id="pj-chip" hidden></p>
<ul class="pl" id="pj-rows">{lis}</ul>
<p class="pnone" id="pj-empty" hidden>Nothing matches yet. <a href="/en/start-a-project/">Start a project</a></p>
{more}</section>
<p class="pfoot">Made from the project records, which are AI drafts not yet reviewed by a person. Have an idea? <a href="/en/start-a-project/">Start a project</a></p>
</main>
<script src="/en/_app/projects.js"></script>
</body>
</html>
"""


def index(dist):
    rows, ptitle, ttitle = build_rows(dist)
    pways, tways = ways(rows, ptitle, ttitle)
    os.makedirs(os.path.join(dist, "api"), exist_ok=True)
    json.dump({"rows": rows, "problems": ptitle, "topics": ttitle, "page": PAGE, "parts": PARTS},
              open(os.path.join(dist, "api/projects-rows.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump({"lead": lead_card(rows)}, open(os.path.join(dist, "api/projects-lead.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)   # the landing's case card (ticket P1)
    os.makedirs(os.path.join(dist, "en/projects"), exist_ok=True)
    open(os.path.join(dist, "en/projects/index.html"), "w", encoding="utf-8").write(index_page(rows, pways, tways))
    print("projects page:", len(rows), "rows,", sum(1 for r in rows if not r["p"]), "top level")


if __name__ == "__main__":
    if sys.argv[1] == "homes":
        homes(sys.argv[2])
    elif sys.argv[1] == "index":
        index(sys.argv[2])
    else:
        redirects(sys.argv[1])
