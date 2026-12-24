#!/usr/bin/env python3
"""OSOS idea map data (docs/DESIGN.md sections 5 and 6a).

  idea_map.py --check      validate site/map/graph.yml against site/decisions.md; exit 1 on any error
  idea_map.py --unplaced   offline JSON report of items with no place, including proposed placements in the search
  idea_map.py              check, then generate:
                             site/idea-map/graph.json   graph for the MCP server and scripts
                             site/idea-map.md           short page pointing to OSOS Explorer + a text list (no-JS fallback)

The interactive map is OSOS Explorer (explorer/, served at /explore/); the static SVG views were retired (osos/P-007).
Source of truth: site/map/graph.yml (typed links). Stdlib only; PyYAML is used when installed, else a small parser
for the flow-style subset graph.yml is written in.

The knowledge graph (docs/DESIGN.md section 5a) adds three node kinds next to projects and records:
  topic     id "topic/<slug>"      a discipline or concept, with a one-line plain definition; `broader` builds the tree
  work      id "work/<key>"        a cited paper or book (key = BibTeX key, lower-cased in the id); `cites` edges
  proposal  id "proposal/<slug>"   a research or work proposal; `part-of` a project or proposal, `addresses` records
  bug       id "bug/<slug>"        a flaw found in a theory, argument, claim or institution; `affects` topics or claims
  claim     id "claim/<slug>"      a sourced one-sentence statement; `supports` or `contradicts` other nodes
  case-study id "case/<slug>"      a concrete case (a country, a process); `case-of` topics
and link types: broader (topic -> broader topic), about (anything -> topic), cites (-> work), affects (bug -> topic or
claim), contradicts (claim -> claim, idea, bug or topic), case-of (case-study -> topic), implements (technical record or
proposal -> the idea, decision or proposal it implements). `supports` also runs from a claim to what it backs, and
`addresses` from a solution (idea, decision, project, proposal, topic) to a problem, question, idea or bug.

Explorations (docs/DESIGN.md section 4a) are records of what was tried: id "<scope>/E-<n>" (osos/E-001), listed under
`explorations:` in graph.yml (id, scope, audience, outcome, title, started, decided, commits, tested, led_to) and written
out in full in site/explorations.md (hypothesis, what was tried, result, outcome, reason, who decided). The check keeps
both in step. Outcomes: kept, changed, dropped, in-progress. Link types: tested (exploration -> the record, project or
proposal it tried out) and led-to (exploration -> the decision it led to). A dropped feature leaves the interface, but
its exploration stays in the current graph: a failed attempt is knowledge too.

Every node has a `level` for semantic zoom: 1 discipline, 2 field or main topic (projects too), 3 concept, idea,
record, bug, claim, case study, proposal, 4 works and technical records. Topics set it in graph.yml; other kinds get
a default by kind (bugs, claims and case studies may override it).
For current records only, record_proposals enables a separate placement object.
Its level is open-science, world or project. The offline checks and --unplaced
also run while proposals are off. They never accept an AI suggestion.

Audience is three-way: general (ideas, questions, principles), feature (something a reader sees or does),
technical (how it is built). Records whose status in decisions.md starts with "retired" or "superseded" are history:
they stay in decisions.md and Git, and are left out of graph.yml and the current graph (past versions: api.py).
"""
if __package__:
    from . import brand
else:
    import brand
import glob, json, os, re, sys
from collections import defaultdict, deque
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
GRAPH = os.path.join(SITE, "map", "graph.yml")
DECISIONS = os.path.join(SITE, "decisions.md")
EXPLORATIONS = os.path.join(SITE, "explorations.md")
OUT = os.path.join(SITE, "idea-map")
SITE_URL = os.environ.get("SITE_URL", "https://ososcience.duckdns.org").rstrip("/")
LINK_TYPES = ("depends-on", "supports", "part-of", "addresses", "answers", "supersedes", "relates-to",
              "broader", "about", "cites", "affects", "contradicts", "case-of", "implements", "tested", "led-to",
              "asks-about", "duplicate-of", "became", "discusses", "serves")
INVERSE = {"depends-on": "needed by", "supports": "supported by", "part-of": "contains", "addresses": "addressed by",
           "answers": "answered by", "supersedes": "superseded by", "relates-to": "related to",
           "broader": "narrower", "about": "topic of", "cites": "cited by", "affects": "affected by",
           "contradicts": "contradicted by", "case-of": "has case study", "implements": "implemented by",
           "tested": "tried out by", "led-to": "came out of",
           "asks-about": "asked about by", "duplicate-of": "asked again as", "became": "came from", "discusses": "discussed in", "serves": "served by"}
OUTWORD = {"depends-on": "depends on", "supports": "supports", "part-of": "is part of", "addresses": "addresses",
           "answers": "answers", "supersedes": "supersedes", "relates-to": "relates to",
           "broader": "is part of the broader topic", "about": "is about", "cites": "cites", "affects": "affects",
           "contradicts": "contradicts", "case-of": "is a case of", "implements": "implements",
           "tested": "tried out", "led-to": "led to",
           "asks-about": "asks about", "duplicate-of": "is a duplicate of", "became": "became", "discusses": "discusses", "serves": "serves"}
KINDS = {"Q": "question", "P": "problem", "I": "idea", "D": "decision"}
KIND_PLURAL = {"question": "Questions", "problem": "Problems", "idea": "Ideas", "decision": "Decisions",
               "topic": "Topics", "work": "Works", "proposal": "Proposals", "bug": "Bugs", "claim": "Claims",
               "case-study": "Case studies", "exploration": "Explorations", "goal": "Goals", "way": "Ways", "issue": "Technical issues"}
NODE_KINDS = ("project", "proposal", "topic", "bug", "claim", "case-study", "work", "question", "problem", "issue", "idea", "decision",
              "exploration", "answer", "discussion", "goal", "way")
AUDIENCES = ("general", "feature", "technical")
RECORD_STATUS = ("open", "answered", "proposed", "accepted", "planned", "resolved", "drafted", "contested", "duplicate", "moved")
# questions and answers (docs/QA.md): files in site/qa/. Question ids are slugs in the `qa` scope (qa/<slug>), not running numbers
# (open author decision, docs/QA.md 5.1); answers are A1.., claims C1.., counter-claims X1.. inside the question file.
QA_DIR = os.path.join(SITE, "qa")
QUESTION_TYPES = ("fact", "explanation", "how-we-chose", "values", "research", "error")
ANSWER_STATUS = ("ai-draft", "checked", "accepted", "contested", "superseded")
COUNTER_STATUS = ("open", "addressed", "accepted")
FAQ_REASONS = ("picked", "most-asked", "most-viewed")
SHORT_MAX_WORDS, SHORT_MAX_SENTENCE = 50, 15      # D-001 "Easy": about 15 words per sentence
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?:\+|00)?\d(?:[\s().-]?\d){8,}")
HISTORY_STATUS = ("retired", "superseded")          # records with these statuses are not in the current graph
PROJECT_STATUS = ("idea", "proposal", "active", "paused", "done")
WAY_STATUS = ("untested", "testing", "supported", "not-supported")   # a way is "supported" only with a linked test result with people (docs/UX.md 8.3)
OUTCOMES = ("kept", "changed", "dropped", "in-progress")   # exploration outcomes (docs/DESIGN.md section 4a)
TESTED_KINDS = ("question", "problem", "issue", "idea", "decision", "project", "proposal")
PREFIX = {"goal": "goal/", "way": "way/", "topic": "topic/", "work": "work/", "proposal": "proposal/", "bug": "bug/", "claim": "claim/", "case-study": "case/"}
RESERVED = ("goal", "way", "topic", "work", "proposal", "bug", "claim", "case", "api", "explore")   # may not be project slugs
DEFAULT_LEVEL = {"goal": 1, "way": 2, "project": 2, "proposal": 3, "bug": 3, "claim": 3, "case-study": 3, "work": 4, "exploration": 3}
SOLUTION_KINDS = ("idea", "decision", "project", "proposal", "topic", "case-study")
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


def load_graph(text=None):
    """Parse graph.yml (the working copy, or `text`, for example an old version from Git)."""
    if text is None:
        text = open(GRAPH, encoding="utf-8").read()
    try:
        import yaml
        return brand.expand(yaml.safe_load(text)) or {}
    except ImportError:
        return tiny_yaml(text)


def load_decisions(text=None):
    """Records in site/decisions.md: {full id: dict(kind, audience, scope, anchor, status, history)}.

    Audience comes from the record's line "`scope/ID` · audience: X · ..."; when absent, from the section
    (an "engineering" section means technical). history=True for retired or superseded records."""
    if text is None:
        text = open(DECISIONS, encoding="utf-8").read()
    recs, scope, tech, cur = {}, None, False, None
    for line in text.splitlines():
        if line.startswith("## "):
            h = line[3:].strip()
            m = re.match(r"([a-z][a-z0-9-]*):", h)
            scope = m.group(1) if m else ("osos" if h.startswith("OSOS") else scope)
            tech = "engineering" in h.lower()
            cur = None
            continue
        m = re.match(r"### ([QPID])-(\d+) · [^·]*· (.*?)\s*(?:\(\d{4}-\d{2}-\d{2}[^)]*\))?\s*$", line)
        if m:
            rid = "%s/%s-%s" % (scope, m.group(1), m.group(2))
            st = m.group(3).strip().lower()
            cur = recs[rid] = {"kind": KINDS[m.group(1)], "audience": "technical" if tech else "general", "scope": scope,
                               "anchor": ("" if scope == "osos" else scope + "-") + "%s-%s" % (m.group(1).lower(), m.group(2)),
                               "status_text": st, "history": st.startswith(HISTORY_STATUS)}
            continue
        m = re.match(r"^`([a-z][a-z0-9-]*/[QPID]-\d+)` · audience: (\w+)", line)
        if m and cur is not None and m.group(1) in recs:
            recs[m.group(1)]["audience"] = m.group(2)
    return recs


