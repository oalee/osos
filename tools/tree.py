#!/usr/bin/env python3
"""The knowledge tree: research topics contributed by any project, collected into one tree.

  tree.py check            validate every site/projects/*/research/*.yml against the model in
                           site/projects/knowledge-tree-education-open-science/tree.yml; exit 1 on an error
  tree.py build DIST       write DIST/api/tree.json (topics, claims, prerequisite and historical links, planned topics),
                           the list page DIST/en/tree/ and one page per topic DIST/en/tree/<id>/ in two versions
                           (layman, expert) switched by the reader's own "Reading" setting; no tabs.
                           A topic file with an error is left out and named in tree.json "skipped" (the build goes on).
                           With live: true in tree.yml the two versions are also put on the topic's existing wiki page.

The format is the "model" section of tree.yml; "how_a_project_adds_a_topic" there says how a project contributes.
While tree.yml says live: false, tools/promote_staging.sh keeps /en/tree/ and api/tree.json out of a release.
Stdlib + PyYAML. The pages reuse the shell (head, top bar, reading script, footer) of a built wiki page.
"""
if __package__:
    from . import brand
else:
    import brand
import glob, html, json, os, re, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECTS = os.path.join(ROOT, "site", "projects")
HOME = "knowledge-tree-education-open-science"
TREE = os.path.join(PROJECTS, HOME, "tree.yml")
VERDICTS = ("confirmed", "adjusted", "cannot_be_checked")
VERDICT_LABEL = {"confirmed": "confirmed", "adjusted": "adjusted", "cannot_be_checked": "cannot be checked", "not_stated": "read, but no verdict recorded"}
STATUSES = ("proposed", "accepted", "rejected")
RELATIONS = ("came_before", "developed_into", "replaced_by", "refuted_by")
REVIEW = {"ai_draft": "AI draft", "checked_against_sources_by_ai": "AI draft, checked against the sources by an AI",
          "reviewed_by_person": "reviewed by a person"}
LAYMAN_MAX = 300
E = html.escape


# ---------- sources ----------
def bib():
    """key -> {author, title, year, doi, url, file} from site/references-*.bib and every project's references.bib."""
    out = {}
    files = sorted(glob.glob(os.path.join(ROOT, "site", "references-*.bib"))) + sorted(glob.glob(os.path.join(PROJECTS, "*", "references.bib")))
    for f in files:
        text = open(f, encoding="utf-8").read()
        for m in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,(.*?)\n\}", text, re.S):
            fields = {k.lower(): re.sub(r"\s+", " ", v).strip() for k, v in
                      re.findall(r"(\w+)\s*=\s*\{((?:[^{}]|\{[^{}]*\})*)\}", m.group(3))}
            fields = {k: v.replace("{", "").replace("}", "") for k, v in fields.items()}
            fields["file"] = os.path.relpath(f, ROOT)
            out.setdefault(m.group(2), fields)
    return out


def cite(entry):
    """'Mayer and Moreno (2003)' from a BibTeX entry."""
    who = entry.get("author") or entry.get("editor") or ""
    names = [n.split(",")[0].strip() for n in re.split(r"\s+and\s+", who) if n.strip()]
    others = "others" in names
    names = [n for n in names if n != "others"]
    if not names:
        s = entry.get("title", "?")
    elif others or len(names) > 3:
        s = names[0] + " et al."
    elif len(names) == 1:
        s = names[0]
    else:
        s = ", ".join(names[:-1]) + " and " + names[-1]
    return "%s (%s)" % (s, entry.get("year", "n.d."))


def link_of(entry):
    return ("https://doi.org/" + entry["doi"]) if entry.get("doi") else entry.get("url")


# ---------- load and check ----------
def load_tree():
    return yaml.safe_load(open(TREE, encoding="utf-8"))


def normalise(t):
    """Accept the spellings other projects already use, and name what is missing. Returns warnings; the topic stays in the tree.
    topic -> id, claim statement -> text, source checked -> read; a source may be a url without a .bib entry;
    a source that says what was read but gives no verdict gets 'not_stated'; a missing summary is the first sentence of the plain version."""
    warn = []
    if not isinstance(t, dict):
        return warn
    if not t.get("id") and t.get("topic"):
        t["id"] = t["topic"]
    if not t.get("summary") and t.get("layman"):
        t["summary"] = re.split(r"(?<=[.?!])\s", " ".join(str(t["layman"]).split()), maxsplit=1)[0]
        warn.append("no summary: the first sentence of the plain version is used")
    if len(t.get("broader") or []) > 2:
        warn.append("more than two broader topics (the model allows two)")
    n = 0
    for c in t.get("claims") or []:
        if not isinstance(c, dict):
            continue
        if not c.get("text") and c.get("statement"):
            c["text"] = c["statement"]
        for s in c.get("sources") or []:
            if not s.get("read") and s.get("checked"):
                s["read"] = s["checked"]
            if not s.get("verdict") and s.get("read"):
                s["verdict"] = "not_stated"; n += 1
    if n:
        warn.append("%d source checks say what was read but give no verdict (confirmed, adjusted, cannot_be_checked)" % n)
    return warn


