"""Make your copy (design 2026-12-17, tickets W1 to W4). Stdlib only; used by server.py. AI draft, not reviewed by a person.

WHERE IT WORKS (workspace slice 2): only on the places named in an explicit allow-list in editor/config.json:
    "proposals": {"dir": "/path/for/copies", "allow": ["Sandbox", "Open science paper"],
                  "papers": {"Open science paper": {"slug": "open-science-civic-tech", "doc": "open-science-civic-tech-paper.md"}}}
The practice room ("Sandbox", guests) and open papers (invited people only, never guests). WLF is excluded from collaborative editing.
Only proposals.wlf_text=true permits isolated, checked manuscript proposals. A copy of an open paper is made from a small repository of its own
(the paper's clean text, `mirror_sync`), so the main repository gets no branches and no working folders.

W1  Your copy: a Git branch `copy/<pen-name>/<id>` of the practice room's repository, checked out as its own working folder (git worktree)
    under `dir`. The editor opens that folder as one more root ("Copy by <pen name>"), visible to its owner only. One copy per person.
W2  Propose these changes: one thread of type `change` (kind `change`) in the thread files of the sample document; it pins `base` (the commit the
    copy started from) and `head` (the commit that "Propose these changes" made on the copy, trailer `Change: request`).
W3  Each changed paragraph becomes a suggestion mark `{~~old~>new~~}{>>sXXXXXX<<}` in the practice text, made from the PINNED head, never
    from the working folder. A paragraph that both sides changed shows both wordings.
W4  `Suggested-by:` and `Change-request:` on the accept commit (server.py), and blame names the proposer.
Paragraph decisions determine wording and credit. Only a separate human assessment can establish evidence support.
"""
import contextlib, difflib, fcntl, hashlib, json, os, re, secrets, shutil, subprocess, sys, threading, time
import tempfile
from urllib.parse import unquote
from pathlib import Path

import review
import plain_texts as plain

LOCK = threading.RLock()
_depth = threading.local()


