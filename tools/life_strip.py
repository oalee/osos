#!/usr/bin/env python3
"""The life strip of an idea or a problem: Brought, Evidence, Doubted, Carried on (docs/SYSTEM-REDESIGN-2026-12-17.md 3.2, slice 4).
AI draft, not reviewed by a person.

One data function for every page that shows the strip (the Explorer record page, the static record page, the problem page).
It reads only what the record already holds: the graph of tools/ideas.py (nodes and typed edges), the proposed idea -> problem links
of site/map/idea-problem-links.yml (already on the idea node as `answers_proposed`), the challenges of readers and the problem files.
An empty step stays empty; nothing is invented. The words live in site/map/life-strip.yml (English and Farsi).

  idea_strip(node, by, edges)   -> {"steps": [{"id", "items": [item, ...], "more": n}, ...]} for one idea node
  problem_strip(d)              -> the same for one problem file (site/problems/<id>.yml, already loaded)
  attach(data)                  put `life` on every idea node of the graph-views data and `life_words` on the data (tools/ideas.py calls this)

An item is {rel, title?, title_fa?, id?, href?, proposed?, date?, why?, model?, by?}: `rel` is a key of `rel` in the words file;
`id` is a graph id (the Explorer opens it), `href` a path with {lang} for a page outside the graph (a person, a problem).
Never shown: record numbers (the item has the title only).
"""
import os, re
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEPS = ("brought", "evidence", "doubted", "carried")
CAP = 6      # items shown in a step; the rest is counted ("and 3 more")


