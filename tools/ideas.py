#!/usr/bin/env python3
"""The idea bank as data: DIST/api/ideas.json for the Explorer's ideas view (docs/PLAN-2026-12-11-PROFILES-IDEAS.md items 2 and 3). AI draft.

  ideas.py [DIST]       write DIST/api/ideas.json (default site/_build/staging/html). Stops with exit 1 on an idea without area or
                        sentence, a sentence over 140 characters, a lead id that is not in the graph, or a persona with an unknown level.
  ideas.py --check      the same checks, no file

Everything is read from files, nothing is named here: records, links, topics, proposals and goals from site/map/graph.yml; sentences from
site/decisions.md (tools/field.py's reader); wording overrides from site/map/ideas.yml; areas from site/map/areas.yml; people from
site/people/*.yml (the author's public name from data/profile.yml, never a real name); personas from site/personas.yml.
The file holds no e-mail, time of day or real name. Hidden lists (`show:` in a person's file) are left out.
"""
import datetime, json, os, re, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field  # noqa: E402  (its record reader and plain-sentence helpers)

MAX_SENTENCE = 140
BANK_KINDS = ("idea",)
BANK_AUDIENCE = ("general", "feature")
RELATED = [  # (link type, direction as written, heading): what the rows under "Related" are called
    ("depends-on", "out", "Needs"), ("part-of", "out", "Is part of"), ("addresses", "out", "Helps with"),
    ("supports", "out", "Helps with"), ("supersedes", "in", "Replaced by"), ("relates-to", "any", "Related"),
]


