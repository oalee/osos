#!/usr/bin/env python3
"""OSOS writing editor: a small standalone service (stdlib only) next to the Git repositories.

    python3 editor/server.py [--port 8130] [--config editor/config.json]

Serves the editor page and a JSON API: list / open / save (a Git commit with the writer's name) / history / diff /
merge. Binds to 127.0.0.1 only. It never pushes: it only commits locally in the repository that owns the file.
Real login comes later; until then the name typed in the browser is used as the commit author.
"""
import argparse, hashlib, json, os, re, subprocess, sys, tempfile, threading, mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

HERE = Path(__file__).resolve().parent
STATIC = HERE / "static"
DEFAULT_ROOTS = [
    {"label": "Site", "path": str(HERE.parent / "site")},
    {"label": "WLF paper", "path": "/home/al/claude/osos-projects/wlf-propaganda/paper"},
]
SAVE_LOCK = threading.Lock()
MAX_BYTES = 5_000_000


class Api(Exception):
    def __init__(self, code, msg, **extra):
        self.code, self.msg, self.extra = code, msg, extra


def load_config(path):
    cfg = {"port": 8130, "roots": DEFAULT_ROOTS}
    if path and Path(path).exists():
        cfg.update(json.loads(Path(path).read_text()))
    labels = [r["label"] for r in cfg["roots"]]
    if len(set(labels)) != len(labels) or any("/" in l for l in labels):
        sys.exit("root labels must be unique and contain no '/'")
    return cfg


def _balanced(text, i):
    """text[i] is '{': return the index after the matching '}'."""
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "{": depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0: return j + 1
    return len(text)


def _tex(s):
    s = re.sub(r"\\[`'^\"~=.]\s*\{?\\?(\w)\}?", r"\1", s)
    s = re.sub(r"\\[a-zA-Z]+\s*", "", s)
    return re.sub(r"[{}]", "", s).replace("\\", "").strip()


def parse_bib(text):
    out = {}
    for m in re.finditer(r"@(\w+)\s*([{(])\s*([^,\s]+)\s*,", text):
        if m.group(1).lower() in ("comment", "string", "preamble"):
            continue
        end = _balanced(text, text.index("{", m.start())) if m.group(2) == "{" else text.find(")", m.end())
        body, fields, i = text[m.end():end], {}, 0
        for f in re.finditer(r"(\w+)\s*=\s*", body):
            if f.start() < i: continue
            j = f.end()
            if j < len(body) and body[j] == "{":
                k = _balanced(body, j); val = body[j + 1:k - 1]
            elif j < len(body) and body[j] == '"':
                k = body.find('"', j + 1); k = len(body) if k < 0 else k; val = body[j + 1:k]; k += 1
            else:
                k = j
                while k < len(body) and body[k] not in ",}\n": k += 1
                val = body[j:k]
            fields[f.group(1).lower()] = re.sub(r"\s+", " ", val)
            i = k
        authors = [a.strip() for a in re.split(r"\s+and\s+", fields.get("author", fields.get("editor", ""))) if a.strip()]
        sur = []
        for a in authors:
            a = _tex(a) if "{" not in a or "," in a else a
            raw = fields.get("author", "")
            sur.append(_tex(a.split(",")[0]) if "," in a else _tex(a.split()[-1]) if a.split() else a)
        y = re.search(r"\d{4}", fields.get("year", fields.get("date", "")))
        out[m.group(3)] = {"authors": sur, "year": y.group(0) if y else "", "title": _tex(fields.get("title", "")),
                           "venue": _tex(fields.get("journal", fields.get("booktitle", fields.get("publisher", ""))))}
    return out


def git(cwd, *args, check=True, input=None, env=None):
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, input=input,
                       env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **(env or {})})
    if check and r.returncode != 0:
        raise Api(500, (r.stderr or r.stdout).strip() or "git failed")
    return r


