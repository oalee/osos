#!/usr/bin/env python3
"""OSOS "say something" service: the message box of the case page (docs/CORE-EXPERIENCE.md section 3, task T4).

    python3 say/server.py [--port 8140] [--pending /home/al/claude/osos-say/pending.jsonl]

POST /say   one message from a reader: {project, part, kind, text, name?, website?}. No account, no cookies, no tracking.
GET  /say   {"ok": true}: the box asks this first; if it gets no answer it shows "Writing to the author opens soon".
Binds to 127.0.0.1 only; the site's Caddy would forward /say here once the author has said yes (not yet).

PRIVACY: messages wait in a private queue file OUTSIDE every Git repository (chmod 600). Nothing is published until the
author presses Approve in the dashboard. The client address is used only for the rate limit, in memory; it is never
written to disk and never logged. The honeypot field "website" is hidden from people; a robot that fills it gets a
normal-looking answer and nothing is stored.
LIMITS: sixth message in one minute from one address is refused (429); text 2000 characters, name 60; body 8 KB;
queue 500 messages.
"""
import argparse, collections, fcntl, json, os, re, sys, threading, time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PENDING = "/home/al/claude/osos-say/pending.jsonl"
KINDS = {"remark", "wrong", "build"}
PROBLEM_KINDS = {"metoo", "view", "buildon", "newproblem"}   # project "problems": part = problem id (or "new"), optional target = proposal slug, title for a new problem
MAX_BODY, MAX_TEXT, MAX_NAME, MAX_QUEUE = 8192, 2000, 60, 500
PER_MINUTE = 5            # five are accepted, the sixth within 60 seconds is refused
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,59}$")
PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._#:-]{0,59}$")
HITS = collections.defaultdict(collections.deque)   # address -> times; memory only
LOCK = threading.Lock()


def clean(s, limit):
    s = "".join(c for c in str(s) if c in "\n\t" or ord(c) >= 32)
    return s.strip()[:limit]


def limited(addr):
    now = time.monotonic()
    with LOCK:
        q = HITS[addr]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= PER_MINUTE:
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

    def log_message(self, *a):      # no access log: it would hold addresses
        pass


def main():
    global PENDING
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8140)
    ap.add_argument("--pending", default=PENDING)
    a = ap.parse_args()
    PENDING = a.pending
    os.makedirs(os.path.dirname(PENDING), exist_ok=True)
    if not os.path.exists(PENDING):
        os.close(os.open(PENDING, os.O_CREAT | os.O_WRONLY, 0o600))
    ThreadingHTTPServer.daemon_threads = True
    print("say on http://127.0.0.1:%d" % a.port, flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()


if __name__ == "__main__":
    main()
