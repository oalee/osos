#!/usr/bin/env python3
"""People of science pages (docs/DESIGN-2026-12-16-PEOPLE-OF-SCIENCE.md, tickets P2-P5). AI draft, not reviewed by a person.

    people_pages.py DIST    writes /en/people/ and /fa/people/ (P2), one page per person (P3), api/people-of-science.json (P3)
                            and the "People" line on the wiki topic pages (P5).

The English browser combines public profiles and graph credits with sourced historical work.
The Farsi timeline and member lists retain their previous layout. Static pages work without scripts.
"""
import html, json, os, re, shutil, sys
from copy import deepcopy
from datetime import date
import calendar
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brand
ROOT = os.path.dirname(HERE)
import items_index as items
import people_index
import science_profiles
import time_view
import profile_work
from site_search import UNSAFE, BLOCKED
from scale_live import PERSON_LIMIT as PAGE_SIZE, person_keys
from say.request_guard import public_record
import people_of_science as pos  # noqa: E402
from history_timeline import dg, num, wrap, gap_years, wiki_title, GAP_MIN  # noqa: E402

e = html.escape
SITE_URL = os.environ.get("SITE_URL", "https://ososcience.duckdns.org")
PERIODS = [-500, 1, 500, 800, 900, 1000, 1100, 1200, 1300, 1400, 1500, 1600, 1700, 1800, 1900, 2000]


def period_of(y):
    return max(b for b in PERIODS if b <= y)


def ytxt(lg, W, y, about=False):
    t = "%s %s" % (dg(lg, -y), W["bce"]) if y < 0 else dg(lg, y)
    return W["year_about"].replace("{y}", t) if about else t


def ptxt(lg, W, b):
    """A period start for a chip or heading: there is no year 0, the first period is '1 CE'."""
    return "%s %s" % (ytxt(lg, W, b), W["ce"]) if b == 1 else ytxt(lg, W, b)


def pid(b):
    return "p-%s" % (b if b >= 0 else "m%d" % -b)


def alt(tail):
    return "".join('<link rel="alternate" hreflang="%s" href="%s/%s/%s">' % (x, SITE_URL, x, tail) for x in ("en", "fa")) + \
           '<link rel="alternate" hreflang="x-default" href="%s/en/%s">' % (SITE_URL, tail)


def page(lg, title, desc, tail, body, *, draft=False):
    return """<!DOCTYPE html>
<html lang="%s" dir="%s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s · %s</title>
<meta name="description" content="%s">
<link rel="canonical" href="%s/%s/%s">%s
<link rel="stylesheet" href="/assets/osos-learn.css"><link rel="stylesheet" href="/assets/osos-people.css">
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body class="learnpage">
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="learn people" id="main">
%s
</main>
</body></html>
""" % (lg, "rtl" if lg == "fa" else "ltr", e(title), e(brand.name(lg)), e(desc), SITE_URL, lg, tail,
       '<meta name="robots" content="noindex">' if draft else alt(tail), body)


