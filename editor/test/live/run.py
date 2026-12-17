#!/usr/bin/env python3
"""Runs a live-typing / double-blind test on a SCRATCH copy, never on the real paper.

    python3 editor/test/live/run.py SCRIPT [ROLE ...] [--dir WORKDIR] [--secs N]

SCRIPT is a Playwright script in this folder (live-typing.js, live-reconnect.js, live-outside.js) or a Python script (blind.py).
It starts a private editor service on ports 8230 (editor) and 8231 (live typing container osos-collab-8231) with its own users file,
its own review folder and a scratch git repository (root "Scratch", double-blind), creates one temporary guest per ROLE
(author, reviewer or owner = a non-guest author who may invite guests; links only in this process's environment as URL0, URL1, ...), runs SCRIPT, revokes the guests and stops everything.
Script helpers: it may write /out/restart to make this driver restart the live-typing container (answer: /out/restarted).
Needs docker (Playwright image, node:22-slim) and a built editor/static/app.js.
"""
import json, os, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EDITOR = HERE.parent.parent
args = sys.argv[1:]
work = Path(args[args.index("--dir") + 1]) if "--dir" in args else Path(tempfile.mkdtemp(prefix="osos-live-test-"))
import atexit, os, shutil
if "--dir" not in args and not os.environ.get("OSOS_KEEP_SCRATCH"): atexit.register(shutil.rmtree, work, True)   # scratch clones are ~1 GB; /tmp filled up when they stayed

secs = args[args.index("--secs") + 1] if "--secs" in args else "30"
rest = [a for i, a in enumerate(args) if a not in ("--dir", "--secs") and (i == 0 or args[i - 1] not in ("--dir", "--secs"))]
script, roles = rest[0], rest[1:] or ["author", "author", "reviewer"]
work.mkdir(parents=True, exist_ok=True)
(work / "out").mkdir(exist_ok=True)
scratch, review = work / "scratch", work / "review"
if not scratch.exists():
    scratch.mkdir(); subprocess.run(["git", "init", "-q", str(scratch)])
    (scratch / "note.md").write_text("# Scratch note\n\nFirst paragraph here about alpha.\n\nSecond paragraph about beta.\n\nThird paragraph about gamma.\n")
    subprocess.run(["git", "-C", str(scratch), "add", "-A"]); subprocess.run(["git", "-C", str(scratch), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"])
openr = work / "open"
if not openr.exists():   # a second, NOT blind root (like the public Site)
    openr.mkdir(); subprocess.run(["git", "init", "-q", str(openr)]); (openr / "open.md").write_text("# Open\n\nPublic text.\n")
    subprocess.run(["git", "-C", str(openr), "add", "-A"]); subprocess.run(["git", "-C", str(openr), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"])
(work / "config.json").write_text(json.dumps({"port": 8230, "collab_port": 8231, "roots": [{"label": "Scratch", "path": str(scratch)}, {"label": "Open", "path": str(openr)}, {"label": "Sandbox", "path": str(work / "sandbox")}] + ([{"label": "Requests", "path": str(work / "requests")}] if (work / "requests").exists() else []), "blind_roots": ["Scratch"], "projects": {"Scratch": "wlf-propaganda"}, "private_roots": (["Requests"] if (work / "requests").exists() else []), "requests": ({"Scratch": "Requests"} if (work / "requests").exists() else {}),
                                              "sandbox": {"root": "Sandbox", "max_guests": int(os.environ.get("SANDBOX_MAX", "50")), "hours": 24, "per_minute": 6}, "proposals": {"dir": str(work / "copies")}, "review_dir": str(review), "public_host": "ososcience.duckdns.org", **({"roots_extra": 1} if False else {}), **({"checks": {"Scratch": str(work / "checks.yml")}} if (work / "checks.yml").exists() else {})}))
if not (work / "profile.yml").exists():   # the author's pen name for this scratch run (the real one is data/profile.yml and is never read here)
    (work / "profile.yml").write_text("pseudonym: Amber Falcon\n")
if (work / "config_extra.json").exists():   # more config for one test (reviewer_hide, ...)
    cfg = json.loads((work / "config.json").read_text()); cfg.update(json.loads((work / "config_extra.json").read_text())); (work / "config.json").write_text(json.dumps(cfg))
env = dict(os.environ, OSOS_EDITOR_USERS=str(work / "users.json"), OSOS_EDITOR_FORCE_REMOTE="1", TEST_SECS=secs, OSOS_AUTHOR_PROFILE=str(work / "profile.yml"))
os.environ["OSOS_EDITOR_USERS"] = env["OSOS_EDITOR_USERS"]; os.environ["OSOS_AUTHOR_PROFILE"] = env["OSOS_AUTHOR_PROFILE"]
sys.path.insert(0, str(EDITOR)); import auth, pseudonym  # noqa: E402
srv = subprocess.Popen([sys.executable, str(EDITOR / "server.py"), "--port", "8230", "--config", str(work / "config.json")], env=env,
                       stdout=open(work / "server.log", "w"), stderr=subprocess.STDOUT)
ids = []; rc = 1
try:
    for _ in range(60):
        try:
            subprocess.run(["curl", "-sf", "http://127.0.0.1:8230/api/me"], capture_output=True, check=False); break
        except Exception: pass
        time.sleep(0.5)
    time.sleep(6)   # the live-typing container starts with the editor
    for i, r in enumerate(roles):
        uid, tok = auth.create("Test Owner", "author", ["*"]) if r == "owner" else auth.create_guest("reviewer", roots=["Scratch"], bundle=True, start=(work / "start.txt").read_text().strip() if (work / "start.txt").exists() else None, question=(work / "question.txt").read_text().strip() if (work / "question.txt").exists() else None) if r == "bundle" else auth.create_guest(r, roots=["Scratch"]); ids.append(uid)
        env[f"URL{i}"] = f"http://127.0.0.1:8230/i/{tok}"
        env.setdefault("NAMES", ""); env["NAMES"] += ("," if env["NAMES"] else "") + pseudonym.get("Scratch", uid)
    stop = threading.Event()
    def watch():
        f, done = work / "out" / "restart", work / "out" / "restarted"
        while not stop.is_set():
            if f.exists():
                f.unlink(); subprocess.run(["sg", "docker", "-c", "docker kill osos-collab-8231"], capture_output=True); time.sleep(7)   # the editor service restarts it; done.write_text("1")
            time.sleep(0.3)
    threading.Thread(target=watch, daemon=True).start()
    if script.endswith(".py"):
        rc = subprocess.run([sys.executable, str(HERE / script)], env=dict(env, WORK=str(work))).returncode
    else:
        pe = " ".join(f"-e URL{i}" for i in range(len(roles)))
        rc = subprocess.run(f"sg docker -c \"docker run --rm --network host -e NAMES -e TEST_SECS -e W1W {pe} -v {HERE}:/src:ro -v {work}/out:/out -v {scratch}:/scratch -v {work}/requests:/requests -w /tmp "
                            f"mcr.microsoft.com/playwright:v1.49.0-noble sh -c 'npm i -s playwright@1.49.0 >/dev/null 2>&1 && cp /src/{script} . && node {script}'\"", shell=True, env=env).returncode
    stop.set()
finally:
    for u in ids: auth.revoke(u)
    srv.terminate()
    try: srv.wait(30)
    except Exception: srv.kill()
    subprocess.run(["sg", "docker", "-c", "docker rm -f osos-collab-8231"], capture_output=True)
print("work dir:", work, "| exit", rc)
sys.exit(rc)
