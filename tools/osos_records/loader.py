"""Read today's data files into records of schema/record.schema.json. AI draft, not reviewed by a person.

Nothing is written; no file is changed. Every record keeps (file, line) of where it came from, so a disagreement can name them.
A record here is a dict shaped like the schema; the links of a record are kept in Store.links and joined at validation time.
Where a file does not say something the schema asks for (date, lang, provenance, title), the field is left out, never invented.
"""
try:
    import brand, credit_labels
except ImportError:
    from tools import brand, credit_labels
import datetime, functools, glob, os, re

import yaml

from . import yamlines
from .yamlines import LDict, line_of

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KINDS_LETTER = {"Q": "question", "P": "problem", "I": "idea", "D": "decision"}
HISTORY_STATUS = ("retired", "superseded")           # tools/idea_map.py

@functools.lru_cache(maxsize=1)
def heading_status_map():
    """decisions.md heading text -> graph.yml word: pairs schema/rules.yml declares as the same state (the heading is finer wording)"""
    try:
        with open(os.path.join(ROOT, "schema", "rules.yml"), encoding="utf-8") as f:
            return {str(k).lower(): str(v).lower() for k, v in (yaml.safe_load(f).get("heading_status_map") or {}).items()}
    except OSError:
        return {}


# the `kind` word of a decisions.md record, when graph.yml says issue for a P- record, is still problem there


class Disagreement:
    __slots__ = ("type", "sub", "file", "line", "id", "msg")

    def __init__(self, type_, file, line, id_, msg, sub=""):
        self.type, self.sub, self.file, self.line, self.id, self.msg = type_, sub, file, line, id_, msg

    def __repr__(self):
        return "%s %s:%s %s %s" % (self.type, self.file, self.line, self.id, self.msg)


class Store:
    def __init__(self):
        self.records = {}      # id -> record (schema shape, no `links`)
        self.where = {}        # id -> (file, line)
        self.links = []        # dicts: from, type, to, by, note, file, line, origin
        self.problems = []     # Disagreement found while reading (two files that disagree, duplicate ids)
        self.raw = {}          # id -> the source row, for the field rules
        self.projects = {}     # slug -> row of graph.yml
        self.lists = {}        # named lists the rules need: leads, bank, areas, ...

    def problem(self, type_, file, line, id_, msg, sub=""):
        self.problems.append(Disagreement(type_, file, line, id_, msg, sub))

    def record_links(self, rid):
        return [{k: l[k] for k in ("type", "to", "by", "note") if l.get(k)} for l in self.links if l["from"] == rid]


def jsonable(x):
    if isinstance(x, (datetime.date, datetime.datetime)):
        return x.isoformat()
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    return x


def lst(x):
    return x if isinstance(x, list) else ([] if x is None else [x])


def iso(x):
    return x.isoformat() if isinstance(x, (datetime.date, datetime.datetime)) else (str(x) if x is not None else None)


def provenance_of(made_by):
    """{"by": "ai", "model": ...} from a field such as "AI: claude-fable-5-2"; None when the file says nothing"""
    if not made_by:
        return None
    s = str(made_by)
    if s.strip().lower().startswith("ai"):
        m = re.search(r"\b(?:claude-[\w.-]+|gpt-[\w.-]+|codex)\b", s)
        p = {"by": "ai"}
        if m:
            p["model"] = m.group(0)
        return p
    return {"by": "person"}


def problem_fields(row):
    return {k: row[k] for k in ("level", "parent", "related", "project", "blocks", "serves", "aliases") if k in row}


