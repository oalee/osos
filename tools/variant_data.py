#!/usr/bin/env python3
"""Shared content for the three site variants (A side by side, B map, C workbench).

Writes content.json with the 12 central items. All text is copied from existing
pages (site/wiki, site/projects, site/qa, site/map/graph.yml); nothing is written
here. Sources of data: site/_build/staging/html/api/graph.json (neighbours), the Markdown
and YAML files named in ITEMS.

  tools/variant_data.py [OUT]            write OUT (default site/_build/staging/variants/content.json)
  tools/variant_data.py --check [OUT]    build, then fail if any field of any item is empty
  tools/variant_data.py --check-only F   check an existing file F
"""
import brand
import argparse, collections, datetime, glob, html, json, os, re, subprocess, sys
import yaml
from study_words import public_subject

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT = os.path.join(ROOT, "site/_build/staging/variants/content.json")
# the build target of the running build (build-sites.sh exports OSOS_DIST); standalone: the staging preview
DIST_DIR = os.environ.get("OSOS_DIST") or os.path.join(ROOT, "site/_build/staging/html")
GRAPH = os.path.join(DIST_DIR, "api/graph.json")
SITE = "https://ososcience.duckdns.org"

P = "site/projects/"
# id, graph node, git file, kind, how the one sentence is taken, extra pages for deeper sections
ITEMS = [
    dict(id="osos", node="osos", file=P + "osos/osos-overview.md", kind="project", sentence="graph",
         paragraph="qa:what-is-osos", more=[P + "osos/osos-explainer.md", P + "osos/osos-method.md"]),
    # the first real thread (docs/JOURNEY-WLF.md): problem -> proposal -> video -> prerequisites -> paper -> next proposal
    dict(id="manipulation", node="bug/manipulation", file="site/map/graph.yml", kind="problem"),
    dict(id="wlf-research-methodology", node="proposal/wlf-research-methodology", file="site/proposals/wlf-research-methodology.md",
         kind="proposal", sentence="graph", more=["site/proposals/wlf-research-methodology-explanation.md"]),
    dict(id="wlf-explainer", node="wlf-propaganda", file=P + "wlf-propaganda/wlf-explainer.md", kind="explainer",
         title="Explainer: propaganda around Woman Life Freedom", sentence="lead", paragraph="first-section", video=True),
    dict(id="propaganda", node="topic/propaganda", file="site/wiki/wiki-propaganda.md", kind="idea"),
    dict(id="computational-propaganda", node="topic/computational-propaganda", file="site/wiki/wiki-computational-propaganda.md", kind="idea"),
    dict(id="wlf-propaganda", node="wlf-propaganda", file=P + "wlf-propaganda/wlf-overview.md", kind="project",
         sentence="graph", more=[P + "wlf-propaganda/wlf-method.md"], video=True, depth=True),
    dict(id="wlf-labelling", node="proposal/wlf-labelling", file="site/proposals/wlf-labelling.md",
         kind="proposal", sentence="graph", more=["site/proposals/wlf-labelling-explanation.md"]),
    dict(id="digital-democracy-iran", node="proposal/digital-democracy-iran", file="site/proposals/digital-democracy-iran.md",
         kind="proposal", sentence="graph", more=["site/proposals/digital-democracy-iran-explanation.md"]),
    dict(id="digital-democracy", node="topic/digital-democracy", file="site/wiki/wiki-digital-democracy.md", kind="idea"),
    dict(id="explaining-propaganda", node="explaining-propaganda", file=P + "explaining-propaganda/explaining-propaganda.md",
         kind="project", sentence="graph", more=[P + "explaining-propaganda/explaining-propaganda-explanation.md"]),
    dict(id="video-explanations", node="video-explanations", file=P + "video-explanations/video-explanations.md",
         kind="project", sentence="graph", more=[P + "video-explanations/video-explanations-explanation.md"]),
]
# the case: one scrolling page of seven parts, written in the project's own case.yml (docs/CORE-EXPERIENCE.md, T1/T2);
# the old 8-step thread (variants/thread.json) is replaced by it
THREAD = json.load(open(os.path.join(ROOT, "variants/thread.json"), encoding="utf-8"))["steps"]   # only the archived variants a/b/c still read it; the shell does not
CASE_FILE = "site/projects/wlf-propaganda/case.yml"
AUDIENCES = ["plain", "standard", "expert"]
DOOR_ITEMS = {"wlf-overview": "wlf-propaganda", "wlf-explainer": "wlf-explainer", "wlf-method": "wlf-method", "wlf-paper": "paper"}
PROJ_REPO = os.path.join(os.path.dirname(ROOT), "osos-projects", "wlf-propaganda")   # the paper's own Git repository
CHAPTERS = [("wlf-paper-1", "wlf-paper-1-introduction.md", "1 Introduction"),
            ("wlf-paper-2", "wlf-paper-2-computational-propaganda.md", "2 Computational propaganda"),
            ("wlf-paper-3", "wlf-paper-3-digital-dissidence.md", "3 Digital dissidence"),
            ("wlf-paper-4", "wlf-paper-4-dataset.md", "4 Dataset"),
            ("wlf-paper-5", "wlf-paper-5-propaganda-analysis.md", "5 Propaganda analysis"),
            ("wlf-paper-6", "wlf-paper-6-explaining-persuasion.md", "6 Explaining persuasion"),
            ("wlf-paper-7", "wlf-paper-7-discussion.md", "7 Discussion"),
            ("wlf-paper-8", "wlf-paper-8-appendices.md", "8 Appendices"),
            ("wlf-method", "wlf-method.md", "Method"), ("wlf-data", "wlf-data.md", "Data and code")]
DEPTH = [dict(label="Overview", item="wlf-propaganda"), dict(label="Plain explanation", item="wlf-explainer")] + \
        [dict(label=c[2], item=c[0]) for c in CHAPTERS]
