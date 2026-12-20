#!/usr/bin/env python3
"""Problem -> proposal pages (docs/VTAIWAN-FOR-OSOS.md option C, plan stream C). AI draft.

    python3 tools/problems.py --check          validate site/problems/*.yml and site/messages/problems/*.yml (exit 1 on any fault)
    python3 tools/problems.py build DIST       write DIST/{en,fa}/problems/index.html and .../<id>/index.html,
                                               copy shell/problem.js and problem.css to DIST/en/_app/
    python3 tools/problems.py --letter ID      the line for the invited reviewers' letter (its numbers come from the file)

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


def topics():
    g = load(os.path.join(ROOT, "site/map/graph.yml"))
    return {t["id"]: t for t in g.get("topics", [])}


def areas():
    return load(os.path.join(ROOT, "site/map/areas.yml"))["areas"]


def topic_id(x):
    """a topic id, 'wiki-<id>' or a wiki path like /en/wiki-<id>/ -> the topic id"""
    t = (x.get("topic") if isinstance(x, dict) else x)
    if not isinstance(t, str):
        return None
    t = t.strip().strip("/").split("/")[-1]
    return t[5:] if t.startswith("wiki-") else t


def wiki_exists(tid):
    return os.path.exists(os.path.join(ROOT, "site/wiki", "wiki-%s.md" % tid))


def education_of(d, lang):
    """courses and subjects of Education (site/learn/paths.yml, fields.yml; read only) that cover the knowledge topics of problem d.
    Computed, never typed: a course covers a topic when one of its steps is that topic's wiki page; a subject when its `wiki:` list has it
    or one of its courses does. Most matches first, then the order of the file. -> (courses, subjects), each a list of (url, title)."""
    pages = {"wiki-%s" % topic_id(x) for x in d.get("knowledge") or []}
    try:
        paths = load(os.path.join(ROOT, "site/learn/paths.yml")).get("paths") or []
        fields = load(os.path.join(ROOT, "site/learn/fields.yml")).get("fields") or []
    except (OSError, yaml.YAMLError):
        return [], []
    courses, score = [], {}
    for c in paths:
        n = len(pages & {s.get("page") for s in c.get("steps") or [] if isinstance(s, dict)})
        if n:
            courses.append((n, c))
            score[c["field"]] = score.get(c["field"], 0) + n
    for f in fields:
        score[f["id"]] = score.get(f["id"], 0) + len(pages & set(f.get("wiki") or []))
    courses.sort(key=lambda x: -x[0])
    subs = sorted([f for f in fields if score.get(f["id"])], key=lambda f: -score[f["id"]])
    return ([("/%s/learn/%s/" % (lang, c["id"]), c["title"][lang]) for _, c in courses[:3]],
            [("/%s/learn/subject/%s/" % (lang, f["id"]), f["title"][lang]) for f in subs[:3]])


def idea_links_of(d, lang, dist):
    """the links of site/map/idea-problem-links.yml for problem d: ([(url, title, not_translated, why)] accepted, [...] proposed), or None when the build has
    no api/graph-views.json. A rejected link is not shown. Titles come from the build's graph, so a link to an idea that is gone is dropped."""
    p = os.path.join(dist or "", "api/graph-views.json")
    if not dist or not os.path.exists(p):
        return None
    import idea_links
    with open(p, encoding="utf-8") as f:
        nodes = {n["id"]: n for n in json.load(f)["nodes"] if n.get("kind") == "idea"}
    acc, prop = [], []
    for l in idea_links.by_problem().get(d.get("id"), []):
        n = nodes.get("osos/" + l["idea"])
        if n:
            row = ("/explore/#/r/" + n["id"], (n.get("title_fa") if lang == "fa" and n.get("title_fa") else n["title"]), lang == "fa" and not n.get("title_fa"), l["why"])
            (acc if l["state"] == "accepted" else prop).append(row)
    return acc, prop


def ideas_of(d, lang, dist):
    """the ideas of the same area as problem d, from api/graph-views.json of this build (tools/ideas.py puts each idea in an area). None when the
    build has no such file (then the page says nothing rather than 'none')."""
    p = os.path.join(dist or "", "api/graph-views.json")
    if not dist or not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        nodes = json.load(f)["nodes"]
    mine = [n for n in nodes if n.get("kind") == "idea" and n.get("area") == d.get("area")]
    return [("/explore/#/r/" + n["id"], (n.get("title_fa") if lang == "fa" and n.get("title_fa") else n["title"]), lang == "fa" and not n.get("title_fa")) for n in mine]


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


REASONS = ("for", "against", "depends")
SID = re.compile(r"^s[0-9]{1,2}$")
ROUND_STATES = ("positions", "invited", "open")


def _src_ok(x):
    s = x.get("source") if isinstance(x, dict) else None
    return isinstance(s, dict) and bool(s.get("label")) and bool(s.get("url"))


def _txt(x):
    return isinstance(x, str) and len(x.strip()) >= 3