def check_topic(t, project, fname, refs):
    """Errors of one topic file (a list of strings; empty when it is valid)."""
    err = []
    if not isinstance(t, dict):
        return ["not a mapping"]
    for k in ("id", "title", "from_project", "summary", "claims"):
        if not t.get(k):
            err.append("missing '%s'" % k)
    tid = str(t.get("id") or "")
    if tid and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", tid):
        err.append("id '%s' must be lower-case words joined by hyphens" % tid)
    if tid and fname != tid + ".yml":
        err.append("file must be named %s.yml" % tid)
    if t.get("from_project") and t["from_project"] != project:
        err.append("from_project '%s' is not the folder the file is in (%s)" % (t["from_project"], project))
    for g in t.get("grounds") or []:
        if not re.fullmatch(r"[a-z0-9-]+/[A-Za-z0-9-]+", str(g)):
            err.append("grounds '%s' must look like osos/D-026" % g)
    if t.get("layman"):
        n = len(str(t["layman"]).split())
        if n > LAYMAN_MAX:
            err.append("layman version has %d words (limit %d)" % (n, LAYMAN_MAX))
    for k, v in (t.get("review") or {}).items():
        if v not in REVIEW:
            err.append("review.%s '%s' is not one of %s" % (k, v, ", ".join(REVIEW)))
        if v == "reviewed_by_person" and not t.get("reviewed_by_person"):
            err.append("review.%s says reviewed_by_person but reviewed_by_person is empty" % k)
    seen = set()
    for c in t.get("claims") or []:
        cid = (c or {}).get("id") or "?"
        if cid in seen:
            err.append("claim id %s used twice" % cid)
        seen.add(cid)
        if not (c or {}).get("text"):
            err.append("claim %s has no text" % cid)
        srcs = (c or {}).get("sources") or []
        if not srcs:
            err.append("claim %s names no source" % cid)
        for s in srcs:
            if s.get("verdict") not in VERDICTS + ("not_stated",):
                err.append("claim %s: verdict '%s' is not one of %s" % (cid, s.get("verdict"), ", ".join(VERDICTS)))
            if not s.get("read") and s.get("verdict") != "cannot_be_checked":
                err.append("claim %s: 'read' must say what was read" % cid)
            if s.get("verdict") == "adjusted" and not s.get("corrected"):
                err.append("claim %s: an adjusted source needs 'corrected'" % cid)
            if not (s.get("key") in refs or s.get("ref") or s.get("url")):
                err.append("claim %s: a source needs a 'key' from a .bib file, or a 'url' or 'ref'" % cid)
        if srcs and all(s.get("verdict") == "cannot_be_checked" for s in srcs):
            err.append("claim %s rests only on sources that cannot be checked; move it to not_checked" % cid)
    for n in t.get("not_checked") or []:
        if n.get("key") and n["key"] not in refs:
            err.append("not_checked key '%s' is in no .bib file" % n["key"])
    for l in t.get("needs") or []:
        if not l.get("topic"):
            err.append("a needs link has no topic")
        err += _decided(l, "needs %s" % l.get("topic"))
    for l in t.get("history") or []:
        if l.get("relation") not in RELATIONS:
            err.append("history relation '%s' is not one of %s" % (l.get("relation"), ", ".join(RELATIONS)))
        if l.get("source") and l["source"] not in refs:
            err.append("history source '%s' is in no .bib file" % l["source"])
        err += _decided(l, "history link")
    return err


def _decided(l, what):
    err = []
    if l.get("status") not in STATUSES:
        err.append("%s: status '%s' is not one of %s" % (what, l.get("status"), ", ".join(STATUSES)))
    if not l.get("proposed_by"):
        err.append("%s: proposed_by is missing" % what)
    if l.get("status") in ("accepted", "rejected") and not (l.get("decided_by") and l.get("decided_reason")):
        err.append("%s: %s needs decided_by and decided_reason" % (what, l.get("status")))
    return err


