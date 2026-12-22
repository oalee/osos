#!/usr/bin/env python3
"""Science through time: the time view of the knowledge graph, as a prototype page. AI draft, not reviewed by a person.
Design: docs/design/science-through-time-ux2.md. Historical text and data: site/map/history.yml.

Usage:
  time_view.py DIST      write DIST/<lang>/science-through-time/ and its design trials for en and fa, and copy the
                         clients to DIST/en/_app/. The page is NOT linked from the navigation and asks search
                         engines not to index it. The build hook tools/build_hooks/zzzzzzzzzzzzzz-time-view.sh calls this
                         only when OSOS_TIME_VIEW=1 (off until a person has reviewed the sources).
                         OSOS_TIME_INDEX=1 allows indexing the English Tree and evidence after review.
                         OSOS_TIME_STORY=1 also includes the guided English readings.
  time_view.py --check   validate the data file (ids, lanes, links from earlier to later, a source for every moment and link,
                         both languages present); exit 1 on an error

Without scripts, the maps show the dated list and Story shows the complete readings with links to that list. With
shell/timeview.js the same moments are drawn left to right on a time axis (also in Farsi: only the text is right to left).
"""
import html, json, os, re, shutil, sys
import yaml
if __package__:
    from . import time_story
else:
    import time_story

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "site", "map", "history.yml")
SLUG = "science-through-time"
LANGS = ("en", "fa")
STATUSES = ("accepted", "doubted", "replaced", "overlooked")
LINK_KINDS = ("built_on", "challenged", "applied", "accepted_later", "same_person", "shared_method", "comparison")
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
E = lambda s: html.escape(str(s), quote=True)

# Short controls for the map. The list and the cards retain the full field names.
MAP_TEXT = {
    "en": dict(
        evidence="Evidence", evidence_title="Sources and evidence for connections",
        subject="Subject", all="All subjects", earlier_btn="Earlier", later_btn="Later",
        first="Earliest", last="Latest", fit="All time", map_tab="Map", list_tab="Dated list", math="Math & computing", sky="Sky & physics",
        matter="Matter", earth="Earth", life="Life & medicine", sharing="Sharing & review",
        instruction="Choose a name to follow an idea. Use + to see more names.",
        forward="Follow this idea", back="Earlier connections", same="At the same time",
        latest_help="Latest moment in each subject. Pick a name to trace it back.",
        dragging="Drag to move. Pinch or use + and − to zoom.",
        wheel="Ctrl + scroll to zoom",
        keys="Use ← and → to move through time and + and − to zoom. Home and End jump to the earliest and latest records. Tab to a name, then use arrows to explore nearby moments. Enter opens the details. Escape closes them.",
        spacing="Busy periods take more space. Close dots are grouped until you zoom in. The strip shows the dates in view. Latest brings the newest record in each subject into view.", linear="Space years evenly",
        test="Test", earlier_view="Move earlier", later_view="Move later"),
    "fa": dict(
        subject="موضوع", all="همه", math="ریاضیات و رایانش", sky="آسمان و فیزیک",
        matter="ماده", earth="زمین", life="زندگی و پزشکی", sharing="انتشار و ارزیابی",
        instruction="زمان از چپ به راست پیش می‌رود. ابتدا بزرگ‌نمایی کنید، سپس صفحه را بکشید. با انتخاب هر لحظه پیوندهایش را ببینید.",
        dragging="برای حرکت در زمان، صفحه را بکشید. با انتخاب هر لحظه پیوندهایش را ببینید.",
        wheel="برای بزرگ‌نمایی، Ctrl را نگه دارید و پیمایش کنید.",
        keys="با کلیدهای جهت حرکت کنید، با + و − اندازه را تغییر دهید و با Tab میان لحظه‌های نمایان بروید. با Enter باز کنید و با Escape ببندید.",
        spacing="دوره‌های پُررویداد فضای بیشتری دارند.", linear="فاصلهٔ سال‌ها برابر باشد",
        test="آزمایش", earlier_view="حرکت به گذشته", later_view="حرکت به آینده"),
}

