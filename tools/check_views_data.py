#!/usr/bin/env python3
"""Check the data behind the Explorer's views: infrastructures, features, stories and flows, and the research they cite. AI draft.

  check_views_data.py                 check everything; exit 1 on the first run that finds an error, all errors listed
  check_views_data.py --built DIR     also check that every `where: url` exists in a built site (e.g. site/_build/staging/html)
  check_views_data.py --counts        print the counts per file (after the checks)
  check_views_data.py --mint KIND     print the next free id for KIND (feature | story | flow); ids are never reused

Files: site/map/infrastructures.yml, site/map/features.yml, site/map/stories.yml, site/projects/osos/research/*.yml.
A dangling link is an error: an infrastructure, role, persona, feature, record (scope/id in site/map/graph.yml), deliverable
(project/id in site/projects/<project>/deliverables.yml), school (a topic in graph.yml), research topic or claim, or a file path
that does not exist. Also errors: a duplicate id, an unknown status, a feature from docs/FEATURES.md that is missing (F-001 to F-042),
an infrastructure or persona that no feature, story or flow covers, a broken step in a flow without its reason, and a research claim
without a source that says what was read. Nothing is named in this code: the lists come from the files.
"""
import glob, os, re, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = "site/map"
RESEARCH = "site/projects/osos/research"
FROM_FEATURES_MD = 42          # F1 to F42 in docs/FEATURES.md, kept as F-001 to F-042
PREFIX = {"feature": ("F", "features"), "story": ("U", "stories"), "flow": ("FL", "flows")}


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def lst(x):
    return x if isinstance(x, list) else ([] if x is None else [x])


class Check:
    def __init__(self):
        self.errors = []

    def err(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def ids(self, rows, where, pattern=None):
        seen = set()
        for r in rows:
            i = r.get("id")
            if not i:
                self.err(where, f"a row has no id: {str(r)[:60]}")
            elif i in seen:
                self.err(where, f"duplicate id {i}")
            elif pattern and not re.fullmatch(pattern, str(i)):
                self.err(where, f"id {i} does not match {pattern}")
            seen.add(i)
        return seen

    def refs(self, where, field, values, known, what):
        for v in lst(values):
            if v not in known:
                self.err(where, f"{field}: {v!r} is not a known {what}")


def research_index(c):
    """topic -> set of claim ids; also checks each research file"""
    out = {}
    g_topics = {t["id"] for t in load(f"{MAP}/graph.yml").get("topics") or []}
    for path in sorted(glob.glob(os.path.join(ROOT, RESEARCH, "*.yml"))):
        rel = os.path.relpath(path, ROOT)
        d = load(rel)
        topic = d.get("topic")
        if topic != os.path.basename(path)[:-4]:
            c.err(rel, f"topic {topic!r} is not the file name")
        for k in ("title", "from_project", "layman", "expert", "claims"):
            if not d.get(k):
                c.err(rel, f"missing {k} (a topic has two versions, layman and expert, and claims)")
        c.refs(rel, "broader", d.get("broader"), g_topics, "topic in graph.yml")
        claims = c.ids(d.get("claims") or [], rel)
        for cl in d.get("claims") or []:
            w = f"{rel}#{cl.get('id')}"
            if not cl.get("statement"):
                c.err(w, "no statement")
            if not cl.get("sources"):
                c.err(w, "no source")
            for s in cl.get("sources") or []:
                if not (s.get("url") or s.get("doi")):
                    c.err(w, f"source {s.get('key')} has no url or doi")
                if not s.get("checked"):
                    c.err(w, f"source {s.get('key')} does not say what was read (checked:)")
        # a claim id named in the expert text or in used_in_design must exist
        text = (d.get("expert") or "") + " " + " ".join(
            x for part in (d.get("used_in_design") or {}).values() for x in lst(part))
        for group in re.findall(r"\(([a-z0-9][a-z0-9, -]*)\)", text):
            for name in [n.strip() for n in group.split(",")]:
                if re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)+", name) and name not in claims and "-" in name \
                        and any(name.split("-")[0] == k.split("-")[0] for k in claims):
                    c.err(rel, f"text names claim {name!r}, which is not in claims")
        out[topic] = claims
    return out


def research_refs(c, where, values, research):
    for v in lst(values):
        topic, _, claim = str(v).partition("#")
        if topic not in research:
            c.err(where, f"research: no topic file {RESEARCH}/{topic}.yml")
        elif claim and claim not in research[topic]:
            c.err(where, f"research: topic {topic} has no claim {claim!r}")


