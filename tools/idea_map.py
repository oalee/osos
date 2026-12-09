#!/usr/bin/env python3
"""OSOS idea map data (docs/DESIGN.md sections 5 and 6a).

  idea_map.py --check      validate site/map/graph.yml against site/decisions.md; exit 1 on any error
  idea_map.py              check, then generate:
                             site/idea-map/graph.json   graph for the MCP server and scripts
                             site/idea-map.md           short page pointing to OSOS Explorer + a text list (no-JS fallback)

The interactive map is OSOS Explorer (explorer/, served at /explore/); the static SVG views were retired (osos/P-007).
Source of truth: site/map/graph.yml (typed links). Stdlib only; PyYAML is used when installed, else a small parser
for the flow-style subset graph.yml is written in.
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
GRAPH = os.path.join(SITE, "map", "graph.yml")
DECISIONS = os.path.join(SITE, "decisions.md")
OUT = os.path.join(SITE, "idea-map")
SITE_URL = os.environ.get("SITE_URL", "https://ososcience.duckdns.org").rstrip("/")
LINK_TYPES = ("depends-on", "supports", "part-of", "addresses", "answers", "supersedes", "relates-to")
INVERSE = {"depends-on": "needed by", "supports": "supported by", "part-of": "contains", "addresses": "addressed by",
           "answers": "answered by", "supersedes": "superseded by", "relates-to": "related to"}
OUTWORD = {"depends-on": "depends on", "supports": "supports", "part-of": "is part of", "addresses": "addresses",
           "answers": "answers", "supersedes": "supersedes", "relates-to": "relates to"}
KINDS = {"Q": "question", "P": "problem", "I": "idea", "D": "decision"}
KIND_PLURAL = {"question": "Questions", "problem": "Problems", "idea": "Ideas", "decision": "Decisions"}
RECORD_STATUS = ("open", "answered", "proposed", "accepted", "planned", "resolved")
PROJECT_STATUS = ("idea", "proposal", "active", "paused", "done")
CAP = 30
# fill colours (dark text on all of them) -- status is ALSO written as text in every node
FILL = {"open": "#FFE3B3", "answered": "#CDEBC8", "proposed": "#CFE1F7", "accepted": "#BFE6D3", "planned": "#E3D6F2",
        "resolved": "#CDEBC8", "idea": "#CFE1F7", "proposal": "#E3D6F2", "active": "#BFE6D3", "paused": "#F2D4D4", "done": "#DDDDDD"}
SHAPE = {"question": "ellipse", "problem": "octagon", "idea": "box", "decision": "box", "project": "tab"}
STYLE = {"question": "filled", "problem": "filled", "idea": "filled,rounded", "decision": "filled", "project": "filled"}
FONT = "Inter, Vazirmatn, Helvetica, Arial, sans-serif"


# ---------------------------------------------------------------------------------------------- loading
def tiny_yaml(text):
    """Parse the subset graph.yml uses: top-level `key: scalar` and `key:` followed by `  - {a: b, c: [x, y]}` lines."""
    data, cur = {}, None
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m and not line.startswith(" "):
            if m.group(2) == "":
                cur = data[m.group(1)] = []
            else:
                data[m.group(1)] = scalar(m.group(2)); cur = None
            continue
        m = re.match(r"^\s+-\s*\{(.*)\}\s*$", line)
        if m and cur is not None:
            cur.append(flow_map(m.group(1), n)); continue
        raise ValueError("graph.yml line %d: cannot parse %r" % (n, line))
    return data


def scalar(s):
    s = s.strip()
    if s.startswith('"') and s.endswith('"') and len(s) >= 2:
        return s[1:-1].replace('\\"', '"')
    if s in ("null", "~", ""):
        return None
    if s == "true":
        return True
    if s == "false":
        return False
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    return s


def flow_map(body, n):
    out, i = {}, 0
    tok = re.compile(r'\s*([\w-]+):\s*("(?:[^"\\]|\\.)*"|\[[^\]]*\]|[^,]*)\s*(,|$)')
    while i < len(body):
        m = tok.match(body, i)
        if not m or m.end() == i:
            raise ValueError("graph.yml line %d: cannot parse %r" % (n, body[i:]))
        v = m.group(2).strip()
        out[m.group(1)] = [scalar(x) for x in v[1:-1].split(",") if x.strip()] if v.startswith("[") else scalar(v)
        i = m.end()
    return out


def load_graph():
    text = open(GRAPH, encoding="utf-8").read()
    try:
        import yaml
        return yaml.safe_load(text)
    except ImportError:
        return tiny_yaml(text)


def load_decisions():
    """Records in site/decisions.md: {full id: dict(kind, audience, scope, anchor)}."""
    recs, scope, tech = {}, None, False
    for line in open(DECISIONS, encoding="utf-8").read().splitlines():
        if line.startswith("## "):
            h = line[3:].strip()
            m = re.match(r"([a-z][a-z0-9-]*):", h)
            scope = m.group(1) if m else ("osos" if h.startswith("OSOS") else scope)
            tech = "engineering" in h.lower()
            continue
        m = re.match(r"### ([QPID])-(\d+) · ", line)
        if m:
            rid = "%s/%s-%s" % (scope, m.group(1), m.group(2))
            recs[rid] = {"kind": KINDS[m.group(1)], "audience": "technical" if tech else "general", "scope": scope,
                         "anchor": ("" if scope == "osos" else scope + "-") + "%s-%s" % (m.group(1).lower(), m.group(2))}
    return recs


# ---------------------------------------------------------------------------------------------- check
def check(g, decs):
    errs = []
    projects = {p["slug"]: p for p in g.get("projects") or []}
    if len(projects) != len(g.get("projects") or []):
        errs.append("duplicate project slug")
    for p in projects.values():
        if p.get("status") not in PROJECT_STATUS:
            errs.append("project %s: bad status %r" % (p["slug"], p.get("status")))
        if not re.fullmatch(r"[a-z][a-z0-9-]*", str(p["slug"])):
            errs.append("project slug %r is not a lowercase slug" % p["slug"])
    recs, ids = {}, set(projects)
    for r in g.get("records") or []:
        full = "%s/%s" % (r.get("scope"), r.get("id"))
        if full in recs:
            errs.append("duplicate record %s" % full)
        recs[full] = r
        if r.get("scope") not in projects:
            errs.append("record %s: scope %r is not a project" % (full, r.get("scope")))
        if not re.fullmatch(r"[QPID]-\d+", str(r.get("id"))) or KINDS.get(str(r.get("id"))[:1]) != r.get("kind"):
            errs.append("record %s: id and kind %r disagree" % (full, r.get("kind")))
        if r.get("audience") not in ("general", "technical"):
            errs.append("record %s: bad audience %r" % (full, r.get("audience")))
        if r.get("status") not in RECORD_STATUS:
            errs.append("record %s: bad status %r" % (full, r.get("status")))
        if full in ids:
            errs.append("id %s is also a project slug" % full)
    ids |= set(recs)
    for full, d in decs.items():
        r = recs.get(full)
        if not r:
            errs.append("decisions.md has %s but graph.yml has no node for it" % full); continue
        if r.get("kind") != d["kind"] or r.get("audience") != d["audience"]:
            errs.append("%s: graph.yml says %s/%s, decisions.md says %s/%s"
                        % (full, r.get("kind"), r.get("audience"), d["kind"], d["audience"]))
    for full in recs:
        if full not in decs:
            errs.append("graph.yml has record %s that is not in decisions.md" % full)
    for kind, links in (("project_links", g.get("project_links") or []), ("links", g.get("links") or [])):
        for l in links:
            a, t, b = l.get("from"), l.get("type"), l.get("to")
            if t not in LINK_TYPES:
                errs.append("%s: illegal link type %r (%s -> %s)" % (kind, t, a, b))
            for x in (a, b):
                if x not in ids:
                    errs.append("%s: dangling id %r in %s -%s-> %s" % (kind, x, a, t, b))
            if a == b:
                errs.append("%s: %s links to itself" % (kind, a))
            if t == "part-of":
                parent = projects.get(a, {}).get("nested_in") if a in projects else None
                if parent != b:
                    errs.append("%s: part-of %s -> %s but %s does not declare nested_in: %s" % (kind, a, b, a, b))
            if kind == "project_links" and (a not in projects or b not in projects):
                errs.append("project_links: %s -> %s must join two projects" % (a, b))
    for p in projects.values():
        if p.get("nested_in") and p["nested_in"] not in projects:
            errs.append("project %s: nested_in %r is not a project" % (p["slug"], p["nested_in"]))
    return errs


# ---------------------------------------------------------------------------------------------- model
def build_model(g):
    nodes = {}
    for p in g["projects"]:
        nodes[p["slug"]] = {"id": p["slug"], "type": "project", "kind": "project", "scope": p["slug"], "audience": "general",
                            "status": p["status"], "title": p["title"], "repo": p.get("repo"), "goal": p.get("goal"),
                            "topics": p.get("topics") or [], "page": p.get("page")}
    for r in g["records"]:
        full = "%s/%s" % (r["scope"], r["id"])
        anchor = ("" if r["scope"] == "osos" else r["scope"] + "-") + r["id"].lower()
        nodes[full] = {"id": full, "type": "record", "kind": r["kind"], "scope": r["scope"], "audience": r["audience"],
                       "status": r["status"], "title": r["title"], "anchor": anchor}
    links = [dict(l) for l in (g.get("project_links") or []) + (g.get("links") or [])]
    for n in nodes.values():
        n["url"] = node_url(n)
    return nodes, links


def node_url(n):
    if n["type"] == "record":
        return "/en/decisions/#" + n["anchor"]
    page = n.get("page")
    return "/en/%s/" % os.path.basename(page)[:-3] if page else "/en/projects/"


def degree(nodes, links):
    d = {k: 0 for k in nodes}
    for l in links:
        d[l["from"]] += 1; d[l["to"]] += 1
    return d


def views(nodes, links, g):
    """Return an ordered list of views: dict(key, title, page, svg, focus=[ids], pool=[ids] allowed as context)."""
    deg = degree(nodes, links)
    adj = {k: set() for k in nodes}
    for l in links:
        adj[l["from"]].add(l["to"]); adj[l["to"]].add(l["from"])
    general = [k for k, n in nodes.items() if n["type"] == "record" and n["audience"] == "general"]
    out = []

    def pick(focus, context_ok):
        focus = sorted(focus, key=lambda k: (-deg[k], k))
        ctx = sorted({o for f in focus for o in adj[f] if o not in focus and context_ok(o)}, key=lambda k: (-deg[k], k))
        total = len(focus) + len(ctx)
        chosen = (focus + ctx)[:CAP]
        return chosen, total

    def ok_general(k):
        return nodes[k]["type"] == "project" or nodes[k]["audience"] == "general"

    # all general records: the records themselves, plus only the projects they link to
    projs = sorted({o for f in general for o in adj[f] if nodes[o]["type"] == "project"})
    ch = (sorted(projs) + sorted(general, key=lambda k: (-deg[k], k)))[:CAP]
    out.append(dict(key="all", title="All general records", page="idea-map", chosen=ch, total=len(general) + len(projs),
                    what="every general-audience question, problem, idea and decision, with the projects they link to"))
    for kind in ("question", "problem", "idea", "decision"):
        focus = [k for k in general if nodes[k]["kind"] == kind]
        ch, tot = pick(focus, ok_general)
        out.append(dict(key=KIND_PLURAL[kind].lower(), title=KIND_PLURAL[kind], page="idea-map-" + KIND_PLURAL[kind].lower(),
                        chosen=ch, total=tot, what="general-audience %s records, with the records and projects next to them" % kind))
    for p in g["projects"]:
        slug = p["slug"]
        focus = [k for k, n in nodes.items() if n["type"] == "record" and n["scope"] == slug and
                 (slug == "osos" or n["audience"] == "general")]
        ctx_ok = (lambda k: True) if slug == "osos" else ok_general
        proj_first = [slug] + sorted(o for o in adj[slug] if nodes[o]["type"] == "project")
        rest = sorted([k for k in focus], key=lambda k: (-deg[k], k))
        near = sorted({o for f in rest for o in adj[f] if o not in rest and o not in proj_first and ctx_ok(o)},
                      key=lambda k: (-deg[k], k))
        near += sorted({o for o in adj[slug] if ctx_ok(o) and o not in proj_first and o not in rest and o not in near}, key=lambda k: (-deg[k], k))
        order = proj_first + rest + near
        order = list(dict.fromkeys(order))
        out.append(dict(key="project-" + slug, title=p["title"], page="idea-map-project-" + slug, chosen=order[:CAP], total=len(order),
                        what="the project %s and its records%s" % (p["title"], " (including technical records)" if slug == "osos" else ""),
                        project=slug))
    return out


# ---------------------------------------------------------------------------------------------- page
PROMPT = "provenance/prompts/32-w6-idea-map-and-project-graph.md"   # the prompt that made this page; the footer links it
assert os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), PROMPT)), "idea-map prompt file missing: " + PROMPT
FOOT = ("\n<!-- provenance-footer -->\n---\n\n*Made with AI (model claude-sonnet-5-5), coordinated by claude-opus-5-5, from [prompt 32](/" + PROMPT + ") · "
        "not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/%s.md) · "
        "[AI provenance](provenance.md)*\n")
EXPLORE = "https://ososcience.duckdns.org/explore/"


def md_target(n):
    if n["type"] == "record":
        return "decisions.md#" + n["anchor"]
    return n["page"] if n.get("page") else "projects.md"


def md_link(n, label=None):
    return "[%s](%s)" % (label or (n["id"].split("/")[1] if n["type"] == "record" else n["title"]), md_target(n))


def relations(nodes, links, k):
    out = []
    for l in links:
        if l["from"] == k:
            out.append((OUTWORD[l["type"]], l["to"]))
        elif l["to"] == k:
            out.append((INVERSE[l["type"]], l["from"]))
    return out


def page_md(nodes, links):
    keep = [k for k, n in nodes.items() if n["type"] == "project" or n["audience"] == "general"]
    o = ["---\ntitle: \"Idea map\"\noptions:\n  provenance:\n    made_by: \"AI: claude-sonnet-5-5, coordinated by claude-opus-5-5\"\n"
         "    prompt: " + PROMPT + "\n    human_reviewed: false\n---\n\n# Idea map\n\n",
         "**The idea map is interactive now. [Open it in OSOS Explorer](%s#/map): drag, zoom, search, and click any question, problem, idea, decision or project.**\n\n" % EXPLORE,
         "This page is the plain list of the same items and links. It works without scripts. The static pictures were retired because they were only a screenshot ([osos/P-007](decisions.md#p-007), [osos/D-023](decisions.md#d-023)).\n\n",
         "Sign-up is closed for now, so you cannot add an idea yourself. Ideas reach the author directly, and the author records them here with credit ([osos/Q-013](decisions.md#q-013)).\n\n",
         "## The items as text\n\n"]
    for kind in ("project", "question", "problem", "idea", "decision"):
        group = sorted(k for k in keep if nodes[k]["kind"] == kind)
        if not group:
            continue
        o.append("### %s\n\n" % ("Projects" if kind == "project" else KIND_PLURAL[kind]))
        for k in group:
            n = nodes[k]
            rels = "; ".join("%s %s" % (w, md_link(nodes[x])) for w, x in relations(nodes, links, k) if x in keep)
            extra = ""
            if n["type"] == "project":
                extra = " Repository: %s." % ("`%s`" % n["repo"] if n.get("repo") else "repository not created yet")
            o.append("- %s %s (%s).%s%s\n" % (md_link(n), n["title"] if n["type"] == "record" else "", n["status"], extra,
                                              (" Links: " + rels + ".") if rels else " No links yet."))
        o.append("\n")
    o.append("Next: open [OSOS Explorer](%s#/map), or read the full entries on [Ideas & decisions](decisions.md).\n" % EXPLORE)
    o.append(FOOT % "idea-map")
    return "".join(o).replace("(  (", "(").replace("  (", " (")


# ---------------------------------------------------------------------------------------------- main
def main():
    g = load_graph()
    decs = load_decisions()
    errs = check(g, decs)
    if errs:
        print("idea_map check: %d error(s)" % len(errs), file=sys.stderr)
        for e in errs:
            print("  - " + e, file=sys.stderr)
        sys.exit(1)
    if "--check" in sys.argv:
        print("idea_map check: OK (%d projects, %d records, %d links)"
              % (len(g["projects"]), len(g["records"]), len(g.get("links") or []) + len(g.get("project_links") or [])))
        return
    nodes, links = build_model(g)
    os.makedirs(OUT, exist_ok=True)
    for old in glob.glob(os.path.join(OUT, "*.svg")) + glob.glob(os.path.join(SITE, "idea-map-*.md")):
        os.remove(old)                                # retired static views
    vs = views(nodes, links, g)
    for v in vs:
        tech = [k for k in v["chosen"] if nodes[k].get("audience") == "technical"]
        if tech and v.get("project") != "osos":      # technical records live only in the osos project view
            sys.exit("view %s contains technical records: %s" % (v["key"], tech))
    open(os.path.join(SITE, "idea-map.md"), "w", encoding="utf-8").write(page_md(nodes, links))
    graph_json = {"version": 1, "site": SITE_URL, "explorer": EXPLORE + "#/map",
                  "link_types": list(LINK_TYPES),
                  "nodes": [dict(n, url=SITE_URL + n["url"]) for n in nodes.values()],
                  "links": links,
                  "views": [{"key": v["key"], "title": v["title"], "page": EXPLORE + "#/map", "svg": EXPLORE + "#/map",
                             "nodes": v["chosen"], "total": v["total"]} for v in vs]}
    json.dump(graph_json, open(os.path.join(OUT, "graph.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("idea-map.md and graph.json written: %d nodes, %d links" % (len(nodes), len(links)))


if __name__ == "__main__":
    main()