@contextlib.contextmanager
def locked(rd):
    """One lock for the registry of copies: between threads, and between this process and the daily reset (another process)."""
    with LOCK:
        if getattr(_depth, "n", 0):
            _depth.n += 1
            try: yield
            finally: _depth.n -= 1
            return
        Path(rd).mkdir(parents=True, exist_ok=True)
        with open(Path(rd) / "copies.lock", "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX); _depth.n = 1
            try: yield
            finally:
                _depth.n = 0; fcntl.flock(f, fcntl.LOCK_UN)
EVIDENCE = ("source", "result", "needs")
AFFECTS = ("main result", "abstract", "table or figure", "method", "wording")
SEP = re.compile(r"(\n[ \t]*\n\s*)")


class Refused(Exception):
    def __init__(self, msg, code=400, *, source_index=None):
        self.source_index = source_index
        super().__init__(msg); self.msg, self.code = msg, code


# Keep the broad deny for collaborative editing, reports, sandbox and history.
# Only proposal text can take the explicit exception below.
FORBIDDEN = re.compile(r"wlf", re.I)
WLF_ROOT = Path(__file__).resolve().parents[2] / "osos-projects/wlf-propaganda"
WLF_SECTIONS = frozenset({
    "01_intro.tex", "02_computional_propaganda.tex", "02_preliminaries.tex",
    "02_ptc.tex", "03_iran.tex", "03_methodology.tex", "03_twitter.tex",
    "04_dataset.tex", "05_deadend.tex", "06_analysis.tex", "07_discussion.tex",
})


def forbidden(*things):
    """Conservative detector, including encoded names and aliases into WLF."""
    for thing in things:
        s = str(thing or "")
        for _ in range(5):
            if FORBIDDEN.search(s):
                return True
            decoded = unquote(s)
            if decoded == s:
                break
            s = decoded
        else:
            return True
        if os.path.isabs(s) or isinstance(thing, Path):
            try:
                if FORBIDDEN.search(str(Path(s).resolve())):
                    return True
            except (ValueError, RuntimeError, OSError):
                return True
    return False


def _privacy_check(text):
    """Run the repository gate by reference. Never expose diagnostics or copy its list."""
    if "\0" in text or re.search(r"[@＠]\w", text):
        raise Refused("Manuscript failed privacy review", 403)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for name in ("privacy-check.sh", "privacy-words.txt"):
                src = WLF_ROOT / name
                if src.is_symlink() or not src.is_file() or not src.stat().st_size:
                    raise Refused("Privacy check unavailable", 503)
                (work / name).symlink_to(src)
            (work / "candidate.txt").write_text(text, encoding="utf-8")
            env = {"PATH": os.defpath, "HOME": tmp, "GIT_CONFIG_NOSYSTEM": "1"}
            subprocess.run(["git", "init", "-q"], cwd=work, env=env, capture_output=True,
                           timeout=5, check=True)
            # The script counts grep output even on error. Require a completed
            # nonempty scan with no diagnostics as well as a successful exit.
            result = subprocess.run(["bash", "./privacy-check.sh"], cwd=work, env=env,
                                    capture_output=True, timeout=30)
    except (OSError, UnicodeError, subprocess.SubprocessError):
        raise Refused("Privacy check unavailable", 503) from None
    if (result.returncode or result.stderr or
            not re.fullmatch(rb"(word [0-9]+: 0 file\(s\)\n)+Privacy gate: all 0\.\n", result.stdout)):
        raise Refused("Manuscript failed privacy review", 403)


def wlf_text(root, doc, *, enabled):
    """Return checked prose only for an exact, existing repository path."""
    root = Path(root)
    if root not in (WLF_ROOT, WLF_ROOT / "paper", WLF_ROOT / "latex", WLF_ROOT / "latex/sections"):
        raise Refused("Not available for this paper", 404)
    src = root / doc
    paper = src.parent == WLF_ROOT / "paper" and re.fullmatch(
        r"wlf-(?:paper-[a-z0-9]+(?:-[a-z0-9]+)*|overview|explainer|method)\.md", src.name)
    section = src.parent == WLF_ROOT / "latex/sections" and src.name in WLF_SECTIONS
    if (enabled is not True or not (paper or section) or Path(doc).is_absolute() or str(Path(doc)) != doc
            or ".." in src.parts):
        raise Refused("Not available for this paper", 404)
    try:
        if src.resolve(strict=True) != src or not src.is_file() or src.stat().st_nlink != 1:
            raise Refused("Not available for this paper", 404)
        text = src.read_text("utf-8")
    except (ValueError, RuntimeError, OSError, UnicodeError):
        raise Refused("Not available for this paper", 404) from None
    _privacy_check(text)
    clean = review.strip(text)
    if clean != text:
        _privacy_check(clean)
    return clean


def pre_accept(space, root, doc, text):
    """Revalidate the source and the actual merged result before recording acceptance."""
    if not (space or {}).get("wlf_text") and not forbidden(root, doc, Path(root) / doc):
        return
    if not space or space["main"] != Path(root) or space["docs"] != [doc]:
        raise Refused("Not available for this paper", 404)
    wlf_text(root, doc, enabled=space.get("wlf_text"))
    _privacy_check(text)
    clean = review.strip(text)
    if clean != text:
        _privacy_check(clean)


def cfg_of(cfg, sandbox_cfg, review_dir):
    """The places where "Propose a change" works: {"root": the practice room's label (kept for the old callers), "dir", "max", "spaces": {label: space}, "denied": [labels]}.
    A space: {"label", "kind": "sandbox"|"paper"|"plain", "path": where copies start from, "main": the real folder, "docs": [files], "doc": the first, "slug"}. None when there is none."""
    p = cfg.get("proposals")
    if not p:
        return None
    pd = p if isinstance(p, dict) else {}
    roots = {r["label"]: r for r in cfg.get("roots", [])}
    private = set(cfg.get("private_roots", [])) | set(cfg.get("blind_roots", []))
    cdir = Path(pd.get("dir") or Path(review_dir).parent / "osos-copies")
    allow = list(pd.get("allow") or ([sandbox_cfg["root"]] if sandbox_cfg else []))
    spaces, denied = {}, []
    for label in allow:
        r = roots.get(label)
        meta = (pd.get("papers") or {}).get(label) or {}
        if label == plain.LABEL:
            space = plain.room(cfg, review_dir, cdir)
            if space and label not in private and not forbidden(space["main"], cdir):
                spaces[label] = space
            elif cfg.get("features", {}).get("farsi_texts") is True:
                denied.append(label)
            continue
        if not r or label in private or meta.get("slug") == plain.SLUG:
            denied.append(label); continue
        main, doc = Path(r["path"]), meta.get("doc")
        practice = sandbox_cfg and label == sandbox_cfg["root"]
        if forbidden(label, main, meta.get("slug"), doc, r.get("bib"), main / (doc or "")):
            try:
                if (practice or r.get("bib") or not doc or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", meta.get("slug") or "")
                        or str(main) != str(r["path"]) or forbidden(cdir)):
                    raise Refused("Unavailable")
                wlf_text(main, doc, enabled=pd.get("wlf_text"))
            except Refused:
                denied.append(label); continue
            spaces[label] = {"label": label, "kind": "paper", "main": main, "docs": [doc],
                             "doc": doc, "slug": meta["slug"], "wlf_text": True,
                             "path": cdir / "_mirror" / "isolated"}
        elif practice:
            spaces[label] = {"label": label, "kind": "sandbox", "path": Path(r["path"]), "main": Path(r["path"]), "docs": None, "doc": None, "slug": None}
        elif meta.get("slug") and meta.get("doc"):
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", meta["slug"]) or not manuscript(meta["doc"]):
                denied.append(label); continue
            spaces[label] = {"label": label, "kind": "paper", "path": cdir / "_mirror" / meta["slug"], "main": Path(r["path"]), "docs": [meta["doc"]], "doc": meta["doc"], "slug": meta["slug"]}
            version = meta.get("released_version")
            if type(version) is int and version > 0:
                spaces[label]["released_version"] = version
        else:
            denied.append(label)
    if not spaces:
        return None
    return {"root": sandbox_cfg["root"] if sandbox_cfg and sandbox_cfg["root"] in spaces else None, "dir": cdir, "max": int(pd.get("max", 100)), "spaces": spaces, "denied": denied}


def _git(cwd, *a, check=True, env=None):
    r = subprocess.run(["git", "-C", str(cwd), "-c", "commit.gpgsign=false", *a], capture_output=True, text=True,
                       env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **(env or {})})
    if check and r.returncode:
        raise Refused("Repository unavailable.", 503)
    return r


def slug(n):
    return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-") or "writer"


# ---- the registry of copies: review_dir/copies.json ------------------------------------------------------------------------------
def _file(rd):
    return Path(rd) / "copies.json"


def load(rd):
    try:
        records = json.loads(_file(rd).read_text())
    except FileNotFoundError:
        return {}
    if not isinstance(records, dict) or any(
            not label or label in (".", "..") or "/" in label or "\\" in label or not isinstance(c, dict)
            for label, c in records.items()):
        raise Refused("Copy registry unavailable.", 503)
    return records


def _save(rd, d):
    import marks
    marks.atomic(_file(rd), json.dumps(d, indent=1).encode())


def kind_of(c):
    return c.get("kind") or "sandbox"


def mine(reg, uid, root=None):
    for label, c in reg.items():
        if c["uid"] == uid and (root is None or c.get("root") == root):
            return label, c
    return None, None


def manuscript(name):
    return isinstance(name, str) and bool(re.fullmatch(r"[\w-][\w.\-]*\.md", name))