VIDEO = dict(title="Video: what propaganda is and what the paper found (about 2 minutes, with captions)",
             src="/variants/video/p4-best-en.mp4", vtt="/variants/video/p4-best-en.vtt", poster="/variants/video/p4-best-en.jpg",
             file="video/out/p4-best-en.mp4")
FIN_PROJECT = "wlf-propaganda"
SKIP_HEADINGS = {"read on", "what you will find", "go deeper", "connections in osos", "in plain words", "summary"}
KIND_ORDER = ["project", "topic", "bug", "case-study", "idea", "question", "claim", "proposal", "work"]
MAX_SECTIONS, MAX_PARAS, MAX_NEIGHBOURS = 6, 3, 12


# ---------- text helpers ----------
def clean(t):
    t = re.sub(r"\[\[?([^\]]*)\]\]?\([^)]*\)", r"\1", t)          # [text](url) -> text
    t = re.sub(r"\s*\[(C\d+|X\d+)\]", "", t)                             # claim markers
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", t)
    t = t.replace("\\$", "$").replace("`", "")
    return re.sub(r"[ \t]+\n", "\n", re.sub(r" {2,}", " ", t)).strip()


def read_md(rel):
    raw = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    front = {}
    m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
    if m:
        front = yaml.safe_load(m.group(1)) or {}
        if "title" in front:
            front["title"] = brand.reader_text(front["title"])
        raw = raw[m.end():]
    raw = raw.split("<!-- provenance-footer -->")[0]
    lines = [l for l in raw.split("\n") if not re.match(r"^:::", l.strip()) and not l.startswith("**Next:**")
             and not l.startswith("Next:")]
    return front, brand.reader_text("\n".join(lines))


def split_sections(body):
    """-> (title, intro_text, [(heading, text)]) for H1 / H2."""
    title, intro, secs, cur = None, [], [], None
    for line in body.split("\n"):
        if line.startswith("# ") and title is None:
            title = line[2:].strip()
        elif line.startswith("## "):
            cur = [line[3:].strip(), []]
            secs.append(cur)
        elif cur is None:
            intro.append(line)
        else:
            cur[1].append(line)
    return title, "\n".join(intro).strip(), [(h, "\n".join(t).strip()) for h, t in secs]


def paras(text):
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def prose(text):
    """Paragraphs that are real prose (not navigation, status lines or tables)."""
    out = []
    for p in paras(text):
        if re.match(r"^(\[.*\]\(.*\)( · |$))+", p) or p.startswith("|") or p.startswith("**Status") \
                or p.startswith("**Slug") or p.startswith("*AI draft") or p.startswith("**Related"):
            continue
        out.append(p)
    return out


def trim(text, n=MAX_PARAS):
    ps = paras(text)
    return clean("\n\n".join(ps[:n]))


def words(s):
    return len(s.split())


def first_sentence(s):
    m = re.match(r"(.+?[.!?])(\s|$)", s.replace("\n", " "), re.S)
    return (m.group(1) if m else s).strip()


# ---------- data ----------
def load_graph():
    g = json.load(open(GRAPH, encoding="utf-8"))
    # technical issues (kind "issue") are not on the public map or in the shell
    gone = {n["id"] for n in g["nodes"] if n["kind"] == "issue"}
    g["nodes"] = [n for n in g["nodes"] if n["id"] not in gone]
    g["links"] = [l for l in g["links"] if l["from"] not in gone and l["to"] not in gone]
    nodes = {n["id"]: n for n in g["nodes"]}
    return g, nodes


def load_qa():
    d = os.path.join(ROOT, "site/qa/qa")
    out = []
    for f in sorted(os.listdir(d)):
        if f.endswith(".yml"):
            y = brand.expand(yaml.safe_load(open(os.path.join(d, f), encoding="utf-8")))
            y["_file"] = "site/qa/qa/" + f
            out.append(y)
    return out


def git_date(rel):
    try:
        r = subprocess.run(["git", "-C", ROOT, "log", "-1", "--format=%cs", "--", rel], capture_output=True, text=True)
        if r.stdout.strip():
            return r.stdout.strip()
    except OSError:
        pass
    return datetime.date.fromtimestamp(os.path.getmtime(os.path.join(ROOT, rel))).isoformat()


def neighbours(g, nodes, nid, item_nodes):
    seen, out = set(), []
    for l in g["links"]:
        if nid not in (l["from"], l["to"]):
            continue
        other = l["to"] if l["from"] == nid else l["from"]
        if other == nid or other not in nodes or (other, l["type"]) in seen:
            continue
        seen.add((other, l["type"]))
        n = nodes[other]
        out.append(dict(id=other, title=n["title"], type=l["type"], direction="out" if l["from"] == nid else "in",
                        kind=n["kind"], in_set=other in item_nodes, url=n.get("url") or ""))
    def key(x):
        return (not x["in_set"], KIND_ORDER.index(x["kind"]) if x["kind"] in KIND_ORDER else 99, x["title"])
    out.sort(key=key)
    return out[:MAX_NEIGHBOURS]


def nearby_projects(g, nodes, nid):
    adj = collections.defaultdict(set)
    for l in g["links"]:
        adj[l["from"]].add(l["to"]); adj[l["to"]].add(l["from"])
    dist, frontier, found = {nid: 0}, [nid], []
    for d in range(1, 4):
        nxt = []
        for x in frontier:
            for y in adj[x]:
                if y in dist or y not in nodes:
                    continue
                dist[y] = d
                if nodes[y]["kind"] == "project":
                    found.append((d, y))
                elif nodes[y]["kind"] not in ("work", "exploration", "question"):
                    nxt.append(y)
        frontier = nxt
    own = [(0, nid)] if nodes[nid]["kind"] == "project" else []
    best = sorted(own + found, key=lambda t: (t[0], t[1]))
    return [dict(id=y, title=nodes[y]["title"], distance=d, url=nodes[y].get("url") or "") for d, y in best[:4]]