class Loader:
    def __init__(self, root=ROOT, overlay=None):
        self.root = root
        self.overlay = overlay or {}      # rel path -> absolute path of a replacement file (the record core checks an edit before it writes it)
        self.s = Store()

    # ------------------------------------------------------------------ helpers
    def path(self, rel):
        return self.overlay.get(rel) or os.path.join(self.root, rel)

    def yml(self, rel):
        p = self.path(rel)
        if not os.path.exists(p):
            return None
        return yamlines.load_file(p)

    def add(self, rid, kind, row, file, title=None, status=None, extra=None, text=None, date=None, prov=None, **top):
        s = self.s
        line = line_of(row)
        if rid in s.records:
            s.problem("duplicate-id", file, line, rid, "id %s is already used (%s:%s)" % (rid, *s.where[rid]))
            return None
        rec = {"id": rid, "kind": kind, "scope": rid.split("/")[0]}
        if title is not None:
            rec["title"] = str(title).strip()
        if status is not None:
            rec["status"] = str(status)
        if date:
            rec["date"] = iso(date)
        if text:
            rec["text"] = text
        if prov:
            rec["provenance"] = prov
        for k, v in top.items():
            if v is not None:
                rec[k] = v
        # A problem can start with open questions and an explicitly empty evidence list.
        ex = {k: jsonable(v) for k, v in (extra or {}).items()
              if v not in (None, [], {}) or (k == "facts" and v == [])}
        if ex:
            rec["extra"] = ex
        # Resolve display copy while retaining source rows and line numbers for edits.
        rec = brand.expand(rec)
        s.records[rid] = rec
        s.where[rid] = (file, line)
        s.raw[rid] = row
        return rec

    def link(self, frm, type_, to, file, line, origin, by=None, note=None):
        self.s.links.append({"from": frm, "type": type_, "to": to, "by": by, "note": note, "file": file, "line": line, "origin": origin})

    def nid(self, ref):
        """a node reference as the old files write it -> a record id (a project slug becomes project/<slug>)"""
        ref = str(ref)
        return "project/" + ref if ref in self.s.projects else ref

    # ------------------------------------------------------------------ site/decisions.md and site/explorations.md
    def read_decisions(self):
        f = "site/decisions.md"
        out, scope, cur, cur_id, hist_on, tech = {}, None, None, None, False, False
        text = open(self.path(f), encoding="utf-8").read()
        lines = text.splitlines()
        for n, line in enumerate(lines, 1):
            if line.startswith("## "):
                h = line[3:].strip()
                m = re.match(r"([a-z][a-z0-9-]*):", h)
                scope = m.group(1) if m else ("osos" if h.startswith("OSOS") else scope)
                tech = "engineering" in h.lower()
                cur, hist_on = None, False
                continue
            m = re.match(r"### ([QPID])-(\d+) · [^·]*· (.*?)\s*(?:\((\d{4}-\d{2}-\d{2})[^)]*\))?\s*$", line)
            if m:
                rid = "%s/%s-%s" % (scope, m.group(1), m.group(2))
                st = m.group(3).strip()
                cur = out[rid] = {"kind": KINDS_LETTER[m.group(1)], "scope": scope, "line": n, "status_text": st, "head_date": m.group(4),
                                  "title": None, "body": [], "history": [], "audience": "technical" if tech else "general"}
                cur_id, hist_on = rid, False
                continue
            if cur is None:
                continue
            if cur["title"] is None and line.startswith("**") and line.rstrip().endswith("**"):
                cur["title"] = line.strip().strip("*").strip()
            m = re.match(r"^`([a-z][a-z0-9-]*/[QPID]-\d+)` · audience: (\w+)", line)
            if m and m.group(1) == cur_id:
                cur["audience"] = m.group(2)
            if line.startswith("- **Status history:**"):
                hist_on = True
                continue
            if hist_on:
                d = re.match(r"\s{2,}- (\d{4}-\d{2}-\d{2})(T[\d:]+)?\s+(.*)", line)
                if d:
                    cur["history"].append({"on": d.group(1) + (d.group(2) or ""), "event": d.group(3).strip()})
                    continue
                if not line.startswith("  "):
                    hist_on = False
            cur["body"].append(line)
        return out

    def read_explorations(self):
        f = self.path("site/explorations.md")
        out = {}
        if not os.path.exists(f):
            return out
        cur = None
        for n, line in enumerate(open(f, encoding="utf-8").read().splitlines(), 1):
            m = re.match(r"^### (E-\d+) · (.+?)\s*$", line)
            if m:
                cur = {"short": m.group(1), "title": m.group(2), "line": n}
                continue
            m = re.match(r"^`([a-z][a-z0-9-]*)/(E-\d+)` · outcome: \*\*([a-z-]+)\*\*", line)
            if m and cur and m.group(2) == cur["short"]:
                out["%s/%s" % (m.group(1), m.group(2))] = {"title": cur["title"], "outcome": m.group(3), "line": cur["line"]}
                cur = None
        return out

    # ------------------------------------------------------------------ main
    def load(self):
        s = self.s
        g = self.yml("site/map/graph.yml") or {}
        gf = "site/map/graph.yml"
        s.projects = {p["slug"]: p for p in g.get("projects") or []}
        pv = (self.yml("site/map/projects-view.yml") or {}).get("projects") or {}
        repos = self.yml("projects/repos.yml") or {}
        s.lists["repos"] = set(repos)
        s.lists["project_groups"] = [(gr, "site/map/projects-view.yml") for gr in (self.yml("site/map/projects-view.yml") or {}).get("groups") or []]
        for p in g.get("projects") or []:
            v = pv.get(p["slug"]) or {}
            ex = {k: p.get(k) for k in ("goal", "repo", "page")}
            ex["nested_in"] = self.nid(p["nested_in"]) if p.get("nested_in") else None
            ex["topics"] = ["topic/%s" % x for x in lst(p.get("topics"))]
            ex.update({"family": v.get("family"), "lead": v.get("lead") or None, "repo_paths": (repos.get(p["slug"]) or {}).get("paths"),
                       "fork_of": (repos.get(p["slug"]) or {}).get("fork_of"), "blind": p.get("blind")})
            self.add("project/" + p["slug"], "project", p, gf, title=p.get("title"), status=p.get("status"), extra=ex)
        self.load_records(g)
        self.load_graph_nodes(g)
        self.load_graph_links(g)
        self.load_ideas_yml()
        self.load_tables()
        self.load_research()
        self.load_qa()
        self.load_problem_pages()
        self.load_deliverables_videos()
        self.load_discussions()
        self.load_principles()
        return s

    # ---- records: graph.yml + decisions.md + ideas.yml
    def load_records(self, g):
        s, gf, df = self.s, "site/map/graph.yml", "site/decisions.md"
        decs = self.read_decisions()
        s.lists["decisions"] = decs
        for r in g.get("records") or []:
            full = "%s/%s" % (r.get("scope"), r.get("id"))
            d = decs.get(full)
            ex = problem_fields(r) if r.get("kind") == "problem" else {}
            top = {}
            if d:
                text = "\n".join(d["body"]).strip()
                top["text"] = text or None
                top["history"] = d["history"] or None
                first = d["history"][0]["on"][:10] if d["history"] else None
                top["date"] = first
                word = d["status_text"].split(" ")[0].lower().rstrip(";,.")
                if d["status_text"].lower() != str(r.get("status")).lower():
                    note = d["status_text"] if word == str(r.get("status")).lower() else None
                    if d["status_text"].lower() in heading_status_map() and heading_status_map()[d["status_text"].lower()] == str(r.get("status")).lower():
                        top["status_note"] = d["status_text"]       # the same state in finer words (rules.yml heading_status_map)
                    elif word != str(r.get("status")).lower():
                        s.problem("status-differs", df, d["line"], full, "graph.yml says status %r, the heading in decisions.md says %r"
                                  % (r.get("status"), d["status_text"]))
                    else:
                        top["status_note"] = d["status_text"][len(word):].strip(" ;,") or None
                if (r.get("kind") != d["kind"] and not (r.get("kind") == "issue" and d["kind"] == "problem")) or r.get("audience") != d["audience"]:
                    s.problem("kind-audience-differs", df, d["line"], full, "graph.yml says %s/%s, decisions.md says %s/%s" % (r.get("kind"), r.get("audience"), d["kind"], d["audience"]))
                if d["title"] and d["title"] != r.get("title"):
                    s.problem("title-differs", df, d["line"], full, "graph.yml title %r, decisions.md title %r" % (r.get("title"), d["title"]))
            rec = self.add(full, r.get("kind"), r, gf, title=r.get("title"), status=r.get("status"), extra=ex,
                           text=top.pop("text", None), date=top.pop("date", None), **{k: v for k, v in top.items()})
            if rec is not None and r.get("audience"):
                rec["audience"] = r["audience"]
        for full, d in decs.items():
            if full in s.records:
                continue
            word = d["status_text"].split(" ")[0].lower().rstrip(";,.")
            if not word.startswith(HISTORY_STATUS):
                s.problem("missing-in-graph", df, d["line"], full, "decisions.md has %s (status %r) but graph.yml has no node for it" % (full, d["status_text"]))
            rec = self.add(full, d["kind"], LDict(), df, title=d["title"], status=word if d["status_text"] else None,
                           text="\n".join(d["body"]).strip() or None, history=d["history"] or None,
                           date=d["history"][0]["on"][:10] if d["history"] else None)
            if rec is not None:
                s.where[full] = (df, d["line"])
                if d["audience"]:
                    rec["audience"] = d["audience"]
        for full in list(s.records):
            r = s.records[full]
            if r["kind"] in ("question", "problem", "issue", "idea", "decision") and full not in decs and r["scope"] != "qa":
                f, l = s.where[full]
                s.problem("missing-in-decisions", f, l, full, "graph.yml has record %s that is not in decisions.md" % full)
        # explorations
        pages = self.read_explorations()
        for x in g.get("explorations") or []:
            full = "%s/%s" % (x.get("scope"), x.get("id"))
            p = pages.get(full)
            ex = {k: x.get(k) for k in ("started", "decided", "commits", "level")}
            rec = self.add(full, "exploration", x, gf, title=x.get("title"), status=x.get("outcome"), extra=ex, date=iso(x.get("started"))[:10] if x.get("started") else None)
            if rec is not None and x.get("audience"):
                rec["audience"] = x["audience"]
            if not p:
                s.problem("missing-in-page", gf, line_of(x), full, "graph.yml has exploration %s that is not in site/explorations.md" % full)
            else:
                if p["outcome"] != x.get("outcome"):
                    s.problem("status-differs", "site/explorations.md", p["line"], full, "graph.yml outcome %r, explorations.md %r" % (x.get("outcome"), p["outcome"]))
                if p["title"] != x.get("title"):
                    s.problem("title-differs", "site/explorations.md", p["line"], full, "graph.yml title %r, explorations.md title %r" % (x.get("title"), p["title"]))
            for t in lst(x.get("tested")):
                self.link(full, "tested", self.nid(t), gf, line_of(x), "graph.yml explorations.tested")
            for t in lst(x.get("led_to")):
                self.link(full, "led-to", self.nid(t), gf, line_of(x), "graph.yml explorations.led_to")
        for full, p in pages.items():
            if full not in s.records:
                s.problem("missing-in-graph", "site/explorations.md", p["line"], full, "explorations.md has %s but graph.yml has no node for it" % full)

    # ---- topics, works, proposals, goals, ways, bugs, claims, case studies
    def load_graph_nodes(self, g):
        gf = "site/map/graph.yml"
        for t in g.get("topics") or []:
            self.add("topic/%s" % t["id"], "topic", t, gf, title=t.get("title"),
                     extra={"definition": t.get("definition"), "level": t.get("level"), "url": t.get("url"), "page": t.get("page"), "wikipedia": t.get("wikipedia")})
            for b in lst(t.get("broader")):
                self.link("topic/%s" % t["id"], "broader", "topic/%s" % b, gf, line_of(t), "graph.yml topics.broader")
            if len(lst(t.get("broader"))) > 0:
                self.s.records["topic/%s" % t["id"]].setdefault("extra", {})["broader"] = ["topic/%s" % b for b in lst(t.get("broader"))]
        for w in g.get("works") or []:
            rid = "work/%s" % str(w["key"]).lower()
            self.add(rid, "work", w, gf, title=w.get("title"),
                     extra={"key": w.get("key"), "authors": w.get("authors"), "year": w.get("year"), "doi": w.get("doi"), "url": w.get("url"), "venue": w.get("venue")})
            for a in lst(w.get("about")):
                self.link(rid, "about", "topic/%s" % a, gf, line_of(w), "graph.yml works.about")
            for c in lst(w.get("cited_by")):
                self.link(self.nid(c), "cites", rid, gf, line_of(w), "graph.yml works.cited_by")
        for p in g.get("proposals") or []:
            rid = "proposal/%s" % p["slug"]
            self.add(rid, "proposal", p, gf, title=p.get("title"), status=p.get("status"),
                     extra={"summary": p.get("summary"), "cost": p.get("cost"), "page": p.get("page"), "repo": p.get("repo"), "part_of": self.nid(p["part_of"]) if p.get("part_of") else None})
            if p.get("part_of"):
                self.link(rid, "part-of", self.nid(p["part_of"]), gf, line_of(p), "graph.yml proposals.part_of")
            for a in lst(p.get("addresses")):
                self.link(rid, "addresses", self.nid(a), gf, line_of(p), "graph.yml proposals.addresses")
            for a in lst(p.get("about")):
                self.link(rid, "about", "topic/%s" % a, gf, line_of(p), "graph.yml proposals.about")
        for sect, kind in (("goals", "goal"), ("ways", "way")):
            for x in g.get(sect) or []:
                rid = "%s/%s" % (kind, x["id"])
                self.add(rid, kind, x, gf, title=x.get("title"), status=x.get("status") if kind == "way" else None, date=x.get("at"),
                         prov=provenance_of(x.get("made_by")),
                         extra={"statement": x.get("statement"), "hypothesis": x.get("hypothesis"), "measure": x.get("measure"), "note": x.get("note"),
                                "label": x.get("label"), "evidence": x.get("evidence"), "human_reviewed": x.get("human_reviewed")})
        for sect, kind, prefix in (("bugs", "bug", "bug"), ("claims", "claim", "claim"), ("case_studies", "case-study", "case")):
            for x in g.get(sect) or []:
                rid = "%s/%s" % (prefix, x["id"])
                self.add(rid, kind, x, gf, title=x.get("title"), status=x.get("status"),
                         extra={"statement": x.get("statement"), "summary": x.get("summary"), "note": x.get("note"), "source_url": x.get("source_url"),
                                "level": x.get("level"), "evidence": x.get("evidence"), "source": x.get("source"), "sources": x.get("sources"),
                                "affects": ["%s" % a for a in lst(x.get("affects"))], "case_of": ["topic/%s" % c for c in lst(x.get("case_of"))]})
                for f in ("evidence", "source", "sources"):
                    for w in lst(x.get(f)):
                        self.link(rid, "cites", "work/%s" % str(w).lower(), gf, line_of(x), "graph.yml %s.%s" % (sect, f))
                for t in lst(x.get("affects")):
                    self.link(rid, "affects", self.nid(t), gf, line_of(x), "graph.yml %s.affects" % sect)
                for f, ty in (("supports", "supports"), ("contradicts", "contradicts")):
                    for t in lst(x.get(f)):
                        self.link(rid, ty, self.nid(t), gf, line_of(x), "graph.yml %s.%s" % (sect, f))
                for t in lst(x.get("case_of")):
                    self.link(rid, "case-of", "topic/%s" % t, gf, line_of(x), "graph.yml %s.case_of" % sect)

    def load_graph_links(self, g):
        gf = "site/map/graph.yml"
        for sect in ("project_links", "links"):
            for l in g.get(sect) or []:
                self.link(self.nid(l.get("from")), l.get("type"), self.nid(l.get("to")), gf, line_of(l), "graph.yml " + sect, by=l.get("by"))

    # ---- ideas.yml, areas.yml
    def load_ideas_yml(self):
        s, f = self.s, "site/map/ideas.yml"
        y = self.yml(f) or {}
        over = y.get("ideas") or {}
        hidden = set(y.get("hidden") or [])
        s.lists["idea_states"] = y.get("states") or {}
        s.lists["ideas_yml"] = over
        s.lists["ideas_yml_file"] = f
        for k, o in over.items():
            full = "osos/" + k
            if full not in s.records:
                s.problem("unknown-record", f, line_of(o), full, "ideas.yml has %s, which is not a record" % full)
                continue
            rec = s.records[full]
            if o.get("sentence"):
                rec["sentence"] = o["sentence"]
            if o.get("area"):
                rec["area"] = o["area"]
            ex = rec.setdefault("extra", {})
            if o.get("title"):
                ex["plain_title"] = o["title"]
            if o.get("outside_platform"):
                ex["outside_platform"] = True
            for i in lst(o.get("infrastructures")):
                self.link(full, "part-of", "infrastructure/" + str(i), f, line_of(o), "ideas.yml infrastructures")
            for c in lst(o.get("came_from")):
                self.link("osos/" + str(c), "led-to", full, f, line_of(o), "ideas.yml came_from")
            if not ex:
                rec.pop("extra")
        for h in hidden:
            if "osos/" + h in s.records:
                s.records["osos/" + h]["visibility"] = "unlisted"
        a = self.yml("site/map/areas.yml") or {}
        for x in a.get("areas") or []:
            self.add("area/" + x["id"], "area", x, "site/map/areas.yml", title=x.get("title"), sentence=x.get("sentence"),
                     extra={"topics": ["topic/%s" % t for t in lst(x.get("topics"))]})

    # ---- the tables: features, stories, flows, infrastructures, roles, personas, people, places, requirements
    def load_tables(self):
        s = self.s
        F, ff = self.yml("site/map/features.yml") or {}, "site/map/features.yml"
        S, sf = self.yml("site/map/stories.yml") or {}, "site/map/stories.yml"
        I, inf = self.yml("site/map/infrastructures.yml") or {}, "site/map/infrastructures.yml"
        s.lists["status_values_features"] = F.get("status_values") or []
        s.lists["status_values_stories"] = S.get("status_values") or []
        s.lists["works_values"] = S.get("works_values") or []
        s.lists["groups"] = {x["id"] for x in F.get("groups") or []}
        for x in I.get("infrastructures") or []:
            self.add("infrastructure/" + x["id"], "infrastructure", x, inf, title=x.get("title"), status=x.get("status"), status_note=x.get("status_note"),
                     extra={"purpose": x.get("purpose"), "schools": ["topic/%s" % t for t in lst(x.get("schools"))], "schools_note": x.get("schools_note"),
                            "built_from": x.get("built_from"), "research": [self.research_ref(r) for r in lst(x.get("research"))]},
                     )
            if "built_from" not in x:
                s.problem("rule:infrastructure-built-from", inf, line_of(x), "infrastructure/" + x["id"], "missing built_from (an empty list means none yet)")
        for x in F.get("roles") or []:
            self.add("role/" + x["id"], "role", x, ff, title=x.get("title"), extra={"who": x.get("who"), "needs": x.get("needs"), "exists": x.get("exists"),
                                                                                  "personas": ["persona/%s" % p for p in lst(x.get("personas"))]})
        for x in F.get("features") or []:
            self.add("feature/" + str(x["id"]), "feature", x, ff, title=x.get("title"), status=x.get("status"),
                     extra={"group": x.get("group"), "note": x.get("note"), "frozen": x.get("frozen"), "was": x.get("was"), "source": x.get("source"),
                            "where": x.get("where"), "infrastructures": ["infrastructure/%s" % i for i in lst(x.get("infrastructures"))],
                            "roles": ["role/%s" % i for i in lst(x.get("roles"))], "personas": ["persona/%s" % i for i in lst(x.get("personas"))],
                            "motivated_by": lst(x.get("motivated_by")), "deliverables": [self.deliv_ref(d) for d in lst(x.get("deliverables"))],
                            "research": [self.research_ref(r) for r in lst(x.get("research"))]})
            for k in ("where", "infrastructures", "roles", "personas", "motivated_by", "deliverables"):
                if k not in x:
                    s.problem("rule:feature-field-missing", ff, line_of(x), "feature/" + str(x["id"]), "missing %s (use [] for none)" % k)
        for x in S.get("stories") or []:
            self.add("story/" + str(x["id"]), "story", x, sf, title=x.get("title"), status=x.get("status"),
                     extra={"as": "role/%s" % x["as"] if x.get("as") else None, "persona": "persona/%s" % x["persona"] if x.get("persona") else None,
                            "want": x.get("want"), "so_that": x.get("so_that"), "acceptance": x.get("acceptance"), "source": x.get("source"), "note": x.get("note"),
                            "was": x.get("was"), "features": ["feature/%s" % i for i in lst(x.get("features"))],
                            "research": [self.research_ref(r) for r in lst(x.get("research"))]})
            if "persona" not in x:
                s.problem("rule:story-persona-missing", sf, line_of(x), "story/" + str(x["id"]), "missing persona (null for none)")
        for x in S.get("flows") or []:
            steps = x.get("steps") or []
            self.add("flow/" + str(x["id"]), "flow", x, sf, title=x.get("title"),
                     extra={"persona": "persona/%s" % x["persona"] if x.get("persona") else None, "was": x.get("was"), "note": x.get("note"),
                            "infrastructures": ["infrastructure/%s" % i for i in lst(x.get("infrastructures"))], "steps": steps,
                            "step_features": sorted({"feature/%s" % f for st in steps if isinstance(st, dict) for f in lst(st.get("features"))})})
        pf = "site/personas.yml"
        for x in (self.yml(pf) or {}).get("personas") or []:
            self.add("persona/" + x["id"], "persona", x, pf, title=x.get("label"),
                     extra={k: x.get(k) for k in ("level", "language", "landing", "surfaces", "may", "needs", "success")})
        for path in sorted(glob.glob(self.path("site/people/*.yml"))):
            rel = os.path.relpath(path, self.root)
            x = yamlines.load_file(path) or {}
            if credit_labels.is_test(x):
                continue
            lead = [l for l in lst(x.get("lead"))]
            self.add("person/" + str(x.get("id")), "person", x, rel, title=credit_labels.byline(x),
                     extra={"role": x.get("role"), "about": x.get("about"), "pseudonym": x.get("pseudonym"), "projects": ["project/%s" % p for p in lst(x.get("projects"))],
                            "lead": lead, "vision": "goal/%s" % x["vision"] if x.get("vision") else None})
        pl = "site/map/places.yml"
        for x in (self.yml(pl) or {}).get("places") or []:
            d = x.get("decides") or {}
            self.add("place/" + x["id"], "place", x, pl, title=x.get("title"),
                     extra={"decides": d, "before": x.get("before"), "record_refs": [r for r in (d.get("rule"), d.get("change")) if r],
                            "person_refs": ["person/%s" % p for p in lst(d.get("by"))]})
        rf = "site/map/requirements-author.yml"
        R = self.yml(rf) or {}
        for x in R.get("author_requirements") or []:
            self.add("request/" + x["id"], "request", x, rf, title=x.get("requirement"), status=x.get("status"), date=x.get("last"),
                     extra={"theme": x.get("theme"), "said": x.get("said"), "evidence": x.get("evidence"), "note": x.get("note"),
                            "features": ["feature/%s" % i for i in lst(x.get("features"))], "records": ["osos/%s" % i for i in lst(x.get("records"))]})

    def research_ref(self, v):
        topic, _, claim = str(v).partition("#")
        return "claim/%s.%s" % (topic, claim) if claim else "research/%s" % topic

    def deliv_ref(self, v):
        proj, _, i = str(v).partition("/")
        return "deliverable/%s.%s" % (proj, i)

    def load_research(self):
        s = self.s
        for path in sorted(glob.glob(self.path("site/projects/osos/research/*.yml"))):
            rel = os.path.relpath(path, self.root)
            d = yamlines.load_file(path) or {}
            name = os.path.basename(path)[:-4]
            rid = "research/" + name
            self.add(rid, "topic", d, rel, title=d.get("title"), subject=d.get("subject"),
                     extra={"topic": d.get("topic"), "used_in_design": d.get("used_in_design"), "from_project": d.get("from_project"), "layman": d.get("layman"), "expert": d.get("expert"), "topic_field_is_file_name": d.get("topic") == name,
                            "broader": ["topic/%s" % b for b in lst(d.get("broader"))], "claim_count": len(d.get("claims") or [])})
            for c in d.get("claims") or []:
                self.add("claim/%s.%s" % (name, c.get("id")), "claim", c, rel, title=c.get("title") or c.get("statement"), extra={"sources": c.get("sources")})

    def load_qa(self):
        s = self.s
        for path in sorted(glob.glob(self.path("site/qa/qa/*.yml"))):
            rel = os.path.relpath(path, self.root)
            q = yamlines.load_file(path) or {}
            slug = os.path.basename(path)[:-4]
            rid = "qa/" + slug
            self.add(rid, "question", q, rel, title=q.get("title"), status=q.get("status"), date=q.get("asked"),
                     extra={"qtype": q.get("type"), "asked_by": q.get("asked_by"), "answers": q.get("answers"), "faq": q.get("fa") and True},
                     audience=q.get("audience"), lang="en")
            if q.get("id") != slug:
                s.problem("rule:qa-id-equals-file-name", rel, line_of(q), rid, "id %r must equal the file name" % q.get("id"))
            for t in lst(q.get("asks_about")):
                self.link(rid, "asks-about", self.nid(t), rel, line_of(q), "qa asks_about")
            if q.get("duplicate_of"):
                self.link(rid, "duplicate-of", self.nid(q["duplicate_of"]), rel, line_of(q), "qa duplicate_of")
            if q.get("became"):
                self.link(rid, "became", self.nid(q["became"]), rel, line_of(q), "qa became")

    def load_problem_pages(self):
        s = self.s
        for path in sorted(glob.glob(self.path("site/problems/*.yml"))):
            rel = os.path.relpath(path, self.root)
            d = yamlines.load_file(path) or {}
            pid = d.get("id")
            rid = "problems/%s" % pid
            self.add(rid, "problem", d, rel, title=d.get("title"), area=d.get("area"), prov=provenance_of(d.get("made_by")),
                     extra={**problem_fields(d), "plain": d.get("plain"), "stage": d.get("stage"), "owner": d.get("owner"), "answer_by": d.get("answer_by"),
                            "outcomes": d.get("outcomes"), "facts": d.get("facts"), "human_reviewed": d.get("human_reviewed"),
                            "case": "project/%s" % d["case"] if d.get("case") else None, "bug": "bug/%s" % d["bug"] if d.get("bug") else None,
                            "raised_by": d.get("raised_by")})
            for target in lst(d.get("related")):
                self.link(rid, "relates-to", str(target).replace("problem/", "problems/", 1),
                          rel, line_of(d), "problems related")
            for p in lst(d.get("proposals")):
                if isinstance(p, dict) and p.get("slug"):
                    self.link("proposal/%s" % p["slug"], "addresses", rid, rel, line_of(p, line_of(d)), "problems proposals")
        # In the canonical store problem page ids have the plural scope.
        f = "site/map/idea-problem-links.yml"
        for row in (self.yml(f) or {}).get("links") or []:
            if row.get("state") in ("proposed", "accepted"):
                self.link("osos/%s" % row.get("idea"), "addresses", "problems/%s" % row.get("problem"),
                          f, line_of(row), "idea-problem-links.yml",
                          by="person" if row.get("made_by") == "person" else "ai",
                          note=row["state"].capitalize() + ". " + str(row.get("why", "")))

    def load_deliverables_videos(self):
        s = self.s
        for path in sorted(glob.glob(self.path("site/projects/*/deliverables.yml"))):
            rel = os.path.relpath(path, self.root)
            proj = os.path.basename(os.path.dirname(path))
            y = yamlines.load_file(path) or []
            rows = y if isinstance(y, list) else y.get("deliverables") or []
            for x in rows:
                if isinstance(x, dict):
                    self.add("deliverable/%s.%s" % (proj, x.get("id")), "deliverable", x, rel, title=x.get("title"), status=x.get("status"),
                             extra={"project": "project/" + proj, "criterion": x.get("criterion"), "due": x.get("due"), "status_note": x.get("status_note")})
        for path in sorted(glob.glob(self.path("site/projects/*/videos.yml"))):
            rel = os.path.relpath(path, self.root)
            y = yamlines.load_file(path) or {}
            for x in y.get("videos") or []:
                self.add("video/%s" % x.get("id"), "video", x, rel, title=x.get("title"), extra={"project": "project/" + str(y.get("project")), "topic": x.get("topic"), "level": x.get("level"),
                                                                       "pipeline": x.get("pipeline"), "records": lst(x.get("records"))})

    def load_discussions(self):
        s, f = self.s, "site/map/discussions.yml"
        y = self.yml(f) or {}
        for x in y.get("discussions") or []:
            rid = "discussion/" + str(x["id"]).replace("/", ".")
            self.add(rid, "discussion", x, f, title=x.get("title"), extra={"state": x.get("state"), "about_kind": x.get("kind")})
            self.link(rid, "discusses", str(x["id"]), f, line_of(x), "discussions.yml")

    def load_principles(self):
        s, f = self.s, "site/map/principles.yml"
        y = self.yml(f) or {}
        for x in y.get("principles") or []:
            rid = "principle/" + x["id"]
            self.add(rid, "principle", x, f, title=x.get("title"), sentence=x.get("sentence"),
                     extra={"ring": x.get("ring"), "school": x.get("school"), "assumption": x.get("assumption"), "was": x.get("was")})
            for d in lst(x.get("decisions")):
                self.link("osos/" + str(d), "serves", rid, f, line_of(x), "principles.yml decisions", note=None)
                s.lists.setdefault("principle_decisions", []).append((str(d), x["id"], f, line_of(x)))
            for i in lst(x.get("implementations")):
                if isinstance(i, dict) and i.get("ref"):
                    ref = str(i["ref"])
                    full = ("feature/" + ref) if ref.startswith("F-") else ("osos/" + ref)
                    self.link(full, "serves", rid, f, line_of(i, line_of(x)), "principles.yml implementations", note=(i.get("why") or None))
                    if not str(i.get("why") or "").strip():
                        s.problem("rule:principle-implementation-why", f, line_of(i, line_of(x)), rid, "implementation %s has no `why`" % ref)


def load_all(root=ROOT, overlay=None):
    return Loader(root, overlay).load()