LINES = {
    "same_person": '<path d="M2 7H38" class="tv-e tv-e-same_person"/>',
    "shared_method": '<path d="M2 7H38" class="tv-e tv-e-shared_method"/>',
    "comparison": '<path d="M2 7H38" class="tv-e tv-e-comparison"/>',
    "applied": '<path d="M2 7H38" class="tv-e tv-e-applied"/>',
    "built_on": '<path d="M2 7H38" class="tv-e tv-e-built_on"/>',
    "challenged": '<path d="M2 7H38" class="tv-e tv-e-challenged"/><path d="M17 4l6 6M23 4l-6 6" class="tv-ex"/>',
    "accepted_later": '<path d="M2 7H38" class="tv-e tv-e-accepted_later"/>',
}


def load():
    with open(DATA, encoding="utf-8") as source:
        return yaml.safe_load(source) or {}


def dg(lang, s):
    return str(s).translate(FA_DIGITS) if lang == "fa" else str(s)


def year_text(lang, W, y, about=False):
    t = W["bce"].replace("{n}", dg(lang, -y)) if y < 0 else dg(lang, y)
    return W["about"].replace("{y}", t) if about else t


def when(lang, W, m):
    if m.get("when"):
        return m["when"][lang]
    return year_text(lang, W, m["year"], m.get("about"))


def languages(record):
    return ("en",) if record.get("english_only") is True else LANGS


def relation(link, lang):
    return link.get("kind_" + lang, link["kind"])


def profiles_enabled(lang):
    return lang == "en" and os.getenv("OSOS_TIME_VIEW") == "1" and os.getenv("OSOS_SCI_PEOPLE") == "1"


def credits(m):
    return ([m["person"]] if m.get("person") else []) + m.get("contributors", [])


def check(d):
    errs = []
    lanes = {l["id"] for l in d["lanes"]}
    known = people_ids()
    drafts = d.get("profile_names", {})
    used = set()
    for slug, names in drafts.items():
        if slug in known or not re.fullmatch("[a-z][a-z0-9-]*", slug) or not names.get("en"):
            errs.append("invalid draft profile %s" % slug)
    ids = {}
    for m in d["moments"]:
        i = m.get("id")
        if i in ids:
            errs.append("duplicate id %s" % i)
        ids[i] = m
        if m.get("person") and m["person"] not in known:
            errs.append("%s: unknown person" % i)
        for slug in credits(m):
            if slug not in known and slug not in drafts:
                errs.append("%s: unknown contributor %s" % (i, slug))
            if "en" in languages(m):
                used.add(slug)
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
            for lg in languages(m):
                if not (m.get(f) or {}).get(lg):
                    errs.append("%s: %s.%s is missing" % (i, f, lg))
        for f in ("place", "when", "status_note"):
            if m.get(f) and not all(m[f].get(lg) for lg in languages(m)):
                errs.append("%s: %s needs a translation" % (i, f))
        if m.get("later") and not (isinstance(m["later"].get("year"), int) and m["later"]["year"] > m["year"]):
            errs.append("%s: later.year must be after year" % i)
    for l in d["links"]:
        a, b = ids.get(l["from"]), ids.get(l["to"])
        if not a or not b:
            errs.append("link %s -> %s: unknown moment" % (l["from"], l["to"])); continue
        if any(relation(l, lg) not in LINK_KINDS for lg in languages(l)):
            errs.append("link %s -> %s: unknown kind" % (l["from"], l["to"]))
        if a is b:
            errs.append("link %s: self reference" % l["from"])
        if a["year"] is not None and b["year"] is not None and a["year"] > b["year"]:
            errs.append("link %s -> %s: goes back in time" % (l["from"], l["to"]))
        if not l.get("src") or any(s not in d["sources"] for s in l["src"]):
            errs.append("link %s -> %s: needs a known source" % (l["from"], l["to"]))
        for lg in languages(l):
            if lg not in languages(a) or lg not in languages(b):
                errs.append("link %s -> %s: missing endpoint in %s" % (l["from"], l["to"], lg))
            if not (l.get("note") or {}).get(lg):
                errs.append("link %s -> %s: needs a note in %s" % (l["from"], l["to"], lg))
            for prefix in ("link_", "verb_"):
                if not d["words"][lg].get(prefix + relation(l, lg)):
                    errs.append("missing %s%s in %s" % (prefix, relation(l, lg), lg))
    for t in d["today"]:
        if t["lane"] not in lanes:
            errs.append("today: unknown lane %s" % t["lane"])
    for s, v in d["sources"].items():
        if not (v.get("label") or "").strip():
            errs.append("source %s: no label" % s)
        if not str(v.get("url", "")).startswith("https://"):
            errs.append("source %s: no https address" % s)
    for lg in LANGS:
        missing = set(d["words"]["en"]) ^ set(d["words"][lg])
        # Relation vocabulary is required only where that relation is displayed.
        missing -= {p + k for p in ("link_", "verb_") for k in LINK_KINDS}
        if missing:
            errs.append("words.%s differs from words.en: %s" % (lg, sorted(missing)))
    for slug in drafts.keys() - used:
        errs.append("no English moment for %s" % slug)
    return errs + time_story.check(d, languages)


