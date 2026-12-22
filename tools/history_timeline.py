"""The timeline on /en/what-is-science/ and /fa/what-is-science/ (docs/DESIGN-2026-12-16-SCIENCE-HISTORY.md, tickets H1-H3).
AI draft, not reviewed by a person. Called by tools/learn_pages.py:

    check()      validate site/learn/history-of-science.yml against the page text, the wiki and the people files (H1)
    inject(dist) write the cards under each era heading and the part labels under the definition list, as plain HTML (H2, H3)

Every word the reader sees is in `words` of the data file (en and fa). The code has none. The block is replaced on every build (idempotent).
The labels become buttons in shell/learn.js (H4); without JavaScript they are plain text.
"""
import html, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "site", "learn", "history-of-science.yml")
PAGE_MD = os.path.join(ROOT, "site", "what-is-science.md")
MARK = ("<!--osos-history-->", "<!--/osos-history-->")
e = html.escape
FAD = "۰۱۲۳۴۵۶۷۸۹"
GAP_MIN, IDEA_MAX = 200, 40
ALLOWED_KEYS = ("id", "era", "year", "who", "when", "idea", "more")


def load():
    import yaml
    with open(DATA, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def slug(t):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", t.lower())).strip("-")


def md_headings():
    with open(PAGE_MD, encoding="utf-8") as f:
        return [slug(m.group(1)) for m in re.finditer(r"^## (.+)$", f.read(), flags=re.M)]


def wiki_exists(w):
    return os.path.exists(os.path.join(ROOT, "site", "wiki", "wiki-%s.md" % w))


def check():
    """H1. Returns a list of fault strings; each names the step id."""
    errs = []
    if not os.path.exists(DATA):
        return ["history: %s is missing" % DATA]
    d = load()
    import people_of_science
    pids = people_of_science.ids()
    errs.extend(people_of_science.check())      # P1: the profiles file is validated here, so learn_pages.py --check covers it
    words = d.get("words") or {}
    for k in (words.get("en") or {}):
        if k == "fa_quote":
            continue
        for lg in ("en", "fa"):
            if not str((words.get(lg) or {}).get(k) or "").strip():
                errs.append("history: words.%s.%s is empty or missing" % (lg, k))
    if not str((words.get("fa") or {}).get("fa_quote") or "").strip():
        errs.append("history: words.fa.fa_quote is empty")
    parts = {p["key"]: p for p in d.get("parts", [])}
    for k, p in parts.items():
        for lg in ("en", "fa"):
            if not str(p.get(lg) or "").strip():
                errs.append("history: part %s has no %s label" % (k, lg))
    eras = {x["id"]: x for x in d.get("eras", [])}
    heads = md_headings()
    for x in d.get("eras", []):
        if x.get("anchor") not in heads:
            errs.append("history: era %s: anchor %r is not a heading of site/what-is-science.md" % (x["id"], x.get("anchor")))
        for lg in ("en", "fa"):
            for f in ("span", "title"):
                if not str((x.get(f) or {}).get(lg) or "").strip():
                    errs.append("history: era %s lacks %s.%s" % (x["id"], f, lg))
    ids = []
    for s in d.get("steps", []):
        sid = s.get("id") or "?"
        ids.append(sid)
        if s.get("era") not in eras:
            errs.append("history: step %s: era %r does not exist" % (sid, s.get("era")))
        if not isinstance(s.get("year"), int) or isinstance(s.get("year"), bool):
            errs.append("history: step %s: year is not a whole number" % sid)
        for f in ("who", "when", "idea", "more"):
            for lg in ("en", "fa"):
                if not str((s.get(f) or {}).get(lg) or "").strip():
                    errs.append("history: step %s: %s.%s is missing" % (sid, f, lg))
        if len(str((s.get("idea") or {}).get("en") or "").split()) > IDEA_MAX:
            errs.append("history: step %s: idea.en is longer than %d words" % (sid, IDEA_MAX))
        srcs = s.get("sources") or []
        if not srcs:
            errs.append("history: step %s has no source" % sid)
        for r in srcs:
            if not str(r.get("url") or "").startswith("https://") or not str(r.get("title") or "").strip():
                errs.append("history: step %s: a source needs a title and an https address (%r)" % (sid, r.get("url")))
        for a in s.get("adds") or []:
            if a not in parts:
                errs.append("history: step %s: adds %r is not a part" % (sid, a))
        for w in s.get("wiki") or []:
            if not wiki_exists(w):
                errs.append("history: step %s: wiki page %r does not exist in site/wiki/" % (sid, w))
        pe = s.get("person")
        if pe is not None and pe not in pids:
            errs.append("history: step %s: person %r has no profile in site/people-of-science.yml" % (sid, pe))
        for pe in s.get("people_also") or []:
            if pe not in pids:
                errs.append("history: step %s: people_also %r has no profile in site/people-of-science.yml" % (sid, pe))
        q = s.get("quote")
        if q:
            for lg in ("en", "fa"):
                if not str(q.get(lg) or "").strip() or not str((q.get("work") or {}).get(lg) or "").strip():
                    errs.append("history: step %s: quote needs %s text and work" % (sid, lg))
    if len(set(ids)) != len(ids):
        errs.append("history: a step id is used twice")
    for p in (d.get("arrives") or {}).get("parts", []):
        if p.get("key") not in parts:
            errs.append("history: arrives part %r is not in parts" % p.get("key"))
        if "from" in p:       # H3: one source of truth. The list is computed from the cards' `adds`; a typed copy would drift.
            errs.append("history: arrives part %s has a typed `from`; remove it (it is computed from `adds` of the steps)" % p.get("key"))
    for k in parts:
        if not any(k in (s.get("adds") or []) for s in d.get("steps", [])):
            errs.append("history: part %s is added by no step" % k)
    return errs


# ---- drawing ----

def dg(lg, s):
    return "".join(FAD[int(c)] if lg == "fa" and c.isdigit() else c for c in str(s))


def num(lg, n):
    return dg(lg, "{:,}".format(n)).replace(",", "٬" if lg == "fa" else ",")


def year_text(lg, W, y):
    return W["bce"].replace("{n}", dg(lg, -y)) if y < 0 else dg(lg, y)


def gap_years(a, b):
    n = b - a
    n = n // 100 * 100 if n >= 1000 else int(round(n / 50.0)) * 50
    return n


def wrap(lg, t, latin):
    """Escape. Latin phrases (the `latin` list of the data file) get lang=la; in Farsi every other Latin-script run is isolated (bdi, left to right)."""
    pats = [re.escape(x) for x in sorted(latin, key=len, reverse=True)]
    if lg == "fa":
        pats.append(r"[A-Za-z][A-Za-z0-9'’]*(?:[ .\-]+[A-Za-z0-9][A-Za-z0-9'’]*)*")
    if not pats:
        return e(str(t), quote=False)
    out, pos, t = [], 0, str(t)
    for m in re.finditer("|".join(pats), t):
        out.append(e(t[pos:m.start()], quote=False))
        g = e(m.group(0), quote=False)
        if m.group(0) in latin:
            out.append('<bdi lang="la" dir="ltr">%s</bdi>' % g if lg == "fa" else '<span lang="la">%s</span>' % g)
        else:
            out.append('<bdi dir="ltr">%s</bdi>' % g)
        pos = m.end()
    out.append(e(t[pos:], quote=False))
    return "".join(out)


def wiki_title(dist, lg, w):
    for g in (lg, "en"):
        f = os.path.join(dist, g, "wiki-%s" % w, "index.html")
        if os.path.exists(f):
            m = re.search(r"<title>(.*?)</title>", open(f, encoding="utf-8", errors="replace").read(), re.S)
            if m:
                return g, html.unescape(re.sub(r"\s*·\s*(?:Open Science|علم باز|OSOS)\s*$", "", m.group(1))).strip()
    return "en", w.replace("-", " ").capitalize()


PEOPLE = {}


def card(lg, W, s, parts, latin, dist):
    t = lambda v: wrap(lg, v[lg], latin)
    adds = "".join('<li><span class="hpart" data-part="%s">%s</span></li>' % (a, e(parts[a][lg])) for a in s.get("adds") or [])
    more = ['<p>%s</p>' % t(s["more"])]
    who = t(s["who"])
    if s.get("person") in PEOPLE:
        who = '<a href="/%s/people/%s/">%s</a>' % (lg, s["person"], who)
    q = s.get("quote")
    if q:
        note = '<p class="hnote">%s</p>' % e(W["fa_quote"]) if lg == "fa" and q.get("fa_note") else ""
        more.append('<blockquote class="hquote"><p>%s</p><footer>%s: %s</footer>%s</blockquote>' % (t(q), e(W["quote_from"]), t(q["work"]), note))
    if s.get("wiki"):
        links = []
        for w in s["wiki"]:
            g, ti = wiki_title(dist, lg, w)
            links.append('<a href="/%s/wiki-%s/"%s>%s</a>' % (g, w, "" if g == lg else ' hreflang="en" lang="en"', e(ti)))
        more.append('<p class="hwiki">%s %s</p>' % (e(W["wiki"]), "، ".join(links) if lg == "fa" else ", ".join(links)))
    more.append('<p class="hsrc">%s: %s</p>' % (e(W["sources"]), "; ".join('<a href="%s" rel="noopener">%s</a>' % (e(r["url"]), wrap(lg, r["title"], latin)) for r in s["sources"])))
    also = [x for x in s.get("people_also") or [] if x in PEOPLE]
    if also:
        more.append('<p class="hpeople">%s: %s</p>' % (e(W["people_also"]), ("، " if lg == "fa" else ", ").join(
            '<a href="/%s/people/%s/">%s</a>' % (lg, x, wrap(lg, PEOPLE[x]["name"][lg], latin)) for x in also)))
    if s.get("person") is None and not also:
        more.append('<p class="hnote">%s</p>' % e(W["no_profile"]))
    more.append('<p class="hnote">%s</p>' % re.sub(r"(claude-[a-z0-9-]+)", r"<bdi>\1</bdi>", e(W["draft"])))
    if s.get("place"):
        more.insert(0, '<p class="hplace">%s</p>' % t(s["place"]))
    place = ""
    return ('<li class="hcard" id="h-%s" data-step="%s"><p class="hyear">%s</p><div class="hbody">'
            '<p class="hwho"><strong>%s</strong></p><p class="hmeta">%s%s</p><p class="hidea">%s</p>'
            '<ul class="hadds" aria-label="%s">%s</ul>'
            '<details class="hmore"><summary>%s</summary><div class="hdetail">%s</div></details></div></li>'
            % (s["id"], s["id"], year_text(lg, W, s["year"]), who, t(s["when"]), place, t(s["idea"]), e(W["adds"]), adds, e(W["more"]), "".join(more)))


def from_adds(d):
    """H3: for each part, the ids of the steps that add it, in year order. The only list; computed from the cards."""
    steps = sorted(d["steps"], key=lambda s: s["year"])
    return {p["key"]: [s["id"] for s in steps if p["key"] in (s.get("adds") or [])] for p in d["parts"]}


def intro(d, lg):
    """H2: before the first era: what the labels are, in one line."""
    W = d["words"][lg]
    parts = ", ".join(p[lg] for p in d["parts"])
    return ('<div class="hintro"><p class="hlead">%s</p><p class="hlabels">%s</p></div>'
            % (e(W["lead"]), e(W["labels"].replace("{parts}", parts))))


def block(d, lg, dist):
    W = d["words"][lg]
    parts = {p["key"]: p for p in d["parts"]}
    latin = d.get("latin") or []
    steps = sorted(d["steps"], key=lambda s: s["year"])
    out, prev_year = [], None
    for i, era in enumerate(d["eras"]):
        mine = [s for s in steps if s["era"] == era["id"]]
        items = []
        if prev_year is not None and mine and mine[0]["year"] - prev_year >= GAP_MIN:
            items.append('<li class="hgap">%s</li>' % e(W["gap"].replace("{n}", num(lg, gap_years(prev_year, mine[0]["year"])))))
        items += [card(lg, W, s, parts, latin, dist) for s in mine]
        if mine:
            prev_year = mine[-1]["year"]
        out.append(MARK[0] + '<div class="hist" data-era="%s"><ol class="hlist" aria-label="%s">%s</ol></div>' % (era["id"], e(era["title"][lg]), "".join(items)) + MARK[1])
    frm = from_adds(d)
    bar = ('<div class="hparts" data-from="%s" data-marked="%s" data-clear="%s"><p class="hpick">%s</p><ul>%s</ul><p class="hstate" role="status" aria-live="polite"></p></div>'
           % (e(json.dumps(frm), quote=True), e(W["marked"]), e(W["clear"]), e(W["pick"]),
              "".join('<li><span class="hpart" data-part="%s">%s</span></li>' % (k, e(p[lg])) for k, p in parts.items())))
    return out, MARK[0] + bar + MARK[1]


def inject(dist):
    """Under each era heading of the page in en and fa. Returns the number of pages written."""
    d = load()
    import people_of_science
    PEOPLE.clear()
    PEOPLE.update({p["id"]: p for p in people_of_science.load().get("people") or []})
    heads = md_headings()
    n_era = len(d["eras"])
    n = 0
    for lg in ("en", "fa"):
        f = os.path.join(dist, lg, "what-is-science", "index.html")
        if not os.path.exists(f):
            continue
        t = open(f, encoding="utf-8", errors="surrogateescape").read()
        t = re.sub(re.escape(MARK[0]) + ".*?" + re.escape(MARK[1]), "", t, flags=re.S)
        h2s = [(m.start(), m.group(0)) for m in re.finditer(r"<h2\b[^>]*>(?:(?!</h2>).)*</h2>", t, flags=re.S)]
        # the page may start with the first era heading, so find it by position among the headings of the .md, not by its (Farsi) id
        first = next((i for i, (_, h) in enumerate(h2s) if 'id="%s"' % d["eras"][0]["anchor"] in h), None) if lg == "en" else None
        if lg == "fa":
            en = open(os.path.join(dist, "en", "what-is-science", "index.html"), encoding="utf-8", errors="replace").read()
            en_h = [m.group(0) for m in re.finditer(r"<h2\b[^>]*>(?:(?!</h2>).)*</h2>", en, flags=re.S)]
            first = next((i for i, h in enumerate(en_h) if 'id="%s"' % d["eras"][0]["anchor"] in h), None)
        if first is None:
            print("history_timeline: %s page has no heading %r (stale base build): timeline not added" % (lg, d["eras"][0]["anchor"]))
            continue
        if len(h2s) < first + n_era + 1:
            raise SystemExit("history_timeline: FAULT %s page has too few headings after %s" % (lg, d["eras"][0]["anchor"]))
        out, bar = block(d, lg, dist)
        ins = [(h2s[first][0], MARK[0] + intro(d, lg) + MARK[1])]
        for i in range(n_era):
            ins.append((h2s[first + i + 1][0], out[i]))
        end = t.find("</ol>", h2s[first + n_era][0])      # the definition list under the heading after the last era
        nxt = h2s[first + n_era + 1][0] if len(h2s) > first + n_era + 1 else len(t)
        if end < 0 or end > nxt:
            raise SystemExit("history_timeline: FAULT %s page: no numbered list under the definition heading" % lg)
        ins.append((end + 5, bar))
        for pos, s in sorted(ins, reverse=True):
            t = t[:pos] + s + t[pos:]
        t = t.replace("</body>", MARK[0] + '<link rel="stylesheet" href="/assets/osos-learn.css"><script src="/assets/osos-learn.js"></script>' + MARK[1] + "</body>", 1) if "osos-learn.css" not in t else t
        open(f, "w", encoding="utf-8", errors="surrogateescape").write(t)
        n += 1
    return n
