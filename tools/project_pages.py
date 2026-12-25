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
if __package__:
    from . import brand
else:
    import brand
from pathlib import Path
import html, json, os, re, shutil, sys, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import credit_labels
import ladder
import deliverables
import paper_tabs
import project_story
import study
import study_html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import dead_ends
SPECIAL = {"qa": "questions"}   # project slugs whose page is not a project page file
E = html.escape


def redirect_page(lang, url, title):
    t = E(title)
    direction = "rtl" if lang == "fa" else "ltr"
    return (f'<!doctype html><html lang="{lang}" dir="{direction}"><head><meta charset="utf-8"><title>{t} · {E(brand.name(lang))}</title>'
            f'<meta name="robots" content="noindex"><link rel="canonical" href="{url}">'
            f'<meta http-equiv="refresh" content="0; url={url}"></head>'
            f'<body><main><p>Going to <a href="{url}">{t}</a>.</p></main></body></html>')


def redirects(dist):
    g = brand.expand(yaml.safe_load(open(os.path.join(ROOT, "site/map/graph.yml"))))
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


def study_context(slug, e, dist, row):
    """Supplementary reading, sources and costs for the study sections."""
    ctx = {}
    cf = os.path.join(ROOT, "site/projects", slug, "case.yml")
    case = (yaml.safe_load(open(cf, encoding="utf-8")) or {}) if os.path.exists(cf) else {}
    ctx["question_was"] = case.get("question_was")
    vid = next((p["id"] for p in case.get("parts") or [] if p.get("video")), None)
    if vid:
        ctx["watch"] = f"/en/case/{slug}/#{vid}"
    ctx["src"] = row["src"]
    ctx["closed"] = STR["en"]["closed"]
    # what was made from the study, for readers: the story, the video (English and Farsi), the plain explanation (case.yml names them)
    parts = case.get("parts") or []
    allf = sorted({f for p in parts for f in p.get("uses_findings") or []})
    ex = []
    door = {d["id"]: d for d in e["doors"] if d["state"] == "ok"}
    if "case" in door:
        ex.append({"title": "The story", "href": door["case"]["url"], "note": door["case"].get("fact") or "", "findings": allf})
    if vid:
        vp = next(p for p in parts if p["id"] == vid)
        ex.append({"title": "The video, in English", "href": f"/en/case/{slug}/#{vid}", "note": "About two minutes, with captions", "findings": vp.get("uses_findings") or []})
        if os.path.exists(os.path.join(ROOT, "site/projects", slug, "case.fa.yml")):
            ex.append({"title": "The video and story, in Farsi", "href": f"/fa/case/{slug}/", "note": "An AI translation, not checked by a Farsi reader", "findings": vp.get("uses_findings") or []})
    doc = next((m["doc"] for p in parts for m in p.get("more") or [] if m.get("doc")), None)
    if doc:
        ex.append({"title": "The plain explanation", "href": f"/en/{doc}/", "note": "Questions and answers, in plain words", "findings": []})
    ctx["explained"] = ex
    # money: the three numbers of the project card (spent, asked, funded), as words
    if row.get("mo") is not None:
        t = STR["en"]
        mo = row["mo"]
        ctx["money"] = {"spent": f'<a href="/en/finances/#fin-{E(slug)}">{eur(mo["s"])}</a>' if mo.get("s") is not None else E(t["notmeasured"]),
                        "asked": f'{eur(mo["a"][0])} to {eur(mo["a"][1])}' if mo.get("a") else E(t["notwritten"]),
                        "funded": f'{mo["f"]} {E(t["committed"])}' if mo.get("f") else E(t["none"])}
    # knowledge this project added; ideas it came from (the records that name this project, from the graphs the build wrote)
    def jl(n):
        try:
            return json.load(open(os.path.join(dist, "api", n), encoding="utf-8"))
        except (OSError, TypeError, ValueError):
            return {}
    ctx["topics"] = [{"title": x["title"], "url": f"/en/tree/{x['id']}/"} for x in jl("tree.json").get("topics") or [] if x.get("from_project") == slug]
    g = jl("graph-views.json")
    nodes = {n["id"]: n for n in g.get("nodes") or []}
    ctx["ideas"] = [{"title": nodes[a]["title"], "url": nodes[a]["url"]} for a, _, b in g.get("edges") or []
                    if b == slug and a in nodes and nodes[a].get("kind") == "idea" and nodes[a].get("url")]
    return ctx


def anchor(url, text):
    return f'<a href="{E(url)}">{E(text)}</a>'


def project_join_link(slug, title):
    from contribution_door import notes
    try:
        config = json.loads(notes.EDITOR.read_text(), object_pairs_hook=notes.join_requests.unique)
        if notes.join_requests.offered(config, slug):
            return anchor(notes.join_requests.PROJECT_ROUTE + "?project=" + slug, title)
    except (OSError, ValueError, AttributeError):
        pass
    return ""


def help_step(row, doors, ctx, nav, blind):
    """Offer one available action. A request for feedback does not open intake."""
    slug = row.get("s")
    if blind:
        return ""
    if slug == "osos" and 'id="ways-to-help"' in nav:
        return anchor("#ways-to-help", "Ways to help")
    join = project_join_link(slug, STR["en"]["tasks"])
    if join:
        return join
    if row.get("ask"):
        target = "#help" if ctx else (row.get("paper") or {}).get("url")
        return anchor(target, row["ask"]) if target else E(row["ask"])
    check = next((n for n in row["n"] if n["k"] == "check" and n.get("items")), None)
    if check:
        task = "Check " + check["items"][0]
        return anchor(doors["read"], task) if "read" in doors else E(task)
    if any(n["k"] == "funding" for n in row["n"]) and "read" in doors:
        return anchor(doors["read"], "Review the proposal for funding")
    if row.get("paper"):
        return anchor(row["paper"]["url"], "Check the evidence in the paper")
    if "read" in doors:
        return anchor(doors["read"], "Check whether the explanation answers the question")
    if nav:
        return anchor(row["u"] + "work/", "See what needs doing")
    return ""


def overview(row, e, ctx=None, nav=""):
    """The same public summary precedes every story, study or project package."""
    t = STR["en"]
    blind = e.get("blind")
    doors = {d["id"]: d["url"] for d in e["doors"] if d["state"] == "ok"}
    def field(key, body):
        if not body:
            return ""
        return f'<div class="summary-{key}"><dt>{E(t[key])}</dt><dd>{body}</dd></div>'
    people = []
    if not blind:
        for w in e.get("who") or []:
            if w.get("name") and not credit_labels.is_test(w):
                name = anchor(f'/en/people/{w["id"]}/', w["name"]) if w.get("id") else E(w["name"])
                people.append(name + (f' ({E(w["role"])})' if w.get("role") else ""))
    credits = E(t["blind"]) if blind else " · ".join(people)
    repo = []
    if not blind and row["src"]:
        repo.append(anchor(row["src"], t["source"]))
        if row.get("history") or doors.get("history"):
            repo.append(anchor(row.get("history") or doors["history"], t["history"]))
    paper = row.get("paper") if not blind else None
    papers = anchor(paper["url"], t["read_paper"]) if paper else ""
    if paper:
        papers += " · " + anchor(paper["url"] + "#research-questions", t["questions"])
    problems = "".join(anchor(x["url"], x["title"]) for x in row["problems"])
    step = help_step(row, doors, ctx, nav, blind)
    status = row.get("study_status") or row["st"]
    last = e.get("last") if not blind else None
    date = " · " + anchor(last["url"], t["last"] + " " + last["date"]) if last else ""
    actions = []
    if ctx:
        actions.append(anchor("#answer", t["findings"]))
        if ctx.get("watch"):
            actions.append(anchor(ctx["watch"], t["watch"]))
    if doors.get("case"):
        actions.append(anchor(doors["case"], t["story"]))
    b = [f'<p class="crumb">{anchor("/en/projects/", t["back"])}</p>',
         '<header class="project-summary">',
         f'<p class="project-type">{E(t[row["f"] or "kind_none"])} · {E(t["draft"])}</p>',
         f'<h1>{E(e["title"])}</h1>' + nav,
         f'<p class="project-question">{E(row["q"])}</p>' if row["q"] else "",
         '<dl class="ds">', field("status", E(status) + date), field("people", credits),
         field("help", step), field("papers", papers), field("problems", problems),
         field("repo", " · ".join(repo)), '</dl>',
         '<p class="project-actions">' + " ".join(actions) + '</p>' if actions else ""]
    return "\n".join(b + ['</header>'])