def members(dist):
    path = os.path.join(dist, "api", "people.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as src:
        return json.load(src)["people"]


def member_profile(lg, W, person):
    return people_index.member_profile(lg, person)


def flat(d):
    """Every contribution with its person, in year order (then person id, for a stable page)."""
    rows = [(c["year"], p["id"], i, p, c) for p in d["people"] for i, c in enumerate(p["contributions"])]
    rows.sort(key=lambda r: (r[0], r[1], r[2]))
    return [(p, c) for _, _, _, p, c in rows]


def row(lg, W, p, c, latin=()):
    t = lambda v: wrap(lg, v[lg], latin)
    dis = '<p class="pdis"><strong>%s</strong></p>' % e(W["disputed"]) if c.get("disputed") else ""
    return ('<li class="prow" data-person="%s"><details class="pbody"><summary><span class="pyear">%s</span><span class="pwhon">%s</span>'
            '<span class="pwork">%s</span></summary><p>%s</p>%s<p class="pwho"><a href="/%s/people/%s/">%s</a></p></details></li>'
            % (e(p["id"]), e(ytxt(lg, W, c["year"], c["about"])), t(p["name"]), t(c["work"]), t(c["text"]), dis, lg, e(p["id"]), t(p["name"])))


def names_index(lg, W, d):
    """P8: every person by name, grouped by period, alphabetical (in the page's language) inside a period."""
    latin = d.get("latin") or []
    by = {}
    for p in d["people"]:
        by.setdefault(period_of(p["year"]), []).append(p)
    out = []
    for b in sorted(by):
        ps = sorted(by[b], key=lambda q: q["name"][lg].casefold())
        out.append('<li><span class="pnper">%s</span><ul>%s</ul></li>' % (e(ptxt(lg, W, b)), "".join(
            '<li><a href="/%s/people/%s/">%s</a></li>' % (lg, q["id"], wrap(lg, q["name"][lg], latin)) for q in ps)))
    return '<details class="pnames" id="names"><summary>%s</summary><ul class="pnlist">%s</ul></details>' % (
        e(W["names_h"].replace("{n}", num(lg, len(d["people"])))), "".join(out))


def timeline(lg, d):
    W = d["words"][lg]
    rows = flat(d)
    starts = sorted({period_of(c["year"]) for _, c in rows})
    chips = "".join('<li><a class="pchip" href="#%s">%s</a></li>' % (pid(b), e(ptxt(lg, W, b))) for b in starts)
    parts, prev, seen = [], None, set()
    for p, c in rows:
        if prev is not None and c["year"] - prev >= GAP_MIN:
            parts.append('<li class="pgap" aria-hidden="false">%s</li>' % e(W["gap"].replace("{n}", num(lg, gap_years(prev, c["year"])))))
        b = period_of(c["year"])
        if b not in seen:
            seen.add(b)
            parts.append('<li class="pperiod" id="%s"><h3>%s</h3></li>' % (pid(b), e(W["period_from"].replace("{y}", ptxt(lg, W, b)))))
        parts.append(row(lg, W, p, c, d.get("latin") or []))
        prev = c["year"]

    def tr(key):
        return e(items.label(lg, key))

    controls = (f'<div class="psearch" hidden><label>{tr("Search")} · {e(W["title"])}'
                '<input type="search" dir="auto"></label></div>')
    reset = f'<li hidden><a class="pall" href="#science">{e(people_index.labels(lg)["all"])}</a></li>'
    status = (f'<p class="prange" tabindex="-1" role="status" data-range="{tr("{a} to {b} of {n}")}" '
              f'data-empty="{tr("Nothing matches these filters.")}"></p>')
    pager = (f'<nav class="item-pages" hidden aria-label="{e(W["contributions"])}"><button type="button">{tr("Previous")}</button>'
             f'<button type="button">{tr("Next")}</button></nav>')
    draft = re.sub(r"(claude-[a-z0-9-]+)", r"<bdi>\1</bdi>", e(W["draft"]))
    heading = '<h2 class="ol-h1">%s</h2>'
    if lg == "en":
        t = people_index.words(lg)
        heading = ('<h2>%s</h2>' + f'<p class="ol-ai">{draft}</p>'
                   + f'<a class="plearn" href="/{lg}/learn/">{e(t("Learn"))}</a>')
        draft = ""
    return (heading % e("دانشمندان در تاریخ" if lg == "fa" else W["title"]) + '<p class="lead ol-lead">%s</p>'
            '%s<nav aria-label="%s"><h2 class="pjump">%s</h2><ul class="pchips">%s</ul></nav>'
            '%s<ol class="plist" aria-label="%s">%s</ol>%s%s'
            '<script defer src="/assets/osos-people.js"></script>'
            % (e(W["lead"]), names_index(lg, W, d)+controls, e(W["pick_year"]), e(W["jump"]), reset+chips, status,
               e(W["contributions"]), "".join(parts),
               pager,
               f'<p class="lhonest">{draft}</p>' if draft else ""))


def fact(lg, W, label, b, latin):
    """Born or died: year (with 'about'), place, and the note when the sources disagree or say 'about'."""
    t = lambda v: wrap(lg, v[lg], latin)
    if b is None or b.get("year") is None:
        return '<dt>%s</dt><dd>%s</dd>' % (e(label), e(W["unknown"]))
    s = e(ytxt(lg, W, b["year"], b["about"]))
    if b.get("place"):
        s += (" · " if lg == "en" else "، ") + t(b["place"])
    if b.get("note"):
        s += '<br><span class="pnote">%s</span>' % t(b["note"])
    return "<dt>%s</dt><dd>%s</dd>" % (e(label), s)


def wlinks(dist, lg, ws, W=None, names=()):
    out = []
    for w in ws:
        g, ti = wiki_title(dist, lg, w)
        if W and ti in names:      # the topic is the person: say so, so it is not read as a second person
            ti = W["read_wiki"].replace("{t}", ti)
        out.append('<li><a href="/%s/wiki-%s/"%s>%s</a></li>' % (g, w, "" if g == lg else ' hreflang="en" lang="en"', e(ti)))
    return out


def problem_links(lg, p, probs):
    """P13: problems whose knowledge topics overlap the wiki topics of this person (site/problems/*.yml, read only), most overlap first."""
    mine = {w for c in p["contributions"] for w in (c.get("wiki") or [])}
    hits = sorted(((len(mine & set(q["knowledge"])), q) for q in probs), key=lambda x: (-x[0], x[1]["id"]))
    return [q for n, q in hits if n >= 2][:3]


def problems():
    import yaml, glob
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "site", "problems", "*.yml"))):
        q = yaml.safe_load(Path(f).read_text(encoding="utf-8")) or {}
        if q.get("id") and q.get("knowledge") and q.get("title"):
            out.append(q)
    return out


