#!/usr/bin/env python3
"""Slice 2 browser test (G5 to G9) on a SCRATCH paper and a scratch OSOS folder, never on the real ones.

    python3 editor/test/live/run-git2.py [--shots DIR]

Starts a private editor service on 8230 (live typing off) with its own users file, a scratch paper repository (private, blind, publishable), a scratch OSOS
clone for promotion, a scratch review folder and a scratch word list; one author and one reviewer; runs git2-ui.py in the osos-pw Playwright image
(--network host, 1366 and 375), then checks the scratch paper repository on the host. Shots go to DIR (default dev/shots/2026-12-16/editor-git2).
"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; EDITOR = HERE.parent.parent; OSOS = EDITOR.parent
args = sys.argv[1:]; shots = Path(args[args.index("--shots") + 1]) if "--shots" in args else OSOS / "dev/shots/2026-12-16/editor-git2"
shots.mkdir(parents=True, exist_ok=True); os.chmod(shots, 0o777)
W = Path(tempfile.mkdtemp(prefix="osos-git2-ui-"))
sh = lambda *a, **k: subprocess.run(a, capture_output=True, text=True, **k).stdout
G = ["git", "-c", "user.name=Maint", "-c", "user.email=m@m", "-c", "commit.gpgsign=false"]
top = W / "wlf"; (top / "paper").mkdir(parents=True); (top / "study").mkdir(); sh("git", "init", "-q", "-b", "main", str(top))
CHAP = """# Chapter 5: Propaganda analysis

This chapter describes the groups of accounts and how they were counted [@castells2015networks].

## Method

Each user is assigned a group by counting their use of labelled hashtags. An affiliation is ignored if the user used its hashtags fewer than five times.

## Results

The share fell to 0.75% in the second period. Most of the first posts with the slogan came from one network.
"""
(top / "paper" / "chap.md").write_text(CHAP); (top / "study" / "checks.yml").write_text("checks: []\n")
sh(*G, "-C", str(top), "add", "-A"); sh(*G, "-C", str(top), "commit", "-qm", "Early draft of chapter 5")
(top / "paper" / "chap.md").write_text(CHAP.replace("how they were counted", "how they were counted and checked")); sh(*G, "-C", str(top), "commit", "-qam", "Chapter 5: one more phrase")
osos = W / "osos"; sh("git", "clone", "-q", "--no-hardlinks", str(OSOS), str(osos))
words = W / "words.txt"; words.write_text("zebrafoo\n")
(W / "config.json").write_text(json.dumps({"port": 8230, "collab_port": 8231, "collab_start": False, "roots": [{"label": "WLF paper", "path": str(top / "paper")}], "private_roots": ["WLF paper"], "blind_roots": ["WLF paper"],
    "projects": {"WLF paper": "wlf-propaganda"}, "publish_roots": ["WLF paper"], "checks": {"WLF paper": str(top / "study" / "checks.yml")}, "review_dir": str(W / "review"), "osos_root": str(osos), "public_host": "ososcience.duckdns.org"}))
env = dict(os.environ, OSOS_EDITOR_USERS=str(W / "users.json"), OSOS_EDITOR_FORCE_REMOTE="1", OSOS_PRIVACY_LISTS=str(words), GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="t@t")
os.environ["OSOS_EDITOR_USERS"] = env["OSOS_EDITOR_USERS"]
sys.path.insert(0, str(EDITOR)); import auth, pseudonym  # noqa: E402
srv = subprocess.Popen([sys.executable, str(EDITOR / "server.py"), "--port", "8230", "--config", str(W / "config.json")], env=env, stdout=open(W / "server.log", "w"), stderr=subprocess.STDOUT)
ids, rc = [], 1
try:
    time.sleep(3)
    ua, ta = auth.create("Test Author", "author", ["*"]); ur, tr = auth.create_guest("reviewer", roots=["WLF paper"]); ids += [ua, ur]
    env["URL0"], env["URL1"] = f"http://127.0.0.1:8230/i/{ta}", f"http://127.0.0.1:8230/i/{tr}"
    env["NAMES"] = pseudonym.get("WLF paper", ua) + "," + pseudonym.get("WLF paper", ur)
    rc = subprocess.run(f"sg docker -c \"docker run --rm --network host -e URL0 -e URL1 -e NAMES -v {HERE}:/t:ro -v {shots}:/shots -w /tmp osos-pw python3 /t/git2-ui.py\"", shell=True, env=env).returncode
    # the host checks the scratch paper repository
    log = sh("git", "-C", str(top), "log", "--format=%an|%cn|%s", "-3"); print("paper log:\n" + log)
    c = sh("git", "-C", str(top), "log", "-1", "--format=%B%n%an"); ok = "Change: version" in c and "{>>" not in sh("git", "-C", str(top), "show", "HEAD:paper/chap.md") and "zebrafoo" not in sh("git", "-C", str(top), "log", "-p", "--all")
    print(("PASS " if ok else "FAIL ") + "the scratch paper repository holds one public commit, without marks and without the planted word"); rc = rc or (0 if ok else 1)
    print("record commit in the scratch OSOS folder:", sh("git", "-C", str(osos), "log", "-1", "--format=%s|%an").strip())
finally:
    for u in ids: auth.revoke(u)
    srv.terminate()
    try: srv.wait(20)
    except Exception: srv.kill()
import shutil
if not os.environ.get("OSOS_KEEP_SCRATCH"): shutil.rmtree(W, ignore_errors=True)   # the clone of the OSOS folder is about 1 GB; /tmp filled up when these stayed
print("work dir:", W, "| exit", rc); sys.exit(rc)