def deliverable_ids():
    out = set()
    for path in glob.glob(os.path.join(ROOT, "site/projects/*/deliverables.yml")):
        slug = os.path.basename(os.path.dirname(path))
        with open(path, encoding="utf-8") as f:
            rows = yaml.safe_load(f) or []
        if isinstance(rows, dict):
            rows = rows.get("deliverables") or []
        out |= {f"{slug}/{r.get('id')}" for r in rows if isinstance(r, dict)}
    return out


def projects_view(c, g):
    """the Projects page's own fields (ticket P1): at most one lead, a known family on every project that is not a part, a figure that exists"""
    f = f"{MAP}/projects-view.yml"
    if not os.path.exists(os.path.join(ROOT, f)):
        c.err(f, "missing (family and lead of the Projects page)")
        return
    v = (load(f).get("projects") or {})
    slugs = {p["slug"]: p for p in g.get("projects") or []}
    for s, d in v.items():
        if s not in slugs:
            c.err(f, f"{s!r} is not a project in graph.yml")
        if d.get("family") not in (None, "research", "platform"):
            c.err(f, f"{s}: family {d.get('family')!r} is not research or platform")
    leads = [s for s, d in v.items() if d.get("lead")]
    if len(leads) > 1:
        c.err(f, f"more than one lead project: {', '.join(leads)}")
    for s, p in slugs.items():
        if not p.get("nested_in") and (v.get(s) or {}).get("family") not in ("research", "platform"):
            c.err(f, f"{s}: a project that is not a part needs family: research or platform")
    groups = load(f).get("groups") or []
    seen = {}
    for gr in groups:
        w = f"{f} group {gr.get('id')}"
        for k in ("title", "line"):
            for lang in ("en", "fa"):
                if not (gr.get(k) or {}).get(lang):
                    c.err(w, f"missing {k}.{lang}")
        members = [gr.get("main")] + [x if isinstance(x, str) else x.get("project") for x in gr.get("parts") or []]
        props = {q["slug"] for q in g.get("proposals") or []}
        for m in members:
            if m not in slugs and m not in props:
                c.err(w, f"{m!r} is not a project or proposal in graph.yml")
            if m in seen:
                c.err(w, f"{m!r} is already in group {seen[m]}")
            seen[m] = gr.get("id")
        if gr.get("main") not in slugs:
            c.err(w, "main must be a project")
        elif slugs[gr["main"]].get("nested_in"):
            c.err(w, f"main {gr['main']} is nested in another project")
    for s_, p in slugs.items():
        if not p.get("nested_in") and s_ not in seen:
            c.err(f, f"{s_}: a project that is not a part is in no group")
        if p.get("nested_in") and s_ not in seen and p["nested_in"] not in seen:
            c.err(f, f"{s_}: nested in {p['nested_in']}, which is in no group")
    for s in leads:
        fig = v[s].get("lead_figure") or {}
        # A private study (gitignored) is absent from clean checkouts; check only where it exists.
        private_absent = not os.path.isdir(os.path.join(ROOT, "site/projects", s, "figures"))
        if fig and not private_absent and not os.path.exists(os.path.join(ROOT, "site/projects", s, "figures", fig.get("file") or "-")):
            c.err(f, f"{s}: lead_figure file {fig.get('file')!r} is not in site/projects/{s}/figures/")
        for k in ("lead_line", "lead_data", "lead_open"):
            if not v[s].get(k):
                c.err(f, f"{s}: a lead needs {k}")