def src_links(lg, d, keys, latin):
    out = []
    for k in keys:
        s = d["sources"][k]
        out.append('<a href="%s" rel="noopener" lang="en" dir="ltr">%s</a>' % (e(s["url"]), e(s["title"])))
    return out


def profile(lg, d, dist, p, order, probs=(), moments=""):
    W = d["words"][lg]
    latin = d.get("latin") or []
    t = lambda v: wrap(lg, v[lg], latin)
    also = ""
    if p.get("also"):
        also = '<p class="pnote">%s: <bdi dir="ltr">%s</bdi></p>' % (e(W["other_names"]), e("; ".join(p["also"])))
    facts = ""
    if p.get("living"):
        also += '<p class="pliving">%s</p>' % e(W["living"])
    else:
        facts += fact(lg, W, W["born"], p.get("born"), latin) + fact(lg, W, W["died"], p.get("died"), latin)
    if p.get("places"):
        facts += "<dt>%s</dt><dd>%s</dd>" % (e(W["places"]), ("، " if lg == "fa" else ", ").join(t(x) for x in p["places"]))
    cs = []
    for c in p["contributions"]:
        links = wlinks(dist, lg, c.get("wiki") or [], W, {p["name"]["en"], p["name"][lg]})
        lis = ""
        if c.get("step"):
            lis += '<li><a href="/%s/what-is-science/#h-%s">%s</a></li>' % (lg, e(c["step"]), e(W["on_timeline"]))
        lis += "".join(links)
        if lis:
            lis = '<li class="plabel">%s:</li>' % e(W["topics"]) + lis
        dis = '<p class="pdis"><strong>%s</strong></p>' % e(W["disputed"]) if c.get("disputed") else ""
        cs.append('<li><p class="pyear">%s</p><div class="pbody"><h3>%s</h3><p>%s</p>%s%s<p class="psrc">%s: %s</p></div></li>'
                  % (e(ytxt(lg, W, c["year"], c["about"])), t(c["work"]), t(c["text"]), dis,
                     '<ul class="plinks" aria-label="%s">%s</ul>' % (e(W["topics"]), lis) if lis else "",
                     e(W["sources"]), "; ".join(src_links(lg, d, c["src"], latin))))
    nk = ""
    if p.get("not_known"):
        nk = '<section class="psec"><h2>%s</h2><ul>%s</ul></section>' % (e(W["not_known"]), "".join("<li>%s</li>" % t(x) for x in p["not_known"]))
    pl = problem_links(lg, p, probs)
    if pl:
        nk += '<section class="psec"><h2>%s</h2><ul class="plinks">%s</ul></section>' % (e(W["problems_h"]), "".join(
            '<li><a href="/%s/problems/%s/">%s</a></li>' % (lg, q["id"], e(q["title_fa"] if lg == "fa" and q.get("title_fa") else q["title"])) for q in pl))
    i = order.index(p["id"])
    pv, nx = (order[i - 1] if i > 0 else None), (order[i + 1] if i + 1 < len(order) else None)
    nm = {q["id"]: q["name"][lg] for q in d["people"]}
    nav = '<nav class="pnav" aria-label="%s"><span>%s</span><span>%s</span></nav>' % (
        e(W["title"]),
        '<a href="/%s/people/%s/" rel="prev">%s: %s</a>' % (lg, pv, e(W["prev"]), wrap(lg, nm[pv], latin)) if pv else "",
        '<a href="/%s/people/%s/" rel="next">%s: %s</a>' % (lg, nx, e(W["next"]), wrap(lg, nm[nx], latin)) if nx else "")
    draft = '<p class="pnote">%s</p>' % re.sub(r"(claude-[a-z0-9-]+)", r"<bdi>\1</bdi>", e(W["draft"]))
    lead, tail = "", draft
    if lg == "en":
        label = people_index.words(lg)
        lead = (draft + f'<nav class="pquick" aria-label="{e(W["profile"])}">'
                f'<a href="#contributions">{e(label("Contributions"))}</a>'
                f'<a href="#sources">{e(W["sources"])}</a>'
                f'<a href="/{lg}/learn/">{e(label("Learn"))}</a></nav>')
        header = people_index.profile_intro(
            p["name"]["en"], '<p class="lead">' + t(p["added"]) + '</p>',
            note=lead+also, history=True)
        body = (header + ('<dl class="pfacts">%s</dl>' % facts if facts else "") +
                '<section class="psec" id="contributions"><h2>Brought</h2><ol class="pcontrib">' +
                "".join(cs) + '</ol></section>' + people_index.carries(p.get("ideas", [])) + moments + nk +
                '<section class="psec" id="sources"><h2>Sources</h2><ul class="plinks">' +
                "".join("<li>%s</li>" % x for x in src_links(lg, d, p["sources"], latin)) +
                '</ul></section><p class="pnote">' + e(W["written_by_others"]) + '</p>' + nav)
        return people_index.document("en", p["name"]["en"], f'/en/people/{p["id"]}/',
                                     '<div class="people">' + body + '</div>')
    body = ('<p class="crumb"><a href="/%s/people/#science">%s</a></p><h1>%s</h1>%s<p class="lead">%s</p>%s%s'
            '<section class="psec" id="contributions"><h2>%s</h2><ol class="pcontrib">%s</ol></section>%s'
            '<section class="psec" id="sources"><h2>%s</h2><ul class="plinks">%s</ul></section>'
            '<p class="pnote">%s</p><p class="pnote">%s</p>%s%s'
            % (lg, e(W["back"]), t(p["name"]), also, t(p["added"]), lead, '<dl class="pfacts">%s</dl>' % facts if facts else "", e(W["contributions"]), "".join(cs), moments + nk,
               e(W["sources"]), "".join("<li>%s</li>" % x for x in src_links(lg, d, p["sources"], latin)),
               e(W["written_by_others"]), e(W["no_portrait"]), tail, nav))
    return page(lg, re.sub(r"<[^>]+>", "", p["name"][lg]) + " · " + W["title"], p["added"][lg], "people/%s/" % p["id"], body)


