#!/usr/bin/env python3
"""Field pages and record pages for invited guests (docs/PLAN-2026-12-11-CHIP-IN.md items 2-4; DESIGN.md 4b). AI draft.

    python3 tools/field.py build DIST      write DIST/en/field/index.html, DIST/en/field/<topic>/..., DIST/en/record/<scope>-<id>/index.html,
                                           copy shell/chipin.js and chipin.css to DIST/en/_app/
    python3 tools/field.py report          print what would be built, and which dropped explorations are hidden for lack of a reason

Everything comes from site/map/graph.yml (topics, `about` links, explorations with `because`), site/decisions.md and site/explorations.md
(the sentences) and site/messages/records/*.yml (approved replies). No field, record or person is named in code.
A field page has three lists (Decided, Still open, Tried and dropped), three rows each, then "All N" (a page of its own, at most 10 rows).
Technical records, platform issues and anything dropped without a reason on file are not shown. Plain titles, no ids in visible text.
Nothing here is published by itself: tools/promote_staging.sh leaves these pages out unless site/chipin.yml says `live: true`.
"""
if __package__:
    from . import brand
else:
    import brand
import html, json, os, re, shutil, subprocess, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
e = html.escape
SHOW_KINDS = ("question", "problem", "idea", "decision", "exploration")
ROWS_FIRST = 3
ROWS_MAX = 10
PROFILE_FILE = "data/profile.yml"       # {pseudonym: "..."}: made once by `tools/chipin.py profile-init`, never a real name
# profile groups, derived from kind / audience / status (nothing is listed by hand): (key, heading, test(record) or None for goals/explorations)
PROFILE_GROUPS = [
    ("vision", "Vision"),
    ("core", "Core ideas"),
    ("problems", "Problems"),
    ("impl", "Implementation ideas"),
    ("dropped", "Tried and dropped"),
]
LISTS = [("decided", "Decided"), ("open", "Still open"), ("dropped", "Tried and dropped")]
KIND_LABEL = {"question": "Question", "problem": "Problem", "idea": "Idea", "decision": "Decision", "exploration": "Tried"}


def load(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return yaml.safe_load(f)


def slug_of(scope, rid):
    return "%s-%s" % (scope, rid.lower())


def sentence_clean(s, title_of):
    """markdown to plain words: links keep their text, a link that is only an id gets that record's title, ids and 'Not recorded' go"""
    def link(m):
        t = m.group(1)
        if re.fullmatch(r"[A-Z]-\d+", t):
            return title_of.get(t, "") and '"%s"' % title_of[t] or ""
        return t
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", link, s)
    s = re.sub(r"`[^`]*`", "", s)
    s = re.sub(r"\s*\([^()]*\b(?:commits?|prompt)\b[^()]*\)", "", s)
    s = re.sub(r"\b[0-9a-f]{7,}\b", "", s)
    s = re.sub(r"\*\*", "", s)
    s = re.sub(r"\b[A-Z]-\d{2,4}(/C\d+)?\b", "", s)
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+(?=[A-Z\"“])", s)]
    parts = [p for p in parts if p and "Not recorded" not in p and "not recorded" not in p]
    return re.sub(r"\s+", " ", " ".join(parts)).replace(" ,", ",").replace("( ", "(").replace(" )", ")").replace("()", "").strip()


def shorten(s, n=2, limit=320):
    """the first n sentences, at most limit characters"""
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\"“])", s)
    out = ""
    for p in parts[:n]:
        if out and len(out) + len(p) > limit:
            break
        out = (out + " " + p).strip()
    return out


