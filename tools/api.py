#!/usr/bin/env python3
"""OSOS read-only JSON API for OSOS Explorer (docs/DESIGN.md section 6a).

  api.py [DIST]      write DIST/api/{graph,projects,records,status}.json and DIST/api/versions/  (DIST default: site/_build/staging/html)
  api.py --self-test run the privacy-filter checks

Sources (all in Git, nothing else): site/map/graph.yml, site/decisions.md, site/explorations.md, project pages,
dashboard/plan.csv (read only). records.json carries `explorations` (docs/DESIGN.md section 4a): hypothesis, what was
tried, result, outcome (kept, changed, dropped, in-progress), reason, who decided, dates, commits, and the records it
tested or led to.
Every file carries `generated_at` (UTC) and `commit`. Stdlib only.

Versions (osos/I-014): api/versions/index.json lists the latest 50 commits that changed site/map/graph.yml or
site/decisions.md, newest first, each with counts and the node ids added and removed against the next older listed
version; api/versions/<short sha>/graph.json is the graph as it was at that commit, built with `git show` through the
same parser. Commits before graph.yml existed are skipped (the graph cannot be rebuilt from decisions.md alone).
Retired or superseded items leave the current graph; the versions are how the past is reached.

Privacy filter for status notes: a note is published only if it has no local address, port, file path, e-mail,
foreign URL or word from the private .privacy-words.txt; otherwise it becomes "(note withheld)". If the *step* (the
public title of a plan line) would fail the same filter, the build fails: fix the plan, do not publish.
"""
import csv, datetime, json, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from study_words import graph_history, public_subject
import idea_map as im  # noqa: E402

ROOT = im.ROOT
PLAN = os.path.join(ROOT, "dashboard", "plan.csv")
WORDS = os.path.join(ROOT, ".privacy-words.txt")
FORGE_BASE = os.environ.get("FORGE_BASE", "https://ososcience.duckdns.org/git").rstrip("/")
SITE_URL = im.SITE_URL
PUBLIC = "https://ososcience.duckdns.org"
WITHHELD = "(note withheld)"
PLAN_STATUS = ("Done", "In progress", "Blocked", "To do", "Paused")
MAX_VERSIONS = 50

BAD = [re.compile(p, re.I) for p in (
    r"localhost", r"127\.", r"\b10\.\d+\.\d+\.\d+", r"192\.168\.", r"\b172\.(1[6-9]|2\d|3[01])\.", r"\b0\.0\.0\.0\b",
    r"\b[\w.-]+:\d{2,5}\b",                 # host:port
    r"file:", r"/home/", r"/Users/", r"@", r"~/",
)]
URL = re.compile(r"(?:https?://|www\.)[^\s)\]>\"']*", re.I)


def words():
    if not os.path.exists(WORDS):
        sys.exit("api.py: %s is missing; cannot apply the privacy filter" % WORDS)
    return [w.strip().lower() for w in open(WORDS, encoding="utf-8") if w.strip()]


def is_public(text, privacy_words):
    """True when `text` may be published."""
    if any(b.search(text) for b in BAD):
        return False
    for u in URL.findall(text):
        if not (u == PUBLIC or u.startswith(PUBLIC + "/")):
            return False
    low = text.lower()
    return not any(w in low for w in privacy_words)


# ------------------------------------------------------------------------------------------------ helpers
def git(*args):
    try:
        return subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:
        return ""