def people_names():
    try:
        with open(os.path.join(ROOT, "site", "people-of-science.yml"), encoding="utf-8") as source:
            p = yaml.safe_load(source)
        return {x["id"]: x["name"] for x in p["people"]}
    except OSError:
        return {}


def people_ids():
    return set(people_names())


def fragment(a, b, lang):
    names = (m["short"][lang].casefold() for m in (a, b))
    return re.sub(r"[^\w]+", "-", "-".join(names)).strip("-")


def source_anchor(m, lang):
    return "sources-" + re.sub(r"[^\w]+", "-", m["short"][lang].casefold()).strip("-")


def citations(d, item):
    refs = (d["sources"][key] for key in item["src"])
    return " · ".join(f'<a href="{E(ref["url"])}" rel="noopener">{E(ref["label"])}</a>' for ref in refs)


def evidence_page(d, lang):
    """One crawlable account of each connection, linked from both ends."""
    W = d["words"][lang]
    base = f"/{lang}/{SLUG}/"
    title = MAP_TEXT[lang]["evidence_title"]
    by = {m["id"]: m for m in d["moments"]}
    rows = []
    seen = set()

    def name(m):
        return f'<a href="{base}#m-{E(m["id"])}">{E(m["short"][lang])}</a>'

    for link in d["links"]:
        if lang not in languages(link):
            continue
        a, b = by[link["from"]], by[link["to"]]
        anchor = fragment(a, b, lang)
        if not anchor or anchor in seen:
            raise ValueError(f"Missing or duplicate evidence anchor: {anchor}")
        seen.add(anchor)
        sentence = E(W["verb_" + relation(link, lang)]).format(a=name(a), b=name(b))
        disputed = f' ({E(W["disputed"])})' if link.get("disputed") else ""
        rows.append(f'<article class="tv-m" id="{anchor}" tabindex="-1"><h2>{sentence}{disputed}</h2>'
                    f'<p>{E(link["note"][lang])}</p><p class="tv-src">{E(W["sources"])}: {citations(d, link)}</p></article>')
    # Keep the Tree readable without scripts while sharing its bibliography here.
    for m in d["moments"]:
        if not m.get("english_only") or lang not in languages(m):
            continue
        anchor = source_anchor(m, lang)
        if anchor in seen:
            raise ValueError(f"Duplicate source anchor: {anchor}")
        seen.add(anchor)
        rows.append(f'<section class="tv-m" id="{anchor}" tabindex="-1">'
                    f'<h2>{name(m)} · {E(when(lang, W, m))}</h2>'
                    f'<p class="tv-src">{E(W["sources"])}: {citations(d, m)}</p></section>')
    body = (f'<a href="{base}">{E(W["title"])}</a><h1>{E(title)}</h1>'
            f'<p class="tv-draft">{E(W["draft"])}</p><div class="tv-list">{"".join(rows)}</div>')
    return document(lang, dict(W, title=title), body, "evidence", "evidence/")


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
        if lang == "en":
            url = f'/{lang}/{SLUG}/evidence/#{fragment(a, b, lang)}'
            out.append(f'<li class="tv-r-{l["kind"]}"><div>{s}.{dis} '
                       f'<a href="{url}">{E(MAP_TEXT[lang]["evidence"])}</a></div></li>')
            continue
        out.append('<li class="tv-r-%s"><svg class="tv-line" viewBox="0 0 40 14" width="40" height="14" aria-hidden="true">%s</svg><div>%s.%s %s</div></li>' % (
            l["kind"], LINES[l["kind"]], s, dis, E(l["note"][lang])))
    return out