def parse_sections():
    """{(kind letter+number): {sentence, fields:{label: text}, options:[...]}} from decisions.md and explorations.md"""
    out = {}
    for fn in ("site/decisions.md", "site/explorations.md"):
        try:
            txt = open(os.path.join(ROOT, fn), encoding="utf-8").read()
        except OSError:
            continue
        for sec in re.split(r"\n(?=#{3} [A-Z]-\d+)", txt)[1:]:
            m = re.match(r"### ([A-Z]-\d+)", sec)
            if not m:
                continue
            lines = sec.split("\n")
            d = {"sentence": "", "fields": {}, "options": []}
            for i, l in enumerate(lines):
                mm = re.match(r"`[\w-]+/[A-Z]-\d+` · (?:audience: \w+ · )?(?:outcome: \*\*[\w-]+\*\* · )?(.*)", l)
                if mm and not d["sentence"]:
                    d["sentence"] = mm.group(1)
                b = re.match(r"- \*\*([^:*]+):\*\* ?(.*)", l)
                if b:
                    d["fields"][b.group(1).strip()] = b.group(2)
                    if b.group(1).strip() == "Options considered":
                        for l2 in lines[i + 1:]:
                            if re.match(r"\s{2,}- ", l2):
                                d["options"].append(l2.strip()[2:])
                            else:
                                break
            out.setdefault(m.group(1), d)
    return out


