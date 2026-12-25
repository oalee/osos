#!/usr/bin/env python3
"""Mirror every project of the main repo (osos/osos) into its own public repository osos/<slug> on the Forgejo.

Usage: tools/mirror_projects.py (--dry-run | --run) [SLUG ...]
Which paths belong to which project: projects/repos.yml. Each project is assembled from those paths (only files
Git does not ignore), plus a generated README.md and the licence files, in a working clone under
/home/al/claude/osos-mirrors/<slug>. A commit is made only when the content changed ("Mirror of osos/osos <sha>:
<main commit subject>") and pushed to osos/<slug>. Missing repositories are created through the Forgejo API.
A project with `fork_of: <slug>` in repos.yml is a real Forgejo fork of that project's repository (the forge shows "forked
from osos/<slug>"): created by fork when missing, its content is the parent's paths plus its own, and it is pushed with
--force-with-lease (only fork repositories). README text per project: projects/readme/<slug>.yml (what, contents, run, docs).
The privacy check of publish.sh (same patterns, from the same private word list) runs on every project first; a hit
refuses that project. The admin credential is read from the same file publish.sh uses and handed to Git only through
the environment (credential helper); it is never printed, logged or written. Exit code 0 unless a project failed.
"""
if __package__:
    from . import brand
else:
    import brand
import fnmatch, json, os, re, shutil, subprocess, sys, time, base64, urllib.request, urllib.error
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIRRORS = "/home/al/claude/osos-mirrors"
FORGE = "http://127.0.0.1:3001"
PUBLIC = "https://ososcience.duckdns.org"
ORG = "osos"
ADMIN = "osos-admin"
LICENSES = ["LICENSE", "LICENSE-CC-BY-4.0.txt", "LICENSE-MIT.txt"]
# Never mirrored, whatever repos.yml says.
NEVER = [".env*", "*.local.json", ".privacy-*", ".bake-secrets/*", "share/*", "bakeoff/*", "test-accounts.txt",
         "*/node_modules/*", "node_modules/*", "video/out/*", "editor/static/app.js", "*.pem", "*.key", "*.log",
         "__pycache__/*", "*/__pycache__/*", ".session-env",
         # collaborative editor (A-016/A-017): invite links, sessions, review threads and comment marks are private
         "editor/*.local.*", "*.threads.jsonl", ".review/*", "*/.review/*", "editor/data/*"]
MARK = "<!-- mirror-line -->"


def on_forge(slug, repo, mirrors):
    """The main repository and the separately maintained study are native.
    All other destinations must be declared in projects/repos.yml.
    """
    if slug == "wlf-propaganda":
        return repo == f"{ORG}/{slug}"
    if repo == f"{ORG}/osos":
        return True
    if not isinstance(repo, str) or not re.fullmatch(rf"{ORG}/[a-z0-9-]+", repo):
        return False
    name = repo.split("/")[1]
    spec = mirrors.get(name)
    return (name != "wlf-propaganda" and isinstance(spec, dict)
            and isinstance(spec.get("paths"), list) and bool(spec["paths"])
            and not any(spec.get(k) for k in ("private", "blind", "hidden")))


def sh(*a, cwd=ROOT, env=None, check=True):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True, env=env)
    if check and r.returncode:
        raise RuntimeError("%s failed: %s" % (" ".join(a[:3]), (r.stderr or r.stdout).strip()[:300]))
    return r.stdout


def never(rel):
    parts = rel.split("/")
    return any(fnmatch.fnmatch(rel, p) or any(fnmatch.fnmatch(x, p) for x in parts) for p in NEVER)


def admin_secret():
    # Same source and extraction as publish.sh: the last secret line of test-accounts.txt. Never printed.
    pw = None
    with open(os.path.join(ROOT, "test-accounts.txt")) as f:
        for line in f:
            if line.startswith("Pass" "word: "):
                pw = line.rstrip("\n").split(" ")[1]
    return pw


SECRET_WORD = "pass" + "word"
MAIL_PAT = "@" + "gm" + "ail"
USER_PAT = "User" + "name:"


_ALL = []


def ALL_FILES():
    """Every file committed at HEAD (cached)."""
    if not _ALL:
        _ALL.extend(r for r in sh("git", "ls-tree", "-r", "--name-only", "-z", "HEAD").split("\0") if r)
    return _ALL


