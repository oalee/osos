#!/usr/bin/env python3
"""WORKSPACE-2A in the browser, on a SCRATCH editor and a scratch copy of the open-science paper; never the live editor, users file or repository.

    python3 editor/test/live/run-workspace2a.py [--shots DIR] [--writer01]

Starts a private editor on 8230 (own users file, own review folder, own scratch Git repository holding a copy of the open-science paper), a small proxy on 8240
that plays the website (the built reading page, its activity.json, and /edit/ forwarded to the editor), one owner and one invited reviewer (not a guest), and runs
workspace2a-ui.py in the osos-pw Playwright image: the reading page's buttons, "Report an error" at a paragraph, the reviewer's copy and request, the owner accepting one
paragraph; then checks the scratch repository on the host (the commit on main, its trailers, no marks in what the build reads).
"""
import json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
HERE = Path(__file__).resolve().parent; EDITOR = HERE.parent.parent; OSOS = EDITOR.parent
args = sys.argv[1:]; shots = Path(args[args.index("--shots") + 1]) if "--shots" in args else OSOS / "dev/shots/2026-12-18/workspace-2a"
shots.mkdir(parents=True, exist_ok=True); os.chmod(shots, 0o777)
W = Path(tempfile.mkdtemp(prefix="osos-w2a-"))
sh = lambda *a, **k: subprocess.run(a, capture_output=True, text=True, **k).stdout
G = ["git", "-c", "user.name=Maint", "-c", "user.email=m@m", "-c", "commit.gpgsign=false"]
SLUG, DOC, LABEL = "open-science-civic-tech", "open-science-civic-tech-paper.md", "Open science paper"
main = W / "osos"; pdir = main / "site" / "projects" / SLUG; pdir.mkdir(parents=True); sh("git", "init", "-q", "-b", "main", str(main))
shutil.copy(OSOS / "site/projects" / SLUG / DOC, pdir / DOC); (main / "other.txt").write_text("not the paper\n")
sh(*G, "-C", str(main), "add", "-A"); sh(*G, "-C", str(main), "commit", "-qm", "The paper")
words = W / "words.txt"; words.write_text("zebrafoo\n")
(W / "config.json").write_text(json.dumps({"port": 8230, "collab_port": 8231, "collab_start": False, "roots": [{"label": LABEL, "path": str(pdir)}], "review_dir": str(W / "review"),
    "proposals": {"dir": str(W / "copies"), "allow": [LABEL], "papers": {LABEL: {"slug": SLUG, "doc": DOC}}}, "public_host": "ososcience.duckdns.org"}))
# the website: the built reading page with the bar linked, and the activity file (made by the real generator)
dist = W / "dist"; (dist / "en/_app").mkdir(parents=True); (dist / "fa/papers" / SLUG).mkdir(parents=True); (dist / "en/papers" / SLUG).mkdir(parents=True); (dist / "api").mkdir()
site = OSOS / "site/_build/html"
for rel in ("api/papers.json", f"en/papers/{SLUG}/index.html", f"fa/papers/{SLUG}/index.html"):
    shutil.copy(site / rel, dist / rel)
sys.path.insert(0, str(OSOS / "tools")); import paper_workspace  # noqa: E402
paper_workspace.main(str(dist))
env = dict(os.environ, OSOS_EDITOR_USERS=str(W / "users.json"), OSOS_EDITOR_FORCE_REMOTE="1", OSOS_PRIVACY_LISTS=str(words), GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="t@t")
os.environ["OSOS_EDITOR_USERS"] = env["OSOS_EDITOR_USERS"]
sys.path.insert(0, str(EDITOR)); import auth  # noqa: E402
class Site(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do(self, body=None):
        if self.path.startswith("/edit/") or self.path == "/edit":
            rq = urllib.request.Request("http://127.0.0.1:8230" + (self.path[5:] or "/"), data=body, method=self.command, headers={k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length", "accept-encoding")})
            rq.add_header("Host", "127.0.0.1:8230")
            if "Origin" in self.headers: rq.headers["Origin"] = "http://127.0.0.1:8230"   # the proxy plays the website: the editor sees its own address
            try: r = urllib.request.urlopen(rq)
            except urllib.error.HTTPError as e: r = e
            data = r.read(); self.send_response(r.status)
            for k, v in r.headers.items():
                if k.lower() not in ("transfer-encoding", "connection", "content-length"): self.send_header(k, v)
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return
        f = dist / self.path.split("?")[0].lstrip("/")
        if f.is_dir(): f = f / "index.html"
        if not f.is_file(): self.send_response(404); self.end_headers(); return
        data = f.read_bytes(); self.send_response(200)
        self.send_header("Content-Type", {".html": "text/html; charset=utf-8", ".json": "application/json", ".js": "text/javascript", ".css": "text/css"}.get(f.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self): self.do()
    def do_POST(self): self.do(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
httpd = ThreadingHTTPServer(("127.0.0.1", 8240), Site); threading.Thread(target=httpd.serve_forever, daemon=True).start()
srv = subprocess.Popen([sys.executable, str(EDITOR / "server.py"), "--port", "8230", "--config", str(W / "config.json")], env=env, stdout=open(W / "server.log", "w"), stderr=subprocess.STDOUT)
ids, rc = [], 1
try:
    time.sleep(3)
    uo, to = auth.create("Ola Owner", "author", ["*"]); ur, tr = auth.create("Dana Reviewer", "reviewer", [LABEL]); ids += [uo, ur]
    env["URL0"], env["URL1"] = f"http://127.0.0.1:8230/i/{to}", f"http://127.0.0.1:8230/i/{tr}"
    journey = "writer01-ui.py" if "--writer01" in args else "workspace2a-ui.py"
    rc = subprocess.run(f"sg docker -c \"docker run --rm --network host -e URL0 -e URL1 -v {HERE}:/t:ro -v {shots}:/shots -w /tmp osos-pw python3 /t/{journey}\"", shell=True, env=env).returncode
    log = sh("git", "-C", str(main), "log", "-3", "--format=%an|%s%n%b---")
    print("scratch main log:\n" + log)
    accepted = sh("git", "-C", str(main), "log", "-1", "--grep=^Change: accept$", "--format=%H").strip()
    c = sh("git", "-C", str(main), "log", "-1", "--format=%B", accepted)
    ok = all(x in c for x in ("Suggested-by: Dana Reviewer", "Change-request: ", "Made-by: person", "Change: accept")) and sh("git", "-C", str(main), "show", "--name-only", "--format=", accepted).split() == [f"site/projects/{SLUG}/{DOC}"]
    print(("PASS " if ok else "FAIL ") + "the accepted paragraph is a commit on main with Suggested-by, Change-request and Made-by, touching only the paper")
    stripped = subprocess.run([sys.executable, str(OSOS / "tools/strip_critic.py"), "--check", str(pdir / DOC)], capture_output=True, text=True)
    print("INFO after both decisions: strip_critic --check exit", stripped.returncode)
    rc = rc or (0 if ok else 1)
finally:
    for u in ids: auth.revoke(u)
    httpd.shutdown(); srv.terminate()
    try: srv.wait(20)
    except Exception: srv.kill()
if not os.environ.get("OSOS_KEEP_SCRATCH"): shutil.rmtree(W, ignore_errors=True)
print("work dir:", W, "| exit", rc); sys.exit(rc)
