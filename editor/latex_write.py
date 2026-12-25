"""Opt-in Git paper roots. Only authors can directly change the shared source tree."""
import base64
import datetime
import hashlib
from pathlib import Path
import re
import time

import auth
import features
import proposals
import review
import tex_compile

ROUTES = {"/api/latex", "/api/collab/auth", "/api/collab/load", "/api/collab/disk", "/api/collab/write",
          "/api/file", "/api/save", "/api/poll", "/api/thread", "/api/history", "/api/diff", "/api/blame"}
SOURCE = (".tex", ".bib", ".sty", ".cls")
IMAGES = {".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}
ART = {**IMAGES, ".pdf": b"%PDF-"}
PROJECT_FILES = SOURCE + tuple(ART)
MAX_FILES = 400
MAX_PROJECT = 40_000_000


LEGACY_STUDY_SOURCES = frozenset({
    "01_intro.tex", "02_computional_propaganda.tex", "02_preliminaries.tex",
    "02_ptc.tex", "03_iran.tex", "03_methodology.tex", "03_twitter.tex",
    "04_dataset.tex", "05_deadend.tex", "06_analysis.tex", "07_discussion.tex",
})


def valid(name, kinds=SOURCE):
    return (isinstance(name, str) and len(name) <= 240 and name.endswith(tuple(kinds))
            and not proposals.forbidden(name) and Path(name).name.lower() not in LEGACY_STUDY_SOURCES
            and re.fullmatch(r"[\w][\w. -]{0,99}(?:/[\w][\w. -]{0,99}){0,7}", name))


def writer(store, label, user):
    if label in store.tex_owners:
        import contributions
        return (features.enabled(store.cfg, "latex_import") and contributions.member(user)
                and store.tex_owners[label]["uid"] == user["id"])
    return features.identity(user).role(label) == "author"


def invited(store, label, user):
    import latex_propose
    person = features.identity(user)
    if (not person.id or person.ai or auth.expired(user)
            or any(user.get(k) for k in ("revoked", "disabled", "guest", "sandbox"))):
        return False
    if writer(store, label, user):
        return True
    return (person.role(label) == "reviewer" and latex_propose.available(store, label)
            and label not in (store.cfg.get("reviewer_files") or {})
            and label not in (store.cfg.get("reviewer_hide") or {}))


def enabled(store, label, user=None):
    main = store.latex.get(label)
    root = store.roots.get(label)
    return (features.enabled(store.cfg, "latex_write") and valid(main, (".tex",)) and "/" not in main
            and label not in store.copies and label not in store.review_papers
            and not proposals.forbidden(label, root, store.projects.get(label))
            and (user is None or invited(store, label, user))
            and (label not in store.tex_owners or features.enabled(store.cfg, "latex_import"))
            and store.top(label) is not None)


def safe(root, name):
    path = root / name
    if path.resolve() != path or not path.is_file() or path.stat().st_nlink != 1:
        return False
    for parent in path.parents:
        if parent == root:
            return True
        if (parent / ".git").exists() or parent.name in ("node_modules", "_build"):
            return False
    return False


def paths(root, Api):
    # Skip hidden files, generated trees, links and nested repositories.
    def walk(directory, depth):
        for p in directory.iterdir():
            if p.name.startswith(".") or p.is_symlink():
                continue
            if p.is_dir():
                if depth < 7 and not (p / ".git").exists() and p.name not in ("node_modules", "_build"):
                    yield from walk(p, depth + 1)
                continue
            name = p.relative_to(root).as_posix()
            if valid(name, PROJECT_FILES) and safe(root, name):
                yield name
    names, size = [], 0
    for name in walk(root, 0):
        size += (root / name).stat().st_size
        if size > MAX_PROJECT or len(names) >= MAX_FILES:
            raise Api(413, "A paper can have up to 400 files and 40 MB of source and figures.")
        names.append(name)
    return sorted(names)


def change(store, label, user, d, names, Api):
    root, name = store.roots[label], d.get("name")
    action, old = d["action"], d.get("old")
    kinds = IMAGES if action == "upload" else SOURCE
    if action == "rename":
        if old not in names or old == store.latex[label]:
            raise Api(400, "Choose an existing file other than the main document.")
        kinds = (Path(old).suffix,)
    if not valid(name, kinds):
        raise Api(400, "Use a project path with a supported file extension.")
    dest = root / name
    if dest.exists() or dest.is_symlink() or dest.resolve() != dest:
        raise Api(409, "That path is already in use.")
    for p in dest.parents:
        if p == root:
            break
        if p.is_file() or (p / ".git").exists() or p.name in ("node_modules", "_build"):
            raise Api(400, "Choose a folder in this paper.")
    data = b""
    if action == "upload":
        try:
            data = base64.b64decode(d.get("data"), validate=True)
        except (ValueError, TypeError):
            raise Api(400, "Choose a PNG or JPEG image.") from None
        if not data.startswith(IMAGES[dest.suffix]) or len(data) > 5_000_000:
            raise Api(400, "Choose a PNG or JPEG image up to 5 MB.")
    if action != "rename" and (len(names) >= MAX_FILES or
            sum((root / n).stat().st_size for n in names) + len(data) > MAX_PROJECT):
        raise Api(413, "This paper has reached the project limit.")
    fid = label + "/" + name
    who = store.nm(user, fid)
    git_paths = [store.vcs(label, dest)[2]]
    threads = {}
    if action == "rename":
        previous = label + "/" + old
        if any(uid != user["id"] and time.monotonic() - stamp < 4
               for uid, stamp in store.tex_writers.get(previous, {}).copy().items()):
            raise Api(409, "Another author has this file open. Rename it after they leave.")
        store.flush(previous)
        threads = store.threads.load(previous)
        git_paths.append(store.vcs(label, root / old)[2])
    if store.threads.load(fid):
        raise Api(409, "That name already has conversations.")
    def git(*args, **kwargs):
        return store.g(label, dest, *args, **kwargs)
    if git("diff", "--cached", "--quiet", "--", *git_paths, check=False).returncode:
        raise Api(409, "There are staged changes to these files.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if action == "rename":
        (root / old).rename(dest)
    else:
        with dest.open("xb") as f:
            f.write(data)
    try:
        git("add", "-N", "--", git_paths[0])
        git("-c", "commit.gpgsign=false", "commit", "-q", "--only", "-m",
            f"{action.capitalize()} {name}", "--", *git_paths,
            env=dict(GIT_AUTHOR_NAME=who, GIT_AUTHOR_EMAIL="editor@osos.local",
                     GIT_COMMITTER_NAME="OSOS editor", GIT_COMMITTER_EMAIL="editor@osos.local"))
    except Exception:
        git("restore", "--staged", "--", git_paths[0], check=False)
        if action == "rename":
            dest.rename(root / old)
        else:
            dest.unlink()
        raise
    if threads:
        with review._LOCK:
            store.threads.write(fid, threads, who, "Move conversations to " + name)
            store.threads.write(previous, {}, who, "Renamed " + old)
    return {"name": name}


def request(store, user, d, Api, *, refresh=None):
    import latex_propose as proposals_ui
    if d.get("action") == "propose":
        return proposals_ui.propose(store, user, d, Api, refresh)
    with store.lock:
        label, root, _ = store.resolve(d.get("id"), user)
        if not enabled(store, label, user):
            raise Api(404, "Unknown paper")
        main, action = store.latex[label], d.get("action")
        names = paths(root, Api)
        if main not in names:
            raise Api(404, "Main document missing.")
        writable = writer(store, label, user)
        reviewable = bool(proposals_ui.available(store, label))
        if action == "proposals" and reviewable:
            return dict(slug=proposals_ui.slug(store, label), items=proposals_ui.listing(store, label, user))
        if action in ("rename", "add", "upload"):
            if not writable:
                raise Api(403, "Only authors may change the file tree.")
            return change(store, label, user, d, names, Api)
        if action == "tree":
            # Other rooms poll this endpoint. Avoid rereading every figure
            # while the working tree is unchanged. Builds always hash bytes.
            stats = [(root / name).stat() for name in names]
            stamp = [(n, st.st_ino, st.st_ctime_ns, st.st_size) for n, st in zip(names, stats)]
            last, key = store.tex_tree.get(label, (None, None))
            if last != stamp:
                key = tex_compile.digest({n: (root / n).read_bytes() for n in names}, main)
                store.tex_tree[label] = stamp, key
            return dict(main=main, files=names, hash=key, writable=writable, reviewable=reviewable,
                        hasCopy=reviewable and proposals_ui.draft_path(store, label, user).exists())
        files = {name: (root / name).read_bytes() for name in names}
        if action in ("start", "draft") or d.get("draft") == "yes":
            draft, files, base = proposals_ui.draft(store, user, label, files, d, Api)
            if action in ("start", "draft"):
                return dict(version=draft["version"], stale=draft["base"] != base)
        if action == "source":
            name = d.get("name")
            if not valid(name) or name not in files:
                raise Api(404, "Unknown source file")
            return dict(text=files[name].decode())
    cache = store.review_dir.resolve() / "tex-cache"
    if action == "pdf":
        key = tex_compile.digest(files, main)
        pdf = cache / key / "paper.pdf"
        if key != d.get("hash") or not pdf.is_file():
            raise Api(409, "Update the PDF first.")
        return pdf.read_bytes()
    try:
        if action == "compile":
            return tex_compile.compile_project(cache, files, main)
        if action == "sync":
            return tex_compile.sync(cache, files, main, d)
    except tex_compile.Unavailable as exc:
        raise Api(503, str(exc)) from None
    raise Api(400, "Unknown action")


def anchor(text, d, commit, Api):
    start, quote = d.get("startAt"), d.get("quote")
    if (type(start) is not int or start < 0 or not isinstance(quote, str)
            or not 1 <= len(quote) <= 600 or not text.startswith(quote, start)):
        raise Api(409, "Select up to 600 characters in the current source.")
    end = start + len(quote)
    return dict(startAt=start, before=text[max(0, start-40):start], after=text[end:end+40],
                revision=commit["hash"] if commit else None, sourceVersion=hashlib.sha256(text.encode()).hexdigest())


def locate(t, text):
    q = t["quote"]
    if not q or not text:
        return None
    if t["sourceVersion"] == hashlib.sha256(text.encode()).hexdigest():
        return t["startAt"]
    at = text.find(q)
    if at < 0:
        return None
    if text.find(q, at+1) < 0:
        return at
    full = t["before"] + q + t["after"]
    match = text.find(full)
    if match >= 0 and text.find(full, match+1) < 0:
        return match + len(t["before"])
    return None


def revision_paths(store, label, path):
    """Match only this paper's source history, including its previous names."""
    root = store.roots[label].relative_to(store.top(label))
    rel = store.vcs(label, path)[2]
    log = store.g(label, path, "-c", "core.quotePath=false", "log", "-n", "300", "--follow",
                  "--name-only", "--format=%x1e%H", "--", rel)
    names = {}
    for entry in log.stdout.split("\x1e"):
        lines = entry.strip().splitlines()
        if not lines:
            continue
        name = Path(lines[-1])
        if not name.is_relative_to(root) or not valid(name.relative_to(root).as_posix()):
            break
        names[lines[0]] = str(name)
    return names


def coauthors(store, label, path):
    rel = store.vcs(label, path)[2]
    trailers = store.g(label, path, "log", "--follow", "-n", "300",
                       "--format=%H%x1f%(trailers:key=Co-authored-by,valueonly,separator=%x00)", "--", rel)
    peers = {}
    for row in trailers.stdout.splitlines():
        commit, _, authors = row.partition("\x1f")
        peers[commit] = [m[1] for item in authors.split("\0") if
                         (m := re.fullmatch(r"([^<>]+) <[^<>]+@editor\.osos\.local>", item.strip()))]
    return peers


def blame(store, label, path):
    """Use literal TeX lines, with Git following file renames and the editor's pen names."""
    rel = store.vcs(label, path)[2]
    result = store.g(label, path, "blame", "--line-porcelain", "HEAD", "--", rel, check=False)
    if result.returncode:
        return {"paragraphs": [], "note": "Nothing saved yet."}
    peers = coauthors(store, label, path)
    rows = []
    for row in result.stdout.split("\n"):
        if re.match(r"^[0-9a-f]{40} ", row):
            commit, _, number, *_ = row.split()
        elif row.startswith("author "):
            names = [row[7:], *peers.get(commit, [])]
            author = ", ".join(dict.fromkeys(store.hide_author(label, n) for n in names))
        elif row.startswith("author-time "):
            day = datetime.datetime.fromtimestamp(int(row[12:]), datetime.timezone.utc).date().isoformat()
        elif row.startswith("\t") and row.strip():
            rows.append(dict(n=int(number), author=author, text=row[1:], date=day, hash=commit))
    return {"paragraphs": rows, "note": "As of the last save."}