def version_tag():
    try:
        return subprocess.run(["git", "-C", ROOT, "log", "-1", "--format=%h", "--", "site/decisions.md", "site/map/graph.yml"], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


class Model:
    def __init__(self):
        g = load("site/map/graph.yml")
        self.topics = {t["id"]: t for t in g.get("topics") or []}
        self.recs = {}
        for r in (g.get("records") or []) + (g.get("explorations") or []):
            k = "%s/%s" % (r["scope"], r["id"])
            r = dict(r)
            r.setdefault("kind", "exploration")
            self.recs[k] = r
        self.title_of = {r["id"]: r["title"] for r in self.recs.values() if r["scope"] == "osos"}
        self.about = {}
        self.rel = []
        for l in g.get("links") or []:
            if l["type"] == "about" and str(l["to"]).startswith("topic/") and l["from"] in self.recs:
                self.about.setdefault(l["from"], []).append(l["to"][6:])
        self.goals = g.get("goals") or []
        self.sections = parse_sections()
        self.explo_of = {}                                  # record -> explorations that tested it or led to it
        for k, r in self.recs.items():
            if r["kind"] == "exploration":
                for t in (r.get("tested") or []) + (r.get("led_to") or []):
                    self.explo_of.setdefault(t, []).append(k)
        self.hidden_no_reason = []

    def narrower(self, tid):
        """tid and every topic below it"""
        seen, todo = set(), [tid]
        while todo:
            x = todo.pop()
            if x in seen:
                continue
            seen.add(x)
            todo += [t for t, v in self.topics.items() if x in (v.get("broader") or [])]
        return seen

    def visible(self, k):
        r = self.recs[k]
        return r["kind"] in SHOW_KINDS and r.get("audience") in ("general", "feature")

    def list_of(self, k):
        """which of the three lists a record belongs to, or None"""
        r = self.recs[k]
        if not self.visible(k):
            return None
        if r["kind"] == "exploration":
            if r.get("outcome") == "dropped":
                if not r.get("because"):
                    if k not in self.hidden_no_reason:
                        self.hidden_no_reason.append(k)
                    return None
                return "dropped"
            return "open" if r.get("outcome") == "in-progress" else None
        if r["kind"] == "decision":
            return "decided"
        if r["kind"] == "question":
            return "decided" if r.get("status") == "answered" else "open"
        return "open" if r.get("status") not in ("resolved",) else "decided"

    def field(self, tid):
        """{'decided': [keys], 'open': [...], 'dropped': [...]} for a field and its narrower topics"""
        ts = self.narrower(tid)
        out = {n: [] for n, _ in LISTS}
        for k in self.recs:
            if any(t in ts for t in self.about.get(k, [])):
                n = self.list_of(k)
                if n:
                    out[n].append(k)
        return out

    def title(self, k):
        r = self.recs[k]
        return r["title"]

    def row_text(self, k):
        r = self.recs[k]
        if self.list_of(k) == "dropped":
            return "%s: tried and dropped, because %s" % (r["title"], r["because"].rstrip("."))
        return r["title"]

    def first_field(self, k):
        """the narrowest-listed topic of a record that is a field page (>= 2 visible records), for the back link"""
        for t in self.about.get(k, []):
            if t in self.fields():
                return t
        return None

    _fields = None

    def fields(self):
        """topic id -> visible record count, for topics that make a field page (at least two records)"""
        if self._fields is None:
            self._fields = {}
            for t in self.topics:
                c = sum(len(v) for v in self.field(t).values())
                if c >= 2:
                    self._fields[t] = c
        return self._fields


def profile_name():
    """the author's pseudonym from data/profile.yml, or None"""
    try:
        return (load(PROFILE_FILE) or {}).get("pseudonym") or None
    except OSError:
        return None


def profile_slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def profile_group(m, k):
    """which profile group a record belongs to, from its kind, audience and status; None = not shown"""
    r = m.recs[k]
    if r["kind"] == "exploration":
        return "dropped" if m.list_of(k) == "dropped" else None
    if not m.visible(k):
        return None
    if r["kind"] in ("problem", "issue", "question"):
        return "problems" if r.get("status") == "open" else None
    if r["kind"] in ("idea", "decision"):
        return "impl" if r.get("audience") == "feature" else "core"
    return None


def profile_lists(m):
    """{group: [row keys]}; vision rows are goals, keyed 'goal/<id>'"""
    out = {n: [] for n, _ in PROFILE_GROUPS}
    out["vision"] = ["goal/" + g["id"] for g in m.goals]
    for k in m.recs:
        n = profile_group(m, k)
        if n:
            out[n].append(k)
    return out


def replies_for(slug):
    p = os.path.join(ROOT, "site/messages/records", slug + ".yml")
    try:
        return yaml.safe_load(open(p, encoding="utf-8")) or []
    except OSError:
        return []


HEAD = """<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>%(title)s · %(brand)s</title>
<link rel="stylesheet" href="/en/_app/shell.css"><link rel="stylesheet" href="/en/_app/chipin.css">
<script>(function(){try{var v=localStorage.getItem('osos.theme');if(v==='light'||v==='dark')document.documentElement.setAttribute('data-theme',v);}catch(e){}})();</script>
</head>
<body class="chipinpage">
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
"""
FOOT = """<footer class="bar casefoot"><span class="note">AI draft, not reviewed by a person.</span></footer>
<noscript><p style="padding:16px">Reading works without JavaScript. Replying needs it.</p></noscript>
<script src="/en/_app/chipin.js"></script>
</body>
</html>
"""


def page(title, body):
    return HEAD % {"title": e(title), "brand": e(brand.EN)} + body + FOOT


def row(m, k, back=""):
    if k.startswith("goal/"):
        gl = [x for x in m.goals if x["id"] == k[5:]][0]
        return '<li><a class="crow" href="/en/record/goal-%s/"><span class="ct">%s<span class="cs">%s</span></span></a></li>' % (e(gl["id"]), e(gl["title"]), e(gl["statement"]))
    r = m.recs[k]
    chip = {"decided": "Decided", "open": "Still open", "dropped": "Dropped"}[m.list_of(k)] if m.list_of(k) else ""
    sub = ""
    sec = m.sections.get(r["id"]) if r["scope"] == "osos" else None
    if sec and len(r["title"].split()) <= 3 and m.list_of(k) != "dropped":
        s = sentence_clean(sec["sentence"], m.title_of)
        if s:
            sub = '<span class="cs">%s</span>' % e(s)
    return '<li><a class="crow" href="/en/record/%s/"><span class="ct">%s%s</span></a></li>' % (slug_of(r["scope"], r["id"]), e(m.row_text(k)), sub)


def list_block(m, tid, name, label, keys):
    if not keys:
        return ""
    o = ['<section class="clist"><h2>%s</h2><ul class="crows">' % e(label)]
    o += [row(m, k) for k in keys[:ROWS_FIRST]]
    o.append("</ul>")
    if len(keys) > ROWS_FIRST:
        o.append('<p class="call"><a href="/en/field/%s/%s/">All %d</a></p>' % (e(tid), name, len(keys)))
    o.append("</section>")
    return "\n".join(o)


def field_pages(m, dist):
    base = os.path.join(dist, "en/field")
    fields = m.fields()
    order = sorted(fields, key=lambda t: (-fields[t], m.topics[t]["title"]))
    os.makedirs(base, exist_ok=True)
    # field index: at most 10 rows, the biggest first
    o = ['<main class="chip"><h1>Fields</h1><p class="lead">Pick a field to see what was decided, what is still open, and what was tried and dropped.</p><ul class="crows">']
    for t in [x for x in order if m.topics[x].get("level") == 2][:ROWS_MAX]:
        o.append('<li><a class="crow" href="/en/field/%s/"><span class="ct">%s</span><span class="cn">%d</span></a></li>' % (e(t), e(m.topics[t]["title"]), fields[t]))
    o.append("</ul></main>")
    open(os.path.join(base, "index.html"), "w", encoding="utf-8").write(page("Fields", "\n".join(o)))
    for t in order:
        lists = m.field(t)
        title = m.topics[t]["title"]
        d = os.path.join(base, t)
        os.makedirs(d, exist_ok=True)
        o = ['<main class="chip" id="chip" data-field="%s">' % e(t),
             '<p class="whoami" id="whoami" hidden></p>',
             f'<h1>{e(title)} in {e(brand.EN)}</h1>',
             '<p class="lead">%s</p>' % e(m.topics[t].get("definition", "")),
             '<p id="startq" hidden></p>']
        o += [list_block(m, t, n, lab, lists[n]) for n, lab in LISTS]
        o.append('<p class="cfoot"><a href="/en/field/">Other fields</a> · <a href="/explore/">See how these connect</a></p></main>')
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(title + f" in {brand.EN}", "\n".join(o)))
        for n, lab in LISTS:
            keys = lists[n]
            if len(keys) <= ROWS_FIRST:
                continue
            ld = os.path.join(d, n)
            os.makedirs(ld, exist_ok=True)
            ro = ['<main class="chip"><p class="crumb"><a href="/en/field/%s/">&lsaquo; %s</a></p><h1>%s</h1><ul class="crows">' % (e(t), e(title), e(lab))]
            ro += [row(m, k) for k in keys[:ROWS_MAX]]
            ro.append("</ul>")
            if len(keys) > ROWS_MAX:
                ro.append('<p class="muted">%d more are not listed here yet.</p>' % (len(keys) - ROWS_MAX))
            ro.append("</main>")
            open(os.path.join(ld, "index.html"), "w", encoding="utf-8").write(page("%s: %s" % (title, lab), "\n".join(ro)))
    return len(order)