def canonical(path):
    try:
        return path.is_absolute() and path.resolve() == path
    except (OSError, RuntimeError, ValueError):
        return False


def paper_location(pc, space, record, *, released=False):
    """Match the server-issued worktree and mirror before trusting stored paths."""
    if not space or not pc.get("dir") or not manuscript(space.get("doc")):
        return False
    if record.get("kind") == "independent":
        key = record.get("branch", "")
        if not re.fullmatch("[a-f0-9]{32}", key):
            return False
        path = Path(pc["dir"]) / "_papers" / key
        doc = "paper.md"
    else:
        key = record.get("id", "")
        if not re.fullmatch("[a-f0-9]{6}", key):
            return False
        path = Path(pc["dir"]) / key
        doc = space["doc"]
        mirror = space["path"]
        if released:
            mirror = mirror.parent / "released" / space["slug"]
        if record.get("root_path") != str(mirror) or not canonical(mirror):
            return False
    return (not space.get("wlf_text") and record.get("root") == space["label"]
            and record.get("slug") == space["slug"] and record.get("doc") == doc
            and record.get("dir") == str(path) and canonical(path / doc)
            and not forbidden(path, doc, space["label"], space["slug"], record.get("root_path")))


MISSING_RELEASE = ("We can’t make your copy because the released version of this paper is missing. "
                   "The paper owner needs to check the release tag. Please try again later.")


def released_text(sp):
    """Only the operator's release pin. HEAD and uncommitted changes may be private."""
    doc = sp["doc"]
    version = sp.get("released_version")
    if (not manuscript(doc) or type(version) is not int or version <= 0 or sp.get("wlf_text")
            or forbidden(sp["label"], sp["slug"], sp["main"], sp["main"] / doc)):
        raise Refused("Released manuscript unavailable", 404)
    ref = f"refs/tags/paper/{sp['slug']}/v{version}:./{doc}"
    result = _git(sp["main"], "show", ref, check=False)
    if result.returncode or not result.stdout.strip():
        raise Refused(MISSING_RELEASE, 503)
    return review.strip(result.stdout)


def mirror_sync(sp, *, released=False):
    """The open paper's clean text (review marks taken out) as a repository of its own. Copies start from it, so nothing is added to the main repository.
    Returns the commit the copies of this moment start from."""
    if sp.get("kind") == "plain":
        mirror = sp["path"]
        if (sp["docs"] != [plain.DOC] or sp["doc"] != plain.DOC or sp["slug"] != plain.SLUG
                or not plain.canonical(sp["main"]) or mirror.resolve() != mirror
                or (mirror / plain.DOC).is_symlink()):
            raise Refused("Unavailable", 404)
    isolated = sp.get("wlf_text") is True
    if isolated:
        if sp["docs"] != [sp["doc"]]:
            raise Refused("Unavailable", 404)
        clean = wlf_text(sp["main"], sp["doc"], enabled=True)
        # No shared history between manuscript snapshots or sibling files.
        md = Path(sp["path"]).with_name("isolated-" + secrets.token_hex(16))
        if forbidden(md):
            raise Refused("Unavailable", 404)
        md.mkdir(parents=True, mode=0o700)
        sp["path"] = md
        (md / sp["doc"]).parent.mkdir(parents=True, exist_ok=True)
        (md / sp["doc"]).write_text(clean, "utf-8")
    elif forbidden(sp["label"], sp["main"], sp["slug"], *sp["docs"],
                   *(Path(sp["main"]) / d for d in sp["docs"])):
        raise Refused("Not available for this paper", 404)
    md = Path(sp["path"])
    if not canonical(md) or forbidden(md):
        raise Refused("Unavailable mirror", 404)
    md.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not (md / ".git").exists():
        _git(md, "init", "-q", "-b", "main")
    for doc in ([] if isolated else sp["docs"]):
        src = Path(sp["main"]) / doc
        if (not manuscript(doc) or not canonical(src) or not src.is_file()
                or not canonical(md / doc)):
            raise Refused("The paper is not there", 404)
        text = released_text(sp) if released else review.strip(src.read_text("utf-8"))
        (md / doc).write_text(text, "utf-8")
    where = ("version " + str(sp["released_version"]) if released else
             _git(sp["main"], "rev-parse", "--short", "HEAD", check=False).stdout.strip() or "the editor")
    if set(_git(md, "ls-files", "-z").stdout.split("\0")) - {"", *sp["docs"]}:
        raise Refused("Unavailable mirror", 404)
    _git(md, "add", "--", *sp["docs"])
    if _git(md, "diff", "--cached", "--quiet", check=False).returncode or _git(md, "rev-parse", "--verify", "-q", "HEAD", check=False).returncode:
        _git(md, "commit", "-q", "-m", "The paper's text as of " + where, env={"GIT_AUTHOR_NAME": "OSOS editor", "GIT_AUTHOR_EMAIL": "editor@osos.local", "GIT_COMMITTER_NAME": "OSOS editor", "GIT_COMMITTER_EMAIL": "editor@osos.local"})
    return _git(md, "rev-parse", "HEAD").stdout.strip()


