#!/usr/bin/env python3
"""People of science pages (docs/DESIGN-2026-12-16-PEOPLE-OF-SCIENCE.md, tickets P2-P5). AI draft, not reviewed by a person.

    people_pages.py DIST    writes /en/people/ and /fa/people/ (P2), one page per person (P3), api/people-of-science.json (P3)
                            and the "People" line on the wiki topic pages (P5).

Data: site/people-of-science.yml (every word of the pages is in its `words`, en and fa), api/people.json (platform members).
The HTML is the same on every build (no dates, sorted lists). No script is needed to read it.
"""
import html, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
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


def page(lg, title, desc, tail, body):
    return """<!DOCTYPE html>
<html lang="%s" dir="%s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s · OSOS</title>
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
""" % (lg, "rtl" if lg == "fa" else "ltr", e(title), e(desc), SITE_URL, lg, tail, alt(tail), body)


def members(dist):
    path = os.path.join(dist, "api", "people.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as src:
        return json.load(src)["people"]


def badge(lg, person):
    if person.get("test"):
        return '<strong class="account-badge">' + ("حساب آزمایشی" if lg == "fa" else "Test account") + '</strong>'
    return ""


def member_profile(lg, W, person):
    def t(en, fa):
        return fa if lg == "fa" else en

    name = person["display_name"]
    if person.get("former") and name == "a former contributor":
        name = t(name, "مشارکت‌کنندهٔ پیشین")
    about = person.get("about_" + lg) or person.get("about") or person.get("about_fa") or ""
    body = (f'<p class="crumb"><a href="/{lg}/people/#members">{e(W["members_h"])}</a></p>'
            f'<h1><bdi>{e(name)}</bdi></h1>' + badge(lg, person))
    if not person.get("former"):
        body += '<p><bdi dir="ltr">' + e(person["id"]) + '</bdi></p>'
    if about:
        language = "fa" if about == person.get("about_fa") else "en"
        body += f'<p class="lead" dir="auto" lang="{language}">{e(about)}</p>'
    projects = person.get("projects") or []
    if projects:
        body += '<section class="psec"><h2>' + t("Projects", "پروژه‌ها") + '</h2><ul class="plinks">'
        for project in projects:
            slug = project["slug"]
            if re.fullmatch(r"[a-z0-9-]+", slug):
                body += f'<li><a href="/{lg}/projects/{slug}/"><bdi>{e(project["title"])}</bdi></a></li>'
        body += '</ul></section>'
    counts = person.get("contributions") or {}
    body += '<section class="psec"><h2>' + t("Public contributions", "مشارکت‌های عمومی") + '</h2>'
    if person.get("test"):
        body += '<strong lang="en" dir="ltr">TEST</strong>'
    body += '<dl class="profile-work">'
    for key, label in (("accepted", t("Accepted changes", "تغییرهای پذیرفته‌شده")),
                       ("comments", t("Comments", "نظرها")), ("records", t("Records", "سندها"))):
        body += f'<dt>{label}</dt><dd>{num(lg, counts.get(key, 0))}</dd>'
    body += '</dl><p>' + t("Only work credited here in the public record is counted.",
                           "فقط کارهایی شمرده می‌شوند که در سابقهٔ عمومی به این نام ثبت شده‌اند.") + '</p></section>'
    return page(lg, name, about, "people/%s/" % person["id"], "<!-- OSOS member profile -->" + body)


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


def index(lg, d, mem):
    W = d["words"][lg]
    rows = flat(d)
    starts = sorted({period_of(c["year"]) for _, c in rows})
    chips = "".join('<li><a class="pchip" href="#%s">%s</a></li>' % (pid(b), e(ptxt(lg, W, b))) for b in starts)
    items, prev, seen = [], None, set()
    for p, c in rows:
        if prev is not None and c["year"] - prev >= GAP_MIN:
            items.append('<li class="pgap" aria-hidden="false">%s</li>' % e(W["gap"].replace("{n}", num(lg, gap_years(prev, c["year"])))))
        b = period_of(c["year"])
        if b not in seen:
            seen.add(b)
            items.append('<li class="pperiod" id="%s"><h3>%s</h3></li>' % (pid(b), e(W["period_from"].replace("{y}", ptxt(lg, W, b)))))
        items.append(row(lg, W, p, c, d.get("latin") or []))
        prev = c["year"]
    ml, test_members = [], []
    for m in mem:
        if m.get("former") or not m.get("listed", True):
            continue
        about = ""
        if lg == "fa" and m.get("about_fa"):
            about = '<span class="pmabout">%s</span>' % e(m["about_fa"])
        elif m.get("about"):
            about = '<span class="pmabout" lang="en" dir="ltr">%s</span>' % e(m["about"]) if lg == "fa" else '<span class="pmabout">%s</span>' % e(m["about"])
        nm = '<bdi>%s</bdi>' % e(m["display_name"])
        target = test_members if m.get("test") else ml
        target.append('<li class="pm"><a href="/%s/people/%s/">%s</a>%s%s</li>' %
                  (lg, e(m["id"]), nm, badge(lg, m), about))
    if test_members:
        label = "نمایش حساب‌های آزمایشی" if lg == "fa" else "Show test accounts"
        ml.append(f'<li><details><summary>{label} ({num(lg, len(test_members))})</summary><ul>' +
                  "".join(test_members) + '</ul></details></li>')
    body = ('<h1>%s</h1><p class="lead">%s</p>'
            '<section class="psec" id="members" aria-labelledby="h-mem"><h2 id="h-mem">%s</h2><p class="lead">%s</p><ul class="pmembers">%s</ul></section>'
            '<section class="psec" id="science" aria-labelledby="h-sci"><h2 id="h-sci">%s</h2><p class="lead">%s</p>'
            '%s<nav aria-label="%s"><p class="pjump">%s</p><ul class="pchips">%s</ul></nav>'
            '<ol class="plist" aria-label="%s">%s</ol></section>'
            '<p class="lhonest">%s</p>'
            % (e(W["page_title"]), e(W["page_lead"]), e(W["members_h"]), e(W["members_note"]),
               "".join(ml) + '<li class="pm">%s</li>' % e(W["agents"]),
               e(W["title"]), e(W["lead"]), names_index(lg, W, d), e(W["pick_year"]), e(W["jump"]), chips,
               e(W["contributions"]), "".join(items),
               re.sub(r"(claude-[a-z0-9-]+)", r"<bdi>\1</bdi>", e(W["draft"]))))
    return page(lg, W["page_title"] + " · " + W["title"], W["page_lead"], "people/", body)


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
        q = yaml.safe_load(open(f, encoding="utf-8")) or {}
        if q.get("id") and q.get("knowledge") and q.get("title"):
            out.append(q)
    return out


def src_links(lg, d, keys, latin):
    out = []
    for k in keys:
        s = d["sources"][k]
        out.append('<a href="%s" rel="noopener" lang="en" dir="ltr">%s</a>' % (e(s["url"]), e(s["title"])))
    return out


def profile(lg, d, dist, p, order, probs=()):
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
    body = ('<p class="crumb"><a href="/%s/people/#science">%s</a></p><h1>%s</h1>%s<p class="lead">%s</p>%s'
            '<section class="psec"><h2>%s</h2><ol class="pcontrib">%s</ol></section>%s'
            '<section class="psec"><h2>%s</h2><ul class="plinks">%s</ul></section>'
            '<p class="pnote">%s</p><p class="pnote">%s</p><p class="pnote">%s</p>%s'
            % (lg, e(W["back"]), t(p["name"]), also, t(p["added"]), '<dl class="pfacts">%s</dl>' % facts if facts else "", e(W["contributions"]), "".join(cs), nk,
               e(W["sources"]), "".join("<li>%s</li>" % x for x in src_links(lg, d, p["sources"], latin)),
               e(W["written_by_others"]), e(W["no_portrait"]), re.sub(r"(claude-[a-z0-9-]+)", r"<bdi>\1</bdi>", e(W["draft"])), nav))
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


def build(dist):
    errs = pos.check()
    if errs:
        print("people_pages: FAULTS\n  " + "\n  ".join(errs), file=sys.stderr)
        sys.exit(1)
    d = pos.load()
    os.makedirs(os.path.join(dist, "assets"), exist_ok=True)
    shutil.copy(os.path.join(ROOT, "shell", "people.css"), os.path.join(dist, "assets", "osos-people.css"))
    mem = members(dist)
    order = [p["id"] for p in sorted(d["people"], key=lambda q: (q["year"], q["id"]))]
    n = 0
    probs = problems()
    for lg in ("en", "fa"):
        base = os.path.join(dist, lg, "people")
        os.makedirs(base, exist_ok=True)
        open(os.path.join(base, "index.html"), "w", encoding="utf-8").write(index(lg, d, mem))
        n += 1
        # Shell-only rebuilds reuse the output directory. Retire only pages
        # marked by this generator, leaving the science timeline intact.
        active = {m["id"] for m in mem}
        for entry in os.scandir(base):
            old = os.path.join(entry.path, "index.html")
            if (entry.name not in active and entry.is_dir(follow_symlinks=False)
                    and os.path.isfile(old) and not os.path.islink(old)):
                with open(old, encoding="utf-8") as previous:
                    if "<!-- OSOS member profile -->" in previous.read():
                        os.unlink(old)
        for member in mem:
            handle = member["id"]
            if not re.fullmatch(r"[a-z][a-z0-9-]*", handle) or handle in order:
                raise ValueError("Invalid or reserved member handle")
            os.makedirs(os.path.join(base, handle), exist_ok=True)
            with open(os.path.join(base, handle, "index.html"), "w", encoding="utf-8") as dest:
                dest.write(member_profile(lg, d["words"][lg], member))
            n += 1
        for p in d["people"]:
            os.makedirs(os.path.join(base, p["id"]), exist_ok=True)
            open(os.path.join(base, p["id"], "index.html"), "w", encoding="utf-8").write(profile(lg, d, dist, p, order, probs))
            n += 1
    api(dist, d)
    nw = wiki_lines(dist, d)
    search_entries(dist, d)
    print("people_pages: %d pages, %d members, api/people-of-science.json, People line on %d wiki pages" % (n, len(mem), nw))


if __name__ == "__main__":
    build(sys.argv[1])
