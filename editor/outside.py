"""Keeps the private review history of a paper in step with the paper's own repository (ticket G1).

The editor commits to a private bare copy (review_dir/<root>.git) that uses the paper's folder as its work tree. When people
change the paper outside the editor (commits in the paper's repository), that copy falls behind, and the next editor save would
commit all of it under a pen name. sync() records those changes first, as one commit by "Outside the editor" whose second parent
is the paper repository's HEAD, so the private history contains the paper's history. Nothing here pushes or adds a remote;
objects come in by a local fetch of the paper's HEAD. History is never rewritten: only a new commit is added.

    python3 editor/outside.py PRIVATE_GIT_DIR PAPER_TOP [--write]     (dry run unless --write)
"""
import os, subprocess, sys, tempfile

AUTHOR = {"name": "Outside the editor", "email": "outside@editor.osos.local"}


def _git(args, env=None, check=True, input=None):
    r = subprocess.run(["git", *args], capture_output=True, text=True, input=input, env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **(env or {})})
    if check and r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip() or "git failed")
    return r


def plan(priv, top):
    """What sync() would record, without changing anything. Returns None when the private history already contains the paper's
    HEAD, else {paper, private, files: [(status, path)]}. The tree is that of the working folder (the truth on disk)."""
    P = ["--git-dir", str(priv)]
    paper = _git(["-C", str(top), "rev-parse", "HEAD"], check=False).stdout.strip()
    if not paper:
        return None
    if _git(P + ["cat-file", "-e", paper + "^{commit}"], check=False).returncode == 0 and \
            _git(P + ["merge-base", "--is-ancestor", paper, "HEAD"], check=False).returncode == 0:
        return None
    return {"paper": paper, "private": _git(P + ["rev-parse", "HEAD"]).stdout.strip()}


def sync(priv, top, write=False, exclude=(), reason=None):
    """Record outside changes. `reason` {"title","change","name"}: a commit the editor itself made in the paper's repository (a published version), recorded with that title instead of "outside". `exclude`: paths (relative to top) with the editor's own unsaved-to-Git work: not recorded here. Returns the report dict (with "commit" when written), or None when nothing is needed."""
    p = plan(priv, top)
    if not p:
        return None
    P = ["--git-dir", str(priv)]
    # the paper's objects, by a local fetch of its HEAD (no remote is added; FETCH_HEAD only)
    alt, tmpobj = {}, None
    if write:
        _git(P + ["fetch", "-q", "--no-tags", str(top), p["paper"]])
    else:   # a dry run changes nothing, not even the object store: read the paper's objects in place
        tmpobj = tempfile.TemporaryDirectory()
        alt = {"GIT_OBJECT_DIRECTORY": tmpobj.name, "GIT_ALTERNATE_OBJECT_DIRECTORIES": os.path.join(str(priv), "objects") + ":" + os.path.join(str(top), ".git", "objects")}
    mt = _git(P + ["merge-tree", "--write-tree", "--no-messages", p["private"], p["paper"]], env=alt, check=False)
    tree0 = mt.stdout.split("\n")[0].strip()
    if not tree0 or len(tree0) < 40:
        raise RuntimeError("merge-tree failed: " + mt.stderr.strip())
    conflicts = mt.returncode != 0
    with tempfile.TemporaryDirectory() as td:
        env = {**alt, "GIT_INDEX_FILE": os.path.join(td, "index")}
        _git(P + ["read-tree", tree0], env=env)
        # overlay the working folder (tracked files only): it is what is really on disk; this settles any conflict too
        _git(P + ["--work-tree", str(top), "add", "-u", "--", ".", *[":(exclude)" + x for x in exclude]], env=env)
        tree = _git(P + ["write-tree"], env=env).stdout.strip()
    old = _git(P + ["rev-parse", "HEAD^{tree}"]).stdout.strip()
    files = [l.split("\t") for l in _git(P + ["diff-tree", "-r", "--name-status", "--no-renames", old, tree], env=alt).stdout.splitlines() if l]
    rep = {**p, "tree": tree, "files": files, "conflicts": conflicts,
           "paper_log": _git(P + ["log", "--format=%h %an %ad %s", "--date=short", f"{p['private']}..{p['paper']}"], env=alt, check=False).stdout.splitlines()}
    if not write:
        return rep
    n = len(files)
    if reason:
        msg = f"{reason['title']}\n\nRecorded in this private history; second parent: the paper's repository.\n\nChange: {reason['change']}\n"
        who = {"name": reason.get("name") or "OSOS editor", "email": "editor@osos.local"}
    else:
        msg = (f"Changed outside the editor: {n} file{'s' if n != 1 else ''}\n\n"
               "Recorded so that later saves in the editor hold only the writer's own change. Second parent: the paper's repository.\n\n"
               "Change: outside\n" + "".join(f"Outside-file: {f[1]}\n" for f in files[:50]))
        who = AUTHOR
    env = {"GIT_AUTHOR_NAME": who["name"], "GIT_AUTHOR_EMAIL": who["email"], "GIT_COMMITTER_NAME": who["name"], "GIT_COMMITTER_EMAIL": who["email"]}
    c = _git(P + ["commit-tree", tree, "-p", p["private"], "-p", p["paper"], "-m", msg], env=env).stdout.strip()
    _git(P + ["update-ref", "-m", "outside changes", "HEAD", c, p["private"]])   # fails if HEAD moved meanwhile
    _git(P + ["read-tree", "HEAD"])   # the private index follows; the working folder is not touched
    rep["commit"] = c
    return rep


def show(rep):
    if not rep:
        print("Nothing to record: the private history already contains the paper's HEAD."); return
    print(f"paper HEAD   {rep['paper'][:10]}\nprivate HEAD {rep['private'][:10]}\nconflicts in the merge (resolved by the files on disk): {rep['conflicts']}")
    print(f"paper commits not yet in the private history ({len(rep['paper_log'])}):")
    for l in rep["paper_log"]: print("   ", l)
    print(f"files the one commit \"Changed outside the editor: {len(rep['files'])}\" would record:")
    for s, f in rep["files"]: print("   ", s, f)
    if rep.get("commit"): print("written:", rep["commit"])


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    show(sync(a[0], a[1], write="--write" in sys.argv))