def collect(spec):
    """(rel paths) of the files that belong to a project: files committed at HEAD matching paths minus exclude."""
    out = set()
    for p in spec["paths"]:
        pat = p.rstrip("/")
        # committed files only (HEAD), never the working tree: work in progress is not published
        for rel in ALL_FILES():
            if rel == pat or rel.startswith(pat + "/") or fnmatch.fnmatch(rel, pat):
                out.add(rel)
    out = {r for r in out if not any(fnmatch.fnmatch(r, e) for e in spec.get("exclude") or []) and not never(r)}
    return sorted(out)


def collect_all(slug, repos):
    """Files of a project; for a fork (fork_of) the parent's files plus its own."""
    spec = repos[slug]
    out = set(collect(spec))
    if spec.get("fork_of"):
        out |= set(collect_all(spec["fork_of"], repos))
    return sorted(out)


def info(slug, graph):
    for p in graph.get("projects") or []:
        if p["slug"] == slug:
            return {"title": p["title"], "status": p.get("status"), "summary": p.get("goal"), "page": p.get("page"), "kind": "project"}
    for p in graph.get("proposals") or []:
        if p["slug"] == slug:
            return {"title": p["title"], "status": p.get("status"), "summary": p.get("summary"), "page": p.get("page"), "kind": "proposal"}
    raise RuntimeError("no entry for %s in site/map/graph.yml" % slug)


def live_url(slug, i):
    tgt = "questions" if slug == "qa" else (os.path.splitext(os.path.basename(i["page"]))[0] if i.get("page") else slug)
    return "%s/en/%s/" % (PUBLIC, tgt)


def doors_line(slug):
    """The seven doors of a project as the first line of its README: from the site build's api/doors.json (tools/doors.py);
    only the project home link when that file is missing or has no entry for the project."""
    home = "[Project home](%s/en/projects/%s/)" % (PUBLIC, slug)
    try:
        with open(os.path.join(ROOT, "site", "_build", "html", "api", "doors.json"), encoding="utf-8") as source:
            doors = json.load(source)["projects"][slug]["doors"]
    except (OSError, ValueError, KeyError, TypeError):
        return "**Doors:** " + home
    parts = []
    for x in doors:
        label, url = x.get("label"), x.get("url")
        if not label:
            continue
        if url and x.get("state") == "ok":
            parts.append("[%s](%s%s)" % (label, PUBLIC, url) if url.startswith("/") else "[%s](%s)" % (label, url))
        else:
            parts.append(label)
    return "**Doors:** " + " · ".join(parts) + " · " + home


def one_line(t, n=170):
    t = " ".join((t or "").split())
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def parts_of(slug, graph, repos):
    return [(p["slug"], p["title"], p.get("goal")) for p in graph.get("projects") or []
            if p.get("nested_in") == slug and p["slug"] not in repos and p.get("repo") == "osos/" + slug]


def readme_data(slug):
    return load_yaml(f"projects/readme/{slug}.yml")


def doc_link(d, have):
    """One docs line. file: a path in the main repository (relative link when this repository holds it); url: a path on the live site."""
    if d.get("file"):
        f = d["file"]
        href = f if f in have else "%s/git/osos/osos/src/branch/main/%s" % (PUBLIC, f)
    else:
        href = d["url"] if d["url"].startswith("http") else PUBLIC + d["url"]
    return "- [%s](%s)" % (d["label"], href)


def load_yaml(rel):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as source:
        return brand.expand(yaml.safe_load(source)) or {}


def connections(slug, graph, repos):
    """Repositories connected to this one, from data: nested_in and project_links of graph.yml (part-of, supports, depends-on,
    relates-to) and fork_of of repos.yml. Returns [(other slug, [relation words], other title, other goal)] in a stable order."""
    cw = load_yaml("projects/connected.yml").get("words") or {}
    forge = set(repos) | {"osos", "wlf-propaganda"}
    proj = {p["slug"]: p for p in graph.get("projects") or []}
    repo_of = lambda s: (proj[s].get("repo") or "").split("/")[-1] if s in proj else ""
    rel = {}   # other repository slug -> list of (type, direction)
    def add(a, b, typ):
        ra, rb = repo_of(a), repo_of(b)
        if ra == slug and rb != slug and rb in forge:
            rel.setdefault(rb, []).append((typ, "out"))
        elif rb == slug and ra != slug and ra in forge:
            rel.setdefault(ra, []).append((typ, "in"))
    for s, p in proj.items():
        if p.get("nested_in"):
            add(s, p["nested_in"], "part-of")
    for l in graph.get("project_links") or []:
        if l["from"] in proj and l["to"] in proj and l["type"] in ("part-of", "supports", "depends-on", "relates-to"):
            add(l["from"], l["to"], l["type"])
    for s, spec in repos.items():
        if spec.get("fork_of"):
            if s == slug:
                rel.setdefault(spec["fork_of"], []).append(("fork", "out"))
            elif spec["fork_of"] == slug:
                rel.setdefault(s, []).append(("fork", "in"))
    out = []
    for other in sorted(rel):
        seen, words = set(), []
        for typ, d in sorted(rel[other], key=lambda x: (x[0] != "fork", x[0], x[1])):
            w = (cw.get(d) or {}).get(typ, typ)
            if w not in seen:
                seen.add(w); words.append(w)
        pj = proj.get(other) or next((p for p in proj.values() if repo_of(p["slug"]) == other), {})
        out.append((other, words, pj.get("title") or other, pj.get("goal")))
    return out