def run(built=None):
    c = Check()
    g = load(f"{MAP}/graph.yml")
    records = {f"{r['scope']}/{r['id']}" for r in g.get("records") or []}
    topics = {t["id"] for t in g.get("topics") or []}
    works = {w["key"] for w in g.get("works") or []}
    personas = {p["id"] for p in load("site/personas.yml").get("personas") or []}
    delivs = deliverable_ids()
    research = research_index(c)

    projects_view(c, g)

    # infrastructures
    I = load(f"{MAP}/infrastructures.yml")
    infra_rows = I.get("infrastructures") or []
    infras = c.ids(infra_rows, "infrastructures.yml")
    src = I.get("schools_source") or {}
    if src.get("work") not in works:
        c.err("infrastructures.yml", f"schools_source.work {src.get('work')!r} is not a work in graph.yml")
    F = load(f"{MAP}/features.yml")
    statuses = set(F.get("status_values") or [])
    for r in infra_rows:
        w = f"infrastructures.yml {r.get('id')}"
        for k in ("title", "purpose", "schools", "status", "status_note"):
            if not r.get(k):
                c.err(w, f"missing {k}")
        if "built_from" not in r:
            c.err(w, "missing built_from (an empty list means none yet)")
        if r.get("status") not in statuses:
            c.err(w, f"status {r.get('status')!r} is not one of {sorted(statuses)}")
        c.refs(w, "schools", r.get("schools"), topics, "topic in graph.yml")
        for s in lst(r.get("schools")):
            if not str(s).endswith("-school"):
                c.err(w, f"schools: {s} is not a school of open science")
        for b in r.get("built_from") or []:
            if not b.get("tool"):
                c.err(w, "built_from: a row has no tool")
            if b.get("path") and not os.path.exists(os.path.join(ROOT, b["path"])):
                c.err(w, f"built_from: path {b['path']} does not exist")
        research_refs(c, w, r.get("research"), research)
        if not r.get("research"):
            c.err(w, "no research topic")

    # features
    groups = c.ids(F.get("groups") or [], "features.yml groups")
    roles = c.ids(F.get("roles") or [], "features.yml roles")
    for r in F.get("roles") or []:
        c.refs(f"features.yml role {r.get('id')}", "personas", r.get("personas"), personas, "persona in site/personas.yml")
    feat_rows = F.get("features") or []
    feats = c.ids(feat_rows, "features.yml", r"F-\d{3}")
    was = [f.get("was") for f in feat_rows if f.get("source") == "features-md"]
    expected = {f"F{n}" for n in range(1, FROM_FEATURES_MD + 1)}
    if set(was) != expected or len(was) != FROM_FEATURES_MD:
        c.err("features.yml", f"the {FROM_FEATURES_MD} features of docs/FEATURES.md are not all here exactly once: "
                              f"missing {sorted(expected - set(was))}, extra {sorted(set(was) - expected)}")
    used_infra, used_persona, used_role = set(), set(), set()
    for f in feat_rows:
        w = f"features.yml {f.get('id')}"
        for k in ("title", "group", "status", "source"):
            if not f.get(k):
                c.err(w, f"missing {k}")
        for k in ("where", "infrastructures", "roles", "personas", "motivated_by", "deliverables"):
            if k not in f:
                c.err(w, f"missing {k} (use [] for none)")
        if f.get("source") == "features-md" and f.get("id") != "F-%03d" % int(str(f.get("was", "F0"))[1:] or 0):
            c.err(w, f"id does not keep the number of {f.get('was')}")
        if f.get("status") not in statuses:
            c.err(w, f"status {f.get('status')!r} is not one of {sorted(statuses)}")
        if f.get("status") == "partial" and not f.get("note"):
            c.err(w, "partial without a note that names the missing part")
        if f.get("status") in ("built", "partial") and not f.get("where"):
            c.err(w, f"{f.get('status')} without where")
        if f.get("source") not in ("features-md", "research", "author"):
            c.err(w, f"source {f.get('source')!r}")
        if f.get("source") == "research" and not f.get("research"):
            c.err(w, "from research without a research link")
        if not f.get("infrastructures"):
            c.err(w, "no infrastructure")
        if not f.get("roles"):
            c.err(w, "no role")
        c.refs(w, "group", f.get("group"), groups, "group")
        c.refs(w, "infrastructures", f.get("infrastructures"), infras, "infrastructure")
        c.refs(w, "roles", f.get("roles"), roles, "role")
        c.refs(w, "personas", f.get("personas"), personas, "persona in site/personas.yml")
        c.refs(w, "motivated_by", f.get("motivated_by"), records, "record in graph.yml (scope/id)")
        c.refs(w, "deliverables", f.get("deliverables"), delivs, "deliverable (project/id)")
        research_refs(c, w, f.get("research"), research)
        for x in f.get("where") or []:
            if x.get("file") and not os.path.exists(os.path.join(ROOT, x["file"])):
                c.err(w, f"where: file {x['file']} does not exist")
            if not (x.get("file") or x.get("url")):
                c.err(w, f"where: neither file nor url in {x}")
            if built and x.get("url") and not x.get("live_only"):
                p = os.path.join(built, x["url"].strip("/"))
                if not (os.path.exists(p) or os.path.exists(p + ".html")):
                    c.err(w, f"where: url {x['url']} is not in the built site {built}")
        for m in re.findall(r"\bF-\d{3}\b", f.get("note") or ""):
            if m not in feats:
                c.err(w, f"note names {m}, which does not exist")
        used_infra |= set(lst(f.get("infrastructures")))
        used_role |= set(lst(f.get("roles")))
    for i in sorted(infras - used_infra):
        c.err("features.yml", f"infrastructure {i} has no feature")
    for r in sorted(roles - used_role):
        c.err("features.yml", f"role {r} has no feature")

    # stories and flows
    S = load(f"{MAP}/stories.yml")
    sstat = set(S.get("status_values") or [])
    wvals = set(S.get("works_values") or [])
    story_rows, flow_rows = S.get("stories") or [], S.get("flows") or []
    c.ids(story_rows, "stories.yml stories", r"U-\d{3}")
    c.ids(flow_rows, "stories.yml flows", r"FL-\d{3}")
    feat_infra = {f["id"]: set(lst(f.get("infrastructures"))) for f in feat_rows if f.get("id")}
    story_infra, flow_infra, flow_persona = set(), set(), set()
    for s in story_rows:
        w = f"stories.yml {s.get('id')}"
        for k in ("as", "want", "so_that", "acceptance", "features", "status", "source"):
            if not s.get(k):
                c.err(w, f"missing {k}")
        if "persona" not in s:
            c.err(w, "missing persona (null for none)")
        c.refs(w, "as", s.get("as"), roles, "role in features.yml")
        if s.get("persona") is not None:
            c.refs(w, "persona", s.get("persona"), personas, "persona in site/personas.yml")
            used_persona.add(s["persona"])
        c.refs(w, "features", s.get("features"), feats, "feature")
        if s.get("status") not in sstat:
            c.err(w, f"status {s.get('status')!r} is not one of {sorted(sstat)}")
        if s.get("source") == "research" and not s.get("research"):
            c.err(w, "from research without a research link")
        research_refs(c, w, s.get("research"), research)
        for fid in lst(s.get("features")):
            story_infra |= feat_infra.get(fid, set())
    for fl in flow_rows:
        w = f"stories.yml {fl.get('id')}"
        for k in ("title", "infrastructures", "steps"):
            if not fl.get(k):
                c.err(w, f"missing {k}")
        if fl.get("persona") is not None:
            c.refs(w, "persona", fl.get("persona"), personas, "persona in site/personas.yml")
            flow_persona.add(fl["persona"])
        c.refs(w, "infrastructures", fl.get("infrastructures"), infras, "infrastructure")
        flow_infra |= set(lst(fl.get("infrastructures")))
        for n, st in enumerate(fl.get("steps") or [], 1):
            ws = f"{w} step {n}"
            for k in ("does", "sees", "works"):
                if not st.get(k):
                    c.err(ws, f"missing {k}")
            if st.get("works") not in wvals:
                c.err(ws, f"works {st.get('works')!r} is not one of {sorted(wvals)}")
            if st.get("works") == "no" and not st.get("breaks"):
                c.err(ws, "does not work, and does not say where it breaks")
            c.refs(ws, "features", st.get("features"), feats, "feature")
            for m in re.findall(r"\b(?:F|FL|U)-\d{3}\b", st.get("breaks") or ""):
                if m not in feats and m not in {x.get("id") for x in flow_rows + story_rows}:
                    c.err(ws, f"breaks names {m}, which does not exist")
    for i in sorted(infras - story_infra):
        c.err("stories.yml", f"infrastructure {i} has no story")
    for i in sorted(infras - flow_infra):
        c.err("stories.yml", f"infrastructure {i} is in no flow")
    for p in sorted(personas - used_persona):
        c.err("stories.yml", f"persona {p} has no story")
    for p in sorted(personas - flow_persona):
        c.err("stories.yml", f"persona {p} has no flow")

    counts = {
        "infrastructures": len(infra_rows),
        "features": len(feat_rows),
        "features by source": _count(feat_rows, "source"),
        "features by status": _count(feat_rows, "status"),
        "stories": len(story_rows),
        "stories by source": _count(story_rows, "source"),
        "flows": len(flow_rows),
        "flow steps": sum(len(fl.get("steps") or []) for fl in flow_rows),
        "flow steps by works": _count([s for fl in flow_rows for s in fl.get("steps") or []], "works"),
        "research topics": len(research),
        "research claims": sum(len(v) for v in research.values()),
    }
    return c.errors, counts


def _count(rows, key):
    out = {}
    for r in rows:
        out[str(r.get(key))] = out.get(str(r.get(key)), 0) + 1
    return dict(sorted(out.items()))


def mint(kind):
    if kind not in PREFIX:
        sys.exit(f"unknown kind {kind!r}; one of {', '.join(PREFIX)}")
    prefix, key = PREFIX[kind]
    rel = f"{MAP}/features.yml" if kind == "feature" else f"{MAP}/stories.yml"
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        text = f.read()
    # every id ever written in the file counts, also one in a comment, so a retired id is not handed out again
    used = [int(n) for n in re.findall(rf"\b{prefix}-(\d{{3}})\b", text)]
    return f"{prefix}-{max(used, default=0) + 1:03d}"


def main(argv):
    if "--mint" in argv:
        print(mint(argv[argv.index("--mint") + 1]))
        return 0
    built = argv[argv.index("--built") + 1] if "--built" in argv else None
    errors, counts = run(built)
    for e in errors:
        print("ERROR", e)
    if "--counts" in argv or not errors:
        for k, v in counts.items():
            print(f"{k}: {v}")
    print(f"check_views_data: {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