def home_body(slug, e, all_, dist=None, row=None, nav=""):
    if row is None:
        row = next(r for r in build_rows(dist, all_)[0] if r["k"] == "project" and r["s"] == slug)
    st = study.load(slug)
    ctx = study_context(slug, e, dist, row) if st is not None else None
    panel = ''
    if not e.get("blind"):
        from say import record_pages
        parts, panel = record_pages.released(f"/en/projects/{slug}/", "project", lambda word: E(STR["en"].get(word, word)))
        if parts:
            e = dict(e, title=parts["title"], goal=parts["body"])
            row = dict(row, q=parts["summary"], ask=parts["needs"])
            if st is not None:
                panel += '<p dir="auto">' + E(parts["body"]) + '</p>'
    b = [overview(row, e, ctx, nav) + panel]
    if not e.get('blind'):
        from say import record_links
        b[0] += record_links.more(f"/en/projects/{slug}/", lambda word: E(STR["en"].get(word, word)))
    if st is not None:
        return b[0] + study_html.page(slug, e, all_, dist, st, ctx)
    sw = (yaml.safe_load(open(os.path.join(ROOT, "site/map/views.yml"), encoding="utf-8")) or {}).get("source_words", {}).get("en", {})
    if e.get("goal"):
        b.append(f'<p class="goal">{E(e["goal"])}</p>')
    rd = next((d for d in e["doors"] if d["id"] == "read" and d["state"] == "ok"), None)
    story = project_story.render(slug, dist)
    btn = rd and not story
    if btn and f'href="{E(rd["url"])}"' not in b[0]:
        b.append(f'<p class="lad-open"><a class="lad-btn" href="{E(rd["url"])}">Read the plain explanation \u203a</a></p>')
    if story:   # the page itself is the plain explanation: the idea, the story, then the depth behind it (no step printed twice)
        b.append("<!-- ladder idea nogo --><!-- /ladder -->" + story + "<!-- ladder paper technical --><!-- /ladder -->")
    else:
        b.append("<!-- ladder --><!-- /ladder -->")   # the depth ladder of this project's package, filled by tools/ladder.py
    b.append('<h2 id="doors" class="sr">More of this project</h2><ul class="doorlist">')
    shown = ladder.technical_door_ids(slug, e["doors"], dist)   # Code, History, Costs are in the technical record: one link each
    shown.update({"code", "history", "case", "write", "problems"})
    for d in e["doors"]:
        if d["state"] != "ok" or (btn and d is rd) or d["id"] in shown:   # the next-action button above is the Read door
            continue
        b.append(f'<li><a class="door" href="{E(d["url"])}" data-door="{d["id"]}"><span class="dn">{E(d["label"])}</span><span class="df">{E(d.get("fact", ""))}</span><span class="go" aria-hidden="true">›</span></a></li>')
    b.append("</ul>")
    b.append(f'<p class="aid2"><a href="/explore/#/map?focus={E(slug)}">See on the map</a></p>')
    b.append(f'<p class="aid2"><a href="/explore/#/r/{E(slug)}">{E(sw.get("connections", ""))}</a></p>')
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
    b.append('<div id="saybox"></div>')
    return "\n".join(b)


def farsi_fallback(dist, slug, title):
    """Keep translated homes and existing project-specific redirects intact."""
    page = dist / "fa/projects" / slug / "index.html"
    if not page.exists():
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(redirect_page("fa", f"/en/projects/{slug}/", title), encoding="utf-8")


def tabs(slug, source, history, active="", lang="en", dead_count=None, live=False):
    base = f"/en/projects/{slug}/"
    fa = lang == "fa"
    items = [
        ("overview", "نمای کلی" if fa else "Overview", f"/{lang}/projects/{slug}/"),
        ("work", "کارها" if fa else "Work", base + "work/"),
        ("plan", "برنامه" if fa else "Plan", base + "plan/"),
        ("issues", "مسئله‌ها" if fa else "Issues", base + "issues/"),
        ("source", "فایل‌ها" if fa else "Source", source),
        ("history", "تاریخچه" if fa else "History", history),
    ]
    nav = paper_tabs.render("پروژه" if fa else "Project", items, active or "overview")
    if dead_count is not None:
        nav = nav[:-len("</nav>")] + dead_ends.tab(slug, dead_count, lang, live) + "</nav>"
    return nav


def platform_farsi(dist, tpl, source, history, status, dead_count=None, live=False):
    """Keep the project shell and link to the existing English work views."""
    title = E(brand.name("fa"))
    body = f"""<p class="crumb"><a href="/fa/projects/">پروژه‌ها</a></p>
<header class="project-summary">
<p class="project-type">پیش‌نویس هوش مصنوعی · بخش‌های دیگر پروژه به انگلیسی است.</p>
<h1>{title}</h1>{tabs("osos", source, history, lang="fa", dead_count=dead_count, live=live)}{status}</header>
<a href="/en/projects/osos/" hreflang="en">شرح کامل پروژه به انگلیسی</a>"""
    page = (tpl.split("<footer", 1)[0].replace('lang="en" dir="ltr"', 'lang="fa" dir="rtl"')
            .replace('/en/projects/{{SLUG}}/', '/fa/projects/osos/')
            .replace("</head>", '<link rel="stylesheet" href="/assets/vazirmatn.css"></head>')
            .replace("BrandNameEn", title).replace("{{TITLE}}", "نمای کلی").replace("{{SLUG}}", "osos")
            .replace("{{DESC}}", "وضعیت پروژه و راه‌های همکاری").replace("{{BODY}}", body))
    folder = dist / "fa/projects/osos"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(page + "</body></html>", encoding="utf-8")


def paper_issues(slug, paper):
    """Only public questions go into the build. Reports and personal lists are live."""
    if not paper:
        return ""
    record = Path(ROOT) / "site/projects" / slug / "paper.yml"
    meta = yaml.safe_load(record.read_text()) if record.is_file() else {}
    from tools import board_sync
    if not board_sync.visible(meta):
        return ""
    questions = [q for q in meta.get("questions", []) if q.get("open") and board_sync.visible(q)]
    parts = []
    if questions:
        parts.append('<h2>Open questions</h2><ul>' + "".join(
            '<li>' + anchor(paper["url"] + "#research-questions", q["title"]) + '</li>'
            for q in questions) + '</ul>')
    # The unscoped reader-reports endpoint serves exactly one paper.
    from say.reader_reports import PAPER
    from paper_workspace import allowed_papers
    config = json.loads((Path(ROOT) / "editor/config.json").read_text())
    flags = config.get("features", {})
    if slug == PAPER and flags.get("reader_reports") is True:
        parts.append(f'<section class="pw-report-section"><h2>Errors</h2><div id="pw-reports" data-paper="{E(paper["url"])}" aria-live="polite"></div><p>' +
                     anchor(paper["url"] + "#paper-errors", "View reports on the paper") + '</p></section>')
    if flags.get("issue_lists") is True and slug in allowed_papers(cfg=config):
        parts.append('<section class="pw-private"><h2>Editor issues</h2>'
                     '<p>Only invited collaborators can see this list.</p>'
                     f'<button type="button" hidden data-paper-issues="{E(slug)}" aria-controls="pw-personal">Show my private list</button>'
                     '<div id="pw-personal" aria-live="polite"></div></section>')
    return "".join(parts)