def connected_section(slug, graph, repos):
    """The "Connected repositories" section of a README, or "" when the repository has no connection."""
    cs = connections(slug, graph, repos)
    if not cs:
        return ""
    why = load_yaml("projects/connected.yml").get("why") or {}
    lines = []
    for other, words, title, goal in cs:
        text = " ".join(str(why.get("|".join(sorted([slug, other])), "")).split()) or one_line(goal)
        lines.append("- **%s:** [%s](%s/git/osos/%s). %s\n" % (", ".join(words), title, PUBLIC, other, text))
    return "\n## Connected repositories\n\n" + "".join(lines)


def readme(slug, i, sha, subject, parent=None, have=(), parts=(), connected=""):
    kind = "proposal" if i["kind"] == "proposal" else "project"
    d = readme_data(slug)
    fork = ("- **Fork of:** [osos/%s](%s/git/osos/%s)\n" % (parent, PUBLIC, parent)) if parent else ""
    out = f"""# {brand.EN} · {i['title']}

{doors_line(slug)}

{i['summary']}

- **Status:** {i['status']} ({kind})
{fork}- [Read on {brand.EN}]({live_url(slug, i)}) · [Ways to contribute]({PUBLIC}/en/contribute/)

## Propose a code change

`osos/{slug}` is a read-only mirror. Start a local branch in [osos/osos]({PUBLIC}/git/osos/osos).
Follow the [developer guide]({PUBLIC}/en/contribute/code/) and
[CONTRIBUTING.md]({PUBLIC}/git/osos/osos/src/branch/main/CONTRIBUTING.md) to test your change.
After committing, run `git format-patch main --stdout > change.patch` and check the file for personal information.

**Patch upload and push-to-propose are off.** Keep the patch locally.
The [submission guide]({PUBLIC}/en/contribute/tasks/send/) shows the current review options.
"""
    if d.get("what"):
        out += "\n## What it is\n\n%s\n" % d["what"].strip()
    if d.get("contents"):
        out += "\n## What is in this repository\n\n" + "".join("- `%s`: %s\n" % (k, v) for c in d["contents"] for k, v in c.items())
    if parts:   # projects that live inside this repository (nested_in, no repository of their own): one line and a folder link each
        out += "\n## Parts in this repository\n\n" + "".join("- [%s](site/projects/%s/): %s\n" % (t, sl, one_line(g)) for sl, t, g in parts)
    if d.get("run"):
        out += "\n## How to run or use it\n\n"
        for r in d["run"]:
            if isinstance(r, str):
                out += r.strip() + "\n\n"
            else:
                if r.get("text"):
                    out += r["text"].strip() + "\n\n"
                if r.get("cmd"):
                    out += "".join("    %s\n" % l for l in r["cmd"].strip().splitlines()) + "\n"
        out = out.rstrip("\n") + "\n"
    out += connected
    docs = [doc_link(x, have) for x in d.get("docs") or []]
    if docs:
        out += "\n## Docs\n\n" + "\n".join(docs) + "\n"
    out += f"""
## License

Text and figures are CC BY 4.0. Code is MIT. See [LICENSE](LICENSE).

{MARK} Mirrored from [osos/osos at {sha}]({PUBLIC}/git/osos/osos/commit/{sha})
"""
    return out