def collect():
    """(topics, errors, tree): valid topics by id, errors as (file, message), and tree.yml."""
    refs = bib()
    tree = load_tree()
    topics, errors, warnings = {}, [], []
    for f in sorted(glob.glob(os.path.join(PROJECTS, "*", "research", "*.yml"))):
        project = os.path.basename(os.path.dirname(os.path.dirname(f)))
        rel = os.path.relpath(f, ROOT)
        try:
            t = yaml.safe_load(open(f, encoding="utf-8"))
        except yaml.YAMLError as e:
            errors.append((rel, "not valid YAML: %s" % str(e).splitlines()[0]))
            continue
        warnings += [(rel, m) for m in normalise(t)]
        errs = check_topic(t, project, os.path.basename(f), refs)
        if not errs and t["id"] in topics:
            errs = ["id '%s' is already used by %s" % (t["id"], topics[t["id"]]["_file"])]
        if errs:
            errors += [(rel, m) for m in errs]
            continue
        t["_file"] = rel
        topics[t["id"]] = t
    # links must point at a topic of the tree or at a planned topic of the branch list
    known = set(topics) | {b["id"] for b in tree.get("branch") or []}
    for t in list(topics.values()):
        bad = [l["topic"] for l in t.get("needs") or [] if l["topic"] not in known]
        if bad:
            errors.append((t["_file"], "needs a topic that is neither written nor planned in tree.yml: %s" % ", ".join(bad)))
            del topics[t["id"]]
    for b in tree.get("branch") or []:
        if bool(b.get("written")) != (b["id"] in topics):
            errors.append((os.path.relpath(TREE, ROOT), "branch topic '%s': written is %s but a valid topic file %s" %
                           (b["id"], bool(b.get("written")), "exists" if b["id"] in topics else "does not exist")))
    tree["_warnings"] = [(f, m) for f, m in warnings if any(t["_file"] == f for t in topics.values())]
    return topics, errors, tree, refs


def tree_json(topics, errors, tree, refs):
    def src(s):
        e = refs.get(s.get("key") or "", {})
        return {"key": s.get("key"), "ref": s.get("ref") or (cite(e) + ". " + e.get("title", "") if e else None),
                "url": link_of(e) if e else s.get("url"), "verdict": s["verdict"], "read": s.get("read"), "corrected": s.get("corrected")}
    out_topics, pre, hist = [], [], []
    for t in topics.values():
        out_topics.append({
            "id": t["id"], "title": t["title"], "from_project": t["from_project"], "field": t.get("field"),
            "broader": t.get("broader") or [], "grounds": t.get("grounds") or [], "summary": t["summary"],
            "page": "/en/tree/%s/" % t["id"], "wiki": t.get("wiki"), "file": t["_file"],
            "versions": [v for v in ("layman", "expert") if t.get(v)], "review": t.get("review") or {},
            "reviewed_by_person": t.get("reviewed_by_person"), "made_by": t.get("made_by"), "date": t.get("date"),
            "claims": [{"id": c["id"], "text": c["text"], "effect": c.get("effect"), "limits": c.get("limits"),
                        "sources": [src(s) for s in c["sources"]]} for c in t["claims"]],
        })
        for l in t.get("needs") or []:
            pre.append({"from": t["id"], "needs": l["topic"], "status": l["status"], "proposed_by": l["proposed_by"],
                        "reason": l.get("reason"), "decided_by": l.get("decided_by"), "decided_reason": l.get("decided_reason"),
                        "target_written": l["topic"] in topics})
        for l in t.get("history") or []:
            hist.append(dict({k: l.get(k) for k in ("relation", "from_idea", "to_idea", "status", "proposed_by", "source", "reason",
                                                    "decided_by", "decided_reason")}, topic=t["id"]))
    planned = [b for b in tree.get("branch") or [] if b["id"] not in topics]
    return {"about": f"The {brand.EN} knowledge tree: research topics contributed by projects (site/projects/*/research/*.yml). AI drafts unless a topic says reviewed_by_person.",
            "live": bool(tree.get("live")), "model": {k: v for k, v in (tree.get("model") or {}).items()}, "warnings": [{"file": f, "warning": m} for f, m in tree.get("_warnings") or []], "topics": out_topics,
            "links": {"prerequisite": pre, "historical": hist}, "planned": planned,
            "skipped": [{"file": f, "error": m} for f, m in errors]}