def study_stages(slug):
    path = Path(ROOT) / "site/projects" / slug / "study/journey.yml"
    if not path.is_file():
        return ""
    from tools import board_sync
    journey = yaml.safe_load(path.read_text())
    if not board_sync.visible(journey):
        return ""
    stages = [step for step in journey["steps"] if board_sync.visible(step)]
    states = {"done": "Done", "now": "Now", "next": "Next"}
    items = []
    for stage in stages:
        label = states[stage["state"]]
        if stage.get("date"):
            label += " · " + str(stage["date"])
        items.append(f'<li><small>{E(label)}</small><strong>{E(stage["title"])}</strong></li>')
    return '<h2>Study stages</h2><ol class="pw-stages">' + "".join(items) + '</ol>'


def work_views(slug, row, catalog):
    """Build the same board, milestone axis and open lists for all public projects."""
    from build_hooks import roadmap
    board = roadmap.board
    rows = board.inventory(slug, catalog=catalog)
    export = board.export_path(slug)
    numbers = roadmap.issue_numbers(yaml.safe_load(export.read_text())) if export.exists() else {}
    dates = board.calendar(rows, slug)
    milestones = list(dict.fromkeys(r["milestone"] for r in rows))
    platform = slug == "osos"

    def card(r, numbers, group):
        kind = r.get("type", "task")
        if not platform and kind == "bug":
            kind = "error"
        meta = [r["milestone"], kind.title(), r["owner"].title()]
        if group != "status":
            meta.append(board.COLUMNS[r["status"]])
        if r.get("iteration"):
            meta.append(r["iteration"])
        if r.get("ai_draft"):
            meta.append("AI draft")
        link = ""
        if number := numbers.get(r["id"]):
            link = anchor(f'/git/osos/{slug}/issues/{number}', "Open in Forgejo")
        return (f'<li><details><summary>{E(r["title"])}</summary>'
                f'<p>{E(r["goal"])}</p><p>{E(r["why"])}</p>'
                f'<p><b>Done when</b> {E(r["done-when"])}</p>{link}</details>'
                f'<small>{E(" · ".join(meta))}</small></li>')

    def listing(items):
        return roadmap.listing(items, numbers, "issues", card)

    active = [r for r in rows if r["status"] != "done"]
    work = ['<h2>Work board</h2>']
    plan = [study_stages(slug), '<h2>Milestones</h2>']
    issues = ['<h2>Open issues</h2>']
    if rows:
        work.append(f'<p>{len(active)} open · {len(rows)-len(active)} done · '
                    '<a href="#iterations">Iterations</a></p>')
        work.append(roadmap.columns(rows, "status", board.COLUMNS, numbers, card))
        if any(dates[name] for name in milestones):
            plan.append('<p>Dates are estimates. Solid fill shows completed work.</p>')
        plan.append(roadmap.timeline(rows, dates, None if platform else milestones))
        for name in milestones:
            tasks = [r for r in rows if r["milestone"] == name]
            plan.append(f'<details><summary>{E(name)} · {len(tasks)}</summary>{listing(tasks)}</details>')
    else:
        work.append('<p>No work has been listed yet.</p>')
        plan.append('<p>No milestones have been scheduled yet.</p>')
    work.append('<h2 id="iterations">Iterations</h2>')
    weeks = sorted({r["iteration"] for r in rows if r.get("iteration")})
    for week in weeks:
        tasks = [r for r in rows if r.get("iteration") == week]
        start, end = [roadmap.short(dates[week][key]) for key in ("start", "due")]
        work.append(f'<details><summary>{week} · {start} – {end} · {len(tasks)}</summary>'
                    f'{listing(tasks)}</details>')
    if not weeks:
        work.append('<p>No weeks have been assigned yet.</p>')
    if not active:
        issues.append('<p>No open tasks on the board.</p>')
    errors = [r for r in active if r.get("type") in ("error", "bug")]
    other = [r for r in active if r.get("type") not in ("error", "bug")]
    if other:
        issues.append(listing(other))
    if errors:
        issues.append('<h3>Errors</h3>' + listing(errors))
    issues.append(paper_issues(slug, row.get("paper")))
    if platform:
        plan.append(anchor(roadmap.PLAN, "Explore the platform roadmap"))
        work.append(anchor(roadmap.BASE, "Filter all platform work"))
    if catalog[slug]["repo"] == "osos/" + slug:
        work.append(f'<p>{anchor("/git/osos/" + slug + "/projects", "Boards on Forgejo")}</p>')
        issues.append(f'<p>{anchor("/git/osos/" + slug + "/issues", "All issues on Forgejo")}</p>')
    return {"work": "".join(work), "plan": "".join(plan), "issues": "".join(issues)}


def project_work(dist, tpl, slug, entry, row, catalog, dead_count=None, live=False):
    from tools import board_sync
    if slug not in catalog or not board_sync.visible(entry):
        return ""
    source = row.get("src") or "/git/" + catalog[slug]["repo"]
    history = row.get("history") or source.replace("/src/branch/", "/commits/branch/")
    if history == source:
        history += "/commits/branch/main"
    row.update(src=source, history=history)
    title = E(entry["title"])
    if dead_count is None:
        dead_count = len(dead_ends.load(slug))
    for key, content in work_views(slug, row, catalog).items():
        body = (f'<p>{anchor("/en/projects/", "Projects")}</p><h1>{title}</h1>'
                + tabs(slug, source, history, key, dead_count=dead_count, live=live) + content)
        scripts = '<script src="/en/_app/project-issues.js"></script>' if key == "issues" and row.get("paper") else ""
        page = (tpl.replace('class="ph"', 'class="rm pw"')
                .replace('/projects/{{SLUG}}/', '/projects/{{SLUG}}/' + key + '/')
                .replace(' data-osos-home="{{SLUG}}"', '')
                .replace('<script src="/en/_app/say.js"></script>', scripts)
                .replace('<script src="/en/_app/project.js"></script>', '')
                .replace("{{TITLE}}", f"{key.title()} · {title}").replace("{{SLUG}}", slug)
                .replace("{{DESC}}", f"{key.title()} · {title}").replace("{{BODY}}", body))
        folder = dist / "en/projects" / slug / key
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "index.html").write_text(page, encoding="utf-8")
    nav = tabs(slug, source, history, dead_count=dead_count, live=live)
    if slug == "osos":
        from tools import status_page
        status = status_page.render()
        platform_farsi(dist, tpl, source, history, status["fa"], dead_count, live)
        nav += status["en"]
    return nav


def homes(dist):
    from tools import board_sync
    catalog = board_sync.public_projects()
    assets = Path(dist) / "en/_app"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "project-issues.js").write_text((Path(ROOT) / "shell/project-issues.js").read_text())
    doors = json.load(open(os.path.join(dist, "api/doors.json"), encoding="utf-8"))
    tpl = open(os.path.join(ROOT, "shell/project.html"), encoding="utf-8").read()
    rows = {r["s"]: r for r in build_rows(dist, doors["projects"])[0] if r["k"] == "project"}
    from say import record_pages, record_structure
    moved = record_structure.redirects("project")
    counts, live = dead_ends.build(Path(dist), doors["projects"], catalog, moved)
    if live:
        tpl = tpl.replace("</head>", '<script defer src="/en/_app/dead-ends.js"></script></head>')
    # A shell-only rebuild can reuse a previous staging tree. Drop obsolete
    # generated work pages if a project has moved or lost public access.
    for key in ("work", "plan", "issues"):
        for old in (Path(dist) / "en/projects").glob(f"*/{key}/index.html"):
            slug = old.parent.parent.name
            entry = doors["projects"].get(slug)
            if (slug in catalog and entry and board_sync.visible(entry)
                    and f"/en/projects/{slug}/" not in moved):
                continue
            if 'class="rm pw"' in old.read_text(encoding="utf-8"):
                old.unlink()
    n = 0
    for slug, e in doors["projects"].items():
        d = os.path.join(dist, "en/projects", slug)
        os.makedirs(d, exist_ok=True)
        url = f"/en/projects/{slug}/"
        if not e.get("blind"):
            farsi_fallback(Path(dist), slug, e["title"])
        if url in moved:
            if e.get("blind"):
                raise ValueError("Unavailable project.")
            (Path(d) / "index.html").write_text(redirect_page("en", moved[url], e["title"]))
            continue
        template = tpl
        if slug in catalog and board_sync.visible(e):
            template = tpl.replace("</head>", '<link rel="stylesheet" href="/en/_app/roadmap.css"></head>')
        nav = project_work(Path(dist), template, slug, e, rows[slug], catalog, counts.get(slug), live)
        template = template.replace("</head>", '<link rel="stylesheet" href="/en/_app/ds.css"></head>')
        body = home_body(slug, e, doors["projects"], dist, rows[slug], nav)
        body = re.sub(r'<p class="crumb">.*?</p>', lambda m: m[0] + part_of_html(slug, doors["projects"]),
                      body, count=1, flags=re.S)
        page = (template.replace("{{TITLE}}", E(e["title"])).replace("{{SLUG}}", E(slug))
                .replace("{{DESC}}", E((e.get("goal") or "")[:200])).replace("{{BODY}}", body))
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page)
        n += 1
    for key, entry in record_pages.catalogue().items():
        if entry["kind"] != "project" or not entry["versions"][0].get("parent"):
            continue
        url = entry["url"]
        if key in doors["projects"] or url != f"/en/projects/{key}/":
            raise ValueError("Split address unavailable.")
        parts, panel = record_pages.released(url, "project", lambda word: E(STR["en"].get(word, word)))
        title = E(parts["title"])
        body = f'<h1>{title}</h1>{panel}<p dir="auto">{E(parts["body"])}</p>'
        page = (tpl.replace("{{TITLE}}", title).replace("{{SLUG}}", key)
                .replace("{{DESC}}", E(parts["body"][:200])).replace("{{BODY}}", body))
        d = Path(dist) / url.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(redirect_page("en", moved[url], title) if url in moved else page)
    print("project homes:", n)


