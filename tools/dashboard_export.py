#!/usr/bin/env python3
"""Write /en/dashboard/ and /fa/dashboard/: a read-only view of what waits for the steward and what was decided
(docs/DESIGN-2026-12-12-VERSIONS.md section 4, ticket V5). Python standard library and PyYAML.

  dashboard_export.py [DIST]            default site/_build/staging/html
  dashboard_export.py --fields          list, for every item, the fields that are printed (for the coordinator to read before the page is shown)

Source: dev/options.yml only. No other dashboard file is read. THE ALLOW-LIST below is the only place that says what is printed: a new
field of an item stays hidden until it is added here. Never printed: item ids, the account name of a pick (printed as "the author"),
raw notes (feedback, note, reason: only the edited `reason_public` is printed), local paths, addresses of this machine, audio and
video, urls, screenshots. `publish: false` leaves an item out; `publish: title-only` prints the title and its state only.
After writing, the privacy gate of publish.sh (the private word list and the generic mail, account and secret patterns) and a check for paths, local
addresses and ids run on the text; a hit stops the export and nothing is written. Waiting, Applied by AI as a default (awaiting the
steward), Decided and Closed are the four lists. Only the steward decides, and only on his own machine: there is nothing to click."""
import html, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import versions_lib as L
import topbar_nav

E = lambda s: html.escape(str(s), quote=True)
ITEM_FIELDS = ("title", "title_fa", "goal", "goal_fa", "reason_public", "reason_public_fa", "date", "publish", "applied_default", "added_by", "version", "status", "current", "options")
OPTION_FIELDS = ("name", "name_fa", "summary", "summary_fa", "pros", "pros_fa", "cons", "cons_fa")
AI_BY = ("claude", "fable", "sonnet", "opus", "haiku", "ai")
BAD = [(re.compile(r"/home/|/Users/|[A-Z]:\\\\|127\.0\.0\.1|localhost|\b192\.168\.|\.local\b"), "a local path or address"), (re.compile(r"\b[OADRSFEI]-\d{3}\b"), "an item id")]


def is_ai(by):
    return str(by or "").lower().startswith(AI_BY)


def date_of(it):
    c = it.get("current") or {}
    if it.get("date"):
        return str(it["date"])
    if c.get("at"):
        return str(c["at"])[:10]
    fb = [f for f in it.get("feedback") or [] if f.get("action") == "use" and not f.get("undone")]
    return str(fb[-1].get("at") or fb[-1].get("date") or "")[:10] if fb else ""


def classify(it):
    c = it.get("current") or {}
    if it.get("applied_default"):
        return "applied"
    if it.get("status") == "dropped":
        return "closed"
    if it.get("status") == "picked" and c.get("option") and not is_ai(c.get("by")):
        return "decided"
    return "waiting"


TITLES = {}   # id -> English title, so an id written inside a text is printed as the item's title, never as the id
PATH = re.compile(r"\b(?:docs|site|tools|dev|dashboard|projects|shell|explorer|study|paper|video)/[\w./*-]+")   # repository paths are not shown
LOCAL = re.compile(r"(?:/home/|/Users/|/tmp/)[\w./-]*|\b127\.0\.0\.1\S*|\blocalhost\S*")
ID = re.compile(r"\b[OADRSFEI]-\d{3}\b")


def scrub(t):
    if isinstance(t, list):
        return [scrub(x) for x in t]
    if not isinstance(t, str):
        return t
    t = LOCAL.sub("a local file", PATH.sub("a document in the project repository", t))
    t = ID.sub(lambda m: "\u201c%s\u201d" % ID.sub("", TITLES[m.group(0)]).strip() if m.group(0) in TITLES else "another item", t)
    return L.brand.prose(t, "fa" if "اوسوس" in t else "en")


def text(it, key, lang):
    """(text, is_english_fallback)"""
    if lang == "fa" and it.get(key + "_fa"):
        return scrub(it[key + "_fa"]), False
    return scrub(it.get(key)), lang == "fa"


def opt_name(it, oid, lang):
    for o in it.get("options") or []:
        if o.get("id") == oid:
            return text(o, "name", lang)
    return None, False


def span(t, fb):
    return '<span lang="en" dir="ltr">%s</span>' % E(t) if fb else E(t)