ANSWER_WORDS = ("Adopt", "Partly adopt", "Set aside", "Reject")
KIND_WORDS = {"wrong": "Something is wrong", "missing": "Something is missing", "agree": "I agree"}


def record_pages(m, dist, version):
    n = 0
    for k, r in m.recs.items():
        if not m.visible(k) or (r["kind"] == "exploration" and not m.list_of(k) and r.get("outcome") == "dropped"):
            continue
        sec = m.sections.get(r["id"]) if r["scope"] == "osos" else None
        slug = slug_of(r["scope"], r["id"])
        f = m.first_field(k)
        inf = [[t, m.topics[t]["title"]] for t in m.fields() if k in sum(m.field(t).values(), [])]
        o = ['<main class="chip rec" id="chip" data-record="%s" data-version="%s" data-field="%s" data-fields="%s">' % (e(k), e(version), e(f or ""), e(json.dumps(inf)))]
        o.append('<p class="whoami" id="whoami" hidden></p>')
        o.append('<p class="crumb"><a id="backlink" href="%s">&lsaquo; %s</a></p>' % (("/en/field/%s/" % e(f)) if f else "/en/field/", e(m.topics[f]["title"]) if f else "Fields"))
        o.append("<h1>%s</h1>" % e(r["title"]))
        ln = m.list_of(k)
        status = {"decided": "Decided", "open": "Still open", "dropped": "Tried and dropped"}.get(ln or "", {"kept": "Tried and kept", "changed": "Tried and changed"}.get(r.get("outcome", ""), ""))
        if status:
            o.append('<p><span class="cchip">%s</span></p>' % e(status))
        if sec:
            one = sentence_clean(sec["sentence"], m.title_of)
            if one:
                o.append('<p class="lead">%s</p>' % e(one))
        # why
        why = []
        if sec:
            fl = sec["fields"]
            for lab in ("Why it matters", "Context", "Problem addressed", "What happened", "Hypothesis"):
                if lab in fl:
                    t = sentence_clean(fl[lab], m.title_of)
                    if t:
                        why.append(shorten(t))
                        break
            for lab in ("Current answer", "Result"):
                if lab in fl:
                    t = sentence_clean(fl[lab], m.title_of)
                    if t and not t.lower().startswith("open"):
                        why.append(shorten(t))
                        break
        if r.get("because"):
            why.insert(0, "Dropped because %s" % r["because"])
        if why:
            o.append('<section class="csec"><h2>Why</h2>%s</section>' % "".join("<p>%s</p>" % e(w) for w in why[:3]))
        # options
        opts = []
        if sec:
            for op in sec["options"]:
                t = sentence_clean(op, m.title_of)
                if t and len(t) > 12:
                    opts.append(t)
        for ek in m.explo_of.get(k, []):
            er = m.recs[ek]
            if er.get("outcome") == "dropped" and er.get("because"):
                opts.append("%s: tried and dropped, because %s" % (er["title"], er["because"].rstrip(".")))
            elif er.get("outcome") in ("kept", "changed", "in-progress"):
                opts.append("%s: %s." % (er["title"], {"kept": "tried and kept", "changed": "tried and changed", "in-progress": "still being tried"}[er["outcome"]]))
        if opts:
            o.append('<section class="csec"><h2>Other options looked at</h2><ul class="cplain">%s</ul></section>' % "".join("<li>%s</li>" % e(x) for x in opts[:6]))
        # approved replies
        rows = replies_for(slug)
        agree = sum(1 for x in rows if x.get("kind") == "agree")
        said = [x for x in rows if x.get("kind") != "agree"]
        answered = [x for x in said if x.get("answer")]
        if said or agree:
            o.append('<section class="csec"><h2>Replies</h2>')
            def reply_li(x):
                s = '<li><span class="cwho">%s &middot; %s</span><br>%s' % (e(x.get("pseudonym", "A guest")), e(KIND_WORDS.get(x.get("kind"), "")), e(x.get("text", "")))
                if x.get("proposed"):
                    s += '<br><span class="cwho">Suggested instead:</span> %s' % e(x["proposed"])
                a = x.get("answer")
                if a:
                    s += '<br><span class="cans"><b>The author: %s.</b> %s</span>' % (e(a.get("outcome", "")), e(a.get("reason", "")))
                return s + "</li>"
            newest = list(reversed(answered))[:3]
            o.append('<ul class="creplies">%s</ul>' % "".join(reply_li(x) for x in newest))
            rest = [x for x in reversed(said) if x not in newest]
            if rest:
                o.append('<details><summary>All %d</summary><ul class="creplies">%s</ul></details>' % (len(said), "".join(reply_li(x) for x in rest[:ROWS_MAX])))
            if agree:
                o.append('<p class="muted">%d %s agree.</p>' % (agree, "person" if agree == 1 else "people"))
            o.append("</section>")
        o.append('<div id="replybox" class="csec"></div>')
        if sec:
            o.append('<details class="csec"><summary>Full history</summary><p><a href="/en/decisions/#%s">The full entry in the log</a></p></details>' % e(r["id"].lower()))
        o.append("</main>")
        d = os.path.join(dist, "en/record", slug)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(r["title"], "\n".join(o)))
        n += 1
    return n


