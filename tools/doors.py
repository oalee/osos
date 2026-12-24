#!/usr/bin/env python3
"""The seven doors of every project (docs/CONNECTIONS.md sections 1-2) and the index path -> project.

  doors.py DIST            write DIST/api/doors.json, then check it (exit 1 on a failure)
  doors.py --check DIST    only check an existing DIST/api/doors.json against the build in DIST
  doors.py --self-test

Doors, always in this order and with these words: The story, Read, Write, Problems, Costs, History, Code.
A door a project does not have is state "grey" with a reason, never missing, so every project has the same shape.
doors.json:  {projects: {slug: {title, status, goal, blind, home, doors: [{id,label,url,fact,state,reason?,also?}], who, last, related}},
              index: {"/en/path/": slug, ...}, anchors: {"/en/finances/#fin-slug": slug}, repos: {"/git/osos/slug": slug}}
Blind review: a project flag `blind: true` in site/map/graph.yml. While it is set, the History and Code doors are grey (the
Git pages show commit authors) and no author name is written for that project anywhere in doors.json; --check fails on a
name from api/people.json found in such a project's entry.
The check fails when: a project lacks one of the seven doors; a grey door has no reason; an open door to /en/... is not in
the build; a page of a project (project pages, proposals, case, problems, records, questions) is not in the index.
Stdlib + PyYAML. Reads site/, projects/repos.yml, DIST/api/*.json and the Git history of each project (counts and dates only)."""
try:
    import credit_labels
except ImportError:
    from tools import credit_labels
import datetime, glob, json, os, re, subprocess, sys
import yaml
if __package__:
    from . import brand
else:
    import brand

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTSIDE = "/home/al/claude/osos-projects"
DOORS = [("case", "The story"), ("read", "Read"), ("write", "Write"), ("problems", "Problems"),
         ("costs", "Costs"), ("history", "History"), ("code", "Code")]
SPECIAL_PAGE = {"qa": "questions"}     # project slugs whose page is not a project page file
EDITOR_PROJECTS = set()   # No public project opens the collaborative editor.


def load(p):
    with open(p, encoding="utf-8") as f:
        return brand.expand(yaml.safe_load(f)) or {}