def stamp():
    return {"generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "commit": git("rev-parse", "--short", "HEAD") or None}


def plain(s):
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = s.replace("**", "").replace("\\", "")
    return re.sub(r"\s+", " ", s).strip()


def parse_records(text=None):
    """site/decisions.md -> {full id: {summary, fields, claims, date}}."""
    out, scope, tech, cur = {}, None, False, None
    lines = (open(im.DECISIONS, encoding="utf-8").read() if text is None else text).splitlines()
    for i, line in enumerate(lines):
        if line.startswith("## "):
            h = line[3:].strip()
            m = re.match(r"([a-z][a-z0-9-]*):", h)
            scope = m.group(1) if m else ("osos" if h.startswith("OSOS") else scope)
            cur = None
            continue
        m = re.match(r"### ([QPID])-(\d+) · [^·]*· (.*?) \((\d{4}-\d{2}-\d{2})\)\s*$", line)
        if m:
            full = "%s/%s-%s" % (scope, m.group(1), m.group(2))
            cur = out[full] = {"summary": "", "fields": {}, "claims": [], "date": m.group(4), "status_text": m.group(3)}
            continue
        if cur is None:
            continue
        m = re.match(r"^`[^`]+` · audience: \w+ · (.*)$", line)
        if m and not cur["summary"]:
            cur["summary"] = plain(m.group(1)); continue
        m = re.match(r"^- \*\*([^*]+?):\*\*\s*(.*)$", line)
        if m:
            name = m.group(1)
            if name not in ("Status history", "Links", "Reasons", "Options considered"):
                cur["fields"][name] = plain(m.group(2))
            continue
        m = re.match(r"^\s+- \*\*([A-Z]-\d+/C\d+)\*\*\s*(.*)$", line)
        if m:
            cur["claims"].append({"id": m.group(1), "text": plain(m.group(2))})
    return out


def decision_claims(text=None):
    """site/decisions.md -> {full id: [{id, statement, sources:[{title,url}], counters:[{statement,status,reply}]}]}.
    Keeps the links that parse_records() strips, so a decision's claims can be shown as the claims of an answer."""
    out, scope, cur = {}, None, None
    for line in (open(im.DECISIONS, encoding="utf-8").read() if text is None else text).splitlines():
        if line.startswith("## "):
            h = line[3:].strip()
            m = re.match(r"([a-z][a-z0-9-]*):", h)
            scope = m.group(1) if m else ("osos" if h.startswith("OSOS") else scope)
            cur = None
            continue
        m = re.match(r"### ([QPID])-(\d+) · ", line)
        if m:
            cur = out["%s/%s-%s" % (scope, m.group(1), m.group(2))] = []
            continue
        m = re.match(r"^\s+- \*\*[A-Z]-\d+/(C\d+)\*\*\s*(.*)$", line)
        if m and cur is not None:
            body = m.group(2)
            stmt, _, rest = body.partition(" Evidence: ")
            ev, _, co = rest.partition(" Counter-claims: ")
            srcs = []
            for t, u in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", ev):
                if u.startswith("/provenance/"):
                    u = SITE_URL + "/provenance-files/" + u[len("/provenance/"):]
                if u.startswith("https://"):
                    srcs.append({"title": plain(t), "url": u})
            counters = []
            co = plain(co)
            if co and not co.lower().startswith("none recorded"):
                cstmt, _, reply = co.partition(" Addressed: ")
                counters.append({"statement": cstmt.strip(), "status": "addressed" if reply else "open", "reply": reply.strip() or None})
            cur.append({"id": m.group(1), "statement": plain(stmt), "sources": srcs, "counters": counters})
    return out


EXPL_FIELDS = {"Summary": "summary", "Hypothesis": "hypothesis", "What was tried": "tried", "Result": "result",
               "Outcome": "outcome_note", "Reason": "reason", "Decided by": "decided_by", "Dates": "dates",
               "Commits": "commits_text", "Prompts": "prompts_text", "Related": "related_text"}


def parse_explorations(text=None):
    """site/explorations.md -> {full id: {field: plain text}} (see EXPL_FIELDS)."""
    if text is None:
        text = open(im.EXPLORATIONS, encoding="utf-8").read() if os.path.exists(im.EXPLORATIONS) else ""
    out, cur, short, last = {}, None, None, None
    for line in text.splitlines():
        m = re.match(r"^### (E-\d+) · ", line)
        if m:
            short, cur, last = m.group(1), None, None
            continue
        if cur is not None and last and re.match(r"^\s+\S", line):      # indented continuation (a numbered sub-list)
            cur[last] = (cur[last] + " " + plain(line.strip())).strip()
            continue
        m = re.match(r"^`([a-z][a-z0-9-]*)/(E-\d+)` · outcome: \*\*[a-z-]+\*\*(?: · (.*))?$", line)
        if m and m.group(2) == short:
            cur = out["%s/%s" % (m.group(1), m.group(2))] = {"summary": plain(m.group(3) or "")}
            continue
        if line.startswith("## ") or line.startswith("(e-"):
            cur = None if line.startswith("## ") else cur
            continue
        m = re.match(r"^- \*\*([^*]+?):\*\*\s*(.*)$", line)
        if m and cur is not None and m.group(1) in EXPL_FIELDS:
            last = EXPL_FIELDS[m.group(1)]
            cur[last] = plain(m.group(2))
        elif line.strip() == "" or not line.startswith(" "):
            last = None
    return out


def commit_url(c):
    """'abc1234' -> the osos repository; 'wlf-propaganda:abc1234' -> that project's repository."""
    repo, _, sha = c.rpartition(":")
    return "%s/osos/%s/commit/%s" % (FORGE_BASE, repo or "osos", sha)


def pretty(status):
    return status[:1].upper() + status[1:]


# ------------------------------------------------------------------------------------------------ questions and answers
def question_url(slug):
    return "%s/en/questions/%s/" % (SITE_URL, slug)


def claim_out(aid, c):
    return {"id": c["id"], "full_id": "%s/%s" % (aid, c["id"]), "statement": c["statement"].strip(),
            "sources": c["sources"], "quote": c.get("quote"), "certainty": "not rated", "basis": c.get("basis") or "evidence",
            "ref": c.get("ref"),
            "counter_claims": [{"id": x.get("id"), "statement": x["statement"].strip(), "status": x["status"], "reply": x.get("reply"),
                                "source_url": x.get("source_url"), "source_title": x.get("source_title"),
                                "raised_by": x.get("raised_by"), "raised_on": str(x["raised_on"]) if x.get("raised_on") else None}
                               for x in c.get("counter_claims") or []]}


def fa_out(q):
    """The optional Farsi draft of a question file (`fa:` block): title, short, full, claim statements, counter-claim texts.
    Quotes of sources are never translated. Returns None when the file has no Farsi draft."""
    f = q.get("fa")
    if not f:
        return None
    return {"status": f.get("status", "ai-draft"), "made_by": f.get("made_by"), "date": str(f.get("date") or ""),
            "title": f["title"].strip(), "short": f["short"].strip(), "full": f["full"].strip(),
            "claims": {k: v.strip() for k, v in (f.get("claims") or {}).items()},
            "counter_claims": {k: {"statement": (v.get("statement") or "").strip(), "reply": (v.get("reply") or None)}
                               for k, v in (f.get("counter_claims") or {}).items()}}


def build_questions(nodes, links, qs, faqs, recs, dclaims):
    """qa.json and faq.json content: files in site/qa/ plus decisions that answer a question (osos/Q-001 -> osos/D-001)."""
    out, ids = [], {}
    for slug, q in qs.items():
        a = (q.get("answers") or [{}])[0]
        aid = "qa/%s/%s" % (slug, a.get("id"))
        reviewed = a.get("status") in ("checked", "accepted")
        ent = {"id": "qa/%s" % slug, "slug": slug, "url": question_url(slug), "kind": "question", "type": q["type"], "status": q["status"],
               "audience": q.get("audience", "general"), "title": q["title"], "asked": str(q["asked"]), "asked_by": q["asked_by"],
               "asks_about": [t for t in q.get("asks_about") or []], "answer_status": a.get("status"), "reviewed": reviewed,
               "checked_by": a.get("checked_by"), "checked_on": str(a["checked_on"]) if a.get("checked_on") else None,
               "made_by": a.get("made_by"), "prompt": a.get("prompt"), "answer_id": a.get("id"),
               "short": a["short"].strip(), "full": a["full"].strip(),
               "claims": [claim_out(aid, dict(c, sources=([{"title": c["source_title"], "url": c["source_url"]}] if c.get("source_url") else [])))
                          for c in a.get("claims") or []],
               "history": [{"date": str(h["date"]), "event": h["event"], "by": h.get("by")} for h in q.get("history") or []],
               "history_url": "%s/osos/osos/commits/branch/main/%s" % (FORGE_BASE, q["_file"]), "file": q["_file"], "answered_by": None,
               "fa": fa_out(q)}
        out.append(ent); ids[ent["id"]] = ent
    for l in links:                                          # a decision that answers a question is that question's answer
        if l["type"] != "answers":
            continue
        d, qn = nodes.get(l["from"]), nodes.get(l["to"])
        if not d or not qn or d["kind"] != "decision" or qn["kind"] != "question" or qn["type"] != "record":
            continue
        dr, qr = recs.get(l["from"], {}), recs.get(l["to"], {})
        dec = dr.get("fields", {}).get("Decision") or dr.get("summary", "")
        short = dec if len(im.words_of(dec)) <= im.SHORT_MAX_WORDS else re.sub(r"\s*(Interim|Revised).*$", "", dr.get("summary", ""))
        slug = l["to"].lower().replace("/", "-")
        aid = "%s/A1" % l["to"]
        full = "\n\n".join(x for x in (dec, dr.get("fields", {}).get("Consequences")) if x)
        cl = dclaims.get(l["from"], [])
        ent = {"id": l["to"], "slug": slug, "url": question_url(slug), "kind": "question", "type": "how-we-chose", "status": qn["status"],
               "audience": qn["audience"], "title": qn["title"] if qn["title"].endswith("?") else qn["title"] + "?", "asked": qr.get("date"),
               "asked_by": "the author (see the record)", "asks_about": [], "answer_status": "ai-draft", "reviewed": False,
               "checked_by": None, "checked_on": None, "made_by": "AI planner (claude-opus-5-5), recorded in the decision",
               "prompt": None, "answer_id": "A1", "short": short.strip(), "full": full.strip(),
               "claims": [claim_out(aid, {"id": c["id"], "statement": c["statement"], "sources": c["sources"],
                                          "counter_claims": [dict(x, id="X%d" % (i + 1)) for i, x in enumerate(c["counters"])]}) for c in cl],
               "history": [{"date": qr.get("date"), "event": "question recorded", "by": None},
                           {"date": dr.get("date"), "event": "answered by decision %s (%s)" % (l["from"], dr.get("status_text")), "by": None}],
               "history_url": "%s/osos/osos/commits/branch/main/site/decisions.md" % FORGE_BASE, "file": "site/decisions.md",
               "answered_by": l["from"], "answer_note": "This answer is a decision record. Whether a person approved it is not recorded."}
        out.append(ent); ids[ent["id"]] = ent
    faq_out = []
    for scope, f in faqs.items():
        entries = []
        for e in sorted(f.get("entries") or [], key=lambda e: e["order"]):
            q = ids["qa/%s" % e["question"]]
            entries.append({"order": e["order"], "question_id": q["id"], "question": q["title"], "url": q["url"], "short": q["short"],
                            "answer_status": q["answer_status"], "reviewed": q["reviewed"], "reason": e["reason"],
                            "fa": ({"question": q["fa"]["title"], "short": q["fa"]["short"]} if q.get("fa") else None),
                            "picked_by": e["picked_by"], "approved_by": e.get("approved_by"),
                            "approved_on": str(e["approved_on"]) if e.get("approved_on") else None,
                            "source_pages": e["source_pages"]})
        last = git("log", "-1", "--format=%cI", "--", f["_file"]) or None
        faq_out.append({"scope": scope, "title": f["title"], "url": "%s/en/faq/" % SITE_URL if scope == "osos" else None,
                        "entries": entries, "last_change": last, "file": f["_file"],
                        "history_url": "%s/osos/osos/commits/branch/main/%s" % (FORGE_BASE, f["_file"])})
    return out, faq_out


# ------------------------------------------------------------------------------------------------ build
def build(dist):
    g = im.load_graph()
    qa = im.load_qa()
    errs = im.check(g, im.load_decisions(), qa)
    if errs:
        sys.exit("api.py: graph.yml check failed:\n  - " + "\n  - ".join(errs))
    nodes, links = im.build_model(g, qa)
    recs = parse_records()
    pw = words()
    st = stamp()
    api = os.path.join(dist, "api")
    os.makedirs(api, exist_ok=True)

    def write(name, obj):
        obj = dict(st, **obj)
        with open(os.path.join(api, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1, ensure_ascii=False)
        print("api/%s" % name)

    # ---- graph.json: nodes and typed links
    qlist, flist = build_questions(nodes, links, qa[0], qa[1], recs, decision_claims())
    qamap = {x["id"]: x for x in qlist}
    gnodes = graph_nodes(nodes, recs, parse_explorations(), qamap)
    write("graph.json", {"link_types": list(im.LINK_TYPES), "node_kinds": list(im.NODE_KINDS),
                         "audiences": list(im.AUDIENCES), "nodes": gnodes, "links": links})

    write("qa.json", {"note": "Questions with answers, claims and sources (docs/QA.md). reviewed is true only when a person has checked "
                              "the answer; every answer here is an AI draft. Question ids are slugs in the qa scope, an open author decision.",
                      "questions": qlist})
    write("faq.json", {"note": "FAQ lists curated from answered questions (docs/QA.md 1.5). Entries whose approved_by is empty are "
                              "AI drafts awaiting the author.", "faqs": flist})

    # ---- records.json
    rlist = []
    for k, n in nodes.items():
        if n["type"] != "record":
            continue
        r = recs.get(k, {})
        f = r.get("fields", {})
        rlist.append({"id": k, "display_id": n["id"].split("/")[1] if n["scope"] == "osos" else n["id"], "kind": n["kind"],
                      "status": n["status"], "scope": n["scope"], "audience": n["audience"], "title": n["title"],
                      "summary": r.get("summary", ""), "date": r.get("date"),
                      "decision": f.get("Decision") or f.get("Current answer") or f.get("What happened") or None,
                      "fields": f, "claims": r.get("claims", []), "url": n["url"]})
    by = {x["id"]: x for x in gnodes}
    pick = lambda t: [by[k] for k, n in nodes.items() if n["type"] == t]
    expl = parse_explorations()
    elist = []
    for k, n in nodes.items():
        if n["type"] != "exploration":
            continue
        f = expl.get(k, {})
        elist.append({"id": k, "display_id": k.split("/")[1] if n["scope"] == "osos" else k, "kind": "exploration",
                      "scope": n["scope"], "audience": n["audience"], "title": n["title"], "outcome": n["outcome"],
                      "summary": f.get("summary", ""), "hypothesis": f.get("hypothesis"), "tried": f.get("tried"),
                      "result": f.get("result"), "outcome_note": f.get("outcome_note"), "reason": f.get("reason"),
                      "decided_by": f.get("decided_by"), "started": n.get("started"), "decided": n.get("decided"),
                      "commits": [{"sha": c.rpartition(":")[2], "repo": c.rpartition(":")[0] or "osos", "url": commit_url(c)}
                                  for c in n.get("commits") or []],
                      "tested": [l["to"] for l in links if l["from"] == k and l["type"] == "tested"],
                      "led_to": [l["to"] for l in links if l["from"] == k and l["type"] == "led-to"],
                      "url": im.abs_url(n["url"])})
    elist.sort(key=lambda e: (e["started"] or "", e["id"]), reverse=True)     # newest first, like the page
    write("records.json", {"records": rlist, "explorations": elist, "topics": pick("topic"), "works": pick("work"), "proposals": pick("proposal"),
                           "bugs": pick("bug"), "claims": pick("claim"), "case_studies": pick("case-study")})

    # ---- projects.json
    updated = git("log", "-1", "--format=%cI", "--", "site/map/graph.yml") or None
    pdeliv = {}          # proposal node id -> its deliverables
    for p in g.get("proposals") or []:
        pdeliv[im.node_id("proposal", p["slug"])] = parse_deliverables(p.get("page"), p["slug"])
    pdel = {}            # project slug -> deliverables of its proposals (through part_of)
    for k, d in pdeliv.items():
        if nodes[k]["scope"]:
            pdel.setdefault(nodes[k]["scope"], []).extend(d)
    plist = []
    for p in g["projects"]:
        slug = p["slug"]
        rel = []
        for l in links:
            if l["from"] == slug and l["to"] in nodes and nodes[l["to"]]["type"] == "project":
                rel.append({"type": l["type"], "label": im.OUTWORD[l["type"]], "direction": "out", "project": l["to"]})
            elif l["to"] == slug and l["from"] in nodes and nodes[l["from"]]["type"] == "project":
                rel.append({"type": l["type"], "label": im.INVERSE[l["type"]], "direction": "in", "project": l["from"]})
        n = nodes[slug]
        nrec = sum(1 for x in nodes.values() if x["type"] == "record" and x["scope"] == slug and x["audience"] != "technical")
        plist.append({"slug": slug, "title": p["title"], "status": p["status"], "goal": p.get("goal") or "",
                      "topics": p.get("topics") or [], "repo": p.get("repo"),
                      "repo_url": "%s/%s" % (FORGE_BASE, p["repo"]) if p.get("repo") else None,
                      "wiki_url": n["url"] if p.get("page") else None, "related": rel,
                      "deliverables": pdel.get(slug, []), "finance": None, "records": nrec, "updated": updated})
    prop = [{"id": k, "title": n["title"], "status": n["status"], "part_of": n.get("part_of"), "scope": n["scope"],
             "cost": n.get("cost"), "summary": n.get("summary") or "", "url": n["url"], "deliverables": pdeliv.get(k, [])}
            for k, n in nodes.items() if n["type"] == "proposal"]
    write("projects.json", {"projects": plist, "proposals": prop,
                            "deliverables": [dict(d, proposal=k) for k, ds in pdeliv.items() for d in ds]})

    # ---- status.json from the plan (read-only, privacy filtered)
    items = []
    with open(PLAN, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            step, phase, status = row["step"].strip(), row["phase"].strip(), row["status"].strip()
            if not is_public(step, pw) or not is_public(phase, pw):
                sys.exit("api.py: plan step %s fails the privacy filter; edit dashboard/plan.csv (build stopped)" % row["id"])
            if status not in PLAN_STATUS:
                sys.exit("api.py: plan step %s has unknown status %r" % (row["id"], status))
            note = row["note"].strip()
            items.append({"id": row["id"], "phase": phase, "step": step, "status": status,
                          "note": (note if is_public(note, pw) else WITHHELD) if note else ""})
    write("status.json", {"items": items})

    # ---- versions: the graph at each commit that changed the map or the records (osos/I-014)
    write_versions(api, st)


def md_plain(t):
    """Table cell text without Markdown links, emphasis and code ticks."""
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    return re.sub(r"[*`]", "", t).strip()


def deliverable_status(text):
    t = text.strip().lower()
    if t.startswith("not started"):
        return "not-started"
    if t.startswith("done"):
        return "drafted" if "draft" in t or "not reviewed" in t else "done"
    return "in-progress"


def parse_deliverables(page, slug):
    """Deliverables of a proposal: the table under "## Deliverables" in its details page (page-details.md), or in the page itself.
    Each: id, title, measure, due, status (not-started, in-progress, drafted, done), status_text, current (null: not measured).
    The measure is the plan; nothing here has been measured yet, so current stays null."""
    if not page:
        return []
    base = os.path.join(ROOT, "site", page)
    for f in (base[:-3] + "-details.md", base):
        if not os.path.exists(f):
            continue
        lines = open(f, encoding="utf-8").read().split("\n")
        for i, ln in enumerate(lines):
            if not re.match(r"^##\s+Deliverables\s*$", ln):
                continue
            rows = []
            for r in lines[i + 1:]:
                if r.startswith("## "):
                    break
                if r.startswith("|"):
                    rows.append([c.strip() for c in r.strip().strip("|").split("|")])
            if len(rows) < 3:
                continue
            head = [c.lower() for c in rows[0]]
            col = lambda *names: next((j for j, h in enumerate(head) if h in names), None)
            ci, ct, cm, cd, cs = col("#", "id"), col("deliverable"), col("measure", "acceptance criterion"), col("due"), col("status")
            if ct is None or cm is None or cs is None:
                continue
            out = []
            for r in rows[2:]:
                if len(r) < len(head):
                    continue
                n = md_plain(r[ci]) if ci is not None else str(len(out) + 1)
                st = md_plain(r[cs])
                out.append({"id": "%s/%s" % (slug, n if not n.isdigit() else "D" + n), "title": md_plain(r[ct]), "measure": md_plain(r[cm]),
                            "due": md_plain(r[cd]) if cd is not None else None, "status": deliverable_status(st), "status_text": st,
                            "current": None})
            if out:
                return out
    return []


def graph_nodes(nodes, recs, expl=None, qamap=None):
    """Node list for graph.json. Every node: id, type, kind, scope, audience, status, level, title, summary, url."""
    expl = expl or {}
    qamap = qamap or {}
    out = []
    for k, n in nodes.items():
        item = {"id": k, "type": n["type"], "kind": n["kind"], "scope": n["scope"], "audience": n["audience"],
                "status": n["status"], "level": n.get("level"), "title": n["title"], "url": im.abs_url(n["url"])}
        if n["type"] == "record":
            item["display_id"] = n["id"].split("/")[1] if n["scope"] == "osos" else n["id"]
            item["summary"] = recs.get(k, {}).get("summary", "")
        elif n["type"] == "project":
            item["summary"] = n.get("goal") or ""
            item["topics"] = n.get("topics") or []
        elif n["type"] == "topic":
            item.update(summary=n.get("definition") or "", definition=n.get("definition") or "",
                        source_url=n.get("source_url"), broader=n.get("broader") or [])
        elif n["type"] == "work":
            item.update(summary="%s (%s). %s." % (n.get("authors"), n.get("year"), n["title"]), key=n.get("key"),
                        authors=n.get("authors"), year=n.get("year"), doi=n.get("doi"), source_url=n.get("source_url"))
        elif n["type"] == "proposal":
            item.update(summary=n.get("summary") or "", cost=n.get("cost"), part_of=n.get("part_of"),
                        page_url=im.abs_url(n["url"]))
        elif n["type"] in ("goal", "way"):
            item.update(summary=n.get("summary") or "", measure=n.get("measure"), hypothesis=n.get("hypothesis"),
                        note=n.get("note"), label=n.get("label"), evidence=n.get("evidence"))
        elif n["type"] in ("bug", "claim", "case-study"):
            item.update(summary=n.get("summary") or "", note=n.get("note"), source_url=n.get("source_url"),
                        sources=n.get("sources") or [])
        elif n["type"] == "exploration":
            item.update(display_id=k.split("/")[1] if n["scope"] == "osos" else k, outcome=n.get("outcome"),
                        summary=expl.get(k, {}).get("summary", ""), started=n.get("started"), decided=n.get("decided"))
        if n["id"] in qamap:                         # a question with an answer: link its page, show the answer's status
            qx = qamap[n["id"]]
            item.update(qa_slug=qx["slug"], qa_type=qx["type"], answer_status=qx["answer_status"], reviewed=qx["reviewed"],
                        url=qx["url"])
            if n["type"] == "question":
                item["summary"] = qx["short"]
        out.append(item)
    return out


def git_show(sha, path):
    try:
        r = subprocess.run(["git", "-C", ROOT, "show", "%s:%s" % (sha, path)], capture_output=True, text=True, timeout=20)
        return r.stdout if r.returncode == 0 else None
    except Exception:
        return None


def write_versions(api, st):
    vdir = os.path.join(api, "versions")
    if os.path.isdir(vdir):
        shutil.rmtree(vdir)
    os.makedirs(vdir)
    log = git("log", "--format=%H%x09%h%x09%cI%x09%s", "-n", str(MAX_VERSIONS * 2), "--", "site/map/graph.yml", "site/decisions.md",
              "site/explorations.md")
    entries = []
    for line in log.splitlines():
        full, short, date, subject = (line.split("\t", 3) + ["", "", "", ""])[:4]
        gtext = git_show(full, "site/map/graph.yml")
        if not gtext:
            continue                              # before graph.yml existed: skipped
        try:
            g = im.load_graph(gtext)
            nodes, links = im.build_model(g)
        except Exception as e:                    # an old file the current parser cannot read: skip, say why
            print("api/versions: skipped %s (%s)" % (short, e))
            continue
        recs = parse_records(git_show(full, "site/decisions.md") or "")
        expl = parse_explorations(git_show(full, "site/explorations.md") or "")
        entries.append({"sha": short, "commit": full, "date": date, "subject": public_subject(subject),
                        "nodes": graph_history(graph_nodes(nodes, recs, expl)), "links": links})
        if len(entries) >= MAX_VERSIONS:
            break
    index = []
    for i, e in enumerate(entries):
        older = entries[i + 1] if i + 1 < len(entries) else None
        ids = {n["id"] for n in e["nodes"]}
        lk = {(l["from"], l["type"], l["to"]) for l in e["links"]}
        if older:
            oids = {n["id"] for n in older["nodes"]}
            olk = {(l["from"], l["type"], l["to"]) for l in older["links"]}
            diff = {"added": sorted(ids - oids), "removed": sorted(oids - ids),
                    "links_added": len(lk - olk), "links_removed": len(olk - lk)}
        else:
            diff = {"added": sorted(ids), "removed": [], "links_added": len(lk), "links_removed": 0}
        index.append(dict({"sha": e["sha"], "date": e["date"], "subject": e["subject"], "nodes": len(ids),
                           "links": len(lk), "graph": "versions/%s/graph.json" % e["sha"],
                           "compared_with": older["sha"] if older else None}, **diff))
        os.makedirs(os.path.join(vdir, e["sha"]))
        with open(os.path.join(vdir, e["sha"], "graph.json"), "w", encoding="utf-8") as f:
            json.dump({"sha": e["sha"], "commit": e["commit"], "date": e["date"], "subject": e["subject"],
                       "link_types": list(im.LINK_TYPES), "nodes": e["nodes"], "links": e["links"]},
                      f, indent=1, ensure_ascii=False)
    with open(os.path.join(vdir, "index.json"), "w", encoding="utf-8") as f:
        json.dump(dict(st, max_versions=MAX_VERSIONS, current="graph.json",
                       note="Newest first. added/removed are node ids compared with the next older listed version. "
                            "Commits before site/map/graph.yml existed are not listed.",
                       versions=index), f, indent=1, ensure_ascii=False)
    print("api/versions/index.json (%d versions)" % len(index))


def self_test():
    pw = ["secretword"]
    ok = ["Fidus Writer leads; PubPub ruled out", "osos/osos-project-0.md", "See https://ososcience.duckdns.org/git/osos/osos", "Drafts written"]
    bad = ["running at localhost:8000", "MyST site at 127.0.0.1:8091", "at http://192.168.1.2", "see https://example.org/x", "/home/al/x",
           "mail a@b.org", "uses 10.0.0.5", "file:///x", "has SecretWord in it", "host.local:8099"]
    for t in ok:
        assert is_public(t, pw), t
    for t in bad:
        assert not is_public(t, pw), t
    print("api.py self-test OK")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        args = [a for a in sys.argv[1:] if not a.startswith("-")]
        build(args[0] if args else os.path.join(im.SITE, "_build", "staging", "html"))
