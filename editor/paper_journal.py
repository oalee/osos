"""Private civic pilot. One writer, two bare Git histories and a SQLite redo log.

Only trusted callers supply authenticated identities and a current grant lookup.
JSON is the YAML 1.2 subset used for the private thread snapshot.
AI draft, not reviewed by a person.
"""
import contextlib
import fcntl
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import time

import proposals as p

SLUG = "open-science-civic-tech"
DOC = SLUG + "-paper.md"
THREADS = "threads.yml"
MAIN = "refs/heads/main"


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def require(ok, message="Revision changed. Reload.", code=409):
    if not ok:
        raise p.Refused(message, code)


def git(repo, *args, data="", stamp=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    if stamp:
        env.update(GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=Paper workspace",
         "-c", "user.email=workspace@localhost", "-c", "commit.gpgsign=false",
         "-c", "core.hooksPath=/dev/null", *args], env=env, input=data.encode(),
        capture_output=True, check=True).stdout.decode()


def revision(repo, ref=MAIN):
    return git(repo, "rev-parse", "--verify", ref).strip()


def write(repo, name, body, parent, ref, op, stamp):
    """Same intent always produces the same object, even after a process kill."""
    blob = git(repo, "hash-object", "-w", "--stdin", data=body).strip()
    tree = git(repo, "mktree", data=f"100644 blob {blob}\t{name}\n").strip()
    parents = ["-p", parent] if parent else []
    commit = git(repo, "commit-tree", tree, *parents, stamp=stamp,
                 data=f"Paper workspace\n\nOperation: {op}\n\nAI draft, not reviewed by a person.\n").strip()
    current = git(repo, "for-each-ref", "--format=%(objectname)", ref).strip()
    expected = parent if ref == MAIN else ""
    if current != commit:
        require(current == expected)
        git(repo, "update-ref", ref, commit, expected or "0"*len(commit))
    return commit