def check_deliberation(d, w, errs):
    """statements (P6), round and answers (P10), Farsi fields (P8)"""
    for k in ("title_fa", "plain_fa", "raised_by_fa"):
        if k in d and not _txt(d[k]):
            errs.append(w + k + " must be text")
    for i, f in enumerate(d.get("facts") or []):
        for k in ("text_fa", "detail_fa"):
            if isinstance(f, dict) and k in f and not _txt(f[k]):
                errs.append(w + "fact %d: %s must be text" % (i + 1, k))
    if "unknown_fa" in d and not (isinstance(d["unknown_fa"], list) and len(d["unknown_fa"]) == len(d.get("unknown") or [])
                                  and all(_txt(u) for u in d["unknown_fa"])):
        errs.append(w + "unknown_fa must be a list of texts as long as unknown")
    sts = d.get("statements")
    rnd = d.get("round")
    ids = []
    if sts is not None:
        if not isinstance(sts, list) or not sts:
            errs.append(w + "statements must be a non-empty list"); sts = []
        for st in sts:
            if not isinstance(st, dict) or not SID.match(str(st.get("id", ""))) or st["id"] in ids:
                errs.append(w + "statement needs a unique id like s1"); continue
            ids.append(st["id"]); sw = w + "statement %s: " % st["id"]
            if not _txt(st.get("text")):
                errs.append(sw + "missing text")
            if "text_fa" in st and not _txt(st["text_fa"]):
                errs.append(sw + "text_fa must be text")
            if not _src_ok(st):
                errs.append(sw + "needs source {label, url}")
            n = 0
            for kind in REASONS:
                for r in st.get(kind) or []:
                    n += 1
                    if not isinstance(r, dict) or not _txt(r.get("text")) or not _src_ok(r):
                        errs.append(sw + "each %s reason needs text and source {label, url}" % kind)
                    elif "text_fa" in r and not _txt(r["text_fa"]):
                        errs.append(sw + "reason text_fa must be text")
                    elif "by" in r and not _txt(r["by"]):
                        errs.append(sw + "by must be a pen name")
            if not (st.get("for") and st.get("against")):
                errs.append(sw + "needs at least one reason for and one against (the page is honest about both sides)")
            if "answers" in st:
                a = st["answers"]
                if not (isinstance(a, dict) and set(a) <= {"agree", "disagree", "unsure"} and a
                        and all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in a.values())):
                    errs.append(sw + "answers must be whole numbers: agree, disagree, unsure")
                elif not isinstance(rnd, dict) or rnd.get("state") not in ("invited", "open"):
                    errs.append(sw + "answers need a round with state invited or open")
                elif sum(a.values()) > (rnd.get("answered") or 0):
                    errs.append(sw + "more answers than people who answered (round.answered)")
    if rnd is not None:
        if not isinstance(rnd, dict) or rnd.get("state") not in ROUND_STATES:
            errs.append(w + "round.state must be one of " + ", ".join(ROUND_STATES))
        elif rnd["state"] != "positions":
            for k in ("invited", "answered"):
                if not isinstance(rnd.get(k), int) or isinstance(rnd.get(k), bool) or rnd[k] < 0:
                    errs.append(w + "round.%s must be a whole number" % k)
            if isinstance(rnd.get("invited"), int) and isinstance(rnd.get("answered"), int) and rnd["answered"] > rnd["invited"] and rnd["state"] == "invited":
                errs.append(w + "round.answered is more than round.invited")
            if not _txt(rnd.get("facilitator")):
                errs.append(w + "round.facilitator is needed (who copied the answers)")
            if not DATE.match(str(rnd.get("date", ""))):
                errs.append(w + "round.date must be an ISO date")
            if not sts:
                errs.append(w + "a round needs statements")
    d["_stids"] = ids


def check_proposal(pr, d, w, errs):
    pw = w + "proposal %s: " % pr["slug"]
    for k in ("cost_min", "cost_max", "funded"):
        if k in pr and (not isinstance(pr[k], (int, float)) or isinstance(pr[k], bool) or pr[k] < 0):
            errs.append(pw + k + " must be a number of euros")
    if "cost_min" in pr and "cost_max" in pr and pr["cost_min"] > pr["cost_max"]:
        errs.append(pw + "cost_min is above cost_max")
    if pr.get("funded", 0) > pr.get("cost_max", pr.get("funded", 0)):
        errs.append(pw + "funded is above cost_max")
    for k in ("cost_fa", "needs_fa"):
        if k in pr and not _txt(pr[k]):
            errs.append(pw + k + " must be text")
    for a in pr.get("answers") or []:
        if a not in (d.get("_stids") or []):
            errs.append(pw + "answers names a position that does not exist: " + str(a))


def check():
    errs = []
    projs, bugs = graph()
    cases = {d for d in os.listdir(os.path.join(ROOT, "site/projects")) if os.path.isdir(os.path.join(ROOT, "site/projects", d))}
    seen = set()
    tops, area_ids = topics(), {a["id"] for a in areas()}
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
        wide = pid in kids
        for k in ("title", "plain", "made_by"):
            if not isinstance(d.get(k), str) or len(d[k].strip()) < 5:
                errs.append(w + "missing text: " + k)
        if d.get("human_reviewed") is not False and d.get("human_reviewed") is not True:
            errs.append(w + "human_reviewed must be true or false")
        if d.get("stage") not in STAGES:
            errs.append(w + "stage must be one of " + ", ".join(STAGES))
        if d.get("outcomes") != OUTCOMES and not (wide and "outcomes" not in d):
            errs.append(w + "outcomes must be exactly: " + ", ".join(OUTCOMES))
        # (wide is set above) a wide problem (it has children) is answered through them: no owner, date, outcome or proposal is required of it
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
                elif "checked" in f and not isinstance(f["checked"], bool):
                    errs.append(w + "fact %d: checked must be true or false" % (i + 1))
                elif "detail" in f and not (isinstance(f["detail"], str) and f["detail"].strip()):
                    errs.append(w + "fact %d: detail must be text" % (i + 1))
        unk = d.get("unknown")
        if unk is not None and not (isinstance(unk, list) and all(isinstance(u, str) and u.strip() for u in unk)):
            errs.append(w + "unknown must be a list of texts")
        for k in ("summary", "summary_fa"):
            sm = d.get(k)
            if k == "summary" or sm is not None:
                if not isinstance(sm, str) or len(sm.strip()) < 20:
                    errs.append(w + k + " must be text (the short card text)")
                elif len(re.findall(r"[.!?؟]+(?:\s|$)", sm.strip())) > 3:
                    errs.append(w + k + " is more than 3 sentences")
        check_deliberation(d, w, errs)
        if d.get("parent") is None:
            if d.get("area") not in area_ids:
                errs.append(w + "area must be one of: " + ", ".join(sorted(area_ids)))
        elif "area" in d and d["area"] not in area_ids:
            errs.append(w + "unknown area " + str(d["area"]))
        for k in ("layman", "layman_fa"):
            if k in d and not (isinstance(d[k], str) and len(d[k].strip()) >= 20):
                errs.append(w + k + " must be text")
        kn = d.get("knowledge")
        if kn is not None:
            if not isinstance(kn, list) or not kn:
                errs.append(w + "knowledge must be a non-empty list of topic ids")
            for x in kn if isinstance(kn, list) else []:
                if topic_id(x) not in tops:
                    errs.append(w + "knowledge: not a topic in site/map/graph.yml: " + str(x))
        props = d.get("proposals")
        if props is not None and (not isinstance(props, list) or not props):
            errs.append(w + "proposals: leave the key out when the platform has none")
            props = []
        elif props is None:
            props = []
        else:
            for pr in props:
                if pr.get("slug") not in projs:
                    errs.append(w + "proposal not in graph.yml proposals: " + str(pr.get("slug")))
                elif not pr.get("needs") or not pr.get("cost"):
                    errs.append(w + "proposal %s needs a needs line and a cost line" % pr["slug"])
                else:
                    check_proposal(pr, d, w, errs)
        for m in messages(pid, True) if isinstance(pid, str) else []:
            if m.get("kind") not in FACT_KINDS or not DATE.match(str(m.get("date", ""))):
                errs.append("messages/problems/%s.yml: bad row %r" % (pid, m))
            if m.get("target") and m["target"] not in [p.get("slug") for p in (props or [])]:
                errs.append("messages/problems/%s.yml: target %r is not one of its proposals" % (pid, m["target"]))
    if True:
        for m in raised_rows(True):
            if not m.get("title") or not DATE.match(str(m.get("date", ""))):
                errs.append("messages/problems/_raised.yml: bad row %r" % (m,))
    if os.path.abspath(PDIR) == os.path.join(ROOT, "site/problems"):   # the real folder only (tests check a temporary one)
        import idea_links
        errs += ["idea-problem-links: " + x for x in idea_links.check(problem_ids=ids)]
    for x in errs:
        print("problems: " + x, file=sys.stderr)
    print("problems --check: %d problem(s), %d fault(s)" % (len(seen), len(errs)))
    return not errs