# ---------- pages ----------
STYLE = ("<style>.tclaims li{margin:.9rem 0}.tsrc{display:block;font-size:.86rem;color:var(--mute);margin-top:.25rem;overflow-wrap:anywhere}"
         ".tv{font-weight:600}.tree-list li{margin:.6rem 0}.tree-list small{display:block;color:var(--mute);overflow-wrap:anywhere}"
         ".tmodel dt{font-weight:600;margin-top:.5rem}.tmodel dd{margin:0 0 0 1rem;font-size:.92rem}#reading{overflow-wrap:break-word}</style>")


def blocks(text):
    """Paragraphs and '- ' lists of a plain text field -> HTML."""
    out = []
    for part in re.split(r"\n\s*\n", str(text).strip()):
        lines = [l.strip() for l in part.strip().splitlines() if l.strip()]
        if lines and all(l.startswith("- ") for l in lines):
            out.append("<ul>" + "".join("<li>%s</li>" % E(l[2:]) for l in lines) + "</ul>")
        elif lines:
            out.append("<p>%s</p>" % E(" ".join(lines)))
    return "".join(out)


def record_href(ref):
    proj, rid = ref.split("/", 1)
    if re.fullmatch(r"[A-Z]-\d+", rid):
        return "/en/records/%s/%s/" % (proj, rid)
    return None


def ul(items):
    """a list of sentences; an entry may also be {text, sources}: the sentence is shown (its sources are in the topic file)"""
    return "<ul>" + "".join("<li>%s</li>" % E(i["text"] if isinstance(i, dict) else i) for i in items) + "</ul>" if items else ""


def topic_title(tid, topics, tree):
    if tid in topics:
        return topics[tid]["title"]
    for b in tree.get("branch") or []:
        if b["id"] == tid:
            return b["title"]
    return tid


def layman_html(t, base):
    note = REVIEW.get((t.get("review") or {}).get("layman"), "AI draft")
    return ('<div class="ver" data-diff="plain" data-len="full" data-tree="1"><p class="vcap">Plain version · %s</p><div>%s'
            '<p class="testnote">Written by %s on %s%s. Where each sentence comes from, how sure it is and what is not known: '
            '<a href="%s?reading=expert">the expert version of this page</a>.</p></div></div>'
            % (E(note), blocks(t["layman"]), E(t.get("made_by") or "an AI"), E(str(t.get("date") or "")),
               "; reviewed by " + E(str(t["reviewed_by_person"])) if t.get("reviewed_by_person") else "; no person has checked it yet", base))