def load_explorations(text=None):
    """Entries in site/explorations.md: {full id: dict(anchor, title, outcome)}.

    An entry is a heading "### E-<n> · <title>" followed by a line "`<scope>/E-<n>` · outcome: **<outcome>** · ..."."""
    if text is None:
        if not os.path.exists(EXPLORATIONS):
            return {}
        text = open(EXPLORATIONS, encoding="utf-8").read()
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^### (E-\d+) · (.+?)\s*$", line)
        if m:
            cur = {"short": m.group(1), "title": m.group(2)}
            continue
        m = re.match(r"^`([a-z][a-z0-9-]*)/(E-\d+)` · outcome: \*\*([a-z-]+)\*\*", line)
        if m and cur is not None and m.group(2) == cur["short"]:
            full = "%s/%s" % (m.group(1), m.group(2))
            out[full] = {"title": cur["title"], "outcome": m.group(3), "scope": m.group(1),
                         "anchor": ("" if m.group(1) == "osos" else m.group(1) + "-") + m.group(2).lower()}
            cur = None
    return out


def node_id(kind, slug):
    return PREFIX[kind] + (slug.lower() if kind == "work" else slug)


def load_qa():
    """Question files site/qa/qa/<slug>.yml -> {slug: dict}, and FAQ files site/qa/faq/<scope>.yml -> {scope: dict}.
    Needs PyYAML (the files hold multi-line text). Each dict also gets `_file` (path relative to the repository)."""
    qs, faqs = {}, {}
    if not os.path.isdir(QA_DIR):
        return qs, faqs
    try:
        import yaml
    except ImportError:
        sys.exit("idea_map: PyYAML is needed to read site/qa/ (pip install pyyaml)")
    for kind, store in (("qa", qs), ("faq", faqs)):
        for f in sorted(glob.glob(os.path.join(QA_DIR, kind, "*.yml"))):
            key = os.path.basename(f)[:-4]
            d = brand.expand(yaml.safe_load(open(f, encoding="utf-8").read())) or {}
            d["_file"] = os.path.relpath(f, ROOT)
            d["_key"] = key
            d["_text"] = open(f, encoding="utf-8").read()
            store[key] = d
    return qs, faqs


def words_of(t):
    return re.findall(r"[^\s]+", t or "")


def sentences_of(t):
    return [x for x in re.split(r"(?<=[.!?])\s+", (t or "").strip()) if x]


def check_qa(qs, faqs, ids, kind_of):
    """Validate question and FAQ files (docs/QA.md 5.3). Returns a list of error strings."""
    errs = []
    answer_of = {}                                   # slug -> status of its first (current) answer
    for slug, q in qs.items():
        w = "qa/%s" % slug
        if not re.fullmatch(r"[a-z][a-z0-9-]*", slug):
            errs.append("%s: file name is not a lowercase slug" % w)
        if str(q.get("id")) != slug:
            errs.append("%s: id %r must equal the file name" % (w, q.get("id")))
        if q.get("scope") != "qa" or q.get("kind") != "question":
            errs.append("%s: scope must be qa and kind question" % w)
        if q.get("type") not in QUESTION_TYPES:
            errs.append("%s: type must be one of %s, not %r" % (w, ", ".join(QUESTION_TYPES), q.get("type")))
        if q.get("status") not in RECORD_STATUS:
            errs.append("%s: bad status %r" % (w, q.get("status")))
        if q.get("audience") not in AUDIENCES:
            errs.append("%s: bad audience %r" % (w, q.get("audience")))
        if not (q.get("title") or "").strip().endswith("?"):
            errs.append("%s: the title must be a question ending with '?'" % w)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(q.get("asked"))):
            errs.append("%s: asked must be a date YYYY-MM-DD" % w)
        if not q.get("asked_by"):
            errs.append("%s: asked_by is needed (a pseudonym or \"a reader\"; never an email or IP)" % w)
        for a in q.get("asks_about") or []:
            if a not in ids:
                errs.append("%s: asks_about %r is not a node id" % (w, a))
        text = re.sub(r"https?://\S+", " ", q.get("_text", ""))
        if EMAIL.search(text):
            errs.append("%s: an e-mail address is in the file (never published)" % w)
        if PHONE.search(text):
            errs.append("%s: a phone-number-like string is in the file" % w)
        answers = q.get("answers") or []
        seen_a = set()
        for a in answers:
            aid = "%s/%s" % (w, a.get("id"))
            if not re.fullmatch(r"A\d+", str(a.get("id"))) or a.get("id") in seen_a:
                errs.append("%s: answer id must be A<n> and unique" % aid)
            seen_a.add(a.get("id"))
            st = a.get("status")
            if st not in ANSWER_STATUS:
                errs.append("%s: answer status must be one of %s, not %r" % (aid, ", ".join(ANSWER_STATUS), st))
            if st == "ai-draft":
                if not a.get("made_by"):
                    errs.append("%s: an ai-draft needs made_by (the model)" % aid)
                pr = str(a.get("prompt") or "")
                if not (pr.startswith("pending:") or os.path.exists(os.path.join(ROOT, pr))):
                    errs.append("%s: an ai-draft needs prompt: a saved prompt file, or \"pending: <why>\"" % aid)
                if a.get("checked_by"):
                    errs.append("%s: ai-draft but checked_by is set; change the status when a person has checked" % aid)
            if st in ("checked", "accepted") and not (a.get("checked_by") and a.get("checked_on")):
                errs.append("%s: %s needs checked_by and checked_on" % (aid, st))
            sh = (a.get("short") or "").strip()
            if not sh:
                errs.append("%s: needs a short answer" % aid)
            else:
                if len(words_of(sh)) > SHORT_MAX_WORDS:
                    errs.append("%s: short answer has %d words (at most %d)" % (aid, len(words_of(sh)), SHORT_MAX_WORDS))
                ss = sentences_of(sh)
                avg = len(words_of(sh)) / max(1, len(ss))
                if avg > SHORT_MAX_SENTENCE:
                    errs.append("%s: short answer averages %.1f words per sentence (at most %d)" % (aid, avg, SHORT_MAX_SENTENCE))
            if not (a.get("full") or "").strip():
                errs.append("%s: needs a full answer" % aid)
            claims = a.get("claims") or []
            if not claims:
                errs.append("%s: an answer needs claims" % aid)
            cids = set()
            for c in claims:
                cid = "%s/%s" % (aid, c.get("id"))
                if not re.fullmatch(r"C\d+", str(c.get("id"))) or c.get("id") in cids:
                    errs.append("%s: claim id must be C<n> and unique" % cid)
                cids.add(c.get("id"))
                if not (c.get("statement") or "").strip():
                    errs.append("%s: claim has no statement" % cid)
                url = c.get("source_url")
                if c.get("ref"):
                    if c["ref"] not in ids:
                        errs.append("%s: ref %r is not a node id" % (cid, c["ref"]))
                elif c.get("basis") == "opinion":
                    errs.append("%s: opinion claims need a discussion export (not in this slice)" % cid)
                elif not url:
                    errs.append("%s: a claim needs a source_url (or a ref to a graph claim)" % cid)
                if url and (not str(url).startswith("https://") or not (c.get("source_title") or "").strip()):
                    errs.append("%s: source_url must be https and come with a source_title" % cid)
                cert = c.get("certainty") or {}
                if st == "ai-draft" and any(cert.get(k) for k in ("likelihood", "confidence", "rated_by")):
                    errs.append("%s: an AI draft may not rate certainty" % cid)
                xids = set()
                for x in c.get("counter_claims") or []:
                    xid = "%s/%s" % (cid, x.get("id"))
                    if not re.fullmatch(r"X\d+", str(x.get("id"))) or x.get("id") in xids:
                        errs.append("%s: counter-claim id must be X<n> and unique" % xid)
                    xids.add(x.get("id"))
                    if not (x.get("statement") or "").strip() or x.get("status") not in COUNTER_STATUS:
                        errs.append("%s: counter-claim needs a statement and a status (%s)" % (xid, ", ".join(COUNTER_STATUS)))
                    if x.get("status") in ("addressed", "accepted") and not x.get("reply"):
                        errs.append("%s: %s needs a reply" % (xid, x.get("status")))
                    if x.get("source_url") and not str(x["source_url"]).startswith("https://"):
                        errs.append("%s: source_url must be https" % xid)
            for m in re.findall(r"\[(C\d+)\]", a.get("full") or ""):
                if m not in cids:
                    errs.append("%s: full answer cites [%s], which is not a claim" % (aid, m))
        sts = [a.get("status") for a in answers]
        answer_of[slug] = sts
        if q.get("status") == "answered" and not any(x in ("checked", "accepted") for x in sts):
            errs.append("%s: status answered needs a checked or accepted answer" % w)
        if q.get("status") == "drafted" and "ai-draft" not in sts:
            errs.append("%s: status drafted needs an ai-draft answer" % w)
        if q.get("status") == "duplicate" and q.get("duplicate_of") not in ids:
            errs.append("%s: duplicate needs duplicate_of (a question id)" % w)
        if q.get("status") == "moved" and q.get("became") not in ids:
            errs.append("%s: moved needs became (a node id)" % w)
        if not q.get("history"):
            errs.append("%s: needs a history" % w)
    for scope, f in faqs.items():
        w = "faq/%s" % scope
        if not (f.get("title") or "").strip() or f.get("scope") != scope:
            errs.append("%s: needs a title and scope equal to the file name" % w)
        entries = f.get("entries") or []
        if not entries:
            errs.append("%s: no entries" % w)
        orders = [e.get("order") for e in entries]
        if len(set(orders)) != len(orders) or not all(isinstance(o, int) for o in orders):
            errs.append("%s: every entry needs a unique integer order" % w)
        for e in entries:
            q = e.get("question")
            if q not in qs:
                errs.append("%s: entry %r is not a question in site/qa/qa/" % (w, q)); continue
            if e.get("reason") not in FAQ_REASONS:
                errs.append("%s/%s: reason must be one of %s" % (w, q, ", ".join(FAQ_REASONS)))
            if not e.get("picked_by"):
                errs.append("%s/%s: says who picked it (picked_by)" % (w, q))
            if not e.get("source_pages"):
                errs.append("%s/%s: lists the pages it was drafted from (source_pages)" % (w, q))
            for sp in e.get("source_pages") or []:
                if not (sp.get("title") and str(sp.get("url", "")).startswith("https://")):
                    errs.append("%s/%s: source page needs a title and an https url" % (w, q))
            sts = answer_of[q]
            if e.get("approved_by"):
                if not e.get("approved_on"):
                    errs.append("%s/%s: approved_by needs approved_on" % (w, q))
                if not any(x in ("checked", "accepted") for x in sts):
                    errs.append("%s/%s: approved, but the answer is not checked or accepted" % (w, q))
            elif not str(e.get("picked_by")).startswith("AI draft"):
                errs.append("%s/%s: without approved_by, picked_by must say \"AI draft, awaiting ...\"" % (w, q))
    return errs


