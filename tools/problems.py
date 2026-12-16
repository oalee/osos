#!/usr/bin/env python3
"""Problem -> proposal pages (docs/VTAIWAN-FOR-OSOS.md option C, plan stream C). AI draft.

    python3 tools/problems.py --check          validate site/problems/*.yml and site/messages/problems/*.yml (exit 1 on any fault)
    python3 tools/problems.py build DIST       write DIST/en/problems/index.html and DIST/en/problems/<id>/index.html,
                                               copy shell/problem.js and problem.css to DIST/en/_app/

A problem file names its problem in plain words, the facts (each with a source), who answers and by which date
("not set yet" until the owner sets one), the stage (raised, reactions, synthesis, answer), the four outcome words and
the proposals that address it. Approved reader messages live in site/messages/problems/<id>.yml (written by the
dashboard); me-too counts and approved views are read from there at build time. Readers raised by people
(kind newproblem) are in site/messages/problems/_raised.yml.
"""
import html, json, os, re, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDIR = os.path.join(ROOT, "site/problems")
MDIR = os.path.join(ROOT, "site/messages/problems")
STAGES = ["raised", "reactions", "synthesis", "answer"]
STAGE_LABEL = {"raised": "Raised", "reactions": "Reactions", "synthesis": "Synthesis", "answer": "Answer"}
STAGE_MEANS = {
    "raised": "The problem is written down, with what is known and who answers.",
    "reactions": "People say if they share the problem and add their views. A person reads each one first.",
    "synthesis": "The facilitator writes what was said, in plain words, with the disagreements left in.",
    "answer": "The owner answers with one of four outcomes and gives reasons.",
}
OUTCOMES = ["Adopt", "Partly adopt", "Set aside", "Reject"]
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,59}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FACT_KINDS = {"metoo", "view", "buildon", "newproblem"}
e = html.escape


def load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def graph():
    g = load(os.path.join(ROOT, "site/map/graph.yml"))
    return {p["slug"]: p for p in g.get("proposals", [])}, {b["id"]: b for b in g.get("bugs", [])}


def project_info():
    """slug -> {title, blind} from the idea map (the project of a problem is its `case`)"""
    g = load(os.path.join(ROOT, "site/map/graph.yml"))
    return {p["slug"]: {"title": p.get("title", p["slug"]), "blind": bool(p.get("blind"))} for p in g.get("projects", [])}


def problems():
    out = []
    if os.path.isdir(PDIR):
        for f in sorted(os.listdir(PDIR)):
            if f.endswith(".yml"):
                out.append((f, load(os.path.join(PDIR, f))))
    return out


SHOW_SIM = os.environ.get("OSOS_SIMULATED") == "1"   # simulated guests (tools/simulate_guests.py) show only in a local build made with OSOS_SIMULATED=1


def _rows(name, sim):
    p = os.path.join(MDIR, name + (".sim.yml" if sim else ".yml"))
    rows = (load(p) or []) if os.path.exists(p) else []
    for r in rows:
        r["simulated"] = sim
    return rows


def messages(pid, include_sim=None):
    return _rows(pid, False) + (_rows(pid, True) if (SHOW_SIM if include_sim is None else include_sim) else [])


