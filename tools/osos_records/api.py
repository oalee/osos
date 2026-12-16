#!/usr/bin/env python3
"""OSOS records API, version 1. AI draft, not reviewed by a person. Stdlib plus the PyYAML the loader already uses.

  python3 tools/osos_records/api.py [--port 8150] [--bind 127.0.0.1] [--root REPO] [--editor-config editor/config.json]

READ (public, no login; only what the site already publishes):
  GET /api/v1/health                              {ok, commit, records, links, built_at}
  GET /api/v1/kinds                               kinds with counts, link types with counts
  GET /api/v1/records?kind=&scope=&subject=&q=&limit=&offset=     summaries, ordered by id; subject = a record id the record links to or from
  GET /api/v1/records/<scope>/<id>                the record and its links out and in

WRITE (design only, nothing is written by any path in this file): behind an invite token of an author (Authorization: Bearer <token>,
checked read-only against editor/users.local.json; the file is never changed):
  POST /api/v1/records                  {kind, title, scope?, audience?, text?, sentence?, links?: [[type, to]], area?, tags?, note?}   -> core.new
  POST /api/v1/records/<scope>/<id>/set      {assign: ["field=value"], note?}                                                       -> core.set
  POST /api/v1/records/<scope>/<id>/link     {type, to, note?}                                                                    -> core.link
  POST /api/v1/records/<scope>/<id>/status   {status, note}                                                                       -> core.status
Every one answers {dry_run: true, written: false, diff, commit_message, files}. A body with dry_run false is refused (403): writing
for real stays off until the author decides.

How it reads: the index is built from the files of the Git commit HEAD of the repository (git archive), never from the working tree,
so unsaved drafts cannot show; it is rebuilt when HEAD moves (checked at most once a second). SQLite in memory is the index.
Privacy: a project with `blind: true` in site/map/graph.yml (or in the editor's blind_roots and not yet revealed) shows no person's name:
a person attached only to blind projects is withheld entirely, every other person loses the blind projects and their records from her
lists, and the names are removed from every text. Notes pass tools/api.py is_public or become "(note withheld)". Private roots are
outside site/, which is all this reads. CORS: no Access-Control-Allow-Origin header is ever sent (same origin only). No address is
written or logged; the rate limit (60 reads a minute) lives in memory.
"""
import argparse, collections, hashlib, json, os, re, secrets, sqlite3, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
from osos_records import core, loader  # noqa: E402

WITHHELD = "(note withheld)"
LIST_FIELDS = ("id", "kind", "scope", "title", "status", "date", "lang", "audience", "sentence")
PER_MINUTE = 60
MAX_BODY = 64 * 1024
PATHS = ["site", "projects/repos.yml"]
BLIND_KEYS = ("lead", "who", "authors", "people", "reviewers")
ARCHIVE_EXCLUDE = ":!site/_build"


def sh(root, *a, text=True):
    return subprocess.run(["git", "-C", root] + list(a), capture_output=True, text=text, check=True).stdout


def privacy():
    """tools/api.py is_public with its word list; None when the list is missing (then every note is withheld: fail closed)"""
    try:
        import api as site_api
        words = [w.strip().lower() for w in open(site_api.WORDS, encoding="utf-8") if w.strip()]
        return lambda t: site_api.is_public(t, words)
    except (OSError, SystemExit, ImportError):
        return lambda t: False


# ------------------------------------------------------------------------------------------------------------------ the index
def blind_slugs(store, editor_config=None):
    blind = {s for s, p in store.projects.items() if p.get("blind")}
    if editor_config and os.path.exists(editor_config):
        try:
            cfg = json.load(open(editor_config, encoding="utf-8"))
            revealed = {}
            try:
                revealed = json.load(open(os.path.join(cfg.get("review_dir") or "", "blind.json"), encoding="utf-8"))
            except (OSError, ValueError):
                pass
            for label in cfg.get("blind_roots", []):
                slug = (cfg.get("projects") or {}).get(label)
                if slug and label not in revealed:
                    blind.add(slug)
        except (OSError, ValueError):
            pass
    return blind


def in_blind(rid, blind):
    scope = rid.split("/")[0]
    return scope in blind or (scope == "project" and rid.split("/", 1)[1] in blind)