def work_sources(g, nodes, nid):
    out = []
    for l in g["links"]:
        if nid in (l["from"], l["to"]):
            o = l["to"] if l["from"] == nid else l["from"]
            if o in nodes and nodes[o]["kind"] == "work":
                n = nodes[o]
                out.append(dict(title=f"{n.get('authors','')} ({n.get('year','')}). {n['title']}".strip(), url=n.get("url") or ""))
    return out


def qa_for(qas, nid):
    return [q for q in qas if nid in (q.get("asks_about") or [])]


def qa_section(q):
    a = q["answers"][0]
    return dict(heading=q["title"], text=clean(a["full"]), file=q["_file"]), \
        [dict(title=c.get("source_title") or c["source_url"], url=c["source_url"]) for c in a.get("claims", []) if c.get("source_url")]


def dedupe(srcs):
    seen, out = set(), []
    for s in srcs:
        if s["url"] and s["url"] not in seen:
            seen.add(s["url"]); out.append(s)
    return out


def claim_section(g, nodes, nid):
    items = []
    for l in g["links"]:
        if nid in (l["from"], l["to"]):
            o = l["to"] if l["from"] == nid else l["from"]
            if o in nodes and nodes[o]["kind"] == "claim":
                c = nodes[o]
                items.append(f"- {c['title']}. {c['summary']}" + (f" ({c['note']})" if c.get("note") else ""))
                if c.get("source_url"):
                    pass
    return items


# ---------- build one item ----------
def video_transcript():
    """Transcript text = the captions file of the video, joined into paragraphs."""
    f = os.path.join(ROOT, "video/out/p4-best-en.vtt")
    if not os.path.exists(f):
        return ""
    cues = []
    for blk in re.split(r"\n\s*\n", open(f, encoding="utf-8").read()):
        lines = [l for l in blk.split("\n") if l.strip() and "-->" not in l and not l.startswith("WEBVTT") and not re.match(r"^\d+$", l.strip())]
        if lines:
            cues.append(" ".join(lines))
    return "\n\n".join(cues)


def finances_item(nodes_by_item):
    """The last step of the thread: the WLF project's public totals, copied from api/finances.json (never guessed)."""
    f = os.path.join(DIST_DIR, "api/finances.json")
    d = json.load(open(f, encoding="utf-8"))
    p = next(x for x in d["projects"] if x["slug"] == FIN_PROJECT)
    cur = d["settings"]["currency"]
    t, m = p["total"], p["months"][-1]
    payers = sorted({x["payer"] for l in p["lines"] if l["amount"] for x in l.get("paid_by", [])})
    unknown = [l["item"] for l in p["lines"] if l["amount"] is None]
    # a line of kind "hours" is repository activity (Git history): shown as hours, never as money
    paid = [("%s: %.1f hours of activity in the repository (estimate), not money" % (l["item"], l["hours"])) if l["kind"] == "hours" and l.get("hours") is not None
            else ("%s: %.2f %s" % (l["item"], l["amount"], cur)) if l["amount"] is not None else ("%s: not given yet" % l["item"]) for l in p["lines"]]
    # AI tokens: the flat subscription is paid once for the platform (ledger line, kind subscription); the tokens' list-price value is information only and is
    # never added to total_amount (author decision 2026-12-11, docs/DESIGN.md section 10).
    tk = os.path.join(ROOT, "site/finances/tasks.yml")
    tp = next((x for x in (yaml.safe_load(open(tk, encoding="utf-8")).get("projects") or []) if x["project"] == FIN_PROJECT), None) if os.path.exists(tk) else None
    fee = next((l["amount"] for q in d["projects"] for l in q["lines"] if l["kind"] == "subscription" and l["amount"]), None)
    # The one cost number (docs/PLAN-2026-12-11-PROJECTS.md section 4): money spent = tasks.yml projects[].total_eur_excl_server
    # (author's active time x rate + subscription fee + AI billed per token). The Git-history hours are activity, never money.
    if tp is None: raise SystemExit("variant_data: no tasks.yml entry for %s, so the one cost number is missing" % FIN_PROJECT)
    spent = tp["total_eur_excl_server"]; active_h = tp["author_minutes"] / 60
    fin = dict(project=p["title"], currency=cur, ai_covered_amount=(tp or {}).get("ai_covered_eur"), subscription_month=fee, total_amount=spent, total_hours=active_h, month=m["month"],
               month_amount=spent, month_hours=active_h, unknown=t["unknown"], payers=payers, lines=paid,
               rate=d["settings"]["author_hourly_rate"], estimate_note="Money spent is the author's active time at the hourly rate plus the AI subscription fee; hours are estimated from the times of the author's own messages.",
               generated_at=d["generated_at"],
               ledger_url=SITE + "/en/finances/#fin-" + FIN_PROJECT, per_task_url=SITE + "/en/finances/#per-task")
    # the number is shown once (in the box below); the words say what it is and what it is not
    sentence = "What it has cost to publish this study here so far: the author's active time and the AI subscription fee. It is not the cost of the initial study. Paid by %s." % "; ".join(payers)
    para = ("The author's active time is counted from the times of his own messages, at %.2f %s an hour, since December 2026 when the work moved to this platform; earlier work is not counted. AI work covered by the flat subscription is not added. %d cost%s not given yet; nothing is guessed."
            % (fin["rate"], cur, t["unknown"], "" if t["unknown"] == 1 else "s"))
    return dict(
        id="finances", title="What it costs", kind="finances", sentence=sentence, paragraph=para,
        ai_note="Numbers copied from the public finances API (%s). Estimates are marked as estimates." % d["generated_at"][:10],
        sections=[dict(heading="Where each number comes from", text=clean(d["tasks"]["method"]), file="site/finances/tasks.yml"),
                  dict(heading="Lines in this project's ledger", text="\n".join("- " + x for x in paid), file="site/finances/%s.yml" % FIN_PROJECT)],
        sources=[dict(title="Public finances page, this project's ledger", url=fin["ledger_url"]),
                 dict(title="Cost per task", url=fin["per_task_url"]), dict(title="finances.json (the data)", url=SITE + "/api/finances.json")],
        neighbours=[dict(id="wlf-propaganda", title=nodes_by_item["wlf-propaganda"], type="relates-to", direction="out", kind="project", in_set=True, url="", item="wlf-propaganda"),
                    dict(id="osos", title=nodes_by_item["osos"], type="relates-to", direction="out", kind="project", in_set=True, url="", item="osos")],
        projects=[dict(id="wlf-propaganda", title=p["title"], distance=0, url=SITE + "/en/wlf-overview/")],
        file="site/finances/%s.yml" % FIN_PROJECT, changed=git_date("site/finances/%s.yml" % FIN_PROJECT), graph_id="finances",
        site_url=fin["ledger_url"], finance=fin)


