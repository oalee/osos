#!/usr/bin/env python3
"""Runs a stage-1 Playwright test (e2e.js, source.js, phone.js, roundtrip.js ...) on a SCRATCH service, never on the live editor.

    python3 editor/test/live/run-stage1.py SCRIPT [--chapter FILE.md] [--shots DIR]

Starts a private editor service on port 8230 (live typing on 8231) with its own users file, a scratch git repository (root "Scratch")
holding a COPY of the chapter, one author ("Test Author") and one reviewer ("Test Supervisor", opens the chapter), writes urls.json for the
script (as /out/urls.json) and mounts DIR as /shots. Names are real (no double-blind). Cleans up after itself.
"""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EDITOR = HERE.parent.parent
args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
script = args[0]
chapter = Path(opt("--chapter", "/home/al/claude/osos-projects/wlf-propaganda/paper/wlf-paper-5-propaganda-analysis.md"))
work = Path(tempfile.mkdtemp(prefix="osos-stage1-test-"))
shots = Path(opt("--shots", work / "shots")); shots.mkdir(parents=True, exist_ok=True)
(work / "out").mkdir()
scratch = work / "scratch"; scratch.mkdir(); subprocess.run(["git", "init", "-q", str(scratch)])
shutil.copy(chapter, scratch / chapter.name)
subprocess.run(["git", "-C", str(scratch), "add", "-A"]); subprocess.run(["git", "-C", str(scratch), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"])
(work / "config.json").write_text(json.dumps({"port": 8230, "collab_port": 8231, "roots": [{"label": "Scratch", "path": str(scratch)}],
                                              "review_dir": str(work / "review"), "public_host": "ososcience.duckdns.org"}))
env = dict(os.environ, OSOS_EDITOR_USERS=str(work / "users.json"), OSOS_EDITOR_FORCE_REMOTE="1")
os.environ["OSOS_EDITOR_USERS"] = env["OSOS_EDITOR_USERS"]
sys.path.insert(0, str(EDITOR)); import auth  # noqa: E402
srv = subprocess.Popen([sys.executable, str(EDITOR / "server.py"), "--port", "8230", "--config", str(work / "config.json")], env=env,
                       stdout=open(work / "server.log", "w"), stderr=subprocess.STDOUT)
ids = []; rc = 1
try:
    time.sleep(7)
    start = "Scratch/" + chapter.name
    ua, ta = auth.create("Test Author", "author", ["Scratch"], start=start)
    ur, tr = auth.create("Test Supervisor", "reviewer", ["Scratch"], start=start); ids = [ua, ur]
    (work / "out" / "urls.json").write_text(json.dumps({"author": f"http://127.0.0.1:8230/i/{ta}", "reviewer": f"http://127.0.0.1:8230/i/{tr}"}))
    shutil.copy(HERE.parent / script, work / "out" / script)
    rc = subprocess.run(f"sg docker -c \"docker run --rm --network host -v {work}/out:/out -v {shots}:/shots -v {scratch}:/scratch -w /tmp mcr.microsoft.com/playwright:v1.49.0-noble "
                        f"sh -c 'npm i -s playwright@1.49.0 >/dev/null 2>&1 && cp /out/{script} . && node {script}'\"", shell=True).returncode
finally:
    for u in ids: auth.revoke(u)
    srv.terminate()
    try: srv.wait(30)
    except Exception: srv.kill()
    subprocess.run(["sg", "docker", "-c", "docker rm -f osos-collab-8231"], capture_output=True)
print("work dir:", work, "| shots:", shots, "| exit", rc)
sys.exit(rc)