# ---------- words, marks, order ----------
_W = {}


def _merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return out


def words(lang="en"):
    if not _W:
        raw = load(os.path.join(ROOT, "site/problems-words.yml"))
        _W["en"] = raw["en"]
        _W["fa"] = _merge(raw["en"], raw.get("fa") or {})   # a Farsi key that is missing falls back to English
    return _W[lang]


def pl(w, n):
    """a plural phrase from a {one, other} pair"""
    return (w["one"] if n == 1 else w["other"]).format(n=n)


def loc(obj, key, lang, W, tag=True):
    """the text of obj[key] in `lang`, escaped. Farsi falls back to the English with 'not translated yet'"""
    if lang == "fa":
        if obj.get(key + "_fa"):
            return e(" ".join(obj[key + "_fa"].split()))
        return '<span lang="en" dir="ltr">%s</span>%s' % (e(" ".join(str(obj[key]).split())), (' <i class="nt">%s</i>' % e(W["not_translated"])) if tag else "")
    return e(" ".join(str(obj[key]).split()))


def children(d, ds):
    return sorted([x for x in ds if x.get("parent") == d["id"]], key=sort_key)


def sort_key(d):
    return (d.get("order", 10 ** 6), d.get("title", ""))


def case_rows(d, rows):
    """the project cards of the study this problem came from (top-level rows only)"""
    return [r for r in rows if d.get("case") and r["s"] == d["case"] and not r["p"]]


def related_projects(d, rows):
    """The study itself and projects that explicitly cite this problem."""
    url = f'/en/problems/{d["id"]}/'
    return [r for r in rows if r["k"] == "project" and
            (r["s"] == d.get("case") or any(x["url"] == url for x in r.get("problems", [])))]


def deliverables_of(slug):
    p = os.path.join(ROOT, "site/projects", slug or "-", "deliverables.yml")
    items = load(p) if os.path.exists(p) else []
    return [x for x in (items or []) if isinstance(x, dict)]


def marks(d, ds, rows=(), lang="en"):
    """station id -> (mark, count text) computed from the data. full, part or empty."""
    W = words(lang)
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
    rnd = d.get("round") or {}
    people = rnd.get("state") in ("invited", "open") and (rnd.get("answered") or 0) > 0
    if people:
        vc = c["round_" + rnd["state"]].format(n=rnd.get("answered", 0), m=rnd.get("invited", 0))
    else:
        vc = (pl(c["views_some"], len(views)) + " · " + c["nobody"]) if views else c["views_none"]
    st["views"] = ("part" if people else "empty", vc)   # positions written by an AI are not answers: part only once a person has answered
    st["proposals"] = ("part" if props else "empty", (pl(c["proposals"], len(props)) + ", " + c["notfunded"]) if props else "")
    has_case = bool(d.get("case"))
    answered = bool(d.get("answer"))
    delivered = bool(has_case and deliverables_of(d["case"]))
    st["results"] = ("full" if answered else ("part" if delivered else "empty"),
                     "" if answered else (pl(c["studies"], 1) if has_case else c["no_answer"]))
    return st


def path_html(d, ds, labels=False, cls="ppath", lang="en"):
    W = words(lang)
    mk = marks(d, ds, lang=lang)
    out = []
    for sid in ("problem", "known", "views", "proposals", "results"):
        m, _ = mk[sid]
        nm = W["stations"][sid]["name"]
        out.append('<li class="pmk" data-s="%s"><span class="pdot" aria-hidden="true"></span><span class="%s">%s: %s</span></li>' % (
            m, "pnm" if labels else "psr", e(nm), e(W["mark"][m])))
    return '<ol class="%s">%s</ol>' % (cls, "".join(out))