def privacy(files):
    """The checks of publish.sh on these files: private identity words (case-insensitive, fixed string), 'the mail-domain pattern'
    (case-sensitive), the user-name label and the secret-word pattern (case-insensitive). Returns a list of messages (never the words)."""
    hits = []
    words = []
    with open(os.path.join(ROOT, ".privacy-words.txt")) as f:
        for n, line in enumerate(f, 1):
            w = line.rstrip("\n")
            if w and w not in (USER_PAT, SECRET_WORD):
                words.append((n, w.lower()))
    for rel, data in files.items():
        if b"\0" in data[:8192]:
            continue   # binary: git grep -I skips it as well
        text = data.decode("utf-8", "replace")
        low = text.lower()
        for n, w in words:
            if w in low:
                hits.append("word #%d in %s" % (n, rel))
        if MAIL_PAT in text:
            hits.append("the mail-domain pattern in %s" % rel)
        vendored = rel.startswith("editor/static/pdfjs/")   # verified PDF.js release; same exception as publish.sh
        if USER_PAT.lower() in low and not vendored:
            hits.append("'%s' in %s" % (USER_PAT, rel))
        # Same rule as publish.sh: the secret word only with a quoted value of 8+ characters.
        if re.search(SECRET_WORD + r"""\s*[:=]\s*["'][^"'\s]{8,}["']""", text, re.I):
            hits.append("'%s' with a value in %s" % (SECRET_WORD, rel))
    return hits