# ---- the finder: /en/projects/ (docs/PLAN-2026-12-11-PROJECTS.md). Rows are data; the page names kinds, never instances.
PARTS = 24       # parts shown in a parent card (the group rule), then a link to the project's page


def state_of(graph_status, has_proposal, items, funded):
    """derived, never guessed: Idea, Proposal, In progress (active), In delivery (k of n approved), Ready to check, Changes requested, Done, Paused"""
    n = len(items)
    k = sum(1 for i in items if i["status"] == "approved")
    if graph_status == "paused":
        return "Paused"
    if k == n and graph_status == "done":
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


def needs_of(state, items, consultation_open, funding=None):
    out = []
    ready = sum(1 for i in items if i["status"] == "ready")
    back = sum(1 for i in items if i["status"] == "sent_back")
    def titles(status):
        return [i["title"] for i in items if i["status"] == status and i.get("title")]
    if ready:
        out.append({"k": "check", "t": f"{ready} ready to test", "items": titles("ready")})
    if back:
        out.append({"k": "check", "t": f"{back} " + ("change requested" if back == 1 else "changes requested"), "items": titles("sent_back")})
    # Preserve the legacy state-only API. Built projects supply explicit funding records.
    sought = state == "Proposal" if funding is None else any(
        f.get("state") == "sought" and f.get("what") == "money" for f in funding if isinstance(f, dict))
    if sought:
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
        with open(f, encoding="utf-8") as source:
            return (yaml.safe_load(source) or {}).get("projects") or {}
    except OSError:
        return {}


def view_file():
    try:
        return brand.expand(yaml.safe_load(open(os.path.join(ROOT, "site/map/projects-view.yml"), encoding="utf-8"))) or {}
    except OSError:
        return {}


def view_groups():
    """the groups of the Projects page from site/map/projects-view.yml: [{id, title, line, main, folded, parts: [(slug, tag dict or None)]}]"""
    out = []
    for gr in view_file().get("groups") or []:
        parts = [(x, None) if isinstance(x, str) else (x["project"], x.get("tag")) for x in gr.get("parts") or []]
        out.append({**gr, "parts": parts})
    return out


def main_of(slug, groups=None, nested=None):
    """(group, main slug) of a project that is a part of a group's main project (listed, or nested in it); None for a main project or an ungrouped one"""
    for gr in groups if groups is not None else view_groups():
        if slug != gr["main"] and (slug in [x for x, _ in gr["parts"]] or (nested or {}).get(slug) == gr["main"]):
            return gr
    return None


def part_of_html(slug, projects, lang="en"):
    """'Part of <main>' line for the page of a part (the words are in projects-view.yml)"""
    g = brand.expand(yaml.safe_load(open(os.path.join(ROOT, "site/map/graph.yml"), encoding="utf-8")))
    nested = {p["slug"]: p.get("nested_in") for p in g["projects"]}
    gr = main_of(slug, None, nested)
    if not gr or gr["main"] not in projects:
        return ""
    w = (view_file().get("words") or {}).get("part_of") or {}
    m = projects[gr["main"]]
    return f'<p class="partof pc-meta">{E(w.get(lang) or w.get("en") or "")} <a href="{E(m["home"])}">{E(m["title"])}</a></p>'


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


def people_of(dist):
    """{id of site/people/<id>.yml: (public name, Explorer profile link)} from the graph the Explorer's profile reads
    (DIST/api/graph-views.json, written by tools/ideas.py); empty when that file is not there yet"""
    try:
        g = json.load(open(os.path.join(dist, "api/graph-views.json"), encoding="utf-8"))
    except (OSError, TypeError, ValueError):
        return {}
    return {os.path.basename(n["file"])[:-4]: (n["title"], "/explore/#/people/" + n["id"].split("/", 1)[1])
            for n in g.get("nodes", []) if n.get("kind") == "person" and n.get("file")}


def who_of(people, door):
    """Use the first public, non-test credit for the project card."""
    if not door or door.get("blind"):
        return None, None
    w = next((p for p in door.get("who") or [] if not credit_labels.is_test(p) and p.get("name")), {})
    return people.get(w.get("id")) or (w.get("name"), None)


def by_line(r):
    """the person line: a name linked to the profile when the Explorer has one, else the plain name from the doors"""
    if r.get("by") and r.get("bu"):
        return f'<a href="{E(r["bu"])}">{E(r["by"])}</a>'
    return E(r["by"]) if r.get("by") else ""


def project_details(slug, view, problems, legacy, door, row, subjects=()):
    """Only real problem pages are problems. Keep requirements in the original records."""
    root = Path(ROOT) / "site/projects" / slug
    case = root / "case.yml"
    question = yaml.safe_load(case.read_text()).get("question") if case.is_file() else None
    row["q"] = question or (view.get("question") or {}).get("en")
    row["study_status"] = (view.get("study_status") or {}).get("en")
    row["ask"] = view.get("lead_needs")
    if row["ask"] and view.get("request") in NEEDS_KINDS:
        row["n"].append({"k": view["request"], "t": row["ask"], "study": True})
    # Proposal requirements and the study a problem came from have separate
    # meanings. Only show explicit project subjects with public problem pages.
    row["problems"] = [{"url": problem_link(ref), "title": d["title"]} for ref in subjects
                       if (d := problems.get(ref))]
    if door.get("blind"):
        row.pop("paper", None)
        row.pop("history", None)
        row.update(by=None, bu=None, src=None, d="")
        return
    record = root / "paper.yml"
    paper = yaml.safe_load(record.read_text()) if record.is_file() else legacy.get(slug)
    if paper:
        row["paper"] = {"url": paper.get("url", f"/en/papers/{slug}/"), "title": paper.get("title", row["t"])}
        if record.is_file() and row["src"] and row["src"].rstrip("/") == "/git/osos/osos":
            row["src"] = f"/git/osos/osos/src/branch/main/site/projects/{slug}"
            row["history"] = f"/git/osos/osos/commits/branch/main/site/projects/{slug}"