# ---------------------------------------------------------------------------------------------- check
def check_timelines(g, works, topics, extra):
    """site/timelines/*.yml: dated idea events, argument tree and model comparison for one topic (docs/UX.md 8.4-8.6)."""
    errs = []
    for f in sorted(glob.glob(os.path.join(SITE, "timelines", "*.yml"))):
        name = os.path.basename(f)
        try:
            import yaml
            t = yaml.safe_load(open(f, encoding="utf-8")) or {}
        except Exception as e:
            errs.append("%s: cannot parse (%s)" % (name, e)); continue
        if t.get("topic") not in topics:
            errs.append("%s: topic %r is not a topic" % (name, t.get("topic")))
        lanes = t.get("lanes") or {}
        ev = {}
        for e in t.get("events") or []:
            i = e.get("id")
            if i in ev:
                errs.append("%s: duplicate event %s" % (name, i))
            ev[i] = e
            if not isinstance(e.get("year"), int):
                errs.append("%s: event %s: year must be a number" % (name, i))
            if e.get("kind") not in ("theory", "finding", "challenge", "method"):
                errs.append("%s: event %s: bad kind %r" % (name, i, e.get("kind")))
            if e.get("lane") not in lanes:
                errs.append("%s: event %s: bad lane %r" % (name, i, e.get("lane")))
            if not e.get("title") or not e.get("text"):
                errs.append("%s: event %s: needs title and text" % (name, i))
            if str(e.get("work")).lower() not in works:
                errs.append("%s: event %s: work %r is not a work key (every event names its source)" % (name, i, e.get("work")))
            elif isinstance(e.get("year"), int) and works[str(e["work"]).lower()].get("year") < e["year"]:
                errs.append("%s: event %s: year is after its work (%s)" % (name, i, works[str(e["work"]).lower()].get("year")))
        for e in ev.values():
            for l in e.get("links") or []:
                if l.get("type") not in ("builds-on", "challenges", "supersedes") or l.get("to") not in ev or l.get("to") == e["id"]:
                    errs.append("%s: event %s: bad link %r" % (name, e["id"], l))
                elif ev[l["to"]]["year"] > e["year"]:
                    errs.append("%s: event %s: links to a later event %s" % (name, e["id"], l["to"]))
        for m in t.get("models") or []:
            if m.get("lane") not in lanes:
                errs.append("%s: model with bad lane %r" % (name, m.get("lane")))
            for k in ("evidence", "challenges"):
                for x in m.get(k) or []:
                    for i in x.get("events") or []:
                        if i not in ev:
                            errs.append("%s: model %s: %s names unknown event %r" % (name, m.get("lane"), k, i))
            for i in m.get("sources") or []:
                if i not in ev:
                    errs.append("%s: model %s: unknown source event %r" % (name, m.get("lane"), i))
        n = t.get("now") or {}
        if not n.get("text") or n.get("certainty") != "not rated":
            errs.append("%s: `now` needs text and certainty 'not rated' (no certainty method is decided, Q-009)" % name)
        def walk(node, depth=0):
            for k in ("because", "but", "however"):
                for c in node.get(k) or []:
                    if not c.get("text"):
                        errs.append("%s: argument %s: node without text" % (name, c.get("id")))
                    if not (c.get("works") or c.get("node")):
                        errs.append("%s: argument %s: every node needs a source (works) or a graph node" % (name, c.get("id")))
                    for w in c.get("works") or []:
                        if str(w).lower() not in works:
                            errs.append("%s: argument %s: %r is not a work key" % (name, c.get("id"), w))
                    if c.get("node") and c["node"] not in {x for x in extra} and not str(c["node"]).startswith(("bug/", "claim/")):
                        errs.append("%s: argument %s: unknown node %r" % (name, c.get("id"), c["node"]))
                    if k == "but" and c.get("status") not in ("open", "addressed"):
                        errs.append("%s: argument %s: an objection needs status open or addressed" % (name, c.get("id")))
                    walk(c, depth + 1)
        for a in t.get("arguments") or []:
            if a.get("claim") and a["claim"] not in extra:
                errs.append("%s: argument %s: claim %r not in graph.yml" % (name, a.get("id"), a["claim"]))
            walk(a)
    return errs


def question_sources(site, g, questions, papers, load):
    """Use the same keys as items_index, including one question shared by several papers."""
    from items_index import proposal_questions

    titles = {"qa/" + slug: q.get("title") for slug, q in questions.items()}
    reader = load(site / "reader-questions.yml")
    for i, entry in enumerate(reader["faq"], 1):
        key = entry.get("id", entry.get("source", str(i)))
        titles["reader/faq/" + key] = entry["en"][0]
    projects = {p["slug"] for p in g.get("projects") or []}
    for path in (site / "projects").glob("*/case.yml"):
        project = path.parent.name
        if project in projects and project != "wlf-propaganda":
            question = load(path).get("question")
            if question:
                titles["case/" + project] = question
    for proposal in g.get("proposals") or []:
        slug = proposal["slug"]
        path = site / "proposals" / (slug + ".yml")
        if not path.is_file():
            if not proposal.get("page"):
                continue
            path = site / proposal["page"]
        for qid, q, _ in proposal_questions(path):
            titles[f"proposal/{slug}/{qid}"] = q["text"]
    about = defaultdict(list)
    readings = {}
    for project, paper in papers.items():
        for q in paper.get("questions", []):
            slug = q["slug"]
            key = "research/" + slug
            about[key].append("paper/" + project)
            titles[key] = q.get("title") or titles.get(key)
            reading = reader["papers"].get(project, {}).get(slug)
            if reading:
                readings[f"reader/paper/{project}/{slug}"] = dict(
                    kind="question", title=reading["en"][0], level="project", project=project,
                    parent=key, asked_about=["paper/" + project])
    return titles, about, readings