def build_item(spec, g, nodes, qas, item_nodes):
    nid = spec["node"]
    gn = nodes[nid]
    front, srcs, sections, ai_note = {}, [], [], ""
    file = spec["file"]
    title, sentence, paragraph = spec.get("title") or gn["title"], "", ""

    if file.endswith(".md"):
        front, body = read_md(file)
        h1, intro, secs = split_sections(body)
        title = spec.get("title") or h1 or title
        prov = (front.get("options") or {}).get("provenance") or {}
        ai_note = f"Made by {prov.get('made_by','unknown')}; " + ("checked by a person." if prov.get("human_reviewed") else "not yet checked by a person.")
        secd = {h.lower(): t for h, t in secs}
        if "in plain words" in secd:                                  # wiki article
            plain = [p for p in prose(secd["in plain words"])]
            paragraph = clean(" ".join(plain)) if plain else ""
            m = re.search(r"^\*\*(.+?)\*\*", intro, re.M)
            sentence = clean(m.group(1)) if m else ""
            if "go deeper" in secd:
                for mm in re.finditer(r"\[([^\]]+)\]\((https?://[^)]+)\)", secd["go deeper"]):
                    srcs.append(dict(title=mm.group(1), url=mm.group(2)))
            wm = re.search(r"\[revision \d+\]\((https?://[^)]+)\)", secd.get("from wikipedia", ""))
            if wm:
                srcs.insert(0, dict(title=f"{title}, Wikipedia (quoted summary)", url=wm.group(1)))
        else:
            ps = prose(intro)
            if spec.get("sentence") == "lead":
                m = re.search(r"^\*\*(.+?)\*\*", intro, re.M)
                sentence = clean(m.group(1)) if m else first_sentence(clean(ps[0]))
            if spec.get("paragraph") == "first-section" and secs:
                paragraph = trim(secs[0][1], 3)
                secs = secs[1:]
            elif ps:
                paragraph = clean(" ".join(p for p in ps[:2] if not p.startswith("**")))
        if spec.get("sentence") == "graph":
            sentence = gn["summary"]
        for f in spec.get("more", []):
            _, b2 = read_md(f)
            secs = secs + split_sections(b2)[2]
        for h, t in secs:
            if h.lower() in SKIP_HEADINGS and "in plain words" not in secd:
                continue
            if h.lower() in SKIP_HEADINGS - {"summary"}:
                continue
            txt = trim(t)
            if txt:
                sections.append(dict(heading=h, text=txt, file=file))
    else:                                                              # item lives in the idea map only
        ai_note = "Written for the idea map (site/map/graph.yml) by AI; not yet checked by a person."
        sentence = gn["title"] if gn["kind"] == "bug" else first_sentence(qa_for(qas, nid)[0]["answers"][0]["short"])
        paragraph = gn["summary"]
        cl = claim_section(g, nodes, nid)
        if cl:
            sections.append(dict(heading="Claims and evidence in the idea map", text="\n".join(cl), file=file))

    for q in qa_for(qas, nid):                                         # plain answers to real questions
        s, qs = qa_section(q)
        sections.append(s); srcs += qs
        if spec["id"] == "osos" and not paragraph:
            pass
    if spec.get("paragraph", "").startswith("qa:"):
        q = next(q for q in qas if q["id"] == spec["paragraph"][3:])
        paragraph = clean("\n\n".join(paras(q["answers"][0]["full"])[:2]))
        sections = [s for s in sections if s["heading"] != q["title"]]
    if not paragraph and sections:
        paragraph = first_sentence(sections[0]["text"])
    if spec["kind"] == "idea" and gn["kind"] == "topic" and nid != "":
        cl = claim_section(g, nodes, nid)
        if cl:
            sections.append(dict(heading="Claims we track", text="\n".join(cl), file="site/map/graph.yml"))
    srcs += work_sources(g, nodes, nid)
    if gn.get("source_url"):
        srcs.append(dict(title=gn["title"], url=gn["source_url"]))
    if not sentence:
        sentence = first_sentence(paragraph)
    extra = {}
    if spec.get("video"):
        tr = [paragraph] + [x["text"] for x in sections[:1]]
        extra["video"] = dict(VIDEO, transcript=video_transcript() or clean("\n\n".join(t for t in tr if t)))
    if spec.get("depth"):
        extra["depth"] = DEPTH
    return dict(
        **extra, id=spec["id"], title=title, kind=spec["kind"], sentence=sentence, paragraph=paragraph,
        ai_note=ai_note, sections=sections[:MAX_SECTIONS], sources=dedupe(srcs),
        neighbours=neighbours(g, nodes, nid, item_nodes), projects=nearby_projects(g, nodes, nid),
        file=file, changed=git_date(file), graph_id=nid,
        site_url=gn.get("url") if gn["kind"] in ("project",) else f"{SITE}/en/{os.path.basename(file)[:-3]}/" if "wiki" in file else (gn.get("url") or ""),
    )