def render_item(it, kind, lang, W, versions):
    D = W["dashboard"]
    tt, fb = text(it, "title", lang)
    s = '<li class="it" id="%s"><h3>%s</h3>' % (L.slug(it.get("title")), span(tt, fb))
    if it.get("publish") == "title-only":
        return s + '<p class="m">%s</p></li>' % E(L.tr(D["title_only"], lang))
    g, gfb = text(it, "goal", lang)
    if g:
        s += '<p><b>%s</b> %s</p>' % (E(L.tr(D["goal"], lang)), span(g, gfb))
    opts = it.get("options") or []
    if opts:
        s += "<h4>%s</h4><ul class=\"opts\">" % E(L.tr(D["choices"], lang))
        for o in opts:
            n, nfb = text(o, "name", lang)
            sm, sfb = text(o, "summary", lang)
            s += "<li><b>%s</b>" % span(n, nfb)
            if sm:
                s += ": " + span(sm, sfb)
            for k, lab in (("pros", "pros"), ("cons", "cons")):
                v = scrub(o.get(k + "_fa") if lang == "fa" and o.get(k + "_fa") else o.get(k))
                if v:
                    s += '<br><i>%s</i> %s' % (E(L.tr(D[lab], lang)), span("; ".join(map(str, v)), lang == "fa" and not o.get(k + "_fa")))
            s += "</li>"
        s += "</ul>"
    c = it.get("current") or {}
    if kind in ("waiting", "applied") and c.get("option"):
        n, nfb = opt_name(it, c["option"], lang)
        if n:
            s += '<p class="m">%s</p>' % E(L.tr(D["meanwhile"], lang, x=n)) if not nfb else '<p class="m">%s</p>' % E(L.tr(D["meanwhile"], lang, x=n)) + ""
    if kind == "decided":
        n, nfb = opt_name(it, c.get("option"), lang)
        if n:
            s += '<p><b>%s</b></p>' % E(L.tr(D["chosen"], lang, x=n))
        s += '<p class="m">%s</p>' % E(L.tr(D["decided_by"], lang, who=L.tr(D["the_author"], lang), d=date_of(it)))
    rp, rfb = text(it, "reason_public", lang)
    if rp:
        s += '<p><b>%s</b> %s</p>' % (E(L.tr(D["reason"], lang)), span(rp, rfb))
    meta = []
    if kind != "decided" and is_ai(c.get("by")) and str(c.get("by")).startswith("claude"):
        meta.append(L.tr(D["made_by"], lang, who=c["by"], d=date_of(it)).rstrip(" ,،"))
    if it.get("added_by"):
        meta.append(L.tr(D["added_by"], lang))
    if meta:
        s += '<p class="m">%s</p>' % E(" ".join(meta))
    v = it.get("version")
    if v and v in versions:
        pg, vid = v.split("/", 1)
        s += '<p><a href="%s">%s</a> · <a href="%s/versions/compare/?page=%s&amp;a=live&amp;b=%s">%s</a></p>' % (
            E(versions[v]), E(L.tr(D["try"], lang)), "/fa" if lang == "fa" else "", E(pg), E(vid), E(L.tr(W["page"]["compare_live"], lang)))
    return s + "</li>"


CSS = """body{font:17px/1.55 system-ui,sans-serif;margin:0;color:var(--ob-text);background:var(--ob-bg)}main{max-width:50rem;margin:0 auto;padding:1rem 1.2rem 3rem}
h2{margin:2rem 0 .4rem;border-bottom:1px solid var(--ob-line);padding-bottom:.2rem}h3{margin:.2rem 0}h4{margin:.6rem 0 .2rem}ul{list-style:none;padding:0}
li.it{border:1px solid var(--ob-line);border-radius:10px;padding:.7rem 1rem;margin:.7rem 0}li.it p{margin:.3rem 0}ul.opts{margin:.2rem 0}ul.opts li{margin:.35rem 0;padding-inline-start:.8rem;border-inline-start:3px solid var(--ob-line)}
.m{font-size:.9rem;opacity:.8}.first{border-inline-start:4px solid var(--ob-accent);padding:.4rem .9rem;margin:1rem 0;font-weight:600}a{color:var(--ob-accent)}
"""
GROUPS = (("waiting", "waiting_h", None), ("applied", "applied_h", "applied_intro"), ("decided", "decided_h", None), ("closed", "closed_h", "closed_intro"))