class Workspace:
    def __init__(self, directory, grants, *, enabled=False, seed=None):
        self.root = Path(directory).resolve()
        require(enabled is True and not p.forbidden(self.root), "Pilot unavailable", 404)
        self.grants = grants
        self.paper = self.root / "paper.git"
        self.review = self.root / "review.git"
        if seed is not None:
            self.root.mkdir(mode=0o700)
            for repo, name, body in [(self.paper, DOC, seed), (self.review, THREADS, "{}")]:
                repo.mkdir()
                git(repo, "init", "-q", "--bare", "-b", "main")
                write(repo, name, body, "", MAIN, "initial", None)
        with self.writer() as db:
            if seed is not None:
                db.executescript("""
                    CREATE TABLE journal(op TEXT PRIMARY KEY, request TEXT, intent TEXT, result TEXT);
                    CREATE TABLE discarded(id TEXT PRIMARY KEY, owner TEXT, base TEXT, head TEXT, body BLOB);
                    CREATE TABLE inbox(event TEXT, recipient TEXT, thread TEXT, kind TEXT,
                                       PRIMARY KEY(event,recipient));
                """)
            self.replay(db)

    @contextlib.contextmanager
    def writer(self):
        with (self.root / "writer.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with contextlib.closing(sqlite3.connect(self.root / "private.sqlite")) as db:
                yield db

    def allowed(self, uid, role):
        return bool(uid and role in self.grants(uid, SLUG))

    def check(self, uid, role="read"):
        require(self.allowed(uid, "read") and self.allowed(uid, role), "Access denied", 403)

    def replay(self, db):
        for op, raw in db.execute("SELECT op,intent FROM journal WHERE result IS NULL").fetchall():
            intent = json.loads(raw)
            m = intent["paper"]
            if "body" in intent:
                head = write(self.paper, DOC, intent["body"], m, intent["ref"], op, intent["stamp"])
                if intent["ref"] == MAIN:
                    m = head
                else:
                    intent["threads"][op]["head"] = head
            require(revision(self.paper) == m)
            t = write(self.review, THREADS, encode(intent["threads"]), intent["review"],
                      MAIN, op, intent["stamp"])
            result = encode(dict(paper=m, review=t, thread=intent["thread"]))
            with db:
                db.execute("UPDATE journal SET result=? WHERE op=?", (result, op))
                for uid in intent["recipients"]:
                    db.execute("INSERT INTO inbox VALUES(?,?,?,?)",
                               (op, uid, intent["thread"], intent["kind"]))

    def _snapshot(self):
        m, t = revision(self.paper), revision(self.review)
        return (m, t, git(self.paper, "show", m+":"+DOC),
                json.loads(git(self.review, "show", t+":"+THREADS)))

    def read(self, uid):
        with self.writer() as db:
            self.replay(db)
            self.check(uid)
            m, t, text, threads = self._snapshot()
            parts, _ = p.blocks(text)
            for thread in threads.values():
                if "claim_review" in thread:  # Older journals copied paragraph outcomes here.
                    thread["claim_review"] = "pending"
                for u in thread["items"].values():
                    if u["status"] == "open" and p.locate(parts, u) is None:
                        u["warning"] = "Lost its place"
            return dict(paper=m, review=t, text=text, threads=threads)

    def inbox(self, uid, event=None):
        with self.writer() as db:
            self.replay(db)
            self.check(uid)
            rows = db.execute("SELECT event,thread,kind FROM inbox WHERE recipient=? ORDER BY rowid", (uid,))
            alerts = [dict(event=e, thread=t, kind=k) for e, t, k in rows if event is None or e == event]
            require(event is None or alerts, "Unavailable", 404)
            return alerts

    def recover(self, uid, thread):
        item = self.read(uid)["threads"].get(thread)
        require(item and item["uid"] == uid, "Unavailable", 404)
        return git(self.paper, "show", item["head"]+":"+DOC)

    def discard_copy(self, uid, label, copy_id):
        """Archive the civic worktree before proposals.discard removes its branch.

        Use only with the pilot's private copy registry, after flushing and closing
        live buffers. Require the immutable copy ID since labels can be reused.
        """
        rd = self.root / "copies"
        with self.writer() as db, p.locked(rd):
            self.replay(db)
            self.check(uid, "propose")
            entry = p.load(rd).get(label)
            require(entry and entry["uid"] == uid and entry["id"] == copy_id, "Unavailable", 404)
            folder = rd / copy_id
            require(re.fullmatch("[a-f0-9]{6}", copy_id) and entry["slug"] == SLUG
                    and entry["doc"] == DOC and p.kind_of(entry) == "paper"
                    and Path(entry["dir"]).resolve() == folder
                    and Path(entry["root_path"]).resolve() == rd / "_mirror" / SLUG
                    and not p.forbidden(label, entry["root"]) and not (folder / DOC).is_symlink(),
                    "Unavailable", 404)
            head = revision(folder, "HEAD")
            body = (folder / DOC).read_bytes()
            # Retain saved history even after worktree cleanup and Git GC.
            git(folder, "update-ref", "refs/discarded/" + head, head)
            with db:
                db.execute("INSERT OR IGNORE INTO discarded VALUES(?,?,?,?,?)",
                           (copy_id, uid, entry["base"], head, body))
                saved = db.execute("SELECT owner,head,body FROM discarded WHERE id=?", (copy_id,)).fetchone()
                require(saved == (uid, head, body), "Archive differs. Copy retained.")
            return p.discard(rd, label)

    def recover_copy(self, uid, copy_id):
        with self.writer() as db:
            self.replay(db)
            self.check(uid)
            row = db.execute("SELECT body FROM discarded WHERE id=? AND owner=?", (copy_id, uid)).fetchone()
            require(row, "Unavailable", 404)
            return row[0]

    def apply(self, uid, op, paper, review, kind, **fields):
        """submit(body, reviewer, metadata), decide(thread, choices, reason), discard(thread)."""
        require(isinstance(op, str) and re.fullmatch("[a-z0-9-]{1,64}", op), "Invalid operation", 400)
        require(kind in ("submit", "decide", "discard"), "Invalid action", 400)
        request = encode([uid, paper, review, kind, fields])
        with self.writer() as db:
            self.replay(db)
            self.check(uid, "decide" if kind == "decide" else "propose")
            prior = db.execute("SELECT request,result FROM journal WHERE op=?", (op,)).fetchone()
            if prior:
                require(prior[0] == request, "Operation already used")
                return json.loads(prior[1])
            m, t, text, threads = self._snapshot()
            require((paper, review) == (m, t))
            cid = op if kind == "submit" else fields.get("thread")
            intent = dict(paper=m, review=t, threads=threads, thread=cid, kind=kind,
                          stamp=f"@{int(time.time())} +0000")
            if kind == "submit":
                reviewer = fields.get("reviewer")
                self.check(reviewer, "decide")
                body = fields.get("body")
                require(reviewer != uid and isinstance(body, str) and p.review.strip(body) == body,
                        "Choose another reviewer and supply clean Markdown", 400)
                items = p.anchored_units(text, body, DOC)
                require(items, "No changed paragraphs", 400)
                threads[cid] = dict(uid=uid, reviewer=reviewer, base=m, slug=SLUG, language="en",
                                    audience="members", metadata=fields.get("metadata", {}),
                                    items=items, credits={}, status="open")
                intent.update(body=body, ref="refs/heads/submitted/"+op, recipients=[reviewer])
            else:
                thread = threads.get(cid)
                require(thread and thread["status"] == "open")
                if kind == "discard":
                    require(thread["uid"] == uid, "Access denied", 403)
                    thread["status"] = "discarded"
                    for u in thread["items"].values():
                        if u["status"] == "open":
                            u["status"] = "withdrawn"
                    intent.update(recipients=[thread["reviewer"]])
                else:
                    require(uid != thread["uid"], "No self review", 403)
                    self._decide(intent, thread, text, uid, op, fields)
            with db:
                db.execute("INSERT INTO journal VALUES(?,?,?,NULL)", (op, request, encode(intent)))
            self.replay(db)
            return json.loads(db.execute("SELECT result FROM journal WHERE op=?", (op,)).fetchone()[0])

    def _decide(self, intent, thread, text, uid, op, fields):
        reason, choices = fields.get("reason"), fields.get("choices")
        require(isinstance(reason, str) and reason.strip() and isinstance(choices, dict) and choices,
                "Select paragraphs and give a reason", 400)
        items = thread["items"]
        require(choices.keys() <= items.keys())
        accepted = []
        for key in sorted(choices, key=lambda k: items[k]["n"]):
            u = items[key]
            choice = choices[key]
            require(isinstance(choice, dict) and u["status"] == "open" and choice.get("before") == u["before"]
                    and choice.get("after") == u["after"], "Review the exact wording again")
            status = choice.get("status")
            require(status in ("accepted", "rejected"), "Invalid decision", 400)
            u.update(status=status, reason=reason, actor=uid, operation=op)
            if status == "accepted":
                accepted.append(u)
                thread["credits"][key] = dict(uid=thread["uid"], operation=op, words=u["after"])
        if accepted:
            intent.update(body=p.land(text, accepted), ref=MAIN)
        states = {u["status"] for u in items.values()}
        if "open" not in states:
            thread["status"] = "decided"
        thread["claim_review"] = "pending"  # This pilot records editorial decisions only.
        intent.update(recipients=[thread["uid"]])