def expert_html(t, topics, tree, refs):
    h = ['<div class="ver" data-diff="expert" data-len="full" data-tree="1" hidden><p class="vcap">Expert version · claims with checked sources</p><div>']
    who = "reviewed by " + str(t["reviewed_by_person"]) if t.get("reviewed_by_person") else "no person has checked this page yet"
    h.append('<p class="testnote">%s (%s, %s). Each source was opened and compared with the claim; the verdict and what was read stand under every claim. '
             'Full texts were not read unless a claim says so; %s.</p>'
             % (E(REVIEW.get((t.get("review") or {}).get("expert"), "AI draft")), E(t.get("made_by") or "AI"), E(str(t.get("date") or "")), E(who)))
    if t.get("expert"):
        h.append(blocks(t["expert"]))
    h.append('<h3>Claims</h3><ol class="tclaims">')
    used = []
    for c in t["claims"]:
        h.append('<li id="%s-%s">%s' % (E(t["id"]), E(c["id"]), E(c["text"])))
        for s in c["sources"]:
            e = refs.get(s.get("key") or "")
            if e and s["key"] not in used:
                used.append(s["key"])
            name = '<a href="%s" rel="noopener">%s</a>' % (E(link_of(e) or "#"), E(cite(e))) if e else \
                ('<a href="%s" rel="noopener">%s</a>' % (E(s["url"]), E(s.get("ref") or s.get("key") or s["url"])) if s.get("url") else E(s.get("ref") or s.get("key") or ""))
            line = 'Source: %s · Check: <span class="tv">%s</span> · Read: %s' % (name, VERDICT_LABEL[s["verdict"]], E(s.get("read") or "nothing"))
            if s.get("corrected"):
                line += " · Adjusted: " + E(s["corrected"])
            h.append('<span class="tsrc">%s</span>' % line)
        if c.get("effect"):
            h.append('<span class="tsrc">Effect size: %s</span>' % E(c["effect"]))
        if c.get("limits"):
            h.append('<span class="tsrc">Limits: %s</span>' % E(c["limits"]))
        h.append("</li>")
    h.append("</ol>")
    if t.get("limits"):
        h.append("<h3>Limits</h3>" + ul(t["limits"]))
    if t.get("disputes"):
        h.append("<h3>Disputes</h3>" + ul(t["disputes"]))
    if t.get("not_checked"):
        h.append("<h3>Not checked, so not used</h3><ul>")
        for n in t["not_checked"]:
            e = refs.get(n.get("key") or "")
            name = '<a href="%s" rel="noopener">%s</a>, %s' % (E(link_of(e) or "#"), E(cite(e)), E(e.get("title", ""))) if e else E(n.get("ref") or "")
            h.append("<li>%s: %s</li>" % (name, E(n.get("why") or "")))
        h.append("</ul>")
    if t.get("grounds"):
        h.append("<h3>What here rests on this</h3><ul>")
        for g in t["grounds"]:
            href = record_href(g)
            h.append("<li>%s</li>" % ('<a href="%s">%s</a>' % (href, E(g)) if href else E(g)))
        h.append("</ul>")
    links = (t.get("needs") or []), (t.get("history") or [])
    if links[0] or links[1]:
        h.append("<h3>Links to other topics</h3><ul>")
        for l in links[0]:
            tt = topic_title(l["topic"], topics, tree)
            name = '<a href="/en/tree/%s/">%s</a>' % (E(l["topic"]), E(tt)) if l["topic"] in topics else E(tt) + " (planned, not written)"
            h.append('<li>Read first: %s<span class="tsrc">%s by %s. %s</span></li>' % (name, E(l["status"].capitalize()), E(l["proposed_by"]), E(l.get("decided_reason") or l.get("reason") or "")))
        for l in links[1]:
            h.append('<li>History: %s → %s (%s)<span class="tsrc">%s by %s. %s</span></li>'
                     % (E(l.get("from_idea") or ""), E(l.get("to_idea") or ""), E(l["relation"].replace("_", " ")), E(l["status"].capitalize()), E(l["proposed_by"]), E(l.get("reason") or "")))
        h.append("</ul>")
    if used:
        h.append('<h3>Sources</h3><ol class="refs">')
        for k in used:
            e = refs[k]
            where = e.get("journal") or e.get("booktitle") or e.get("publisher") or ""
            h.append('<li>%s. %s. <i>%s</i>. <a href="%s" rel="noopener">%s</a></li>' % (E(cite(e)), E(e.get("title", "")), E(where), E(link_of(e) or "#"), E(e.get("doi") or link_of(e) or "")))
        h.append("</ol>")
    h.append('<p class="testnote">Data of this page: <code>%s</code>. Found an error? <a href="/en/contribute/">See how to take part</a>.</p>' % E(t["_file"]))
    h.append("</div></div>")
    return "".join(h)


def claims_only_html(t, topics, tree, refs):
    """A topic without the two versions: its summary and claims as the one text of the page."""
    return expert_html(t, topics, tree, refs).replace(' data-diff="expert" data-len="full" data-tree="1" hidden>', ' data-diff="plain" data-len="full" data-tree="1">', 1) \
        .replace("Expert version · claims with checked sources", "Claims with checked sources (no plain version yet)", 1)


class Shell:
    """Head and tail of a built wiki page: the same top bar, styles, reading script and footer."""
    def __init__(self, dist):
        cands = [os.path.join(dist, "en", "wiki-science", "index.html")] + sorted(glob.glob(os.path.join(dist, "en", "wiki-*", "index.html")))
        src = next((c for c in cands if os.path.exists(c)), None)
        if not src:
            raise SystemExit("tree: no built wiki page to take the page shell from")
        s = open(src, encoding="utf-8").read()
        a, b = s.index("<main"), s.index("</main>")
        self.head, self.tail = s[:a], s[b:]
        m = re.search(r'<button class="btn" id="reading-btn".*?</button>', s, re.S)
        self.button = m.group(0) if m else ""
        self.head = re.sub(r'<link rel="alternate" hreflang="[^"]*" href="[^"]*">', "", self.head)
        self.head = re.sub(r'(<nav[^>]*id="sitenav"[^>]*>.*?)<a ([^>]*) aria-current="true">', r"\1<a \2>", self.head, flags=re.S)

    def page(self, path, title, desc, main):
        h = re.sub(r"<title>.*?</title>", lambda m: f"<title>{E(title)} · {E(brand.EN)}</title>", self.head, count=1, flags=re.S)
        h = re.sub(r'<meta name="description" content="[^"]*">', lambda m: '<meta name="description" content="%s">' % E(desc[:160]), h, count=1)
        h = re.sub(r'<link rel="canonical" href="[^"]*">', lambda m: '<link rel="canonical" href="https://ososcience.duckdns.org%s">' % path, h, count=1)
        return h + main + self.tail


