#!/usr/bin/env python3
"""One graph of typed records for the Explorer's views: DIST/api/graph-views.json (docs/PLAN-2026-12-11-PROFILES-IDEAS.md section 8). AI draft.

  ideas.py [DIST] [--live]   write DIST/api/graph-views.json (default DIST: site/_build/staging/html). --live takes the live switches of
                             site/chipin.yml (open writing) instead of the preview ones. Stops with exit 1 on an idea of the bank without area
                             or sentence, a sentence over 140 characters, a lead id that is not a record, or a persona with an unknown level.
  ideas.py --check           the same checks, no file
  ideas.py --unplaced        JSON report of items with no place, no file

Everything is read from files; no record, kind, view or person is named here:
  site/map/views.yml          kinds, link words, stages, views, filters
  site/map/graph.yml          records, links, projects, proposals, goals, ways, topics, explorations, bugs, case studies
  site/map/*.yml (others)     any further file of lists (features, stories, flows, infrastructures ...): each list item becomes a record of the
                              kind that lists the list's name in views.yml; any field whose value names another record becomes a link
  site/decisions.md, site/explorations.md   sentences, reasons, the honest state in each heading, the dated status history
  site/map/ideas.yml, areas.yml             plain wording, hidden records, areas
  site/people/*.yml, data/profile.yml       people (public name only), site/personas.yml
  site/projects/*/deliverables.yml, site/projects/*/research/*.yml   deliverables, research topics of the knowledge tree
  site/map/contributions.yml  approved comments and ideas from readers (tools/open_queue.py)
The file holds no e-mail, time of day or real name.
"""
try:
    import brand, credit_labels
except ImportError:
    from tools import brand, credit_labels
import datetime, glob, json, os, re, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, ROOT)
import field  # noqa: E402  (its record reader and plain-sentence helpers)
import idea_links  # noqa: E402
import idea_map  # noqa: E402
import life_strip  # noqa: E402
IDEA_LINKS = idea_links.by_idea()

MAX_SENTENCE = 140
BANK_AUDIENCE = ("general", "feature")
TITLE_KEYS = ("title", "name", "label")
TEXT_KEYS = ("sentence", "summary", "statement", "purpose", "goal", "definition", "description", "hypothesis", "text", "criterion", "note")
SKIP_FILES = ("graph.yml", "ideas.yml", "areas.yml", "views.yml", "contributions.yml")
CODE = re.compile(r"\b[A-Z]{1,2}-?\d{1,4}\b:?\s*")


def load(p):
    try:
        with open(os.path.join(ROOT, p), encoding="utf-8") as f:
            return brand.expand(yaml.safe_load(f)) or {}
    except OSError:
        return {}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def plain_title(t):
    """a title without its code prefix ("Name P1: how ...") and with a capital letter"""
    t = re.sub(r"^\S+ [A-Z]\d+: ", "", str(t))
    t = re.sub(r"^[A-Z]{1,2}-?\d{1,4}[:.]?\s+", "", t)
    return t[:1].upper() + t[1:]


def status_history():
    """{record id: [(date, text)]} from the "Status history" bullets, and {record id: state word} from the headings of site/decisions.md"""
    hist, state = {}, {}
    try:
        txt = open(os.path.join(ROOT, "site/decisions.md"), encoding="utf-8").read()
    except OSError:
        return hist, state
    for sec in re.split(r"\n(?=#{3} [A-Z]-\d+)", txt)[1:]:
        m = re.match(r"### ([A-Z]-\d+) · [^·\n]+ · ([a-z-]+)", sec)
        if not m:
            continue
        state[m.group(1)] = m.group(2)
        on = False
        for l in sec.split("\n"):
            if l.startswith("- **Status history:**"):
                on = True
            elif on and re.match(r"\s{2,}- ", l):
                d = re.match(r"\s+- (\d{4}-\d{2}-\d{2})(?:T[\d:]+)?\s+(.*)", l)
                if d:
                    hist.setdefault(m.group(1), []).append((d.group(1), d.group(2)))
            elif on:
                on = False
    return hist, state


