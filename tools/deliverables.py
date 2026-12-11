#!/usr/bin/env python3
"""Project deliverables: site/projects/<slug>/deliverables.yml is the source of truth (spec docs/PLAN-2026-12-11-DELIVERABLES.md B1).

  deliverables.py render [slug ...] [--check]   rewrite the marked blocks in the project pages (--check: fail when page and file differ)
  deliverables.py check [slug ...]              truth guard: approvals need a person, an event and test steps
  deliverables.py migrate [--dry-run]           old tables and bullet lists -> deliverables.yml + markers
  deliverables.py list [--status S] [slug]      items; --status sent_back shows note, who, when, tickets
  deliverables.py start <slug>/<id> --by AGENT  status building
  deliverables.py ready <slug>/<id> --open URL --step TEXT ... --minutes N --evidence X ... --by AGENT [--label "Listen to the three voices"] [--ticket t] [--result R]
  deliverables.py build DIST                    build hook: --check, dist/api/deliverables.json, the preview-only actions script

There is no approve command: approval is written only by the dashboard server for a person (see dashboard/server.py).
Env: OSOS_DELIV_CONFIG (dashboard config.json, default dashboard/config.json), OSOS_DELIV_EVENTS (events.jsonl).
"""
import fcntl, json, os, re, sys, tempfile, datetime
from contextlib import contextmanager
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECTS = os.path.join(ROOT, "site", "projects")
STATUSES = ("planned", "building", "ready", "approved", "sent_back")
KEYS = ["id", "title", "criterion", "due", "glance", "meets", "test", "status", "status_note", "delivered_by",
        "evidence", "tickets", "results", "approved", "history"]
HEADER = ("# Deliverables of this project: the source of truth (docs/PLAN-2026-12-11-DELIVERABLES.md).\n"
          "# The table on the project page is generated from this file by tools/deliverables.py render; do not edit it by hand.\n"
          "# 'approved' is written only by the dashboard for a person, together with a deliverable.approve event.\n")
MARK = re.compile(r"<!-- deliverables:(table|glance) -->\n(.*?)<!-- /deliverables -->", re.S)


class Fail(Exception):
    pass


class _Loader(yaml.SafeLoader):
    pass


_Loader.yaml_implicit_resolvers = {k: [(t, r) for t, r in v if t != "tag:yaml.org,2002:timestamp"]
                                   for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()}


def path(slug):
    return os.path.join(PROJECTS, slug, "deliverables.yml")