def create(rd, pc, root_path, root_label, uid, pen, space=None):
    """W1. Returns (label, record, created). One open copy per person and place. `space` is the entry of pc["spaces"]; `root_path` is where the copy starts from."""
    if space and space.get("wlf_text") is True:
        if (pc["spaces"].get(root_label) is not space or Path(root_path) != space["path"]
                or forbidden(root_path) or space["docs"] != [space["doc"]]):
            raise Refused("Unavailable", 404)
        clean = wlf_text(space["main"], space["doc"], enabled=True)
        if (_git(root_path, "ls-tree", "-r", "--name-only", "HEAD").stdout != space["doc"] + "\n"
                or show(root_path, "HEAD", space["doc"]) != clean):
            raise Refused("Unavailable", 404)
    elif forbidden(root_label, root_path) or (space and forbidden(space["label"], space["main"], space.get("slug"), *(space.get("docs") or []))):
        raise Refused("Not available for this paper", 404)
    with locked(rd):
        reg = load(rd)
        label, c = mine(reg, uid, root_label)
        if c and Path(c["dir"]).is_dir():
            if (Path(c["root_path"]) != Path(root_path) or not canonical(Path(c["dir"]))
                    or Path(c["dir"]) != Path(pc["dir"]) / c["id"]):
                raise Refused("Unavailable copy", 404)
            return label, c, False
        if c:
            reg.pop(label)
        if len([1 for x in reg.values() if x.get("root") == root_label]) >= (20 if (space or {}).get("kind") == "paper" else pc["max"]):
            raise Refused("There are too many copies open for now. Try again later.", 503)
        cid = secrets.token_hex(3)
        label = "Copy by " + pen.replace("/", "∕")
        if label in reg:
            label += " " + cid
        if label in reg or label in pc.get("spaces", {}) or forbidden(label):
            raise Refused("Copy unavailable.", 409)
        branch = f"copy/{slug(pen)}/{cid}"
        wdir = Path(pc["dir"]) / cid
        if not canonical(wdir) or wdir.exists() or forbidden(wdir):
            raise Refused("Copy unavailable.", 503)
        Path(pc["dir"]).mkdir(mode=0o700, parents=True, exist_ok=True)
        base = _git(root_path, "rev-parse", "HEAD").stdout.strip()
        _git(root_path, "worktree", "add", "-q", "-b", branch, str(wdir), base)
        ident = {"GIT_AUTHOR_NAME": pen, "GIT_AUTHOR_EMAIL": f"{slug(pen)}@editor.osos.local", "GIT_COMMITTER_NAME": "OSOS editor", "GIT_COMMITTER_EMAIL": "editor@osos.local"}
        for f in _git(wdir, "ls-files", "-z", "--", "*.md").stdout.rstrip("\0").split("\0"):
            if not f:
                continue
            p = wdir / f
            if (not p.is_relative_to(wdir) or not canonical(p)
                    or not (space or {}).get("wlf_text") and forbidden(p)
                    or space and space["kind"] == "paper" and f != space["doc"]):
                raise Refused("Unavailable manuscript", 404)
            t = p.read_text("utf-8")
            s = review.strip(t)
            if s != t:
                p.write_text(s, "utf-8")
        _git(wdir, "add", "-A")
        _git(wdir, "commit", "-q", "--allow-empty", "-m", "Your copy starts here\n\nChange: copy\nMade-by: person", env=ident)
        c = {"id": cid, "uid": uid, "pen": pen, "root": root_label, "kind": (space or {}).get("kind") or "sandbox", "doc": (space or {}).get("doc"), "slug": (space or {}).get("slug"),
             "root_path": str(root_path), "dir": str(wdir), "branch": branch, "base": base,
             "start": _git(wdir, "rev-parse", "HEAD").stdout.strip(), "created": review.now(), "change": None}
        if (space or {}).get("base_version"):
            c["base_version"] = space["base_version"]
        reg[label] = c
        _save(rd, reg)
        return label, c, True


def practice_threads(rd):
    """The thread files of the practice room and of every copy: a disposable store (no Git history), deleted with the room."""
    return Path(rd) / "practice-threads"


def discard(rd, label, *, expected=None):
    """"Throw my copy away": the working folder, the branch and its threads. The main text and other copies are not touched.
    Returns True when everything is gone. When something could not be removed the entry stays in the registry, so the next cleanup tries again."""
    with locked(rd):
        reg = load(rd); c = reg.get(label)
        if not c:
            return True
        key = c.get("id", "")
        path = Path(c["dir"])
        if (expected is not None and c != expected or not re.fullmatch("[a-f0-9]{6}", key)
                or path.name != key or not canonical(path) or not canonical(Path(c["root_path"]))
                or forbidden(path, c["root_path"])
                or not re.fullmatch(r"copy/[a-z0-9-]+/" + key, c["branch"])):
            return False
        ok = True
        # Only Git may remove a registered worktree. Never recursively
        # delete an arbitrary directory if Git does not recognise it.
        _git(c["root_path"], "worktree", "remove", "--force", c["dir"], check=False)
        if path.exists():
            return False
        _git(c["root_path"], "worktree", "prune", check=False)
        b = _git(c["root_path"], "branch", "-D", c["branch"], check=False)
        if b.returncode and _git(c["root_path"], "rev-parse", "--verify", "-q", "refs/heads/" + c["branch"], check=False).returncode == 0:
            ok = False
        for d in (practice_threads(rd) / label, Path(rd) / "threads" / label):
            shutil.rmtree(d, ignore_errors=True)
            if d.exists(): ok = False
        if ok:
            reg.pop(label, None); _save(rd, reg)
        else:
            sys.stderr.write(f"copy {label}: cleanup incomplete, will be tried again\n")
        return ok


def discard_uids(rd, uids):
    """Returns the number of copies removed; the ones that could not be removed stay registered (swept again by sweep())."""
    with locked(rd):
        reg = load(rd)
        return sum(1 for l, c in list(reg.items()) if kind_of(c) == "sandbox" and c["uid"] in uids and discard(rd, l))


def sweep(rd, live_uids):
    """Copies whose owner is gone (expired, revoked): the retry of a cleanup that failed earlier."""
    with locked(rd):
        reg = load(rd)
        return sum(1 for l, c in list(reg.items()) if kind_of(c) == "sandbox" and c["uid"] not in live_uids and discard(rd, l))   # copies of an open paper are not the room's to sweep


