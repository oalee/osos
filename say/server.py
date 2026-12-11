#!/usr/bin/env python3
"""OSOS "say something" service: the message box of the case page (docs/CORE-EXPERIENCE.md section 3, task T4).

    python3 say/server.py [--port 8140] [--pending /home/al/claude/osos-say/pending.jsonl]

POST /say   one message from a reader: {project, part, kind, text, name?, website?}. No account, no cookies, no tracking.
GET  /say   {"ok": true}: the box asks this first; if it gets no answer it shows "Writing to the author opens soon".
GET  /say?invite=TOKEN   {"ok": true, "invite": {pseudonym, field, question}} for a valid personal invite (docs/PLAN-2026-12-11-CHIP-IN.md);
                         {"ok": true} alone when the token is not valid. Sets the invite's first-opened time (local file only).
POST /say with project "reply": a reply on a record, ONLY with a valid invite token: {project:"reply", part:"<scope>/<id>", kind: wrong|missing|agree,
                         text, proposed?, version?, invite}. No valid invite: 403 and nothing is stored. kind "undo" (part = message id) takes
                         the guest's own waiting reply back out of the queue.
Binds to 127.0.0.1 only; the site's Caddy would forward /say here once the author has said yes (not yet).

PRIVACY: messages wait in a private queue file OUTSIDE every Git repository (chmod 600). Nothing is published until the
author presses Approve in the dashboard. The client address is used only for the rate limit, in memory; it is never
written to disk and never logged. The honeypot field "website" is hidden from people; a robot that fills it gets a
normal-looking answer and nothing is stored.
LIMITS: sixth message in one minute from one address is refused (429); text 2000 characters, name 60; body 8 KB;
queue 500 messages.
"""
import argparse, collections, fcntl, hashlib, json, os, re, sys, threading, time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PENDING = "/home/al/claude/osos-say/pending.jsonl"
INVITES = None            # private invites file (tools/chipin.py); default: invites.json next to the queue
REPLY_KINDS = {"wrong", "missing", "agree"}
REC = re.compile(r"^[a-z0-9][a-z0-9-]{0,59}/[A-Za-z0-9][A-Za-z0-9._-]{0,59}$")
KINDS = {"remark", "wrong", "build"}
PROBLEM_KINDS = {"metoo", "view", "buildon", "newproblem"}   # project "problems": part = problem id (or "new"), optional target = proposal slug, title for a new problem
MAX_BODY, MAX_TEXT, MAX_NAME, MAX_QUEUE = 8192, 2000, 60, 500
PER_MINUTE = 5            # five are accepted, the sixth within 60 seconds is refused
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,59}$")
PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._#:-]{0,59}$")
HITS = collections.defaultdict(collections.deque)   # address -> times; memory only
LOCK = threading.Lock()


def token_hash(tok):
    return hashlib.sha256(str(tok).encode()).hexdigest()


def invite_file():
    return INVITES or os.path.join(os.path.dirname(PENDING), "invites.json")


def find_invite(tok, touch=False):
    """the active invite whose token this is, or None. touch: record first-opened and last-seen (in the private file only)."""
    tok = str(tok or "")
    if not 16 <= len(tok) <= 80:
        return None
    lock = open(invite_file() + ".lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        try:
            rows = json.load(open(invite_file(), encoding="utf-8"))
        except (OSError, ValueError):
            return None
        h = token_hash(tok)
        for r in rows:
            if r.get("hash") == h and not r.get("revoked"):
                if touch:
                    now = datetime.now().strftime("%Y-%m-%d %H:%M")
                    r["first_opened"] = r.get("first_opened") or now
                    r["last_seen"] = now
                    tmp = invite_file() + ".tmp"
                    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                    with os.fdopen(fd, "w", encoding="utf-8") as f:
                        json.dump(rows, f, indent=1, ensure_ascii=False)
                    os.replace(tmp, invite_file())
                return r
        return None
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN); lock.close()


def take_back(mid, invite_id):
    """remove the guest's own waiting reply from the queue; True when it was there"""
    lock = open(PENDING + ".lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        rows = [json.loads(l) for l in open(PENDING, encoding="utf-8") if l.strip()]
        keep = [m for m in rows if not (m.get("id") == mid and m.get("invite") == invite_id and m.get("project") == "reply")]
        if len(keep) == len(rows):
            return False
        with open(PENDING, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in keep))
        os.chmod(PENDING, 0o600)
        return True
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN); lock.close()


def clean(s, limit):
    s = "".join(c for c in str(s) if c in "\n\t" or ord(c) >= 32)
    return s.strip()[:limit]


def limited(addr, cap=None):
    now = time.monotonic()
    with LOCK:
        q = HITS[addr]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= (cap or PER_MINUTE):
            return True
        q.append(now)
        if len(HITS) > 5000:                      # forget quiet addresses
            for k in [k for k, v in HITS.items() if not v or now - v[-1] > 60]:
                HITS.pop(k, None)
    return False