def build(lang, items, W, versions, dist=None):
    D = W["dashboard"]
    by = {k: [] for k, _, _ in GROUPS}
    for it in items:
        by[classify(it)].append(it)
    by["decided"].sort(key=lambda i: date_of(i), reverse=True)
    out = ""
    for k, h, intro in GROUPS:
        out += '<section aria-labelledby="g-%s"><h2 id="g-%s">%s</h2>' % (k, k, E(L.tr(D[h], lang)))
        if intro and by[k]:
            out += '<p class="m">%s</p>' % E(L.tr(D[intro], lang))
        if not by[k]:
            if k == "waiting":
                out += "<p>%s</p>" % E(L.tr(D["waiting_empty"], lang))
        out += "<ul>" + "".join(render_item(i, k, lang, W, versions) for i in by[k]) + "</ul></section>"
        if not by[k] and k != "waiting":
            out = out.replace('<section aria-labelledby="g-%s"><h2 id="g-%s">%s</h2><ul></ul></section>' % (k, k, E(L.tr(D[h], lang))), "")
    return ('<!doctype html><html lang="%s" dir="%s"><head><meta charset="utf-8">' + topbar_nav.THEME +
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="color-scheme" content="light dark"><title>%s</title>'
            '<link rel="alternate" hreflang="en" href="/en/dashboard/"><link rel="alternate" hreflang="fa" href="/fa/dashboard/">'
            + topbar_nav.nav(lang, dist) + topbar_nav.TAG + '<style>%s</style></head><body>' +
            topbar_nav.fallback(lang) + '<main>'
            '<h1>%s</h1><p class="first">%s</p><p class="m">%s</p>%s'
            '<p><a href="%s/versions/">%s</a></p><script src="/osos-version-bar.js" defer></script></main></body></html>') % (
        lang, "rtl" if lang == "fa" else "ltr", E(L.tr(D["title"], lang)), CSS, E(L.tr(D["title"], lang)), E(L.tr(D["first_line"], lang)),
        E(L.tr(D["note_lang"], lang)) if lang == "fa" else "", out, "/fa" if lang == "fa" else "", E(L.tr(D["back"], lang)))


def privacy(out, label):
    """the privacy gate of publish.sh on a written page, plus paths, local addresses and ids"""
    bad = []
    words = os.path.join(L.ROOT, ".privacy-words.txt")
    if os.path.exists(words):
        for w in open(words, encoding="utf-8").read().splitlines():
            if w.strip() and w.strip() not in ("User" + "name:", "pass" + "word") and w.lower() in out.lower():
                bad.append("a word of the private list")
    for pat in ("@" + "gm" + "ail", "User" + "name:", "pass" + "word"):
        if pat.lower() in out.lower():
            bad.append(pat)
    body = re.sub(r"<style>.*?</style>", "", out, flags=re.S)
    for rx, name in BAD:
        if rx.search(body):
            bad.append(name)
    return ["%s: %s" % (label, b) for b in bad]


def main(argv):
    items = L.yaml.safe_load(open(os.path.join(L.ROOT, "dev", "options.yml"), encoding="utf-8")) or []
    items = [i for i in items if i.get("publish") is not False]
    W = L.words()
    TITLES.update({i["id"]: i.get("title") for i in items if i.get("title")})
    if "--fields" in argv:
        for it in items:
            k = classify(it)
            title_only = it.get("publish") == "title-only"
            shown = ["title"] + ([] if title_only else [f for f in ("goal", "reason_public") if it.get(f)] + (["options: " + ", ".join(f for f in OPTION_FIELDS if any(o.get(f) for o in it.get("options") or []))] if it.get("options") else []) + (["current option name"] if it.get("current") else []) + ["date"])
            hidden = [f for f in it if f not in ITEM_FIELDS and f != "id"]
            print("%s [%s]%s\n   printed: %s\n   hidden: %s" % (it["id"], k, " title-only" if title_only else "", "; ".join(shown), ", ".join(hidden) or "-"))
        return 0
    rest = [a for a in argv if not a.startswith("--")]
    dist = rest[0] if rest else os.path.join(L.BUILD, "staging", "html")
    versions = {}
    for e in L.entries():
        if e["state"] != "live" and e.get("stored", True):
            versions["%s/%s" % (e["page"], e["id"])] = "/v/%s/%s/" % (e["page"], e["id"])
    pages, problems = {}, []
    for lang in L.LANGS:
        pages[lang] = build(lang, items, W, versions, dist)
        problems += privacy(pages[lang], lang)
    if problems:
        print("dashboard_export: STOPPED, nothing written:\n  " + "\n  ".join(problems), file=sys.stderr)
        return 1
    for lang, out in pages.items():
        d = os.path.join(dist, lang, "dashboard")
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(out)
    print("dashboard export: %d items, written to /en/dashboard/ and /fa/dashboard/" % len(items))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