def placement_graph(g, errors, questions=None, wording=None):
    """Current English placement graph, independent of the historical map's numeric zoom.

    Use scoped record keys and project slugs as in graph.yml. Namespace problem
    and paper slugs because the same slug can also denote a project or topic.
    Never treat legacy about, relates-to or infrastructure links as parents.
    """
    tools = os.path.dirname(os.path.abspath(__file__))
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import problems, idea_links

    site = Path(SITE)
    if questions is None:
        questions = load_qa()[0]
    if wording is None:
        wording = problems.load(site / "map/ideas.yml")
    bank = wording.get("ideas", {})
    items = {}

    def add(key, kind, row):
        if key in items:
            errors.append(f"{key}: duplicate placement")
        if row.get("kind") != kind:
            errors.append(f"{key}: kind must be {kind}")
        if "parents" in row:
            errors.append(f"{key}: use one parent, never a parents list")
        # Keep the working set small. Public text, facts and legacy links stay in their sources.
        fields = ("title", "level", "parent", "project", "nested_in", *TYPED_LINKS)
        items[key] = {"kind": kind, **{f: row[f] for f in fields if f in row}}

    for row in g.get("projects") or []:
        add(row["slug"], "project", row)
    for row in g.get("records") or []:
        expected = KINDS.get(str(row.get("id"))[:1])
        if expected in ("idea", "question") or row.get("kind") in ("idea", "question", "problem"):
            key = f"{row.get('scope')}/{row.get('id')}"
            if expected not in ("idea", "question", "problem"):
                errors.append(f"{key}: id and kind disagree")
                continue
            add(key, expected, row)
            if "addresses" in row:
                errors.append(f"{key}: use idea-problem-links.yml for addresses")
                items[key].pop("addresses")
    papers = problems.load(site / "map/papers.yml")
    for path in sorted((site / "projects").glob("*/paper.yml")):
        papers[path.parent.name] = problems.load(path)
    titles, about, readings = question_sources(site, g, questions, papers, problems.load)
    for row in g.get("question_placements") or []:
        key = row.get("id")
        if not isinstance(key, str) or key not in titles:
            errors.append(f"{key}: unknown question")
            continue
        add(key, "question", dict(row, title=titles[key]))
        if key in about:
            if "asked_about" in row:
                errors.append(f"{key}: research links come from the papers")
            items[key]["asked_about"] = about[key]
    for key in sorted(titles.keys() - items.keys()):
        errors.append(f"{key}: missing question placement")
    for key, row in readings.items():
        add(key, "question", row)

    for path in sorted((site / "problems").glob("*.yml")):
        row = problems.load(path)
        row.setdefault("kind", "problem")
        add("problem/" + row["id"], "problem", row)
    for project in sorted(papers):
        add("paper/" + project, "paper", dict(kind="paper", title=papers[project].get("title", project),
                                             level="project", project=project, reports_on=[project]))

    # Keep the existing person-only link decisions authoritative, including rejections.
    decisions = {(r["idea"], r["problem"]): r for r in idea_links.load()}
    for local, note in bank.items():
        key = "osos/" + local
        if any(f in note for f in ("kind", "level", "parent", "project")):
            errors.append(f"{key}: put placement fields on the graph record")
        targets = note.get("proposed_addresses", [])
        if not isinstance(targets, list) or not all(isinstance(t, str) for t in targets):
            errors.append(f"{key}: proposed_addresses must be a list of problem slugs")
            continue
        for target in targets:
            decisions.setdefault((local, target), {"state": "proposed"})
    for (local, slug), link in decisions.items():
        if link["state"] == "rejected":
            continue
        key = "osos/" + local
        if items.get(key, {}).get("kind") != "idea":
            errors.append(f"{key}: addresses must start at an idea")
            continue
        items[key].setdefault("addresses", []).append("problem/" + slug)

    roots = {"problem/" + slug for slug in problems.ROOTS}
    for row in items.values():
        if row["kind"] != "problem":
            continue
        if isinstance(row.get("parent"), str):
            parent = "problem/" + row["parent"]
            # PROBLEM-LEVELS requires provisional parents on the two world
            # branches. In §2 world problems stand alone or below other world problems.
            if row.get("level") == "world" and parent in roots:
                del row["parent"]
            else:
                row["parent"] = parent
        if "serves" in row:
            row["serves"] = ["problem/" + str(row["serves"])]
    if {k for k, r in items.items() if r["kind"] == "problem" and r.get("level") == "open-science"
            and "parent" not in r} != roots:
        errors.append("expected the four fixed open-science problem roots")
    check_placements(items, errors, problems.LEVELS)
    return items


PLACEMENT_LINKS = {
    "addresses": ("idea", ("problem",)),
    "works_on": ("project", ("problem", "idea")),
    "asked_about": ("question", ("problem", "idea", "paper")),
    "reports_on": ("paper", ("project",)),
    "serves": ("problem", ("problem",)),
}

# A related problem can be followed, but never supplies a placement or a count.
TYPED_LINKS = {**PLACEMENT_LINKS, "related": ("problem", ("problem",))}


def check_placements(items, errors, levels):
    parents = {}
    for key, row in items.items():
        kind, level, parent = row["kind"], row.get("level"), row.get("parent")
        if level not in levels:
            errors.append(f"{key}: level must be one of {', '.join(levels)}")
        if "parent" in row:
            if not isinstance(parent, str) or not parent:
                errors.append(f"{key}: parent must be one item id")
            elif parent == key:
                errors.append(f"{key}: cannot be its own parent")
            elif items.get(parent, {}).get("kind") != kind:
                errors.append(f"{key}: parent {parent} must be an existing {kind}")
            else:
                parents[key] = parent
                if level != "project" and items[parent].get("level") != level:
                    errors.append(f"{key}: invalid parent level for {parent}")
        if kind == "project":
            if parent != row.get("nested_in") or (level == "project") != bool(parent):
                errors.append(f"{key}: a subproject needs level project and parent matching nested_in")
        if level == "project" and kind != "project":
            project = row.get("project")
            if not isinstance(project, str) or items.get(project, {}).get("kind") != "project":
                errors.append(f"{key}: project level requires an existing project")
            if kind == "problem" and "serves" not in row:
                errors.append(f"{key}: project problem must serve a world problem")
        elif "project" in row:
            errors.append(f"{key}: unexpected project field")
        for field, (source, kinds) in TYPED_LINKS.items():
            if field not in row:
                continue
            targets = row[field]
            if kind != source or not isinstance(targets, list):
                errors.append(f"{key}: {field} must be a list on a {source}")
                continue
            for target in targets:
                if not isinstance(target, str) or items.get(target, {}).get("kind") not in kinds:
                    errors.append(f"{key}: {field} target {target} must be an existing {' or '.join(kinds)}")
                elif field == "serves" and (level != "project" or items[target].get("level") != "world"):
                    errors.append(f"{key}: serves must connect a project problem to a world problem")
                elif field == "related" and (level != "world" or items[target].get("level") != "open-science"
                                             or "parent" in items[target]):
                    errors.append(f"{key}: related must connect a world problem to an open-science root")

    # Walk each parent edge once, even on a branch deeper than Python's recursion limit.
    done = set()
    for start in parents:
        key = start
        path = set()
        while key in parents and key not in done:
            if key in path:
                errors.append(f"{key}: parent cycle")
                break
            path.add(key)
            key = parents[key]
        done.update(path)


def unplaced(items):
    """A topic or area alone cannot place an item. Follow parents and typed links transitively."""
    incoming = defaultdict(list)
    placed = set()
    for key, row in items.items():
        if row["kind"] == "problem" and row["level"] in ("world", "open-science") and "parent" not in row:
            placed.add(key)
        for field in ("parent", "project"):
            if field in row:
                incoming[row[field]].append(key)
        for field in PLACEMENT_LINKS:
            for target in row.get(field, []):
                incoming[target].append(key)
    queue = deque(placed)
    while queue:
        for child in incoming[queue.popleft()]:
            if child not in placed:
                placed.add(child)
                queue.append(child)
    return [dict(id=k, kind=items[k]["kind"], level=items[k]["level"], title=items[k].get("title", ""),
                 reason="No parent, project or typed link reaches a world or open-science problem")
            for k in sorted(items.keys() - placed)]


def placement_enabled():
    config = Path(ROOT, "editor/config.json")
    if not config.is_file():
        return False
    features = json.loads(config.read_text(encoding="utf-8")).get("features")
    return isinstance(features, dict) and features.get("record_proposals") is True


def attach_placements(nodes, items):
    """Only add proposal metadata to existing nodes. Never replace numeric zoom or add public pages."""
    if not placement_enabled():
        return
    for key in nodes.keys() & items.keys():
        row = items[key]
        # Match the editor's typed relation names (asked-about, works-on, reports-on).
        fields = ("level", "parent", "project", *TYPED_LINKS)
        nodes[key]["placement"] = {"state": "proposed",
                                   **{f.replace("_", "-"): row[f] for f in fields if f in row}}