@contextmanager
def lock(p):
    with open(p + ".lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)


def norm(it):
    d = {"id": "", "title": "", "criterion": "", "due": None, "glance": None, "meets": [], "test": None,
         "status": "planned", "status_note": None, "delivered_by": [], "evidence": [], "tickets": [], "results": [],
         "approved": None, "history": []}
    d.update(it)
    return {k: d[k] for k in KEYS}


def load(slug):
    p = path(slug)
    if not os.path.exists(p):
        return []
    data = yaml.load(open(p, encoding="utf-8").read(), Loader=_Loader) or []
    out = [norm(x) for x in data]
    for i in out:
        i["_slug"] = slug
    return out


def save(slug, items):
    p = path(slug)
    body = yaml.safe_dump([norm(i) for i in items], sort_keys=False, allow_unicode=True, width=110) if items else "[]\n"
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(HEADER + body)
    if os.path.exists(p):
        os.chmod(tmp, os.stat(p).st_mode & 0o777)
    else:
        os.chmod(tmp, 0o644)
    os.replace(tmp, p)


def slugs():
    if not os.path.isdir(PROJECTS):
        return []
    return sorted(d for d in os.listdir(PROJECTS) if os.path.isfile(path(d)))


def find(slug, iid):
    items = load(slug)
    for it in items:
        if it["id"] == iid:
            return items, it
    raise Fail(f"no deliverable {slug}/{iid}")


# ---------- config, events ----------
def config():
    p = os.environ.get("OSOS_DELIV_CONFIG") or os.path.join(ROOT, "dashboard", "config.json")
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return {}


def persons():
    c = config()
    ids = {str((c.get("user") or {}).get("id") or "")}
    ids |= {str(a) for a in (c.get("user") or {}).get("aliases") or []}
    ids |= {k for k, v in (c.get("people") or {}).items() if (v or {}).get("kind") == "person"}
    return {i for i in ids if i}


LOCAL_OPEN = "in the workbench on the author's computer (not on the public site)"   # a local address never goes into a public page
def is_local(u): return "127.0.0.1" in u or "localhost" in u


def public_name():
    return str((config().get("user") or {}).get("public_name") or "the author")


def events():
    p = os.environ.get("OSOS_DELIV_EVENTS") or os.path.join(ROOT, "dev", "events.jsonl")
    out = []
    try:
        for line in open(p, encoding="utf-8"):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    except OSError:
        pass
    return out


# ---------- rendering ----------
def esc(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def front_matter(f):
    try:
        s = open(f, encoding="utf-8").read()
    except OSError:
        return {}
    if not s.startswith("---\n"):
        return {}
    try:
        return yaml.load(s.split("\n---", 1)[0][4:], Loader=_Loader) or {}
    except yaml.YAMLError:
        return {}


def proposal_file(slug):
    d = os.path.join(PROJECTS, slug)
    parts = ((front_matter(os.path.join(d, slug + ".md")).get("project") or {}).get("parts") or {})
    own = os.path.join(d, slug + "-proposal.md")
    if parts.get("proposal"):
        return os.path.join(d, parts["proposal"])
    home = os.path.join(d, slug + ".md")
    if not os.path.exists(own) and "answers" in front_matter(home):
        return home   # the home page is the proposal (video-explanations)
    return own


def answers(slug, which="answers"):
    """list of (ref, label or None) from the proposal's front matter; entries are 'ref' or {ref, label}"""
    out = []
    for a in front_matter(proposal_file(slug)).get(which) or []:
        out.append((a, None) if isinstance(a, str) else (a.get("ref"), a.get("label")))
    return out


def record_title(ref, slug=None):
    for r, lab in (answers(slug) + answers(slug, "answers_indirectly")) if slug else []:
        if r == ref and lab:
            return lab
    kind, _, rid = ref.partition("/")
    if kind in ("problem", "requirement"):
        f = os.path.join(ROOT, "site", "problems" if kind == "problem" else "requirements", rid + ".yml")
        try:
            d = yaml.load(open(f, encoding="utf-8").read(), Loader=_Loader) or {}
            return d.get("title") or ref
        except OSError:
            return ref
    if kind == "goal":
        try:
            g = yaml.load(open(os.path.join(ROOT, "site", "map", "graph.yml"), encoding="utf-8").read(), Loader=_Loader) or {}
            return next((x["title"] for x in g.get("goals") or [] if x.get("id") == rid), ref)
        except OSError:
            return ref
    return ref


def meets_text(it):
    if not it["meets"]:
        return "not linked yet"
    return "; ".join(record_title(m["ref"], it.get("_slug")) + (f" ({m['part']})" if m.get("part") else "") for m in it["meets"])


def date_of(iso):
    return (iso or "")[:10]


def status_text(it):
    s, n = it["status"], it["status_note"]
    if s == "planned":
        return "Planned" + (f" ({n})" if n else "")
    if s == "building":
        return "In progress, AI draft" + (f": {n}" if n and n.lower() != "in progress" else "")
    if s == "ready":
        return "Ready to test, AI draft, not checked by a person"
    if s == "sent_back":
        h = it["history"][-1] if it["history"] else {}
        return "Changes requested on " + date_of(h.get("at"))
    a = it["approved"] or {}
    t = f"Approved by {public_name()} on {date_of(a.get('at'))}"
    if a.get("by") in it["delivered_by"]:
        t += " (delivered and approved by the same person)"
    return t


def counts(items):
    return sum(1 for i in items if i["status"] == "approved"), len(items)


def evidence_text(ev):
    """labels only (a path, a commit or a command is not shown to a reader); an entry written by hand without a label keeps its old form"""
    out = []
    for e in ev:
        if e.get("label"):
            out.append(f"[{e['label']}]({e['link']})" if str(e.get("link", "")).startswith("http") else e["label"])
        elif "shot" in e:
            out.append(f"screenshot `{e['shot']}`")
        elif "link" in e:
            out.append(f"[{e['link']}]({e['link']})" if e["link"].startswith("http") else f"`{e['link']}`")
        elif "commit" in e:
            out.append(f"commit `{e['commit']}`")
    return ", ".join(out)


def render_table(items):
    has_due = any(i["due"] for i in items)
    cols = ["ID", "Deliverable", "Acceptance criterion"] + (["Due"] if has_due else []) + ["Meets", "Status"]
    L = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for i in items:
        row = [i["id"], i["title"], i["criterion"]] + ([i["due"] or ""] if has_due else []) + [meets_text(i), status_text(i)]
        L.append("| " + " | ".join(esc(c) for c in row) + " |")
    a, m = counts(items)
    L += ["", f"{a} of {m} approved by a person."]
    for i in items:
        if i["status"] in ("ready", "sent_back", "approved") and i["test"]:
            t = i["test"]
            L += ["", f":::{{admonition}} {i['id']}: {i['title']}", ":class: deliv-block", f":name: deliverable-{i['id']}", "",
                  f"**Status:** {status_text(i)}", "",
                  f"**Meets:** {meets_text(i)}", "", f"**Criterion:** {i['criterion']}", "",
                  f"**Test it** (about {t['minutes']} minutes): {LOCAL_OPEN if is_local(t['open']) else ('[open](' + t['open'] + ')') if t['open'].startswith('http') else '`' + t['open'] + '`'}", ""]
            L += [f"{n}. {s}" for n, s in enumerate(t["steps"], 1)]
            if i["evidence"]:
                L += ["", "**Evidence:** " + evidence_text(i["evidence"])]
            if i["delivered_by"]:
                L += ["", "**Delivered by:** " + ", ".join(x + (" (person)" if x in persons() else " (AI agent)") for x in i["delivered_by"])]
            if i["status"] == "sent_back" and i["history"]:
                L += ["", "**Changes requested:** " + (i["history"][-1].get("note") or "")]
            L += ["", ":::"]
    return "\n".join(L) + "\n"


def render_glance(items):
    return "".join("- " + i["glance"] + "\n" for i in items if i["glance"])



CHIP = {"planned": "Planned", "building": "In progress", "ready": "Ready to test", "approved": "Approved", "sent_back": "Changes requested"}
RANK = {"sent_back": 0, "ready": 1, "building": 2, "approved": 3, "planned": 4}


def evidence_labels(ev):
    """what a reader may see of the evidence: a label or a public link, never a path, a commit or a command"""
    out = []
    for e in ev:
        if e.get("label"):
            out.append((e["label"], e["link"] if str(e.get("link", "")).startswith("http") else None))
        elif str(e.get("link", "")).startswith("http"):
            out.append(("Link", e["link"]))
    return out


def render_home_section(slug):
    """plain HTML section for /en/projects/<slug>/ (the project home). A card shows title, status chip, "Done when", one test link
    (added by the preview script when the thing to test is on the author's computer), the steps and the evidence folded."""
    import html as H
    e = H.escape
    items = load(slug)
    if not items:
        return ""
    a, m = counts(items)
    direct, ind = answers(slug), answers(slug, "answers_indirectly")
    by_status = {}
    for i in items:
        by_status[i["status"]] = by_status.get(i["status"], 0) + 1
    o = ['<section id="deliverables" class="deliv"><h2>Deliverables</h2>']
    if direct:
        o.append('<p class="dmeets"><b>Meets:</b> ' + e(" \u00b7 ".join(record_title(r, slug) for r, _ in direct))
                 + (". <b>Also helps against:</b> " + e(" \u00b7 ".join(record_title(r, slug) for r, _ in ind)) if ind else "") + ".</p>")
    o.append(f'<p class="dcount"><b>{a} of {m} approved</b> ' + "".join(f'<span class="dchip" data-status="{k}">{by_status[k]} {CHIP[k].lower()}</span>' for k in sorted(by_status, key=RANK.get)) + "</p>")
    for i in sorted(items, key=lambda x: RANK.get(x["status"], 9)):
        t = i["test"] or {}
        testable = i["status"] in ("ready", "sent_back", "approved") and t
        label = t.get("label") or "Test it"
        o.append(f'<article class="deliv-block" id="deliverable-{e(i["id"])}" data-id="{e(i["id"])}" data-status="{i["status"]}" data-test-label="{e(label)}">')
        o.append(f'<div class="dhead"><h3>{e(i["title"])}</h3><span class="dchip" data-status="{i["status"]}">{CHIP[i["status"]]}</span></div>')
        if i["criterion"]:
            o.append(f'<p class="ddone"><b>Done when:</b> {e(i["criterion"])}</p>')
        if i["status"] == "approved":
            o.append(f'<p class="dby">{e(status_text(i))}</p>')
        elif i["status"] == "sent_back" and i["history"]:
            o.append("<p class=\"dby\"><b>Changes requested:</b> " + e(i["history"][-1].get("note") or "") + "</p>")
        elif i["delivered_by"] and i["status"] in ("ready", "building"):
            o.append('<p class="dby">Made by an AI agent. Not checked by a person yet.</p>')
        if testable:
            if t["open"].startswith("http") and not is_local(t["open"]):
                o.append(f'<p class="dtestslot"><a class="dtry" href="{e(t["open"])}">{e(label)}</a></p>')
            else:
                o.append('<p class="dtestslot muted">To test it, open this page on the author\'s computer.</p>')
            o.append(f'<details class="dsteps"><summary>How to test ({len(t["steps"])} steps, about {t["minutes"]} minutes)</summary><ol>'
                     + "".join(f"<li>{e(x)}</li>" for x in t["steps"]) + "</ol></details>")
            ev = evidence_labels(i["evidence"])
            if i["evidence"]:
                o.append(f'<details class="dev"><summary>What was made ({len(i["evidence"])} items)</summary><ul>'
                         + "".join(f'<li><a href="{e(u)}">{e(lb)}</a></li>' if u else f"<li>{e(lb)}</li>" for lb, u in ev) + "</ul></details>")
        o.append("</article>")
    o.append("</section>")
    return "\n".join(o)


CSS = ("<style>.deliv{margin:1.5rem 0}.deliv .dcount{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center}"
       ".deliv .dchip{display:inline-block;font-size:13px;border:1px solid var(--line);border-radius:999px;padding:0 10px;background:var(--bg);color:var(--muted);white-space:nowrap}"
       ".deliv .dchip[data-status=ready],.deliv .dchip[data-status=approved]{border-color:var(--accent);color:var(--text);background:var(--accent-bg)}"
       ".deliv-block{border:1px solid var(--line);border-radius:10px;background:var(--panel);padding:.2rem 1rem .8rem;margin:.8rem 0;scroll-margin-top:120px;overflow-wrap:anywhere}"
       ".deliv-block:target{outline:3px solid var(--accent);outline-offset:2px;animation:dfade 2.5s forwards}@keyframes dfade{to{outline-color:transparent}}"
       ".deliv-block .dhead{display:flex;gap:8px;align-items:center;justify-content:space-between;flex-wrap:wrap}.deliv-block h3{margin:.6rem 0 .2rem;font-size:1.05rem}"
       ".deliv-block[data-status=ready]{border-color:var(--accent)}.deliv .ddone{margin:.3rem 0}.deliv .dby{margin:.2rem 0;color:var(--muted);font-size:.9rem}"
       ".deliv .dtry{display:flex;align-items:center;justify-content:center;min-height:48px;padding:0 1.2rem;border-radius:8px;background:var(--accent);color:var(--panel);font-weight:600;text-decoration:none;margin:.6rem 0}"
       ".deliv .dtestslot.muted{color:var(--muted);font-size:.9rem}.deliv details{margin:.3rem 0}.deliv summary{min-height:44px;display:flex;align-items:center;cursor:pointer;color:var(--accent)}"
       ".deliv ol,.deliv ul{margin:.3rem 0 .5rem 1.2rem}</style>")


def page_files(slug):
    d = os.path.join(PROJECTS, slug)
    return [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".md")]


def render(slug, check=False):
    """returns list of (file, changed)"""
    items = load(slug)
    res = []
    for f in page_files(slug):
        t = open(f, encoding="utf-8").read()
        if "<!-- deliverables:" not in t:
            continue

        def sub(m):
            body = render_table(items) if m.group(1) == "table" else render_glance(items)
            return f"<!-- deliverables:{m.group(1)} -->\n{body}<!-- /deliverables -->"
        n = MARK.sub(sub, t)
        res.append((f, n != t))
        if n != t and not check:
            open(f, "w", encoding="utf-8").write(n)
    return res


# ---------- check ----------
def check(slug):
    errs = []
    ev = [e for e in events() if e.get("kind") == "deliverable.approve"]
    seen = set()
    for it in load(slug):
        w = f"{slug}/{it['id']}"
        if it["id"] in seen or not it["id"]:
            errs.append(f"{w}: id empty or repeated")
        seen.add(it["id"])
        if it["status"] not in STATUSES:
            errs.append(f"{w}: unknown status {it['status']}")
        if it["status"] == "approved":
            a = it["approved"] or {}
            if a.get("by") not in persons():
                errs.append(f"{w}: approved by '{a.get('by')}', who is not a person in the dashboard config")
            if not any(e.get("target") == w and e.get("at") == a.get("at") for e in ev):
                errs.append(f"{w}: no deliverable.approve event with this id and time (an approval typed by hand does not count)")
        if it["status"] in ("ready", "approved", "sent_back"):
            t = it["test"] or {}
            if not (t.get("open") and t.get("steps") and t.get("minutes")):
                errs.append(f"{w}: {it['status']} needs test.open, at least one step and minutes")
            if not it["evidence"]:
                errs.append(f"{w}: {it['status']} needs evidence")
    return errs


# ---------- migrate ----------
def split_row(line):
    s = line.strip().strip("|")
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def map_status(txt):
    t = (txt or "").strip().lower()
    if not t or t in ("not started", "not published") or re.fullmatch(r"m\d+|month \d+", t):
        return "planned", None, True
    if any(k in t for k in ("started", "in progress", "done in draft", "done for")):
        return "building", txt.strip(), True
    return "planned", None, False


def find_tables(lines):
    """yield (start, end, header) of tables whose header begins | ID | and has a Deliverable column"""
    i = 0
    while i < len(lines):
        if lines[i].startswith("| ID |") and i + 1 < len(lines) and re.match(r"\|[-| :]+\|", lines[i + 1]):
            h = split_row(lines[i])
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            if len(h) > 1 and h[1].lower().startswith("deliverable"):
                yield i, j, h
            i = j
        else:
            i += 1


def migrate_project(slug, report):
    d = os.path.join(PROJECTS, slug)
    if os.path.exists(path(slug)):
        report.append(f"{slug}: already migrated, skipped")
        return None
    items, edits = {}, []   # edits: file -> list of (start, end, marker) on lines
    order = []
    for f in page_files(slug):
        lines = open(f, encoding="utf-8").read().split("\n")
        for s, e, h in find_tables(lines):
            col = {n.lower(): k for k, n in enumerate(h)}
            for ln in lines[s + 2:e]:
                c = split_row(ln)
                it = {"id": c[0], "title": c[col["deliverable"]] if "deliverable" in col else c[1]}
                for name in ("acceptance criterion", "measure"):
                    if name in col:
                        it["criterion"] = c[col[name]]
                if "due" in col and c[col["due"]]:
                    it["due"] = c[col["due"]]
                if "status" in col:
                    st, note, known = map_status(c[col["status"]])
                    it["status"], it["status_note"] = st, note
                    if not known:
                        report.append(f"{slug}/{c[0]}: unknown status '{c[col['status']]}' -> planned")
                elif it.get("due") and "done in draft" in it["due"].lower():
                    it["status"], it["status_note"] = "building", "done in draft"
                items[c[0]] = it
                order.append(c[0])
            edits.append((f, s, e, "table", lines))
    # glance bullets and bullet-only lists
    for f in page_files(slug):
        lines = open(f, encoding="utf-8").read().split("\n")
        for k, ln in enumerate(lines):
            m = re.match(r"## (Deliverables at a glance|Deliverables)\s*$", ln)
            if not m:
                continue
            j = k + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            s = j
            while j < len(lines) and lines[j].startswith("- **"):
                j += 1
            if j == s:
                continue
            if m.group(1).endswith("glance"):
                for b in lines[s:j]:
                    ids = re.findall(r"\bD\d+\b", re.match(r"- \*\*(.*?)\*\*", b).group(1))
                    if ids and ids[0] in items:
                        items[ids[0]]["glance"] = b[2:]
                        if len(ids) > 1:
                            report.append(f"{slug}: glance bullet covers {', '.join(ids)}; stored on {ids[0]}")
                    else:
                        report.append(f"{slug}: glance bullet without a table row: {b[:60]}")
                edits.append((f, s, j, "glance", lines))
            elif not items:
                for b in lines[s:j]:
                    mm = re.match(r"- \*\*(\w+)\*\*\s+(.*?)(?: \(([^)]*)\))?$", b)
                    if mm:
                        st, note, known = map_status(mm.group(3)) if mm.group(3) else ("planned", None, True)
                        items[mm.group(1)] = {"id": mm.group(1), "title": mm.group(2), "criterion": "", "status": st, "status_note": note}
                        order.append(mm.group(1))
                        report.append(f"{slug}/{mm.group(1)}: no acceptance criterion on the page (empty)")
                edits.append((f, s, j, "table", lines))
    if not items:
        if re.search(r"Possible deliverables", "".join(open(f, encoding="utf-8").read() for f in page_files(slug))):
            report.append(f"{slug}: 'Possible deliverables' without ids, not migrated")
        return [], []
    return [items[i] for i in order], edits


def do_migrate(dry):
    report, diffs = [], []
    skip = {"wlf-propaganda"}
    for slug in sorted(os.listdir(PROJECTS)):
        if slug in skip or not os.path.isdir(os.path.join(PROJECTS, slug)) or not page_files(slug):
            continue
        r = migrate_project(slug, report)
        if r is None:
            continue
        items, edits = r
        items = [norm(i) for i in items]
        if not dry:
            save(slug, items)
        byfile = {}
        for f, s, e, kind, lines in edits:
            byfile.setdefault(f, lines)
        for f in byfile:
            lines = byfile[f]
            # apply from the bottom so indices stay valid
            for ff, s, e, kind, _ in sorted([x for x in edits if x[0] == f], key=lambda x: -x[1]):
                lines[s:e] = [f"<!-- deliverables:{kind} -->", f"<!-- /deliverables -->"]
            old = open(f, encoding="utf-8").read()
            new = "\n".join(lines)
            if not dry:
                open(f, "w", encoding="utf-8").write(new)
        report.append(f"{slug}: {len(items)} deliverables" + (" (dry run)" if dry else ""))
        if not dry:
            for f, ch in render(slug):
                diffs.append(os.path.relpath(f, ROOT))
    print("\n".join(report))
    return 0


# ---------- agent commands ----------
def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def ref(s):
    if "/" not in s:
        raise Fail("use <slug>/<id>")
    return s.split("/", 1)


FUNDED_STATES = ("pledged", "committed", "paid")   # a named funder has at least promised; `sought` alone means nobody has


def funding_state(slug):
    """Pay to start (osos/I-032), read from data: the `funding:` list in the project's proposal.
    Returns ("funded" | "waiting" | "not_stated", the states found). Funded = an entry is pledged, committed or paid.
    Waiting = funders are listed and none has committed. No list = not stated (work is not stopped, a line says so)."""
    states = [str((f or {}).get("state") or "") for f in front_matter(proposal_file(slug)).get("funding") or [] if isinstance(f, dict)]
    if any(st in FUNDED_STATES for st in states):
        return "funded", states
    return ("waiting" if states else "not_stated"), states


def cmd_start(a):
    slug, iid = ref(a.target)
    funded, states = funding_state(slug)
    if funded == "waiting":
        raise Fail("%s is not funded yet (funding: %s). Work starts when a funder commits: set an entry of `funding:` in its "
                   "proposal to pledged, committed or paid. This is the pay-to-start rule; no approval message is needed." % (slug, ", ".join(sorted(set(states)))))
    if funded == "not_stated":
        print(f"note: {slug} does not say who funds it (`funding:` in the proposal is empty); started anyway")
    with lock(path(slug)):
        items, it = find(slug, iid)
        if it["status"] == "approved":
            raise Fail("approved; not touched by agents")
        it["history"].append({"at": now(), "by": a.by, "from": it["status"], "to": "building", "note": "", "prev": None})
        it["status"] = "building"
        if a.by not in it["delivered_by"]:
            it["delivered_by"].append(a.by)
        save(slug, items)
    render(slug)
    print(f"{slug}/{iid} building")


def cmd_ready(a):
    slug, iid = ref(a.target)
    need = [("--open", a.open), ("--step", a.step), ("--minutes", a.minutes), ("--evidence", a.evidence), ("--by", a.by)]
    miss = [n for n, v in need if not v]
    if miss:
        raise Fail("refused, missing " + ", ".join(miss))
    ev = []
    for e in a.evidence:
        if re.fullmatch(r"[0-9a-f]{7,40}", e):
            ev.append({"commit": e})
        elif e.startswith(("http", "doc:")):
            ev.append({"link": e})
        else:
            ev.append({"shot": e})
    with lock(path(slug)):
        items, it = find(slug, iid)
        if it["status"] == "approved":
            raise Fail("refused: approved items are not touched by agents")
        h = {"at": now(), "by": a.by, "from": it["status"], "to": "ready", "note": "", "prev": None}
        it["test"] = {"open": a.open, "steps": a.step, "minutes": a.minutes, **({"label": a.label} if a.label else {})}
        it["evidence"] = it["evidence"] + [e for e in ev if e not in it["evidence"]]
        it["status"] = "ready"
        for k, v in (("tickets", a.ticket), ("results", a.result), ("delivered_by", [a.by])):
            it[k] = it[k] + [x for x in v if x not in it[k]]
        it["history"].append(h)
        save(slug, items)
    render(slug)
    print(f"{slug}/{iid} ready")


def cmd_list(a):
    for slug in ([a.slug] if a.slug else slugs()):
        for it in load(slug):
            if a.status and it["status"] != a.status:
                continue
            h = it["history"][-1] if it["history"] else {}
            extra = f"  note: {h.get('note')} | by {h.get('by')} | {h.get('at')} | tickets {it['tickets']}" if it["status"] == "sent_back" else ""
            print(f"{slug}/{it['id']}  {it['status']}  {it['title']}{extra}")


def summary():
    out = {"projects": {}, "ready": [], "sent_back": []}
    for slug in slugs():
        items = load(slug)
        a, m = counts(items)
        out["projects"][slug] = {"approved": a, "total": m, "items": [
            {"id": i["id"], "title": i["title"], "status": i["status"], "criterion": i["criterion"], "due": i["due"],
             "meets": [m_["ref"] for m_ in i["meets"]]} for i in items]}
        for i in items:
            h = i["history"][-1] if i["history"] else {}
            if i["status"] == "ready":
                out["ready"].append(f"{slug}/{i['id']}")
            if i["status"] == "sent_back":
                out["sent_back"].append({"id": f"{slug}/{i['id']}", "note": h.get("note"), "by": h.get("by"), "at": h.get("at"), "tickets": i["tickets"]})
    return out


def cmd_build(dist):
    errs = []
    for s in slugs():
        for f, ch in render(s, check=True):
            if ch:
                errs.append(f"{os.path.relpath(f, ROOT)}: differs from deliverables.yml (run tools/deliverables.py render)")
        errs += check(s)
    if errs:
        print("\n".join(errs), file=sys.stderr)
        return 1
    api = os.path.join(dist, "api")
    os.makedirs(api, exist_ok=True)
    json.dump(summary(), open(os.path.join(api, "deliverables.json"), "w"), indent=1)
    os.makedirs(os.path.join(dist, "_deliv"), exist_ok=True)
    js = os.path.join(ROOT, "tools", "deliverables-actions.js")
    open(os.path.join(dist, "_deliv", "actions.js"), "w").write(open(js).read())
    tag = '<script defer src="/_deliv/actions.js"></script>'
    n = 0
    for s in slugs():
        sec = render_home_section(s)
        p = os.path.join(dist, "en", "projects", s, "index.html")
        if not sec or not os.path.exists(p):
            continue
        t = open(p, encoding="utf-8").read()
        t = re.sub(r'<section id="deliverables".*?</section>\n?', "", t, flags=re.S)
        t = t.replace("<h2>Connected projects</h2>", sec + "\n<h2>Connected projects</h2>", 1) if "<h2>Connected projects</h2>" else t
        if "</head>" in t and CSS not in t:
            t = t.replace("</head>", CSS + "</head>", 1)
        if tag not in t:
            t = t.replace("</body>", tag + "</body>", 1)
        open(p, "w", encoding="utf-8").write(t)
        n += 1
    print(f"deliverables: {len(slugs())} projects, actions script on {n} pages")
    return 0


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("render"); r.add_argument("slug", nargs="*"); r.add_argument("--check", action="store_true")
    c = sp.add_parser("check"); c.add_argument("slug", nargs="*")
    m = sp.add_parser("migrate"); m.add_argument("--dry-run", action="store_true")
    l = sp.add_parser("list"); l.add_argument("slug", nargs="?"); l.add_argument("--status")
    s = sp.add_parser("start"); s.add_argument("target"); s.add_argument("--by", required=True)
    y = sp.add_parser("ready"); y.add_argument("target"); y.add_argument("--open"); y.add_argument("--step", action="append", default=[])
    y.add_argument("--minutes", type=int); y.add_argument("--evidence", action="append", default=[]); y.add_argument("--by")
    y.add_argument("--label"); y.add_argument("--ticket", action="append", default=[]); y.add_argument("--result", action="append", default=[])
    b = sp.add_parser("build"); b.add_argument("dist")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "render":
            bad = 0
            for sl in a.slug or slugs():
                for f, ch in render(sl, check=a.check):
                    if ch:
                        bad += 1
                        print(("differs: " if a.check else "rewrote: ") + os.path.relpath(f, ROOT))
            return 1 if (a.check and bad) else 0
        if a.cmd == "check":
            errs = [e for sl in a.slug or slugs() for e in check(sl)]
            print("\n".join(errs) if errs else "deliverables: ok")
            return 1 if errs else 0
        if a.cmd == "migrate":
            return do_migrate(a.dry_run)
        if a.cmd == "list":
            return cmd_list(a) or 0
        if a.cmd == "start":
            return cmd_start(a) or 0
        if a.cmd == "ready":
            return cmd_ready(a) or 0
        if a.cmd == "build":
            return cmd_build(a.dist)
    except Fail as e:
        print(str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