# ---------- full documents (paper chapters, method, data): a column each ----------
def doc_text(body):
    """MyST body -> the simple text the shell renders: headings, paragraphs, lists, quotes, tables, one-line figure notes."""
    out, lines, i = [], body.split("\n"), 0
    while i < len(lines):
        l = lines[i]
        m = re.match(r"^(:{3,})\{(\w+)\}\s*(.*)$", l)
        if m:
            fence, kind, arg = m.group(1), m.group(2), m.group(3)
            j = i + 1
            blk = []
            while j < len(lines) and lines[j].strip() != fence:
                blk.append(lines[j]); j += 1
            if kind == "figure":
                cap = [x for x in blk if x.strip() and not x.startswith(":")]
                out.append("Figure (shown on the full page): " + clean(cap[0] if cap else arg))
            elif kind == "table":
                out.append("Table: " + clean(arg)); out.append(""); out.extend(doc_text("\n".join(blk)).split("\n"))
            elif kind in ("note", "important", "warning", "tip", "admonition"):
                out.extend(doc_text("\n".join(blk)).split("\n"))
            else:
                out.append("")
            i = j + 1
            continue
        if re.match(r"^(:{3,}|:\w+:)", l.strip()) or re.match(r"^\([\w:.-]+\)=\s*$", l.strip()):
            i += 1; continue
        if l.strip().startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("```"):
                j += 1
            i = j + 1; continue
        if l.strip() == "$$":
            j = i + 1
            while j < len(lines) and lines[j].strip() != "$$":
                j += 1
            out.append("Formula: " + " ".join(x.strip() for x in lines[i + 1:j])); i = j + 1; continue
        if l.strip().startswith("$$"):
            out.append("Formula: " + l.strip().strip("$").strip()); i += 1; continue
        if l.strip().startswith("|"):
            out.append(re.sub(r"\*\*|`", "", l.strip())); i += 1; continue
        l = re.sub(r"\s*\[(?:-?@[^\]]*)\]", "", l)                         # citations [@key]
        out.append(re.sub(r"\{[a-z]+\}`([^`]*)`", r"\1", l)); i += 1
    txt = "\n".join(out)
    cleaned = []
    for ln in txt.split("\n"):
        cleaned.append(ln if ln.lstrip().startswith("|") else clean(ln))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(cleaned)).strip()


def commits_of(file, repo=None, repo_path=None, forge=None):
    """Last commits of a file: date, short hash, subject, link. No names of people."""
    try:
        r = subprocess.run(["git", "-C", repo or ROOT, "log", "-n", "12", "--format=%cs\t%h\t%s", "--", repo_path or file],
                           capture_output=True, text=True)
    except OSError:
        return []
    out = []
    for ln in r.stdout.strip().split("\n"):
        if ln.count("\t") >= 2:
            d, h, sub = ln.split("\t", 2)
            out.append(dict(date=d, hash=h, subject=public_subject(sub), url="%s/git/osos/%s/commit/%s" % (SITE, forge or "osos", h)))
    return out


def project_title(pid):
    """The one name of a project: its title in site/map/graph.yml (never a typed copy)."""
    try:
        for x in brand.expand(yaml.safe_load(open(os.path.join(ROOT, "site/map/graph.yml"), encoding="utf-8"))).get("projects", []):
            if x.get("slug") == pid: return x.get("title") or pid
    except OSError: pass
    return pid


def doc_item(cid, fname, label):
    rel = "site/projects/wlf-propaganda/" + fname
    front, body = read_md(rel)
    body = re.sub(r"^\([\w:.-]+\)=\s*$", "", body, flags=re.M)
    body = re.sub(r"^Draft based on the initial study.*\n", "", body, flags=re.M)   # the "draft" note is shown as the AI chip
    h1, intro, secs = split_sections(body)
    prov = (front.get("options") or {}).get("provenance") or {}
    ai = "Made by %s; %s" % (prov.get("made_by", "unknown"), "checked by a person." if prov.get("human_reviewed") else "not yet checked by a person.")
    body2 = re.sub(r"^# .*\n", "", body, count=1, flags=re.M)
    doc = doc_text(body2)
    lead = first_sentence(clean(next(iter(prose(intro)), "") or next(iter(prose(secs[0][1] if secs else "")), "")))
    para = trim(intro, 1) if prose(intro) else (first_sentence(doc))
    wp = SITE + "/en/" + fname[:-3] + "/"
    return dict(id=cid, title=h1 or label, kind="paper", sentence=lead or (h1 or label), paragraph=para or lead or label, doc=doc,
                ai_note=ai, sections=[dict(heading=h1 or label, text=lead or label, file=rel)],
                sources=[dict(title="This page on the site, with figures and tables", url=wp)],
                neighbours=[dict(id="wlf-propaganda", title=project_title("wlf-propaganda"), type="part-of", direction="out", kind="project", in_set=True, url="", item="wlf-propaganda")],
                projects=[dict(id="wlf-propaganda", title=project_title("wlf-propaganda"), distance=0, url=SITE + "/en/wlf-overview/")],
                file=rel, changed=git_date_proj("paper/" + fname), site_url=wp, graph_id="wlf-propaganda",
                commits=commits_of(None, PROJ_REPO, "paper/" + fname, "wlf-propaganda"), parent="wlf-propaganda")