def check(g, decs, qa=None, *, placements=None):
    errs = []
    projects = {p["slug"]: p for p in g.get("projects") or []}
    if len(projects) != len(g.get("projects") or []):
        errs.append("duplicate project slug")
    for p in projects.values():
        if p.get("status") not in PROJECT_STATUS:
            errs.append("project %s: bad status %r" % (p["slug"], p.get("status")))
        if not re.fullmatch(r"[a-z][a-z0-9-]*", str(p["slug"])):
            errs.append("project slug %r is not a lowercase slug" % p["slug"])
        if p["slug"] in RESERVED:
            errs.append("project slug %r is reserved" % p["slug"])
    recs, ids = {}, set(projects)
    for r in g.get("records") or []:
        full = "%s/%s" % (r.get("scope"), r.get("id"))
        if full in recs:
            errs.append("duplicate record %s" % full)
        recs[full] = r
        if r.get("scope") not in projects:
            errs.append("record %s: scope %r is not a project" % (full, r.get("scope")))
        if not re.fullmatch(r"[QPID]-\d+", str(r.get("id"))) or (KINDS.get(str(r.get("id"))[:1]) != r.get("kind") and not (r.get("kind") == "issue" and str(r.get("id"))[:1] == "P")):
            errs.append("record %s: id and kind %r disagree" % (full, r.get("kind")))
        if r.get("audience") not in AUDIENCES:
            errs.append("record %s: bad audience %r" % (full, r.get("audience")))
        if r.get("status") not in RECORD_STATUS:
            errs.append("record %s: bad status %r" % (full, r.get("status")))
        if full in ids:
            errs.append("id %s is also a project slug" % full)
    ids |= set(recs)
    for full, d in decs.items():
        r = recs.get(full)
        if d.get("history"):
            if r:
                errs.append("%s is %s in decisions.md: remove it from graph.yml (history lives in Git)" % (full, d["status_text"]))
            continue
        if not r:
            errs.append("decisions.md has %s but graph.yml has no node for it" % full); continue
        if (r.get("kind") != d["kind"] and not (r.get("kind") == "issue" and d["kind"] == "problem")) or r.get("audience") != d["audience"]:
            errs.append("%s: graph.yml says %s/%s, decisions.md says %s/%s"
                        % (full, r.get("kind"), r.get("audience"), d["kind"], d["audience"]))
    for full in recs:
        if full not in decs:
            errs.append("graph.yml has record %s that is not in decisions.md" % full)

    # ---- topics
    topics = {}
    for t in g.get("topics") or []:
        s = str(t.get("id"))
        if not re.fullmatch(r"[a-z][a-z0-9-]*", s):
            errs.append("topic id %r is not a lowercase slug" % s)
        if s in topics:
            errs.append("duplicate topic %s" % s)
        topics[s] = t
        d = (t.get("definition") or "").strip()
        if not t.get("title"):
            errs.append("topic %s: no title" % s)
        if not d or "\n" in d or len(d) > 260 or not d.endswith("."):
            errs.append("topic %s: needs a one-line plain definition (one sentence, at most 260 characters, ending with '.')" % s)
        if t.get("url") and not str(t["url"]).startswith("https://"):
            errs.append("topic %s: url must be https" % s)
        if len(t.get("broader") or []) > 2:
            errs.append("topic %s: at most two broader topics" % s)
        if t.get("level") not in (1, 2, 3):
            errs.append("topic %s: level must be 1 (discipline), 2 (field or main topic) or 3 (concept)" % s)
    for s, t in topics.items():
        for b in t.get("broader") or []:
            if b not in topics:
                errs.append("topic %s: broader %r is not a topic" % (s, b))
            if b == s:
                errs.append("topic %s is broader than itself" % s)
    def cyc(s, seen):
        if s in seen:
            return True
        return any(cyc(b, seen | {s}) for b in (topics.get(s, {}).get("broader") or []) if b in topics)
    for s in topics:
        if cyc(s, set()):
            errs.append("topic %s: the broader chain has a cycle" % s)
    tids = {node_id("topic", s) for s in topics}

    # ---- works
    works = {}
    for w in g.get("works") or []:
        k = str(w.get("key"))
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_:-]*", k):
            errs.append("work key %r is not a BibTeX-style key" % k)
        if k.lower() in works:
            errs.append("duplicate work %s" % k)
        works[k.lower()] = w
        for f in ("title", "authors"):
            if not w.get(f):
                errs.append("work %s: no %s" % (k, f))
        if not isinstance(w.get("year"), int):
            errs.append("work %s: year must be a number" % k)
        if not (w.get("doi") or w.get("url")):
            errs.append("work %s: needs a doi or a url" % k)
        if w.get("doi") and not re.fullmatch(r"10\.\d{4,9}/\S+", str(w["doi"])):
            errs.append("work %s: doi %r looks wrong" % (k, w["doi"]))
        if w.get("url") and not str(w["url"]).startswith("https://"):
            errs.append("work %s: url must be https" % k)
        if not w.get("about"):
            errs.append("work %s: needs at least one `about` topic" % k)
        for a in w.get("about") or []:
            if a not in topics:
                errs.append("work %s: about %r is not a topic" % (k, a))
    wids = {node_id("work", k) for k in works}

    # ---- proposals
    props = {}
    for p in g.get("proposals") or []:
        s = str(p.get("slug"))
        if not re.fullmatch(r"[a-z][a-z0-9-]*", s):
            errs.append("proposal slug %r is not a lowercase slug" % s)
        if s in props:
            errs.append("duplicate proposal %s" % s)
        props[s] = p
        if not p.get("title"):
            errs.append("proposal %s: no title" % s)
        if p.get("status") not in PROJECT_STATUS:
            errs.append("proposal %s: bad status %r" % (s, p.get("status")))
        if not (p.get("page") or p.get("summary")):
            errs.append("proposal %s: needs a page or a summary" % s)
        if p.get("page") and not os.path.exists(os.path.join(SITE, p["page"])):
            errs.append("proposal %s: page %s does not exist" % (s, p["page"]))
        c = str(p.get("cost") or "").strip()
        if not c:
            errs.append("proposal %s: needs a cost estimate or \"not estimated\"" % s)
        for a in p.get("about") or []:
            if a not in topics:
                errs.append("proposal %s: about %r is not a topic" % (s, a))
    pids = {node_id("proposal", s) for s in props}
    for s, p in props.items():
        if p.get("part_of") and p["part_of"] not in set(projects) | pids:
            errs.append("proposal %s: part_of %r is not a project or proposal" % (s, p["part_of"]))
        if p.get("part_of") == node_id("proposal", s):
            errs.append("proposal %s is part of itself" % s)
        for a in p.get("addresses") or []:
            if a not in recs and a not in pids:
                errs.append("proposal %s: addresses %r is not a record or proposal" % (s, a))
    # ---- goals and ways (docs/UX.md sections 0 and 8.3)
    gids, wayids = {}, {}
    for sect, kind, store in (("goals", "goal", gids), ("ways", "way", wayids)):
        for x in g.get(sect) or []:
            s_ = str(x.get("id"))
            if not re.fullmatch(r"[a-z][a-z0-9-]*", s_):
                errs.append("%s id %r is not a lowercase slug" % (kind, s_))
            if node_id(kind, s_) in store:
                errs.append("duplicate %s %s" % (kind, s_))
            store[node_id(kind, s_)] = x
            if not x.get("title") or not x.get("measure"):
                errs.append("%s %s: needs a title and a measure (a way without a measure is not a way)" % (kind, s_))
            if kind == "way":
                if not x.get("hypothesis"):
                    errs.append("way %s: needs a hypothesis" % s_)
                if x.get("status") not in WAY_STATUS:
                    errs.append("way %s: status must be one of %s, not %r" % (s_, ", ".join(WAY_STATUS), x.get("status")))
                if x.get("status") == "supported" and not x.get("evidence"):
                    errs.append("way %s: supported needs evidence (a test result with people)" % s_)
    # ---- bugs, claims, case studies
    extra = {}
    for sect, kind, need in (("bugs", "bug", "statement"), ("claims", "claim", "statement"), ("case_studies", "case-study", "summary")):
        for x in g.get(sect) or []:
            s_ = str(x.get("id"))
            if not re.fullmatch(r"[a-z][a-z0-9-]*", s_):
                errs.append("%s id %r is not a lowercase slug" % (kind, s_))
            k = node_id(kind, s_)
            if k in extra:
                errs.append("duplicate %s %s" % (kind, s_))
            extra[k] = (kind, x)
            if not x.get("title") or not (x.get(need) or "").strip():
                errs.append("%s %s: needs a title and a %s" % (kind, s_, need))
            if x.get("level") is not None and x.get("level") not in (1, 2, 3, 4):
                errs.append("%s %s: bad level %r" % (kind, s_, x.get("level")))
            for f in ("evidence", "source", "sources"):
                for w in x.get(f) or []:
                    if str(w).lower() not in works:
                        errs.append("%s %s: %s %r is not a work key" % (kind, s_, f, w))
            if x.get("source_url") and not str(x["source_url"]).startswith("https://"):
                errs.append("%s %s: source_url must be https" % (kind, s_))
            if kind == "claim" and not (x.get("source") or x.get("source_url")):
                errs.append("claim %s: a claim needs a source (a work key) or a source_url" % s_)
            if kind == "bug" and not (x.get("evidence") or x.get("source_url")):
                errs.append("bug %s: a bug needs evidence (work keys) or a source_url" % s_)
            if kind == "bug" and not x.get("affects"):
                errs.append("bug %s: say what it affects" % s_)
            if kind == "case-study" and not x.get("case_of"):
                errs.append("case study %s: needs case_of topics" % s_)
            for c in x.get("case_of") or []:
                if c not in topics:
                    errs.append("case study %s: case_of %r is not a topic" % (s_, c))
    # ---- explorations (records of what was tried, docs/DESIGN.md section 4a)
    expl = {}
    page = load_explorations() if decs is not None else {}
    for x in g.get("explorations") or []:
        full = "%s/%s" % (x.get("scope"), x.get("id"))
        if not re.fullmatch(r"E-\d+", str(x.get("id"))):
            errs.append("exploration %s: id must be E-<n>" % full)
        if full in expl or full in recs:
            errs.append("duplicate exploration %s" % full)
        expl[full] = x
        if x.get("scope") not in projects:
            errs.append("exploration %s: scope %r is not a project" % (full, x.get("scope")))
        if x.get("audience") not in AUDIENCES:
            errs.append("exploration %s: bad audience %r" % (full, x.get("audience")))
        if x.get("outcome") not in OUTCOMES:
            errs.append("exploration %s: outcome must be one of %s, not %r" % (full, ", ".join(OUTCOMES), x.get("outcome")))
        if not x.get("title"):
            errs.append("exploration %s: no title" % full)
        for f in ("started", "decided"):
            v = x.get(f)
            if v is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?)?", str(v)):
                errs.append("exploration %s: %s %r is not a date (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)" % (full, f, v))
        if not x.get("started"):
            errs.append("exploration %s: needs a started date" % full)
        if x.get("outcome") == "in-progress" and x.get("decided"):
            errs.append("exploration %s: in progress but has a decided date" % full)
        for c in x.get("commits") or []:
            if not re.fullmatch(r"(?:[a-z][a-z0-9-]*:)?[0-9a-f]{7,40}", str(c)):
                errs.append("exploration %s: commit %r is not a short sha (optionally repo:sha); quote it in graph.yml" % (full, c))
        p = page.get(full)
        if decs is not None:
            if not p:
                errs.append("graph.yml has exploration %s that is not in site/explorations.md" % full)
            elif p["outcome"] != x.get("outcome"):
                errs.append("%s: graph.yml says outcome %s, explorations.md says %s" % (full, x.get("outcome"), p["outcome"]))
    for full in page:
        if full not in expl:
            errs.append("site/explorations.md has %s but graph.yml has no node for it" % full)
    served = {l.get("from") for l in g.get("links") or [] if l.get("type") == "serves"}
    for w in wayids:
        if w not in served:
            errs.append("way %s: must serve a goal (add a serves link to it)" % w)
    qs, faqs = qa if qa is not None else load_qa()
    items = placement_graph(g, errs, qs)
    if placements is not None:
        placements.update(items)
    qids = {"qa/%s" % s for s in qs}
    for x in qids:
        if x in ids:
            errs.append("question %s clashes with another id" % x)
    ids |= tids | wids | pids | set(extra) | set(expl) | qids | set(gids) | set(wayids)
    allk = {}
    for x in projects:
        allk[x] = "project"
    for x, r in recs.items():
        allk[x] = r.get("kind")
    allk.update({x: "topic" for x in tids}); allk.update({x: "work" for x in wids}); allk.update({x: "proposal" for x in pids})
    allk.update({x: v[0] for x, v in extra.items()})
    allk.update({x: "exploration" for x in expl})
    allk.update({x: "goal" for x in gids}); allk.update({x: "way" for x in wayids})
    allk.update({x: "question" for x in qids})
    for full, x in expl.items():
        for t in x.get("tested") or []:
            if allk.get(t) not in TESTED_KINDS:
                errs.append("exploration %s: tested %r is not a record, project or proposal id" % (full, t))
        for t in x.get("led_to") or []:
            if allk.get(t) != "decision":
                errs.append("exploration %s: led_to %r is not a decision id" % (full, t))
    for k, (kind, x) in extra.items():
        for t in x.get("affects") or []:
            if allk.get(t) not in ("topic", "claim"):
                errs.append("%s: affects %r is not a topic or claim id" % (k, t))
        for f in ("supports", "contradicts"):
            for t in x.get(f) or []:
                if t not in ids:
                    errs.append("%s: %s %r is not a node id" % (k, f, t))
    for w in works.values():
        for c in w.get("cited_by") or []:
            if c not in set(projects) | pids | wids | set(extra):
                errs.append("work %s: cited_by %r is not a project, proposal, work, bug, claim or case study" % (w["key"], c))

    kind_of = {}
    for x in projects:
        kind_of[x] = "project"
    for x, r in recs.items():
        kind_of[x] = r.get("kind")
    for x in tids:
        kind_of[x] = "topic"
    for x in wids:
        kind_of[x] = "work"
    for x in pids:
        kind_of[x] = "proposal"
    kind_of.update(allk)
    audience_of = {x: r.get("audience") for x, r in recs.items()}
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
            ka, kb = kind_of.get(a), kind_of.get(b)
            if t == "part-of":
                if ka == "project":
                    parent = projects.get(a, {}).get("nested_in")
                    if parent != b:
                        errs.append("%s: part-of %s -> %s but %s does not declare nested_in: %s" % (kind, a, b, a, b))
                elif ka == "proposal":
                    errs.append("%s: write part-of for proposal %s as its part_of field" % (kind, a))
                elif not (ka == "idea" and str(b).startswith("infrastructure/")):     # an idea is part of an infrastructure (site/map/ideas.yml; tools/ideas.py)
                    errs.append("%s: part-of is only for projects and proposals, or from an idea to an infrastructure (%s)" % (kind, a))
            if t == "broader":
                errs.append("%s: write broader for %s as the topic's broader field" % (kind, a))
            if t == "about" and kb != "topic":
                errs.append("%s: about must point to a topic (%s -> %s)" % (kind, a, b))
            if t == "about" and ka == "topic":
                errs.append("%s: a topic is not about a topic; use broader (%s -> %s)" % (kind, a, b))
            if t == "cites" and (kb != "work" or ka not in ("project", "proposal", "work", "bug", "claim", "case-study")):
                errs.append("%s: cites goes from a project, proposal, work, bug, claim or case study to a work (%s -> %s)" % (kind, a, b))
            if t == "addresses" and (kb not in ("problem", "issue", "question", "idea", "bug") or ka in ("work", "claim")):
                errs.append("%s: addresses goes from a solution to a problem, question, idea or bug (%s -> %s)" % (kind, a, b))
            if t == "supports" and ka not in ("project", "claim"):
                errs.append("%s: supports runs between projects, or from a claim (%s -> %s)" % (kind, a, b))
            if t == "contradicts" and (ka != "claim" or kb not in ("claim", "idea", "bug", "topic")):
                errs.append("%s: contradicts goes from a claim to a claim, idea, bug or topic (%s -> %s)" % (kind, a, b))
            if t == "affects" and (ka != "bug" or kb not in ("topic", "claim")):
                errs.append("%s: affects goes from a bug to a topic or claim (%s -> %s)" % (kind, a, b))
            if t == "case-of" and (ka != "case-study" or kb != "topic"):
                errs.append("%s: case-of goes from a case study to a topic (%s -> %s)" % (kind, a, b))
            if t == "implements" and not ((audience_of.get(a) == "technical" or ka == "proposal")
                                          and kb in ("idea", "decision", "proposal")):
                errs.append("%s: implements goes from a technical record or a proposal to an idea, decision or proposal (%s -> %s)" % (kind, a, b))
            if t == "tested" and (ka != "exploration" or kb not in TESTED_KINDS):
                errs.append("%s: tested goes from an exploration to a record, project or proposal (%s -> %s)" % (kind, a, b))
            if t == "led-to" and not ((ka == "exploration" and kb == "decision") or (ka == "idea" and kb == "idea")):
                errs.append("%s: led-to goes from an exploration to a decision, or from an idea to a later idea (%s -> %s)" % (kind, a, b))
            if t == "serves" and not ((ka == "way" and kb == "goal") or (ka in ("project", "proposal", "exploration", "idea", "decision") and kb in ("way", "goal"))
                                      or (ka in ("idea", "decision", "feature") and str(b).startswith("principle/"))):
                errs.append("%s: serves goes from a way to a goal, from a project, proposal, exploration, idea or decision to a way or goal, or from a decision, idea or feature to a principle (%s -> %s)" % (kind, a, b))
            if t == "asks-about" and ka != "question":
                errs.append("%s: asks-about goes from a question (%s -> %s)" % (kind, a, b))
            if t == "duplicate-of" and (ka != "question" or kb != "question"):
                errs.append("%s: duplicate-of goes from a question to a question (%s -> %s)" % (kind, a, b))
            if t == "became" and (ka != "question" or kb not in ("question", "proposal", "project", "idea", "discussion")):
                errs.append("%s: became goes from a question to a question, proposal, project, idea or discussion (%s -> %s)" % (kind, a, b))
            if t == "discusses" and (ka != "discussion" or kb not in ("question", "problem", "idea", "bug", "claim", "proposal", "decision")):
                errs.append("%s: discusses goes from a discussion to a question, problem, idea, bug, claim, proposal or decision (%s -> %s)" % (kind, a, b))
            if kind == "project_links" and (a not in projects or b not in projects):
                errs.append("project_links: %s -> %s must join two projects" % (a, b))
    for p in projects.values():
        if p.get("nested_in") and p["nested_in"] not in projects:
            errs.append("project %s: nested_in %r is not a project" % (p["slug"], p["nested_in"]))
    errs += check_qa(qs, faqs, ids, kind_of)
    errs += check_timelines(g, works, topics, extra)
    return errs