def check():
    errs = []
    projs, bugs = graph()
    cases = {d for d in os.listdir(os.path.join(ROOT, "site/projects")) if os.path.isdir(os.path.join(ROOT, "site/projects", d))}
    seen = set()
    allp = [(fn, d) for fn, d in problems() if isinstance(d, dict)]
    ids = {d.get("id") for _, d in allp}
    kids = {d.get("parent") for _, d in allp if d.get("parent")}   # ids that have children
    for fn, d in problems():
        w = fn + ": "
        if not isinstance(d, dict):
            errs.append(w + "not a mapping"); continue
        pid = d.get("id")
        if not isinstance(pid, str) or not SLUG.match(pid) or fn != pid + ".yml":
            errs.append(w + "id must be a slug equal to the file name"); continue
        if pid in seen:
            errs.append(w + "duplicate id")
        seen.add(pid)
        for k in ("title", "plain", "made_by"):
            if not isinstance(d.get(k), str) or len(d[k].strip()) < 5:
                errs.append(w + "missing text: " + k)
        if d.get("human_reviewed") is not False and d.get("human_reviewed") is not True:
            errs.append(w + "human_reviewed must be true or false")
        if d.get("stage") not in STAGES:
            errs.append(w + "stage must be one of " + ", ".join(STAGES))
        if d.get("outcomes") != OUTCOMES and not (wide and "outcomes" not in d):
            errs.append(w + "outcomes must be exactly: " + ", ".join(OUTCOMES))
        wide = pid in kids   # a wide problem (it has children) is answered through them: no owner, date, outcome or proposal is required of it
        par = d.get("parent")
        if par is not None:
            seen_p, cur = {pid}, par
            if par not in ids:
                errs.append(w + "parent is not a problem: " + str(par))
            while cur in ids and cur not in seen_p:
                seen_p.add(cur)
                cur = next((x.get("parent") for _, x in allp if x.get("id") == cur), None)
            if par in ids and cur is not None and cur in seen_p:
                errs.append(w + "parent loop through " + str(cur))
        if "order" in d and (not isinstance(d["order"], int) or isinstance(d["order"], bool)):
            errs.append(w + "order must be a whole number")
        own = d.get("owner") or {}
        if not wide or d.get("owner") is not None:
            if not isinstance(own.get("role"), str) or not isinstance(own.get("named"), bool):
                errs.append(w + "owner needs role (text) and named (true/false)")
        ab = d.get("answer_by", "not set yet" if wide else None)
        if ab != "not set yet" and not (isinstance(ab, str) and DATE.match(ab)):
            errs.append(w + 'answer_by must be "not set yet" or an ISO date (set by the owner, never invented)')
        if wide and ab != "not set yet":
            errs.append(w + "a wide problem has no answer date of its own: it is answered through its children")
        if d.get("case") and d["case"] not in cases:
            errs.append(w + "unknown case project " + str(d["case"]))
        if d.get("bug") and d["bug"] not in bugs:
            errs.append(w + "bug not in site/map/graph.yml: " + str(d["bug"]))
        facts = d.get("facts")
        if not isinstance(facts, list) or not facts:
            errs.append(w + "facts: at least one")
        else:
            for i, f in enumerate(facts):
                s = f.get("source") if isinstance(f, dict) else None
                if not isinstance(f, dict) or not f.get("text") or not isinstance(s, dict) or not s.get("label") or not s.get("url"):
                    errs.append(w + "fact %d needs text and source {label, url}" % (i + 1))
        props = d.get("proposals")
        if not wide and (not isinstance(props, list) or not props):
            errs.append(w + "proposals: at least one")
        elif props is None:
            props = []
        else:
            for pr in props:
                if pr.get("slug") not in projs:
                    errs.append(w + "proposal not in graph.yml proposals: " + str(pr.get("slug")))
                elif not pr.get("needs") or not pr.get("cost"):
                    errs.append(w + "proposal %s needs a needs line and a cost line" % pr["slug"])
        for m in messages(pid, True) if isinstance(pid, str) else []:
            if m.get("kind") not in FACT_KINDS or not DATE.match(str(m.get("date", ""))):
                errs.append("messages/problems/%s.yml: bad row %r" % (pid, m))
            if m.get("target") and m["target"] not in [p.get("slug") for p in (props or [])]:
                errs.append("messages/problems/%s.yml: target %r is not one of its proposals" % (pid, m["target"]))
    if True:
        for m in raised_rows(True):
            if not m.get("title") or not DATE.match(str(m.get("date", ""))):
                errs.append("messages/problems/_raised.yml: bad row %r" % (m,))
    for x in errs:
        print("problems: " + x, file=sys.stderr)
    print("problems --check: %d problem(s), %d fault(s)" % (len(seen), len(errs)))
    return not errs


