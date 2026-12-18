#!/usr/bin/env python3
"""Science through time: the time view of the knowledge graph, as a prototype page. AI draft, not reviewed by a person.
Design: docs/design/science-through-time.md. Data: site/map/history.yml (every word of the page is in its `words`, en and fa).

Usage:
  time_view.py DIST      write DIST/<lang>/science-through-time/index.html for en and fa, and copy shell/timeview.css and
                         shell/timeview.js to DIST/en/_app/. The page is NOT linked from the navigation and asks search
                         engines not to index it. The build hook tools/build_hooks/zzzzzzzzzzzzzz-time-view.sh calls this
                         only when OSOS_TIME_VIEW=1 (off until a person has reviewed the sources).
  time_view.py --check   validate the data file (ids, lanes, links from earlier to later, a source for every moment and link,
                         both languages present); exit 1 on an error

The page without scripts is the dated list: every moment with its text, its links and its sources, in order of time. With
shell/timeview.js the same moments are drawn left to right on a time axis (also in Farsi: only the text is right to left).
"""
import html, json, os, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "site", "map", "history.yml")
SLUG = "science-through-time"
LANGS = ("en", "fa")
STATUSES = ("accepted", "doubted", "replaced", "overlooked")
LINK_KINDS = ("built_on", "challenged", "accepted_later")
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
E = lambda s: html.escape(str(s), quote=True)

# the mark of each status: one ink, four shapes (never colour alone). Used by the picture, the legend and the list.
MARKS = {
    "accepted": '<circle cx="9" cy="9" r="6.2" class="tv-mf"/>',
    "doubted": '<circle cx="9" cy="9" r="6" class="tv-ms" stroke-dasharray="3.1 2.2"/>',
    "replaced": '<circle cx="9" cy="9" r="6" class="tv-ms"/><path d="M4.8 13.2 13.2 4.8" class="tv-ms"/>',
    "overlooked": '<circle cx="9" cy="9" r="6" class="tv-ms"/><path d="M9 3a6 6 0 0 0 0 12z" class="tv-mf"/>',
}
LINES = {
    "built_on": '<path d="M2 7H38" class="tv-e tv-e-built_on"/>',
    "challenged": '<path d="M2 7H38" class="tv-e tv-e-challenged"/><path d="M17 4l6 6M23 4l-6 6" class="tv-ex"/>',
    "accepted_later": '<path d="M2 7H38" class="tv-e tv-e-accepted_later"/>',
}


def load():
    return yaml.safe_load(open(DATA, encoding="utf-8")) or {}


def mark(status):
    return '<svg class="tv-mark" viewBox="0 0 18 18" width="18" height="18" aria-hidden="true">%s</svg>' % MARKS[status]


def dg(lang, s):
    return str(s).translate(FA_DIGITS) if lang == "fa" else str(s)


def year_text(lang, W, y, about=False):
    t = W["bce"].replace("{n}", dg(lang, -y)) if y < 0 else dg(lang, y)
    return W["about"].replace("{y}", t) if about else t


def when(lang, W, m):
    if m.get("when"):
        return m["when"][lang]
    return year_text(lang, W, m["year"], m.get("about"))