# ---------------------------------------------------------------------------------------------- model
def qa_status(q):
    """Status of the answer shown for a question: the first answer, or None."""
    a = (q.get("answers") or [{}])[0]
    return a.get("status")


def build_model(g, qa=None):
    """Nodes and links of the current graph. Tolerant of old graph.yml versions (no topics, works or proposals).
    qa = (questions, faqs) from load_qa(); omitted for old versions of the graph (api versions)."""
    nodes = {}
    for p in g.get("projects") or []:
        nodes[p["slug"]] = {"id": p["slug"], "type": "project", "kind": "project", "scope": p["slug"], "audience": "general",
                            "status": p.get("status"), "title": p.get("title"), "repo": p.get("repo"), "goal": p.get("goal"),
                            "topics": p.get("topics") or [], "page": p.get("page")}
    for r in g.get("records") or []:
        full = "%s/%s" % (r["scope"], r["id"])
        anchor = ("" if r["scope"] == "osos" else r["scope"] + "-") + r["id"].lower()
        nodes[full] = {"id": full, "type": "record", "kind": r["kind"], "scope": r["scope"], "audience": r.get("audience", "general"),
                       "status": r.get("status"), "title": r.get("title"), "anchor": anchor}
    links = [dict(l) for l in (g.get("project_links") or []) + (g.get("links") or [])]
    for t in g.get("topics") or []:
        k = node_id("topic", t["id"])
        nodes[k] = {"id": k, "type": "topic", "kind": "topic", "scope": None, "audience": "general", "status": None,
                    "title": t["title"], "definition": t.get("definition"), "source_url": t.get("url"),
                    "broader": [node_id("topic", b) for b in t.get("broader") or []]}
        links += [{"from": k, "type": "broader", "to": node_id("topic", b)} for b in t.get("broader") or []]
    for w in g.get("works") or []:
        k = node_id("work", w["key"])
        nodes[k] = {"id": k, "type": "work", "kind": "work", "scope": None, "audience": "general", "status": None,
                    "title": w["title"], "key": w["key"], "authors": w.get("authors"), "year": w.get("year"),
                    "doi": w.get("doi"), "source_url": ("https://doi.org/" + w["doi"]) if w.get("doi") else w.get("url"),
                    "venue": w.get("venue")}
        links += [{"from": k, "type": "about", "to": node_id("topic", a)} for a in w.get("about") or []]
        links += [{"from": c, "type": "cites", "to": k} for c in w.get("cited_by") or []]
    props = {node_id("proposal", p["slug"]): p for p in g.get("proposals") or []}

    def root_project(pid, depth=0):
        parent = props[pid].get("part_of")
        if parent in props and depth < 20:
            return root_project(parent, depth + 1)
        return parent
    for k, p in props.items():
        nodes[k] = {"id": k, "type": "proposal", "kind": "proposal", "scope": root_project(k), "audience": "general",
                    "status": p.get("status"), "title": p["title"], "summary": p.get("summary"), "cost": p.get("cost"),
                    "page": p.get("page"), "part_of": p.get("part_of")}
        if p.get("part_of"):
            links.append({"from": k, "type": "part-of", "to": p["part_of"]})
        links += [{"from": k, "type": "addresses", "to": a} for a in p.get("addresses") or []]
        links += [{"from": k, "type": "about", "to": node_id("topic", a)} for a in p.get("about") or []]
    for sect, kind in (("goals", "goal"), ("ways", "way")):
        for x in g.get(sect) or []:
            k = node_id(kind, x["id"])
            nodes[k] = {"id": k, "type": kind, "kind": kind, "scope": None, "audience": "general",
                        "status": x.get("status") or "not-measured", "title": x["title"],
                        "summary": x.get("statement") or x.get("hypothesis"), "hypothesis": x.get("hypothesis"),
                        "measure": x["measure"], "note": x.get("note"), "label": x.get("label"), "evidence": x.get("evidence")}
    for sect, kind in (("bugs", "bug"), ("claims", "claim"), ("case_studies", "case-study")):
        for x in g.get(sect) or []:
            k = node_id(kind, x["id"])
            srcs = list(x.get("evidence") or []) + list(x.get("source") or []) + list(x.get("sources") or [])
            nodes[k] = {"id": k, "type": kind, "kind": kind, "scope": None, "audience": "general", "status": x.get("status"),
                        "title": x["title"], "summary": x.get("statement") or x.get("summary"), "note": x.get("note"),
                        "source_url": x.get("source_url"), "sources": [node_id("work", w) for w in srcs],
                        "level": x.get("level") or DEFAULT_LEVEL[kind]}
            links += [{"from": k, "type": "cites", "to": node_id("work", w)} for w in srcs]
            links += [{"from": k, "type": "affects", "to": t} for t in x.get("affects") or []]
            links += [{"from": k, "type": "supports", "to": t} for t in x.get("supports") or []]
            links += [{"from": k, "type": "contradicts", "to": t} for t in x.get("contradicts") or []]
            links += [{"from": k, "type": "case-of", "to": node_id("topic", t)} for t in x.get("case_of") or []]
    for x in g.get("explorations") or []:
        k = "%s/%s" % (x["scope"], x["id"])
        nodes[k] = {"id": k, "type": "exploration", "kind": "exploration", "scope": x["scope"],
                    "audience": x.get("audience", "general"), "status": x.get("outcome"), "outcome": x.get("outcome"),
                    "title": x.get("title"), "started": x.get("started"), "decided": x.get("decided"),
                    "commits": list(x.get("commits") or []),
                    "anchor": ("" if x["scope"] == "osos" else x["scope"] + "-") + x["id"].lower(),
                    "level": x.get("level") or DEFAULT_LEVEL["exploration"]}
        links += [{"from": k, "type": "tested", "to": t} for t in x.get("tested") or []]
        links += [{"from": k, "type": "led-to", "to": t} for t in x.get("led_to") or []]
    for slug, q in (qa[0] if qa else {}).items():
        k = "qa/%s" % slug
        a = (q.get("answers") or [{}])[0]
        nodes[k] = {"id": k, "type": "question", "kind": "question", "scope": "qa", "audience": q.get("audience", "general"),
                    "status": q.get("status"), "title": q.get("title"), "summary": (a.get("short") or "").strip(),
                    "qa_slug": slug, "qa_type": q.get("type"), "answer_status": a.get("status"),
                    "reviewed": a.get("status") in ("checked", "accepted")}
        links += [{"from": k, "type": "asks-about", "to": t} for t in q.get("asks_about") or []]
        if q.get("duplicate_of"):
            links.append({"from": k, "type": "duplicate-of", "to": q["duplicate_of"]})
        if q.get("became"):
            links.append({"from": k, "type": "became", "to": q["became"]})
    tl = {node_id("topic", t["id"]): t.get("level") for t in g.get("topics") or []}
    for k, n in nodes.items():
        if "level" not in n:
            if n["type"] == "topic":
                n["level"] = tl.get(k) or 2
            elif n["type"] == "record":
                n["level"] = 4 if n["audience"] == "technical" else 3
            else:
                n["level"] = DEFAULT_LEVEL.get(n["kind"], 3)
    for n in nodes.values():
        n["url"] = node_url(n)
    return nodes, links