def panel(have):
    names = {"plain": ("Plain", "everyday words, one example"), "standard": ("Standard", "Wikipedia lead"), "expert": ("Expert", "claims with checked sources")}
    return ('<div class="panel" id="reading-panel" hidden role="group" aria-label="Reading"><fieldset><legend>Difficulty</legend>%s</fieldset>'
            '<a class="reset" href="#" id="reading-reset">Reset to plain</a></div>'
            % "".join('<label><input type="radio" name="diff" value="%s"%s> %s <small>· %s</small></label>' % (d, " checked" if d == "plain" else "", names[d][0], names[d][1]) for d in have))


def wiki_standard(dist, slug):
    """The Wikipedia lead of a built wiki page (its 'standard' version, full length), or ''."""
    f = os.path.join(dist, "en", slug, "index.html")
    if not os.path.exists(f):
        return ""
    s = open(f, encoding="utf-8").read()
    m = re.search(r'<div class="ver" data-diff="standard" data-len="full"[^>]*>.*?(?=<div class="ver" |<section>|</article>)', s, re.S)
    return m.group(0) if m else ""


def topic_main(t, topics, tree, refs, dist):
    base = "/en/tree/%s/" % t["id"]
    two = bool(t.get("layman"))
    std = wiki_standard(dist, t["wiki"]) if (t.get("wiki") and two) else ""
    have = (["plain"] + (["standard"] if std else []) + ["expert"]) if two else ["plain"]
    vers = (layman_html(t, base) + std + expert_html(t, topics, tree, refs)) if two else claims_only_html(t, topics, tree, refs)
    crumbs = '<nav class="crumbs" aria-label="Path"><a href="/en/">Home</a> › <a href="/en/tree/">Knowledge tree</a> › <span aria-current="page">%s</span></nav>' % E(t["title"])
    bar = ('<div class="pagebar">%s%s</div><div class="notice" id="reading-notice" hidden role="status" aria-live="polite"></div>' % (self_button(), panel(have))) if two else ""
    wiki = ' · extends the wiki page <a href="/en/%s/">%s</a>' % (E(t["wiki"]), E(t["wiki"])) if t.get("wiki") else ""
    return ('<main id="main" data-tree-topic="%s">%s<p class="kind">Research topic · from the project <a href="/en/projects/%s/">%s</a>%s</p>%s<h1>%s</h1>%s'
            '<article id="reading" data-have="%s" data-hasshort="0"><div><p><strong>%s</strong></p></div>%s</article>'
            '<noscript><style>.ver[hidden]{display:block!important}</style></noscript>'
            '<footer class="prov"><p>%s · %s · <a href="/en/tree/">all topics of the knowledge tree</a></p></footer>'
            % (E(t["id"]), STYLE, E(t["from_project"]), E(t["from_project"]), wiki, crumbs, E(t["title"]), bar, ",".join(have), E(t["summary"]), vers,
               E(t.get("made_by") or "AI"), "reviewed by " + E(str(t["reviewed_by_person"])) if t.get("reviewed_by_person") else "not yet reviewed by a person"))


_BUTTON = [""]


def self_button():
    return _BUTTON[0]