def live_costs(obj):
    """Cost links in a case, "[About 191 euros](finances:<project>)", get the ledger's current total at build time,
    so the case never disagrees with the Costs page as work goes on (the number in case.yml is only a placeholder)."""
    f = os.path.join(DIST_DIR, "api/finances.json")
    if not os.path.exists(f): return obj
    projs = json.load(open(f, encoding="utf-8")).get("projects", [])
    tp = {x["project"]: x for x in (json.load(open(f, encoding="utf-8")).get("tasks") or {}).get("projects", [])}   # the one cost number (tasks.yml method)
    tot = {k: x["total_eur_excl_server"] for k, x in tp.items()}
    hrs = {k: x["author_minutes"] / 60 for k, x in tp.items()}   # "hours" in a case = the author's active hours
    hpat = re.compile(r"((?:about|About|حدود) )(six|seven|five|four|eight|[\d.]+|شش|هفت|پنج|چهار|هشت)( hours| ساعت)")
    pat = re.compile(r"\[([^\]]*?)(\d[\d,]*)([^\]\d]*)\]\(finances:([\w-]+)\)")
    def fix(m):
        t = tot.get(m.group(4))
        return m.group(0) if t is None else "[%s%d%s](finances:%s)" % (m.group(1), round(t), m.group(3), m.group(4))
    def walk(o):
        if isinstance(o, str):
            o = pat.sub(fix, o)
            m = re.search(r"\(finances:([\w-]+)\)", o)   # "about six hours" in the same text comes from the ledger too (7.2 h on the cost sheet)
            if m and hrs.get(m.group(1)):
                v = hrs[m.group(1)]
                o = hpat.sub(lambda h: ("%s%d minutes" % (h.group(1), round(v * 60))) if v < 1 else "%s%.1f%s" % (h.group(1), v, h.group(3)), o, 1)
            return o
        if isinstance(o, list): return [walk(x) for x in o]
        if isinstance(o, dict): return {k: walk(v) for k, v in o.items()}
        return o
    return walk(obj)

def case_files():
    """Every project with a case.yml; the first case (wlf-propaganda) stays first, the others follow by name."""
    fs = sorted(glob.glob(os.path.join(ROOT, "site/projects/*/case.yml")))
    rel = [os.path.relpath(f, ROOT) for f in fs]
    return sorted(rel, key=lambda r: (r != CASE_FILE, r))


def git_date(rel):
    r = subprocess.run(["git", "-C", ROOT, "log", "-1", "--format=%cs", "--", rel], capture_output=True, text=True)
    return r.stdout.strip() or datetime.date.today().isoformat()


def case_texts(case):
    """All text strings of a case: part text, findings, and the standard/expert versions."""
    for p in case.get("parts", []):
        for v in [p] + [p.get(k) or {} for k in AUDIENCES[1:]]:
            if v.get("text"): yield v["text"]
            for f in v.get("findings", []) or []: yield f


def referenced_docs(case):
    out = []
    for p in case.get("parts", []):
        for d in p.get("doors", []) + p.get("more", []):
            if d.get("doc"): out.append(d["doc"])
    for t in case_texts(case):
        out += re.findall(r"\]\(src:([\w-]+)\)", t)
    return out


def case_doc_item(slug):
    """A project page (site/projects/<slug>/<slug>.md) that a case opens in its side panel."""
    rel = "site/projects/%s/%s.md" % (slug, slug)
    if not os.path.exists(os.path.join(ROOT, rel)): return None
    front, body = read_md(rel)
    m = re.search(r"^# (.*)$", body, re.M)
    return dict(id=slug, title=m.group(1).strip() if m else slug, kind="page", file=rel, changed=git_date(rel),
                site_url=SITE + "/en/" + slug + "/", commits=commits_of(rel))


def git_date_proj(rel):
    r = subprocess.run(["git", "-C", PROJ_REPO, "log", "-1", "--format=%cs", "--", rel], capture_output=True, text=True)
    return r.stdout.strip() or datetime.date.today().isoformat()


def build():
    g, nodes = load_graph()
    qas = load_qa()
    item_nodes = {s["node"] for s in ITEMS}
    items = [build_item(s, g, nodes, qas, item_nodes) for s in ITEMS]
    # a neighbour that is one of the 12 items gets the item id, so the app can open it
    by_node = {}
    for it in items:
        if it["kind"] != "explainer":
            by_node.setdefault(it["graph_id"], it["id"])
    for it in items:
        for n in it["neighbours"]:
            n["item"] = by_node.get(n["id"], "")
    for it in items:
        for n in it["neighbours"]:
            if not n["item"]:
                n["item"] = "-"      # not one of the 12: link out to the current site
    titles = {it["id"]: it["title"] for it in items}
    for it in items:
        it["commits"] = commits_of(it["file"])
        if not it["commits"] and it["file"].startswith("site/projects/wlf-propaganda/"):     # the paper lives in its own repository
            it["commits"] = commits_of(None, PROJ_REPO, "paper/" + os.path.basename(it["file"]), "wlf-propaganda")
        if it["id"] == "propaganda":      # M8: the history of ideas, one click from the prerequisite
            it["links"] = [dict(label="How the idea developed: a story in chapters", url="/en/history/propaganda/"),
                           dict(label="River of schools of thought", url="/en/history/river/")]
    fin = finances_item(titles); fin["commits"] = commits_of(fin["file"])
    docs = [doc_item(*c) for c in CHAPTERS]
    cases, cases_fa, case_docs = [], {}, []
    seen_docs = set(DOOR_ITEMS) | {i["id"] for i in items} | {e["id"] for e in [fin] + docs}
    for rel in case_files():
        case = live_costs(yaml.safe_load(open(os.path.join(ROOT, rel), encoding="utf-8")))
        slug = case.get("project", "")
        case["file"] = rel
        case["changed"] = git_date_proj("case.yml") if slug == "wlf-propaganda" else git_date(rel)
        mf = os.path.join(ROOT, "site/messages", slug + ".yml")      # approved messages from readers (T4): date, part, kind, text, optional name
        case["messages"] = (yaml.safe_load(open(mf, encoding="utf-8")) or []) if os.path.exists(mf) else []
        cases.append(case)
        fa = os.path.join(ROOT, os.path.dirname(rel), "case.fa.yml")
        if os.path.exists(fa):
            c = live_costs(yaml.safe_load(open(fa, encoding="utf-8"))); c["file"] = os.path.dirname(rel) + "/case.fa.yml"; c["messages"] = case["messages"]
            cases_fa[slug] = c
        for d in referenced_docs(case):
            if d not in seen_docs:
                seen_docs.add(d); it = case_doc_item(d)
                if it: case_docs.append(it)
    return dict(extras=[fin] + docs, thread=THREAD, case=cases[0], cases=cases, cases_fa=cases_fa, case_docs=case_docs, generated_at=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                note=f"Text copied from existing {brand.EN} pages; AI drafts, not reviewed by a person. Built by tools/variant_data.py.",
                items=items)