def node_url(n):
    if n["type"] == "question":
        return "/en/questions/%s/" % n["qa_slug"]
    if n["type"] == "record":
        return "/en/records/%s/" % n["id"]          # one page per record (docs/UX.md M2); /en/decisions/ is the index
    if n["type"] == "exploration":
        return "/en/explorations/#" + n["anchor"]
    if n["type"] == "topic":
        return "/explore/#/map?focus=" + n["id"]
    if n["type"] == "work":
        return n.get("source_url") or "/explore/#/map?focus=" + n["id"]
    if n["type"] in ("goal", "way"):
        return "/en/goal/"
    if n["type"] in ("bug", "claim", "case-study"):
        return "/explore/#/map?focus=" + n["id"]
    page = n.get("page")
    return "/en/%s/" % os.path.basename(page)[:-3] if page else "/en/projects/"


def abs_url(u):
    return u if re.match(r"^https?://", u or "") else SITE_URL + (u or "")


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
    # "general" views show what is visible by default: general and feature records (technical ones are hidden)
    general = [k for k, n in nodes.items() if n["type"] == "record" and n["audience"] != "technical" and n["kind"] != "issue"]
    out = []

    def pick(focus, context_ok):
        focus = sorted(focus, key=lambda k: (-deg[k], k))
        ctx = sorted({o for f in focus for o in adj[f] if o not in focus and context_ok(o)}, key=lambda k: (-deg[k], k))
        total = len(focus) + len(ctx)
        chosen = (focus + ctx)[:CAP]
        return chosen, total

    def ok_general(k):
        n = nodes[k]
        return n["type"] in ("project", "proposal") or (n["type"] == "record" and n["audience"] != "technical" and n["kind"] != "issue")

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
        focus = [k for k, n in nodes.items() if n["type"] == "record" and n["scope"] == slug and n["kind"] != "issue" and
                 (slug == "osos" or n["audience"] == "general")]
        ctx_ok = (lambda k: nodes[k]["type"] in ("project", "proposal", "record")) if slug == "osos" else ok_general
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
    # the knowledge graph: topics (broad ones first), proposals, works
    tps = sorted((k for k, n in nodes.items() if n["type"] == "topic"), key=lambda k: (len(nodes[k]["broader"]), -deg[k], k))
    out.append(dict(key="topics", title="Topics", page="idea-map", chosen=tps[:CAP], total=len(tps),
                    what="disciplines and concepts, broad ones first, joined by broader links"))
    prs = [k for k, n in nodes.items() if n["type"] == "proposal"]
    ch, tot = pick(prs, lambda k: nodes[k]["type"] != "work" and nodes[k].get("audience") != "technical")
    out.append(dict(key="proposals", title="Proposals", page="idea-map", chosen=ch, total=tot,
                    what="proposals with what they address, what they are part of and their topics"))
    wks = [k for k, n in nodes.items() if n["type"] == "work"]
    ch, tot = pick(wks, lambda k: nodes[k]["type"] in ("project", "proposal"))
    out.append(dict(key="works", title="Works (citation tree)", page="idea-map", chosen=ch, total=tot,
                    what="cited papers and books with the projects that cite them"))
    return out