def index_main(topics, errors, tree, refs):
    h = ['<main id="main">', STYLE, '<p class="kind">Knowledge tree · preview</p>' if not tree.get("live") else '<p class="kind">Knowledge tree</p>',
         '<nav class="crumbs" aria-label="Path"><a href="/en/">Home</a> › <a href="/en/projects/%s/">Knowledge tree: education science and open science</a> › <span aria-current="page">Topics and data model</span></nav>' % HOME,
         "<h1>Knowledge tree: topics and data model</h1>",
         f'<article id="reading" data-have="" data-hasshort="0"><p><strong>The research that {E(brand.EN)} decisions rest on, one topic at a time: each topic has a plain and an expert version, '
         'and every claim names a source that was opened and checked.</strong> Any project can add a topic.</p>'
         '<p class="testnote">AI draft (claude-fable-5-2), not yet reviewed by a person. The data is in Git: <code>site/projects/*/research/*.yml</code>, collected into <a href="/api/tree.json">api/tree.json</a>.</p>']
    by_proj = {}
    for t in topics.values():
        by_proj.setdefault(t["from_project"], []).append(t)
    h.append("<h2>Topics written (%d)</h2>" % len(topics))
    for proj in sorted(by_proj, key=lambda p: (p != HOME, p)):
        h.append('<h3>From the project %s</h3><ul class="tree-list">' % E(proj))
        for t in by_proj[proj]:
            n = len(t["claims"]); v = {}
            for c in t["claims"]:
                for s in c["sources"]:
                    v[s["verdict"]] = v.get(s["verdict"], 0) + 1
            vs = ", ".join("%d %s" % (v[k], VERDICT_LABEL[k]) for k in VERDICTS + ("not_stated",) if v.get(k))
            ver = "plain and expert version" if t.get("layman") else "claims only, no plain version yet"
            gr = (" · grounds " + ", ".join(t["grounds"])) if t.get("grounds") else ""
            br = (" · broader: " + ", ".join(topic_title(b, topics, tree) for b in t["broader"])) if t.get("broader") else ""
            h.append('<li><a href="/en/tree/%s/">%s</a><small>%s</small><small>%s · %d claims; source checks: %s%s%s</small></li>'
                     % (E(t["id"]), E(t["title"]), E(t["summary"]), ver, n, E(vs), E(br), E(gr)))
        h.append("</ul>")
    planned = [b for b in tree.get("branch") or [] if b["id"] not in topics]
    h.append(f'<h2>Planned in this branch, not written ({len(planned)})</h2><p>The short list of what the {E(brand.EN)} videos and the platform rest on. Nothing more is written before two real readers have read the samples.</p><ul class="tree-list">')
    for b in planned:
        name = '<a href="/en/%s/">%s</a>' % (E(b["page"]), E(b["title"])) if b.get("page") else E(b["title"])
        src = "; ".join(cite(refs[k]) for k in b.get("sources_in_hand") or [] if k in refs)
        h.append("<li>%s<small>broader: %s%s%s</small></li>" % (name, E(", ".join(topic_title(x, topics, tree) for x in b.get("broader") or [])),
                                                              E(" · checked source in hand: " + src) if src else "", E(" · " + b["note"]) if b.get("note") else ""))
    h.append("</ul>")
    pre = [(t, l) for t in topics.values() for l in t.get("needs") or []]
    his = [(t, l) for t in topics.values() for l in t.get("history") or []]
    h.append('<h2>Links (%d)</h2><p>"Read first" links and links between ideas over time. Each is proposed, then accepted or rejected by a person with a reason; rejected links stay visible.</p><ul class="tree-list">' % (len(pre) + len(his)))
    for t, l in pre:
        h.append("<li>To understand <b>%s</b> you need <b>%s</b><small>%s by %s. %s</small></li>"
                 % (E(t["title"]), E(topic_title(l["topic"], topics, tree)), E(l["status"].capitalize()), E(l["proposed_by"]), E(l.get("decided_reason") or l.get("reason") or "")))
    for t, l in his:
        h.append("<li>%s <b>%s</b> %s<small>%s by %s. %s</small></li>"
                 % (E(l.get("from_idea") or ""), E(l["relation"].replace("_", " ")), E(l.get("to_idea") or ""), E(l["status"].capitalize()), E(l["proposed_by"]), E(l.get("reason") or "")))
    h.append("</ul>")
    h.append("<h2>How a project adds a topic</h2><p>%s</p>" % E(" ".join(str(tree.get("how_a_project_adds_a_topic") or "").split())))
    m = tree.get("model") or {}
    h.append('<h2>Data model</h2><p>%s</p>' % E(m.get("note") or ""))
    def dl(title, d):
        return "<h3>%s</h3><dl class=\"tmodel\">%s</dl>" % (E(title), "".join("<dt><code>%s</code></dt><dd>%s</dd>" % (E(k), E(str(v))) for k, v in d.items()))
    tp = m.get("topic") or {}
    h.append(dl("Topic: required fields", tp.get("required") or {}) + dl("Topic: optional fields", tp.get("optional") or {}))
    for key, title in (("claim", "Claim"), ("source", "Source of a claim"), ("prerequisite_link", "Prerequisite link (needs)"), ("historical_link", "Historical link (history)")):
        h.append(dl(title, m.get(key) or {}))
    h.append("<p>Statuses of a link: %s. Verdicts of a source check: %s.</p>" % (E(", ".join(m.get("statuses") or [])), E(", ".join(VERDICT_LABEL[v] for v in VERDICTS))))
    we = topics.get("cognitive-load")
    if we:
        c = we["claims"][2] if len(we["claims"]) > 2 else we["claims"][0]
        h.append('<h3>Worked example</h3><p>The topic <a href="/en/tree/cognitive-load/?reading=expert">Cognitive load</a> (file <code>%s</code>). One of its claims, as stored:</p><pre style="white-space:pre-wrap;font-size:.82rem">%s</pre>'
                 % (E(we["_file"]), E(yaml.safe_dump({"id": c["id"], "text": c["text"], "sources": c["sources"], "limits": c.get("limits")}, sort_keys=False, allow_unicode=True, width=70))))
        if we.get("needs"):
            h.append('<p>Its prerequisite link, as stored:</p><pre style="white-space:pre-wrap;font-size:.82rem">%s</pre>' % E(yaml.safe_dump(we["needs"][0], sort_keys=False, allow_unicode=True, width=70)))
    if tree.get("_warnings"):
        h.append("<h2>Topics that do not follow the model yet (%d notes)</h2><ul>%s</ul>" % (len(tree["_warnings"]), "".join("<li><code>%s</code>: %s</li>" % (E(f), E(msg)) for f, msg in tree["_warnings"])))
    if errors:
        h.append("<h2>Files left out (%d)</h2><ul>%s</ul>" % (len(errors), "".join("<li><code>%s</code>: %s</li>" % (E(f), E(msg)) for f, msg in errors)))
    h.append("</article>")
    return "".join(h)