def load(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def plain_title(t):
    """a title without its code prefix ("Name P1: how ...") and with a capital letter"""
    t = re.sub(r"^\S+ [A-Z]\d+: ", "", t)
    return t[:1].upper() + t[1:]


def one_sentence(text):
    return field.shorten(text, 1, 400)


def build(errors):
    g = load("site/map/graph.yml")
    areas = load("site/map/areas.yml").get("areas") or []
    wording = load("site/map/ideas.yml")
    states = wording.get("states") or {}
    over = wording.get("ideas") or {}
    hide = set(wording.get("hidden") or [])      # record ids never shown in the bank (the author's call; plan section 6A3)
    personas = (load("site/personas.yml").get("personas")) or []
    levels = {l["id"] for l in load("site/levels.yml").get("levels") or []}
    m = field.Model()
    topics = m.topics
    # leads first: they may name records that are not ideas
    people_src = []
    pdir = os.path.join(ROOT, "site", "people")
    for f in sorted(os.listdir(pdir)):
        if f.endswith(".yml"):
            y = load("site/people/" + f)
            y.setdefault("id", f[:-4])
            people_src.append(y)
    leads = {k for y in people_src for k in (y.get("lead") or [])}
    for k in leads:
        if k not in m.recs:
            errors.append("lead %s is not a record in the graph" % k)
    bank = [k for k, r in m.recs.items() if (r["kind"] in BANK_KINDS and r.get("audience") in BANK_AUDIENCE and r["scope"] == "osos") or k in leads]
    areas_of = {a["id"]: set().union(*[m.narrower(t) for t in a["topics"] if t in topics]) for a in areas}
    for a in areas:
        for t in a["topics"]:
            if t not in topics:
                errors.append("area %s: topic %s is not in the graph" % (a["id"], t))
    # links, both ways
    out, inn = {}, {}
    for l in g.get("links") or []:
        out.setdefault(l["from"], []).append(l)
        inn.setdefault(l["to"], []).append(l)

    def title_of(k):
        o = over.get(m.recs[k]["id"]) if m.recs[k]["scope"] == "osos" else None
        return (o or {}).get("title") or m.recs[k]["title"]

    def area_of(k):
        r = m.recs[k]
        o = over.get(r["id"]) if r["scope"] == "osos" else None
        if o and o.get("area"):
            if o["area"] not in areas_of:
                errors.append("%s: area %s is not in site/map/areas.yml" % (k, o["area"]))
            return o["area"]
        best, bn = None, 0
        for a in areas:
            n = sum(1 for t in m.about.get(k, []) if t in areas_of[a["id"]])
            if n > bn:
                best, bn = a["id"], n
        return best

    def sentence_of(k):
        r = m.recs[k]
        o = over.get(r["id"]) if r["scope"] == "osos" else None
        if o and o.get("sentence"):
            return o["sentence"]
        sec = m.sections.get(r["id"]) if r["scope"] == "osos" else None
        return one_sentence(field.sentence_clean(sec["sentence"], m.title_of)) if sec else ""

    def why_of(k):
        r = m.recs[k]
        sec = m.sections.get(r["id"]) if r["scope"] == "osos" else None
        if not sec:
            return []
        out_ = []
        for lab in ("Why it matters", "Context", "Problem addressed"):
            if lab in sec["fields"]:
                t = field.sentence_clean(sec["fields"][lab], m.title_of)
                if t:
                    out_.append(field.shorten(t, 2, 300))
                    break
        return out_

    bankset = set(bank)
    ideas, by_area = [], {a["id"]: [] for a in areas}
    for k in bank:
        r = m.recs[k]
        a, s = area_of(k), sentence_of(k)
        if not a:
            errors.append("%s (%s): no area; add an about link to a topic of an area, or area: in site/map/ideas.yml" % (k, r["title"]))
        if not s:
            errors.append("%s (%s): no one-sentence summary; add sentence: in site/map/ideas.yml" % (k, r["title"]))
        elif len(s) > MAX_SENTENCE:
            errors.append("%s: the sentence is %d characters, at most %d" % (k, len(s), MAX_SENTENCE))
        rel, probs, hidden = {}, [], set()
        for l in out.get(k, []) + inn.get(k, []):
            other = l["to"] if l["from"] == k else l["from"]
            direction = "out" if l["from"] == k else "in"
            if other not in m.recs or (m.recs[other]["scope"] == "osos" and m.recs[other]["id"] in hide):
                continue
            orr = m.recs[other]
            if orr["kind"] in ("question", "problem") and orr.get("audience") in ("general", "feature"):
                if other not in probs:
                    probs.append(other)
                continue
            if not (m.visible(other) or other in bankset) or other in hidden:
                continue
            for t, d, head in RELATED:
                if l["type"] == t and d in (direction, "any"):
                    row = {"id": other, "title": title_of(other), "bank": other in bankset}
                    if row not in rel.setdefault(head, []) and all(row["id"] != x["id"] for h in rel.values() for x in h):
                        rel[head].append(row)
                    break
        props = [{"title": p["title"], "status": p.get("status") or "", "slug": p["slug"]} for p in g.get("proposals") or [] if k in (p.get("addresses") or [])]
        replies = len(field.replies_for(field.slug_of(r["scope"], r["id"])))
        why = why_of(k)
        why_rows = ([{"kind": "why", "text": w} for w in why]
                    + [{"kind": "problem", "id": p, "text": plain_title(m.recs[p]["title"]), "open": m.recs[p].get("status") == "open"} for p in probs][:10])
        item = {"id": k, "title": title_of(k), "sentence": s, "area": a, "state": states.get(r.get("status") or "", (r.get("status") or "").capitalize()),
                "why": why_rows, "related": [{"head": h, "rows": rows[:10]} for h, rows in rel.items()],
                "open_questions": sum(1 for p in probs if m.recs[p].get("status") == "open"), "proposals": props, "replies": replies}
        ideas.append(item)
        if a in by_area:
            by_area[a].append(k)
    order = {k: i for i, k in enumerate(bank)}
    for a in by_area:
        by_area[a].sort(key=lambda k: (-[i for i in ideas if i["id"] == k][0]["open_questions"], order[k]))
    out_areas = [{"id": a["id"], "title": a["title"], "sentence": a["sentence"], "ideas": by_area[a["id"]]} for a in areas if by_area[a["id"]]]
    # people
    goals = {x["id"]: x for x in g.get("goals") or []}
    projs = {p["slug"]: p for p in g.get("projects") or []}
    author_name = field.profile_name()
    people = []
    for y in people_src:
        sh = y.get("show") or {}
        name = y.get("display_name")
        if y.get("author"):
            if not author_name:
                errors.append("%s is the author but data/profile.yml has no pseudonym (tools/chipin.py profile-init)" % y["id"])
            name = author_name or name
        if not name:
            continue
        ld = [k for k in (y.get("lead") or []) if k in bankset][:7]
        v = goals.get(y.get("vision") or "")
        if y.get("vision") and not v:
            errors.append("%s: vision %s is not a goal in the graph" % (y["id"], y["vision"]))
        people.append({"id": y["id"], "slug": slug(name), "name": name, "author": bool(y.get("author")),
                       "about": (y.get("about") or None) if sh.get("about", True) else None,
                       "vision": {"title": v["title"], "statement": v["statement"]} if v else None, "lead": ld,
                       "projects": [{"slug": s_, "title": projs[s_]["title"]} for s_ in (y.get("projects") or []) if s_ in projs][:10] if sh.get("projects", True) else []})
    for p in personas:
        if p.get("level") not in levels:
            errors.append("persona %s: level %r is not in site/levels.yml" % (p["id"], p.get("level")))
        if not os.path.isdir(os.path.join(ROOT, "locales", p["language"])) and p["language"] != "en":
            errors.append("persona %s: language %r has no folder in locales/" % (p["id"], p["language"]))
    return {"generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "note": "The idea bank, generated from the record. AI drafts; preview only.",
            "areas": out_areas, "ideas": ideas, "people": people,
            "personas": [{k: p.get(k) for k in ("id", "label", "level", "language", "surfaces", "may")} for p in personas]}


def main(argv):
    check = "--check" in argv
    rest = [a for a in argv if not a.startswith("--")]
    dist = rest[0] if rest else os.path.join(ROOT, "site", "_build", "staging", "html")
    errors = []
    data = build(errors)
    if errors:
        print("ideas: %d problem(s):" % len(errors), file=sys.stderr)
        for x in errors:
            print("  - " + x, file=sys.stderr)
        sys.exit(1)
    if check:
        print("ideas: OK (%d ideas, %d areas, %d people)" % (len(data["ideas"]), len(data["areas"]), len(data["people"])))
        return
    api = os.path.join(dist, "api")
    os.makedirs(api, exist_ok=True)
    json.dump(data, open(os.path.join(api, "ideas.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("ideas: wrote %s/ideas.json (%d ideas, %d areas)" % (api, len(data["ideas"]), len(data["areas"])))


if __name__ == "__main__":
    main(sys.argv[1:])