def summary_line(d, ds, lang="en"):
    W = words(lang)
    c = W["counts"]
    parts = [pl(c["facts"], len(d.get("facts") or []))]
    parts.append(marks(d, ds, lang=lang)["views"][1])
    pr = d.get("proposals") or []
    if pr:
        parts.append(pl(c["proposals"], len(pr)) + ", " + c["notfunded"])
    if d.get("case"):
        parts.append(pl(c["studies"], 1))
    return " · ".join(parts)


# ---------- pages ----------
HEAD = """<!DOCTYPE html>
<html lang="%(lang)s"%(dir)s>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s · OSOS</title>
<meta name="description" content="%(desc)s">
<link rel="alternate" hreflang="%(alt)s" href="%(alturl)s">
<link rel="stylesheet" href="/en/_app/shell.css"><link rel="stylesheet" href="/en/_app/problem.css"><link rel="stylesheet" href="/en/_app/pcards.css"><link rel="stylesheet" href="/en/_app/projects.css">
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body class="problempage">
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
"""


def head(title, desc, lang, path):
    alt = "fa" if lang == "en" else "en"
    return HEAD % {"lang": lang, "dir": ' dir="rtl"' if lang == "fa" else ' dir="ltr"', "title": e(title), "desc": e(desc), "alt": alt, "alturl": "/%s/problems/%s" % (alt, path)}


def foot(lang="en"):
    W = words(lang)["foot"]
    return ('<footer class="bar casefoot"><nav aria-label="%s" class="sitenav"><a href="/en/projects/">%s</a> · <a href="/%s/problems/">%s</a> · <a href="/en/finances/">%s</a> · <a href="/en/about/">%s</a> · <a href="/git/osos/osos">%s</a></nav>'
            '<span class="note">%s</span></footer><noscript><p style="padding:16px">%s</p></noscript><script src="/en/_app/say.js"></script><script src="/en/_app/problem.js"></script></body></html>') % (
        e(W["nav"]), e(W["projects"]), lang, e(W["problems"]), e(W["costs"]), e(W["about"]), e(W["code"]), e(W["note"]), e(W["noscript"]))


def eur(n):
    return "€{:,}".format(int(n))


def src_link(s, cls="srcl"):
    return '<a class="%s" href="%s">%s</a>' % (cls, e(s["url"]), e(s["label"]))


def fact_card(f, W, lang):
    s2 = W["s2"]
    ok = f.get("checked") is True
    more = ('<details class="fmore"><summary>%s</summary><p>%s</p></details>' % (e(s2["more"]), loc(f, "detail", lang, W))) if f.get("detail") else ""
    return ('<li class="fact"><p class="ftext">%s</p><p class="fsrc"><span class="lbl">%s</span> %s</p>'
            '<p class="fcheck" data-checked="%s">%s</p>%s</li>' % (
        loc(f, "text", lang, W), e(s2["source"]), src_link(f["source"]), "yes" if ok else "no", e(s2["checked_yes" if ok else "checked_no"]), more))


def next_link(sid, W):
    return '<p class="pnext"><a class="btn" href="#%s">%s <span aria-hidden="true">›</span></a></p>' % (
        W["stations"][sid]["id"], e(W["next"].format(name=W["stations"][sid]["name"])))


def cost_bar(pr, W):
    s4 = W["s4"]
    lo, hi, fu = pr.get("cost_min"), pr.get("cost_max"), pr.get("funded", 0)
    if lo is None or hi is None or lo <= 0 or not fu:
        return ""          # nothing funded: no bar (an empty bar would still look like progress); the Funded line says so
    pf = round(100 * min(fu, lo) / lo, 1)   # the bar is funded as a share of the minimum cost
    label = s4["bar_label"].format(lo=eur(lo), hi=eur(hi), fu=eur(fu))
    return ('<div class="cbar" role="img" aria-label="%s"><span class="cb-fund" style="inline-size:%s%%"></span></div>'
            '<p class="cbl" aria-hidden="true"><bdi>%s</bdi></p>') % (e(label), pf, e(s4["bar_text"].format(fu=eur(fu), lo=eur(lo))))


def proposal_card(pr, g, W, lang, stids):
    s4 = W["s4"]
    funded = pr.get("funded", 0)
    ans = [a for a in pr.get("answers") or []]
    ans_html = ""
    if ans:
        ans_html = '<p class="panswers"><span class="lbl">%s</span> %s</p>' % (e(s4["answers"]), " ".join(
            '<a href="#pos-%s">%s</a>' % (e(a), e(s4["position_n"].format(n=stids.index(a) + 1))) for a in ans if a in stids))
    title = e(g["title"]) if lang == "en" else '<span lang="en" dir="ltr">%s</span>' % e(g["title"])
    summ = e(g.get("summary", "")) if lang == "en" else '<span lang="en" dir="ltr">%s</span>' % e(g.get("summary", ""))
    return ('<li class="prop2" data-slug="%s"><h3><a href="/en/%s/">%s</a></h3><p class="pstat"><span class="pill">%s</span> %s</p>'
            '<p class="pcost"><span class="lbl">%s</span> %s</p>%s'
            '<p class="pfund"><span class="lbl">%s</span> %s</p><p class="pneed"><span class="lbl">%s</span> %s</p>%s<div class="slot" data-slot="buildon" data-slug="%s"></div>'
            '<p class="prow pdoors"><a href="/en/%s/">%s</a><a href="/en/%s/#cost-%s">%s</a></p></li>') % (
        e(pr["slug"]), e(pr["slug"]), title,
        e(s4["state_proposal"] if g.get("status") == "proposal" else g.get("status", "")), summ,
        e(s4["cost"]), loc(pr, "cost", lang, W), cost_bar(pr, W),
        e(s4["funded"]), e(s4["funded_none"].format(eur=eur(funded)) if not funded else s4["funded_some"].format(eur=eur(funded))),
        e(s4["needs"]), loc(pr, "needs", lang, W), ans_html, e(pr["slug"]),
        e(pr["slug"]), e(s4["read"]), e(pr["slug"]), e(pr["slug"]), e(s4["costs"]))


