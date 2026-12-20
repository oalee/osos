"""Review data of the OSOS editor: CriticMarkup helpers and the private thread sidecar (stdlib only).

Marks in the Markdown carry only a short id: {==text==}{>>c7k2m<<} (comment), {~~old~>new~~}{>>s4x9q<<} (suggestion).
Everything else (who, when, the messages, status, the quoted text) lives in a sidecar, one JSON line per thread:
    <review_dir>/threads/<root label>/<path>.threads.jsonl
The review_dir is OUTSIDE every public repository and the site folder; it has its own local Git history and no remote.
"""
import json, os, re, subprocess, threading, time
from pathlib import Path

NB = r'(?:(?!\n[ \t]*\n)[\s\S])*?'
CAP = '(' + NB + ')'
RE = re.compile(r'\{\+\+' + CAP + r'\+\+\}|\{--' + CAP + r'--\}|\{~~' + CAP + '~>' + CAP + r'~~\}|\{==' + CAP + r'==\}((?:\{>>' + NB + r'<<\})*)|\{>>' + CAP + r'<<\}')
ID = re.compile(r'^[cs][a-z0-9]{4,8}$')
ID_MARK = re.compile(r'\{>>([cs][a-z0-9]{4,8})<<\}')
_LOCK = threading.Lock()


def strip(text, accept=False):
    """Text without review marks. Suggestions are rejected (or accepted), comments removed, highlighted text kept."""
    def rep(m):
        if m.group(1) is not None: return m.group(1) if accept else ''
        if m.group(2) is not None: return '' if accept else m.group(2)
        if m.group(3) is not None: return m.group(4) if accept else m.group(3)
        if m.group(5) is not None: return strip(m.group(5), accept)
        return ''
    return RE.sub(rep, text)


def mark_ids(text):
    """ids present in the text: {id: kind}"""
    return {i: ('suggestion' if i[0] == 's' else 'comment') for i in ID_MARK.findall(text)}


def mark_parts(text):
    """{id: the exact marked text} for every mark with an id: the highlighted text of a comment, the whole {~~old~>new~~} / {++ ++} / {-- --} of a suggestion.
    Used to see that a mark someone else made was neither removed nor changed."""
    out, prev = {}, None
    for m in RE.finditer(text):
        if m.group(5) is not None:
            for i in ID_MARK.findall(m.group(6) or ''): out[i] = strip(m.group(5))   # a comment added inside it does not count as a change
        elif m.group(7) is not None:
            ids = ID_MARK.findall(m.group(0))
            body = prev.group(0) if prev is not None and prev.end() == m.start() and prev.group(7) is None and prev.group(5) is None else ''
            for i in ids: out[i] = body
        prev = m
    return out


def suggestion_count(text):
    return sum(1 for m in RE.finditer(text) if m.group(5) is None and m.group(7) is None)


def slug_of(label):
    return re.sub(r"[^A-Za-z0-9]+", "-", label).strip("-").lower()


def shadow_dir(review_dir, label):
    """The private review repository of a paper (the bare copy the editor commits the text with marks to). The threads of that paper are a second
    branch of it, `review` (ticket G6): one private repository per paper."""
    return Path(review_dir) / (slug_of(label) + ".git")


def _git(args, env=None, input=None):
    return subprocess.run(["git", *args], capture_output=True, text=True, input=input, env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **(env or {})})


def thread_record(t, scope, doc):
    """A thread in the shape of schema/record.schema.json (kind `comment`); everything the editor needs is kept whole in extra.thread."""
    first = (t.get("summary") or (t.get("messages") or [{}])[0].get("text") or t.get("quote") or t.get("new") or t.get("old") or "Thread " + t["id"])
    provenance = {"by": "person"}
    if t.get("made_by") == "ai" and t.get("ai_model"):
        provenance = {"by": "ai", "model": t["ai_model"]}
        if t.get("kind") == "suggestion":
            first = t["author"] + " · " + first
    day = (t.get("created") or now())[:10]
    return {"id": f"{scope}/C-{t['id']}", "kind": "comment", "scope": scope, "title": " ".join(first.split())[:120] or "Thread " + t["id"],
            "status": t.get("status") or "open", "date": day, "lang": "en", "provenance": provenance, "extra": {"doc": doc, "thread": t}}