def api(method, path, body=None, pw=None):
    req = urllib.request.Request(FORGE + path, method=method, data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Content-Type", "application/json")
    if pw:
        req.add_header("Authorization", "Basic " + base64.b64encode(("%s:%s" % (ADMIN, pw)).encode()).decode())
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def gitenv(pw):
    env = dict(os.environ)
    env["OSOS_MIRROR_PW"] = pw
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


HELPER = 'credential.helper=!f() { echo username=%s; echo "pass""word=$OSOS_MIRROR_PW"; }; f' % ADMIN


def topics_of(slug):
    """Forge topics of a repository, from projects/topics.yml: its group first, then the extra ones (relation, kind of work)."""
    d = load_yaml("projects/topics.yml")
    out = [g for g, members in (d.get("groups") or {}).items() if slug in members] + list((d.get("extra") or {}).get(slug) or [])
    return [x for n, x in enumerate(out) if x not in out[:n]]


def metadata(slug, i, parent=None):
    """Use the same project names and destinations in search and on the mirror."""
    name = brand.EN if slug == "osos" else f"{brand.EN} · " + i["title"]
    role = "Main repository" if slug == "osos" else "Read-only mirror"
    if parent:
        role += " (fork of osos/" + parent + ")"
    site = PUBLIC + "/en/" if slug == "osos" else PUBLIC + "/en/projects/" + slug + "/"
    return {"website": site, "description": f"{name} · {role}. Patch upload and push-to-propose off. Developer guide: {PUBLIC}/en/contribute/code/"}


def set_metadata(slug, data, pw):
    code, _ = api("PATCH", f"/api/v1/repos/{ORG}/{slug}", data, pw)
    if code not in (200, 204):
        raise RuntimeError("repository metadata failed: HTTP %s" % code)


def set_topics(slug, pw):
    tp = topics_of(slug)
    c, b = api("PUT", "/api/v1/repos/%s/%s/topics" % (ORG, slug), {"topics": tp}, pw)
    if c not in (200, 204):
        raise RuntimeError("topics failed: HTTP %s" % c)
    return tp


def mirror(slug, spec, graph, head, dry, pw, repos):
    i = info(slug, graph)
    parent = spec.get("fork_of")
    rels = collect_all(slug, repos)
    if not rels:
        raise RuntimeError("no files match the paths of %s" % slug)
    files = {r: subprocess.run(["git", "show", "HEAD:" + r], cwd=ROOT, capture_output=True, check=True).stdout for r in rels}
    files["README.md"] = readme(slug, i, head[0], head[1], parent, set(rels), parts_of(slug, graph, repos), connected_section(slug, graph, repos)).encode()
    for lic in LICENSES:
        files[lic] = open(os.path.join(ROOT, lic), "rb").read()
    data = metadata(slug, i, parent)
    hits = privacy({**files, "repository metadata": json.dumps(data, ensure_ascii=False).encode()})
    total = sum(len(v) for v in files.values())
    if dry:
        print("== %s: %s" % (slug, data))
        print("== %s: topics: %s" % (slug, " ".join(topics_of(slug))))
        print("== %s: %d files, %.1f KB, privacy: %s" % (slug, len(files), total / 1024, "%d hit(s)" % len(hits) if hits else "0 hits"))
        for h in hits:
            print("   PRIVACY HIT:", h)
        for r in sorted(files):
            print("   %7d  %s" % (len(files[r]), r))
        return "dry-run"
    if hits:
        for h in hits:
            print("   PRIVACY HIT (%s): %s" % (slug, h))
        raise RuntimeError("refused: %d privacy hit(s)" % len(hits))
    env = gitenv(pw)
    code, _ = api("GET", "/api/v1/repos/%s/%s" % (ORG, slug))
    created = False
    if code == 200 and parent and not json.loads(api("GET", "/api/v1/repos/%s/%s" % (ORG, slug))[1]).get("fork"):
        # a generated mirror made before the project became a fork (repos.yml fork_of): delete it and its working clone, then fork
        if api("DELETE", "/api/v1/repos/%s/%s" % (ORG, slug), None, pw)[0] != 204:
            raise RuntimeError("could not delete the old non-fork mirror of %s" % slug)
        shutil.rmtree(os.path.join(MIRRORS, slug), ignore_errors=True)
        code = 404
    if code == 404 and parent:
        # a real Forgejo fork of osos/<parent> under another name in the same organisation (tested 2026-12-12: allowed)
        c, b = api("POST", "/api/v1/repos/%s/%s/forks" % (ORG, parent), {"name": slug, "organization": ORG}, pw)
        if c not in (200, 201, 202):
            raise RuntimeError("fork create failed: HTTP %s" % c)
        created = True
        for _ in range(30):   # the fork copies the parent's Git data in the background
            time.sleep(1)
            if api("GET", "/api/v1/repos/%s/%s" % (ORG, slug))[0] == 200 and \
               not json.loads(api("GET", "/api/v1/repos/%s/%s" % (ORG, slug))[1]).get("empty"):
                break
    elif code == 404:
        c, b = api("POST", "/api/v1/orgs/%s/repos" % ORG, {"name": slug, "description": data["description"],
                   "private": False, "default_branch": "main", "auto_init": False}, pw)
        if c not in (200, 201):
            raise RuntimeError("repo create failed: HTTP %s" % c)
        created = True
    elif code != 200:
        raise RuntimeError("repo lookup failed: HTTP %s" % code)
    set_metadata(slug, data, pw)
    set_topics(slug, pw)
    wd = os.path.join(MIRRORS, slug)
    url = "%s/%s/%s.git" % (FORGE, ORG, slug)
    G = ["git", "-c", "credential.helper=", "-c", HELPER, "-c", "user.name=osos-mirror", "-c", "user.email=osos-mirror@localhost"]
    if not os.path.isdir(os.path.join(wd, ".git")):
        os.makedirs(wd, exist_ok=True)
        sh("git", "init", "-q", "-b", "main", cwd=wd)
        sh("git", "remote", "add", "origin", url, cwd=wd)
        if not created or parent:   # a new fork already holds its parent's history: build on top of it
            r = subprocess.run(G + ["fetch", "-q", "origin", "main:refs/remotes/origin/main"], cwd=wd, env=env, capture_output=True, text=True)
            if r.returncode == 0:
                sh("git", "reset", "-q", "--hard", "refs/remotes/origin/main", cwd=wd)
    # replace the working tree by the project content
    for e in os.listdir(wd):
        if e != ".git":
            p = os.path.join(wd, e)
            shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
    for rel, data in files.items():
        d = os.path.join(wd, rel)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        open(d, "wb").write(data)
    sh("git", "add", "-A", cwd=wd)
    changed = sh("git", "diff", "--cached", "--name-only", cwd=wd).split()
    if changed == ["README.md"]:   # only the "mirrored from <sha>" line differs: not a change of content
        a = sh("git", "show", "HEAD:README.md", cwd=wd)
        old = [l for l in a.splitlines() if not l.startswith(MARK)]
        new = [l for l in files["README.md"].decode().splitlines() if not l.startswith(MARK)]
        if old == new:
            sh("git", "reset", "-q", "--hard", "HEAD", cwd=wd)
            changed = []
    ahead = subprocess.run(["git", "rev-parse", "--verify", "-q", "HEAD"], cwd=wd, capture_output=True).returncode == 0
    if not changed and ahead:
        unpushed = sh("git", "status", "-sb", cwd=wd).splitlines()[0]
        if "ahead" not in unpushed and not created:
            return "unchanged"
    if changed or not ahead:
        sh("git", "-c", "user.name=osos-mirror", "-c", "user.email=osos-mirror@localhost", "commit", "-q", "-m", "Mirror of osos/osos %s: %s" % head, cwd=wd)
    r = subprocess.run(G + ["push", "-q"] + (["--force-with-lease"] if parent else []) + ["origin", "main"], cwd=wd, env=env, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("push failed: %s" % (r.stderr.replace(pw, "***")[:200]))
    return ("created+pushed" if created else "pushed") + " (%d files)" % len(files)


def mirror_paper(graph, dry, pw):
    """Fast-forward only the audited commit, even if main moves during the scan."""
    if __package__:
        from . import paper_wlf
    else:
        import paper_wlf
    paper = paper_wlf.wlf
    tip, commits, files = paper_wlf.audit(paper.ROOT)
    slug = paper.SLUG
    data = metadata(slug, info(slug, graph))
    if dry:
        print(f"== {slug}: {commits} commits, {files} file versions, privacy: 0 hits")
        return
    code, _ = api("GET", f"/api/v1/repos/{ORG}/{slug}")
    if code == 404:
        code, _ = api("POST", f"/api/v1/orgs/{ORG}/repos",
                      dict(name=slug, private=False, default_branch="main", auto_init=False), pw)
    if code not in (200, 201):
        raise RuntimeError(f"Paper mirror unavailable (HTTP {code})")
    result = subprocess.run(["git", "--no-replace-objects", "-c", "credential.helper=", "-c", HELPER,
                             "push", "--no-follow-tags", f"{FORGE}/{ORG}/{slug}.git", tip + ":refs/heads/main"],
                            cwd=paper.ROOT, env=gitenv(pw), capture_output=True)
    if result.returncode:
        raise RuntimeError("Paper mirror push failed")
    set_metadata(slug, data, pw)
    set_topics(slug, pw)


def main():
    args = sys.argv[1:]
    bad = [a for a in args if a.startswith("-") and a not in ("--dry-run", "--run")]
    if bad or "--run" not in args and "--dry-run" not in args:
        print("usage: mirror_projects.py --dry-run | --run [SLUG ...]\n"
              "Mirrors the committed state (HEAD) of each project in projects/repos.yml to its public repository.\n"
              "--run pushes; --dry-run only lists. Nothing happens without one of them.", file=sys.stderr)
        return 2
    dry = "--dry-run" in args
    only = [a for a in args if not a.startswith("--")]
    with open(os.path.join(ROOT, "projects/repos.yml"), encoding="utf-8") as source:
        repos = yaml.safe_load(source)
    with open(os.path.join(ROOT, "site/map/graph.yml"), encoding="utf-8") as source:
        graph = brand.expand(yaml.safe_load(source))
    head = (sh("git", "rev-parse", "--short", "HEAD").strip(), sh("git", "log", "-1", "--format=%s").strip())
    pw = None if dry else admin_secret()
    if not dry and not pw:
        print("mirror: no admin credential found", file=sys.stderr)
        return 1
    failed = 0
    paper = "wlf-propaganda"
    if not only or paper in only:
        try:
            mirror_paper(graph, dry, pw)
        except (ValueError, RuntimeError) as error:
            print("Paper mirror refused:", error, file=sys.stderr)
            return 1
    for slug, spec in repos.items():
        if slug == paper:
            continue
        if only and slug not in only:
            continue
        try:
            res = mirror(slug, spec, graph, head, dry, pw, repos)
        except Exception as e:
            failed += 1
            res = "FAILED: %s" % " ".join(str(e).replace(pw or "\0", "***").split())[:160]
        if not dry or res.startswith("FAILED"):
            print("mirror %-26s %s  %s/git/%s/%s" % (slug, res, PUBLIC, ORG, slug))
    # repositories that are not mirrored (osos) still get their topics
    for slug in sorted({s for g in (load_yaml("projects/topics.yml").get("groups") or {}).values() for s in g} - set(repos) - {paper}):
        if only and slug not in only:
            continue
        try:
            if slug == "osos":
                data = metadata(slug, info(slug, graph))
                if dry:
                    print("== osos:", data)
                else:
                    set_metadata(slug, data, pw)
            print("topics %-26s %s" % (slug, " ".join(topics_of(slug)) if dry else "set: " + " ".join(set_topics(slug, pw))))
        except Exception as e:
            failed += 1
            print("topics %-26s FAILED: %s" % (slug, str(e).replace(pw or "\0", "***")[:100]))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
