"""Check a loaded Store against schema/record.schema.json and schema/rules.yml. AI draft, not reviewed by a person.

validate(store) -> (disagreements, notes). Disagreements are things two files or a file and a rule say differently; notes are counts that
are not errors (fields the schema asks for and no file has yet; records that the design's tighter status lists would refuse).
"""
import json, os, re

import yaml
import jsonschema

from .loader import Disagreement, ROOT, HISTORY_STATUS

SCHEMA_PATH = os.path.join(ROOT, "schema", "record.schema.json")
RULES_PATH = os.path.join(ROOT, "schema", "rules.yml")
NOT_YET = ("date", "lang", "provenance")        # asked for by the schema, said by almost no file: counted, not listed
RECORD_KINDS = ("question", "problem", "issue", "idea", "decision")


def load_schema(path=SCHEMA_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_rules(path=RULES_PATH):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def get(rec, path):
    cur = rec
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def present(v):
    return v is not None and v != "" and v != [] and v != {}


def with_links(store, rec):
    out = dict(rec)
    ls = store.record_links(rec["id"])
    if ls:
        out["links"] = ls
    return out


class Checker:
    def __init__(self, store, schema=None, rules=None):
        self.s = store
        self.schema = schema or load_schema()
        self.rules = rules or load_rules()
        self.out = []
        self.notes = {}
        self.kind_of = {i: r["kind"] for i, r in store.records.items()}

    # ---- helpers
    def at(self, rid):
        return self.s.where.get(rid, ("?", 0))

    def add(self, type_, rid, msg, sub="", where=None):
        f, l = where or self.at(rid)
        self.out.append(Disagreement(type_, f, l, rid, msg, sub))

    def note(self, key, n=1, ids=None):
        e = self.notes.setdefault(key, [0, []])
        e[0] += n
        if ids:
            e[1].extend(ids)

    # ---- 1. the schema
    def schema_check(self):
        v = jsonschema.Draft202012Validator(self.schema)
        for rid, rec in self.s.records.items():
            for e in sorted(v.iter_errors(with_links(self.s, rec)), key=lambda e: list(map(str, e.path))):
                path = ".".join(str(p) for p in e.path)
                if e.validator == "required":
                    name = re.match(r"'([^']+)' is a required property", e.message).group(1)
                    if name in NOT_YET and not e.path:
                        self.note("missing " + name, ids=[rid])
                        continue
                    self.add("schema", rid, "kind %s: %s" % (rec["kind"], e.message), "required " + name)
                    continue
                sub = "%s %s" % (e.validator, re.sub(r"\.\d+", "", path) or "-")
                msg = e.message if len(e.message) < 140 else e.message[:137] + "..."
                self.add("schema", rid, "kind %s, %s: %s" % (rec["kind"], path or "record", msg), sub)

    # ---- 2. the link table
    def kinds_ok(self, spec, kind):
        return spec == "any" or kind in spec

    def link_checks(self):
        r = self.rules
        table = r["link_types"]
        seen = {}
        rows_origins = set(r["link_rows_origins"])
        for l in self.s.links:
            a, t, b = l["from"], l["type"], l["to"]
            w = (l["file"], l["line"])
            origin = l["origin"].split(" ")[0] if l["origin"] not in rows_origins else l["origin"]
            if t not in table:
                self.add("link-type", a, "illegal link type %r (%s -> %s)" % (t, a, b), where=w)
                continue
            dang = [x for x in (a, b) if x not in self.s.records]
            for x in dang:
                self.add("link-dangling", a, "dangling id %r in %s -%s-> %s (%s)" % (x, a, t, b, l["origin"]), l["origin"].split(" ")[0], where=w)
            if a == b:
                self.add("link-self", a, "%s links to itself (%s)" % (a, t), where=w)
            key = (a, t, b)
            if key in seen:
                self.add("link-duplicate", a, "%s -%s-> %s written twice (%s, and %s:%s %s)" % (a, t, b, l["origin"], *seen[key]), l["origin"].split(" ")[0], where=w)
            else:
                seen[key] = (l["file"], l["line"], l["origin"])
            if dang:
                continue
            ka, kb = self.kind_of[a], self.kind_of[b]
            spec = table[t]
            ok = True
            why = ""
            if "pairs" in spec:
                ok = any(self.kinds_ok(p["from"], ka) and self.kinds_ok(p["to"], kb) for p in spec["pairs"])
            else:
                if "from" in spec and not self.kinds_ok(spec["from"], ka):
                    ok = False
                if "from_not" in spec and ka in spec["from_not"]:
                    ok = False
                if "audience_from" in spec:
                    aud = self.s.records[a].get("audience")
                    if not (aud == spec["audience_from"] or ka in spec.get("or_kinds", [])):
                        ok = False
                if "to" in spec and not self.kinds_ok(spec["to"], kb):
                    ok = False
            if not ok:
                self.add("link-table", a, "%s is not allowed from a %s to a %s (%s -%s-> %s)" % (t, ka, kb, a, t, b), l["origin"], where=w)
            if l["origin"] == "graph.yml project_links" and (ka != "project" or kb != "project"):
                self.add("rule", a, "project_links: %s -> %s must join two projects" % (a, b), "project-links-join-projects", where=w)
            if l["origin"] in rows_origins:
                if spec.get("rows_forbidden"):
                    self.add("link-table", a, "write %s as a field, not a row (%s -> %s)" % (t, a, b), l["origin"] + " (row)", where=w)
                if t == "part-of" and ka == "proposal":
                    self.add("link-table", a, "write part-of for proposal %s as its part_of field" % a, l["origin"] + " (row)", where=w)
                if t == "part-of" and ka == "project" and self.s.records[a].get("extra", {}).get("nested_in") != b:
                    self.add("rule", a, "part-of %s -> %s but %s does not declare nested_in: %s" % (a, b, a, b), "project-nested-in-link", where=w)

    # ---- 3. references
    def ref_checks(self):
        for ref in self.rules["refs"]:
            for rid, rec in self.s.records.items():
                if ref["kind"] != "any" and rec["kind"] != ref["kind"]:
                    continue
                v = get(rec, ref["field"])
                for x in (v if isinstance(v, list) else ([] if v is None else [v])):
                    x = ("area/" + str(x)) if ref["field"] == "area" else str(x)
                    if x not in self.s.records:
                        self.add("ref-dangling", rid, "%s: %r is not a known record" % (ref["field"], x), "%s.%s" % (ref["kind"], ref["field"].replace("extra.", "")))
                    elif self.kind_of[x] not in ref["to"]:
                        self.add("ref-kind", rid, "%s: %s is a %s, not one of %s" % (ref["field"], x, self.kind_of[x], "/".join(ref["to"])), "%s.%s" % (ref["kind"], ref["field"].replace("extra.", "")))

    # ---- 4. fields a kind needs
    def match_when(self, rid, rec, when):
        if not when:
            return True
        if "status" in when and rec.get("status") != when["status"]:
            return False
        if "scope" in when and rec.get("scope") != when["scope"]:
            return False
        if "file" in when and self.at(rid)[0] != when["file"]:
            return False
        if "file_prefix" in when and not self.at(rid)[0].startswith(when["file_prefix"]):
            return False
        if "id_prefix" in when and not rid.startswith(when["id_prefix"]):
            return False
        return True

    def field_checks(self):
        for fr in self.rules["field_rules"]:
            for rid, rec in self.s.records.items():
                if rec["kind"] != fr["kind"] or not self.match_when(rid, rec, fr.get("when")):
                    continue
                for m in self.test(rec, fr):
                    self.add("field-rule", rid, "%s: %s" % (fr["id"], m), fr["id"])

    def test(self, rec, fr):
        msgs = []
        if "any_of" in fr:
            if not any(present(get(rec, p)) for p in fr["any_of"]):
                msgs.append("needs one of %s" % ", ".join(fr["any_of"]))
            return msgs
        v = get(rec, fr["path"])
        p = fr["path"]
        if fr.get("required") and not present(v):
            return ["%s is missing" % p]
        if "equals" in fr:
            if (v if v is not None else None) != fr["equals"] and not (fr["equals"] is None and not present(v)):
                msgs.append("%s must be %r, not %r" % (p, fr["equals"], v))
            return msgs
        if not present(v) and "min_items" not in fr and "min_len" not in fr:
            return msgs
        if "min_items" in fr and (not isinstance(v, list) or len(v) < fr["min_items"]):
            msgs.append("%s needs at least %d item(s)" % (p, fr["min_items"]))
        if "max_items" in fr and isinstance(v, list) and len(v) > fr["max_items"]:
            msgs.append("%s has %d items, at most %d" % (p, len(v), fr["max_items"]))
        if "min_len" in fr and (not isinstance(v, str) or len(v.strip()) < fr["min_len"]):
            msgs.append("%s needs at least %d characters" % (p, fr["min_len"]))
        if not present(v):
            return msgs
        if "max_len" in fr and len(str(v)) > fr["max_len"]:
            msgs.append("%s is %d characters, at most %d" % (p, len(str(v)), fr["max_len"]))
        if fr.get("one_line") and "\n" in str(v).strip():
            msgs.append("%s is not one line" % p)
        if "ends_with" in fr and not str(v).strip().endswith(fr["ends_with"]):
            msgs.append("%s must end with %r" % (p, fr["ends_with"]))
        if "pattern" in fr and not re.search(fr["pattern"], str(v)):
            msgs.append("%s %r does not match %s" % (p, v, fr["pattern"]))
        if "items_pattern" in fr:
            for x in (v if isinstance(v, list) else [v]):
                if not re.search(fr["items_pattern"], str(x)):
                    msgs.append("%s: %r does not match %s" % (p, x, fr["items_pattern"]))
        if "enum" in fr and v not in fr["enum"]:
            msgs.append("%s %r is not one of %s" % (p, v, fr["enum"]))
        if fr.get("https") and not str(v).startswith("https://"):
            msgs.append("%s must be https" % p)
        if fr.get("int") and (not isinstance(v, int) or isinstance(v, bool)):
            msgs.append("%s must be a number" % p)
        if fr.get("bool") and not isinstance(v, bool):
            msgs.append("%s must be true or false" % p)
        return msgs

    # ---- 5. cross-record rules
    def out_links(self):
        d = {}
        for l in self.s.links:
            d.setdefault(l["from"], []).append(l)
        return d

    def derived_area(self, rid, areas, fam):
        """tools/ideas.py area_for(): the area with most of the record's about topics; ties go to the one listed first"""
        topics = [l["to"] for l in self.out.__class__ and self._out.get(rid, []) if l["type"] == "about"]
        cnt = {}
        for t in topics:
            own = [a for a in areas if t in areas[a]]
            if own:
                a = own[0]
            else:
                inn = sorted((len(fam[a]), i, a) for i, a in enumerate(areas) if t in fam[a])
                a = inn[0][2] if inn else None
            if a:
                cnt[a] = cnt.get(a, 0) + 1
        order = list(areas)
        return sorted(cnt, key=lambda a: (-cnt[a], order.index(a)))[0] if cnt else None

    def cross_checks(self):
        s, recs = self.s, self.s.records
        self._out = self.out_links()
        of = self._out
        by_kind = {}
        for rid, r in recs.items():
            by_kind.setdefault(r["kind"], []).append(rid)
        gfile = "site/map/graph.yml"
        # scope is the id prefix; records
        for rid, r in recs.items():
            if r["scope"] != rid.split("/")[0]:
                self.add("rule", rid, "scope %r is not the id prefix" % r["scope"], "scope-is-id-prefix")
        projects = {rid for rid in by_kind.get("project", [])}
        slug_re = re.compile(r"^[a-z][a-z0-9-]*$")
        for rid in projects:
            slug = rid.split("/")[1]
            if not slug_re.match(slug):
                self.add("rule", rid, "project slug %r is not a lowercase slug" % slug, "project-slug")
            if slug in self.rules["reserved_slugs"]:
                self.add("rule", rid, "project slug %r is reserved" % slug, "project-slug")
        for rid, r in recs.items():
            if r["kind"] in RECORD_KINDS and self.at(rid)[0] == gfile or (r["kind"] == "exploration"):
                if "project/" + r["scope"] not in projects:
                    self.add("rule", rid, "scope %r is not a project" % r["scope"], "record-scope-is-project")
            if r["kind"] in RECORD_KINDS and r["scope"] != "qa" and self.at(rid)[0] in (gfile, "site/decisions.md"):
                local = rid.split("/")[1]
                letter = {"Q": "question", "P": "problem", "I": "idea", "D": "decision"}.get(local[:1])
                if not re.fullmatch(r"[QPID]-\d+", local) or (letter != r["kind"] and not (r["kind"] == "issue" and local[:1] == "P")):
                    self.add("rule", rid, "id and kind %r disagree" % r["kind"], "record-id-matches-kind")
        # topics
        broader = {rid: [x for x in (recs[rid].get("extra", {}).get("broader") or [])] for rid in by_kind.get("topic", []) if rid.startswith("topic/")}
        for rid, bs in broader.items():
            if rid in bs:
                self.add("rule", rid, "topic %s is broader than itself" % rid, "topic-broader-acyclic")

        def cyc(x, seen):
            if x in seen:
                return True
            return any(cyc(b, seen | {x}) for b in broader.get(x, []) if b in broader)
        for rid in broader:
            if cyc(rid, set()):
                self.add("rule", rid, "the broader chain of %s has a cycle" % rid, "topic-broader-acyclic")
        # works
        for rid in by_kind.get("work", []):
            if not any(l["type"] == "about" for l in of.get(rid, [])):
                self.add("rule", rid, "a work needs at least one `about` topic", "work-about-topic")
        # ways and ideas
        for rid in by_kind.get("way", []):
            if not any(l["type"] == "serves" for l in of.get(rid, [])):
                self.add("rule", rid, "a way must serve a goal (add a serves link to it)", "way-serves-goal")
        self.bank_checks(of, by_kind)
        # decisions and principles
        has_principles = bool(by_kind.get("principle"))
        if has_principles:
            for rid in by_kind.get("decision", []):
                r = recs[rid]
                if r["scope"] == "osos" and not str(r.get("status", "")).startswith(HISTORY_STATUS) and \
                        not any(l["type"] == "serves" and self.kind_of.get(l["to"]) == "principle" for l in of.get(rid, [])):
                    self.add("rule", rid, "no principle; list it under `decisions:` of a principle in site/map/principles.yml", "decision-has-principle")
        seen = {}
        for d, p, f, line in s.lists.get("principle_decisions", []):
            if d in seen:
                self.add("rule", "osos/" + d, "listed under `decisions:` of two principles (%s and %s)" % (seen[d], p), "decision-one-principle-list", where=(f, line))
            seen[d] = p
        # coverage (tools/check_views_data.py)
        feats = [recs[r] for r in by_kind.get("feature", [])]
        story_infra, flow_infra, flow_persona, story_persona, feat_role, feat_infra = set(), set(), set(), set(), set(), set()
        fi = {f["id"]: set(f.get("extra", {}).get("infrastructures") or []) for f in feats}
        for f in feats:
            feat_role |= set(f.get("extra", {}).get("roles") or [])
            feat_infra |= fi[f["id"]]
        for rid in by_kind.get("story", []):
            ex = recs[rid].get("extra", {})
            if ex.get("persona"):
                story_persona.add(ex["persona"])
            for f in ex.get("features") or []:
                story_infra |= fi.get(f, set())
        for rid in by_kind.get("flow", []):
            ex = recs[rid].get("extra", {})
            flow_infra |= set(ex.get("infrastructures") or [])
            if ex.get("persona"):
                flow_persona.add(ex["persona"])
        for i in by_kind.get("infrastructure", []):
            if i not in feat_infra:
                self.add("rule", i, "infrastructure %s has no feature" % i, "coverage-infrastructure")
            if i not in story_infra:
                self.add("rule", i, "infrastructure %s has no story" % i, "coverage-infrastructure")
            if i not in flow_infra:
                self.add("rule", i, "infrastructure %s is in no flow" % i, "coverage-infrastructure")
        for i in by_kind.get("role", []):
            if i not in feat_role:
                self.add("rule", i, "role %s has no feature" % i, "coverage-role")
        for i in by_kind.get("persona", []):
            if i not in story_persona:
                self.add("rule", i, "persona %s has no story" % i, "coverage-persona")
            if i not in flow_persona:
                self.add("rule", i, "persona %s has no flow" % i, "coverage-persona")
        was = [f.get("extra", {}).get("was") for f in feats if f.get("extra", {}).get("source") == "features-md"]
        expected = {"F%d" % n for n in range(1, 43)}
        if set(was) != expected or len(was) != 42:
            self.add("rule", "feature/F-001", "the 42 features of docs/FEATURES.md are not all here exactly once: missing %s, extra %s"
                     % (sorted(expected - set(was)), sorted(set(was) - expected)), "features-from-md", where=("site/map/features.yml", 1))
        # projects page
        leads = [p for p in projects if recs[p].get("extra", {}).get("lead")]
        if len(leads) > 1:
            self.add("rule", leads[1], "more than one lead project: %s" % ", ".join(leads), "projects-one-lead")
        in_group = {}
        for gr, f in s.lists.get("project_groups", []):
            for m in [gr.get("main")] + [x if isinstance(x, str) else x.get("project") for x in gr.get("parts") or []]:
                in_group[m] = gr.get("id")
        for p in sorted(projects):
            slug, ex = p.split("/")[1], recs[p].get("extra", {})
            if not ex.get("nested_in"):
                if ex.get("family") not in ("research", "platform"):
                    self.add("rule", p, "a project that is not a part needs family: research or platform", "projects-family-group")
                if slug not in in_group:
                    self.add("rule", p, "a project that is not a part is in no group", "projects-family-group")
            elif slug not in in_group and ex["nested_in"].split("/")[1] not in in_group:
                self.add("rule", p, "nested in %s, which is in no group" % ex["nested_in"], "projects-family-group")
            if ex.get("repo") and slug not in s.lists.get("repos", set()) and ex["repo"] not in ("osos/osos", "osos/wlf-propaganda") and not (
                    ex.get("nested_in") and ex["repo"] == "osos/" + ex["nested_in"].split("/")[1] and ex["nested_in"].split("/")[1] in s.lists.get("repos", set())):
                self.add("rule", p, "not in projects/repos.yml, so no repository is made for it", "project-in-repos-yml")
        # status notes
        self.status_notes(by_kind)

    def subject_checks(self):
        """KI1: subject says where a record is listed (world: Knowledge; platform: the platform project)"""
        cfg = self.rules.get("subject") or {}
        for rid, rec in self.s.records.items():
            if not rid.startswith("research/"):
                continue
            sub = rec.get("subject")
            if cfg.get("research_explicit") and not sub:
                self.add("subject", rid, "a research note must say subject: world or platform", "research-needs-subject")
            elif sub == "world" and (rec.get("extra") or {}).get("used_in_design"):
                self.add("subject", rid, "used_in_design is set, so subject cannot be world", "design-note-is-platform")

    def bank_checks(self, of, by_kind):
        s, recs = self.s, self.s.records
        areas = {}
        for a in by_kind.get("area", []):
            areas[a.split("/")[1]] = set(t for t in recs[a].get("extra", {}).get("topics") or [])
        # narrower closure
        children = {}
        for l in s.links:
            if l["type"] == "broader":
                children.setdefault(l["to"], set()).add(l["from"])

        def narrower(t, acc=None):
            acc = acc if acc is not None else set()
            if t in acc:
                return acc
            acc.add(t)
            for c in children.get(t, ()):
                narrower(c, acc)
            return acc
        fam = {a: set().union(*[narrower(t) for t in ts]) if ts else set() for a, ts in areas.items()}
        self._areas, self._fam = {a: ["topic/" + x if False else x for x in ts] for a, ts in areas.items()}, fam
        leads = set()
        for p in by_kind.get("person", []):
            leads |= set(recs[p].get("extra", {}).get("lead") or [])
        bank = [r for r in by_kind.get("idea", []) if (recs[r]["scope"] == "osos" and recs[r].get("audience") in self.rules["bank_audience"])] + \
               [r for r in leads if r in recs and r not in by_kind.get("idea", [])] + [r for r in leads if r in recs and r in by_kind.get("idea", []) and not (recs[r]["scope"] == "osos" and recs[r].get("audience") in self.rules["bank_audience"])]
        for rid in dict.fromkeys(bank):
            r = recs[rid]
            area = r.get("area") or self.derived_area(rid, self._areas, fam)
            if not area:
                self.add("rule", rid, "no area; add an about link to a topic of an area, or area: in site/map/ideas.yml", "idea-bank")
            if not r.get("sentence") and not r.get("text"):
                self.add("rule", rid, "no one-sentence summary; add sentence: in site/map/ideas.yml", "idea-bank")
            if r["kind"] != "idea" or r["scope"] != "osos":
                continue
            outs = [(l["type"], self.kind_of.get(l["to"])) for l in of.get(rid, [])]
            if not any(t == "serves" and k in ("way", "goal") for t, k in outs):
                self.add("rule", rid, "no serves link to a way or a goal (site/map/graph.yml)", "idea-serves-way-or-goal")
            if not any(t == "part-of" and k == "infrastructure" for t, k in outs) and not r.get("extra", {}).get("outside_platform"):
                self.add("rule", rid, "no part-of link to an infrastructure; add one or outside_platform: true in site/map/ideas.yml", "idea-part-of-infrastructure")

    def status_notes(self, by_kind):
        recs = self.s.records
        design = self.rules["status_design_lists"]
        for kind, words in design.items():
            bad = [r for r in by_kind.get(kind, []) if recs[r].get("status") and recs[r]["status"] not in words]
            if bad:
                words_found = sorted({recs[r]["status"] for r in bad})
                self.note("status outside the design's list (%s: %s)" % (kind, ", ".join(words_found)), len(bad), bad)
        states = self.s.lists.get("idea_states") or {}
        gone = [r for r in by_kind.get("idea", []) if recs[r].get("status") not in states]
        if gone:
            self.note("idea status without a word in ideas.yml states", len(gone), gone)

    def run(self):
        self.schema_check()
        self.link_checks()
        self.ref_checks()
        self.field_checks()
        self.cross_checks()
        self.subject_checks()
        for p in self.s.problems:
            if p.type.startswith("rule:"):
                p = Disagreement("rule", p.file, p.line, p.id, p.msg, p.type[5:])
            self.out.append(p)
        return self.out, self.notes


def validate(store, schema=None, rules=None):
    return Checker(store, schema, rules).run()