class Graph:
    def __init__(self, errors, live=False, dist=None):
        self.errors, self.live = errors, live
        # record-page addresses are checked against THIS output folder (after promote removed pages the switches keep off), never against staging
        self.dist = dist or os.path.join(ROOT, "site", "_build", "staging", "html")
        self.cfg = load("site/map/views.yml")
        self.kinds = self.cfg.get("kinds") or []
        self.kind_of_word = {w: k["id"] for k in self.kinds for w in [k["id"]] + (k.get("from") or [])}
        self.rels = self.cfg.get("relations") or []
        self.rel_of_word, self.rel_reversed = {}, set()
        for r in self.rels:
            for w in [r["type"]] + (r.get("same") or []):
                self.rel_of_word.setdefault(w, r["type"])
            for w in r.get("reversed") or []:
                self.rel_of_word.setdefault(w, r["type"]); self.rel_reversed.add(w)
        self.stage_of_status = {}
        for s in self.cfg.get("stages") or []:
            for w in s.get("statuses") or []:
                self.stage_of_status.setdefault(w, s["id"])
        self.extra_stages = {}
        self.nodes, self.edges, self.alias, self._later, self.waits = {}, [], {}, [], {}

    # -- building blocks
    def clean(self, s, n=2, limit=320):
        s = re.sub(r"\s*\([^()]*\bdocs/[^()]*\)", "", str(s or ""))
        s = re.sub(r"\s*\((?:[^()]|\([^()]*\))*\binstructions\b(?:[^()]|\([^()]*\))*\)", "", s)
        s = field.sentence_clean(s, self.m.title_of)
        s = re.sub(r"\s*\((?:see |in )?[\w/.-]+\.(?:yml|py|md|json|sh)\)", "", s)             # a file name in brackets is for makers
        s = re.sub(r"\b[\w/-]+\.(?:yml|py|md|json|sh)\b", "a data file", s)
        s = re.sub(r"\s*\(?\b[A-Z]{2}-\d{2,4}\b\)?", "", s)
        return field.shorten(re.sub(r"\s+([,.;])", r"\1", s), n, limit)

    def stage_label(self, stage_id):
        for s_ in self.cfg.get("stages") or []:
            if s_["id"] == stage_id:
                return s_["label"]
        return self.extra_stages.get(stage_id, "")

    def stage(self, status):
        w = str(status or "").strip().lower().split(" ")[0]
        if not w:
            return None
        if w not in self.stage_of_status:
            self.stage_of_status[w] = w
            self.extra_stages[w] = w.replace("-", " ").replace("_", " ").capitalize()
        return self.stage_of_status[w]

    def git(self, g):
        """where the public Git record is: the base from the build script (one place), the repository of the project most records belong to"""
        base = os.environ.get("FORGE_BASE")
        if not base:
            try:
                mm = re.search(r'FORGE_BASE="\$\{FORGE_BASE:-([^}"]+)\}"', open(os.path.join(ROOT, "build-sites.sh"), encoding="utf-8").read())
                base = mm.group(1) if mm else ""
            except OSError:
                base = ""
        scopes = {}
        for r in g.get("records") or []:
            scopes[r["scope"]] = scopes.get(r["scope"], 0) + 1
        main = max(scopes, key=scopes.get) if scopes else None
        repo = next((p.get("repo") for p in g.get("projects") or [] if p["slug"] == main), None)
        return {"base": base.rstrip("/"), "repo": repo} if base and repo else None

    def add(self, nid, kind, title, sentence="", **more):
        n = {"id": nid, "kind": kind, "title": plain_title(title), "sentence": sentence or ""}
        n.update({k: v for k, v in more.items() if v not in (None, "", [], {})})
        self.nodes[nid] = n
        return n

    def link(self, a, t, b):
        a, b = self.alias.get(a, a), self.alias.get(b, b)
        if a != b and (a, t, b) not in self._seen:
            self._seen.add((a, t, b)); self.edges.append((a, t, b))

    def resolve(self, v, kinds_hint=()):
        """the node a written reference means, or None"""
        if not isinstance(v, str):
            return None
        v = v.split("#")[0]
        for c in [v] + ["%s/%s" % (k, v) for k in kinds_hint] + ["osos/" + v, "topic/" + v, "proposal/" + v, "goal/" + v, "persona/" + v, "person/" + v, "area/" + v]:
            c = self.alias.get(c, c)
            if c in self.nodes:
                return c
        return None

    def own_path(self, page):
        """the path of a page of this site: `page:` may be written as a full address on our own host (views.yml own_host), then it is the path; any other address is not a page of ours"""
        page, host = str(page or ""), (self.cfg.get("own_host") or "").rstrip("/")
        if host and page.startswith(host + "/"):
            page = page[len(host):]
        return page if page.startswith("/") else None

    def set_subjects(self):
        """KI1: `subject` (world | platform) on every node it applies to. Order: the record's own, the kind's (views.yml kinds), and for
        `by-scope` platform when the record's project (the id before the slash) is `platform_project` or part of it, else world."""
        errors = self.errors
        top = self.cfg.get("platform_project")
        rules = load("schema/rules.yml").get("subject") or {}
        values = rules.get("values") or ["world", "platform"]
        mine = {k["id"]: k.get("subject") for k in self.kinds}
        for kid, v in (rules.get("kind_defaults") or {}).items():       # the two tables must agree on every kind they both name
            if kid in mine and mine[kid] is not None and mine[kid] != v:
                errors.append("subject of kind %s: views.yml says %s, schema/rules.yml says %s" % (kid, mine[kid], v))
        parts = {top} if top else set()
        grew = True
        while grew:                                      # projects that are part of the platform project (links part-of, transitively)
            grew = False
            for a, t, b in self.edges:
                if t == "part-of" and b in parts and a not in parts:
                    parts.add(a); grew = True
        for n in self.nodes.values():
            own, kd = n.get("subject"), mine.get(n["kind"])
            if own is not None and own not in values:
                errors.append("%s: subject %r is not one of %s" % (n["id"], own, ", ".join(values)))
                continue
            if own is None:
                if kd == "by-scope":
                    scope = n["id"].split("/")[0]
                    own = "platform" if scope in parts or any(a == n["id"] and t == "part-of" and b in parts for a, t, b in self.edges) else "world"
                elif kd in values:
                    own = kd
            if own:
                n["subject"] = own
            else:
                n.pop("subject", None)
            if n["kind"] in ("research", "question", "problem", "topic") and not n.get("subject"):
                errors.append("%s (%s) has no subject: a research file says it (subject: world or platform)" % (n["id"], n["kind"]))
            if n["kind"] == "research" and n.get("subject") == "world" and n.get("used_in_design"):
                errors.append("%s: used_in_design is set, so its subject cannot be world" % n["id"])
            if n["kind"] in ("topic", "case") and n.get("subject") == "platform":
                errors.append("%s: a %s with subject platform cannot be in the Knowledge lens" % (n["id"], n["kind"]))
        for n in self.nodes.values():
            n.pop("used_in_design", None)

    # -- sources
    def build(self):
        errors = self.errors
        self._seen = set()
        g = load("site/map/graph.yml")
        self.m = m = field.Model()
        wording = load("site/map/ideas.yml")
        self.placements = idea_map.placement_graph(g, errors, wording=wording)
        over, hide = wording.get("ideas") or {}, set(wording.get("hidden") or [])
        areas = load("site/map/areas.yml").get("areas") or []
        hist, head_state = status_history()
        K = self.kind_of_word

        # areas, most specific first: a topic belongs to the area whose topic family is the smallest that holds it
        fam = {a["id"]: set().union(*[m.narrower(t) for t in a["topics"] if t in m.topics]) for a in areas}
        for a in areas:
            for t in a["topics"]:
                if t not in m.topics:
                    errors.append("area %s: topic %s is not in the graph" % (a["id"], t))
            self.add("area/" + a["id"], "area", a["title"], a["sentence"], title_fa=a.get("title_fa"), sentence_fa=a.get("sentence_fa"))
        area_of_topic = {}
        for t in m.topics:
            own = [a["id"] for a in areas if t in a["topics"]]
            inn = sorted((len(fam[a["id"]]), i, a["id"]) for i, a in enumerate(areas) if t in fam[a["id"]])
            if own or inn:
                area_of_topic[t] = own[0] if own else inn[0][2]

        def area_for(topics, given=None):
            if given:
                if "area/" + given not in self.nodes:
                    errors.append("area %s is not in site/map/areas.yml" % given)
                return given
            n = {}
            for t in topics:
                a = area_of_topic.get(t)
                if a:
                    n[a] = n.get(a, 0) + 1
            order = [a["id"] for a in areas]
            return sorted(n, key=lambda a: (-n[a], order.index(a)))[0] if n else None

        # goals, ways, topics, personas
        for x in g.get("goals") or []:
            self.add("goal/" + x["id"], K.get("goals", "goal"), x["title"], x.get("statement", ""), file="site/map/graph.yml")
        for x in g.get("ways") or []:
            self.add("way/" + x["id"], K.get("ways", "way"), x["title"], self.clean(x.get("hypothesis"), 1), stage=self.stage(x.get("status")), file="site/map/graph.yml")
        for p in load("site/personas.yml").get("personas") or []:
            self.add("persona/" + p["id"], "persona", p["label"], p.get("success", ""), file="site/personas.yml")
        levels = {l["id"] for l in load("site/levels.yml").get("levels") or []}
        personas = load("site/personas.yml").get("personas") or []
        for p in personas:
            if p.get("level") not in levels:
                errors.append("persona %s: level %r is not in site/levels.yml" % (p["id"], p.get("level")))
            if not os.path.isdir(os.path.join(ROOT, "locales", p["language"])) and p["language"] != "en":
                errors.append("persona %s: language %r has no folder in locales/" % (p["id"], p["language"]))

        # people (public names only)
        people_src = []
        for f in sorted(glob.glob(os.path.join(ROOT, "site", "people", "*.yml"))):
            y = load(os.path.relpath(f, ROOT)); y.setdefault("id", os.path.basename(f)[:-4])
            if not credit_labels.is_test(y):
                people_src.append(y)
        author_name, author_id = field.profile_name(), None
        leads = [k for y in people_src for k in (y.get("lead") or [])]
        for k in leads:
            if k not in m.recs:
                errors.append("lead %s is not a record in the graph" % k)
        for y in people_src:
            sh = y.get("show") or {}
            name = y.get("display_name")
            if y.get("author"):
                if not author_name:
                    errors.append("%s is the author but data/profile.yml has no pseudonym (tools/chipin.py profile-init)" % y["id"])
                name = author_name or name
            if not name:
                continue
            # Platform handles are stable, even for homonyms and non-Latin pen names.
            pid = "person/" + (y["id"] if y.get("platform_account") else slug(name))
            self.alias["person/" + y["id"]] = pid
            if y.get("author"):
                author_id = pid
            self.add(pid, "person", credit_labels.byline(y, name), (y.get("about") or "") if sh.get("about", True) else "", author=bool(y.get("author")), vision=y.get("vision"), role=y.get("role"), about_fa=(y.get("about_fa") or "") if sh.get("about", True) else "", file="site/people/%s.yml" % y["id"],
                     lead=[k for k in (y.get("lead") or []) if k in m.recs][:8], _projects=(y.get("projects") or []) if sh.get("projects", True) else [])

        # topics
        for t, v in m.topics.items():
            self.add("topic/" + t, "topic", v["title"], self.clean(v.get("definition"), 1), area=area_of_topic.get(t), url=self.own_path(v.get("page")), file="site/map/graph.yml")
        for t, v in m.topics.items():
            for b in v.get("broader") or []:
                if b in m.topics:
                    self.link("topic/" + t, "branch", "topic/" + b)

        # projects and proposals
        for p in g.get("projects") or []:
            self.add(p["slug"], K.get("projects", "project"), p["title"], self.clean(p.get("goal"), 1), stage=self.stage(p.get("status")), status=p.get("status"),
                     area=area_for(p.get("topics") or []), url="/en/projects/%s/" % p["slug"], repo=p.get("repo"), file="site/projects/%s" % p["slug"])
            for t in p.get("topics") or []:
                self.link(p["slug"], "about", "topic/" + t)
        for l in g.get("project_links") or []:
            self.link(l["from"], self.rel_of_word.get(l["type"], l["type"]), l["to"])
        for p in g.get("proposals") or []:
            pid = "proposal/" + p["slug"]
            self.add(pid, K.get("proposals", "proposal"), p["title"], self.clean(p.get("summary"), 1), stage=self.stage(p.get("status")), status=p.get("status"),
                     area=area_for(p.get("about") or []), url="/en/projects/%s/" % p["slug"] if p["slug"] in self.nodes else None, repo=p.get("repo"), file=("site/" + p["page"]) if p.get("page") else None)
        # a proposal written as a record (site/proposals/<slug>.yml, tools/proposals.py): its fields go into the node; the one-line cost in graph.yml must be the one the record gives
        import proposals as prop_tool
        prec = prop_tool.load_all()
        for slug_, y in prec.items():
            errors.extend(prop_tool.check(slug_, y))
            node = self.nodes.get("proposal/" + slug_)
            if not node and y.get("drafted_by") and (y.get("answers") or {}).get("idea"):
                # drafted by a reader through the door: the record is the only source; the pen name becomes a guest person
                pid_ = "person/" + slug(y["drafted_by"])
                if pid_ not in self.nodes:
                    self.add(pid_, "person", y["drafted_by"], "", guest=True)
                node = self.add("proposal/" + slug_, K.get("proposals", "proposal"), y["title"], field.shorten((y.get("goal") or {}).get("plain", ""), 1, 300), stage=self.stage("proposed"), status="draft",
                                by=pid_, made_by=y.get("made_by"), file="site/proposals/%s.yml" % slug_, history=[{"date": str(y.get("date", ""))[:10], "text": "Sent by a reader and approved"}] if y.get("date") else None)
                self.link(node["id"], "by", pid_)
                self._later.append((node["id"], "answers", y["answers"]["idea"]))
                node["drafted_by"] = pid_
            if not node:
                errors.append("proposal %s has a record but is not in site/map/graph.yml" % slug_); continue
            gp = next((q for q in g.get("proposals") or [] if q["slug"] == slug_), {})
            if gp.get("cost") and gp["cost"] != prop_tool.cost_string(y):
                errors.append("proposal %s: cost in site/map/graph.yml differs from the record: %r" % (slug_, prop_tool.cost_string(y)))
            node["proposal"] = prop_tool.for_explorer(y)
            if y.get("made_by"):
                node["made_by"] = y["made_by"]
            node["cost"] = prop_tool.cost_string(y)
        for p in g.get("proposals") or []:
            pid = "proposal/" + p["slug"]
            for a in p.get("addresses") or []:
                self._later = getattr(self, "_later", []) + [(pid, "answers", a)]
            if p.get("part_of"):
                self._later = getattr(self, "_later", []) + [(pid, "part-of", p["part_of"])]
            for t in p.get("about") or []:
                self.link(pid, "about", "topic/" + t)

        # records and explorations
        default_by = set(self.cfg.get("default_by_author") or [])
        kept_kinds = set((self.cfg.get("person_line") or {}).get("kept_kinds") or [])
        for k, r in m.recs.items():
            if r["scope"] == "osos" and r["id"] in hide:
                continue
            osos = r["scope"] == "osos"
            o = (over.get(r["id"]) if osos else None) or {}
            sec = (m.sections.get(r["id"]) if osos else None) or {"sentence": "", "fields": {}}
            kind = K.get(r["kind"], r["kind"])
            status = (head_state.get(r["id"]) if osos and r["kind"] != "exploration" else None) or r.get("status") or r.get("outcome")
            why = []
            for lab in ("Why it matters", "Context", "Problem addressed", "Reason", "Result"):
                if sec["fields"].get(lab):
                    t = self.clean(sec["fields"][lab], 2, 300)
                    if t:
                        why.append(t); break
            raised = " ".join(sec["fields"].get(x, "") for x in ("Raised by", "Idea", "Problem addressed", "Decided by")) + " ".join(t for _, t in hist.get(r["id"], []) if osos)
            said = bool(r.get("raised_by")) or bool(re.search(r"\bthe author\b", raised, re.I))
            ai_raised = any(re.search(r"raised by AI", t or "") for _, t in hist.get(r["id"], []) if osos)   # explicit origin wins over the default author (BUGHUNT-01 item 12)
            by = self.alias.get("person/" + str(r.get("raised_by")), None) if r.get("raised_by") else (author_id if (r["kind"] in default_by or kind in default_by or said) and not ai_raised else None)
            kept = bool(by) and not said and kind in kept_kinds      # the record does not say who raised it: the person keeps it, and the page says "kept by"
            hs = [{"date": d, "text": self.clean(t, 1, 160)} for d, t in (hist.get(r["id"], []) if osos else [])]
            if r["kind"] == "exploration" and r.get("started"):
                hs = [{"date": str(r["started"])[:10], "text": "Started"}] + ([{"date": str(r["decided"])[:10], "text": str(r.get("outcome", "")).capitalize()}] if r.get("decided") else [])
            n = self.add(k, kind, o.get("title") or r["title"], o.get("sentence") or self.clean(sec["sentence"], 1, 400), stage=self.stage(status),
                         title_fa=o.get("title_fa"), area=area_for(m.about.get(k, []), o.get("area")), by=by, by_how="kept" if kept else None, why=why, tags=[str(t).strip().lstrip("#") for t in (o.get("tags") or []) if str(t).strip()], body=o.get("body"), history=[h for h in hs if h["text"]][:8],
                         file=("site/explorations.md" if r["kind"] == "exploration" else "site/decisions.md") if osos else None, audience=r.get("audience"), replies=len(field.replies_for(field.slug_of(r["scope"], r["id"]))) or None,
                         url="/en/record/%s/" % field.slug_of(r["scope"], r["id"]) if os.path.isdir(os.path.join(self.dist, "en", "record", field.slug_of(r["scope"], r["id"]))) else None)
            if r["kind"] == "idea":
                mine_ = [{"problem": l["problem"], "why": l["why"], "state": l["state"]} for l in IDEA_LINKS.get(r["id"], [])]
                if mine_:
                    n["answers_proposed"] = mine_   # site/map/idea-problem-links.yml; a state `proposed` is an AI guess, not shown as fact
            if by:
                self.link(k, "by", by)
            for x_ in o.get("infrastructures") or []:
                self._later.append((k, "part-of", "infrastructure/" + x_))
            for x_ in o.get("came_from") or []:
                self._later.append(("osos/" + str(x_), "led-to", k))
            for t in m.about.get(k, []):
                self.link(k, "about", "topic/" + t)
            if r["kind"] == "exploration":
                for t in r.get("tested") or []:
                    self._later.append((k, "tested", t))
                for t in r.get("led_to") or []:
                    self._later.append((k, "led-to", t))
        for x in g.get("bugs") or []:
            bid = "bug/" + x["id"]
            bk = K.get("bugs", "problem")
            self.add(bid, bk, x["title"], self.clean(x.get("statement"), 1), stage=self.stage("open"),
                     by=author_id if bk in default_by and author_id else None, by_how="kept" if bk in kept_kinds and bk in default_by and author_id else None)
            if bk in default_by and author_id:
                self.link(bid, "by", author_id)
            for t in x.get("affects") or []:
                self._later.append(("bug/" + x["id"], "about", t))
        for x in g.get("case_studies") or []:
            self.add("case/" + x["id"], K.get("case_studies", "case"), x["title"], self.clean(x.get("summary"), 1))
            for t in x.get("case_of") or []:
                self.link("case/" + x["id"], "about", "topic/" + t)

        # Only released project files. Revocable paper decisions stay out of the graph.
        from urllib.parse import urlencode
        from tools import board_sync, dead_ends
        from say import record_structure
        moved = record_structure.redirects("project")
        for proj in board_sync.public_projects():
            if proj not in self.nodes or f"/en/projects/{proj}/" in moved:
                continue
            for i, row in enumerate(dead_ends.load(proj), 1):
                key = f"{proj}/dead-end/{i}"
                query = urlencode(dict(project=proj, q=row["tried"]))
                self.add(key, K["dead-ends"], row["tried"], row["happened"], date=row["date"],
                         ai_draft=row["ai_draft"], url="/en/dead-ends/?" + query,
                         file=f"site/projects/{proj}/dead-ends.yml")
                self.link(key, "part-of", proj)

        # deliverables of every project
        for f in sorted(glob.glob(os.path.join(ROOT, "site", "projects", "*", "deliverables.yml"))):
            proj = os.path.basename(os.path.dirname(f))
            rows = load(os.path.relpath(f, ROOT))
            for d in rows if isinstance(rows, list) else []:
                did = "%s/deliverable/%s" % (proj, d["id"])
                self.add(did, K.get("deliverables", "deliverable"), d.get("title", ""), self.clean("Done when: " + str(d.get("criterion") or ""), 1, 300) if d.get("criterion") else "",
                         stage=self.stage("approved" if d.get("approved") else d.get("status")), file=os.path.relpath(f, ROOT), url="/en/projects/%s/#deliverable-%s" % (proj, d["id"]),
                         try_url=(d.get("test") or {}).get("open") if str((d.get("test") or {}).get("open") or "").startswith(("/", "https://")) else None)
                self.alias.setdefault("%s/%s" % (proj, d["id"]), did)
                self._later.append((proj, "delivers", did))
                for mt in d.get("meets") or []:
                    self._later.append((did, "meets", mt.get("ref")))

        # any further list file in site/map/: features, stories, flows, infrastructures ...
        generic = []
        for f in sorted(glob.glob(os.path.join(ROOT, "site", "map", "*.yml"))):
            if os.path.basename(f) in SKIP_FILES:
                continue
            y = load(os.path.relpath(f, ROOT))
            group_title = {x["id"]: x.get("title", x["id"]) for k_ in ("groups", "themes") for x in (y.get(k_) or []) if isinstance(x, dict) and "id" in x} if isinstance(y, dict) else {}
            for lst, rows in (y.items() if isinstance(y, dict) else []):
                if lst not in K or not isinstance(rows, list):
                    continue
                for x in rows:
                    if not isinstance(x, dict) or "id" not in x:
                        continue
                    kind = K[lst]
                    nid = "%s/%s" % (kind, x["id"])
                    kd = next((k_ for k_ in self.kinds if k_["id"] == kind), {})
                    fill = lambda tpl: re.sub(r"\{(\w+)\}", lambda mm: str(x.get(mm.group(1)) or ""), tpl) if tpl and all(x.get(w) for w in re.findall(r"\{(\w+)\}", tpl)) else ""
                    text = fill(kd.get("sentence")) or ("" if kd.get("sentence") == "" else next((x[k] for k in TEXT_KEYS[:-1] if isinstance(x.get(k), str) and x.get(k)), ""))
                    title = fill(kd.get("title")) or next((x[k] for k in TITLE_KEYS if x.get(k)), "")
                    if not title:
                        title, text = (text or str(x["id"])), ""
                    st = x.get("status") or x.get("state") or x.get("stage")
                    kst = (self.cfg.get("kind_stages") or {}).get(kind) or {}          # words of this kind that mean a stage of their own (views.yml)
                    wh = x.get("where")
                    where = wh if isinstance(wh, dict) else next((w for w in wh if isinstance(w, dict) and w.get("url")), {}) if isinstance(wh, list) else {}
                    steps = [{k_: self.clean(str(s_.get(k_) or ""), 2, 240) for k_ in ("does", "sees", "works", "breaks") if s_.get(k_)} for s_ in (x.get("steps") or []) if isinstance(s_, dict)]
                    tools_ = [str(b.get("tool") or b.get("name") or "") for b in (x.get("built_from") or []) if isinstance(b, dict)]
                    self.add(nid, kind, title, self.clean(text, 1, 300), stage=kst.get(st) or self.stage(st), status=str(st) if st else None, theme=group_title.get(x.get("theme")), made_by=x.get("made_by"), area=x.get("area") if "area/" + str(x.get("area")) in self.nodes else None,
                             try_url=next((c for c in [where.get("url")] + [x.get(k) for k in ("try", "try_url", "url", "open")] if str(c or "").startswith(("/", "https://"))), None),
                             note=self.clean(x.get("status_note") or (x.get("note") if text else "") or "", 2, 260), group=group_title.get(x.get("group") or x.get("theme")), steps=steps[:10],
                             file=os.path.relpath(f, ROOT), made_from=[t_ for t_ in tools_ if t_][:6], accept=self.clean(x.get("acceptance") or "", 2, 300))
                    self.alias.setdefault(str(x["id"]), nid)
                    if x.get("was"):
                        self.alias.setdefault(str(x["was"]), nid)                  # an old name (F8) stays valid
                    if kind in default_by and author_id:
                        self.nodes[nid]["by"] = author_id; self.link(nid, "by", author_id)
                    generic.append((nid, kind, x))
        for nid, kind, x in generic:
            # a principle (site/map/principles.yml): its ring (school, more, rule), its name in the source, and how OSOS does it:
            # each implementation points at a record and says why it answers the principle; a decision under two principles' `decisions` is an error
            if x.get("ring"):
                self.nodes[nid]["ring"] = str(x["ring"])
            for k_ in ("school", "assumption"):
                if x.get(k_):
                    self.nodes[nid][k_] = str(x[k_])
            if isinstance(x.get("implementations"), list):
                impl = []
                for i_ in x["implementations"]:
                    to = self.resolve(str((i_ or {}).get("ref") or ""), ("feature", "idea", "decision")) if isinstance(i_, dict) else None
                    if not to:
                        errors.append("%s: implementation %s does not resolve to a record" % (nid, (i_ or {}).get("ref") if isinstance(i_, dict) else i_))
                    elif not str(i_.get("why") or "").strip():
                        errors.append("%s: implementation %s has no `why` (one sentence: why it answers the principle)" % (nid, i_.get("ref")))
                    else:
                        impl.append({"id": to, "name": self.clean(str(i_.get("name") or self.nodes[to]["title"]), 1, 120), "why": self.clean(str(i_["why"]), 2, 300)})
                        self.link(to, "serves", nid)
                if impl:
                    self.nodes[nid]["implementations"] = impl
            for fld, v in x.items():
                if fld in ("id",) + TITLE_KEYS + TEXT_KEYS or fld in ("status", "state", "stage", "area", "note", "status_note", "group", "where", "built_from", "was", "acceptance", "want", "so_that", "roles", "as", "source", "frozen", "ring", "school", "assumption", "implementations"):
                    continue
                vals = v if isinstance(v, list) else [v]
                if fld == "steps":
                    vals = [f_ for s_ in vals if isinstance(s_, dict) for f_ in (s_.get("features") or [])]
                for one in vals:
                    one = one.get("id") or one.get("ref") if isinstance(one, dict) else one
                    to = self.resolve(one, (self.kind_of_word.get(fld, fld),))
                    fm = ((next((k_ for k_ in self.kinds if k_["id"] == kind), {})).get("fields") or {}).get(fld)      # a field this kind reads as a named link (views.yml)
                    if fm:
                        if not to:
                            errors.append("%s: %s %s does not resolve to a record" % (nid, fld, one))
                        elif fm.get("reverse"):
                            self.link(to, fm["type"], nid)
                        else:
                            self.link(nid, fm["type"], to)
                        continue
                    if not to:
                        continue
                    if fld in ("by", "raised_by", "owner", "person"):
                        self.nodes[nid]["by"] = to; self.link(nid, "by", to)
                    elif fld in self.rel_reversed:
                        self.link(to, self.rel_of_word[fld], nid)
                    else:
                        self.link(nid, self.rel_of_word.get(fld, fld), to)

        # the knowledge tree: research topics of every project (the model is in the tree.yml of the knowledge-tree project), on the map's topics
        try:
            import tree as tree_tool
            refs = tree_tool.bib()
            cite = lambda s_: s_.get("ref") or (tree_tool.cite(refs[s_["key"]]) if s_.get("key") in refs else s_.get("url") or str(s_.get("key") or ""))
        except Exception:                                   # the tree tool is another project's; without it a source shows as written
            cite = lambda s_: s_.get("ref") or s_.get("url") or str(s_.get("key") or "")
        research = {}
        for f in sorted(glob.glob(os.path.join(ROOT, "site", "projects", "*", "research", "*.yml"))):
            y = load(os.path.relpath(f, ROOT))
            y["id"] = y.get("id") or y.get("topic")
            if y.get("id") and y.get("title"):
                y["_file"] = os.path.relpath(f, ROOT)
                research[y["id"]] = y
        def paras(t):       # paragraphs; a block of "- " lines stays a list (one item a line)
            out_ = []
            for x in re.split(r"\n\s*\n", str(t or "").strip()):
                lines = [l.strip() for l in x.strip().split("\n") if l.strip()]
                i = next((j for j, l in enumerate(lines) if l.startswith("- ")), None)
                if i is None:
                    out_.append(" ".join(lines))
                else:
                    out_ += ([" ".join(lines[:i])] if i else []) + ["\n".join(lines[i:])]
            return [x for x in out_ if x]
        for tid, y in research.items():
            rid = "research/" + tid
            claims = [{"text": c.get("text") or c.get("statement") or "", "limits": c.get("limits") if isinstance(c.get("limits"), str) else None,
                       "sources": [{"ref": self.clean(cite(s_), 3, 400) or str(cite(s_)), "verdict": str(s_.get("verdict") or "").replace("_", " ")} for s_ in (c.get("sources") or [])[:4]]}
                      for c in (y.get("claims") or [])[:10]]
            lay = paras(y.get("layman"))
            self.add(rid, "research", y["title"], y.get("summary") or (field.shorten(lay[0], 1, 240) if lay else ""),
                     area=area_for([t for t in [y.get("field")] + (y.get("broader") or []) if t]), layman=lay[:12], expert=paras(y.get("expert"))[:4], claims=claims,
                     limits=[str(x) for x in (y.get("limits") or [])][:5],
                     moments=[{"text": "%s → %s" % (h.get("from_idea", ""), h.get("to_idea", "")), "status": h.get("status", ""), "how": str(h.get("relation", "")).replace("_", " ")} for h in (y.get("history") or []) if isinstance(h, dict)][:6],
                     review="Reviewed by a person" if y.get("reviewed_by_person") else "An AI wrote this and checked it against the sources; no person has reviewed it",
                     url=None, file=y["_file"], subject=y.get("subject"), used_in_design=bool(y.get("used_in_design")))
            if "topic/" + tid in self.nodes:                 # the written version of a topic of the map: one place in the tree, not two
                self.nodes["topic/" + tid]["content"] = rid
                self.alias["tree/" + tid] = "topic/" + tid
            self._later.append((rid, "from-project", y.get("from_project")))
            for r_ in y.get("grounds") or []:
                self._later.append((r_, "about", rid))
        place = lambda t: "topic/" + t if "topic/" + t in self.nodes else ("research/" + t if t in research else None)
        for f in sorted(glob.glob(os.path.join(ROOT, "site", "projects", "*", "tree.yml"))):       # branches that are planned but not written
            for b in load(os.path.relpath(f, ROOT)).get("branch") or []:
                if not place(b["id"]):
                    n_src = len(b.get("sources_in_hand") or [])
                    self.add("topic/" + b["id"], "topic", b["title"], "", planned=True, note="Not written yet." + (" %d %s in hand." % (n_src, "source" if n_src == 1 else "sources") if n_src else ""))
                for up in b.get("broader") or []:
                    self._later.append((place(b["id"]) or "topic/" + b["id"], "branch", "topic/" + up))
        for tid, y in research.items():
            me = place(tid)
            for up in y.get("broader") or []:
                if place(up) and place(up) != me:
                    self.link(me, "branch", place(up))
            if "topic/" + tid not in self.nodes and not any(place(up) for up in y.get("broader") or []) and y.get("field") and place(y["field"]):
                self.link(me, "branch", place(y["field"]))
            for nd in y.get("needs") or []:
                if isinstance(nd, dict) and nd.get("status") != "rejected" and place(nd.get("topic")):
                    self.link(me, "prerequisite", place(nd["topic"]))
                    if nd.get("status") != "accepted":         # a link nobody has confirmed is shown as a proposal, never as settled
                        self.nodes[me].setdefault("proposed_needs", []).append(place(nd["topic"]))

        # approved contributions from readers
        con = load("site/map/contributions.yml")
        answers_of = {}                           # (parent, child) -> the keeper's answer on that link, from the contributions row or from a link of graph.yml
        for c in con.get("records") or []:
            kind = K.get(c.get("kind"), "idea")
            if kind == "feature":                  # a feature asked for by a reader is an idea on the platform ladder until someone builds it
                kind = "idea"
            pid = "person/" + slug(c.get("by") or "")
            if c.get("by") and pid not in self.nodes:
                self.add(pid, "person", c["by"], "", guest=True)
            nid = "open/" + str(c["id"])
            parent = str(c.get("parent") or "")
            area = c.get("area") or (parent.split("/", 1)[1] if parent.startswith("area/") else None)
            self.add(nid, kind, c.get("title", ""), c.get("text", "")[:300], stage=self.stage("proposed") if kind != "topic" else None, planned=True if kind == "topic" else None, by=pid if c.get("by") else None,
                     area=area if area and "area/" + area in self.nodes else None, history=[{"date": str(c.get("date", ""))[:10], "text": "Sent by a reader and approved"}])
            if c.get("by"):
                self.link(nid, "by", pid)
            if c.get("persona") and "persona/" + c["persona"] in self.nodes:
                self.link(nid, "for", "persona/" + c["persona"])
            if parent.startswith("area/"):
                continue                            # the area is the place, not a link
            if parent.startswith("infrastructure/"):
                self._later.append((nid, "part-of", parent))
            elif parent and c.get("link") == "builds-on":
                self._later.append((parent, "led-to", nid))     # "came from": the new idea sits under the one it builds on
                answers_of[(parent, nid)] = c.get("answer")
            elif parent:
                self._later.append((nid, self.rel_of_word.get(c.get("link") or "relates-to", "relates-to"), parent))
        comments = {}
        challenges = {}
        author_name = (self.nodes.get(author_id) or {}).get("title", "") if author_id else ""
        for c in con.get("comments") or []:
            to = self.resolve(c.get("parent"))
            if to and c.get("challenge"):            # a challenge: under "Challenged" on the card; the record is "Contested" until the keeper answers (docs/DESIGN-2026-12-12-CONTRIBUTE.md 3.3)
                ans = c.get("answer") or {}
                challenges.setdefault(to, []).append({k_: v_ for k_, v_ in {"id": c.get("id"), "by": c.get("by", ""), "date": str(c.get("date", ""))[:10], "text": c.get("text", ""), "source": c.get("source"), "sub": c.get("sub"),
                    "answer": {"state": ans.get("state"), "by": ans.get("by") or author_name, "date": str(ans.get("date", ""))[:10], "reason": ans.get("reason", "")} if ans.get("state") else None}.items() if v_ not in (None, "")})
            elif to:
                comments.setdefault(to, []).append({k_: v_ for k_, v_ in {"by": c.get("by", ""), "date": str(c.get("date", ""))[:10], "text": c.get("text", ""), "sub": c.get("sub")}.items() if v_ not in (None, "")})
        for to, rows in comments.items():
            self.nodes[to]["comments"] = rows[-10:]
        for to, rows in challenges.items():
            self.nodes[to]["challenges"] = rows[-30:]
            if any("answer" not in r_ for r_ in rows):
                self.nodes[to]["contested"] = True

        # graph links between whatever exists
        for l in g.get("links") or []:
            if l["type"] == "about":
                continue
            self._later.append((l["from"], self.rel_of_word.get(l["type"], l["type"]), l["to"]))
        for a, t, b in self._later:
            a2, b2 = self.resolve(a), self.resolve(b)
            if a2 and b2:
                self.link(a2, t, b2)
        for n in list(self.nodes.values()):
            for s_ in n.pop("_projects", []):
                if s_ in self.nodes:
                    self.link(n["id"], "works-on", s_)
            if n.get("vision"):
                v = self.resolve(n.pop("vision"), ("goal",))
                if v:
                    n["vision"] = v; self.link(n["id"], "serves", v)
                else:
                    errors.append("%s: vision is not a goal in the graph" % n["id"])
            if n.get("area"):
                self.link(n["id"], "in-area", "area/" + n["area"])

        # a proposed record that was tried, or that a proposal answers, is under way
        rule = self.cfg.get("raise_when_tried") or {}
        for a, t, b in self.edges:
            n = self.nodes.get(b)
            if n and n.get("stage") in (rule.get("from") or []) and ((t == "tested") or (t == "answers" and self.nodes[a]["kind"] == "proposal")):
                n["stage"] = rule["to"]

        # the credit of a proposal is split: the idea's person keeps the idea, the drafter keeps the draft (docs/DESIGN-2026-12-12-CONTRIBUTE.md 7.4)
        idea_of = {}
        for a, t, b in self.edges:
            if t == "answers" and a in self.nodes and b in self.nodes and self.nodes[a]["kind"] == "proposal" and self.nodes[b]["kind"] in ("idea", "solution"):
                idea_of.setdefault(a, b)
        for pid_, iid in idea_of.items():
            pn, idn = self.nodes[pid_], self.nodes[iid]
            if idn.get("by"):
                pn["idea_by"] = idn["by"]
            pn["credit"] = [x for x in (idn.get("by"), pn.get("drafted_by")) if x]
        # the path of an idea (views.yml `path:`): six steps, each entered by something that exists, never typed (docs/DESIGN-2026-12-12-CONTRIBUTE.md 7.2)
        pcfg = self.cfg.get("path") or {}
        if pcfg:
            W = pcfg.get("words") or {}
            decisions_of = {}
            for a, t, b in self.edges:
                if t == "answers" and a in self.nodes and self.nodes[a]["kind"] == "decision":
                    decisions_of.setdefault(b, []).append(a)
            for k, n in list(self.nodes.items()):
                if n["kind"] not in (pcfg.get("kinds") or []):
                    continue
                iid = k if n["kind"] != "proposal" else idea_of.get(k)
                if not iid:
                    continue
                props = [p_ for p_, i_ in idea_of.items() if i_ == iid]
                recs_ = [self.nodes[p_].get("proposal") or {} for p_ in props]
                reached, words = ["idea"], {}
                who = self.nodes.get(self.nodes[iid].get("by") or "", {}).get("title", "")
                words["idea"] = W.get("idea", "").format(name=who) if who else ""
                if props:
                    reached.append("draft")
                    names = [self.nodes[self.nodes[p_]["drafted_by"]]["title"] for p_ in props if self.nodes[p_].get("drafted_by") in self.nodes]
                    if len(props) > 1:
                        words["draft"] = W.get("drafts", "").format(n=len(props))
                    elif names:
                        words["draft"] = W.get("draft", "").format(name=names[0])
                    else:
                        ai_ = "AI" in self.nodes[props[0]].get("made_by", "") or "claude" in self.nodes[props[0]].get("made_by", "")
                        words["draft"] = W.get("draft_by_ai", "") if ai_ else W.get("draft", "").format(name="?")
                if any(r_.get("opened") for r_ in recs_):
                    reached.append("comments")
                    lc = next((r_["last_call_until"] for r_ in recs_ if r_.get("last_call_until")), None)
                    words["comments"] = W.get("last_call", "").format(date=datetime.date.fromisoformat(str(lc)[:10]).strftime("%-d %b %Y")) if lc else W.get("comments", "")
                dec = [d_ for p_ in props for d_ in decisions_of.get(p_, [])]
                if dec:
                    reached.append("decided")
                    words["decided"] = self.stage_label(self.nodes[dec[0]].get("stage")) or W.get("decided", "")
                proj = next((r_["becomes"] for r_ in recs_ if r_.get("becomes") and r_["becomes"] in self.nodes), None)
                if dec and proj:
                    reached.append("project")
                    words["project"] = W.get("project", "")
                    dl = [self.nodes[b] for a, t, b in self.edges if a == proj and t == "delivers" and b in self.nodes]
                    done = [x for x in dl if x.get("stage") == "built"]
                    if done:
                        reached.append("checked")
                        words["checked"] = W.get("checked", "").format(done=len(done), total=len(dl))
                n["path"] = {"reached": reached, "at": reached[-1], "words": {a: b for a, b in words.items() if b}, "drafts": props}

        # a link waits for its keeper until answered (docs/DESIGN-2026-12-12-CONTRIBUTE.md 3.1, 5.2): the rule is by relation, not by person. A `led-to` link between records of two
        # different people is proposed by the person of the one that came from the other, and the keeper is the person of the record it hangs on. `answer:` on the row (contributions.yml)
        # or on the link (graph.yml) sets it; Linked makes it solid; Not linked keeps it on the child's own page only, folded on the parent with its reason. After 14 days the steward may answer.
        for la in con.get("link_answers") or []:
            answers_of[(la["parent"], la["child"])] = {k_: la.get(k_) for k_ in ("state", "by", "date", "reason")}
        for l in g.get("links") or []:
            if l.get("answer") and l["type"] in ("led-to", "led_to"):
                answers_of[(l["from"], l["to"])] = l["answer"]
        today = datetime.date.today()
        waits = {}
        for a, t, b in self.edges:
            if t != "led-to" or a not in self.nodes or b not in self.nodes:
                continue
            pa, pb = self.nodes[a].get("by"), self.nodes[b].get("by")
            if not pa or not pb or pa == pb:
                continue
            ans = next((v for (x, y), v in answers_of.items() if self.resolve(x) == a and self.resolve(y) == b and v), None) or {}
            st_ = ans.get("state")
            if st_ in ("linked", "merged"):
                continue
            since = (self.nodes[b].get("history") or [{}])[0].get("date") or ""
            row = {"by": pb, "keeper": pa, "since": since}
            if st_ == "not-linked":
                row.update(state="not-linked", reason=ans.get("reason", ""), date=str(ans.get("date", ""))[:10])
            else:
                row["state"] = "proposed"
                try:
                    row["overdue"] = (today - datetime.date.fromisoformat(since)).days >= 14
                except ValueError:
                    pass
            waits[a + "|" + b] = row
        self.waits = waits

        # who decides (site/map/places.yml, words in views.yml `decides:`): every decision carries the rule that applied when it was made; every proposal and every idea with a draft says who would decide
        dcfg = self.cfg.get("decides") or {}
        places = {pl_["id"]: pl_ for pl_ in (load("site/map/places.yml").get("places") or []) if isinstance(pl_, dict) and pl_.get("id")}
        for pid_, pl_ in places.items():
            dd = pl_.get("decides") or {}
            if not dd.get("rule"):
                errors.append("place %s: decides.rule is missing (the record that says who decides)" % pid_)
            elif self.resolve(dd["rule"]) is None:
                errors.append("place %s: decides.rule %s is not a record" % (pid_, dd["rule"]))
            if dd.get("change") and self.resolve(dd["change"]) is None:
                errors.append("place %s: decides.change %s is not a record" % (pid_, dd["change"]))
            if dd.get("role") not in (dcfg.get("roles") or {}):
                errors.append("place %s: role %r has no words in views.yml decides.roles" % (pid_, dd.get("role")))
        def era(place, date):
            dd = place["decides"]
            if not date or str(date) >= str(dd.get("since")):
                return dd
            return next((b for b in place.get("before") or [] if str(date) <= str(b.get("until"))), place.get("before", [dd])[0] if place.get("before") else dd)
        def decider(place, date, waiting, lc=None):
            e_ = era(place, date)
            role = (dcfg.get("roles") or {}).get(e_.get("role"), {})
            fill = {"who": role.get("who", ""), "date": datetime.date.fromisoformat(str(lc)[:10]).strftime("%-d %b") if lc else "", "days": e_.get("last_call_days", "")}
            rule = self.resolve(place["decides"].get("rule") or ""); change = self.resolve(place["decides"].get("change") or "")
            out_ = {"role": e_.get("role"), "line": (role.get("waiting") if waiting else role.get("line") or "").format(**fill), "rule": rule, "link": change or rule,
                    "by": [self.alias.get("person/" + str(x), None) for x in e_.get("by") or []]}
            proc = (dcfg.get("processes") or {}).get(e_.get("process"))
            if proc:
                out_["process"] = proc.format(days=e_.get("last_call_days", ""), rule=(self.nodes.get(rule) or {}).get("title", ""))
            return out_
        for k, n in self.nodes.items():
            if not places:
                break
            place = places.get((n.get("proposal") or {}).get("offered_to") or "osos")
            if n["kind"] == "decision":
                date = (n.get("history") or [{}])[0].get("date")
                n["decided"] = {**decider(place, date, False), "date": date}
                n["decider"] = n["decided"]
            elif n["kind"] == "proposal" or (n.get("path") and "draft" in n["path"]["reached"]):
                opened = n["kind"] == "proposal" and (n.get("proposal") or {}).get("opened") and (n.get("proposal") or {}).get("opened")
                dec = [d for d in self.edges if d[1] == "answers" and d[2] == k and self.nodes.get(d[0], {}).get("kind") == "decision"]
                n["decider"] = decider(place, None, not (opened or dec), (n.get("proposal") or {}).get("last_call_until"))

        # where each record came from (docs/DESIGN-2026-12-12-CONTRIBUTE.md 7.1): lifted from the discussion steps and the first line of the status history, never typed again.
        # {date, where: log | repository | conversation-not-public | record | site, link?, year?}; a record with none says so on its page.
        pl = self.cfg.get("person_line") or {}
        disc = load("site/map/discussions.yml")
        log_page = (disc.get("log") or {}).get("page") or ""
        steps_of = {d["id"]: d.get("steps") or [] for d in disc.get("discussions") or [] if isinstance(d, dict) and d.get("id")}
        for k, n in self.nodes.items():
            if n["kind"] not in (pl.get("kinds") or []):
                continue
            rows = []
            if k.startswith("open/"):
                rows = [{"date": (n.get("history") or [{}])[0].get("date", ""), "where": "site"}]
            else:
                for st in steps_of.get(k, []):
                    src, text = st.get("source") or {}, str(st.get("text") or "")
                    if st.get("type") == "message" and src.get("kind") == "log" and st.get("by") == "author" and src.get("anchor"):
                        rows.append({"date": str(st.get("at", ""))[:10], "where": "log", "link": log_page + "#" + src["anchor"] if log_page else None})
                    elif st.get("type") == "private" or (st.get("type") == "quote" and src.get("kind") != "log"):
                        rows.append({"date": str(st.get("at", ""))[:10], "where": "conversation-not-public"})
                    elif st.get("type") == "change" and re.search(r"\b(\d{4}) repository\b", text) and re.search(r"first proposed", text):
                        rows.append({"date": str(st.get("at", ""))[:10], "where": "repository", "year": re.search(r"\b(\d{4}) repository\b", text).group(1)})
                if not rows and n.get("history"):
                    h0 = n["history"][0]
                    rows = [{"date": h0["date"], "where": "repository" if "repository" in h0["text"] else "conversation-not-public" if re.search(r"instruction|by the author", h0["text"]) else "record"}]
                    if rows[0]["where"] == "repository":
                        rows[0]["year"] = (re.search(r"\b(\d{4}) repository\b", n["history"][0]["text"]) or [None, ""])[1]
            rows = sorted([{a: b for a, b in r_.items() if b} for r_ in rows if r_.get("date")], key=lambda r_: r_["date"])
            seen_, out_ = set(), []
            for r_ in rows:
                key = (r_["date"], r_["where"])
                if key not in seen_:
                    seen_.add(key); out_.append(r_)
            if out_:
                n["origin"] = out_[:4]

        # the idea bank's rules (unchanged): every general or feature idea of the platform has an area and a short sentence
        bank = [k for k, r in m.recs.items() if k in self.nodes and ((r["kind"] == "idea" and r.get("audience") in BANK_AUDIENCE and r["scope"] == "osos") or k in leads)]
        for k in bank:
            n = self.nodes[k]
            if not n.get("area"):
                errors.append("%s (%s): no area; add an about link to a topic of an area, or area: in site/map/ideas.yml" % (k, n["title"]))
            if not n["sentence"]:
                errors.append("%s (%s): no one-sentence summary; add sentence: in site/map/ideas.yml" % (k, n["title"]))
            elif len(n["sentence"]) > MAX_SENTENCE:
                errors.append("%s: the sentence is %d characters, at most %d" % (k, len(n["sentence"]), MAX_SENTENCE))

        # every idea of the bank serves a way or a goal, and is part of an infrastructure unless `outside_platform: true` (site/map/ideas.yml)
        for k in bank:
            if k not in m.recs or m.recs[k]["scope"] != "osos" or m.recs[k]["kind"] != "idea":
                continue
            out_ = [(t, self.nodes[b]["kind"]) for a, t, b in self.edges if a == k and b in self.nodes]
            if not any(t == "serves" and kd in ("way", "goal") for t, kd in out_):
                errors.append("%s: no serves link to a way or a goal (site/map/graph.yml)" % k)
            if not any(t == "part-of" and kd == "infrastructure" for t, kd in out_) and not (over.get(m.recs[k]["id"]) or {}).get("outside_platform"):
                errors.append("%s: no part-of link to an infrastructure; add one or outside_platform: true in site/map/ideas.yml" % k)

        # a decision rests on a principle, when the data has principles
        if any(n["kind"] == "principle" for n in self.nodes.values()):
            for k, r in m.recs.items():
                if k in self.nodes and r["kind"] == "decision" and r["scope"] == "osos" and not any(a == k and t == "serves" and b in self.nodes and self.nodes[b]["kind"] == "principle" for a, t, b in self.edges):
                    errors.append("%s: no principle; list it under `decisions:` of a principle in site/map/principles.yml" % k)
            # ... and under exactly one `decisions:` list (it may serve other principles as an implementation, with a why)
            seen_ = {}
            for f_ in sorted(glob.glob(os.path.join(ROOT, "site", "map", "*.yml"))):
                y_ = load(os.path.relpath(f_, ROOT)) if os.path.basename(f_) not in SKIP_FILES else None
                for p_ in ((y_ or {}).get("principles") or []) if isinstance(y_, dict) else []:
                    for d_ in (p_.get("decisions") or []) if isinstance(p_, dict) else []:
                        if d_ in seen_:
                            errors.append("%s: listed under `decisions:` of two principles (%s and %s); keep one, and name it under `implementations:` of the other with a why" % (d_, seen_[d_], p_.get("id")))
                        seen_[d_] = p_.get("id")

        # who made each record: the header line "By ..." of its source file, or the record's own made_by; never guessed as a person
        heads = {}
        def made_by(f):
            if f not in heads:
                heads[f] = "AI: unknown"
                try:
                    if os.path.isfile(os.path.join(ROOT, f)):
                        head = "".join(open(os.path.join(ROOT, f), encoding="utf-8").readlines()[:12])
                        mm = re.search(r"^[#>*\s]*By ([^\n]+?),\s*\d{4}-\d\d-\d\d", head, re.M) or re.search(r"^[#>*\s]*By ([^\n.]+)", head, re.M)
                        if mm:
                            heads[f] = mm.group(1).strip()
                except (OSError, UnicodeDecodeError):
                    pass
            return heads[f]
        for n in self.nodes.values():
            if n["kind"] not in ("person",) and not n.get("made_by"):
                n["made_by"] = made_by(n["file"]) if n.get("file") else "AI: unknown"

        self.edges = [e for e in self.edges if e[0] in self.nodes and e[2] in self.nodes]
        for n in self.nodes.values():
            n.pop("audience", None)
        self.set_subjects()
        if not errors:
            idea_map.attach_placements(self.nodes, self.placements)

        chip = load("site/chipin.yml")
        ow = chip.get("open_writing") or {}
        stages = [{"id": s["id"], "label": s["label"]} for s in self.cfg.get("stages") or []] + [{"id": k, "label": v} for k, v in self.extra_stages.items()]
        any_ = self.cfg.get("any_link") or {}
        return {"generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "note": "One graph of typed records, generated from the record. AI drafts.",
                "kinds": [{k: v for k, v in x.items() if k != "from"} for x in self.kinds],
                "relations": [{k: r.get(k) for k in ("type", "out", "in", "tone")} for r in self.rels], "any_link": any_,
                "stages": stages, "track": self.cfg.get("track") or [], "views": self.cfg.get("views") or [], "home": self.cfg.get("home"),
                "filters": self.cfg.get("filters") or [], "person_line": self.cfg.get("person_line") or {}, "proposal_words": self.cfg.get("proposal_words") or {}, "source_words": (self.cfg.get("source_words") or {}).get("en") or {}, "source_words_fa": (self.cfg.get("source_words") or {}).get("fa") or {}, "waiting_links": self.waits, "wait_words": self.cfg.get("wait_words") or {}, "challenge_words": self.cfg.get("challenge_words") or {}, "turn": self.cfg.get("turn") or {}, "add_choices": self.cfg.get("add_choices") or {}, "decides": {k: v for k, v in (self.cfg.get("decides") or {}).items() if k in ("more", "conflict")}, "propose_form": self.cfg.get("propose_form") or {}, "path": {k: v for k, v in (self.cfg.get("path") or {}).items() if k != "kinds"} | {"kinds": (self.cfg.get("path") or {}).get("kinds") or []}, "profile": self.cfg.get("profile") or {}, "stage_parts": self.cfg.get("stage_parts") or [],
                "group_rule": self.cfg.get("group_rule") or {}, "threads": self.cfg.get("threads") or {}, "ladder": self.cfg.get("ladder") or [], "lenses": self.cfg.get("lenses") or [], "ladder_page": self.cfg.get("ladder_page") or {}, "workspace": self.cfg.get("workspace") or {}, "profile_page": self.cfg.get("profile_page") or {}, "open_writing": bool(ow.get("live" if self.live else "preview")),
                "git": self.git(g), "nodes": list(self.nodes.values()), "edges": [list(e) for e in self.edges],
                "personas": [{k: p.get(k) for k in ("id", "label", "level", "language", "surfaces", "may")} for p in personas]}


