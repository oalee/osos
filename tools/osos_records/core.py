"""The record core: one validated path for creating and changing records. AI draft, not reviewed by a person.

Ticket C1 of docs/DESIGN-2026-12-16-DATA-AND-API.md. Every operation (new, set, link, status) works the same way:
  1. read today's files as text (site/decisions.md, site/map/graph.yml, site/map/ideas.yml) and change the text in place, so comments,
     order and layout stay as they are;
  2. load the whole store from the changed text (the loader's overlay, nothing is written yet) and run schema/record.schema.json and
     schema/rules.yml over it; the edit is refused when it adds a disagreement that the files did not already have;
  3. return a Plan (the new text of each file, a diff, the commit message with its trailers);
  4. only apply() writes the files and makes one commit that holds those files and nothing else.
Provenance is set here, not by the caller: see made_by(). Nothing here deletes a record.
"""
import datetime, difflib, json, os, re, subprocess, tempfile

import yaml

from . import loader, rules

GRAPH, DECISIONS, IDEAS = "site/map/graph.yml", "site/decisions.md", "site/map/ideas.yml"
LETTER = {"question": "Q", "problem": "P", "issue": "P", "idea": "I", "decision": "D"}
LABEL = {"question": "Question", "problem": "Issue", "issue": "Issue", "idea": "Idea", "decision": "Decision"}
FIRST_STATUS = {"question": "open", "problem": "open", "issue": "open", "idea": "proposed", "decision": "proposed"}
MAIN_BULLET = {"question": "Why it matters", "problem": "What happened", "issue": "What happened", "idea": "Idea", "decision": "Decision"}
AUDIENCES = ("general", "feature", "technical")
AI_MAY_NOT_SET = ("accepted", "planned")           # the design 3.3: an AI cannot record a decision as accepted
QUOTED = ("title", "sentence", "note", "statement")
IDEAS_FIELDS = ("sentence", "area", "infrastructures", "tags", "outside_platform", "came_from")


class RecordError(Exception):
    pass


def today():
    return os.environ.get("OSOS_TODAY") or datetime.date.today().isoformat()


# ---------------------------------------------------------------------------------------------------------------- provenance
def made_by(flag=None, env=None):
    """-> {"by": "ai"|"person", "model": str|None}. The caller cannot claim to be a person: only OSOS_MADE_BY=person, set in the
    author's own shell, says so. The flag takes only `ai` or `ai:<model>`. Nothing given: an AI, never checked."""
    env = os.environ.get("OSOS_MADE_BY") if env is None else env
    if flag:
        m = re.fullmatch(r"ai(?::([A-Za-z0-9._-]+))?", flag.strip())
        if not m:
            raise RecordError("--made-by takes ai or ai:<model>; a person is named only by OSOS_MADE_BY=person in the person's own environment")
        return {"by": "ai", "model": m.group(1)}
    if env:
        m = re.fullmatch(r"(person)|ai(?::([A-Za-z0-9._-]+))?", env.strip())
        if not m:
            raise RecordError("OSOS_MADE_BY must be person, ai or ai:<model>")
        return {"by": "person", "model": None} if m.group(1) else {"by": "ai", "model": m.group(2)}
    return {"by": "ai", "model": None}


def trailer_made_by(p):
    return "person" if p["by"] == "person" else ("ai " + p["model"] if p.get("model") else "ai")