def words():
    with open(os.path.join(ROOT, "site/map/life-strip.yml"), encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _step(id_, items, cap=CAP):
    return {"id": id_, "items": items[:cap], "more": max(0, len(items) - cap)}


def _item(rel, n=None, **kw):
    it = {"rel": rel}
    if n is not None:
        it["title"] = n.get("title")
        if n.get("title_fa"):
            it["title_fa"] = n["title_fa"]
        it["id"] = n["id"]
    it.update({k: v for k, v in kw.items() if v not in (None, "", False)})
    return it


def _person_href(p):
    """a person's page by the file their record comes from (site/people/<stem>.yml, shown at /<lang>/people/<stem>/)"""
    f = p.get("file") or ""
    return "/{lang}/people/%s/" % os.path.basename(f)[:-4] if f.endswith(".yml") else None


def idea_strip(n, by, edges):
    """n: the idea node; by: {id: node}; edges: [[from, type, to], ...] (the graph of tools/ideas.py)"""
    out = [e for e in edges if e[0] == n["id"] and e[2] in by]
    inn = [e for e in edges if e[2] == n["id"] and e[0] in by]
    hist = sorted((h.get("date") or "" for h in n.get("history") or [] if h.get("date")))
    date = hist[0] if hist else ((n.get("origin") or [{}])[0].get("date") or None)

    # Brought: by whom and when, what it came from, which problem it is for (a proposed link is marked proposed)
    brought = []
    persons = [by[b] for a, t, b in out if t == "by" and by[b]["kind"] == "person"]
    ai = next((re.search(r"raised by AI(?: \(([^)]+)\))?", h.get("text") or "") for h in n.get("history") or [] if re.search(r"raised by AI", h.get("text") or "")), None)
    if persons and not ai:   # an explicit "raised by AI" in the history is never overridden by a person edge (BUGHUNT-01 item 12)
        brought += [_item("raised_by", p, href=_person_href(p), date=date) for p in persons]
    else:
        brought.append(_item("raised_ai", model=(ai.group(1) if ai else None), date=date))
    brought += [_item("came_from", by[a]) for a, t, b in inn if t == "led-to" and by[a]["kind"] == "idea"]
    for l in n.get("answers_proposed") or []:
        if l.get("state") == "rejected":
            continue
        brought.append({"rel": "for_problem", "title": l.get("problem_title") or l["problem"], "title_fa": l.get("problem_title_fa"), "href": "/{lang}/problems/%s/" % l["problem"],
                        "proposed": l.get("state") != "accepted", "why": l.get("why")})
        brought[-1] = {k: v for k, v in brought[-1].items() if v not in (None, "", False)}

    # Evidence: sourced claims, research written about it, and what was tried
    evidence = [{"rel": "claim", "title": c.get("text")} for c in n.get("claims") or [] if c.get("text")]
    evidence += [_item("research", by[b]) for a, t, b in out if t == "about" and by[b]["kind"] == "research"]
    evidence += [_item("tried", by[a], state=by[a].get("stage")) for a, t, b in inn if t == "tested" and by[a]["kind"] == "exploration"]

    # Doubted: challenges on record, what contradicts it, questions still open around it
    doubted = []
    for c in n.get("challenges") or []:
        ans = c.get("answer")
        doubted.append({k: v for k, v in {"rel": "challenge_answered" if ans else "challenge", "by": c.get("by") or None, "title": (c.get("text") or "")[:160], "date": c.get("date")}.items() if v})
    doubted += [_item("contradicts", by[o]) for a, t, b in out + inn if t == "contradicts" for o in ((b,) if a == n["id"] else (a,))]
    seen = set()
    for a, t, b in out + inn:
        o = b if a == n["id"] else a
        if t in ("depends-on", "relates-to") and by[o]["kind"] == "question" and by[o].get("stage") == "open" and o not in seen:
            seen.add(o)
            doubted.append(_item("open_question", by[o]))

    # Carried on: what came from it, what builds on it, what made it real, what was decided, the state it is in
    carried = []
    if n.get("stage") in ("underway", "built"):
        carried.append({"rel": "stage_" + n["stage"]})
    carried += [_item("led_to", by[b]) for a, t, b in out if t == "led-to" and by[b]["kind"] == "idea"]
    carried += [_item("built_on", by[a]) for a, t, b in inn if t == "depends-on" and by[a]["kind"] == "idea"]
    carried += [_item("implemented", by[a]) for a, t, b in inn if t == "implements" and by[a]["kind"] == "feature"]
    carried += [_item("proposal", by[a], proposed=by[a].get("stage") == "proposed") for a, t, b in inn if t == "answers" and by[a]["kind"] == "proposal"]
    carried += [_item("decision", by[a], proposed=by[a].get("stage") == "proposed") for a, t, b in inn if t == "relates-to" and by[a]["kind"] == "decision"]
    carried += [_item("project", by[a]) for a, t, b in inn if t == "relates-to" and by[a]["kind"] == "project"]
    return {"steps": [_step("brought", brought), _step("evidence", evidence), _step("doubted", doubted), _step("carried", carried)]}


def _short(t, n=120):
    t = " ".join(str(t or "").split())
    if len(t) <= n:
        return t
    cut = t.rfind(" ", 0, n)
    # no space to cut at (one long word): hard cut, leaving room for the ellipsis so the result is never longer than n
    return (t[:cut] if cut > 0 else t[: n - 1]).rstrip(",;:") + "…"


def problem_strip(d, ideas=(), proposal_titles=None):
    """d: a problem file (site/problems/<id>.yml); ideas: [{title, title_fa?, href, state, why?}] the ideas linked to it (site/map/idea-problem-links.yml,
    state accepted or proposed); proposal_titles: {slug: title}. Raised-by is the file's own line; facts with a source are the evidence; a position
    with arguments against it is a doubt; proposals and ideas are what carries it on."""
    clean = lambda it: {k: v for k, v in it.items() if v not in (None, "", False)}
    brought = [clean({"rel": "raised_by", "title": d.get("raised_by"), "title_fa": d.get("raised_by_fa")})] if d.get("raised_by") else []
    evidence = [clean({"rel": "fact", "title": _short(f["text"]), "title_fa": _short(f.get("text_fa")) if f.get("text_fa") else None, "href": "#known"})
                for f in d.get("facts") or [] if f.get("text") and (f.get("source") or {}).get("url")]
    doubted = [clean({"rel": "against", "title": _short(s["text"]), "title_fa": _short(s.get("text_fa")) if s.get("text_fa") else None, "href": "#views"})
               for s in d.get("statements") or [] if s.get("text") and any(a.get("text") for a in s.get("against") or [])]
    titles = proposal_titles or {}
    carried = [clean({"rel": "proposal", "title": titles.get(p["slug"]) or p["slug"], "href": "/{lang}/%s/" % p["slug"]}) for p in d.get("proposals") or [] if p.get("slug")]
    carried += [clean({"rel": "idea_for", "title": i.get("title"), "title_fa": i.get("title_fa"), "href": i.get("href"), "proposed": i.get("state") != "accepted", "why": i.get("why")}) for i in ideas]
    return {"steps": [_step("brought", brought), _step("evidence", evidence, 3), _step("doubted", doubted, 3), _step("carried", carried)]}


def attach(data):
    by = {n["id"]: n for n in data["nodes"]}
    probs = _problem_titles()
    for n in data["nodes"]:
        if n.get("kind") == "idea":
            for l in n.get("answers_proposed") or []:
                t = probs.get(l["problem"])
                if t:
                    l["problem_title"], l["problem_title_fa"] = t
            n["life"] = idea_strip(n, by, data["edges"])
    data["life_words"] = words()


def _problem_titles():
    d, out = os.path.join(ROOT, "site/problems"), {}
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if f.endswith(".yml"):
            y = yaml.safe_load(open(os.path.join(d, f), encoding="utf-8")) or {}
            out[y.get("id") or f[:-4]] = (y.get("title"), y.get("title_fa"))
    return out


def render_html(strip, lang="en", problem=False):
    """the strip as the same HTML the reader draws (reader/src/components/LifeStrip.astro); used by tools/problems.py"""
    import html
    e = html.escape
    all_ = words()
    W = all_.get(lang) or all_["en"]
    fa = lang == "fa"
    digits = "۱۲۳۴" if fa else "1234"
    o = ['<section class="life" aria-labelledby="life-h"%s><h2 id="life-h" class="life-title">%s</h2><ol class="life-steps">' % (' dir="rtl"' if fa else "", e(W["title_problem" if problem else "title"]))]
    for i, s in enumerate(strip["steps"]):
        st = W["steps"][s["id"]]
        o.append('<li class="life-step%s"><p class="life-head"><span class="life-n" aria-hidden="true">%s</span> <b>%s</b></p>' % (" is-empty" if not s["items"] else "", digits[i], e(st["label"])))
        if not s["items"]:
            o.append('<p class="life-none">%s</p></li>' % e(st["empty"]))
            continue
        o.append('<ul class="life-items">')
        for it in s["items"]:
            t = (it.get("title_fa") if fa else None) or it.get("title")
            h = it.get("href", "").replace("{lang}", lang) if it.get("href") else None
            rel = W["rel"]["raised_ai_model"].replace("{model}", it["model"]) if it["rel"] == "raised_ai" and it.get("model") else W["rel"].get(it["rel"], it["rel"]).replace("{by}", it.get("by") or "")
            en = ' lang="en" dir="ltr"' if fa and not it.get("title_fa") else ""
            o.append('<li><span class="life-rel">%s</span> %s%s%s%s</li>' % (
                e(rel), ('<a href="%s"%s>%s</a>' % (e(h), en, e(t)) if h else "<span%s>%s</span>" % (en, e(t))) if t else "",
                ' <span class="life-prop">%s</span>' % e(W["proposed"]) if it.get("proposed") else "",
                ' <span class="life-date" dir="ltr">%s</span>' % e(it["date"]) if it.get("date") and it["rel"].startswith("raised") else "",
                '<span class="life-why">%s</span>' % e(it["why"]) if it.get("why") else ""))
        if s["more"]:
            o.append('<li class="life-more">%s</li>' % e(W["more"].replace("{n}", str(s["more"]))))
        o.append("</ul></li>")
    o.append("</ol></section>")
    return "".join(o)