def moment(lang, W, d, m, by, lanes, ppl):
    if m.get("english_only"):
        src = f'<a href="/{lang}/{SLUG}/evidence/#{source_anchor(m, lang)}">{E(W["sources"])}</a>'
    else:
        src = f'<b>{E(W["sources"])}:</b> <bdi lang="en" dir="ltr">{citations(d, m)}</bdi>'
    met = '<p class="tv-met"><b>%s.</b> %s</p>' % (E(W["status_" + m["status"]]), E((m.get("status_note") or {}).get(lang, "")))
    later = '<p class="tv-later"><b>%s:</b> %s</p>' % (E(W["later"]), E(m["later"][lang])) if m.get("later") else ""
    rel = rel_items(lang, W, d, m, by)
    prof = ' · <a href="/%s/people/%s/">%s</a>' % (lang, E(m["person"]), E(W["profile"])) if m.get("person") in ppl else ""
    profiles = ""
    if profiles_enabled(lang) and credits(m):
        prof = ""
        names = " · ".join('<a href="/%s/people/%s/">%s</a>' %
                           (lang, E(slug), E(ppl[slug][lang])) for slug in credits(m))
        profiles = f'<p class="tv-profiles">{E(W["profile"])} · {names}</p>'
    place = '<p class="tv-where"><b>%s:</b> <span>%s</span></p>' % (E(W["where"]), E(m["place"][lang])) if m.get("place") else ""
    return ('<li id="m-%s" class="tv-m tv-s-%s"><p class="tv-mk"><span class="tv-when"><bdi>%s</bdi></span> <span class="tv-lane">%s</span></p>'
            '<h4>%s</h4>%s<p class="tv-what">%s</p><p class="tv-why"><b>%s:</b> %s</p>%s%s%s<p class="tv-src">%s%s</p></li>') % (
        E(m["id"]), m["status"], E(when(lang, W, m)), E(lanes[m["lane"]][lang]), E(m["who"][lang]), profiles + place, E(m["what"][lang]),
        E(W["why"]), E(m["why"][lang]), met, later, '<ul class="tv-rel">%s</ul>' % "".join(rel) if rel else "",
        src, prof)


