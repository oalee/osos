#!/usr/bin/env python3
"""OSOS idea map (docs/DESIGN.md section 5).

  idea_map.py --check      validate site/map/graph.yml against site/decisions.md; exit 1 on any error
  idea_map.py              check, then generate:
                             site/idea-map/*.svg      Graphviz SVGs (projects graph + one per view), every node a link
                             site/idea-map/graph.json graph for the MCP server and for scripts
                             site/idea-map.md, site/idea-map-*.md   one page per view, with a text list under the map

Source of truth: site/map/graph.yml (typed links). Stdlib only; PyYAML is used when installed, else a small parser
for the flow-style subset graph.yml is written in. `dot` comes from the host or, if absent, from the osos-i18n image.
"""
import html, json, os, re, shutil, subprocess, sys, textwrap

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
    for v in out:
        v["svg"] = v["page"].replace("idea-map-", "").replace("idea-map", "all") + ".svg"
    return out


# ---------------------------------------------------------------------------------------------- dot
def esc(s):
    return html.escape(s, quote=False)


def wrap(title, width=26, lines=3):
    parts = textwrap.wrap(title, width=width) or [""]
    if len(parts) > lines:
        parts = parts[:lines]; parts[-1] = parts[-1].rstrip(" .,;:") + "…"
    return parts


def dot_node(n, nid):
    if n["type"] == "record":
        head = "<B>%s</B> (%s)" % (esc(n["id"].split("/")[1]), esc(n["status"]))
    else:
        head = "<B>project</B> (%s)" % esc(n["status"])
    body = "<BR/>".join(esc(x) for x in wrap(n["title"]))
    label = '<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="1"><TR><TD>%s</TD></TR><TR><TD>%s</TD></TR></TABLE>>' % (head, body)
    tip = "%s: %s (%s)" % (n["id"], n["title"], n["status"])
    if n["type"] == "project" and not n.get("repo"):
        tip += "; repository not created yet"
    peri = "2" if n["type"] == "project" else "1"
    return ('  "%s" [label=%s, shape=%s, style="%s", fillcolor="%s", URL="%s", tooltip="%s", target="_top", penwidth=%s];\n'
            % (nid, label, SHAPE[n["kind"]], STYLE[n["kind"]], FILL[n["status"]], n["url"], tip.replace('"', "'"), peri))


def legend_node():
    def row(*cells):
        return "<TR>%s</TR>" % "".join(cells)
    sw = lambda st: '<TD BGCOLOR="%s" BORDER="1">%s</TD>' % (FILL[st], st)
    t = lambda x: '<TD ALIGN="LEFT" COLSPAN="3">%s</TD>' % x
    rows = [row(t("<B>Legend</B>")), row(t("Shape = kind:")), row(t("ellipse = question · octagon = problem")),
            row(t("rounded box = idea · box = decision")), row(t("tab = project")),
            row(t("Colour and the word in each node = status:")),
            row(sw("open"), sw("answered"), sw("proposed")), row(sw("accepted"), sw("planned"), sw("resolved")),
            row(t("Projects: idea · proposal · active")), row(t("Arrow label = type of link"))]
    return ('  legend [shape=plaintext, fontsize=11, label=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="2" CELLPADDING="3">%s</TABLE>>];\n'
            % "".join(rows))


def make_dot(nodes, links, chosen, legend=True, rankdir="LR"):
    s = set(chosen)
    d = ['digraph G {\n  graph [rankdir=%s, bgcolor="white", pad=0.2, nodesep=0.3, ranksep=0.7, fontname="%s"];\n' % (rankdir, FONT),
         '  node [fontname="%s", fontsize=13, margin="0.12,0.06", color="#333333"];\n' % FONT,
         '  edge [fontname="%s", fontsize=11, color="#555555", fontcolor="#222222", arrowsize=0.8];\n' % FONT]
    for k in chosen:
        d.append(dot_node(nodes[k], k))
    for l in links:
        if l["from"] in s and l["to"] in s:
            style = {"depends-on": "solid", "supports": "dashed", "part-of": "bold", "addresses": "solid", "answers": "bold",
                     "supersedes": "dotted", "relates-to": "dotted"}[l["type"]]
            d.append('  "%s" -> "%s" [label="%s", style=%s];\n' % (l["from"], l["to"], l["type"], style))
    if legend:
        d.append(legend_node())
    d.append("}\n")
    return "".join(d)