def reason_col(st, kind, lang, W):
    items = st.get(kind) or []
    if not items:
        return ""
    lis = "".join('<li>%s <span class="rsrc">%s</span>%s</li>' % (
        loc(r, "text", lang, W), src_link(r["source"], "srcl rl"), (' <span class="rby">%s</span>' % e(W["s3"]["by"].format(name=r["by"]))) if r.get("by") else "") for r in items)
    return '<div class="rcol r%s"><h3>%s</h3><ul>%s</ul></div>' % (kind, e(W["s3"]["r_" + kind]), lis)


def answers_bar(st, rnd, W):
    a = st.get("answers")
    if not a or not rnd:
        return ""
    s3 = W["s3"]
    n = rnd.get("answered") or sum(a.values())
    who = s3["who_" + rnd["state"]]
    ag, di, un = a.get("agree", 0), a.get("disagree", 0), a.get("unsure", 0)
    line = s3["bar_line"].format(agree=ag, n=n, who=who, disagree=di, unsure=un)
    seg = "".join('<span class="ab-%s" style="inline-size:%s%%"></span>' % (k, round(100 * v / max(n, 1), 1)) for k, v in (("agree", ag), ("disagree", di), ("unsure", un)))
    return '<div class="abar" role="img" aria-label="%s">%s</div><p class="aline"><bdi>%s</bdi></p>' % (e(line), seg, e(line))


def views_station(d, W, lang, views):
    s3 = W["s3"]
    sts = d.get("statements") or []
    rnd = d.get("round") or {"state": "positions"}
    state = rnd["state"]
    out = ['<section class="st" id="views" aria-labelledby="h-views"><p class="st-n">3</p><h2 id="h-views">%s</h2>' % e(W["stations"]["views"]["name"])]
    idx = {"positions": 0, "invited": 1, "open": 2}[state]
    steps = "".join('<li%s>%s</li>' % (' class="now"' if i == idx else "", e(t)) for i, t in enumerate(s3["steps"]))
    if state == "positions":
        label = s3["label_positions"] if sts else s3["now_none"]
    else:
        label = s3["label_" + state].format(n=rnd.get("answered", 0), m=rnd.get("invited", 0), who=rnd.get("facilitator", ""), date=rnd.get("date", ""))
    out.append('<div class="roundstate"><p class="lbl">%s</p><ol class="rsteps">%s</ol><p class="poslabel">%s</p></div>' % (e(s3["state_h"]), steps, e(label)))
    if sts:
        stids = [x["id"] for x in sts]
        props_of = {}
        for pr in d.get("proposals") or []:
            for a in pr.get("answers") or []:
                props_of.setdefault(a, []).append(pr["slug"])
        out.append('<div class="posbox" id="posbox" data-n="%d"><ol class="poslist">' % len(sts))
        for i, st in enumerate(sts, 1):
            out.append('<li class="pos" id="pos-%s" data-id="%s" data-props="%s"><p class="posn">%s</p><p class="postext">%s</p><p class="possrc"><span class="lbl">%s</span> %s</p>%s<div class="posctl"></div><div class="reasons">%s%s%s</div></li>' % (
                e(st["id"]), e(st["id"]), e(" ".join(props_of.get(st["id"], []))), e(s3["n_of"].format(n=i, m=len(sts))), loc(st, "text", lang, W),
                e(s3["from"]), src_link(st["source"]), answers_bar(st, d.get("round"), W),
                reason_col(st, "for", lang, W), reason_col(st, "against", lang, W), reason_col(st, "depends", lang, W)))
        out.append('</ol><div class="posnav"></div><div class="posyou"></div></div>')
    if views:
        out.append('<ul class="msgs">%s</ul>' % "".join('<li><span class="mwho">%s · %s%s</span>%s</li>' % (
            e(m.get("name") or "?"), e(str(m["date"])), ' · <b class="simtag">%s</b>' % e(W["list"]["simulated"]) if m["simulated"] else "", e(m.get("text", ""))) for m in views))
    out.append('<p class="muted">%s <a href="%s">%s ›</a></p><div class="slot" data-slot="addview"></div>' % (e(s3["closed"]), e(s3["why_url"]), e(s3["why"])))
    out.append(next_link("proposals", W) + "</section>")
    return "".join(out)