def practice_clear(rd):
    """Empty the disposable store of the practice room and of its copies; the threads of a copy of an open paper stay. Returns the folders that could not be removed."""
    keep = {l for l, c in load(rd).items() if kind_of(c) != "sandbox"}
    st = practice_threads(rd); bad = []
    if st.is_dir():
        for d in st.iterdir():
            if d.name not in keep:
                shutil.rmtree(d, ignore_errors=True)
                if d.exists(): bad.append(d.name)
        if not keep and not any(st.iterdir()):
            shutil.rmtree(st, ignore_errors=True)
    return bad


def wipe(rd):
    """Daily reset of the practice room: every copy goes with its threads (the repository is made again by sandbox.reset). Raises when something is left."""
    with locked(rd):
        reg = load(rd); bad = []
        for label, c in reg.items():
            if kind_of(c) == "sandbox" and not discard(rd, label):   # the daily reset of the practice room leaves copies of open papers alone
                bad.append(label)
        bad += practice_clear(rd)
        if bad:
            raise Refused("Cleanup incomplete: " + ", ".join(bad), 500)
        n = len([1 for c in reg.values() if kind_of(c) == "sandbox"])
        _save(rd, {l: c for l, c in load(rd).items() if kind_of(c) != "sandbox"})
        return n


def update_entry(rd, label, **kw):
    """Change one registry entry under the lock; returns the new entry, or None when the copy is gone."""
    with locked(rd):
        reg = load(rd)
        if label not in reg:
            return None
        reg[label].update(kw); _save(rd, reg)
        return reg[label]


# ---- paragraphs ------------------------------------------------------------------------------------------------------------------
def blocks(text):
    """(blocks, separators): text == the two interleaved, exactly"""
    parts = SEP.split(text)
    return parts[0::2], parts[1::2]


def join(bl, seps):
    out = []
    for i, b in enumerate(bl):
        out.append(b)
        if i < len(seps): out.append(seps[i])
    return "".join(out)


def norm(b):
    return " ".join(review.strip(b).split())


def show(rd_or_root, rev, rel):
    r = _git(rd_or_root, "show", f"{rev}:{rel}", check=False)
    return r.stdout if r.returncode == 0 else ""


def md_changed(wdir, base, head):
    return [f for f in _git(wdir, "diff", "--name-only", "--no-renames", base, head, "--", "*.md").stdout.splitlines() if f]


def _key(rel, before, after, seen):
    """A stable name of a changed paragraph: the same change keeps the same key whatever else is changed in the copy (the number on the screen does not)."""
    k = hashlib.sha1(("%s\0%s\0%s" % (rel, norm(before), norm(after))).encode()).hexdigest()[:10]
    seen[k] = seen.get(k, 0) + 1
    return k if seen[k] == 1 else "%s-%d" % (k, seen[k])


def units(base_clean, head_clean, plain, rel="", *, exact=False):
    """The changed paragraphs of a copy against its base, in paper words: [{n, key, kind, before, after, bi, cj}] (n starts at 1; key is stable)."""
    B, _ = blocks(base_clean); C, _ = blocks(head_clean)
    nb, nc = (B, C) if exact else ([norm(x) for x in B], [norm(x) for x in C])
    out, seen = [], {}
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, nb, nc, autojunk=False).get_opcodes():
        if op == "equal": continue
        for k in range(max(i2 - i1, j2 - j1)):
            bi = i1 + k if i1 + k < i2 else None
            cj = j1 + k if j1 + k < j2 else None
            u = {"kind": "sub" if bi is not None and cj is not None else "add" if cj is not None else "del", "bi": bi, "cj": cj,
                 "before": plain(B[bi]) if bi is not None else "", "after": plain(C[cj]) if cj is not None else "",
                 "links_before": links_of(B[bi]) if bi is not None else [], "links_after": links_of(C[cj]) if cj is not None else []}
            u["key"] = _key(rel, u["before"] + "".join(u["links_before"]), u["after"] + "".join(u["links_after"]), seen)
            if exact:
                u["gap"] = i2
            out.append(u)
    for n, u in enumerate(out, 1):
        u["n"] = n
    return out


LINK = re.compile(r"\]\(\s*([^)\s]+)")


def links_of(raw):
    """the link destinations of a paragraph (the paper words hide them, so a changed destination is shown separately)"""
    return LINK.findall(review.strip(raw))


def fingerprint(base, keys):
    return hashlib.sha1((base + "\0" + "\0".join(keys)).encode()).hexdigest()[:16]


def _head_to_base(B, C):
    nb, nc = [norm(x) for x in B], [norm(x) for x in C]
    m = {}
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, nb, nc, autojunk=False).get_opcodes():
        if op == "equal":
            for k in range(i2 - i1): m[j1 + k] = i1 + k
        else:
            for k in range(min(i2 - i1, j2 - j1)): m[j1 + k] = i1 + k
    return m