def check(d):
    errs = []
    lanes = {l["id"] for l in d["lanes"]}
    ids = {}
    for m in d["moments"]:
        i = m.get("id")
        if i in ids:
            errs.append("duplicate id %s" % i)
        ids[i] = m
        if m.get("lane") not in lanes:
            errs.append("%s: unknown lane" % i)
        if m.get("status") not in STATUSES:
            errs.append("%s: unknown status" % i)
        if not isinstance(m.get("year"), int) and m.get("year") is not None:
            errs.append("%s: year must be an integer or null" % i)
        if m.get("to") is not None and m["to"] < m["year"]:
            errs.append("%s: `to` is before `year`" % i)
        if not m.get("src"):
            errs.append("%s: no source" % i)
        for s in m.get("src") or []:
            if s not in d["sources"]:
                errs.append("%s: unknown source %s" % (i, s))
        for f in ("who", "short", "what", "why"):
            for lg in LANGS:
                if not (m.get(f) or {}).get(lg):
                    errs.append("%s: %s.%s is missing" % (i, f, lg))
        for f in ("place", "when", "status_note"):
            if m.get(f) and not all(m[f].get(lg) for lg in LANGS):
                errs.append("%s: %s needs both languages" % (i, f))
        if m.get("later") and not (isinstance(m["later"].get("year"), int) and m["later"]["year"] > m["year"]):
            errs.append("%s: later.year must be after year" % i)
    for l in d["links"]:
        a, b = ids.get(l["from"]), ids.get(l["to"])
        if not a or not b:
            errs.append("link %s -> %s: unknown moment" % (l["from"], l["to"])); continue
        if l["kind"] not in LINK_KINDS:
            errs.append("link %s -> %s: unknown kind" % (l["from"], l["to"]))
        if a["year"] > b["year"]:
            errs.append("link %s -> %s: goes back in time" % (l["from"], l["to"]))
        if not l.get("src") or any(s not in d["sources"] for s in l["src"]):
            errs.append("link %s -> %s: needs a known source" % (l["from"], l["to"]))
        if not all((l.get("note") or {}).get(lg) for lg in LANGS):
            errs.append("link %s -> %s: needs a note in both languages" % (l["from"], l["to"]))
    for t in d["today"]:
        if t["lane"] not in lanes:
            errs.append("today: unknown lane %s" % t["lane"])
    for s, v in d["sources"].items():
        if not str(v.get("url", "")).startswith("https://"):
            errs.append("source %s: no https address" % s)
    for lg in LANGS:
        missing = set(d["words"]["en"]) ^ set(d["words"][lg])
        if missing:
            errs.append("words.%s differs from words.en: %s" % (lg, sorted(missing)))
    return errs


def people_ids():
    try:
        p = yaml.safe_load(open(os.path.join(ROOT, "site", "people-of-science.yml"), encoding="utf-8"))
        return {x["id"] for x in p["people"]}
    except OSError:
        return set()


def rel_items(lang, W, d, m, by):
    """the links of one moment as sentences with a verb: what it came from, what it led to"""
    out = []
    for l in d["links"]:
        if m["id"] not in (l["from"], l["to"]):
            continue
        a, b = by[l["from"]], by[l["to"]]
        other = a if b is m else b
        name = lambda x: ('<a href="#m-%s" data-go="%s">%s</a>' % (x["id"], x["id"], E(x["short"][lang]))) if x is other else "<b>%s</b>" % E(x["short"][lang])
        s = E(W["verb_" + l["kind"]]).replace("{a}", name(a)).replace("{b}", name(b))
        dis = ' <i class="tv-dis">(%s)</i>' % E(W["disputed"]) if l.get("disputed") else ""
        out.append('<li class="tv-r-%s"><svg class="tv-line" viewBox="0 0 40 14" width="40" height="14" aria-hidden="true">%s</svg><span>%s.%s %s</span></li>' % (
            l["kind"], LINES[l["kind"]], s, dis, E(l["note"][lang])))
    return out


def moment(lang, W, d, m, by, lanes, ppl):
    src = " · ".join('<a href="%s" rel="noopener">%s</a>' % (E(d["sources"][s]["url"]), E(d["sources"][s]["label"])) for s in m["src"])
    met = '<p class="tv-met"><b>%s%s.</b> %s</p>' % (mark(m["status"]), E(W["status_" + m["status"]]), E((m.get("status_note") or {}).get(lang, "")))
    later = '<p class="tv-later"><b>%s:</b> %s</p>' % (E(W["later"]), E(m["later"][lang])) if m.get("later") else ""
    rel = rel_items(lang, W, d, m, by)
    prof = ' · <a href="/%s/people/%s/">%s</a>' % (lang, E(m["person"]), E(W["profile"])) if m.get("person") in ppl else ""
    place = '<p class="tv-where"><b>%s:</b> %s</p>' % (E(W["where"]), E(m["place"][lang])) if m.get("place") else ""
    return ('<li id="m-%s" class="tv-m tv-s-%s" data-id="%s"><p class="tv-mk"><span class="tv-when"><bdi>%s</bdi></span><span class="tv-lane">%s</span></p>'
            '<h3>%s</h3>%s<p class="tv-what">%s</p><p class="tv-why"><b>%s:</b> %s</p>%s%s%s<p class="tv-src" lang="en" dir="ltr"><b>%s:</b> %s%s</p></li>') % (
        E(m["id"]), m["status"], E(m["id"]), E(when(lang, W, m)), E(lanes[m["lane"]][lang]), E(m["who"][lang]), place, E(m["what"][lang]),
        E(W["why"]), E(m["why"][lang]), met, later, '<ul class="tv-rel">%s</ul>' % "".join(rel) if rel else "",
        E(W["sources"]) if lang == "en" else "Sources", src, prof)