def fold_people(data, api):
    """the facts of api/people.json (written by tools/people.py before this tool) go into the person record: one profile, not two"""
    try:
        src = {p["id"]: p for p in json.load(open(os.path.join(api, "people.json"), encoding="utf-8")).get("people", [])}
    except (OSError, ValueError):
        return
    for n in data["nodes"]:
        if n["kind"] != "person" or not n.get("file"):
            continue
        p = src.get(os.path.basename(n["file"])[:-4])
        if p:
            n["work"] = [{"title": x.get("title"), "home": x.get("home"), "costs": x.get("costs") if p.get("finances") else None, "commits": x.get("commits"),
                          "hours": x.get("hours_estimate")} for x in p.get("projects") or []]


def project_repo_problems():
    """every project has its own Git repository (the author, 2026-12-12: "all projects need to have Git; make them when you make a project"):
    a repo in site/map/graph.yml and its paths in projects/repos.yml, from which tools/mirror_projects.py creates and fills it at publish"""
    import yaml
    g = yaml.safe_load(open(os.path.join(ROOT, "site", "map", "graph.yml"), encoding="utf-8"))
    r = yaml.safe_load(open(os.path.join(ROOT, "projects", "repos.yml"), encoding="utf-8")) or {}
    out = []
    for pr in g.get("projects") or []:
        s = pr.get("slug")
        if not pr.get("repo"):
            out.append("project %s has no repo in site/map/graph.yml (every project has a Git repository)" % s)
        elif s not in r and pr["repo"] not in ("osos/osos", "osos/wlf-propaganda") and not (
                pr.get("nested_in") and pr["repo"] == "osos/" + pr["nested_in"] and pr["nested_in"] in r):
            # a part with nested_in lives inside its parent's repository (its paths are listed under the parent)
            out.append("project %s is not in projects/repos.yml, so no repository is made for it" % s)
    return out