def run_dot(src):
    if shutil.which("dot"):
        cmd = ["dot", "-Tsvg"]
    else:
        cmd = ["sg", "docker", "-c", "docker run --rm -i osos-i18n dot -Tsvg"]   # graphviz is in the osos-i18n image
    r = subprocess.run(cmd, input=src, capture_output=True, text=True)
    if r.returncode:
        sys.exit("dot failed: " + r.stderr)
    return r.stdout


def finish_svg(svg, alt):
    svg = re.sub(r"^<\?xml.*?\?>\s*", "", svg, flags=re.S)
    svg = re.sub(r"<!DOCTYPE.*?>\s*", "", svg, flags=re.S)
    svg = re.sub(r"<!--.*?-->\s*", "", svg, flags=re.S)
    svg = re.sub(r"<svg ", '<svg role="img" aria-label="%s" ' % html.escape(alt, quote=True), svg, count=1)
    return svg


# ---------------------------------------------------------------------------------------------- pages
FOOT = ("\n<!-- provenance-footer -->\n---\n\n*Made with AI (model claude-sonnet-5-5), coordinated by claude-opus-5-5 · prompt record pending · "
        "not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/%s.md) · "
        "[AI provenance](provenance.md)*\n")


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


def page_md(v, nodes, links, vs, g):
    chosen = v["chosen"]
    nlinks = sum(1 for l in links if l["from"] in chosen and l["to"] in chosen)
    title = "Idea map" if v["key"] == "all" else "Idea map: " + v["title"]
    alt = ("Graph of %d %s and %d links between them, view \"%s\". Every node links to its record. The same items are listed as text below the figure."
           % (len(chosen), "item" if len(chosen) == 1 else "items", nlinks, v["title"]))
    capped = v["total"] > CAP
    o = ["---\ntitle: \"%s\"\noptions:\n  provenance:\n    made_by: \"AI: claude-sonnet-5-5, coordinated by claude-opus-5-5\"\n"
         "    prompt: provenance/prompts/32-w6-idea-map-and-project-graph.md\n    human_reviewed: false\n---\n\n" % title, "# %s\n\n" % title]
    signup = ("Sign-up is closed for now, so you cannot add an idea yourself. Ideas reach the author directly, and the author records them here "
              "with credit ([osos/Q-013](decisions.md#q-013)).\n\n")
    if v["key"] == "all":
        o.append("**See how OSOS questions, problems, ideas and decisions connect, and click any one to read it.**\n\n"
                 "Shape tells the kind of record, colour and the word inside tell its status, and the label on each arrow tells the link, for example "
                 "a decision *answers* a question. A text list of the same items follows the map.\n\n")
    else:
        o.append("**This view shows %s.** Click a node to read the record; the other views are linked below.\n\n" % v["what"])
    # switcher
    kinds = [x for x in vs if not x["key"].startswith("project-")]
    projs = [x for x in vs if x["key"].startswith("project-")]
    sw = lambda x: "**%s**" % x["title"] if x["key"] == v["key"] else "[%s](%s.md)" % (x["title"], x["page"])
    o.append("**Views:** " + " · ".join(sw(x) for x in kinds) + "\n\n")
    o.append("**By project:** " + " · ".join(sw(x) for x in projs) + "\n\n")
    if capped:
        o.append("This view has %d items; the map shows the %d most linked, so that it stays readable. The text list below shows the same %d. All records are on [Ideas & decisions](decisions.md).\n\n"
                 % (v["total"], len(chosen), len(chosen)))
    cap_txt = ("Records and the links between them: %s. Shape is the kind, colour and the word in the node are the status, the arrow label is the link type."
               % v["what"])
    o.append(":::{figure} idea-map/%s\n:alt: %s\n:align: center\n%s\n:::\n\n" % (v["svg"], alt, cap_txt))
    o.append("[View full size](/idea-map/%s) (opens the SVG on its own page; the map scrolls sideways inside its frame on a narrow screen).\n\n" % v["svg"])
    if v["key"] == "all":
        o.append(signup)
    o.append("## The same items as text\n\n")
    for kind in ("project", "question", "problem", "idea", "decision"):
        group = [k for k in chosen if nodes[k]["kind"] == kind]
        if not group:
            continue
        o.append("### %s\n\n" % ("Projects" if kind == "project" else KIND_PLURAL[kind]))
        for k in sorted(group):
            n = nodes[k]
            rel = relations(nodes, links, k)
            rels = "; ".join("%s %s" % (w, md_link(nodes[x], nodes[x]["id"].split("/")[1] if nodes[x]["type"] == "record" else nodes[x]["title"])) for w, x in rel)
            lab = "%s" % md_link(n)
            extra = ""
            if n["type"] == "project":
                extra = " Repository: %s." % ("`%s`" % n["repo"] if n.get("repo") else "repository not created yet")
            o.append("- %s %s (%s).%s%s\n" % (lab, n["title"] if n["type"] == "record" else "", n["status"], extra, (" Links: " + rels + ".") if rels else " No links yet."))
        o.append("\n")
    o.append("Next: read the full entries on [Ideas & decisions](decisions.md), or see how the projects relate on the [Projects](projects.md) page.\n")
    o.append(FOOT % v["page"])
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
    # projects graph (landing page)
    pk = [p["slug"] for p in g["projects"]]
    plinks = [l for l in links if l["from"] in nodes and nodes[l["from"]]["type"] == "project" and nodes[l["to"]]["type"] == "project"]
    palt = "Graph of the %d OSOS projects and how they depend on and support each other. Each project is a link." % len(pk)
    open(os.path.join(OUT, "projects.svg"), "w", encoding="utf-8").write(finish_svg(run_dot(make_dot(nodes, plinks, pk, legend=False, rankdir="TB")), palt))
    vs = views(nodes, links, g)
    for v in vs:
        chosen = v["chosen"]
        tech = [k for k in chosen if nodes[k].get("audience") == "technical"]
        if tech and v.get("project") != "osos":      # technical records live only in the osos project view
            sys.exit("view %s contains technical records: %s" % (v["key"], tech))
        nlinks = sum(1 for l in links if l["from"] in chosen and l["to"] in chosen)
        alt = "Graph of %d items and %d links, view \"%s\"." % (len(chosen), nlinks, v["title"])
        svg = finish_svg(run_dot(make_dot(nodes, links, chosen)), alt)
        open(os.path.join(OUT, v["svg"]), "w", encoding="utf-8").write(svg)
        open(os.path.join(SITE, v["page"] + ".md"), "w", encoding="utf-8").write(page_md(v, nodes, links, vs, g))
        print("%-26s %2d nodes of %2d, %2d links" % (v["svg"], len(chosen), v["total"], nlinks))
    graph_json = {"version": 1, "site": SITE_URL,
                  "link_types": list(LINK_TYPES),
                  "nodes": [dict(n, url=SITE_URL + n["url"]) for n in nodes.values()],
                  "links": links,
                  "views": [{"key": v["key"], "title": v["title"], "page": "%s/en/%s/" % (SITE_URL, v["page"]),
                             "svg": "%s/idea-map/%s" % (SITE_URL, v["svg"]), "nodes": v["chosen"], "total": v["total"]} for v in vs]}
    json.dump(graph_json, open(os.path.join(OUT, "graph.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("projects.svg: %d nodes, %d links" % (len(pk), len(plinks)))


if __name__ == "__main__":
    main()