def filtered(store, blind, ok):
    """-> (records, links) with the blind projects' people removed. Pure; the store is not changed."""
    persons = {rid: r for rid, r in store.records.items() if r["kind"] == "person"}
    withheld, near = set(), set()      # persons shown nowhere; every person name that belongs to a blind project (hidden inside its records)
    for rid, r in persons.items():
        projs = [str(p).split("/")[-1] for p in (r.get("extra") or {}).get("projects") or []]
        if any(p in blind for p in projs):
            near.add(r.get("title") or "")
            if all(p in blind for p in projs):
                withheld.add(rid)
    gone = {persons[i].get("title") or "" for i in withheld}
    gone_rx = re.compile("|".join(re.escape(n) for n in sorted(gone | {persons[i]["id"].split("/", 1)[1] for i in withheld}, key=len, reverse=True) if n), re.I) if withheld else None
    near_rx = re.compile("|".join(re.escape(n) for n in sorted(near, key=len, reverse=True) if n), re.I) if near else None

    def scrub(v, rx):
        if rx is None:
            return v
        if isinstance(v, str):
            return rx.sub("[name withheld]", v)
        if isinstance(v, list):
            return [scrub(x, rx) for x in v]
        if isinstance(v, dict):
            return {k: scrub(x, rx) for k, x in v.items()}
        return v

    recs = {}
    for rid, r in store.records.items():
        if rid in withheld:
            continue
        r = json.loads(json.dumps(loader.jsonable(r)))
        ex = r.get("extra")
        if in_blind(rid, blind):
            for k in BLIND_KEYS:
                (ex or {}).pop(k, None)
            r = scrub(r, near_rx)
        if r["kind"] == "person" and ex:
            for k in ("projects", "lead"):
                if k in ex:
                    ex[k] = [x for x in ex[k] if not in_blind(x if "/" in str(x) else "project/" + str(x), blind)]
        r = scrub(r, gone_rx)
        if r.get("status_note") and not ok(r["status_note"]):
            r["status_note"] = WITHHELD
        recs[rid] = r
    links = []
    for l in store.links:
        a, b = l["from"], l["to"]
        if a in withheld or b in withheld or a not in recs or (b not in recs and b in store.records):
            continue
        if (in_blind(a, blind) or in_blind(b, blind)) and (store.records.get(a, {}).get("kind") == "person" or store.records.get(b, {}).get("kind") == "person"):
            continue
        note = l.get("note")
        if note and not ok(note):
            note = WITHHELD
        links.append({"from": a, "type": l["type"], "to": b, "by": None if (in_blind(a, blind) or in_blind(b, blind)) else l.get("by"),
                      "note": scrub(note, gone_rx if not in_blind(a, blind) else near_rx or gone_rx)})
    return recs, links