def plan(base_clean, head_clean, main_raw, plain, new_id=None, rel="", skip=()):
    """The marked text of the practice document and the suggestions, from the pinned head.
    Returns (new_main_text, items); an item: {n, id, kind, old, new, mark, conflict, solo, unplaced, theirs, mine}.
    - A paragraph that both the copy and the main text changed is a conflict: the mark offers the copy's words in place of the main text's.
    - `solo` items need their own decision and are not part of "Accept all": conflicts, and words offered beside a paragraph that holds other people's marks.
    - An `unplaced` item has no mark in the text (a deletion over a paragraph that holds other people's marks): it can only be kept as it is or declined."""
    new_id = new_id or (lambda: "s" + secrets.token_hex(3))
    B, _ = blocks(base_clean); C, _ = blocks(head_clean); M, seps = blocks(main_raw)
    nb, nm = [norm(x) for x in B], [norm(x) for x in M]
    where = {}   # B index -> (M index, same text?)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, nb, nm, autojunk=False).get_opcodes():
        if op == "equal":
            for k in range(i2 - i1): where[i1 + k] = (j1 + k, True)
        elif op == "replace" and i2 - i1 == j2 - j1:
            for k in range(i2 - i1): where[i1 + k] = (j1 + k, False)
    h2b = _head_to_base(B, C)
    repl, after, items = {}, {}, []

    def at_for(cj):   # the main paragraph after which an added paragraph goes: the counterpart of the nearest paragraph before it in the copy, changed or not
        for k in range(cj - 1, -1, -1):
            bi = h2b.get(k)
            if bi is not None and bi in where: return where[bi][0]
        return -1

    def add_after(at, text, sid):
        after.setdefault(at, []).append("{++%s++}{>>%s<<}" % (text.rstrip(), sid))
    for u in units(base_clean, head_clean, plain, rel):
        if u["key"] in skip:
            continue   # already sent and still waiting, or already accepted
        bi, cj = u["bi"], u["cj"]
        mi, same = where.get(bi, (None, False)) if bi is not None else (None, False)
        if cj is not None and bi is not None and mi is not None and not same and norm(M[mi]) == norm(C[cj]):
            continue   # both sides made the same change: nothing to decide
        if bi is None:   # an added paragraph
            sid = new_id(); add_after(at_for(cj), C[cj], sid)
            items.append({**u, "id": sid, "old": "", "new": u["after"], "mark": "{++%s++}" % C[cj].rstrip(), "conflict": False, "solo": False, "unplaced": False})
            continue
        if cj is None:   # a deleted paragraph
            if mi is None:
                continue   # the main text dropped it already: nothing is left to decide
            sid = new_id()
            if review.RE.search(M[mi]):   # other people's marks sit in it: nothing can wrap it. It is kept as an item to keep or decline, never silently dropped
                items.append({**u, "id": sid, "old": plain(M[mi]), "new": "", "mark": None, "conflict": True, "solo": True, "unplaced": True, "theirs": plain(M[mi]), "mine": ""})
                continue
            core = M[mi].rstrip()
            repl[mi] = "{--%s--}{>>%s<<}" % (core, sid) + M[mi][len(core):]
            items.append({**u, "id": sid, "old": plain(M[mi]), "new": "", "mark": "{--%s--}" % core, "conflict": not same, "solo": not same, "unplaced": False,
                          "theirs": plain(M[mi]) if not same else None, "mine": "" if not same else None})
            continue
        if mi is None:   # the main text dropped or rewrote it beyond recognition: offered as an added paragraph
            sid = new_id(); at = max([v[0] for k, v in where.items() if k < bi] or [-1])
            add_after(at, C[cj], sid)
            items.append({**u, "id": sid, "old": "", "new": u["after"], "mark": "{++%s++}" % C[cj].rstrip(), "conflict": True, "solo": True, "unplaced": False, "theirs": "", "mine": u["after"], "beside": True})
            continue
        if review.RE.search(M[mi]):   # the main text's paragraph holds other people's marks: a mark cannot sit inside a mark, so the copy's words are offered as an added paragraph beside it
            sid = new_id(); add_after(mi, C[cj], sid)
            items.append({**u, "id": sid, "old": "", "new": u["after"], "mark": "{++%s++}" % C[cj].rstrip(), "conflict": True, "solo": True, "unplaced": False, "theirs": plain(M[mi]), "mine": u["after"], "beside": True})
            continue
        core = M[mi].rstrip(); sid = new_id(); mk = "{~~%s~>%s~~}" % (core, C[cj].rstrip())
        repl[mi] = mk + "{>>%s<<}" % sid + M[mi][len(core):]
        items.append({**u, "id": sid, "old": plain(M[mi]), "new": u["after"], "mark": mk, "conflict": not same, "solo": not same, "unplaced": False,
                      "theirs": plain(M[mi]) if not same else None, "mine": u["after"] if not same else None})
    out = ["\n\n".join(after[-1]) + "\n\n"] if -1 in after else []
    for i, b in enumerate(M):
        piece = repl.get(i, b); last = i >= len(seps)
        if after.get(i):
            # Declining an addition must recover the exact manuscript ending,
            # including a final paragraph with no trailing newline.
            core = piece.rstrip() if last else piece
            out += [core, "\n\n" if last else seps[i], "\n\n".join(after[i]), piece[len(core):] if last else seps[i]]
        else:
            out += [piece, "" if last else seps[i]]
    return "".join(out), items


def _gap_before(text, pos):
    return pos == 0 or re.search(r"\n[ \t]*\n\s*\Z", text[:pos]) is not None


def apply(text, decisions, *, replacements=None):
    """The decision renderer for the marks of a change request: {id: True (accept) / False (decline)}. A paragraph that goes away takes its separator with it,
    so accepting or declining every mark gives back exactly the text without a gap or a doubled blank line."""
    out, pos = [], 0
    for m in review.RE.finditer(text):
        if m.group(5) is not None or m.group(7) is not None:
            continue
        nxt = review.ID_MARK.match(text, m.end())
        if not nxt or nxt.group(1) not in decisions:
            continue
        acc = decisions[nxt.group(1)]
        if replacements and nxt.group(1) in replacements:
            rep = replacements[nxt.group(1)]
        elif m.group(1) is not None: rep = m.group(1) if acc else ""
        elif m.group(2) is not None: rep = "" if acc else m.group(2)
        else: rep = m.group(4) if acc else m.group(3)
        out.append(text[pos:m.start()]); pos = nxt.end()
        if rep:
            out.append(rep); continue
        gap = SEP.match(text, pos)
        if gap and _gap_before(text, m.start()):
            pos = gap.end()
        elif not text[pos:].strip() and _gap_before(text, m.start()) and out and m.start():
            out[-1] = re.sub(r"\n[ \t]*\n\s*\Z", "", out[-1])
    out.append(text[pos:])
    return "".join(out)


def unmark(text, ids):
    """The text with the given suggestions taken back (declined, with their marks removed): what the main text was before they were offered."""
    return apply(text, {i: False for i in ids})