class Store:
    def __init__(self, cfg):
        self.roots = {r["label"]: Path(r["path"]).resolve() for r in cfg["roots"]}
        self.extra_bib = {r["label"]: [Path(b) for b in r.get("bib", [])] for r in cfg["roots"]}

    def bib(self, fid):
        """Bibliography entries for a file: *.bib next to it, in the root, and the root's configured extras."""
        label, root, p = self.resolve(fid)
        files = sorted(p.parent.glob("*.bib")) + sorted(root.glob("*.bib")) + self.extra_bib.get(label, [])
        out, seen = {}, set()
        for f in files:
            if f in seen or not f.is_file():
                continue
            seen.add(f)
            for k, v in parse_bib(f.read_text("utf-8", "replace")).items():
                out.setdefault(k, v)
        return {"entries": out, "files": [str(f.name) for f in seen]}

    IMG = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}

    def asset(self, fid, rel):
        label, root, p = self.resolve(fid)
        rel = (rel or "").split("#")[0].split("?")[0]
        for base in (p.parent, root):
            f = (base / rel.lstrip("/")).resolve()
            if root in f.parents and f.suffix.lower() in self.IMG and f.is_file() and not any(x.startswith(".") for x in f.relative_to(root).parts):
                return f
        raise Api(404, "No such image")

    def resolve(self, fid):
        label, _, rel = (fid or "").partition("/")
        root = self.roots.get(label)
        if not root or not rel or not rel.endswith(".md"):
            raise Api(404, "Unknown file")
        p = (root / rel).resolve()
        if root not in p.parents or any(part.startswith(".") for part in Path(rel).parts):
            raise Api(404, "Unknown file")
        if not p.is_file():
            raise Api(404, "File not found")
        return label, root, p

    def list(self):
        out = []
        for label, root in self.roots.items():
            if not root.is_dir():
                continue
            r = git(root, "ls-files", "-co", "--exclude-standard", "--", "*.md", check=False)
            if r.returncode == 0:
                rels = sorted(set(r.stdout.splitlines()))
            else:
                rels = sorted(str(p.relative_to(root)) for p in root.rglob("*.md")
                              if not any(x in ("_build", "node_modules") or x.startswith(".") for x in p.relative_to(root).parts))
            for rel in rels:
                if (root / rel).is_file() and not any(x.startswith(".") for x in Path(rel).parts):
                    out.append({"id": f"{label}/{rel}", "root": label, "path": rel})
        return out

    @staticmethod
    def repo_of(p):
        r = git(p.parent, "rev-parse", "--show-toplevel", check=False)
        return Path(r.stdout.strip()) if r.returncode == 0 else None

    def last_commit(self, p):
        r = git(p.parent, "log", "-1", "--format=%H%x1f%an%x1f%aI%x1f%s", "--", p.name, check=False)
        return self.parse_log(r.stdout)[0] if r.stdout.strip() else None

    @staticmethod
    def parse_log(s):
        out = []
        for line in s.strip().splitlines():
            h, an, ad, sub = (line.split("\x1f") + ["", "", "", ""])[:4]
            out.append({"hash": h, "short": h[:7], "author": an, "date": ad, "subject": sub})
        return out

    def read(self, fid, rev=None):
        label, root, p = self.resolve(fid)
        if rev:
            if not re.fullmatch(r"[0-9a-f]{7,40}", rev):
                raise Api(400, "Bad revision")
            r = git(p.parent, "show", f"{rev}:./{p.name}")
            return {"text": r.stdout, "version": hashlib.sha1(r.stdout.encode()).hexdigest(), "rev": rev}
        data = p.read_bytes()
        repo = self.repo_of(p)
        dirty = False
        if repo:
            dirty = bool(git(p.parent, "status", "--porcelain", "--", p.name, check=False).stdout.strip())
        return {"id": fid, "text": data.decode("utf-8"), "version": hashlib.sha1(data).hexdigest(),
                "repo": repo.name if repo else None, "git": bool(repo), "uncommitted": dirty,
                "last": self.last_commit(p) if repo else None}

    def save(self, fid, text, base_version, author, message, force=False):
        label, root, p = self.resolve(fid)
        author = re.sub(r"[<>\r\n\x00]", "", author or "").strip()[:80]
        if not author:
            raise Api(400, "Please tell us your name first.")
        if len(text.encode()) > MAX_BYTES:
            raise Api(413, "File too large")
        with SAVE_LOCK:
            cur = p.read_bytes()
            cur_v = hashlib.sha1(cur).hexdigest()
            if cur_v != base_version and not force:
                raise Api(409, "The file changed since you opened it.", current=self.read(fid))
            data = text.encode("utf-8")
            if data == cur:
                return {"unchanged": True, "version": cur_v}
            repo = self.repo_of(p)
            fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".edit-")
            try:
                os.write(fd, data); os.close(fd)
                os.chmod(tmp, p.stat().st_mode & 0o777)
                os.replace(tmp, p)
            except Exception:
                if os.path.exists(tmp): os.unlink(tmp)
                raise
            commit = None
            if repo:
                msg = (message or "").strip()[:300] or f"Edit {p.name}"
                slug = re.sub(r"[^a-z0-9]+", ".", author.lower()).strip(".") or "author"
                ident = {"GIT_AUTHOR_NAME": author, "GIT_AUTHOR_EMAIL": f"{slug}@editor.osos.local",
                         "GIT_COMMITTER_NAME": author, "GIT_COMMITTER_EMAIL": f"{slug}@editor.osos.local"}
                git(repo, "add", "--", str(p))
                r = git(repo, "-c", "commit.gpgsign=false", "commit", "-q", "-m", msg, "--only", "--", str(p), env=ident, check=False)
                if r.returncode != 0:
                    raise Api(500, "Saved to the file, but the Git commit failed: " + (r.stderr or r.stdout).strip())
                commit = self.last_commit(p)
            return {"version": hashlib.sha1(data).hexdigest(), "commit": commit, "git": bool(repo)}

    def history(self, fid):
        label, root, p = self.resolve(fid)
        r = git(p.parent, "log", "-n", "300", "--follow", "--format=%H%x1f%an%x1f%aI%x1f%s", "--", p.name, check=False)
        return {"commits": self.parse_log(r.stdout)}

    def diff(self, fid, rev):
        label, root, p = self.resolve(fid)
        if not re.fullmatch(r"[0-9a-f]{7,40}", rev or ""):
            raise Api(400, "Bad revision")
        r = git(p.parent, "show", "--no-color", "--format=%H%x1f%an%x1f%aI%x1f%B%x1e", "-U2", "--follow", rev, "--", p.name)
        head, _, patch = r.stdout.partition("\x1e")
        h, an, ad, body = (head.strip().split("\x1f") + ["", "", "", ""])[:4]
        i = patch.find("@@")
        return {"hash": h, "author": an, "date": ad, "message": body.strip(), "patch": patch[i:] if i >= 0 else ""}

    def merge(self, fid, base, mine):
        label, root, p = self.resolve(fid)
        with tempfile.TemporaryDirectory() as d:
            files = []
            for name, content in (("mine", mine), ("base", base), ("disk", p.read_text("utf-8"))):
                f = Path(d) / name; f.write_text(content, "utf-8"); files.append(str(f))
            r = subprocess.run(["git", "merge-file", "-p", "-L", "yours", "-L", "original", "-L", "on disk", *files],
                               capture_output=True, text=True)
        if r.returncode < 0 or r.returncode > 127:
            raise Api(500, "Merge failed")
        return {"merged": r.stdout, "conflicts": r.returncode, "version": hashlib.sha1(p.read_bytes()).hexdigest()}