def page(d, projs, bugs, rows=(), ds=(), lang="en"):
    W = words(lang)
    pid = d["id"]
    ms = messages(pid)
    metoo = sum(1 for m in ms if m["kind"] == "metoo")
    views = [m for m in ms if m["kind"] == "view"]
    ds = list(ds) or [d]
    kids = children(d, ds)
    parent = next((x for x in ds if x["id"] == d.get("parent")), None)
    mk = marks(d, ds, rows, lang)
    props = d.get("proposals") or []
    stids = [x["id"] for x in d.get("statements") or []]
    P = "/%s/problems/" % lang
    o = [head(d["title"] if lang == "en" else (d.get("title_fa") or d["title"]), d["plain"][:155] if lang == "en" else W["list"]["desc"], lang, pid + "/")]
    js = dict(W["js"]); js.update({"pid": pid})
    o.append('<main class="prob wide" id="prob" data-id="%s" data-count="%d" data-words="%s">' % (e(pid), metoo, e(json.dumps(js, ensure_ascii=False))))
    crumbs = ['<a href="%s">%s</a>' % (P, e(W["crumb_problems"]))]
    if parent:
        crumbs.append('<a href="%s%s/">%s</a>' % (P, e(parent["id"]), loc(parent, "title", lang, W, False)))
    o.append('<p class="crumb">%s › <span>%s</span></p>' % (" › ".join(crumbs), loc(d, "title", lang, W, False)))
    rail = []
    for n, sid in enumerate(("problem", "known", "views", "proposals", "results"), 1):
        m, cnt = mk[sid]
        st = W["stations"][sid]
        rail.append('<li class="pmk" data-s="%s"><a href="#%s" data-st="%s"><span class="pdot" aria-hidden="true"></span><span class="rn">%d</span><span class="rs">%s</span><span class="rf">%s</span><span class="rc"><bdi>%s</bdi></span><span class="psr">%s</span></a></li>' % (
            m, st["id"], st["id"], n, e(st["short"]), e(st["name"]), e(cnt), e(W["mark"][m])))
    o.append('<div class="pbody"><nav class="prail" aria-label="%s"><ol>%s</ol></nav><div class="pstations">' % (e(W["rail_label"]), "".join(rail)))
    # 1 problem
    s1 = W["s1"]
    o.append('<section class="st" id="problem" aria-labelledby="h-problem"><p class="st-n" id="h-problem">1 · %s</p>' % e(W["stations"]["problem"]["name"]))
    lay = ('<div class="layman"><p class="lbl">%s</p><p class="plainp">%s</p></div>' % (e(s1["layman"]), loc(d, "layman", lang, W))) if d.get("layman") else ""
    o.append('<h1>%s</h1><p class="ainote aid">%s</p>%s<p class="plainp">%s</p>' % (loc(d, "title", lang, W), e(W["ai_note"].format(who=d["made_by"].replace("AI: ", ""))), lay, loc(d, "plain", lang, W)))
    cr = related_projects(d, rows) if lang == "en" else case_rows(d, rows)
    if cr and lang == "en":
        links = "".join(f'<a href="{e(r["u"])}">{e(r["t"])}</a>' for r in cr)
        o.append(f'<p class="problem-projects"><b>{e(W["s5"]["work_h"])}</b>{links}</p>')
    meta = ['<span class="lbl">%s</span> %s' % (e(s1["raised_by"]), loc(d, "raised_by", lang, W, False))]
    if parent:
        meta.append('<span class="lbl">%s</span> <a href="%s%s/">%s</a>' % (e(s1["part_of"]), P, e(parent["id"]), loc(parent, "title", lang, W, False)))
    o.append('<p class="pmeta">%s</p><div class="slot" data-slot="metoo"></div>' % '</p><p class="pmeta">'.join(meta))
    import life_strip
    lk_ = idea_links_of(d, lang, _DIST[0]) or ([], [])
    ideas_ = [{"title": t, "href": u, "state": "accepted", "why": w_} for u, t, _, w_ in lk_[0]] + [{"title": t, "href": u, "state": "proposed", "why": w_} for u, t, _, w_ in lk_[1]]
    o.append(life_strip.render_html(life_strip.problem_strip(d, ideas_, {k: v.get("title") for k, v in projs.items()}), lang, problem=True))   # Brought, Evidence, Doubted, Carried on
    tp = topics()
    kn = []
    for x in d.get("knowledge") or []:
        tid = topic_id(x); t = tp[tid]
        nm = e(t.get("title_fa")) if (lang == "fa" and t.get("title_fa")) else ('<span lang="en" dir="ltr">%s</span>' % e(t["title"]) if lang == "fa" else e(t["title"]))
        kn.append('<li><a href="/%s/wiki-%s/">%s</a></li>' % (lang, e(tid), nm) if wiki_exists(tid) else "<li>%s</li>" % nm)
    if kn:
        o.append('<div class="pknow"><h2 class="sub">%s</h2><p class="muted">%s</p><ul class="pk-list">%s</ul></div>' % (e(s1["knowledge_h"]), e(s1["knowledge_note"]), "".join(kn)))
    cs, ss = education_of(d, lang)
    chips = "".join('<li><a href="%s">%s</a></li>' % (e(u), e(t)) for u, t in cs) if cs else ""
    chips2 = "".join('<li><a href="%s">%s</a></li>' % (e(u), e(t)) for u, t in ss) if ss else ""
    o.append('<div class="pknow plearn"><h2 class="sub">%s</h2><p class="muted">%s</p>%s</div>' % (e(s1["learn_h"]), e(s1["learn_note"]),
        ('%s%s' % (('<p class="lbl">%s</p><ul class="pk-list">%s</ul>' % (e(s1["learn_courses"]), chips)) if cs else "",
                   ('<p class="lbl">%s</p><ul class="pk-list">%s</ul>' % (e(s1["learn_subjects"]), chips2)) if ss else ""))
        if (cs or ss) else '<p class="muted">%s <a href="/%s/learn/">%s ›</a></p>' % (e(s1["learn_none"]), lang, e(s1["learn_all"]))))
    ids = ideas_of(d, lang, _DIST[0])
    if ids is not None:
        lk_acc, lk_prop = idea_links_of(d, lang, _DIST[0]) or ([], [])
        linked = {u for u, _, _, _ in lk_acc + lk_prop}
        ids = [x for x in ids if x[0] not in linked]

        def li_of(rows, why=False):
            return "".join('<li><a href="%s"%s>%s</a>%s</li>' % (e(r[0]), ' lang="en" dir="ltr"' if r[2] else "", e(r[1]),
                           (' <span class="muted">%s</span>' % e(r[3])) if why and len(r) > 3 else "") for r in rows)
        box = []
        if lk_acc:
            box.append('<p class="lbl">%s</p><ul class="pk-list">%s</ul>' % (e(s1["ideas_confirmed"]), li_of(lk_acc, True)))
        if lk_prop:
            box.append('<p class="lbl pl-ai">%s</p><p class="muted">%s</p><ul class="pk-list pk-proposed">%s</ul>' % (e(s1["ideas_proposed"]), e(s1["ideas_proposed_note"]), li_of(lk_prop, True)))
        if ids:
            more = ('<p class="muted"><a href="/explore/#/ideas">%s ›</a></p>' % e(s1["ideas_more"].format(n=len(ids) + 0))) if len(ids) > 5 else ""
            box.append('<p class="lbl">%s</p><p class="muted">%s</p><ul class="pk-list">%s</ul>%s' % (e(s1["ideas_other"]), e(s1["ideas_note"]), li_of([x[:3] for x in ids[:5]]), more))
        if box:
            o.append('<div class="pknow pideas"><h2 class="sub">%s</h2>%s</div>' % (e(s1["ideas_h"]), "".join(box)))
        else:
            o.append('<div class="pknow pideas"><h2 class="sub">%s</h2><p class="muted">%s</p></div>' % (e(s1["ideas_h"]), e(s1["ideas_none"])))
    links = []
    if d.get("case"):
        links.append('<a class="doorb" href="/en/case/%s/"><span>%s</span><span class="chev" aria-hidden="true">›</span></a>' % (e(d["case"]), e(s1["study"])))
    if d.get("bug"):
        links.append('<a class="doorb" href="/explore/#/map?focus=bug/%s"><span>%s: <span lang="en" dir="ltr">%s</span></span><span class="chev" aria-hidden="true">›</span></a>' % (e(d["bug"]), e(s1["wider"]), e(bugs[d["bug"]]["title"])))
    if links:
        o.append('<div class="doors">%s</div>' % "".join(links))
    if kids:
        o.append('<h2 class="sub">%s</h2><p class="muted">%s</p><ul class="pl-kids">%s</ul>' % (e(s1["inside_h"]), e(s1["inside_note"]), "".join(
            '<li class="pl-in"><h3><a href="%s%s/">%s</a></h3>%s<p class="pl-meta">%s</p></li>' % (P, e(k["id"]), loc(k, "title", lang, W, False), path_html(k, ds, lang=lang), e(summary_line(k, ds, lang))) for k in kids)))
    o.append(next_link("known", W) + "</section>")
    # 2 what is known
    s2 = W["s2"]
    o.append('<section class="st" id="known" aria-labelledby="h-known"><p class="st-n">2</p><h2 id="h-known">%s</h2><p class="muted">%s</p><ul class="facts2">%s</ul>' % (
        e(W["stations"]["known"]["name"]), e(s2["lead"]), "".join(fact_card(f, W, lang) for f in d["facts"])))
    unk = d.get("unknown") or []
    o.append('<h3 class="sub">%s</h3>' % e(s2["unknown_h"]))
    if unk:
        fa = d.get("unknown_fa") or []
        o.append('<ul class="unk">%s</ul>' % "".join("<li>%s</li>" % (e(fa[i]) if lang == "fa" and fa else loc({"u": u}, "u", lang, W)) for i, u in enumerate(unk)))
    else:
        o.append('<p class="muted">%s</p>' % e(s2["unknown_none"]))
    o.append(next_link("views", W) + "</section>")
    # 3 views
    o.append(views_station(d, W, lang, views))
    # 4 proposals
    s4 = W["s4"]
    o.append('<section class="st" id="proposals" aria-labelledby="h-proposals"><p class="st-n">4</p><h2 id="h-proposals">%s</h2><p class="muted">%s</p>' % (e(W["stations"]["proposals"]["name"]), e(s4["lead"])))
    if props:
        o.append('<ul class="props2">%s</ul><p class="ainote">%s</p>' % ("".join(proposal_card(pr, projs[pr["slug"]], W, lang, stids) for pr in props), e(s4["note"])))
    else:
        o.append('<p class="muted">%s</p>' % e(s4["none"]))
    o.append('<p class="muted">%s <a href="%s">%s ›</a></p>' % (e(s4["write_closed"]), e(s4["write_url"]), e(s4["write_link"])))
    o.append(next_link("results", W) + "</section>")
    # 5 results
    s5 = W["s5"]
    o.append('<section class="st" id="results" aria-labelledby="h-results"><p class="st-n">5</p><h2 id="h-results">%s</h2>' % e(W["stations"]["results"]["name"]))
    import project_pages as pp
    t = pp.STR[lang]
    o.append('<h3 class="sub">%s</h3>' % e(s5["work_h"]))
    o.append(('<ul class="pgrid pcx">%s</ul>' % "".join(pp.card_html(r if lang == "en" else dict(r, n=[]), t) for r in cr)) if cr else '<p class="muted">%s</p>' % e(s5["work_none"]))
    if d.get("case"):
        dl = deliverables_of(d["case"])
        okn = sum(1 for x in dl if x.get("approved"))
        o.append('<p class="pdeliv"><span class="lbl">%s</span> %s</p>' % (e(s5["delivered"]), e(s5["delivered_some"].format(n=len(dl), k=okn) if dl else s5["delivered_none"])))
    vids = [x for x in d.get("links") or [] if "/video/" in x.get("url", "")]
    if vids:
        o.append('<p class="pvid"><span class="lbl">%s</span> %s</p>' % (e(s5["video"]), " · ".join('<a href="%s">%s</a>' % (e(x["url"]), e(x["label"])) for x in vids)))
    o.append('<h3 class="sub">%s</h3>' % e(s5["answer_h"]))
    if kids:
        o.append('<p>%s</p>' % e(s5["parent_note"]))
    else:
        own = d["owner"]
        role = (own["role"][0].upper() + own["role"][1:] if lang == "en" else W["s5"]["owner_role"]) if own["named"] else s5["owner_none"]   # P1: an owner nobody named is "not named yet", no note to the author
        ow = [W["outcomes"][x] for x in d["outcomes"]]
        ow = [x.lower() for x in ow] if lang == "en" else ow
        o.append('<p>%s</p><dl class="who"><dt>%s</dt><dd>%s%s</dd><dt>%s</dt><dd>%s</dd></dl><p class="ainote"><a href="%s">%s</a></p>' % (
            e(s5["answer_none"].format(words=", ".join(ow[:-1]) + " " + s5["or"] + " " + ow[-1])), e(s5["owner"]),
            e(role), "", e(s5["date"]), e(s5["not_set"] if d["answer_by"] == "not set yet" else d["answer_by"]), e(s5["taiwan_url"]), e(s5["taiwan"])))
    if d.get("case") and lang == "en":
        o.append('<div class="slot" data-slot="say" data-project="%s" data-part="problem-%s"></div>' % (e(d["case"]), e(pid)))
    o.append("</section></div></div>")
    o.append('<p class="ainote">%s</p></main>' % e(W["privacy"]))
    o.append(foot(lang))
    return "".join(o)