# ---------------------------------------------------------------------------------------------- page
PROMPT = "provenance/prompts/32-w6-idea-map-and-project-graph.md"   # the prompt that made this page; the footer links it
assert os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), PROMPT)), "idea-map prompt file missing: " + PROMPT
FOOT = ("\n<!-- provenance-footer -->\n---\n\n*Made with AI (model claude-sonnet-5-5), coordinated by claude-opus-5-5, from [prompt 32](/" + PROMPT + ") · "
        "not yet reviewed by a person · [history](https://ososcience.duckdns.org/git/osos/osos/commits/branch/main/site/%s.md) · "
        "[AI provenance](provenance.md)*\n")
EXPLORE = "https://ososcience.duckdns.org/explore/"


def md_target(n):
    if n["type"] == "question":
        return SITE_URL + n["url"]
    if n["type"] == "record":
        return "decisions.md#" + n["anchor"]
    if n["type"] == "exploration":
        return "explorations.md#" + n["anchor"]
    if n["type"] in ("topic", "bug", "claim", "case-study"):
        return EXPLORE + "#/map?focus=" + n["id"]
    if n["type"] == "work":
        return n.get("source_url") or EXPLORE + "#/map?focus=" + n["id"]
    return n["page"] if n.get("page") else "projects.md"


def md_link(n, label=None):
    return "[%s](%s)" % (label or (n["id"].split("/")[1] if n["type"] in ("record", "exploration") else n["title"]), md_target(n))


def relations(nodes, links, k):
    out = []
    for l in links:
        if l["from"] == k:
            out.append((OUTWORD[l["type"]], l["to"]))
        elif l["to"] == k:
            out.append((INVERSE[l["type"]], l["from"]))
    return out


def page_md(nodes, links):
    keep = [k for k, n in nodes.items() if n["audience"] != "technical" and n["kind"] != "issue"]
    o = ["---\ntitle: \"Idea map\"\noptions:\n  provenance:\n    made_by: \"AI: claude-sonnet-5-5, coordinated by claude-opus-5-5\"\n"
         "    prompt: " + PROMPT + "\n    human_reviewed: false\n---\n\n# Idea map\n\n",
         f"**The idea map is interactive now. [Open it in {brand.EN} Explorer](%s#/map): drag, zoom, search, and click any question, problem, idea, decision, proposal, project, topic or cited work.**\n\n" % EXPLORE,
         "This page is the plain list of the same items and links. It works without scripts. The static pictures were retired because they were only a screenshot ([osos/P-007](decisions.md#p-007), [osos/D-023](decisions.md#d-023)).\n\n",
         "Anyone can [sign up](/account/signup/) for free with a pen name and no email. The author still [records new ideas with credit](decisions.md#q-013).\n\n",
         "## The items as text\n\n"]
    o.append("Technical records (how the platform is built) are left out of this list; they are on [Ideas & decisions](decisions.md#project-osos-engineering).\n\n")
    for kind in ("project", "proposal", "bug", "claim", "case-study", "question", "problem", "idea", "decision", "exploration",
                 "topic", "work"):
        group = sorted(k for k in keep if nodes[k]["kind"] == kind)
        if not group:
            continue
        o.append("### %s\n\n" % ("Projects" if kind == "project" else KIND_PLURAL[kind]))
        if kind == "topic":
            o.append("Disciplines and concepts. Each line gives a plain definition and, where there is one, a source.\n\n")
            for k in group:
                n = nodes[k]
                br = ", ".join(md_link(nodes[b]) for b in n["broader"])
                o.append("- **%s**: %s%s%s\n" % (n["title"], n["definition"],
                                                 (" Part of: " + br + ".") if br else "",
                                                 (" [Source](%s)." % n["source_url"]) if n.get("source_url") else ""))
            o.append("\n"); continue
        if kind in ("bug", "claim", "case-study"):
            o.append({"bug": "Flaws found in a theory, argument, claim or institution, like a bug in software.\n\n",
                      "claim": "Single statements, each with its source.\n\n",
                      "case-study": "Concrete cases that show a topic in practice.\n\n"}[kind])
            for k in group:
                n = nodes[k]
                rels = "; ".join("%s %s" % (w, md_link(nodes[x])) for w, x in relations(nodes, links, k) if x in keep)
                src = (" Source: [%s](%s)." % (n["source_url"], n["source_url"])) if n.get("source_url") else ""
                o.append("- **%s**: %s%s%s%s\n" % (n["title"], n["summary"], (" " + n["note"]) if n.get("note") else "", src,
                                                   (" Links: " + rels + ".") if rels else ""))
            o.append("\n"); continue
        if kind == "work":
            o.append("Papers and books cited by the projects (the citation tree).\n\n")
            for k in sorted(group, key=lambda k: (nodes[k]["year"] or 0, k)):
                n = nodes[k]
                by = ", ".join(md_link(nodes[l["from"]]) for l in links if l["to"] == k and l["type"] == "cites")
                ab = ", ".join(md_link(nodes[l["to"]]) for l in links if l["from"] == k and l["type"] == "about")
                o.append("- %s (%s). [%s](%s). About: %s. Cited by: %s.\n" % (n["authors"], n["year"], n["title"], n["source_url"], ab, by or "none yet"))
            o.append("\n"); continue
        for k in group:
            n = nodes[k]
            rels = "; ".join("%s %s" % (w, md_link(nodes[x])) for w, x in relations(nodes, links, k)
                             if x in keep and w not in ("cites", "cited by"))   # the Works list carries the citations
            extra = ""
            if n["type"] == "project":
                extra = " Repository: %s." % ("`%s`" % n["repo"] if n.get("repo") else "repository not created yet")
            if n["type"] == "proposal":
                extra = " Cost: %s." % n.get("cost")
            if n["type"] == "exploration":
                extra = " Outcome: %s." % n["outcome"]
            o.append("- %s %s (%s).%s%s\n" % (md_link(n), n["title"] if n["type"] in ("record", "exploration") else "",
                                              n["status"] if n["type"] != "exploration" else "exploration", extra,
                                              (" Links: " + rels + ".") if rels else " No links yet."))
        o.append("\n")
    o.append(f"Next: open [{brand.EN} Explorer](%s#/map), or read the full entries on [Ideas & decisions](decisions.md).\n" % EXPLORE)
    o.append(FOOT % "idea-map")
    return "".join(o).replace("(  (", "(").replace("  (", " (")


# ---------------------------------------------------------------------------------------------- main
def main():
    g = load_graph()
    decs = load_decisions()
    qa = load_qa()
    placements = {}
    errs = check(g, decs, qa, placements=placements)
    if errs:
        print("idea_map check: %d error(s)" % len(errs), file=sys.stderr)
        for e in errs:
            print("  - " + e, file=sys.stderr)
        sys.exit(1)
    if "--unplaced" in sys.argv:
        print(json.dumps(unplaced(placements), ensure_ascii=False, indent=2))
        return
    if "--check" in sys.argv:
        nodes, links = build_model(g, qa)
        kinds, types = {}, {}
        for n in nodes.values():
            kinds[n["kind"]] = kinds.get(n["kind"], 0) + 1
        for l in links:
            types[l["type"]] = types.get(l["type"], 0) + 1
        print("idea_map check: OK (%d nodes, %d links)" % (len(nodes), len(links)))
        print("  items without a place: %d (use --unplaced for details)" % len(unplaced(placements)))
        print("  nodes by kind: " + ", ".join("%s %d" % (k, kinds.get(k, 0)) for k in NODE_KINDS))
        print("  links by type: " + ", ".join("%s %d" % (t, types.get(t, 0)) for t in LINK_TYPES))
        about_from = {l["from"] for l in links if l["type"] == "about"}
        rk = ("question", "problem", "issue", "idea", "decision", "exploration")
        loose = [k for k, n in nodes.items() if n["kind"] in rk and k not in about_from]
        print("  records without a topic: %d of %d (docs/PLAN-2026-12-11-CHIP-IN.md item 1)%s" % (len(loose), sum(1 for n in nodes.values() if n["kind"] in rk), ": " + ", ".join(loose[:8]) if loose else ""))
        print("  questions: %d, FAQ files: %d (%d entries)" % (len(qa[0]), len(qa[1]), sum(len(f.get("entries") or []) for f in qa[1].values())))
        return
    nodes, links = build_model(g, qa)
    attach_placements(nodes, placements)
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
                  "link_types": list(LINK_TYPES), "node_kinds": list(NODE_KINDS), "audiences": list(AUDIENCES),
                  "nodes": [dict(n, url=abs_url(n["url"])) for n in nodes.values()],
                  "links": links,
                  "views": [{"key": v["key"], "title": v["title"], "page": EXPLORE + "#/map", "svg": EXPLORE + "#/map",
                             "nodes": v["chosen"], "total": v["total"]} for v in vs]}
    json.dump(graph_json, open(os.path.join(OUT, "graph.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("idea-map.md and graph.json written: %d nodes, %d links" % (len(nodes), len(links)))


if __name__ == "__main__":
    main()