def build_rows(dist=None, doors=None):
    g = brand.expand(yaml.safe_load(open(os.path.join(ROOT, "site/map/graph.yml"), encoding="utf-8")))
    problems = {}
    for path in sorted((Path(ROOT) / "site/problems").glob("*.yml")):
        d = yaml.safe_load(path.read_text())
        problems["problem/" + d["id"]] = d
    legacy = brand.expand(yaml.safe_load((Path(ROOT) / "site/map/papers.yml").read_text()))
    if doors is None and dist and os.path.exists(os.path.join(dist, "api/doors.json")):
        doors = json.load(open(os.path.join(dist, "api/doors.json"), encoding="utf-8"))["projects"]
    doors = doors or {}
    people = people_of(dist) if dist else {}
    tops = top_topics(g.get("topics") or [])
    umbrella = {b for t in g.get("topics") or [] if t.get("level") == 1 for b in t.get("broader") or []
                if any(x["id"] == b and x.get("level") == 1 for x in g["topics"])}   # a level-1 topic that holds other level-1 topics
    ttitle = {t["id"]: t["title"] for t in g.get("topics") or []}
    ptitle = {ref: d["title"] for ref, d in problems.items()}
    subjects = {p["slug"]: dict.fromkeys(p.get("works_on", ())) for p in g["projects"]}
    for link in g.get("links", ()):
        if link["from"] in subjects and link["type"] in ("addresses", "works_on"):
            subjects[link["from"]][link["to"]] = None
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
                     "a": deliverables.record_title(first) if first else None, "ar": first, "m": meets, "ad": [a for a, _ in ans if a], "tp": tp,
                     "n": needs_of(st, items, bool((fm.get("consultation") or {}).get("open")), fm.get("funding") or []),
                     "ok": any(i["status"] == "approved" for i in items) or st == "Done",
                     "f": family_of(slug) if kind == "project" else None, "lead": bool((view.get(slug) or {}).get("lead")) and kind == "project",
                     "dl": [sum(1 for i in items if i["status"] == "approved"), len(items)],
                     "mo": ({"s": spent.get(slug), "a": euro_range([q.get("cost") for q in proposals_of(slug)]),
                             "f": sum(1 for f in fm.get("funding") or [] if (f or {}).get("state") in ("committed", "paid"))}
                            if kind == "project" else None),
                     "by": who_of(people, doors.get(slug))[0], "bu": who_of(people, doors.get(slug))[1],
                     "src": next((d.get("url") for d in (doors.get(slug) or {}).get("doors", []) if d["id"] == "code" and d["state"] == "ok"), None),
                     "g": cut(g_goal.get(slug, "")), "x": title.lower(), "y": " ".join([g_goal.get(slug, ""), " ".join(ttitle.get(t, t) for t in topics)]).lower()})
    g_goal = {p["slug"]: p.get("goal") or "" for p in g["projects"]}
    for p in g["projects"]:
        slug = p["slug"]
        pf = deliverables.proposal_file(slug)
        fm = deliverables.front_matter(pf) if os.path.exists(pf) else {}
        d = doors.get(slug) or {}
        make(slug, p["title"], p.get("status"), fm, deliverables.load(slug), d.get("home") or f"/en/projects/{slug}/",
             p.get("nested_in"), p.get("topics") or [], (d.get("last") or {}).get("date"), "project", os.path.exists(pf))
        row = rows[-1]
        project_details(slug, view.get(slug, {}), problems, legacy, d, row, subjects[slug])
        row["y"] += " " + " ".join([row["q"] or "", *(x["title"] for x in row["problems"])]).lower()
    for p in g.get("proposals") or []:
        slug = p["slug"]
        pg = os.path.join(ROOT, "site", p.get("page") or "")
        fm = deliverables.front_matter(pg)
        g_goal[slug] = p.get("summary") or ""
        make(slug, p["title"], p.get("status"), fm, [], "/en/" + os.path.splitext(os.path.basename(p["page"]))[0] + "/",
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
    st = study.load(r["s"])
    labels = v.get("lead_steps") or []
    def short_step(x):
        return {"t": x.get(lang, x["t"]), "state": x["state"]}
    steps = [short_step(x) for x in labels]
    if st is not None and st.get("journey"):   # the journey is data (study/journey.yml): the first step, the current one and the last (three at most)
        js = st["journey"]["steps"]
        pick = [js[0], next((x for x in js if x["state"] == "now"), js[0]), js[-1]]
        # A pending review label must retire when the recorded step moves on.
        by_state = {(x["step"], x["state"]): short_step(x) for x in labels if "step" in x}
        steps = [by_state.get((x.get("id"), x["state"]), {"t": x["title"], "state": x["state"]})
                 for i, x in enumerate(pick) if x not in pick[:i]]
    card = {"slug": r["s"], "url": r["u"], "title": q or r["t"], "line": v.get("lead_line"), "state": r["st"],
            "figure": ({"url": f"/en/projects/{r['s']}/figures/{fig['file']}", **{k: fig.get(k) for k in ("alt", "caption", "source")}} if fig.get("file") else None),
            "data": v.get("lead_data"), "open": v.get("lead_open"), "needs": v.get("lead_needs"), "watch": v.get("lead_watch"),
            "steps": steps, "by": r["by"], "bu": r.get("bu"), "src": r["src"]}
    if lang == "fa" and v.get("lead_fa"):
        words = v["lead_fa"]
        for obj, keys in [(card, ("line", "data", "open", "needs")),
                          (card["figure"], ("alt", "caption", "source"))]:
            if obj:
                for key in keys:
                    obj[key] = words.get(obj[key], obj[key])
        if card["watch"]:
            watch = card["watch"]
            card["watch"] = {**watch, "label": words.get(watch["label"], watch["label"])}
        card["steps"] = [{**step, "t": words.get(step["t"], step["t"])} for step in steps]
    return card


# ---- the page (design 3.2, 3.3): lead card, switch, chips, cards in groups. Plain HTML; pages for each switch/chip combination are
# written beside it (view/<group>-<needs>/), so every link works without JavaScript; the script swaps them in place and keeps ?group=&needs=.
CAP = 24           # the group rule of docs/UX-DESIGN.md: a group shows up to 24 cards, above that it splits by state
GROUPS = ("kind", "problem")
NEEDS_KINDS = ("funding", "check", "view")
STEP_OF = {"Idea": 0, "Proposal": 1, "In progress": 2, "In delivery": 2, "Ready to check": 3, "Changes requested": 3, "Done": 4}
STATE_KEY = {"Idea": "idea", "Proposal": "proposal", "In progress": "progress", "In delivery": "progress", "Ready to check": "check",
             "Changes requested": "changes", "Done": "done", "Paused": "paused"}

STR = {
 "en": {"title": "Research projects", "tag": "Research done in the open, and the platform it is done on.", "find": "Find a project", "ph": "A name or a topic",
        "case": "Case study", "bykind": "Project type", "byproblem": "Problem", "needs": "Requests",
        "tasks": "Tasks and people · Ask to join", "back": "All projects", "draft": "AI draft, not reviewed", "no_question": "No question recorded yet",
        "status": "Status", "people": "People", "repo": "Repository", "papers": "Papers", "problems": "Problems",
        "help": "Help needed", "files": "Browse files", "history": "History", "questions": "Questions",
        "blind": "Hidden during blind review", "no_paper": "No paper listed", "no_people": "No public credits yet",
        "no_problem": "No problem linked", "no_help": "No current request", "feedback": "Feedback on the proposal",
        "closed": "Messages are unavailable here.",
        "findings": "Read the findings", "watch": "Watch the video", "story": "Read the story", "group": "Group by", "all": "All",
        "n_funding": "Funding", "n_check": "Checking", "n_view": "Feedback",
        "examples": "Requests can cover hosting costs, checking a source or suggesting a clearer example.",
        "read_paper": "Read paper", "no_matches": "No project has this request. Choose All to clear the filter.",
        "research": "Research", "platform": f"Building {brand.EN}", "noprob": "Problem not written yet", "kind_none": "Other",
        "answers": "Answers:", "spent": "Spent", "asked": "Asked", "funded": "Funded", "none": "none", "notwritten": "not written",
        "notmeasured": "not measured yet", "committed": "committed", "estimate": "estimate", "parts1": "1 part", "parts": "{n} parts",
        "allparts": "All parts on the project’s page ›", "open": "Open the project ›", "source": "Source", "norepo": "No repository yet",
        "approved": "{k} of {n} approved", "last": "Last change", "more": "More detail", "simple": "Simple", "start": "Start a project",
        "idea": "Have an idea?", "foot": "Made from the project records. AI draft, not reviewed by a person.",
        "dataprivate": "", "fig": "Figure", "stateof": "State", "empty": "Nothing matches yet.", "results": "Projects found", "andmore": "And {n} more: type in the search field to find them.",
        "st_idea": "Idea", "st_proposal": "Proposal", "st_progress": "In progress", "st_check": "Ready to check", "st_done": "Done", "st_paused": "Paused", "st_changes": "Changes requested",
        "step_idea": "Idea", "step_proposal": "Proposal", "step_progress": "In progress", "step_check": "Check", "step_done": "Done",
        "journey": "Where it is", "note": ""},
 "fa": {"title": "پروژه‌ها", "tag": "پژوهش باز، و پلتفرمی که روی آن انجام می‌شود.",
        "find": "جستجوی پروژه", "ph": "یک نام یا موضوع",
        "case": "مطالعهٔ موردی", "bykind": "بر اساس نوع", "byproblem": "بر اساس مسئله",
        "needs": "نیاز دارد:", "all": "همه",
        "n_funding": "بودجه", "n_check": "یک نفر برای بررسی", "n_view": "نظر شما",
        "research": "پژوهش", "platform": f"ساختن {brand.FA}", "noprob": "مسئله هنوز نوشته نشده", "kind_none": "دیگر",
        "answers": "پاسخ به:", "spent": "هزینه‌شده", "asked": "خواسته‌شده", "funded": "تأمین‌شده", "none": "هیچ", "notwritten": "نوشته نشده",
        "notmeasured": "هنوز اندازه‌گیری نشده", "committed": "تعهدشده", "estimate": "برآورد", "parts1": "۱ بخش", "parts": "{n} بخش",
        "allparts": "همهٔ بخش‌ها در صفحهٔ پروژه ›", "open": "باز کردن پروژه ›", "source": "منبع", "norepo": "هنوز مخزنی نیست",
        "approved": "{k} از {n} تأییدشده", "last": "آخرین تغییر", "more": "جزئیات بیشتر", "simple": "ساده", "start": "شروع یک پروژه",
        "idea": "ایده‌ای دارید؟", "foot": "از رکوردهای پروژه ساخته شده؛ پیش‌نویس هوش مصنوعی است و هنوز کسی آن را بررسی نکرده.",
        "dataprivate": "", "fig": "نمودار", "stateof": "وضعیت", "empty": "هیچ موردی پیدا نشد.", "results": "پروژه‌های پیداشده", "andmore": "{n} مورد دیگر: در نوار جستجو بنویسید.",
        "st_idea": "ایده", "st_proposal": "پیشنهاد", "st_progress": "در حال انجام", "st_check": "بررسی", "st_done": "انجام‌شده", "st_paused": "متوقف", "st_changes": "تغییر خواسته شده",
        "step_idea": "ایده", "step_proposal": "پیشنهاد", "step_progress": "در حال انجام", "step_check": "بررسی", "step_done": "انجام",
        "journey": "کجا ایستاده",
        "note": "این صفحه هنوز کاملاً ترجمه نشده: نام و توضیح پروژه‌ها انگلیسی است. ترجمهٔ هوش مصنوعی، بررسی‌نشده."},
}
STEPS = ("idea", "proposal", "progress", "check", "done")


def step_of(state):
    return STEP_OF.get(next((k for k in STEP_OF if state.startswith(k)), ""), 0)


def state_key(state):
    return STATE_KEY.get(next((k for k in STATE_KEY if state.startswith(k)), "Idea"), "idea")


def track_html(state, t):
    """the five-step track (ticket P2): marks are characters; the state is named once, in words, after the marks. Paused greys the marks.
    The marks carry no text, so the word is in the page once; a screen reader gets the same word from the group's label. Mirrors under dir=rtl"""
    paused = state.startswith("Paused")
    now = step_of(state) if not paused else 2
    done_all = state.startswith("Done")
    lis = "".join(f'<li class="{"done" if (i < now or done_all) else "now" if i == now else ""}"></li>' for i, k in enumerate(STEPS))
    word = t["st_paused"] if paused else t["st_done"] if done_all else t["step_" + STEPS[now]]
    if t is STR["en"] and state_key(state) in ("check", "changes"):
        word = t["st_" + state_key(state)]
    return (f'<div class="pc-st" role="img" aria-label="{E(t["stateof"])}: {E(word)}"><ol class="trk{" paused" if paused else ""}" aria-hidden="true">{lis}</ol>'
            f'<span class="pc-sw" aria-hidden="true">{E(word)}</span></div>')


def cut(text, n=140):
    text = " ".join((text or "").split())
    if len(text) <= n:
        return text
    return text[:n].rsplit(" ", 1)[0].rstrip(",;:. ") + "…"


def eur(x):
    return "€" + (format(round(x), ",") if x >= 1 else "0")


def money_line(r, t, slug_ledger=True):
    m = r["mo"] or {}
    sp = m.get("s")
    spent = (f'<a href="/en/finances/#fin-{E(r["s"])}">{eur(sp)}</a>' if sp is not None else E(t["notmeasured"]))
    a = m.get("a")
    asked = (f'{eur(a[0])} – {eur(a[1])} ({E(t["estimate"])})' if a else E(t["notwritten"]))
    fu = f'{m.get("f")} {E(t["committed"])}' if m.get("f") else E(t["none"])
    return f'{E(t["spent"])} {spent} · {E(t["asked"])}: {asked} · {E(t["funded"])}: {fu}'


def card_html(r, t, kids=(), kind_label=False, goals=None, folded=None):
    """one project card (design 3.3). Simple shows title, sentence, track, needs, parts; More detail (class pdetail) adds the rest."""
    h = [f'<li class="pcard" data-x="{E(r["x"] + " " + (r.get("g") or "").lower())}" data-n="{" ".join(sorted({n["k"] for n in r["n"]}))}">']
    if (kind_label or (t is STR["en"] and "q" in r)) and r["f"]:
        h.append(f'<span class="pc-kind">{E(t[r["f"]])}</span>')
    h.append(f'<h3 class="pc-t"><a href="{E(r["u"])}">{E(r["t"])}</a></h3>')
    english = t is STR["en"] and "q" in r
    line = (r.get("q") if english else None) or r.get("g")
    if line:
        h.append(f'<p class="pc-one">{E(line)}</p>')
    if english and r.get("study_status"):
        h.append(f'<p class="pc-one"><b>{E(r["study_status"])}</b></p>')
    else:
        h.append(track_html(r["st"], t))
    if english and r.get("ask"):
        h.append(f'<p class="pc-meta"><b>{E(t["help"])}</b> {E(r["ask"])}</p>')
    requests = [n for n in r["n"] if not n.get("study")]
    if requests:
        names = []
        for n in requests:
            nm = t.get("n_" + n["k"]) if n["k"] in NEEDS_KINDS else None
            names.append(E(n["t"] if n["k"] == "check" and n["t"][0].isdigit() and t is STR["en"] else (nm or n["t"])))
        h.append(f'<p class="pc-meta"><b>{E(t["needs"])}</b> {", ".join(dict.fromkeys(names))}</p>')
    if english:
        for x in r["problems"]:
            h.append(f'<p class="pc-meta pdetail">{E(t["byproblem"])} · <a class="pc-ans" href="{E(x["url"])}">{E(x["title"])}</a></p>')
        if r.get("paper"):
            h.append(f'<p class="pc-meta pc-in">{anchor(r["paper"]["url"], t["read_paper"])}</p>')
    elif r["a"]:
        pl = problem_link(r["ar"])
        h.append(f'<p class="pc-meta pdetail">{E(t["answers"])} ' + (f'<a class="pc-ans" href="{E(pl)}">{E(r["a"])}</a>' if pl else E(r["a"])) + "</p>")
    else:
        h.append(f'<p class="pc-meta pdetail">{E(t["noprob"])}</p>')
    h.append(f'<p class="pc-meta pdetail">{money_line(r, t)}</p>')
    if kids:
        n = len(kids)
        h.append(f'<details class="pc-parts"><summary>{E(folded.format(n=n) if folded else t["parts1"] if n == 1 else t["parts"].format(n=n))}</summary><ul class="pc-kids">'
                 + "".join(f'<li class="pcard pcard-s"><h4 class="pc-t"><a href="{E(k["u"])}">{E(k["t"])}</a></h4>'
                           f'<span class="pc-meta">{E(t["st_" + state_key(k["st"])])}</span></li>' for k in kids[:PARTS])
                 + (f'<li class="pc-all"><a href="{E(r["u"])}">{E(t["allparts"])}</a></li>' if n > PARTS else "") + "</ul></details>")
    foot = []
    det = []
    if r["d"]:
        det.append(f'{E(t["last"])} {E(r["d"])}')
    if r["dl"][1]:
        det.append(E(t["approved"].format(k=r["dl"][0], n=r["dl"][1])))
    foot.append(f'<span class="pdetail">{" · ".join(det)}</span>')
    who = (by_line(r) + " · ") if r.get("by") else ""
    foot.append(f'<span class="pc-in">{who}' + (f'<a href="{E(r["src"])}">{E(t["source"])}</a>' if r.get("src") else f'<span>{E(t["norepo"])}</span>') + "</span>")
    h.append('<div class="pc-foot">' + "".join(foot) + "</div></li>")
    return "".join(h)


def vurl(lang, group, needs):
    if lang == "fa" and (group, needs) == ("kind", ""):
        return "/fa/projects/"
    return f"/{lang}/projects/view/{group}-{needs or 'all'}/"


def problem_link(ref):
    kind, _, rid = (ref or "").partition("/")
    return f"/en/problems/{rid}/" if kind == "problem" else None


def group_blocks(top, kids, t, group, ptitle, lead=None):
    """[(heading html, [cards])] for the chosen grouping. A group over CAP splits by state; each part shows CAP cards."""
    def cards(rs, label):
        return [f'<li>{lead_html(lead, t, "en")}</li>' if lead and r["s"] == lead["slug"] and r.get("featured")
                else card_html(r, t, kids.get(r["s"], []), kind_label=label) for r in rs]
    blocks = []
    if group == "kind":
        for fam in FAMILIES:
            rs = [r for r in top if r["f"] == fam]
            if rs:
                blocks.append((E(t[fam]), rs, False))
        rest = [r for r in top if r["f"] not in FAMILIES]
        if rest:
            blocks.append((E(t["kind_none"]), rest, False))
    else:
        order = {}
        for r in top:
            if t is STR["en"]:
                links = r.get("problems")
                if links is None:  # older rows
                    url = problem_link(r.get("ar"))
                    title = ptitle.get(r.get("ar")) or r.get("a")
                    links = [dict(url=url, title=title)] if url and title else []
                for i, x in enumerate(links):
                    order.setdefault(anchor(x["url"], x["title"]), []).append(dict(r, featured=i == 0))
                if not links:
                    order.setdefault("", []).append(r)
            else:
                ref = r["ar"]
                url = problem_link(ref)
                title = ptitle.get(ref) or r.get("a") or ""
                order.setdefault(anchor(url, title) if url else E(title), []).append(r)
        for hd in sorted((k for k in order if k), key=lambda k: (-len(order[k]), k)):
            blocks.append((hd, order[hd], True))
        if "" in order:
            label = t["no_problem"] if t is STR["en"] and any("problems" in r for r in top) else t["noprob"]
            blocks.append((E(label), order[""], True))
    out = []
    for hd, rs, lab in blocks:
        if len(rs) <= CAP:
            out.append((hd, cards(rs, lab), 0))
            continue
        by = {}
        for r in rs:
            by.setdefault(state_key(r["st"]), []).append(r)
        for k in ("progress", "check", "changes", "proposal", "idea", "paused", "done"):
            sub = by.get(k) or []
            if sub:
                sub.sort(key=lambda r: (r["d"], r["t"]), reverse=True)
                out.append((f'{hd} · {E(t["st_" + k])}', cards(sub[:CAP], lab), max(0, len(sub) - CAP)))
    return out


def part_row(r, t, tag=None):
    """a part of a group: one compact row (name, one line, tag, status, link); a proposal has the same row"""
    line = (r.get("q") if t is STR["en"] else None) or cut(r.get("g"), 110)
    return (f'<li class="prow"><span class="pr-h"><a class="pr-t" href="{E(r["u"])}">{E(r["t"])}</a>'
            + (f'<span class="pr-tag">{E(tag)}</span>' if tag else "") + "</span>"
            + f'<span class="pr-st">{E(t["st_" + state_key(r["st"])])}</span>'
            + (f'<span class="pr-one">{E(line)}</span>' if line else "") + "</li>")


def project_groups(top, proj, kids, rows, t, lang, lead, needs):
    """(html of the topic groups, slugs they hold): one section per group of projects-view.yml, main card first, its parts as rows.
    A group whose main project is not in the rows is skipped; a main that does not have the chosen need is skipped unless a part has it."""
    by = {r["s"]: r for r in rows}
    out, used = [], set()
    for gr in view_groups():
        main = by.get(gr["main"])
        if not main or main["k"] != "project":
            continue
        members = [(by[x], tag) for x, tag in gr["parts"] if x in by]
        used |= {gr["main"]} | {r["s"] for r, _ in members}
        listed = {r["s"] for r, _ in members}
        folded = [k for k in kids.get(gr["main"], []) if k["s"] not in listed]
        used |= {k["s"] for k in folded}
        def matches(r):
            return not needs or any(n["k"] == needs for n in r["n"])
        if lang == "en" and needs:
            members = [(r, tag) for r, tag in members if r["k"] == "project" and matches(r)]
            members += [(r, None) for r in folded if matches(r)]
            folded = []
        if not matches(main) and not any(matches(r) for r, _ in members):
            continue
        tr = lambda d: (d or {}).get(lang) or (d or {}).get("en") or ""
        level = "h3" if lang == "en" else "h2"
        head = f'<{level} id="pg-{E(gr["id"])}">{E(tr(gr["title"]))}</{level}><p class="pc-one pg-line">{E(tr(gr["line"]))}</p>'
        card = ""
        if lang != "en" or matches(main):
            if lead and lead["slug"] == gr["main"]:
                card = lead_html(lead, t, lang)
            else:
                body = card_html(main, t, folded, folded=tr(gr.get("folded")) or None)
                card = f'<ul class="pgrid pg-main">{body}</ul>'
        plist = (f'<ul class="pg-parts" aria-label="{E(tr((view_file().get("words") or {}).get("parts")))}">'
                 + "".join(part_row(r, t, tr(tag) if tag else None) for r, tag in members) + "</ul>") if members else ""
        out.append((gr, f'<section class="pgrp pgroup" aria-labelledby="pg-{E(gr["id"])}">{head}{card}{plist}</section>'))
    # the group of the lead project comes first: the lead leads the page
    out.sort(key=lambda x: 0 if (lead and lead["slug"] == x[0]["main"]) else 1)
    if lang == "en":
        groups = []
        for family in FAMILIES:
            html = "".join(h for gr, h in out if by[gr["main"]]["f"] == family)
            if html:
                groups.append(f'<section class="pj-family"><h2>{E(t[family])}</h2>{html}</section>')
        return "".join(groups), used
    return "".join(h for _, h in out), used


def lead_html(lead, t, lang):
    if not lead:
        return ""
    steps = "".join(f'<li class="{E(s.get("state") or "next")}"><span>{E(s["t"])}</span></li>' for s in lead["steps"])
    fig = lead["figure"]
    figure = (f'<figure class="pl-fig"><img src="{E(fig["url"])}" alt="{E(fig["alt"] or "")}" loading="lazy">'
              f'<figcaption>{E(fig["caption"] or "")} <span>{E(fig["source"] or "")}</span></figcaption></figure>') if fig else ""
    watch = lead.get("watch")
    return (f'<section class="plead" aria-labelledby="pl-h"><p class="pc-kind">{E(t["case"])}' + (f' · {E(lead["line"])}' if lead.get("line") else "") + '</p>'
            f'<h2 id="pl-h"><a href="{E(lead["url"])}">{E(lead["title"])}</a></h2>'
            f'<ol class="pl-steps" aria-label="{E(t["journey"])}">{steps}</ol>{figure}'
            f'<p class="pl-data">{E(lead["data"] or "")} {E(lead["open"] or "")}</p>'
            + (f'<p class="pc-meta"><b>{E(t["needs"])}</b> {E(lead["needs"])}</p>' if lead.get("needs") else "")
            + '<p class="pl-btns">' + (f'<a class="pbtn" href="{E(watch["url"])}">▶ {E(watch["label"])}</a>' if watch else "")
            + (f'<a class="pbtn" href="{E(lead["paper"]["url"])}">{E(t["read_paper"])}</a>' if lead.get("paper") else "")
            + f'<a class="pbtn pbtn-main" href="{E(lead["url"])}">{E(t["open"])}</a></p>'
            + f'<p class="pc-meta pl-by">{by_line(lead)}' + (f' · <a href="{E(lead["src"])}">{E(t["source"])}</a>' if lead.get("src") else "") + '</p></section>')


def index_page(rows, lead=None, group="kind", needs="", lang="en", ptitle=None):
    t = STR[lang]
    ptitle = ptitle or {}
    proj = [r for r in rows if r["k"] == "project"]
    if lang == "en" and lead:
        r = next((r for r in proj if r["s"] == lead["slug"]), {})
        lead = dict(lead, paper=r.get("paper"))
    kids = {}
    for r in proj:
        if r["p"]:
            kids.setdefault(r["p"], []).append(r)
    for v in kids.values():
        v.sort(key=lambda x: x["t"])
    top = [r for r in proj if not r["p"] and not r["lead"]]
    if group == "problem" and lang == "en":
        top = list(proj)
        kids = {}
    if needs:
        top = [r for r in top if any(n["k"] == needs for n in r["n"])]
    top.sort(key=lambda r: (r["d"], r["t"]), reverse=True)
    lead_top = ""
    topic_groups = ""
    if group == "kind":   # the default view: the groups of projects-view.yml (a main project, its parts); any project in no group follows in its kind
        topic_groups, used = project_groups(top, proj, kids, rows, t, lang, lead, needs)
        top = [r for r in top if r["s"] not in used]
    elif lang != "en":
        lead_top = lead_html(lead, t, lang)
    blocks = topic_groups + "".join(f'<section class="pgrp"><h2>{hd}</h2><ul class="pgrid">{"".join(cs)}</ul>'
                     + (f'<p class="pc-meta">{E(t["andmore"].format(n=more))}</p>' if more else "") + "</section>" for hd, cs, more in group_blocks(top, kids, t, group, ptitle, lead if lang == "en" and group == "problem" else None))
    if not blocks and not lead_top:
        empty = t.get("no_matches", t["empty"]) if needs else t["empty"]
        blocks = f'<p class="pc-meta">{E(empty)}</p>'
    sw = "".join(f'<a class="pchip2" href="{vurl(lang, g, needs)}" data-g="{g}" data-n="{needs}"' + (' aria-current="true"' if g == group else "") + f'>{E(t["by" + g])}</a>' for g in GROUPS)
    ch = (f'<a class="pchip2" href="{vurl(lang, group, "")}" data-g="{group}" data-n=""' + (' aria-current="true"' if not needs else "") + f'>{E(t["all"])}</a>'
          + "".join(f'<a class="pchip2" href="{vurl(lang, group, k)}" data-g="{group}" data-n="{k}"' + (' aria-current="true"' if needs == k else "") + f'>{E(t["n_" + k])}</a>' for k in NEEDS_KINDS))
    label = f'<span class="pc-meta">{E(t["group"])}</span>' if t.get("group") else ""
    rtl = ' dir="rtl"' if lang == "fa" else ' dir="ltr"'
    note = f'<p class="pc-meta pj-note" lang="fa">{E(t["note"])}</p>' if t["note"] else ""
    alt = {"en": "fa", "fa": "en"}[lang]
    return f"""<!DOCTYPE html>
<html lang="{lang}"{rtl}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(t["title"])} · {E(brand.name(lang))}</title>
<meta name="description" content="{E(t["tag"])}">
<link rel="alternate" hreflang="{alt}" href="/{alt}/projects/">
<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/pcards.css">
<link rel="stylesheet" href="/en/_app/projects.css">
<script>(function(){{try{{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}}catch(e){{}}document.documentElement.className+=' js';}})();</script>
</head>
<body class="projhome pjfind">
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="ph pj pcx" id="main" data-lang="{lang}" data-rows="/api/projects-rows.json" data-group="{group}" data-needs="{needs}">
<div class="pj-head"><div><h1>{E(t["title"])}</h1>
<p class="lead">{E(t["tag"])}</p></div>
<form class="needjs pfind" role="search" onsubmit="return false"><label for="pj-q">{E(t["find"])}</label>
<input id="pj-q" type="search" name="q" autocomplete="off" enterkeyhint="search" placeholder="{E(t["ph"])}"></form></div>
{note}
<div id="pj-body">
<div class="pj-ctl"><div class="pj-sw" role="group" aria-label="{E(t.get('group', t['title']))}">{label}{sw}</div><div class="pj-chips" role="group" aria-label="{E(t["needs"])}"><span class="pc-meta">{E(t["needs"])}</span>{ch}</div>
<button type="button" class="needjs pchip2" id="pj-detail" data-more="{E(t["more"])}" data-simple="{E(t["simple"])}">{E(t["more"])}</button></div>
{f'<p class="pj-examples">{E(t["examples"])}</p>' if t.get("examples") else ""}
<div id="pj-groups" aria-live="polite">{lead_top}{blocks}</div>
</div>
<div id="pj-found" aria-live="polite" hidden><h2>{E(t["results"])}</h2><ul class="pgrid" id="pj-found-list"></ul><p class="pc-meta" id="pj-empty" hidden>{E(t["empty"])}</p></div>
<p class="pfoot"><a class="pbtn" href="/en/start-a-project/">+ {E(t["start"])}</a> {E(t["idea"])}<br>{E(t["foot"])}</p>
</main>
<script src="/en/_app/projects.js"></script>
</body>
</html>
"""


def index(dist):
    rows, ptitle, ttitle = build_rows(dist)
    from say import record_structure
    moved = record_structure.redirects("project")
    rows = [r for r in rows if r["u"] not in moved]
    os.makedirs(os.path.join(dist, "api"), exist_ok=True)
    json.dump({"rows": rows, "problems": ptitle, "topics": ttitle, "page": CAP, "parts": PARTS},
              open(os.path.join(dist, "api/projects-rows.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump({"lead": lead_card(rows)}, open(os.path.join(dist, "api/projects-lead.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)   # the landing's case card (ticket P1)
    n = 0
    for lang in ("en", "fa"):
        lead = lead_card(rows, lang)
        if lead and lead["figure"]:   # the figure is served from the project's own folder (the page's source is the paper's figures/)
            src = os.path.join(ROOT, "site/projects", lead["slug"], "figures", os.path.basename(lead["figure"]["url"]))
            dst = os.path.join(dist, "en/projects", lead["slug"], "figures", os.path.basename(src))
            if os.path.exists(src):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(src, dst)
        for group in GROUPS:
            for needs in ("",) + NEEDS_KINDS:
                # The final browse hook moves this finder (with optional enhancements)
                # to view/kind-all/ before installing the grouped directory.
                path = f"/{lang}/projects/" if (group, needs) == ("kind", "") else vurl(lang, group, needs)
                d = os.path.join(dist, path.lstrip("/"))
                os.makedirs(d, exist_ok=True)
                open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(index_page(rows, lead, group, needs, lang, ptitle))
                n += 1
    print("projects page:", len(rows), "rows,", sum(1 for r in rows if not r["p"]), "top level;", n, "pages (2 languages, switch and chips)")


if __name__ == "__main__":
    if sys.argv[1] == "homes":
        homes(sys.argv[2])
    elif sys.argv[1] == "index":
        index(sys.argv[2])
    else:
        redirects(sys.argv[1])