# ---------- check ----------
def empty(v):
    return v is None or (isinstance(v, (str, list, dict)) and len(v) == 0) or (isinstance(v, str) and not v.strip())


def check(data):
    bad = []
    items = data.get("items", [])
    if len(items) != 12:
        bad.append(f"expected 12 items, found {len(items)}")
    for it in items + data.get("extras", []):
        for k in ("id", "title", "kind", "sentence", "paragraph", "ai_note", "sections", "sources", "neighbours",
                  "projects", "file", "changed", "site_url"):
            if empty(it.get(k)):
                bad.append(f"{it.get('id')}: {k} is empty")
        for i, s in enumerate(it.get("sections") or []):
            for k in ("heading", "text", "file"):
                if empty(s.get(k)):
                    bad.append(f"{it['id']}: sections[{i}].{k} is empty")
        for i, s in enumerate(it.get("sources") or []):
            for k in ("title", "url"):
                if empty(s.get(k)):
                    bad.append(f"{it['id']}: sources[{i}].{k} is empty")
        for i, n in enumerate(it.get("neighbours") or []):
            for k in ("id", "title", "type"):
                if empty(n.get(k)):
                    bad.append(f"{it['id']}: neighbours[{i}].{k} is empty")
        if "video" in it:
            for k in ("title", "src", "vtt", "poster", "transcript"):
                if empty(it["video"].get(k)):
                    bad.append(f"{it['id']}: video.{k} is empty")
        if it.get("paragraph") and words(it["paragraph"]) > 150:
            bad.append(f"{it['id']}: paragraph has {words(it['paragraph'])} words (max 150)")
        if it.get("file") and not os.path.exists(os.path.join(ROOT, it["file"])):
            bad.append(f"{it['id']}: file {it['file']} does not exist")
    known = {i["id"] for i in items} | {i["id"] for i in data.get("extras", [])}
    known |= {c["id"] for c in data.get("case_docs", [])}
    for case in data.get("cases", []):
        n = case.get("project")
        if not 3 <= len(case.get("parts", [])) <= 7:
            bad.append("case %s: expected 3 to 7 parts, found %d" % (n, len(case.get("parts", []))))
        for k in ("question", "project"):
            if empty(case.get(k)):
                bad.append("case %s: %s is empty" % (n, k))
        for p in case.get("parts", []):
            for k in ("id", "title", "text"):
                if empty(p.get(k)):
                    bad.append("case %s part %s: %s is empty" % (n, p.get("id"), k))
            for d in p.get("doors", []) + p.get("more", []):
                if d.get("url"): continue
                t = DOOR_ITEMS.get(d.get("doc"))
                if (t is None and d.get("doc") not in known) or (t not in (None, "paper") and t not in known):
                    bad.append("case %s part %s: door %s points to no item" % (n, p.get("id"), d.get("doc")))
    return bad