# ---------- pages ----------
HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s · OSOS</title>
<meta name="description" content="%(desc)s">
<link rel="stylesheet" href="/en/_app/shell.css"><link rel="stylesheet" href="/en/_app/problem.css"><link rel="stylesheet" href="/en/_app/pcards.css"><link rel="stylesheet" href="/en/_app/projects.css">
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body class="problempage">
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
"""


def foot():
    W = words()["foot"]
    return ('<footer class="bar casefoot"><nav aria-label="%s" class="sitenav"><a href="/en/projects/">%s</a> · <a href="/en/problems/">%s</a> · <a href="/en/finances/">%s</a> · <a href="/en/about-osos/">%s</a> · <a href="/git/osos/osos">%s</a></nav>'
            '<span class="note">%s</span></footer><noscript><p style="padding:16px">%s</p></noscript><script src="/en/_app/say.js"></script><script src="/en/_app/problem.js"></script></body></html>') % tuple(
        e(W[k]) for k in ("nav", "projects", "problems", "costs", "about", "code", "note", "noscript"))


def stage_strip(cur):
    i = STAGES.index(cur)
    lis = []
    for k, s in enumerate(STAGES):
        st = "done" if k < i else ("now" if k == i else "next")
        lis.append('<li class="%s"%s><span class="dot" aria-hidden="true">%s</span><span class="sl">%s</span>%s</li>' % (
            st, ' aria-current="step"' if st == "now" else "", "✓" if st == "done" else str(k + 1), STAGE_LABEL[s],
            '<span class="here">You are here</span>' if st == "now" else ""))
    return '<ol class="stages" aria-label="The four stages">%s</ol>' % "".join(lis)


KIND_WORD = {"view": "A view", "buildon": "Wants to build on this"}


def answer_cards(d, rows):
    """the same card as on the Projects page (project_pages.card_html) for the projects and proposals that answer this problem (ticket P4)"""
    import project_pages as pp
    mine = {x['slug'] for x in d.get('proposals') or []}
    hit = [r for r in rows if ('problem/' + d['id']) in (r.get('ad') or []) or (r['k'] == 'proposal' and r['s'] in mine)]
    hit = [r for r in hit if not r['p']]
    if not hit:
        return ''
    kids = {}
    for r in rows:
        if r['p']:
            kids.setdefault(r['p'], []).append(r)
    t = pp.STR['en']
    return ('<section class="card2 pcx" aria-labelledby="h-ans"><h2 id="h-ans">Projects that answer this</h2><ul class="pgrid">' +
            ''.join(pp.card_html(r, t, sorted(kids.get(r['s'], []), key=lambda k: k['t'])) for r in hit) + '</ul></section>')


def page(d, projs, bugs, rows=()):
    pid = d["id"]
    ms = messages(pid)
    metoo = sum(1 for m in ms if m["kind"] == "metoo")
    sim_metoo = sum(1 for m in ms if m["kind"] == "metoo" and m["simulated"])
    views = [m for m in ms if m["kind"] == "view"]
    builds = {}
    for m in ms:
        if m["kind"] == "buildon" and m.get("target"):
            builds[m["target"]] = builds.get(m["target"], 0) + 1
    own = d["owner"]
    named = "" if own["named"] else " (not confirmed by the author yet)"
    o = [HEAD % {"title": e(d["title"]), "desc": e(d["plain"][:155])}]
    o.append('<main class="prob" id="prob" data-id="%s" data-count="%d">' % (e(pid), metoo))
    pinfo = project_info().get(d.get("case"))
    o.append('<p class="crumb">%s<a href="/en/problems/">Problems</a> › <span>%s</span></p>' % (
        ('<a href="/en/projects/%s/">%s</a> › ' % (e(d["case"]), e(pinfo["title"]))) if pinfo else "", e(d["title"])))
    o.append('<h1>%s</h1><p class="ainote aid">AI draft (%s), not reviewed by a person.</p>' % (e(d["title"]), e(d["made_by"].replace("AI: ", ""))))
    o.append('<p class="plainp">%s</p>' % e(" ".join(d["plain"].split())))
    o.append(stage_strip(d["stage"]))
    o.append('<div class="metoorow"><button type="button" class="metoo" id="metoo" aria-pressed="false"><span class="mt">Me too</span> <span class="dotsep" aria-hidden="true">·</span> <span class="cnt" id="cnt" data-n="%d">%s</span></button>'
             '<span class="metoohelp" id="metoohelp">People who share this problem. A count is shown only for messages a person has read and approved.%s</span></div>' % (
                 metoo, str(metoo) if metoo else "be the first", (" <b class=\"simtag\">Simulated: %d of these are test guests, not people.</b>" % sim_metoo) if sim_metoo else ""))
    o.append('<p class="stagenote">%s</p>' % e(STAGE_MEANS[d["stage"]]))
    o.append('<section class="card2" aria-labelledby="h-who"><h2 id="h-who">Who answers, and by when</h2><dl class="who">'
             '<dt>Owner</dt><dd>%s%s</dd><dt>Answer date</dt><dd>%s</dd>'
             '<dt>The answer will be one of</dt><dd><ul class="outs">%s</ul>with the reasons written down.</dd></dl>'
             '<p class="ainote">An owner and a date come first: this is the rule vTaiwan used (<a href="/en/case/taiwan-digital-democracy/">the Taiwan case</a>). Nobody has promised a date yet.</p></section>' % (
                 e(own["role"][0].upper() + own["role"][1:]), e(named), e(d["answer_by"]),
                 "".join("<li>%s</li>" % e(x) for x in d["outcomes"])))
    o.append(answer_cards(d, rows))
    o.append('<section class="card2" aria-labelledby="h-props"><h2 id="h-props">Proposals that address it</h2>')
    for pr in d["proposals"]:
        g = projs[pr["slug"]]
        n = builds.get(pr["slug"], 0)
        o.append('<article class="prop" data-slug="%s"><h3><a href="/en/%s/">%s</a></h3>'
                 '<p class="pstat"><span class="pill">%s</span> %s</p>'
                 '<p class="pneed"><span class="lbl">Needs</span> %s</p><p class="pcost"><span class="lbl">Cost</span> %s</p>'
                 '<div class="prow"><button type="button" class="buildon" data-slug="%s" aria-expanded="false">Build on this</button>%s</div>'
                 '<p class="prow pdoors"><a href="/en/%s/">Read the proposal</a><a href="/en/%s/#cost-%s">What it would cost</a>%s</p></article>' % (
                     e(pr["slug"]), e(pr["slug"]), e(g["title"]), e(g["status"].capitalize() + ", not started" if g.get("status") == "proposal" else g.get("status", "")),
                     e(g.get("summary", "")), e(pr["needs"]), e(pr["cost"]), e(pr["slug"]),
                     ('<span class="muted">%d person%s want to build on this</span>' % (n, "" if n == 1 else "s")) if n else "",
                     e(pr["slug"]), e(pr["slug"]), e(pr["slug"]),
                     ('<a href="/git/%s">Code</a>' % e(g["repo"])) if g.get("repo") and not (pinfo or {}).get("blind") else ""))
    o.append('<p class="ainote">Status and cost come from the project idea map. Costs are estimates.</p></section>')
    o.append('<section class="card2" aria-labelledby="h-facts"><h2 id="h-facts">What we know</h2><ul class="facts">%s</ul></section>' % "".join(
        '<li>%s <a class="srcl" href="%s">%s</a></li>' % (e(f["text"]), e(f["source"]["url"]), e(f["source"]["label"])) for f in d["facts"]))
    o.append('<section class="card2" aria-labelledby="h-views"><h2 id="h-views">What people said</h2>')
    if views:
        o.append('<ul class="msgs" aria-label="Views from readers">%s</ul>' % "".join(
            '<li><span class="mwho">%s · %s%s</span>%s</li>' % (e(m.get("name") or "A reader"), e(str(m["date"])), ' · <b class="simtag">simulated</b>' if m["simulated"] else "", e(m.get("text", ""))) for m in views))
    else:
        o.append('<p class="muted">No view has been approved yet.</p>')
    o.append('<button type="button" class="addview" id="addview" aria-expanded="false">Add your view</button><div id="viewbox"></div></section>')
    links = []
    if d.get("case"):
        links.append('<a class="doorb" href="/en/case/%s/"><span>The study this came from</span><span class="chev" aria-hidden="true">›</span></a>' % e(d["case"]))
    if d.get("bug"):
        links.append('<a class="doorb" href="/explore/#/map?focus=bug/%s"><span>The wider problem on the map: %s</span><span class="chev" aria-hidden="true">›</span></a>' % (e(d["bug"]), e(bugs[d["bug"]]["title"])))
    o.append('<section class="card2"><h2>Read on</h2><div class="doors">%s</div></section>' % "".join(links))
    if d.get("case"):    # the one Say box of the site, aimed at the project of this problem
        o.append('<section class="card2" aria-labelledby="h-say"><h2 id="h-say">Say something about this project</h2><div id="saybox" data-project="%s" data-part="problem-%s"><p class="ainote">Writing opens when JavaScript is on.</p></div></section>' % (e(d["case"]), e(pid)))
    o.append('<p class="ainote">Nothing here asks for your name, e-mail or phone number. Add a name only if you want one shown with your view.</p></main>')
    o.append(foot())
    return "".join(o)


def raised_rows(include_sim=None):
    return _rows("_raised", False) + (_rows("_raised", True) if (SHOW_SIM if include_sim is None else include_sim) else [])


# ---------- words, marks, order ----------
_W = {}


def words(lang="en"):
    if not _W:
        _W.update(load(os.path.join(ROOT, "site/problems-words.yml")))
    return _W[lang]


def pl(w, n):
    """a plural phrase from a {one, other} pair"""
    return (w["one"] if n == 1 else w["other"]).format(n=n)


def children(d, ds):
    return sorted([x for x in ds if x.get("parent") == d["id"]], key=sort_key)


def sort_key(d):
    return (d.get("order", 10 ** 6), d.get("title", ""))


def case_rows(d, rows):
    """the project cards of the study this problem came from (top-level rows only)"""
    return [r for r in rows if d.get("case") and r["s"] == d["case"] and not r["p"]]


def marks(d, ds, rows=()):
    """station id -> (mark, count text) computed from the data. full, part or empty."""
    W = words()
    c = W["counts"]
    facts = d.get("facts") or []
    unk = d.get("unknown") or []
    props = d.get("proposals") or []
    kids = children(d, ds)
    st = {}
    st["problem"] = ("full", pl(c["children"], len(kids)) if kids else "")
    known = "full" if facts and unk and all(f.get("checked") is True for f in facts) else ("part" if facts else "empty")
    st["known"] = (known, ", ".join(x for x in (pl(c["facts"], len(facts)) if facts else "", pl(c["unknown"], len(unk)) if unk else "") if x))
    views = d.get("statements") or []
    st["views"] = ("part" if views else "empty", pl(c["views_some"], len(views)) if views else c["views_none"])
    st["proposals"] = ("part" if props else "empty", (pl(c["proposals"], len(props)) + ", " + c["notfunded"]) if props else "")
    has_case = bool(d.get("case"))
    answered = bool(d.get("answer"))
    st["results"] = ("full" if answered else ("part" if has_case or kids else "empty"),
                     "" if answered else (pl(c["studies"], 1) if has_case else c["no_answer"]))
    return st


def path_html(d, ds, labels=False, cls="ppath"):
    W = words()
    mk = marks(d, ds)
    out = []
    for sid in ("problem", "known", "views", "proposals", "results"):
        m, _ = mk[sid]
        nm = W["stations"][sid]["name"]
        out.append('<li class="pmk" data-s="%s"><span class="pdot" aria-hidden="true"></span><span class="%s">%s: %s</span></li>' % (
            m, "pnm" if labels else "psr", e(nm), e(W["mark"][m])))
    return '<ol class="%s">%s</ol>' % (cls, "".join(out))


def summary_line(d, ds):
    W = words()
    c = W["counts"]
    parts = [pl(c["facts"], len(d.get("facts") or []))]
    parts.append(pl(c["views_some"], len(d["statements"])) if d.get("statements") else c["views_none"])
    pr = d.get("proposals") or []
    if pr:
        parts.append(pl(c["proposals"], len(pr)) + ", " + c["notfunded"])
    if d.get("case"):
        parts.append(pl(c["studies"], 1))
    return " · ".join(parts)


def index_page(ds, projs, rows=()):
    W = words()
    L = W["list"]
    o = [HEAD % {"title": e(L["title"]), "desc": e(L["desc"])}]
    o.append('<main class="prob" id="prob" data-id="">')
    o.append('<h1>%s</h1><p class="ainote aid">%s</p>' % (e(L["title"]), e(W["ai_note"].format(who="claude-sonnet-5-5"))))
    o.append('<p class="plainp">%s</p>' % e(L["lead"]))
    tops = sorted([d for d in ds if not d.get("parent")], key=sort_key)
    for i, d in enumerate(tops):
        kids = children(d, ds)
        lead = i == 0
        o.append('<section class="pl-card %s" aria-labelledby="pl-%s">' % ("pl-lead" if lead else "pl-small", e(d["id"])))
        if lead:
            o.append('<p class="pl-kind">%s</p>' % e(L["first"]))
        o.append('<h2 id="pl-%s"><a href="/en/problems/%s/">%s</a></h2><p class="pl-plain">%s</p>' % (
            e(d["id"]), e(d["id"]), e(d["title"]), e(" ".join(d["plain"].split()))))
        o.append(path_html(d, ds, labels=True))
        o.append('<p class="pl-meta">%s</p>' % e(summary_line(d, ds)))
        o.append('<p class="pl-go"><a class="btn" href="/en/problems/%s/">%s <span aria-hidden="true">›</span></a></p>' % (e(d["id"]), e(L["follow"])))
        sub = []
        for r in case_rows(d, rows) or []:
            links = '<a href="%s">%s</a>' % (e(r["u"]), e(L["read_study"]))
            links += "".join(' · <a href="%s">%s</a>' % (e(x["url"]), e(x["label"])) for x in d.get("links") or [])
            sub.append('<div class="pl-in"><p class="pl-kind">%s</p><h3>%s</h3><p class="pl-links">%s</p></div>' % (e(L["case_study"]), e(r["t"]), links))
        for k in kids:
            sub.append('<div class="pl-in"><p class="pl-kind">%s</p><h3><a href="/en/problems/%s/">%s</a></h3>%s<p class="pl-meta">%s</p></div>' % (
                e(L["inside"]), e(k["id"]), e(k["title"]), path_html(k, ds, labels=False), e(summary_line(k, ds))))
        if sub:
            o.append('<div class="pl-kids">%s</div>' % "".join(sub))
        o.append("</section>")
    rr = raised_rows()
    if rr:
        o.append('<section class="card2"><h2>%s</h2><ul class="facts">%s</ul><p class="ainote">%s</p></section>' % (e(L["raised_by_readers"]), "".join(
            "<li><b>%s</b>%s%s</li>" % (e(m["title"]), (" " + e(m["text"])) if m.get("text") else "", ' <b class="simtag">%s</b>' % e(L["simulated"]) if m["simulated"] else "") for m in rr), e(L["raised_note"])))
    o.append('<p class="pl-closed">%s <a href="%s">%s ›</a></p>' % (e(L["raise_closed"]), e(L["raise_url"]), e(L["raise_why"])))
    o.append("</main>")
    o.append(foot())
    return "".join(o)


def build(dist):
    if not check():
        sys.exit(1)
    projs, bugs = graph()
    ds = [d for _, d in problems()]
    import project_pages as pp
    rows = pp.build_rows(dist)[0]
    out = os.path.join(dist, "en/problems")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_page(ds, projs, rows))
    for d in ds:
        os.makedirs(os.path.join(out, d["id"]))
        with open(os.path.join(out, d["id"], "index.html"), "w", encoding="utf-8") as f:
            f.write(page(d, projs, bugs, rows))
    counts = {}
    for d in ds:
        ms = messages(d["id"])
        counts[d["id"]] = {"title": d["title"], "url": "/en/problems/%s/" % d["id"], "metoo": sum(1 for m in ms if m["kind"] == "metoo"),
                           "simulated": sum(1 for m in ms if m["kind"] == "metoo" and m["simulated"])}
    with open(os.path.join(out, "counts.json"), "w", encoding="utf-8") as f:
        json.dump(counts, f, ensure_ascii=False, indent=1)
    app = os.path.join(dist, "en/_app")
    for fn in ("problem.js", "problem.css", "pcards.css", "projects.css"):
        shutil.copy(os.path.join(ROOT, "shell", fn), os.path.join(app, fn))
    print("problems: built %d problem page(s) + index" % len(ds))


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--check":
        sys.exit(0 if check() else 1)
    if len(sys.argv) == 3 and sys.argv[1] == "build":
        build(sys.argv[2])
    else:
        print(__doc__); sys.exit(2)