def mark_of(text, sid):
    """the exact mark of a suggestion in the text (without its id mark), or None"""
    for m in review.RE.finditer(text):
        if m.group(5) is not None or m.group(7) is not None:
            continue
        nxt = review.ID_MARK.match(text, m.end())
        if nxt and nxt.group(1) == sid:
            return m.group(0)
    return None


# ---- the form, W2 ---------------------------------------------------------------------------------------------------------------
def one_line(s, n):
    return " ".join(str(s or "").split())[:n]


def valid_link(url):
    from urllib.parse import urlsplit
    try:
        parts = urlsplit(url)
        return bool(parts.scheme in ("http", "https") and parts.hostname and parts.port != 0
                    and parts.username is None and not re.search(r"""[\s\\<>"'\x00-\x1f\x7f]""", url))
    except ValueError:
        return False


def check_form(d, keys, warn):
    """Validate the "Propose these changes" form. `keys` are the stable names of the changed paragraphs in order; `warn(text)` is the privacy check (handles, word list).
    Returns the clean fields or raises Refused. Required: what changed (one line), and per claim its sentence, its evidence or the honest "needs evidence", and
    at least one changed paragraph it belongs to (named by key, never by position)."""
    summary = one_line(d.get("summary"), 300)
    if not summary:
        raise Refused("Say in one line what you changed.")
    wording = d.get("wording_only", False)
    if type(wording) is not bool:
        raise Refused("Check the proposal fields.")
    claims = []
    items = d.get("claims") or []
    if not isinstance(items, list) or len(items) > 100 or not isinstance(d.get("affects", []), list):
        raise Refused("Check the proposal fields.")
    key_set = set(keys)
    for index, c in enumerate(items):
        if not isinstance(c, dict):
            raise Refused("Check the proposal fields.")
        st = one_line(c.get("statement"), 300)
        if not st:
            raise Refused("Each claim needs a sentence. Remove the empty claim or write it.")
        ev = c.get("evidence")
        if ev not in EVIDENCE:
            raise Refused("Say for each claim: a source or a link, a result in this paper, or that it still needs evidence.")
        src, url, settle = one_line(c.get("source"), 300), one_line(c.get("source_url"), 300), one_line(c.get("settle"), 300)
        if ev == "source" and not (src or url):
            raise Refused('A claim with a source needs the source or a link. If you have none, choose "It still needs evidence".', source_index=index)
        if ev == "result" and not src:
            raise Refused('Say which result of this paper the claim rests on, or choose "It still needs evidence".', source_index=index)
        if ev == "source" and not url and re.match(r"(?:https?:|www\.|//|[a-z][\w+.-]*://)", src, re.I):
            src, url = "", src
        if url and not valid_link(url):
            raise Refused("Enter a full http:// or https:// link without spaces, or a plain reference.", source_index=index)
        if any(t and warn(t) for t in (src, url)):
            raise Refused("Remove private details and account links from this source.", 422, source_index=index)
        sel = c.get("paragraphs")
        sel = [str(x) for x in sel] if isinstance(sel, list) else []
        if not sel:
            raise Refused("Choose at least one paragraph for this claim.")
        selected = set(sel)
        if not selected <= key_set:
            raise Refused("Your copy changed. Check which paragraphs each claim belongs to.", 409)
        claims.append({"statement": st, "evidence": ev, "source": src if ev != "needs" else "", "source_url": url if ev == "source" else "", "settle": settle if ev == "needs" else "",
                       "paragraphs": [k for k in keys if k in selected]})
    if wording and claims:
        raise Refused('You ticked "Only wording": remove the claims, or untick it.')
    if not wording and not claims:
        raise Refused('Add a claim, or tick "Only wording: no new claim".')
    affects = [a for a in (d.get("affects") or []) if a in AFFECTS]
    ai = d.get("ai", False)
    model = d.get("ai_model", "")
    if (type(ai) is not bool or not isinstance(model, str) or len(model) > 80
            or (model and not ai) or any(k in d for k in (
                "uid", "author", "test_account", "made_by", "reviewed", "checked_by"))):
        raise Refused("Check the AI disclosure.")
    model = one_line(model, 80)
    for t in [summary, model] + [x for c in claims for x in (c["statement"], c["settle"])]:
        if t and warn(t):
            raise Refused("This looks like it holds a handle, a link to an account, or a word from the private list. Take it out and send again.", 422)
    return {"summary": summary, "claims": claims, "affects": affects, "wording_only": wording, "ai": ai, "ai_model": model}


def claim_revision(change, claim):
    """Pin one statement and its submitted source to the current proposal round."""
    rounds = change.get("submissions") or []
    if not rounds or not rounds[-1].get("head") or not change.get("id"):
        return None
    submission = rounds[-1]
    if (not claim.get("statement") or claim["statement"] not in submission.get("claims", [])
            or change.get("head", submission["head"]) != submission["head"]):
        return None
    fields = {k: claim.get(k) for k in ("statement", "evidence", "source", "source_url",
                                         "settle", "paragraphs", "supports", "unmapped")}
    data = [change["id"], change.get("docs"), len(rounds), submission["head"], fields]
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def claim_state(claim, change):
    """Ignore legacy state, which described the edits. Never infer a verdict from them."""
    a = claim.get("assessment")
    if (not isinstance(a, dict) or a.get("by") != "person"
            or any(not isinstance(a.get(k), str) or not a[k].strip()
                   for k in ("reviewer", "at", "reason", "revision"))
            or a["reviewer"] == change.get("uid") or a["revision"] != claim_revision(change, claim)):
        return "open"
    verdict = a.get("verdict")
    evidence = claim.get("evidence")
    if evidence == "needs":
        return "needs" if verdict == "needs" else "open"
    if evidence == "source" and not (claim.get("source") or claim.get("source_url")):
        return "open"
    if evidence == "result" and not claim.get("source"):
        return "open"
    if evidence in ("source", "result") and verdict in ("supported", "unsupported"):
        return verdict
    return "open"