def write_sources(data, d):
    """Read-only source of every item's file, for the Edit tab (review markup removed, like the public pages)."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from strip_critic import strip
    import shutil
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for it in data["items"] + data.get("extras", []) + data.get("case_docs", []):
        p = os.path.join(ROOT, it["file"])
        txt = open(p, encoding="utf-8").read()
        if it["file"].endswith("graph.yml"):
            g = yaml.safe_load(txt)
            nodes = g.get("nodes", g) if isinstance(g, dict) else g
            hit = [n for n in nodes if isinstance(n, dict) and n.get("id") == it["graph_id"]]
            txt = "# The idea \"%s\" inside site/map/graph.yml\n" % it["title"] + (yaml.safe_dump(hit[0], allow_unicode=True, sort_keys=False) if hit else "")
        if it["file"].endswith(".md"):
            txt = strip(txt)
        open(os.path.join(d, it["id"] + ".txt"), "w", encoding="utf-8").write(txt)


# The fixed words of shell/case.html on the Farsi case page. AI draft (claude-sonnet-5-5), not reviewed by a native speaker.
FA_CHROME = [
    ('Loading the case…', 'در حال بارگذاری پرونده…'),
    ('aria-label="The seven parts of the case"', 'aria-label="هفت بخش پرونده"'),
    ('aria-label="More depth"', 'aria-label="جزئیات بیشتر"'),
    ('aria-label="All parts of the site"', 'aria-label="همهٔ بخش‌های سایت"'),
    ('<a href="/en/projects/">Projects</a>', '<a href="/en/projects/">پروژه‌ها</a>'),
    ('<a href="/en/problems/">Problems</a>', '<a href="/en/problems/">مسئله‌ها</a>'),
    ('<a href="/en/finances/">Costs</a>', '<a href="/en/finances/">هزینه‌ها</a>'),
    ('<a href="/en/about/">About BrandNameEn</a>', '<a href="/en/about/">دربارهٔ BrandNameFa</a>'),
    ('<a href="/git/osos/osos">Code</a>', '<a href="/git/osos/osos">کد</a>'),
    ('AI drafts, not reviewed by a person', 'پیش‌نویس‌های هوش مصنوعی؛ هیچ انسانی بررسی‌شان نکرده است'),
    ('This page needs JavaScript. The same study is on the <a href="/en/wlf-overview/">project page</a>.', 'این صفحه به جاوااسکریپت نیاز دارد. همین پژوهش در <a href="/en/wlf-overview/">صفحهٔ پروژه</a> هم هست.'),
]
FA_FIRST_CASE = 'نخستین پرونده: از یک مسئله تا یک مقاله ›'   # AI draft, not reviewed by a native speaker


def case_panel(data):
    """Only fields read by shell/case.js. Chapter bodies already load on demand."""
    fields = ("id", "title", "file", "site_url", "finance")
    rows = []
    for group in ("extras", "case_docs", "items"):
        for item in data.get(group) or []:
            row = {k: item[k] for k in fields if k in item}
            if item.get("doc"):
                row["doc"] = True
            rows.append(row)
    return {"items": rows}


def write_case_pages(dist):
    """/en/case/ (the list) and /en/case/<project>/ for every case; /fa/case/<project>/ where a case.fa.yml exists.
    All are the one template shell/case.html; case.js reads the project from the address."""
    tpl = open(os.path.join(ROOT, "shell/case.html"), encoding="utf-8").read()
    data = json.load(open(os.path.join(dist, "en/_app/content.json"), encoding="utf-8"))
    with open(os.path.join(dist, "en/_app/case-panel.json"), "w", encoding="utf-8") as out:
        json.dump(case_panel(data), out, ensure_ascii=False, separators=(",", ":"))

    def inline(obj):
        # the page's own data, so case.js can draw before content.json arrives; "</" and "<!--" cannot end the script early
        j = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        return '<script type="application/json" id="case-data">%s</script>' % j
    video = None
    for o in (data.get("extras") or []) + data["items"]:
        if o.get("id") == "wlf-explainer" and o.get("video"): video = o["video"]
    def meta(c, no, lang):
        need = any(p.get("video") == "wlf-propaganda-en" for p in c["parts"])
        other = (c["project"] in data.get("cases_fa", {})) if lang == "en" else any(x["project"] == c["project"] for x in data["cases"])
        return {"caseNo": no, "other": other, "video": video if need else None, "case": c}
    def page(path, title, desc, lang="en", obj=None):
        t = re.sub(r"<title>.*?</title>", "<title>%s</title>" % html.escape(title), tpl, 1)
        t = re.sub(r'(<meta name="description" content=")[^"]*"', lambda m: m.group(1) + html.escape(desc, quote=True) + '"', t, 1)
        if lang == "fa":
            t = t.replace('<html lang="en" dir="ltr">', '<html lang="fa" dir="rtl">', 1).replace('<body class="casepage">', '<body class="casepage" data-lang="fa">', 1)
            for a, b in FA_CHROME: t = t.replace(a, b, 1)
        elif obj:
            home = "/en/projects/" + html.escape(obj["case"]["project"]) + "/" if "case" in obj else "/en/projects/"
            t = t.replace('/en/wlf-overview/', home).replace('The same study is on the', 'See the')
        t = t.replace("<!--case-data-->", inline(obj) if obj is not None else "", 1)
        # the two small files the first draw needs are written into the page: a phone asks for only a few files at once
        for tag, kind in (('<link rel="stylesheet" href="/en/_app/paper.css">', "style"), ('<script src="/en/_app/say.js"></script>', "script")):
            body = open(os.path.join(ROOT, "shell", "paper.css" if kind == "style" else "say.js"), encoding="utf-8").read()
            if "</" + kind in body: continue
            t = t.replace(tag, "<%s>%s</%s>" % (kind, body, kind), 1)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8").write(t)
    page(os.path.join(dist, "en/case/index.html"), f"Cases · {brand.EN}", "Real studies published here, each from the problem to what was found, how we know, what comes next and what it cost.",
         obj={"list": [{"project": c["project"], "question": c["question"], "n": len(c["parts"])} for c in data["cases"]]})
    for no, c in enumerate(data["cases"]):
        page(os.path.join(dist, "en/case", c["project"], "index.html"), c["question"] + f" · {brand.EN}", c.get("description") or "One real study, from the problem to what was found, how we know, what comes next and what it cost, in %s short parts." % {3: "three", 4: "four", 5: "five", 6: "six", 7: "seven"}.get(len(c["parts"]), str(len(c["parts"]))), obj=meta(c, no, "en"))
    for slug, c in data.get("cases_fa", {}).items():
        page(os.path.join(dist, "fa/case", slug, "index.html"), c["question"] + f" · {brand.FA}", c.get("description") or c["question"], "fa", obj=meta(c, [x["project"] for x in data["cases"]].index(slug) if slug in [x["project"] for x in data["cases"]] else 0, "fa"))
    fp = os.path.join(dist, "fa/index.html")      # the Farsi home links its own Farsi case, not the English variant page
    if os.path.exists(fp) and "wlf-propaganda" in data.get("cases_fa", {}):
        h = open(fp, encoding="utf-8").read()
        h2 = re.sub(r'<a class="first-case" lang="en" dir="ltr" href="[^"]*"([^>]*)>[^<]*</a>',
                    lambda m: '<a class="first-case" href="/fa/case/wlf-propaganda/"%s>%s</a>' % (m.group(1), FA_FIRST_CASE), h, 1)
        if h2 != h: open(fp, "w", encoding="utf-8").write(h2)
    ip = os.path.join(dist, "en/index.html")      # home: one line under the first case, "More cases"
    if os.path.exists(ip) and len(data["cases"]) > 1:
        c2 = data["cases"][1]
        line = '<p class="morecases">More cases: <a href="/en/case/%s/">%s</a> · <a href="/en/case/">All cases</a></p>' % (c2["project"], html.escape(c2["question"]))
        h = open(ip, encoding="utf-8").read()
        if "<!--more-cases-->" in h: open(ip, "w", encoding="utf-8").write(h.replace("<!--more-cases-->", line, 1))
    print("case pages:", len(data["cases"]), "en,", len(data.get("cases_fa", {})), "fa")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case-pages", metavar="DIST")
    ap.add_argument("out", nargs="?", default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--check-only", metavar="FILE")
    a = ap.parse_args()
    if a.case_pages:
        return write_case_pages(a.case_pages)
    if a.check_only:
        data = json.load(open(a.check_only, encoding="utf-8"))
    else:
        data = build()
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        json.dump(data, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        write_sources(data, os.path.join(os.path.dirname(os.path.abspath(a.out)), "src"))
        print(f"wrote {a.out}: {len(data['items'])} items")
    if a.check or a.check_only:
        bad = check(data)
        for b in bad:
            print("FAIL", b)
        if bad:
            sys.exit(1)
        print("check ok: no empty field in", len(data["items"]), "items")


if __name__ == "__main__":
    main()