def raised_rows(include_sim=None):
    return _rows("_raised", False) + (_rows("_raised", True) if (SHOW_SIM if include_sim is None else include_sim) else [])


def index_page(ds, projs, rows=(), lang="en"):
    W = words(lang)
    L = W["list"]
    P = "/%s/problems/" % lang
    o = [head(L["title"], L["desc"], lang, "")]
    o.append('<main class="prob" id="prob" data-id="">')
    o.append('<h1>%s</h1><p class="ainote aid">%s</p>' % (e(L["title"]), e(W["ai_note"].format(who="claude-sonnet-5-5"))))
    o.append('<p class="plainp">%s</p>' % e(L["lead"]))
    tops = sorted([d for d in ds if not d.get("parent")], key=sort_key)
    for ar in areas():
        mine = [d for d in tops if d.get("area") == ar["id"]]
        plat = ar["id"] == "platform"
        if not mine and not plat:
            continue
        T = loc(ar, "title", lang, W, False)
        o.append('<section class="pl-area" id="area-%s" aria-labelledby="ah-%s"><h2 class="pl-areah" id="ah-%s">%s</h2><p class="pl-areas">%s</p>' % (
            e(ar["id"]), e(ar["id"]), e(ar["id"]), T, loc(ar, "sentence", lang, W, False)))
        if plat:
            o.append('<div class="pl-card pl-small pl-plat"><h3><a href="%s">%s</a></h3><p class="pl-plain">%s</p><p class="pl-go"><a class="btn" href="%s">%s <span aria-hidden="true">›</span></a></p></div>' % (
                e(L["platform_url"]), e(L["platform_h"]), e(L["platform_note"]), e(L["platform_url"]), e(L["platform_go"])))
        for d in mine:
            kids = children(d, ds)
            lead = d is tops[0]
            o.append('<section class="pl-card %s" aria-labelledby="pl-%s">' % ("pl-lead" if lead else "pl-small", e(d["id"])))
            if lead:
                o.append('<p class="pl-kind">%s</p>' % e(L["first"]))
            o.append('<h3 class="pl-t" id="pl-%s"><a href="%s%s/">%s</a></h3><p class="pl-plain">%s</p>' % (
                e(d["id"]), P, e(d["id"]), loc(d, "title", lang, W, False), loc(d, "summary", lang, W)))
            o.append(path_html(d, ds, labels=True, lang=lang))
            o.append('<p class="pl-meta">%s</p>' % e(summary_line(d, ds, lang)))
            o.append('<p class="pl-go"><a class="btn" href="%s%s/">%s <span aria-hidden="true">›</span></a></p>' % (P, e(d["id"]), e(L["follow"])))
            sub = []
            for r in case_rows(d, rows) or []:
                links = '<a href="%s">%s</a>' % (e(r["u"]), e(L["read_study"]))
                links += "".join(' · <a href="%s">%s</a>' % (e(x["url"]), e(x["label"])) for x in d.get("links") or [])
                sub.append('<div class="pl-in"><p class="pl-kind">%s</p><h4><span lang="en" dir="ltr">%s</span></h4><p class="pl-links">%s</p></div>' % (e(L["case_study"]), e(r["t"]), links))
            for k in kids:
                sub.append('<div class="pl-in"><p class="pl-kind">%s</p><h4><a href="%s%s/">%s</a></h4>%s<p class="pl-meta">%s</p></div>' % (
                    e(L["inside"]), P, e(k["id"]), loc(k, "title", lang, W, False), path_html(k, ds, labels=False, lang=lang), e(summary_line(k, ds, lang))))
            if sub:
                o.append('<div class="pl-kids">%s</div>' % "".join(sub))
            o.append("</section>")
        o.append("</section>")
    rr = raised_rows()
    if rr:
        o.append('<section class="card2"><h2>%s</h2><ul class="facts">%s</ul><p class="ainote">%s</p></section>' % (e(L["raised_by_readers"]), "".join(
            "<li><b>%s</b>%s%s</li>" % (e(m["title"]), (" " + e(m["text"])) if m.get("text") else "", ' <b class="simtag">%s</b>' % e(L["simulated"]) if m["simulated"] else "") for m in rr), e(L["raised_note"])))
    o.append('<p class="pl-closed">%s <a href="%s">%s ›</a></p>' % (e(L["raise_closed"]), e(L["raise_url"]), e(L["raise_why"])))
    o.append("</main>")
    o.append(foot(lang))
    return "".join(o)