# ---------------------------------------------------------------------------------------------------------------- text helpers
def scalar(k, v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "null"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.isoformat()
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(scalar(k, x) for x in v) + "]"
    if isinstance(v, dict):
        return flow(v)
    s = str(v)
    plain = re.fullmatch(r"[A-Za-z][A-Za-z0-9._/-]*", s) and s.lower() not in ("true", "false", "null", "yes", "no", "on", "off")
    return s if (plain and k not in QUOTED) else json.dumps(s, ensure_ascii=False)


def flow(d):
    return "{" + ", ".join("%s: %s" % (k, scalar(k, v)) for k, v in d.items()) + "}"


def split_comment(line):
    """a row `  - {..}  # note` -> (row, comment); the comment is kept as it was"""
    m = re.match(r"^(.*\})(\s*#.*)$", line)
    return (m.group(1), m.group(2)) if m else (line.rstrip(), "")


class Doc:
    """one file as lines; edits are by line, so everything not touched stays byte for byte"""

    def __init__(self, rel, text):
        self.rel, self.old = rel, text
        self.lines = text.split("\n")

    @property
    def text(self):
        return "\n".join(self.lines)

    def block(self, key):
        """(first, last) line indexes of the body of top-level `key:` (last = last line of the body that is a row, not a blank/comment)"""
        start = next((i for i, l in enumerate(self.lines) if l.startswith(key + ":")), None)
        if start is None:
            raise RecordError("%s has no %s: section" % (self.rel, key))
        end = len(self.lines)
        for i in range(start + 1, len(self.lines)):
            if re.match(r"^[A-Za-z_][\w-]*:", self.lines[i]):
                end = i
                break
        last = max((i for i in range(start + 1, end) if self.lines[i].strip() and not self.lines[i].lstrip().startswith("#")), default=start)
        return start, last

    def insert_after_block(self, key, row):
        _, last = self.block(key)
        self.lines.insert(last + 1, row)


def find_graph_row(doc, rid):
    scope, local = rid.split("/", 1)
    start, last = doc.block("records")
    for i in range(start + 1, last + 1):
        m = re.match(r"^\s*- (\{.*)$", doc.lines[i])
        if m and re.search(r"\bid: %s,\s*scope: %s\b" % (re.escape(local), re.escape(scope)), m.group(1)):
            return i
    return None


def find_ideas_row(doc, rid):
    scope, local = rid.split("/", 1)
    if scope != "osos":
        return None
    start, last = doc.block("ideas")
    for i in range(start + 1, last + 1):
        if re.match(r"^  %s:\s*\{" % re.escape(local), doc.lines[i]):
            return i
    return None


def parse_row(line, prefix_re):
    m = re.match(prefix_re, line)
    body, comment = split_comment(line[m.end():])
    return m.group(0), yaml.safe_load(body), comment


GRAPH_ROW = r"^(\s*- )(?=\{)"
IDEAS_ROW = r"^(  [A-Za-z0-9._-]+: )(?=\{)"


def entry_range(doc, rid):
    """lines (start, end) of the decisions.md entry of rid: from its anchor line to just before the next anchor or ## heading"""
    local = rid.split("/", 1)[1]
    head = next((i for i, l in enumerate(doc.lines) if re.match(r"^### %s · " % re.escape(local), l) and
                 _scope_at(doc, i) == rid.split("/", 1)[0]), None)
    if head is None:
        return None
    start = head - 1 if head > 0 and re.match(r"^\(.*\)=$", doc.lines[head - 1]) else head
    end = len(doc.lines)
    for j in range(head + 1, len(doc.lines)):
        if doc.lines[j].startswith("## ") or doc.lines[j].startswith("### ") or (re.match(r"^\(.*\)=$", doc.lines[j]) and j + 1 < len(doc.lines) and doc.lines[j + 1].startswith("#")):
            end = j
            break
    return start, head, end


def _scope_at(doc, i):
    scope = None
    for l in doc.lines[:i]:
        if l.startswith("## "):
            h = l[3:].strip()
            m = re.match(r"([a-z][a-z0-9-]*):", h)
            scope = m.group(1) if m else ("osos" if h.startswith("OSOS") else scope)
    return scope


def section_end(doc, scope, audience):
    """index where a new entry of `scope` goes: the end of the right ## section (before the anchor line of the next one)"""
    secs = []
    for i, l in enumerate(doc.lines):
        if l.startswith("## "):
            h = l[3:].strip()
            m = re.match(r"([a-z][a-z0-9-]*):", h)
            sc = m.group(1) if m else ("osos" if h.startswith("OSOS") else None)
            secs.append((i, sc, "engineering" in h.lower()))
    cand = [s for s in secs if s[1] == scope and not s[0] == None and "Explorations" not in doc.lines[s[0]]]
    if not cand:
        raise RecordError("decisions.md has no section for scope %r" % scope)
    want_tech = audience == "technical"
    pick = next((s for s in cand if s[2] == want_tech), cand[0])
    nxt = next((s[0] for s in secs if s[0] > pick[0]), len(doc.lines))
    end = nxt - 1 if nxt > 0 and re.match(r"^\(.*\)=$", doc.lines[nxt - 1]) else nxt
    while end > pick[0] and not doc.lines[end - 1].strip():
        end -= 1
    return end


# ---------------------------------------------------------------------------------------------------------------- the plan
class Plan:
    def __init__(self, root, docs, rid, change, sentence, note=None, prov=None, trailers_extra=()):
        self.root, self.docs, self.rid, self.change = root, docs, rid, change
        self.sentence, self.note, self.prov = sentence, note, prov
        self.files = [d.rel for d in docs.values() if d.text != d.old]
        self.extra = list(trailers_extra)   # more trailer lines, e.g. "Suggested-by: a reviewer" (tools/raise.py)
        self.day = None                     # when set (YYYY-MM-DD): author and commit date are that day, no hour

    def diff(self):
        out = []
        for d in self.docs.values():
            if d.text != d.old:
                out.extend(difflib.unified_diff(d.old.split("\n"), d.text.split("\n"), "a/" + d.rel, "b/" + d.rel, lineterm="", n=2))
        return "\n".join(out)

    def message(self):
        body = [self.sentence]
        if self.note:
            body += ["", self.note]
        if self.prov["by"] == "ai":
            body += ["", "AI draft, not reviewed by a person."]
        body += ["", "Record: %s" % self.rid, "Change: %s" % self.change, "Made-by: %s" % trailer_made_by(self.prov)] + self.extra
        return "\n".join(body)


class Core:
    def __init__(self, root=loader.ROOT, prov=None):
        self.root = root
        self.prov = prov or made_by()
        self.docs = {}
        self._store = None

    # -- reading
    def doc(self, rel):
        if rel not in self.docs:
            p = os.path.join(self.root, rel)
            with open(p, encoding="utf-8") as f:
                self.docs[rel] = Doc(rel, f.read())
        return self.docs[rel]

    def store(self):
        if self._store is None:
            self._store = loader.load_all(self.root)
        return self._store

    def record(self, rid):
        r = self.store().records.get(rid)
        if r is None:
            raise RecordError("no record %s" % rid)
        return r

    def fresh(self):
        self.docs, self._store = {}, None

    # -- checking the edit before it is written
    def check_candidate(self):
        """the disagreements the edit would ADD, as text lines; the ones the files already had do not count"""
        base_store = self.store()
        base, _ = rules.validate(base_store)
        with tempfile.TemporaryDirectory() as td:
            overlay = {}
            for rel, d in self.docs.items():
                if d.text != d.old:
                    p = os.path.join(td, rel.replace("/", "__"))
                    with open(p, "w", encoding="utf-8") as f:
                        f.write(d.text)
                    overlay[rel] = p
            try:
                cand_store = loader.load_all(self.root, overlay)
            except Exception as e:                     # a file the edit broke
                raise RecordError("the edited files do not load: %s" % e)
            cand, _ = rules.validate(cand_store)
        key = lambda d: (d.type, d.sub, d.id, d.msg)
        seen = {key(d) for d in base}
        new = [d for d in cand if key(d) not in seen]
        return new, cand_store

    def plan(self, rid, change, sentence, note=None):
        new, cs = self.check_candidate()
        if new:
            raise RecordError("refused: the change would add %d disagreement(s) with the schema or rules:\n%s" %
                              (len(new), "\n".join("  %s %s  %s" % (d.type + ("/" + d.sub if d.sub else ""), d.id, d.msg) for d in new[:12])))
        if rid not in cs.records:
            raise RecordError("internal: %s is not in the store after the edit" % rid)
        return Plan(self.root, self.docs, rid, change, sentence, note, self.prov)

    # -- operations
    def next_id(self, kind, scope):
        letter = LETTER[kind]
        nums = [int(m.group(1)) for i in self.store().records for m in [re.fullmatch(r"%s/%s-(\d+)" % (re.escape(scope), letter), i)] if m]
        return "%s/%s-%03d" % (scope, letter, max(nums, default=0) + 1)

    def new(self, kind, scope, title, audience="general", text=None, sentence=None, fields=(), links=(), area=None,
            infrastructures=(), tags=(), plain_title=None, note=None):
        if kind not in LETTER:
            raise RecordError("kind must be one of: question, problem, idea, decision")
        if audience not in AUDIENCES:
            raise RecordError("audience must be one of: " + ", ".join(AUDIENCES))
        if not title or not title.strip():
            raise RecordError("--title is required")
        if self.prov["by"] != "person" and FIRST_STATUS[kind] in AI_MAY_NOT_SET:
            raise RecordError("an AI cannot create a record as %s" % FIRST_STATUS[kind])
        rid = self.next_id(kind, scope)
        local = rid.split("/", 1)[1]
        status, day = FIRST_STATUS[kind], today()
        graph_kind = "issue" if kind == "problem" else kind
        g = self.doc(GRAPH)
        g.insert_after_block("records", "  - " + flow({"id": local, "scope": scope, "kind": graph_kind, "audience": audience,
                                                       "status": status, "title": title.strip()}))
        for ltype, to in links:
            g.insert_after_block("links", "  - " + flow(self._link_row(rid, ltype, to)))
        if kind == "idea" and scope == "osos":
            row = {}
            if plain_title:
                row["title"] = plain_title
            if sentence:
                row["sentence"] = sentence
            if area:
                row["area"] = area
            if infrastructures:
                row["infrastructures"] = list(infrastructures)
            if tags:
                row["tags"] = list(tags)
            i = self.doc(IDEAS)
            i.insert_after_block("ideas", "  %s: %s" % (local, flow(row)))
        d = self.doc(DECISIONS)
        at = section_end(d, scope, audience)
        by = "AI" + (" (%s)" % self.prov["model"] if self.prov.get("model") else "") if self.prov["by"] == "ai" else "a person"
        entry = ["", "(%s)=" % local.lower(), "### %s · %s · %s (%s)" % (local, LABEL[kind], status, day), "", "**%s**" % title.strip(), "",
                 "`%s` · audience: %s · %s" % (rid, audience, sentence or title.strip()), ""]
        if text:
            entry.append("- **%s:** %s" % (MAIN_BULLET[kind], text.strip()))
        for f in fields:
            k, _, v = f.partition("=")
            if not v:
                raise RecordError("--field wants Label=text, got %r" % f)
            entry.append("- **%s:** %s" % (k.strip(), v.strip()))
        entry += ["- **Status history:**", "  - %s raised by %s%s" % (day, by, ", not checked by a person" if self.prov["by"] == "ai" else "")]
        d.lines[at:at] = entry
        return self.plan(rid, "create", "Create %s %s: %s" % (kind, rid, title.strip()), note)

    def _link_row(self, frm, ltype, to):
        row = {"from": frm, "type": ltype, "to": to}
        if self.prov["by"] == "ai":
            row["by"] = "ai"
        return row

    def link(self, frm, ltype, to, note=None):
        s = self.store()
        known = lambda x: x in s.records or x in s.projects or "project/" + x in s.records
        for x in (frm, to):
            if not known(x):
                raise RecordError("no record %s" % x)
        if any(l["from"] == frm and l["type"] == ltype and l["to"] == to for l in s.links):
            raise RecordError("the link %s %s %s exists already" % (frm, ltype, to))
        self.doc(GRAPH).insert_after_block("links", "  - " + flow(self._link_row(frm, ltype, to)))
        return self.plan(frm if frm in s.records else "project/" + frm, "link", "Link %s %s %s" % (frm, ltype, to), note)

    def set(self, rid, assignments, note=None):
        r = self.record(rid)
        scope, local = rid.split("/", 1)
        g, i, d = self.doc(GRAPH), self.doc(IDEAS), self.doc(DECISIONS)
        gi, ii = find_graph_row(g, rid), find_ideas_row(i, rid)
        er = entry_range(d, rid)
        for a in assignments:
            k, sep, v = a.partition("=")
            k = k.strip()
            if not sep:
                raise RecordError("set wants field=value, got %r" % a)
            if k == "status":
                raise RecordError("use `status <id> <status> --note ...` to change the status")
            if k in ("title", "audience"):
                if k == "audience" and v not in AUDIENCES:
                    raise RecordError("audience must be one of: " + ", ".join(AUDIENCES))
                if gi is None and er is None:
                    raise RecordError("%s is in no file this tool edits" % rid)
                if gi is not None:
                    pre, row, c = parse_row(g.lines[gi], GRAPH_ROW)
                    row[k] = v
                    g.lines[gi] = pre + flow(row) + c
                if er is not None:
                    self._set_entry(d, rid, k, v)
            elif k in IDEAS_FIELDS or k == "plain_title":
                if ii is None:
                    raise RecordError("%s has no row in %s (only ideas of scope osos have one)" % (rid, IDEAS))
                pre, row, c = parse_row(i.lines[ii], IDEAS_ROW)
                key = "title" if k == "plain_title" else k
                if k in ("infrastructures", "tags", "came_from"):
                    val = [x.strip() for x in v.split(",") if x.strip()]
                elif k == "outside_platform":
                    val = v.strip().lower() in ("1", "true", "yes")
                else:
                    val = v
                if val in ("", [], False):
                    row.pop(key, None)
                else:
                    row[key] = val
                i.lines[ii] = pre + flow(row) + c
                if k == "sentence" and er is not None:
                    self._set_entry(d, rid, "sentence", v)
            else:
                raise RecordError("cannot set %r: settable fields are title, audience, plain_title, %s" % (k, ", ".join(IDEAS_FIELDS)))
        return self.plan(rid, "edit", "Edit %s: %s" % (rid, ", ".join(a.split("=")[0] for a in assignments)), note)

    def _set_entry(self, d, rid, k, v):
        start, head, end = entry_range(d, rid)
        for n in range(head, end):
            line = d.lines[n]
            if k == "title" and line.startswith("**") and line.rstrip().endswith("**"):
                d.lines[n] = "**%s**" % v.strip()
                return
            m = re.match(r"^(`[^`]+` · audience: )(\w+)( · )?(.*)$", line)
            if m and k == "audience":
                d.lines[n] = m.group(1) + v + (m.group(3) or "") + m.group(4)
                return
            if m and k == "sentence":
                d.lines[n] = m.group(1) + m.group(2) + " · " + v
                return

    def status(self, rid, status, note):
        r = self.record(rid)
        if not note or not note.strip():
            raise RecordError("--note is required: the reason goes into the status history")
        if self.prov["by"] != "person" and status in AI_MAY_NOT_SET:
            raise RecordError("an AI cannot set a record to %s; the author decides, with her words quoted in --note" % status)
        g, d = self.doc(GRAPH), self.doc(DECISIONS)
        gi, er = find_graph_row(g, rid), entry_range(d, rid)
        if gi is None and er is None:
            raise RecordError("%s is in no file this tool edits" % rid)
        if gi is not None:
            pre, row, c = parse_row(g.lines[gi], GRAPH_ROW)
            row["status"] = status
            g.lines[gi] = pre + flow(row) + c
        day = today()
        if er is not None:
            start, head, end = er
            m = re.match(r"^(### [^·]+ · [^·]+ · )(.*?)(\s*\(\d{4}-\d{2}-\d{2}[^)]*\))?\s*$", d.lines[head])
            if m:
                d.lines[head] = m.group(1) + status + (m.group(3) or "")
            by = "AI" if self.prov["by"] == "ai" else "a person"
            hist = "  - %s %s: %s (by %s)" % (day, status, note.strip(), by)
            hi = next((n for n in range(head, end) if d.lines[n].startswith("- **Status history:**")), None)
            if hi is None:
                li = next((n for n in range(head, end) if d.lines[n].startswith("- **Links:**")), None)
                if li is None:
                    li = end
                    while li > head and not d.lines[li - 1].strip():
                        li -= 1
                d.lines[li:li] = ["- **Status history:**", hist]
            else:
                last = hi
                for n in range(hi + 1, end):
                    if d.lines[n].startswith("  "):
                        last = n
                    else:
                        break
                d.lines.insert(last + 1, hist)
        return self.plan(rid, "status", "Set %s to %s" % (rid, status), note.strip())


# ---------------------------------------------------------------------------------------------------------------- applying
def git(root, *args, check=True):
    p = subprocess.run(["git", "-C", root] + list(args), capture_output=True, text=True)
    if check and p.returncode:
        raise RecordError("git %s failed: %s" % (" ".join(args[:2]), (p.stderr or p.stdout).strip()))
    return p


def _lock_path(root, in_git):
    if in_git:
        g = git(root, "rev-parse", "--git-path", "osos-records.lock", check=False).stdout.strip()
        if g:
            return g if os.path.isabs(g) else os.path.join(root, g)
    import hashlib
    return os.path.join(tempfile.gettempdir(), "osos-records-%s.lock" % hashlib.sha1(os.path.abspath(root).encode()).hexdigest()[:12])


def apply(plan, commit=True):
    """write the files, then one commit with only those files. Returns the commit id, or None.
    One lock is held from the check of the files to the end of the commit; every file the plan read must still be what it planned
    against, else nothing is written and the caller has to plan again (BUGHUNT-01 item 7)."""
    import fcntl
    root = plan.root
    in_git = git(root, "rev-parse", "--is-inside-work-tree", check=False).returncode == 0
    with open(_lock_path(root, in_git), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _apply_locked(plan, commit, root, in_git)


def _apply_locked(plan, commit, root, in_git):
    for rel, d in plan.docs.items():
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            if f.read() != d.old:
                raise RecordError("%s changed after this change was planned; nothing was written. Plan it again." % rel)
    if commit and in_git:
        dirty = git(root, "status", "--porcelain", "--", *plan.files).stdout.strip()
        if dirty:
            raise RecordError("these files have changes that are not committed, so a commit of this change would carry them too; "
                              "commit or stash them, or use --no-commit:\n" + dirty)
    for rel in plan.files:
        d = plan.docs[rel]
        p = os.path.join(root, rel)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(d.text)
        os.replace(tmp, p)
    if not (commit and in_git):
        return None
    git(root, "add", "--", *plan.files)
    env = None
    if getattr(plan, "day", None):
        env = {**os.environ, "GIT_AUTHOR_DATE": plan.day + "T00:00:00", "GIT_COMMITTER_DATE": plan.day + "T00:00:00"}
    p = subprocess.run(["git", "-C", root, "commit", "-q", "-m", plan.message(), "--", *plan.files], capture_output=True, text=True, env=env)
    if p.returncode:
        raise RecordError("git commit failed: " + (p.stderr or p.stdout).strip())
    return git(root, "rev-parse", "--short", "HEAD").stdout.strip()