def people_view(data):
    """Keep biographies, previews and the by and works-on edges used by People."""
    people = [n for n in data['nodes'] if n['kind'] == 'person' and not n.get('guest')]
    ids = {n['id'] for n in people}
    bios = {n.get('vision') for n in people}
    edges = [(a, t, b) for a, t, b in data['edges']
             if (t == 'by' and b in ids) or (t == 'works-on' and a in ids)]
    related = {key for a, _, b in edges for key in (a, b)} - ids
    related.update(bios)
    nodes = people.copy()
    for n in data['nodes']:
        if n['id'] not in ids and n['id'] in related:
            row = dict(id=n['id'], kind=n['kind'], title='', sentence='')
            if n['id'] in bios:
                row['sentence'] = n.get('sentence', '')
            nodes.append(row)
    return dict(data, nodes=nodes, edges=edges)


def main(argv):
    check, live = "--check" in argv, "--live" in argv
    rest = [a for a in argv if not a.startswith("--")]
    dist = rest[0] if rest else os.path.join(ROOT, "site", "_build", "staging", "html")
    errors = []
    graph = Graph(errors, live, dist)
    data = graph.build()
    errors += project_repo_problems()
    if errors:
        print("ideas: %d problem(s):" % len(errors), file=sys.stderr)
        for x in errors:
            print("  - " + x, file=sys.stderr)
        sys.exit(1)
    if "--unplaced" in argv:
        print(json.dumps(idea_map.unplaced(graph.placements), ensure_ascii=False, indent=2))
        return
    kinds = {}
    for n in data["nodes"]:
        kinds[n["kind"]] = kinds.get(n["kind"], 0) + 1
    summary = "%d records, %d links (%s)" % (len(data["nodes"]), len(data["edges"]), ", ".join("%d %s" % (v, k) for k, v in sorted(kinds.items(), key=lambda x: -x[1])))
    if check:
        print("ideas: OK, " + summary)
        print("  items without a place: %d (use --unplaced for details)" % len(idea_map.unplaced(graph.placements)))
        return
    api = os.path.join(dist, "api")
    os.makedirs(api, exist_ok=True)
    fold_people(data, api)
    life_strip.attach(data)      # the life strip of every idea (docs/SYSTEM-REDESIGN-2026-12-17.md slice 4)
    json.dump(data, open(os.path.join(api, "graph-views.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(api, "graph-people.json"), "w", encoding="utf-8") as cards:
        json.dump(people_view(data), cards, ensure_ascii=False, separators=(",", ":"))
    print("ideas: wrote %s/graph-views.json: %s" % (api, summary))


if __name__ == "__main__":
    main(sys.argv[1:])