def make_handler(store, port):
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class H(BaseHTTPRequestHandler):
        server_version = "OSOSEditor/0.1"

        def log_message(self, *a):
            pass

        def send(self, code, body, ctype="application/json; charset=utf-8"):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def guard(self):
            if self.headers.get("Host", "") not in allowed_hosts:
                raise Api(403, "Bad host")

        def do_GET(self):
            try:
                self.guard()
                u = urlparse(self.path)
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                if u.path == "/api/files":
                    return self.send(200, {"files": store.list(), "roots": list(store.roots)})
                if u.path == "/api/file":
                    return self.send(200, store.read(q.get("id"), q.get("rev")))
                if u.path == "/api/bib":
                    return self.send(200, store.bib(q.get("id")))
                if u.path == "/api/asset":
                    f = store.asset(q.get("id"), q.get("p"))
                    return self.send(200, f.read_bytes(), mimetypes.guess_type(f.name)[0] or "application/octet-stream")
                if u.path == "/api/history":
                    return self.send(200, store.history(q.get("id")))
                if u.path == "/api/diff":
                    return self.send(200, store.diff(q.get("id"), q.get("rev")))
                if u.path.startswith("/api/"):
                    raise Api(404, "Unknown call")
                rel = "index.html" if u.path in ("/", "") else u.path.lstrip("/")
                f = (STATIC / rel).resolve()
                if STATIC not in f.parents or not f.is_file():
                    raise Api(404, "Not found")
                ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                if ctype.startswith("text/") or ctype.endswith("javascript"):
                    ctype += "; charset=utf-8"
                return self.send(200, f.read_bytes(), ctype)
            except Api as e:
                self.send(e.code, {"error": e.msg, **e.extra})
            except Exception as e:  # keep the service alive
                self.send(500, {"error": f"{type(e).__name__}: {e}"})

        def do_POST(self):
            try:
                self.guard()
                if self.headers.get("X-OSOS-Editor") != "1":
                    raise Api(403, "Missing header")
                n = int(self.headers.get("Content-Length", "0"))
                if n > MAX_BYTES * 2:
                    raise Api(413, "Too large")
                d = json.loads(self.rfile.read(n) or b"{}")
                path = urlparse(self.path).path
                if path == "/api/save":
                    return self.send(200, store.save(d.get("id"), d.get("text", ""), d.get("base_version"), d.get("author"),
                                                     d.get("message"), bool(d.get("force"))))
                if path == "/api/merge":
                    return self.send(200, store.merge(d.get("id"), d.get("base", ""), d.get("mine", "")))
                raise Api(404, "Unknown call")
            except Api as e:
                self.send(e.code, {"error": e.msg, **e.extra})
            except Exception as e:
                self.send(500, {"error": f"{type(e).__name__}: {e}"})

    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int)
    ap.add_argument("--config", default=str(HERE / "config.json"))
    a = ap.parse_args()
    cfg = load_config(a.config)
    port = a.port or cfg["port"]
    store = Store(cfg)
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(store, port))
    print(f"OSOS editor on http://127.0.0.1:{port}/  roots: {', '.join(f'{k}={v}' for k, v in store.roots.items())}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