def letter(pid, base="https://ososcience.duckdns.org"):
    """the line for the invited reviewers' letter (P10); the numbers come from the file"""
    d = next(x for _, x in problems() if x["id"] == pid)
    W = words("en")["s3"]
    return W["letter"].format(n=len(d.get("statements") or []), url="%s/en/problems/%s/#views" % (base, pid))


_DIST = [None]


def build(dist):
    if not check():
        sys.exit(1)
    _DIST[0] = dist
    projs, bugs = graph()
    ds = [d for _, d in problems()]
    import project_pages as pp
    rows = pp.build_rows(dist)[0]
    for lang in ("en", "fa"):
        out = os.path.join(dist, lang, "problems")
        shutil.rmtree(out, ignore_errors=True)
        os.makedirs(out)
        with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
            f.write(index_page(ds, projs, rows, lang))
        for d in ds:
            os.makedirs(os.path.join(out, d["id"]))
            with open(os.path.join(out, d["id"], "index.html"), "w", encoding="utf-8") as f:
                f.write(page(d, projs, bugs, rows, ds, lang))
    out = os.path.join(dist, "en/problems")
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
    print("problems: built %d problem page(s) + index, en and fa" % len(ds))


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--check":
        sys.exit(0 if check() else 1)
    if len(sys.argv) == 3 and sys.argv[1] == "--letter":
        print(letter(sys.argv[2])); sys.exit(0)
    if len(sys.argv) == 3 and sys.argv[1] == "build":
        build(sys.argv[2])
    else:
        print(__doc__); sys.exit(2)