def goal_pages(m, dist, version):
    """a record page for each goal (the vision), with the same reply box"""
    for g in m.goals:
        o = ['<main class="chip rec" id="chip" data-record="goal/%s" data-version="%s" data-field="" data-fields="[]">' % (e(g["id"]), e(version)),
             '<p class="whoami" id="whoami" hidden></p>',
             '<p class="crumb"><a id="backlink" href="/en/field/">&lsaquo; Fields</a></p>',
             "<h1>%s</h1>" % e(g["title"]), '<p><span class="cchip">Vision</span></p>', '<p class="lead">%s</p>' % e(g["statement"])]
        if g.get("measure"):
            o.append('<section class="csec"><h2>How we would know</h2><p>%s</p></section>' % e(re.sub(r"\s*\([^()]*\.md[^()]*\)", "", sentence_clean(g["measure"], m.title_of))))
        o.append('<div id="replybox" class="csec"></div></main>')
        d = os.path.join(dist, "en/record", "goal-" + g["id"])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(g["title"], "\n".join(o)))


def profile_pages(m, dist):
    """the author's profile under a stable pseudonym: five groups, three rows each, then 'All N' (pages of ten)"""
    name = profile_name()
    if not name:
        print("profile: no data/profile.yml (run tools/chipin.py profile-init); profile page not built")
        return {}
    slug = profile_slug(name)
    base = os.path.join(dist, "en/profile", slug)
    lists = profile_lists(m)
    os.makedirs(base, exist_ok=True)
    o = ['<main class="chip" id="chip" data-profile="%s" data-profile-name="%s">' % (e(slug), e(name)), '<p class="whoami" id="whoami" hidden></p>',
         f"<h1>{e(name)}&rsquo;s ideas about {e(brand.EN)}</h1>",
         f'<p class="lead">{e(name)} is a random name; the real name is not shown. These are the ideas, problems and open questions behind {e(brand.EN)}. Open any one and reply.</p>',
         '<p id="startq" hidden></p>']
    for n, lab in PROFILE_GROUPS:
        keys = lists[n]
        if not keys:
            continue
        o.append('<section class="clist"><h2>%s</h2><ul class="crows">' % e(lab))
        o += [row(m, k) for k in keys[:ROWS_FIRST]]
        o.append("</ul>")
        if len(keys) > ROWS_FIRST:
            o.append('<p class="call"><a href="/en/profile/%s/%s/">All %d</a></p>' % (e(slug), n, len(keys)))
        o.append("</section>")
    o.append('<p class="cfoot"><a href="/en/field/">Browse by field</a> &middot; <a href="/explore/">See how these connect</a></p></main>')
    open(os.path.join(base, "index.html"), "w", encoding="utf-8").write(page(f"{name}'s ideas about {brand.EN}", "\n".join(o)))
    for n, lab in PROFILE_GROUPS:
        keys = lists[n]
        if len(keys) <= ROWS_FIRST:
            continue
        pages = [keys[i:i + ROWS_MAX] for i in range(0, len(keys), ROWS_MAX)]
        for i, chunk in enumerate(pages):
            d = os.path.join(base, n) if i == 0 else os.path.join(base, n, "p%d" % (i + 1))
            os.makedirs(d, exist_ok=True)
            ro = ['<main class="chip"><p class="crumb"><a id="backlink" href="/en/profile/%s/">&lsaquo; %s&rsquo;s ideas</a></p><h1>%s</h1><ul class="crows">' % (e(slug), e(name), e(lab))]
            ro += [row(m, k) for k in chunk]
            ro.append("</ul>")
            if i + 1 < len(pages):
                ro.append('<p class="call"><a href="/en/profile/%s/%s/p%d/">Next %d of %d</a></p>' % (e(slug), n, i + 2, len(pages[i + 1]), len(keys) - (i + 1) * ROWS_MAX))
            ro.append("</main>")
            open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page("%s: %s" % (name, lab), "\n".join(ro)))
    return {n: len(v) for n, v in lists.items()}