def current_claims(change):
    """Each submission appends claims. Superseded rounds stay in history, off the queue."""
    claims = change.get("claims", [])
    rounds = change.get("submissions") or []
    return claims[sum(len(s.get("claims", [])) for s in rounds[:-1]):]


def refresh(th, cid):
    """Update editorial outcomes separately from the evidence projection."""
    t = th.get(cid)
    if not t or t.get("kind") != "change":
        return
    sugg = {s: th[s] for s in t.get("suggestions", []) if s in th}
    for c in t.get("claims", []):
        c["state"] = claim_state(c, t)
        c["accepted_supports"] = [s for s in c.get("supports", []) if s in sugg and sugg[s]["status"] == "accepted"]
    sts = [x["status"] for x in sugg.values()]
    t["status"] = "open" if not sts or any(x == "open" for x in sts) else "decided"


def records(t):
    """Private candidates for separate promotion. Recheck even old, unrefreshed YAML.

    A human assessment alone cannot publish text. All its paragraphs must also
    have landed as submitted. The promotion tool verifies each actual suggestion.
    """
    out = []
    for c in t.get("claims", []):
        verdict = claim_state(c, t)
        if verdict not in ("supported", "needs"):
            continue
        refs = c.get("supports")
        if (t.get("status") != "decided" or not refs or c.get("unmapped")
                or refs != c.get("accepted_supports") or refs != c["assessment"].get("landed")
                or not set(refs) <= set(t["submissions"][-1].get("suggestions", []))):
            continue
        if verdict == "needs":
            out.append({"check": {"kind": "proof-needed", "text": c["statement"], "settle": c.get("settle") or "", "state": "open", "refs": refs}})
        else:
            out.append({"claim": {"statement": c["statement"], "source": c.get("source") or "", "source_url": c.get("source_url") or "", "refs": refs,
                                  "note": "a change request of " + t.get("author", "a proposer")}})
    return out


def anchored_units(base, submitted, doc):
    """Keep Markdown, links and spacing verbatim. Additions anchor to a gap."""
    blocks_before, _ = blocks(base)
    items = units(base, submitted, lambda x: x, doc, exact=True)
    for u in items:
        i = u["gap"] if u["bi"] is None else u["bi"]
        j = i if u["bi"] is None else i + 1
        u.update(status="open", quote=u["before"], left=blocks_before[i-1] if i else None,
                 right=blocks_before[j] if j < len(blocks_before) else None)
    return {u["key"]: u for u in items}


def locate(parts, u):
    if u["kind"] == "add":
        padded = [None, *parts, None]
        hits = [i for i in range(len(parts)+1)
                if padded[i:i+2] == [u["left"], u["right"]]]
    else:
        hits = [i for i, part in enumerate(parts) if part == u["quote"]]
    return hits[0] if len(hits) == 1 else None


def land(text, items):
    """Resolve against one snapshot, then splice backwards in submission order."""
    parts, separators = blocks(text)
    edits = []
    for u in items:
        i = locate(parts, u)
        if i is None:
            raise Refused("Lost its place. Choose where this belongs.", 409)
        edits.append((i, u))
    for i, u in reversed(edits):
        if u["kind"] == "del":
            parts.pop(i)
            if separators:
                separators.pop(min(i, len(separators)-1))
        elif u["kind"] == "add":
            parts.insert(i, u["after"])
            separators.insert(i, "\n\n")
        else:
            parts[i] = u["after"]
    result = join(parts, separators)
    if blocks(result)[0] != parts or result == text:
        raise Refused("Paragraph boundaries changed. Review again.", 409)
    return result


def numbered(th, change, previous, title):
    """Called under Threads.update, one canonical document per paper.
    The number belongs to the thread, including a withdrawal stub, never to a copy.
    Keep the ordered references, including unchanged paragraphs, for each round.
    """
    change["number"] = (previous or {}).get("number") or 1 + max(
        (x.get("number", 0) for x in th.values() if x["kind"] == "change"), default=0)
    change["title"] = title
    change["submissions"][-1]["parts"] = [i for i in change["suggestions"]
                                         if th[i]["status"] != "withdrawn"]


def parts(th, change):
    return [th[i] for i in change.get("suggestions", []) if i in th and th[i]["status"] != "withdrawn"]


def outcome(th, change):
    rows = parts(th, change)
    states = [s["state"] for row in rows for s in row.get("sentences", [{"state": row["status"]}])]
    total = len(states)
    accepted = states.count("accepted")
    state = change["status"]
    if state == "decided":
        state = "declined" if not accepted else "accepted" if accepted == total else "partial"
    return state, accepted, total


def round_parts(th, sub):
    """Use the submission's own suggestions, including ones since replaced."""
    return {th[i]["key"]: th[i] for i in sub.get("parts", sub["suggestions"]) if i in th}


def round_wording(row, proposed):
    words = row["new_plain" if proposed else "old_plain"]
    links = row.get("links_after" if proposed else "links_before", [])
    return "\n".join([words, *links])


def rounds(th, change):
    """Diff adjacent submissions by stable key, then pair edits of the same original.
    If an edit is dropped entirely, the new side is the original wording.
    """
    previous = {}
    for sub in change["submissions"]:
        current = round_parts(th, sub)
        dropped = [row for key, row in previous.items() if key not in current]
        changes = []
        for key, row in current.items():
            if key in previous:
                continue
            old = next((p for p in dropped if p["old_plain"] == row["old_plain"]), None)
            if old:
                dropped.remove(old)
            changes.append((row["para"], round_wording(old, True) if old else round_wording(row, False), round_wording(row, True)))
        changes.extend((r["para"], round_wording(r, True), round_wording(r, False)) for r in dropped)
        yield sub, changes
        previous = current