def store(msg):
    lock = open(PENDING + ".lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        try:
            n = sum(1 for _ in open(PENDING, "rb"))
        except FileNotFoundError:
            n = 0
        if n >= MAX_QUEUE:
            return False
        fd = os.open(PENDING, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(json.dumps(msg, ensure_ascii=False) + "\n")
        return True
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN); lock.close()


class H(BaseHTTPRequestHandler):
    server_version = "say"

    def send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def addr(self):
        # behind the site's proxy the real address is the last entry the proxy appended; kept in memory only
        xf = self.headers.get("X-Forwarded-For")
        return xf.split(",")[-1].strip() if xf else self.client_address[0]

    def do_GET(self):
        if self.path.split("?")[0].rstrip("/") == "/say":
            q = self.path.partition("?")[2]
            m = re.search(r"(?:^|&)invite=([A-Za-z0-9_-]{16,80})(?:&|$)", q)
            inv = find_invite(m.group(1), touch=True) if m and not limited("g" + self.addr(), 60) else None
            if inv:
                return self.send(200, {"ok": True, "invite": {"pseudonym": inv.get("pseudonym", ""), "field": inv.get("field", ""), "profile": inv.get("profile", ""),
                                                              "question": inv.get("question") or {}, "id": inv.get("id", "")}})
            return self.send(200, {"ok": True})
        self.send(404, {"error": "not found"})

    def do_POST(self):
        if self.path.split("?")[0].rstrip("/") != "/say":
            return self.send(404, {"error": "not found"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if n < 0 or n > MAX_BODY:
            return self.send(413, {"error": "That message is too long."})
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(d, dict):
                raise ValueError
        except ValueError:
            return self.send(400, {"error": "That could not be read."})
        if limited(self.addr()):
            return self.send(429, {"error": "Too many messages in a minute. Please wait a little and send again."})
        now = datetime.now()
        if clean(d.get("website", ""), 200):           # honeypot: looks like success, stores nothing
            return self.send(200, {"ok": True, "time": now.strftime("%H:%M")})
        project, part, kind = (clean(d.get(k, ""), 60) for k in ("project", "part", "kind"))
        if project == "reply":
            return self.reply(d, part, kind, now)
        text, name = clean(d.get("text", ""), MAX_TEXT), clean(d.get("name", ""), MAX_NAME)
        problem = project == "problems"
        if not SLUG.match(project) or not PART.match(part) or kind not in (PROBLEM_KINDS if problem else KINDS):
            return self.send(400, {"error": "That could not be read."})
        extra = {}
        if problem:
            target, title = clean(d.get("target", ""), 60), clean(d.get("title", ""), 120)
            if target and not SLUG.match(target):
                return self.send(400, {"error": "That could not be read."})
            if kind == "newproblem":
                if part != "new" or len(title) < 4 or len(text) < 10:
                    return self.send(400, {"error": "Please write a short title and one sentence."})
                extra["title"] = title
            elif kind == "metoo":
                text = ""                            # a me-too carries no words
            elif len(text) < 2:
                return self.send(400, {"error": "Please write a few words."})
            if target and kind == "buildon":
                extra["target"] = target
        elif len(text) < 2:
            return self.send(400, {"error": "Please write a few words."})
        msg = {"id": os.urandom(6).hex(), "time": now.strftime("%Y-%m-%d %H:%M"), "project": project, "part": part,
               "kind": kind, "text": text, "name": name}
        msg.update(extra)
        if not store(msg):
            return self.send(503, {"error": "The box is full for now. Please try again later."})
        self.send(200, {"ok": True, "time": now.strftime("%H:%M")})

    def reply(self, d, part, kind, now):
        inv = find_invite(clean(d.get("invite", ""), 80))
        if not inv:                                    # a reply needs a personal invite; the box for everyone stays closed
            return self.send(403, {"error": "This link is not valid any more. Please ask the author for a new one."})
        if kind == "undo":
            ok = take_back(part, inv.get("id"))
            return self.send(200 if ok else 404, {"ok": ok})
        text, proposed = clean(d.get("text", ""), MAX_TEXT), clean(d.get("proposed", ""), MAX_TEXT)
        if not REC.match(part) or kind not in REPLY_KINDS:
            return self.send(400, {"error": "That could not be read."})
        if kind != "agree" and len(text) < 2:
            return self.send(400, {"error": "Please write a few words."})
        msg = {"id": "r-" + os.urandom(6).hex(), "time": now.strftime("%Y-%m-%d %H:%M"), "project": "reply", "part": part, "kind": kind,
               "text": text, "name": "", "pseudonym": inv.get("pseudonym", ""), "invite": inv.get("id", ""),
               "version": clean(d.get("version", ""), 40)}
        if proposed and kind == "wrong":
            msg["proposed"] = proposed
        if not store(msg):
            return self.send(503, {"error": "The box is full for now. Please try again later."})
        self.send(200, {"ok": True, "time": now.strftime("%H:%M"), "id": msg["id"], "pseudonym": msg["pseudonym"]})

    def log_message(self, *a):      # no access log: it would hold addresses
        pass


def main():
    global PENDING, INVITES
    ap = argparse.ArgumentParser()
    ap.add_argument("--invites", default=None, help="private invites file (default: invites.json next to the queue)")
    ap.add_argument("--port", type=int, default=8140)
    ap.add_argument("--pending", default=PENDING)
    a = ap.parse_args()
    PENDING = a.pending
    INVITES = a.invites
    os.makedirs(os.path.dirname(PENDING), exist_ok=True)
    if not os.path.exists(PENDING):
        os.close(os.open(PENDING, os.O_CREAT | os.O_WRONLY, 0o600))
    ThreadingHTTPServer.daemon_threads = True
    print("say on http://127.0.0.1:%d" % a.port, flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()


if __name__ == "__main__":
    main()