def page(d, lang, *, suffix="", design="lanes", guide=""):
    # Filter before building either the dated list or the interactive graph.
    d = dict(d, moments=[m for m in d["moments"] if lang in languages(m)],
             links=[dict(l, kind=relation(l, lang)) for l in d["links"] if lang in languages(l)])
    W = d["words"][lang]
    rtl = lang == "fa"
    if design == "story":
        if not time_story.enabled(d, lang):
            raise ValueError("Story is unavailable for this build")
        body = time_story.render(d, lang, f"/{lang}/{SLUG}/", MAP_TEXT[lang], when, dg)
        return document(lang, W, body, design, suffix)
    lanes = {l["id"]: l for l in d["lanes"]}
    ms = sorted([m for m in d["moments"] if m.get("year") is not None], key=lambda m: (m["year"], m["id"]))
    undated = [m for m in d["moments"] if m.get("year") is None]
    by = {m["id"]: m for m in d["moments"]}
    ppl = {**people_names(), **d["profile_names"]} if profiles_enabled(lang) else people_ids()
    # the dated list, one heading per era
    cuts = list(d["eras"]) + [10 ** 6]
    groups = [[] for _ in cuts]
    for m in ms:
        groups[next(i for i, c in enumerate(cuts) if m["year"] < c)].append(m)
    lst = "".join('<section class="tv-era" aria-labelledby="tv-era-%d"><h3 class="tv-eh" id="tv-era-%d">%s</h3><ol role="list">%s</ol></section>' % (
        i, i, E(W["eras"][i]), "".join(moment(lang, W, d, m, by, lanes, ppl) for m in g)) for i, g in enumerate(groups) if g)
    if undated:
        lst += '<section class="tv-era"><h3 class="tv-eh">%s</h3><ol role="list">%s</ol></section>' % (E(W["unknown_h"]), "".join(moment(lang, W, d, m, by, lanes, ppl) for m in undated))
    today = "".join('<li><span class="tv-tk">%s · %s</span> <a href="%s">%s</a></li>' % (E(lanes[t["lane"]][lang]), E(W["kind_" + t["kind"]]), E(t["href"][lang]), E(t["text"][lang])) for t in d["today"])
    ui = MAP_TEXT[lang]
    legend = "".join('<li><svg class="tv-line" viewBox="0 0 40 14" width="40" height="14" aria-hidden="true">%s</svg>%s</li>' %
                     (LINES[k], E(W["link_" + k])) for k in LINK_KINDS
                     if any(l["kind"] == k for l in d["links"]))
    words = {k: W[k] for k in ("eras", "earlier", "today", "zoom_in", "zoom_out", "fit", "scrub",
                               "scrub_text", "prev", "next", "close", "bce", "stress", "view_label", "disputed")}
    words.update({key: value for key, value in W.items() if key.startswith("verb_")})
    data = dict(
        lang=lang, words={**words, **ui}, eras=d["eras"], end=int(str(d["read_on"])[:4]),
        lanes=[dict(id=l["id"], name=l[lang], short=ui.get(l["id"], l[lang])) for l in d["lanes"]],
        nodes=[dict(id=m["id"], lane=m["lane"], y=m["year"], n=m["short"][lang],
                    w=when(lang, W, m), k=m.get("weight", 2), st=W["status_" + m["status"]]) for m in ms],
        links=[dict(f=l["from"], t=l["to"], k=l["kind"], d=bool(l.get("disputed"))) for l in d["links"]])
    tabs = f"""<div class="tv-tabs" hidden>
    <button class="tv-tab" data-view="time" aria-pressed="true">{E(ui.get("map_tab", W["tab_time"]))}</button>
    <button class="tv-tab" data-view="list" aria-pressed="false">{E(ui.get("list_tab", W["tab_list"]))}</button>
  </div>"""
    story = ""
    if design in ("tree", "lanes") and time_story.enabled(d, lang):
        story = (f'<a class="tv-story" href="/{lang}/{SLUG}/design/story/">'
                f'{E(time_story.WORDS[lang]["name"])}</a>')
    hero = f"""
<header class="tv-hero">
  <h1>{E(W["h1"])}</h1>
  {story or tabs}
</header>
{tabs if story else ""}
"""
    options = "".join(f'<option value="{E(l["id"])}">{E(l["short"])}</option>' for l in data["lanes"])
    frontier = ""
    if design != "lanes":
        for kind in ("problem", "paper"):
            url = next(t["href"][lang] for t in d["today"] if t["kind"] == kind)
            frontier += f'<a href="{E(url)}">{E(W["kind_" + kind])}</a>'
    view = f"""<section class="tv-view" id="tv" hidden data-design="{E(design)}" aria-label="{E(W["view_label"])}">
  <p class="tv-hint" id="tv-help">{E(ui["instruction"])}</p>
  <div class="tv-main">
    <div class="tv-left">
      <div class="tv-top">
        <label class="tv-field">{E(ui["subject"])}
          <select class="tv-subject"><option value="">{E(ui["all"])}</option>{options}</select>
        </label>
        <bdi class="tv-range" dir="{("rtl" if rtl else "ltr")}" aria-live="polite"></bdi>
        <div class="tv-tools" dir="ltr"></div>
      </div>
      <div class="tv-stage" dir="ltr" role="group" tabindex="0" aria-label="{E(W["view_label"])}" aria-describedby="tv-help tv-keys">
        <div class="tv-lanes" aria-hidden="true"></div>
        <div class="tv-plot">
          <div class="tv-axis" aria-hidden="true"></div>
          <svg class="tv-routes" aria-hidden="true"></svg>
          <canvas class="tv-marks" aria-hidden="true"></canvas>
          <svg width="0" height="0" aria-hidden="true" class="tv-symbols"><defs>
            <marker id="tv-arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="4" markerHeight="4" orient="auto">
              <path d="M0 0L10 5L0 10Z"/>
            </marker>
          </defs></svg>
          <svg class="tv-edges" aria-hidden="true"></svg>
          <div class="tv-canvas"></div>
          <div class="tv-empty" hidden></div>
          <p class="tv-wheel" role="status" dir="{('rtl' if rtl else 'ltr')}" hidden>{E(ui["wheel"])}</p>
        </div>
      </div>
      <div class="tv-scrub" dir="ltr">
        <canvas aria-hidden="true"></canvas>
        <div class="tv-pin" aria-hidden="true"></div>
        <div class="tv-win" role="slider" tabindex="0" aria-label="{E(W["scrub"])}" aria-valuemin="0" aria-valuemax="100"></div>
      </div>
      <div class="tv-ends" dir="ltr">
        <button class="tv-first"><bdi>{E(ui.get("first", W["earlier"]))}</bdi></button>
        <button class="tv-place" dir="{("rtl" if rtl else "ltr")}" hidden></button>
        <button class="tv-last"><bdi>{E(ui.get("last", W["next"]))}</bdi></button>
      </div>
    </div>
    <aside class="tv-card" aria-labelledby="tv-selected" hidden></aside>
  </div>
  <div class="tv-below">
    <details class="tv-legend">
      <summary>{E(W["legend"])}</summary>
      {f'<p>{E(guide)}</p>' if guide else ''}
      <p id="tv-keys">{E(ui["keys"])}</p>
      <ul>{legend}</ul>
      <p>{E(ui["spacing"])}</p>
      <label><input type="checkbox" class="tv-linear"> {E(ui["linear"])}</label>
    </details>
    <div class="tx-today"><a href="#tv-today-h">{E(W["today"])}</a>{frontier}</div>
  </div>
</section>
"""
    body = hero + view + f"""<p class="tv-draft">{E(W["draft"])}</p>
<section class="tv-list" id="list" aria-labelledby="tv-list-h">
  <h2 id="tv-list-h">{E(W["list_h"])}</h2><p class="tv-sub">{E(W["list_sub"])}</p>{lst}
  <section class="tv-era tv-todaylist" aria-labelledby="tv-today-h">
    <h3 class="tv-eh" id="tv-today-h">{E(W["today_h"])}</h3>
    <p class="tv-sub">{E(W["today_sub"])}</p><ul>{today}</ul>
  </section>
</section>
<p class="tv-foot">{E(W["foot"])}</p>"""
    return document(lang, W, body, design, suffix, data)