def page(d, lang):
    W = d["words"][lang]
    rtl = lang == "fa"
    lanes = {l["id"]: l for l in d["lanes"]}
    ms = sorted([m for m in d["moments"] if m.get("year") is not None], key=lambda m: (m["year"], m["id"]))
    undated = [m for m in d["moments"] if m.get("year") is None]
    by = {m["id"]: m for m in d["moments"]}
    ppl = people_ids()
    # the dated list, one heading per era
    cuts = list(d["eras"]) + [10 ** 6]
    groups = [[] for _ in cuts]
    for m in ms:
        groups[next(i for i, c in enumerate(cuts) if m["year"] < c)].append(m)
    lst = "".join('<section class="tv-era" aria-labelledby="tv-era-%d"><h3 class="tv-eh" id="tv-era-%d">%s</h3><ol>%s</ol></section>' % (
        i, i, E(W["eras"][i]), "".join(moment(lang, W, d, m, by, lanes, ppl) for m in g)) for i, g in enumerate(groups) if g)
    if undated:
        lst += '<section class="tv-era"><h3 class="tv-eh">%s</h3><ol>%s</ol></section>' % (E(W["unknown_h"]), "".join(moment(lang, W, d, m, by, lanes, ppl) for m in undated))
    today = "".join('<li><span class="tv-tk">%s · %s</span> <a href="%s">%s</a></li>' % (E(lanes[t["lane"]][lang]), E(W["kind_" + t["kind"]]), E(t["href"][lang]), E(t["text"][lang])) for t in d["today"])
    legend = ("".join('<li>%s<span>%s</span></li>' % (mark(s), E(W["status_" + s])) for s in STATUSES)
              + "".join('<li><svg class="tv-line" viewBox="0 0 40 14" width="40" height="14" aria-hidden="true">%s</svg><span>%s</span></li>' % (LINES[k], E(W["link_" + k])) for k in LINK_KINDS))
    data = dict(
        lang=lang, words={k: W[k] for k in ("earlier", "today", "today_h", "today_sub", "today_none", "zoom_in", "zoom_out", "fit", "scale_dense", "scale_even",
                                            "scrub", "scrub_text", "pick", "prev", "next", "close", "cluster", "bce", "stress", "view_label",
                                            "link_built_on", "link_challenged", "link_accepted_later", "disputed", "later",
                                            "kind_problem", "kind_paper", "kind_question", "kind_page")},
        marks=MARKS, scale=d["scale"],
        lanes=[dict(id=l["id"], name=l[lang]) for l in d["lanes"]],
        nodes=[dict(id=m["id"], lane=m["lane"], y=m["year"], to=m.get("to"), n=m["short"][lang], w=when(lang, W, m), s=m["status"], k=m.get("weight", 2),
                    lt=(m.get("later") or {}).get("year"), ltt=(m.get("later") or {}).get(lang),
                    st=W["status_" + m["status"]]) for m in ms],
        links=[dict(f=l["from"], t=l["to"], k=l["kind"], d=bool(l.get("disputed"))) for l in d["links"]],
        today=[dict(lane=t["lane"], kind=t["kind"], href=t["href"][lang], text=t["short"][lang], full=t["text"][lang]) for t in d["today"]])
    body = (
        '<header class="tv-hero"><p class="ol-kicker">%s</p><h1>%s</h1><p class="ol-lead">%s</p></header>' % (E(W["kicker"]), E(W["h1"]), E(W["lead"]))
        + '<div class="tv-top"><div class="tv-tabs" hidden><button type="button" class="tv-tab" data-view="time" aria-pressed="true">%s</button><button type="button" class="tv-tab" data-view="list" aria-pressed="false">%s</button></div><div class="tv-tools"></div></div>' % (E(W["tab_time"]), E(W["tab_list"]))
        + '<section class="tv-view" id="tv" hidden aria-label="%s">'
          '<div class="tv-main"><div class="tv-left"><div class="tv-stage" dir="ltr"><div class="tv-scroll" tabindex="-1"><div class="tv-canvas"></div></div><div class="tv-lanes" aria-hidden="true"></div></div>'
          '<div class="tv-scrub" dir="ltr"></div><p class="tv-hint">%s</p><p class="tv-note">%s</p>'
          '<details class="tv-legend" open><summary>%s</summary><ul>%s</ul></details></div>'
          '<aside class="tv-card" aria-live="polite"><p class="tv-pick">%s</p></aside></div></section>' % (
              E(W["view_label"]), E(W["hint"]), E(W["scale_note"]), E(W["legend"]), legend, E(W["pick"]))
        + '<p class="tv-draft">%s</p>' % E(W["draft"])
        + '<section class="tv-list" id="list" aria-labelledby="tv-list-h"><h2 id="tv-list-h">%s</h2><p class="tv-sub">%s</p>%s'
          '<section class="tv-era tv-todaylist" aria-labelledby="tv-today-h"><h3 class="tv-eh" id="tv-today-h">%s</h3><p class="tv-sub">%s</p><ul>%s</ul></section></section>' % (
              E(W["list_h"]), E(W["list_sub"]), lst, E(W["today_h"]), E(W["today_sub"]), today)
        + '<p class="tv-foot">%s</p>' % E(W["foot"]))
    return PAGE % dict(lang=lang, dir="rtl" if rtl else "ltr", title=E(W["title"]), desc=E(W["lead"]), body=body,
                       font='<link rel="stylesheet" href="/assets/vazirmatn.css">\n' if rtl else "",
                       others="".join('<link rel="alternate" hreflang="%s" href="/%s/%s/">' % (l, l, SLUG) for l in LANGS),
                       data=json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))