def api(dist, d):
    out = []
    for p in sorted(d["people"], key=lambda q: (q["year"], q["id"])):
        out.append({"id": p["id"], "name": p["name"], "also": p.get("also") or [], "year": p["year"], "born": p.get("born"), "died": p.get("died"),
                    "living": bool(p.get("living")), "added": p["added"], "url": {lg: "/%s/people/%s/" % (lg, p["id"]) for lg in ("en", "fa")},
                    "contributions": [{"year": c["year"], "about": c["about"], "work": c["work"], "text": c["text"], "wiki": c.get("wiki") or [],
                                       "step": c.get("step"), "disputed": bool(c.get("disputed")), "sources": [d["sources"][k] for k in c["src"]]} for c in p["contributions"]],
                    "portrait": None})
    data = {"note": "People of science: written by others from sources, AI draft, not reviewed by a person (site/people-of-science.yml).",
            "subject": "world", "kind": "person", "reviewed": bool(d.get("reviewed")), "people": out}
    os.makedirs(os.path.join(dist, "api"), exist_ok=True)
    with open(os.path.join(dist, "api", "people-of-science.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)


MARK = ("<!--osos-people-->", "<!--/osos-people-->")


def wiki_lines(dist, d):
    """P5: on each wiki topic page, one line 'People: ...' computed from the `wiki` lists of the contributions."""
    by = {}
    for p in sorted(d["people"], key=lambda q: (q["year"], q["id"])):
        for c in p["contributions"]:
            for w in c.get("wiki") or []:
                if p["id"] not in by.setdefault(w, []):
                    by[w].append(p["id"])
    names = {p["id"]: p["name"] for p in d["people"]}
    latin = d.get("latin") or []
    n = 0
    for lg in ("en", "fa"):
        W = d["words"][lg]
        for f in sorted(os.listdir(os.path.join(dist, lg))):
            if not f.startswith("wiki-"):
                continue
            fp = os.path.join(dist, lg, f, "index.html")
            if not os.path.exists(fp):
                continue
            s = open(fp, encoding="utf-8", errors="surrogateescape").read()
            s = re.sub(re.escape(MARK[0]) + ".*?" + re.escape(MARK[1]), "", s, flags=re.S)
            ids = by.get(f[5:])
            if ids and "</main>" in s:
                links = "".join('<li><a href="/%s/people/%s/">%s</a><span class="k">%s</span></li>' % (lg, i, wrap(lg, names[i][lg], latin), e(W["person"])) for i in ids)
                blk = '%s<h3>%s (%s)</h3><ul class="wikipeople">%s</ul>%s' % (MARK[0], e(W["wiki_people"]), num(lg, len(ids)), links, MARK[1])
                m = re.search(r'(<section class="conn" id="connections">.*?)(</div>\s*</section>)', s, re.S)
                if m:
                    s = s[:m.end(1)] + blk + s[m.end(1):]
                else:   # a page with no Connections section: a small one of its own, before the end of the page
                    s = s.replace("</main>", '%s<section class="conn" id="connections"><h2>%s</h2><div>%s</div></section></main>' % (
                        "", e(W["connections"]), blk), 1)
                n += 1
            open(fp, "w", encoding="utf-8", errors="surrogateescape").write(s)
    return n


def search_entries(dist, d):
    """P13: the people are in the top-bar search: api/doors.json `search` gets one entry each (k person, name en and fa, one line)."""
    f = os.path.join(dist, "api", "doors.json")
    if not os.path.exists(f):
        return 0
    dj = json.load(open(f, encoding="utf-8"))
    keep = [x for x in dj.get("search", []) if x.get("k") != "person"]
    for p in sorted(d["people"], key=lambda q: q["id"]):
        keep.append({"k": "person", "t": "%s · %s" % (re.sub(r"<[^>]+>", "", p["name"]["en"]), re.sub(r"<[^>]+>", "", p["name"]["fa"])),
                     "x": " ".join(p["added"]["en"].split())[:160], "u": "/en/people/%s/" % p["id"], "p": "", "d": "people"})
    dj["search"] = keep
    json.dump(dj, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    return len(d["people"])


def science_pages(lg, d, emit, members):
    if not time_view.profiles_enabled(lg):
        return {}
    history = time_view.load()
    sections = science_profiles.sections(history, lg)
    reserved = {p["id"] for p in members + d["people"]}
    words = history["words"][lg]
    for slug, names in history["profile_names"].items():
        if slug in reserved or not re.fullmatch("[a-z][a-z0-9-]*", slug):
            raise ValueError("Invalid or reserved science profile")
        tail = f"people/{slug}/"
        body = ('<!-- OSOS timeline profile -->' + people_index.profile_intro(
            names[lg], "", note=f'<p class="pnote">{e(words["draft"])}</p>', history=True) + sections[slug])
        emit(f"/{lg}/{tail}", page(lg, names[lg], words["title"], tail, body, draft=True))
    return sections


PEOPLE = "/en/people/"
ACTIVITIES = ("Brought ideas", "Reviews", "Maintains", "Writes", "Translates", "Codes")
ROLES = {"reviewer": "Reviews", "maintainer": "Maintains", "author": "Writes",
         "writer": "Writes", "translator": "Translates", "developer": "Codes", "coder": "Codes"}


def public_member(p):
    return (public_record(p) and not p.get("former") and not BLOCKED.search(p["id"])
            and not UNSAFE.search(p["id"]) and not UNSAFE.search(p["display_name"])
            and "@" not in p["display_name"])


def projection(members, science, graph):
    """Project public credits before building either the static or the live browser."""
    nodes, topics, subjects, successors, works = pos.graph_index(graph)
    members = [p for p in members if public_member(p)]
    founder = next((p["display_name"] for p in members if p["id"] == "maintainer"), f"the {brand.EN} founder")

    def year(fact):
        return ytxt("en", science["words"]["en"], fact["year"], fact.get("about"))

    def topic_title(tag):
        return topics.get(tag, {}).get("title") or tag.replace("-", " ").capitalize()

    def entry(p, title, when, summary, meta, recent, tags, keys, does, periods=(), aliases=()):
        areas = set()
        for key in keys:
            tags.update(subjects.get(key, ()))
            areas.add(nodes.get(key, {}).get("area"))
        labels = set()
        for tag in tags:
            node = topics.get(tag, {})
            areas.add(node.get("area"))
            labels.add(topic_title(tag))
        areas = sorted(items.AREAS[a]["title"] for a in areas if a in items.AREAS)
        if when == "now" and areas:
            meta.append(areas[0])
        facets = dict(when=[when], type=["agents" if p.get("ai") else "people"],
                      period=sorted(set(periods)), area=areas, topic=sorted(labels), does=sorted(does))
        ideas = p.get("ideas", [])
        for idea in ideas:
            key = works.get(idea["url"])
            if children := successors.get(key):
                idea["further"] = list(children.values())
        featured = next((i for i in ideas if i.get("further")), None)
        if featured:
            area = nodes.get(works.get(featured["url"]), {}).get("area")
            if area in items.AREAS:
                meta[-1] = items.AREAS[area]["title"]
            summary = "Brought “" + featured["title"] + "”"
        search = " ".join([*aliases, *(i["title"] for i in ideas)])
        url = PEOPLE + p["id"] + "/"
        return dict(kind="person", title=title, url=url, summary=summary, meta=" · ".join(filter(None, meta)),
                    ai=bool(p.get("ai")), facets=facets, recent=recent, search=search,
                    builds=len(featured["further"]) if featured else 0)

    for p in members:
        roles = people_index.roles(p)
        does = {ROLES[r] for r in roles if r in ROLES}
        if p.get("reviews"):
            does.add("Reviews")
        if p.get("ideas"):
            does.add("Brought ideas")
        if any(w["kind"] == "accepted" for w in p.get("work", [])):
            does.add("Writes")
        if p["id"] == "maintainer" and not p.get("ai"):
            does.add("Maintains")
        meta = ["Active here"]
        joined = p.get("joined") or ""
        if re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", joined):
            meta[0] += f" since {calendar.month_abbr[int(joined[5:])]} {joined[:4]}"
        if p.get("ai"):
            if p["id"] in ("claude", "codex"):
                p["run_by"] = p.get("run_by") or founder
                does.update(("Codes", "Writes"))
            if not (p.get("run_by") or "").strip() or UNSAFE.search(p["run_by"]) or "@" in p["run_by"]:
                raise ValueError("A listed AI agent needs a public operator")
            meta.append("Run by " + p["run_by"])
        keys = [x["slug"] for x in p.get("projects", [])]
        keys += [works.get(i["url"]) for i in p.get("ideas", [])]
        day = p.get("active") or ""
        # A credited idea has a public origin date even without a Git change.
        for idea in p.get("ideas", []):
            node = nodes.get(works.get(idea["url"]), {})
            dates = [h["date"] for h in node.get("history", []) if h.get("date")]
            if dates:
                day = max(day, min(dates))
        recent = int(date.fromisoformat(day).strftime("%Y%m%d")) if day else None
        about = people_index.about(p, "en")[0]
        summary = about[:180]
        if len(about) > 180:
            summary += "…"
        if p.get("work"):
            latest = max(p["work"], key=lambda w: w["date"])
            project = next(x for x in p["projects"] if x["slug"] == latest["project"])
            verb = "Accepted change to" if latest["kind"] == "accepted" else "Commented on"
            summary = verb + " “" + (project.get("paper") or project)["title"] + "”"
        yield entry(p, p["display_name"], "now", summary, meta, recent, set(), keys, does,
                    aliases=[about, p.get("about_fa") or ""])

    for p in science["people"]:
        if not public_record(p):
            continue
        cs = p["contributions"]
        newest = max(cs, key=lambda c: c["year"])
        summary = f'{newest["work"]["en"]} ({year(newest)})'
        tags = {w for c in cs for w in c.get("wiki") or []}
        # Only an explicit idea reference can connect a historical contribution.
        p["ideas"] = [dict(title=c["work"]["en"], url=PEOPLE+p["id"]+"/#contributions",
                            further=list(successors[c["idea"]].values()))
                      for c in cs if c.get("idea") in successors]
        aliases = [p["name"]["fa"], *(p.get("also") or []), p["added"]["en"],
                   *(c["work"]["en"] for c in cs)]
        meta = [pos.life_dates(p, year)]
        if newest.get("wiki"):
            meta.append(topic_title(newest["wiki"][0]))
        yield entry(p, p["name"]["en"], "history", summary, meta,
                    newest["year"]*10000, tags, [], {"Brought ideas"},
                    [pid(period_of(c["year"])) for c in cs], aliases)


def person_card(row):
    title = '<bdi>' + e(row["title"]) + '</bdi>'
    badge = people_index.badge("AI agent") if row["ai"] else ""
    link = ""
    if n := row["builds"]:
        label = "1 idea builds" if n == 1 else f"{n} ideas build"
        link = f'<a class="chain" href="{e(row["url"])}#further">→ {label} on it</a>'
    return (f'<li><div><h3><a href="{e(row["url"])}">{title}</a>{badge}</h3>'
            f'<span>{e(row["meta"])}</span></div><p dir="auto">{e(row["summary"])}{link}</p></li>')


def directory(emit, rows):
    rows = sorted(rows, key=lambda r: person_keys(r)[0])
    for i, row in enumerate(rows):
        row["nameOrder"] = i
    rows.sort(key=lambda r: person_keys(r)[1])
    emit(PEOPLE+"rows.json", items.dump(rows))

    def select(name, label, pairs, empty=True):
        options = '<option value="">All</option>' if empty else ""
        options += "".join(f'<option value="{e(k)}">{e(v)}</option>' for k, v in pairs)
        return f'<label>{label}<select name="{name}">{options}</select></label>'

    def choices(key):
        return sorted({v for r in rows for v in r["facets"][key]})

    periods = [(pid(b), pos.period_label(b, PERIODS)) for b in reversed(PERIODS) if pid(b) in choices("period")]
    form = ('<form hidden role="search" data-search-ignore autocomplete="off">'
            '<div class="find"><input type="search" name="q" maxlength="160" dir="auto" '
            'aria-label="Search people" placeholder="Name, work or topic"><button>Search</button></div>'
            '<div class="picks"><fieldset><legend>When</legend>'
            '<label><input type="radio" name="when" value="" checked>All</label>'
            '<label><input type="radio" name="when" value="now">Active here now</label>'
            '<label><input type="radio" name="when" value="history">In history</label></fieldset>'
            '<fieldset><legend>Kind</legend><label><input type="checkbox" name="people" checked>People</label>'
            '<label><input type="checkbox" name="agents" checked>AI agents</label></fieldset></div>'
            '<details><summary>More filters</summary><div class="facets">' + select("period", "Period", periods) +
            select("area", "Area", [(v, v) for v in choices("area")]) +
            select("topic", "Topic", [(v, v) for v in choices("topic")]) +
            select("does", "Does", [(v, v) for v in ACTIVITIES]) +
            select("sort", "Sort", [("recent", "Most recent contribution"), ("name", "Name")], False) +
            '<a href="/en/people/">Reset</a></div></details></form>')

    def address(n):
        return PEOPLE if n == 1 else PEOPLE+f"page/{n}/"

    for start in range(0, max(1, len(rows)), PAGE_SIZE):
        n = start//PAGE_SIZE + 1
        cards = ""
        chunk = rows[start:start+PAGE_SIZE]
        for when, heading in (("now", "People active here"), ("history", "People of science (history)")):
            group = "".join(person_card(r) for r in chunk if when in r["facets"]["when"])
            if group:
                note = '<p class="ol-ai">Historical profiles are AI drafts with sources.</p>' if when == "history" else ""
                cards += f'<section><h2>{heading}</h2>{note}<ol>{group}</ol></section>'
        prev = items.anchor(address(n-1), "Previous") if n > 1 else ""
        more = items.anchor(address(n+1), "Next") if start+PAGE_SIZE < len(rows) else ""
        count = f"{start+1}–{min(start+PAGE_SIZE,len(rows))} of {len(rows)}" if rows else "No public profiles yet."
        body = (f'<section class="people-one" data-page="{n}"><h1 class="ol-h1">People</h1>' +
                form + '<div class="scope"><span role="status" aria-live="polite" tabindex="-1">' + count +
                '</span></div>'
                f'<div data-people-results data-search-ignore>{cards}</div><nav aria-label="People pages">{prev}{more}</nav>'
                '</section><script defer src="/en/_app/people-directory.js"></script>')
        # The Farsi timeline has different membership and pagination.
        emit(address(n), people_index.document("en", "People", PEOPLE, body, n > 1))

    target = PEOPLE + "?type=agents"
    emit(PEOPLE+"browse/agents/", people_index.document("en", "AI agents", PEOPLE,
         items.anchor(target, "AI agents"), True).replace("</head>",
         f'<meta http-equiv="refresh" content="0;url={target}"></head>'))


def build(dist):
    errs = pos.check()
    if errs:
        print("people_pages: FAULTS\n  " + "\n  ".join(errs), file=sys.stderr)
        sys.exit(1)
    d = pos.load()
    d["people"] = [p for p in d["people"] if public_record(p)]
    os.makedirs(os.path.join(dist, "assets"), exist_ok=True)
    for ext in ("css", "js"):
        shutil.copy(Path(ROOT)/"shell"/f"people.{ext}", Path(dist)/"assets"/f"osos-people.{ext}")
    for asset in ("items.css", "items.js", "item-browse.js", "people-directory.js"):
        items.write(Path(dist), "/en/_app/"+asset, (Path(ROOT)/"shell"/asset).read_text())
    mem = members(dist)
    profile_work.enrich(dist, mem)
    graph = Path(dist)/"api/graph-views.json"
    # English enrichments (agent operator and graph links) must not change Farsi.
    english = deepcopy(mem)
    rows = list(projection(english, d, json.loads(graph.read_text()) if graph.is_file() else {}))
    order = [p["id"] for p in sorted(d["people"], key=lambda q: (q["year"], q["id"]))]
    n = 0
    probs = problems()
    english_pages = set()
    for lg in ("en", "fa"):
        base = os.path.join(dist, lg, "people")
        os.makedirs(base, exist_ok=True)
        # Reused preview outputs must not retain old filter pages, test names,
        # removed profiles or lazy search data. Only retire our own outputs.
        old = set()
        for path in Path(base).rglob("index.html"):
            if path.is_symlink():
                continue
            with path.open() as src:
                head = src.read()
            if "<!-- OSOS timeline profile -->" in head or "<!-- OSOS scoped list -->" in head or "<!-- OSOS member profile -->" in head:
                old.add(path)
                if "data-scoped" in head:
                    old.update(path.parent/name for name in ("rows.json", "labels.json"))
        def emit(url, text):
            nonlocal n
            target = Path(dist)/url.strip("/")
            if url.endswith("/"):
                target = target/"index.html"
                n += 1
                if lg == "en":
                    english_pages.add(url)
                else:
                    text = english_alternate(url, text, english_pages)
            old.discard(target)
            items.write(Path(dist), url, text)

        sections = science_pages(lg, d, emit, mem)
        for member in (english if lg == "en" else mem):
            handle = member["id"]
            if not re.fullmatch(r"[a-z][a-z0-9-]*", handle) or handle in order:
                raise ValueError("Invalid or reserved member handle")
            if lg == "en" and not public_member(member):
                if (member.get("listed") is False and not member.get("ai")
                        and public_member(dict(member, listed=True))):
                    url = PEOPLE + handle + "/"
                    emit(url, people_index.document("en", "A contributor", url,
                         '<h1>A contributor</h1><p>This profile is no longer listed.</p>' +
                         items.anchor(PEOPLE, "People"), True))
                continue
            people_index.member_profile(lg, member, emit)
        if lg == "en":
            directory(emit, rows)
        else:
            people_index.directory(emit, lg, mem, d, timeline(lg, d))
        for p in d["people"]:
            emit(f'/{lg}/people/{p["id"]}/', profile(lg, d, dist, p, order, probs, sections.get(p["id"], "")))
        for path in old:
            if path.is_file() and not path.is_symlink():
                path.unlink()
    api(dist, d)
    nw = wiki_lines(dist, d)
    search_entries(dist, d)
    print("people_pages: %d pages, People line on %d wiki pages" % (n, nw))


def english_alternate(url, text, english_pages):
    """Keep matching member views, falling back to the unified directory."""
    mirror = "/en/" + url[4:]
    if mirror in english_pages:
        return text
    return text.replace(f'hreflang="en" href="{mirror}"', f'hreflang="en" href="{PEOPLE}"', 1)


if __name__ == "__main__":
    build(sys.argv[1])