class Threads:
    """Threads of the editor: one YAML file per thread, in the shape of a `comment` record (G6).
    A private root with a review repository keeps them on branch `review` of review_dir/<root>.git (work folder review_dir/<root>.review/threads/<doc>/<id>.yml);
    any other root in review_dir/threads/<root>/<doc>/<id>.yml (its own small Git history). Old files <doc>.threads.jsonl are read as they were and
    moved to YAML the first time that document is written (a new commit; the old history stays)."""

    def __init__(self, review_dir, private=(), projects=None, disposable=None, *, initialize=True):
        self.rd = Path(review_dir)
        self.practice = self.rd / "practice-threads"   # the practice room and its copies: no Git history, deleted with the room
        self.disposable = disposable or (lambda label: False)
        self.base = self.rd / "threads"
        self.private = set(private)
        self.projects = dict(projects or {})
        if not initialize:
            return
        self.base.mkdir(parents=True, exist_ok=True)
        os.chmod(self.base, 0o700)
        if not (self.base / ".git").exists():
            subprocess.run(["git", "init", "-q", str(self.base)], capture_output=True)

    def place(self, fid):
        """(git dir or None, work folder, folder of this document's thread files, label)"""
        label, _, doc = fid.partition("/")
        if self.disposable(label):
            return None, self.practice, self.practice / label / doc, label
        gd = shadow_dir(self.rd, label)
        if label in self.private and gd.is_dir():
            wt = self.rd / (slug_of(label) + ".review")
            return gd, wt, wt / "threads" / doc, label
        return None, self.base, self.base / label / doc, label

    def legacy(self, fid):
        return self.base / (fid + ".threads.jsonl")

    path = legacy   # (the name old callers use)

    def load(self, fid):
        gd, wt, d, label = self.place(fid)
        out = {}
        if d.is_dir():
            import yaml
            for f in sorted(d.glob("*.yml")):
                t = (yaml.safe_load(f.read_text("utf-8")) or {}).get("extra", {}).get("thread")
                if t: out[t["id"]] = t
            if out:
                return out
        p = self.legacy(fid)
        if p.exists():
            for line in p.read_text("utf-8").splitlines():
                if line.strip():
                    t = json.loads(line); out[t["id"]] = t
        return out

    def _commit(self, gd, wt, msg, who, trailers):
        env = {"GIT_AUTHOR_NAME": who, "GIT_COMMITTER_NAME": "OSOS editor", "GIT_AUTHOR_EMAIL": "editor@osos.local", "GIT_COMMITTER_EMAIL": "editor@osos.local"}
        if trailers:
            msg += "\n\n" + "\n".join(trailers)
        if gd is None and wt == self.practice:
            return   # disposable: the files are the record until the daily reset deletes them
        if gd is None:
            subprocess.run(["git", "-C", str(wt), "add", "-A"], capture_output=True)
            subprocess.run(["git", "-C", str(wt), "-c", "commit.gpgsign=false", "commit", "-q", "-m", msg], capture_output=True, env={**os.environ, **env})
            return
        # branch `review` of the paper's private repository, with its own index file; the text history (HEAD) is never touched
        E = {"GIT_INDEX_FILE": str(gd / "review.index"), **env}
        G = ["--git-dir", str(gd), "--work-tree", str(wt)]
        _git(G + ["add", "-A"], E)
        tree = _git(G + ["write-tree"], E).stdout.strip()
        par = _git(["--git-dir", str(gd), "rev-parse", "-q", "--verify", "refs/heads/review"]).stdout.strip()
        if par and _git(["--git-dir", str(gd), "rev-parse", par + "^{tree}"]).stdout.strip() == tree:
            return
        c = _git(["--git-dir", str(gd), "commit-tree", tree, *(["-p", par] if par else []), "-m", msg], E).stdout.strip()
        if c:
            _git(["--git-dir", str(gd), "update-ref", "refs/heads/review", c])

    def write(self, fid, threads, who, msg, trailers=()):
        import yaml
        gd, wt, d, label = self.place(fid)
        wt.mkdir(parents=True, exist_ok=True); os.chmod(wt, 0o700)
        d.mkdir(parents=True, exist_ok=True)
        scope = self.projects.get(label) or slug_of(label)
        doc = fid.partition("/")[2]
        keep = set()
        for k in sorted(threads):
            f = d / (k + ".yml"); keep.add(f.name)
            body = yaml.safe_dump(thread_record(threads[k], scope, doc), allow_unicode=True, sort_keys=True, width=100000, default_flow_style=False)
            if not f.exists() or f.read_text("utf-8") != body:
                tmp = f.with_suffix(".tmp"); tmp.write_text(body, "utf-8"); os.replace(tmp, f)
        for f in d.glob("*.yml"):
            if f.name not in keep: f.unlink()
        old = self.legacy(fid)
        moved = old.exists()
        if moved:
            old.unlink()
        self._commit(gd, wt, msg, who, trailers)
        if moved and gd is not None:   # the old file leaves the small general history too
            self._commit(None, self.base, "Moved " + fid + " to the paper's review repository", "OSOS editor", ())

    def update(self, fid, fn, who, msg, trailers=()):
        with _LOCK:
            th = self.load(fid)
            r = fn(th)
            self.write(fid, th, who, msg, trailers() if callable(trailers) else trailers)
            return r

    def all_docs(self):
        """[(fid, threads)] for every document that has threads, YAML or old files"""
        seen, out = set(), []
        for label in sorted(self.private):
            gd, wt, d, _ = self.place(label + "/x")
            root = wt / "threads"
            if gd and root.is_dir():
                for f in sorted(root.rglob("*.yml")):
                    seen.add(label + "/" + str(f.parent.relative_to(root)))
        for f in sorted(self.base.rglob("*.yml")):
            if ".git" not in f.parts: seen.add(str(f.parent.relative_to(self.base)))
        for f in sorted(self.practice.rglob("*.yml")):
            seen.add(str(f.parent.relative_to(self.practice)))
        for f in sorted(self.base.rglob("*.threads.jsonl")):
            seen.add(str(f.relative_to(self.base))[: -len(".threads.jsonl")])
        for fid in sorted(seen):
            th = self.load(fid)
            if th: out.append((fid, th))
        return out


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")