def build(dist):
    m = Model()
    nf = field_pages(m, dist)
    nr = record_pages(m, dist, version_tag())
    goal_pages(m, dist, version_tag())
    pc = profile_pages(m, dist)
    if pc:
        print("profile: " + ", ".join("%s %d" % (n, c) for n, c in pc.items()))
    app = os.path.join(dist, "en/_app")
    os.makedirs(app, exist_ok=True)
    for fn in ("chipin.js", "chipin.css"):
        shutil.copy(os.path.join(ROOT, "shell", fn), os.path.join(app, fn))
    print("field: %d field page(s), %d record page(s); %d dropped exploration(s) hidden for lack of a reason%s" % (
        nf, nr, len(m.hidden_no_reason), (": " + ", ".join(m.hidden_no_reason)) if m.hidden_no_reason else ""))


def report():
    m = Model()
    f = m.fields()
    for t in sorted(f, key=lambda t: -f[t]):
        l = m.field(t)
        print("%-28s %3d  decided %d, open %d, dropped %d" % (t, f[t], len(l["decided"]), len(l["open"]), len(l["dropped"])))
    print("hidden for lack of a reason:", m.hidden_no_reason)
    print("profile %r:" % profile_name(), {n: len(v) for n, v in profile_lists(m).items()})


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "build":
        build(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] == "report":
        report()
    else:
        print(__doc__); sys.exit(2)