class Index:
    def __init__(self, root, editor_config=None):
        self.root, self.editor_config = root, editor_config
        self.ok = privacy()
        self.lock = threading.Lock()
        self.head, self.checked, self.db, self.built_at = None, 0.0, None, None
        self.refresh(force=True)

    def head_now(self):
        try:
            return sh(self.root, "rev-parse", "HEAD").strip()
        except subprocess.CalledProcessError:
            return None

    def refresh(self, force=False):
        now = time.time()
        if not force and now - self.checked < 1:
            return
        with self.lock:
            self.checked = now
            h = self.head_now()
            if h is None or (h == self.head and not force):
                return
            with tempfile.TemporaryDirectory() as td:
                tar = subprocess.run(["git", "-C", self.root, "archive", h, "--"] + PATHS + [ARCHIVE_EXCLUDE], capture_output=True, check=True).stdout
                subprocess.run(["tar", "-x", "-C", td], input=tar, check=True)
                store = loader.load_all(td)
            recs, links = filtered(store, blind_slugs(store, self.editor_config), self.ok)
            db = sqlite3.connect(":memory:", check_same_thread=False)
            db.execute("create table r(id text primary key, kind, scope, title, status, search, body)")
            db.execute("create table l(a, type, b, by, note)")
            for rid, r in recs.items():
                search = " ".join(str(r.get(k) or "") for k in ("title", "sentence", "text")).lower()
                db.execute("insert into r values (?,?,?,?,?,?,?)", (rid, r["kind"], r["scope"], r.get("title"), r.get("status"), search, json.dumps(r, ensure_ascii=False)))
            db.executemany("insert into l values (?,?,?,?,?)", [(l["from"], l["type"], l["to"], l["by"], l["note"]) for l in links])
            db.execute("create index la on l(a)"); db.execute("create index lb on l(b)")
            self.db, self.head, self.built_at = db, h, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    # --- queries
    def health(self):
        self.refresh()
        return {"ok": True, "commit": self.head, "records": self.db.execute("select count(*) from r").fetchone()[0],
                "links": self.db.execute("select count(*) from l").fetchone()[0], "built_at": self.built_at}

    def kinds(self):
        self.refresh()
        schema = json.load(open(os.path.join(loader.ROOT, "schema", "record.schema.json"), encoding="utf-8"))
        counts = dict(self.db.execute("select kind, count(*) from r group by kind"))
        return {"commit": self.head, "kinds": [{"kind": k, "count": counts.get(k, 0)} for k in schema["properties"]["kind"]["enum"]],
                "link_types": [{"type": t, "count": n} for t, n in self.db.execute("select type, count(*) from l group by type order by 2 desc, 1")]}

    def records(self, kind=None, scope=None, subject=None, q=None, limit=50, offset=0):
        self.refresh()
        where, args = [], []
        if kind:
            where.append("kind = ?"); args.append(kind)
        if scope:
            where.append("scope = ?"); args.append(scope)
        if subject:
            where.append("(id in (select a from l where b = ?) or id in (select b from l where a = ?))"); args += [subject, subject]
        if q:
            for w in q.lower().split()[:8]:
                where.append("search like ? escape '\\'"); args.append("%" + w.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")
        w = (" where " + " and ".join(where)) if where else ""
        total = self.db.execute("select count(*) from r" + w, args).fetchone()[0]
        rows = self.db.execute("select body from r" + w + " order by id limit ? offset ?", args + [limit, offset]).fetchall()
        out = []
        for (b,) in rows:
            r = json.loads(b)
            out.append({k: r.get(k) for k in LIST_FIELDS if r.get(k) is not None})
        return {"commit": self.head, "total": total, "limit": limit, "offset": offset, "records": out}

    def record(self, rid):
        self.refresh()
        row = self.db.execute("select body from r where id = ?", (rid,)).fetchone()
        if not row:
            return None
        r = json.loads(row[0])
        lout = [{"type": t, "to": b, **({"by": by} if by else {}), **({"note": n} if n else {})}
                for t, b, by, n in self.db.execute("select type, b, by, note from l where a = ? order by type, b", (rid,))]
        lin = [{"type": t, "from": a, **({"by": by} if by else {}), **({"note": n} if n else {})}
               for t, a, by, n in self.db.execute("select type, a, by, note from l where b = ? order by type, a", (rid,))]
        return {"commit": self.head, "record": r, "links_out": lout, "links_in": lin}


# ------------------------------------------------------------------------------------------------------------------ auth (read only)
def author_for_token(token, users_file):
    """invite token -> user dict when it is a live author invite; never writes the users file, never makes a session"""
    if not token or not os.path.exists(users_file):
        return None
    try:
        users = json.load(open(users_file, encoding="utf-8")).get("users", {})
    except (OSError, ValueError):
        return None
    th = hashlib.sha256(token.encode()).hexdigest()
    for u in users.values():
        if secrets.compare_digest(u.get("token_hash", ""), th):
            if u.get("revoked") or (u.get("expires") and u["expires"] < time.time()) or u.get("role") != "author":
                return None
            return u
    return None


# ------------------------------------------------------------------------------------------------------------------ server
class Limiter:
    def __init__(self, per_minute=PER_MINUTE):
        self.per_minute = per_minute
        self.hits, self.lock = collections.defaultdict(list), threading.Lock()

    def allow(self, key):
        now = time.time()
        with self.lock:
            h = [t for t in self.hits[key] if now - t < 60]
            ok = len(h) < self.per_minute
            if ok:
                h.append(now)
            self.hits[key] = h
            if len(self.hits) > 5000:
                self.hits = collections.defaultdict(list, {k: v for k, v in self.hits.items() if v and now - v[-1] < 60})
            return ok


def make_handler(index, users_file, root, per_minute=PER_MINUTE):
    limiter = Limiter(per_minute)

    class H(BaseHTTPRequestHandler):
        server_version = "osos-records-api"
        sys_version = ""

        def log_message(self, *a):      # no access log: no addresses on disk
            pass

        def send(self, code, obj, headers=()):
            b = json.dumps(obj, ensure_ascii=False, indent=1).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            for k, v in headers:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(b)

        def addr(self):
            a = self.client_address[0]
            return (self.headers.get("X-Forwarded-For", "").split(",")[-1].strip() or a) if a in ("127.0.0.1", "::1") else a

        def do_GET(self):
            u = urlparse(self.path)
            if not limiter.allow(self.addr()):
                return self.send(429, {"error": "too many requests"}, [("Retry-After", "30")])
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            p = u.path.rstrip("/")
            try:
                if p == "/api/v1/health":
                    return self.send(200, index.health())
                if p == "/api/v1/kinds":
                    return self.send(200, index.kinds())
                if p == "/api/v1/records":
                    try:
                        limit = max(1, min(int(q.get("limit", 50)), 200)); offset = max(0, int(q.get("offset", 0)))
                    except ValueError:
                        return self.send(400, {"error": "limit and offset are numbers"})
                    return self.send(200, index.records(q.get("kind"), q.get("scope"), q.get("subject"), (q.get("q") or "")[:200], limit, offset))
                m = re.fullmatch(r"/api/v1/records/([a-z0-9][a-z0-9-]*)/([A-Za-z0-9._-]+)", p)
                if m:
                    r = index.record(m.group(1) + "/" + m.group(2))
                    return self.send(200, r) if r else self.send(404, {"error": "no such record"})
            except Exception:       # never show a traceback or a path
                return self.send(500, {"error": "server error"})
            self.send(404, {"error": "not found"})

        def do_POST(self):
            if not limiter.allow(self.addr()):
                return self.send(429, {"error": "too many requests"}, [("Retry-After", "30")])
            auth = self.headers.get("Authorization", "")
            user = author_for_token(auth[7:].strip(), users_file) if auth.startswith("Bearer ") else None
            if not user:
                return self.send(401, {"error": "an author invite token is needed (Authorization: Bearer ...)"})
            try:
                n = int(self.headers.get("Content-Length", 0))
                if n > MAX_BODY:
                    return self.send(413, {"error": "body too large"})
                body = json.loads(self.rfile.read(n) or b"{}")
                assert isinstance(body, dict)
            except (ValueError, AssertionError):
                return self.send(400, {"error": "body must be a JSON object"})
            if body.get("dry_run", True) is not True:
                return self.send(403, {"error": "writing is off: only dry runs are served until the author decides"})
            p = urlparse(self.path).path.rstrip("/")
            c = core.Core(root, core.made_by(None, env=""))     # an AI by default: a request can never claim to be a person
            try:
                if p == "/api/v1/records":
                    links = [(str(t), str(to)) for t, to in body.get("links") or []]
                    plan = c.new(body.get("kind", ""), body.get("scope", "osos"), body.get("title", ""), body.get("audience", "general"), body.get("text"),
                                 body.get("sentence"), body.get("fields") or [], links, body.get("area"), body.get("infrastructures") or [], body.get("tags") or [],
                                 body.get("plain_title"), body.get("note"))
                else:
                    m = re.fullmatch(r"/api/v1/records/([a-z0-9][a-z0-9-]*/[A-Za-z0-9._-]+)/(set|link|status)", p)
                    if not m:
                        return self.send(404, {"error": "not found"})
                    rid, op = m.groups()
                    if op == "set":
                        plan = c.set(rid, [str(a) for a in body.get("assign") or []], body.get("note"))
                    elif op == "link":
                        plan = c.link(rid, str(body.get("type", "")), str(body.get("to", "")), body.get("note"))
                    else:
                        plan = c.status(rid, str(body.get("status", "")), body.get("note"))
                return self.send(200, {"dry_run": True, "written": False, "diff": plan.diff(), "commit_message": plan.message(), "files": plan.files})
            except (core.RecordError, ValueError, TypeError) as e:
                return self.send(422, {"error": str(e)})
            except Exception:
                return self.send(500, {"error": "server error"})

        def do_OPTIONS(self):       # no CORS preflight is ever answered: other origins cannot call this from a browser
            self.send(405, {"error": "same origin only"})

    return H


def serve(root, port, bind="127.0.0.1", editor_config=None, users_file=None, per_minute=PER_MINUTE):
    index = Index(root, editor_config)
    users_file = users_file or os.environ.get("OSOS_EDITOR_USERS") or os.path.join(os.path.dirname(TOOLS), "editor", "users.local.json")
    srv = ThreadingHTTPServer((bind, port), make_handler(index, users_file, root, per_minute))
    return srv


def main():
    repo = os.path.dirname(TOOLS)
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8150)
    ap.add_argument("--bind", default="127.0.0.1")
    ap.add_argument("--root", default=repo)
    ap.add_argument("--editor-config", default=os.path.join(repo, "editor", "config.json"))
    a = ap.parse_args()
    srv = serve(a.root, a.port, a.bind, a.editor_config)
    print("osos-records-api on %s:%d" % (a.bind, a.port), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