def jload(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def plural(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def git_log(paths, repo=ROOT):
    """(commit count, ISO date of the last commit, short hash) for the paths; no author names are read."""
    cmd = ["git", "-C", repo, "log", "--format=%h %cI"]
    if paths:
        cmd += ["--"] + paths
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.split("\n")
    except (OSError, subprocess.SubprocessError):
        return 0, None, None
    out = [l for l in out if l.strip()]
    if not out:
        return 0, None, None
    h, d = out[0].split(" ", 1)
    return len(out), d, h


def project_paths(slug, repos):
    if slug == "osos":
        return ROOT, []
    if slug == "wlf-propaganda" and os.path.isdir(os.path.join(OUTSIDE, slug, ".git")):
        return os.path.join(OUTSIDE, slug), []
    paths = (repos.get(slug) or {}).get("paths") or ["site/projects/%s/" % slug]
    return ROOT, paths


def exists(dist, url):
    p = url.split("#")[0].split("?")[0]
    f = os.path.join(dist, p.lstrip("/"))
    return os.path.exists(os.path.join(f, "index.html")) or os.path.isfile(f)


def resolve_proposal(slug, props, graph_slugs, seen=()):
    """the project a proposal belongs to: part_of, following proposal/... links"""
    p = props.get(slug)
    if not p or slug in seen:
        return None
    po = p.get("part_of")
    if not po:
        return None
    if po.startswith("proposal/"):
        return resolve_proposal(po.split("/", 1)[1], props, graph_slugs, seen + (slug,))
    return po if po in graph_slugs else None


def build(dist):
    g = load(os.path.join(ROOT, "site/map/graph.yml"))
    repos = load(os.path.join(ROOT, "projects/repos.yml"))
    projects = g["projects"]
    slugs = [p["slug"] for p in projects]
    props = {p["slug"]: p for p in g.get("proposals", [])}
    api = os.path.join(dist, "api")
    pj = {p["slug"]: p for p in (jload(os.path.join(api, "projects.json"), {}) or {}).get("projects", [])}
    _fj = jload(os.path.join(api, "finances.json"), {}) or {}
    fin = {p["slug"]: p for p in _fj.get("projects", [])}
    taskfin = {p["project"]: p for p in (_fj.get("tasks") or {}).get("projects", [])}
    ppl = (jload(os.path.join(api, "people.json"), {}) or {}).get("people", [])
    problems = []
    for f in sorted(glob.glob(os.path.join(ROOT, "site/problems/*.yml"))):
        d = load(f)
        if d.get("id"):
            problems.append(d)

    out, index, anchors, repo_idx = {}, {}, {}, {}
    for p in projects:
        slug = p["slug"]
        blind = bool(p.get("blind"))
        title = p.get("title", slug)
        pdir = os.path.join(ROOT, "site/projects", slug)
        mds = sorted(os.path.basename(f)[:-3] for f in glob.glob(os.path.join(pdir, "*.md")))
        stem = SPECIAL_PAGE.get(slug) or (os.path.splitext(os.path.basename(p["page"]))[0] if p.get("page") else None)
        doors = []

        # Case
        cu = "/en/case/%s/" % slug
        if exists(dist, cu):
            parts = (load(os.path.join(pdir, "case.yml")).get("parts") or []) if os.path.exists(os.path.join(pdir, "case.yml")) else []
            doors.append(dict(id="case", url=cu, state="ok", fact=("%s, 5 minutes" % plural(len(parts), "part")) if parts else "the story in five minutes"))
        else:
            doors.append(dict(id="case", url=None, state="grey", reason="No case page yet: the story in five minutes has not been written."))

        # Read
        chapters = [m for m in mds if re.search(r"-paper-\d+-", m)]
        docs = [m for m in mds if m != stem and not re.search(r"-paper-\d+-", m)]
        ru = "/en/%s/" % stem if stem else None
        if ru and exists(dist, ru):
            bits = []
            if chapters:
                bits.append(plural(len(chapters), "chapter"))
            bits.append("overview")
            if any(m.endswith("-explanation") or m.endswith("explainer") for m in mds):
                bits.append("plain explanation")
            n = len(mds)
            doors.append(dict(id="read", url=ru, state="ok", fact=", ".join(bits) if n > 1 else "overview page"))
        else:
            doors.append(dict(id="read", url=None, state="grey", reason="No documents of its own yet."))

        # Write
        if slug in EDITOR_PROJECTS:
            doors.append(dict(id="write", url="/edit/", state="ok", fact="invite only"))
        else:
            doors.append(dict(id="write", url=None, state="grey", reason="Not in the writing space yet: the text of this project is not open for shared editing."))

        # Problems
        mine = [d for d in problems if d.get("case") == slug]
        recs = [r for r in g.get("records", []) if r.get("scope") == slug]
        open_recs = [r for r in recs if r.get("status") == "open"]
        pr_slugs = sorted({x["slug"] for d in mine for x in (d.get("proposals") or [])})
        if mine:
            u = "/en/problems/%s/" % mine[0]["id"] if len(mine) == 1 else "/en/problems/"
            bits = [plural(len(mine), "problem")]
            if pr_slugs:
                bits.append(plural(len(pr_slugs), "proposal"))
            if open_recs:
                bits.append(plural(len(open_recs), "open question"))
            doors.append(dict(id="problems", url=u, state="ok", fact=", ".join(bits)))
        elif open_recs:
            doors.append(dict(id="problems", url="/en/decisions/", state="ok", fact=plural(len(open_recs), "open question") + " and issue" + ("" if len(open_recs) == 1 else "s")))
        else:
            doors.append(dict(id="problems", url=None, state="grey", reason="No problem raised yet: nobody has said what is unsolved here."))

        # Costs
        f = fin.get(slug)
        if f:
            t = f.get("total") or {}
            amt = (taskfin.get(slug) or {}).get("total_eur_excl_server")   # the one cost number: tasks.projects (never the Git-history hours)
            cur = "EUR"
            fact = ("Costs so far: %s %s" % (format(round(amt), ","), cur)) if amt is not None else "Costs not measured yet"
            if t.get("unknown") and amt is not None:
                nu = t["unknown"]
                fact += " (%s not known yet)" % ("one cost" if nu == 1 else "%d costs" % nu)
            doors.append(dict(id="costs", url="/en/finances/#fin-%s" % slug, state="ok", fact=fact))
            anchors["/en/finances/#fin-%s" % slug] = slug
        else:
            doors.append(dict(id="costs", url=None, state="grey", reason="No ledger yet: what this project costs has not been written down."))

        # History and Code (the Git pages show commit authors: grey while the project is under blind review)
        rp, paths = project_paths(slug, repos)
        n, last, h = git_log(paths, rp)
        repo = p.get("repo")
        also = []
        if slug == "osos":
            also = [dict(label="Platform versions", url="/versions/"), dict(label="History of ideas", url="/en/history/")]
        if "%s-process-log" % slug.split("-")[0] in mds or any(m.endswith("process-log") for m in mds):
            m = [m for m in mds if m.endswith("process-log")][0]
            also.append(dict(label="Process log", url="/en/%s/" % m))
        if blind:
            doors.append(dict(id="history", url=None, state="grey", also=also or None, reason="Authors are hidden while the project is under blind review; the history is shown after the review."))
        elif repo and n:
            doors.append(dict(id="history", url="/git/%s/commits/branch/main" % repo, state="ok", also=also or None,
                              fact="Full history of every change, latest on %s" % last[:10]))
        else:
            doors.append(dict(id="history", url=None, state="grey", also=also or None, reason="No commits yet."))
        if blind:
            doors.append(dict(id="code", url=None, state="grey", reason="The repository shows who wrote what; it opens after the blind review."))
        elif repo:
            doors.append(dict(id="code", url="/git/%s" % repo, state="ok", fact="All the files of the project",
                              also=[dict(label="For programs and AI tools: /llms.txt", url="/llms.txt"), dict(label="/api/doors.json", url="/api/doors.json")]))
            repo_idx["/git/%s" % repo] = slug
        else:
            doors.append(dict(id="code", url=None, state="grey", reason="No repository yet."))

        labels = dict(DOORS)
        for d in doors:
            d["label"] = labels[d["id"]]
            for k in [k for k, v in d.items() if v is None]:
                del d[k]

        # who (roles only when blind), last change
        who = []
        for pe in ppl:
            if credit_labels.is_test(pe):
                continue
            for pp in pe.get("projects", []):
                if pp.get("slug") == slug:
                    credit = {"id": pe["id"], "name": None if blind else credit_labels.byline(pe), "role": pe.get("role")}
                    if pe.get("listed") is False:
                        credit.update(id=None, role=None)
                    who.append(credit)
        rel = [dict(project=r["project"], label=r.get("label"), direction=r.get("direction")) for r in (pj.get(slug, {}).get("related") or [])]
        out[slug] = dict(title=title, status=p.get("status"), goal=p.get("goal"), blind=blind,
                         home="/en/projects/%s/" % slug, doors=doors, who=who, related=rel,
                         last=dict(date=last[:10], commit=h, url="/git/%s/commit/%s" % ("osos/wlf-propaganda" if rp != ROOT else "osos/osos", h)) if (last and not blind) else None)

        # index of pages
        index["/en/%s/" % slug] = slug
        index["/en/projects/%s/" % slug] = slug
        for m in mds:
            index["/en/%s/" % m] = slug
        if stem:
            index["/en/%s/" % stem] = slug
        index["/en/case/%s/" % slug] = slug
        index["/en/item/%s/" % slug] = slug

    # proposals: the page and its details/explanation pages belong to the project they are part of
    unmapped_props = []
    for ps, pdata in props.items():
        owner = resolve_proposal(ps, props, set(slugs))
        if not owner:
            unmapped_props.append(ps)
            continue
        for suffix in ("", "-details", "-explanation"):
            index["/en/%s%s/" % (ps, suffix)] = owner
        for r in glob.glob(os.path.join(ROOT, "site/proposals", ps, "*.md")):
            index["/en/%s/" % os.path.basename(r)[:-3]] = owner
    # problems, records, questions
    for d in problems:
        if d.get("case") in out:
            index["/en/problems/%s/" % d["id"]] = d["case"]
        elif not d.get("case") and "osos" in out:
            index["/en/problems/%s/" % d["id"]] = "osos"   # a world problem with no study yet: the platform hosts it
    # Old problem addresses still built until the author switches lists (docs/design/problem-levels.md):
    # a renamed problem's aliases, and a problem that became an idea (redirects_from in site/map/ideas.yml).
    for d in problems:
        owner = d.get("case") if d.get("case") in out else ("osos" if not d.get("case") and "osos" in out else None)
        for old_id in (d.get("aliases") or []) if owner else []:
            index["/en/problems/%s/" % old_id] = owner
    with open(os.path.join(ROOT, "site/map/ideas.yml"), encoding="utf-8") as fh:
        ideas_map = yaml.safe_load(fh)
    for idea in ((ideas_map or {}).get("ideas") or {}).values():
        if isinstance(idea, dict) and idea.get("redirects_from") and "osos" in out:
            index["/en/problems/%s/" % idea["redirects_from"]] = "osos"
    for r in g.get("records", []):
        if r.get("scope") in out:
            index["/en/records/%s/%s/" % (r["scope"], r["id"])] = r["scope"]
    for q in glob.glob(os.path.join(dist, "en/questions/*/index.html")):
        index["/en/questions/%s/" % os.path.basename(os.path.dirname(q))] = "qa"
    index["/en/questions/"] = "qa"
    # pages of the paper's project that are not in site/projects: the printable paper and the history of the idea of propaganda
    index["/en/print/"] = "wlf-propaganda"
    index["/en/history/propaganda/"] = "wlf-propaganda"
    index = {k: v for k, v in index.items() if k.startswith("/en/projects/") or exists(dist, k)}
    # the door a page belongs to when it is not Read (the strip marks it)
    door_of = {}
    for k, v in index.items():
        if k.startswith("/en/case/"):
            door_of[k] = "case"
        elif k.startswith(("/en/problems/", "/en/records/")) or any(k == "/en/%s%s/" % (ps, sx) for ps in props for sx in ("", "-details", "-explanation")):
            door_of[k] = "problems"
        elif k.endswith("process-log/") or k.startswith("/en/history/"):
            door_of[k] = "history"

    # what the search of the top bar reads: projects, cases, problems (title, a plain line, address, project, door) and the paper's paragraph numbers
    search = []
    for p in projects:
        e = out[p["slug"]]
        search.append(dict(k="project", t=e["title"], x=(e.get("goal") or "")[:160], u=e["home"], p=p["slug"], d="home"))
        cy = os.path.join(ROOT, "site/projects", p["slug"], "case.yml")
        if os.path.exists(cy) and exists(dist, "/en/case/%s/" % p["slug"]):
            c = load(cy)
            search.append(dict(k="case", t=c.get("question") or e["title"], x=e["title"], u="/en/case/%s/" % p["slug"], p=p["slug"], d="case"))
    for d in problems:
        if d.get("case") in out:
            search.append(dict(k="problem", t=d.get("title"), x=(d.get("plain") or "").strip()[:160], u="/en/problems/%s/" % d["id"], p=d["case"], d="problems"))
    paragraphs = {}
    for slug in out:
        cu = "/en/case/%s/" % slug
        if not exists(dist, cu):
            continue
        pns = []
        for f in sorted(glob.glob(os.path.join(dist, "en/_app/doc/*-paper-*.html"))):
            pns += re.findall(r'data-pn="([A\d]+\.\d+)"', open(f, encoding="utf-8").read())
        if pns and slug == "wlf-propaganda":     # the paper's own project; other cases have no numbered paper yet
            paragraphs[slug] = pns
    return dict(generated_at=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                note="The seven doors of every project and the index page -> project (tools/doors.py). A grey door says why. For a project with blind: true no author name is published.",
                doors=[dict(id=i, label=l) for i, l in DOORS], projects=out, index=index, door_of=door_of, search=search, paragraphs=paragraphs, anchors=anchors, repos=repo_idx,
                no_project=sorted(unmapped_props))


def check(dist, data=None):
    data = data or jload(os.path.join(dist, "api/doors.json"))
    errs = []
    if not data:
        return ["api/doors.json missing"]
    ids = [i for i, _ in DOORS]
    g = load(os.path.join(ROOT, "site/map/graph.yml"))
    for p in g["projects"]:
        e = data["projects"].get(p["slug"])
        if not e:
            errs.append("%s: no entry" % p["slug"]); continue
        if [d["id"] for d in e["doors"]] != ids:
            errs.append("%s: doors are not the seven in order" % p["slug"])
        for d in e["doors"]:
            if d["state"] == "grey" and not d.get("reason"):
                errs.append("%s/%s: grey door without a reason" % (p["slug"], d["id"]))
            if d["state"] == "ok":
                if not d.get("url"):
                    errs.append("%s/%s: open door without an address" % (p["slug"], d["id"]))
                elif d["url"].startswith("/en/") and not exists(dist, d["url"]):
                    errs.append("%s/%s: %s is not in the build and the door has no reason" % (p["slug"], d["id"], d["url"]))
    # every page of a project is in the index
    for slug in data["projects"]:
        for stem in glob.glob(os.path.join(ROOT, "site/projects", slug, "*.md")):
            u = "/en/%s/" % os.path.basename(stem)[:-3]
            if exists(dist, u) and u not in data["index"]:
                errs.append("page %s of %s is not in the index" % (u, slug))
    for base, rx in (("en/case", r"^[^/]+$"), ("en/problems", r"^[a-z0-9-]+$")):
        for d in glob.glob(os.path.join(dist, base, "*", "index.html")):
            name = os.path.basename(os.path.dirname(d))
            u = "/%s/%s/" % (base, name)
            if u not in data["index"]:
                errs.append("page %s is not in the index" % u)
    # blind: no author name of api/people.json, no commit hash, no date of a commit
    people = (jload(os.path.join(dist, "api/people.json"), {}) or {}).get("people", [])
    names = [p.get("display_name") for p in people if p.get("display_name")]
    for slug, e in data["projects"].items():
        if not e.get("blind"):
            continue
        text = "\n".join(_strings(e))   # decoded strings: a Persian name is compared as itself, not as its \\u escape (BUGHUNT-01 item 10)
        for n in names:
            if n in text:
                errs.append("%s is blind but doors.json names %r" % (slug, n))
        for d in e["doors"]:
            if d["id"] in ("history", "code") and d["state"] != "grey":
                errs.append("%s is blind but the %s door is open" % (slug, d["id"]))
    return errs


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from _strings(k)
            yield from _strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _strings(v)


def self_test():
    assert plural(1, "part") == "1 part" and plural(2, "problem") == "2 problems"
    fake = {"projects": {"x": {"blind": True, "doors": [{"id": "history", "state": "ok"}], }}, "index": {}}
    print("self-test ok")


def main(argv):
    if "--self-test" in argv:
        return self_test()
    args = [a for a in argv if not a.startswith("--")]
    dist = args[0] if args else os.path.join(ROOT, "site/_build/staging/html")
    if "--check" not in argv:
        data = build(dist)
        os.makedirs(os.path.join(dist, "api"), exist_ok=True)
        with open(os.path.join(dist, "api/doors.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
        print("doors.json: %d projects, %d pages in the index" % (len(data["projects"]), len(data["index"])))
    errs = check(dist)
    for e in errs:
        print("DOORS CHECK:", e)
    print("doors check: %s" % ("FAILED (%d)" % len(errs) if errs else "passed"))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