def document(lang, W, body, design, suffix, data=None):
    rtl = lang == "fa"
    routes = design in ("tree", "metro")
    client = "time-story" if design == "story" else "timeview"
    extra = "time-explorer" if routes else ("time-story" if design == "story" else "")
    payload = ""
    if data is not None:
        encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        payload = f'<script type="application/json" id="tv-data">{encoded}</script>'
    alternates = (lang,) if design in ("story", "evidence") else LANGS
    return PAGE % dict(lang=lang, brand="علم باز" if rtl else "Open Science", dir="rtl" if rtl else "ltr", title=E(W["title"]), desc=E(W["lead"]), body=body,
                       font='<link rel="stylesheet" href="/assets/vazirmatn.css">\n' if rtl else "",
                       routes='<script src="/en/_app/time-explorer.js" defer></script>' if data else "",
                       extra_css=f'<link rel="stylesheet" href="/en/_app/{extra}.css">' if extra else "",
                       others="".join(f'<link rel="alternate" hreflang="{l}" href="/{l}/{SLUG}/{suffix}">' for l in alternates),
                       data=payload, client=f'<script src="/en/_app/{client}.js" defer></script>' if data or design == "story" else "")


PAGE = """<!DOCTYPE html>
<html lang="%(lang)s" dir="%(dir)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>%(title)s · %(brand)s</title>
<meta name="description" content="%(desc)s">
<!-- Science through time. AI draft, not reviewed by a person. -->
%(font)s<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/timeview.css">
%(extra_css)s%(others)s
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body>
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="tv-page" id="main">
%(body)s
</main>
%(data)s
%(routes)s%(client)s
</body>
</html>
"""


def build(dist):
    if __package__:
        from . import time_variants
    else:
        import time_variants
    d = load()
    errs = check(d)
    if errs:
        sys.exit("time view: site/map/history.yml has errors:\n  " + "\n  ".join(errs))
    made = []
    for lang in LANGS:
        if not os.path.isdir(os.path.join(dist, lang)):
            continue
        base = f"/{lang}/{SLUG}/"
        pages = list(time_variants.pages(d, lang, SLUG, page))
        if lang == "en":
            pages.append((base + "evidence/", evidence_page(d, lang)))
        for url, document in pages:
            # Keep design trials out of search even after source review.
            if lang == "en" and url in (base, base + "evidence/") and os.getenv("OSOS_TIME_INDEX") == "1":
                document = document.replace('<meta name="robots" content="noindex">', "", 1)
            out = os.path.join(dist, url.strip("/"))
            os.makedirs(out, exist_ok=True)
            with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as target:
                target.write(document)
            made.append(url)
    os.makedirs(os.path.join(dist, "en", "_app"), exist_ok=True)
    assets = ["timeview.css", "timeview.js", "time-explorer.css", "time-explorer.js"]
    if any(url.endswith("/design/story/") for url in made):
        assets.extend(["time-story.css", "time-story.js"])
    for f in assets:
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