def put(dist, path, text):
    d = os.path.join(dist, path.strip("/"))
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(text)


def in_place(dist, t, topics, tree, refs):
    """live: true only. Put the two versions on the topic's existing wiki page; its Wikipedia lead stays as 'standard'."""
    f = os.path.join(dist, "en", t["wiki"], "index.html")
    if not os.path.exists(f):
        return False
    s = open(f, encoding="utf-8").read()
    a = s.find('<article id="reading"')
    b = s.find("</article>", a)
    if a < 0 or b < 0:
        return False
    open_end = s.index(">", a) + 1
    inner = s[open_end:b]
    parts = re.split(r'(?=<div class="ver" )', inner)
    lead = parts[0]
    tail = ""
    keep = []
    for p in parts[1:]:
        cut = p.find("<section>")
        if cut >= 0:
            p, tail = p[:cut], p[cut:]
        if 'data-diff="standard"' in p[:80]:
            keep.append(p)
    base = "/en/%s/" % t["wiki"]
    new = (STYLE if "tclaims" not in lead else "") + lead + layman_html(t, base) + "".join(keep) + expert_html(t, topics, tree, refs)
    s = s[:open_end] + new + s[b:]   # the page's own reference list (tail) is replaced by the sources of the expert version
    s = s.replace("· Wikipedia lead and links</small>", "· claims with checked sources</small>").replace("· AI plain version</small>", "· everyday words, one example</small>")
    open(f, "w", encoding="utf-8").write(s)
    return True


def build(dist):
    topics, errors, tree, refs = collect()
    os.makedirs(os.path.join(dist, "api"), exist_ok=True)
    json.dump(tree_json(topics, errors, tree, refs), open(os.path.join(dist, "api", "tree.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    shell = Shell(dist)
    _BUTTON[0] = shell.button
    put(dist, "/en/tree/", shell.page("/en/tree/", "Knowledge tree: topics and data model", f"Research topics behind {brand.EN} decisions, each in a plain and an expert version with checked sources.", index_main(topics, errors, tree, refs)))
    for t in topics.values():
        put(dist, "/en/tree/%s/" % t["id"], shell.page("/en/tree/%s/" % t["id"], t["title"], t["summary"], topic_main(t, topics, tree, refs, dist)))
    n = 0
    if tree.get("live"):
        n = sum(1 for t in topics.values() if t.get("wiki") and t.get("layman") and in_place(dist, t, topics, tree, refs))
    for f, m in errors:
        print("tree: LEFT OUT %s: %s" % (f, m), file=sys.stderr)
    print("tree: %d topics from %d projects, %d left out, %d wiki pages extended (live: %s)"
          % (len(topics), len({t["from_project"] for t in topics.values()}), len({f for f, _ in errors}), n, bool(tree.get("live"))))


def main():
    a = sys.argv[1:]
    if a[:1] == ["check"]:
        topics, errors, tree, refs = collect()
        for f, m in errors:
            print("ERROR %s: %s" % (f, m))
        for f, m in tree.get("_warnings") or []:
            print("warning %s: %s" % (f, m))
        print("tree: %d topics in the tree, %d errors, %d warnings" % (len(topics), len(errors), len(tree.get("_warnings") or [])))
        sys.exit(1 if errors else 0)
    if a[:1] == ["build"] and len(a) == 2:
        return build(a[1])
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