PAGE = """<!DOCTYPE html>
<html lang="%(lang)s" dir="%(dir)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>%(title)s · OSOS</title>
<meta name="description" content="%(desc)s">
<!-- Science through time, a prototype of the time view of the knowledge graph. GENERATED by tools/time_view.py from site/map/history.yml:
     change the words and the moments there, not here. AI draft (claude-fable-5-2, 2026-12-18), not reviewed by a person. -->
%(font)s<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/timeview.css">
%(others)s
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body>
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="tv-page" id="main">
%(body)s
</main>
<script type="application/json" id="tv-data">%(data)s</script>
<script src="/en/_app/timeview.js" defer></script>
</body>
</html>
"""


def build(dist):
    d = load()
    errs = check(d)
    if errs:
        sys.exit("time view: site/map/history.yml has errors:\n  " + "\n  ".join(errs))
    made = []
    for lang in LANGS:
        if not os.path.isdir(os.path.join(dist, lang)):
            continue
        out = os.path.join(dist, lang, SLUG)
        os.makedirs(out, exist_ok=True)
        open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page(d, lang))
        made.append("/%s/%s/" % (lang, SLUG))
    os.makedirs(os.path.join(dist, "en", "_app"), exist_ok=True)
    for f in ("timeview.css", "timeview.js"):
        shutil.copy(os.path.join(ROOT, "shell", f), os.path.join(dist, "en", "_app", f))
    return made


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        errs = check(load())
        print("\n".join(errs) if errs else "site/map/history.yml: ok (%d moments, %d links)" % (len(load()["moments"]), len(load()["links"])))
        sys.exit(1 if errs else 0)
    elif len(sys.argv) == 2 and os.path.isdir(sys.argv[1]):
        print("time view:", " ".join(build(sys.argv[1])))
    else:
        sys.exit(__doc__)
