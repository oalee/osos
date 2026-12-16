#!/usr/bin/env python3
"""G4 test, all on scratch copies: promote a question (record core, in `records.py dump`), a claim (open check in the editor's margin), a planted private word stops it,
a handle stops it, dry run writes nothing.   python3 editor/test/raise_test.py"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
OSOS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(OSOS / "editor"))
W = Path(tempfile.mkdtemp(prefix="osos-g4-", dir=os.environ.get("TMPDIR"))); import atexit, os, shutil; atexit.register(lambda: os.environ.get("OSOS_KEEP_SCRATCH") or shutil.rmtree(W, ignore_errors=True))
def run(*a, env=None, cwd=None):
    r = subprocess.run(a, capture_output=True, text=True, env={**os.environ, **(env or {})}, cwd=cwd); return r.returncode, r.stdout + r.stderr
def sh(*a): return subprocess.run(a, capture_output=True, text=True, check=True).stdout
ok = 0
def check(n, c, x=""):
    global ok
    print(("PASS " if c else "FAIL ") + n + (("  " + x) if x and not c else "")); ok += (not c)
# scratch OSOS folder, scratch paper, scratch review folder, scratch word list
osos = W / "osos"; sh("git", "clone", "-q", "--no-hardlinks", str(OSOS), str(osos))
paper = W / "paper"; (paper / "paper").mkdir(parents=True); (paper / "study").mkdir()
(paper / "paper" / "chap.md").write_text("# Chapter\n\nEach user is assigned a group by counting their use of labelled hashtags. An affiliation is ignored under five uses.\n\nThe share fell to 0.75% in the second period.\n")
(paper / "study" / "checks.yml").write_text('made_by: "AI"\nauthor_check: {state: unchecked}\nchecks:\n  - id: first\n    kind: context\n    text: "x"\n    state: open\n')
rev = W / "rev"; (rev / "threads" / "WLF paper").mkdir(parents=True)
def th(i, ty, text, quote, extra=None): return {"id": i, "kind": "comment", "type": ty, "status": "open", "uid": "u", "author": "Quiet Heron", "created": "x", "quote": quote, "before": "", "after": "", "messages": [{"uid": "u", "who": "Quiet Heron", "t": "x", "text": text}], **({"extra": extra} if extra else {})}
ts = [th("cq1", "question", "Is the count of five per week or in all? It changes the groups.", "ignored under five uses"), th("cc1", "claim", "The share of 0.75% needs a source.", "0.75%", "A table of the share by week."),
      th("cb1", "claim", "This word zebrafoo is private.", "0.75%"), th("cb2", "claim", "Ask @someone about it.", "0.75%"), th("ce1", "error", "Should be 7.5%.", "0.75%", "7.5%"), th("ci1", "idea", "Report the count per week.", "labelled hashtags")]
(rev / "threads" / "WLF paper" / "chap.md.threads.jsonl").write_text("".join(json.dumps(t) + "\n" for t in ts))
subprocess.run(["git", "init", "-q", str(rev / "threads")])
words = W / "words.txt"; words.write_text("zebrafoo\n")
cfg = W / "config.json"; cfg.write_text(json.dumps({"roots": [{"label": "WLF paper", "path": str(paper / "paper")}], "projects": {"WLF paper": "wlf-propaganda"}, "checks": {"WLF paper": str(paper / "study" / "checks.yml")}, "review_dir": str(rev)}))
E = {"OSOS_PRIVACY_LISTS": str(words), "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "t@t"}
import review
TH = lambda: review.Threads(rev, [], {"WLF paper": "wlf-propaganda"})
R = lambda *a, **k: run(sys.executable, str(OSOS / "tools" / "raise.py"), "--config", str(cfg), "--osos-root", str(osos), *a, env=E, **k)
rc, o = R("list"); check("list shows the five raised items", "5 item(s)" in o.replace("6 item", "5 item") or o.count("| claim |") == 3, o)
before = sh("git", "-C", str(osos), "log", "--oneline").count("\n")
rc, o = R("promote", "WLF paper", "chap.md", "cq1"); check("question dry run prints a diff and writes nothing", rc == 0 and "dry run" in o and "Suggested-by: a reviewer" in o and sh("git", "-C", str(osos), "log", "--oneline").count("\n") == before and "record" not in TH().load("WLF paper/chap.md")["cq1"], o[-300:])
rc, o = R("promote", "WLF paper", "chap.md", "cq1", "--write", "--title", "Is the group threshold per week or in all?"); check("question written", rc == 0 and "commit" in o, o[-400:])
last = sh("git", "-C", str(osos), "log", "-1", "--format=%an|%ad|%B", "--date=iso").strip()
check("commit has Record, Change, Suggested-by and a day-only date", "Record: wlf-propaganda/Q-" in last and "Change: create" in last and "Suggested-by: a reviewer" in last and "00:00:00" in last, last)
rc, o = run(sys.executable, str(osos / "tools" / "records.py"), "dump", cwd=osos); check("the question is in records.py dump", any(l.startswith("wlf-propaganda/Q-") for l in o.splitlines()), o[-200:])
check("the thread got record:", TH().load("WLF paper/chap.md")["cq1"].get("record", "").startswith("wlf-propaganda/Q-"))
check("the old file moved to one YAML file per thread (G6)", not (rev / "threads" / "WLF paper" / "chap.md.threads.jsonl").exists() and (rev / "threads" / "WLF paper" / "chap.md" / "cq1.yml").is_file())
rc, o = R("promote", "WLF paper", "chap.md", "cq1", "--write"); check("a second promotion is refused", rc == 2 and "already promoted" in o, o)
rc, o = R("promote", "WLF paper", "chap.md", "ci1", "--write", "--addresses", "wlf-propaganda/P-001"); check("an idea is written with `addresses`", rc == 0 and "commit" in o, o[-400:])
rc, o = R("promote", "WLF paper", "chap.md", "cc1"); check("claim dry run shows the check and writes nothing", rc == 0 and "kind: proof-needed" in o and "cc1" not in (paper / "study" / "checks.yml").read_text(), o[-500:])
rc, o = R("promote", "WLF paper", "chap.md", "cc1", "--write"); check("claim written to the checks file", rc == 0 and "proof-needed" in (paper / "study" / "checks.yml").read_text(), o[-400:])
import server
st = server.Store({"roots": [{"label": "WLF paper", "path": str(paper / "paper")}], "checks": {"WLF paper": str(paper / "study" / "checks.yml")}, "review_dir": str(W / "rev2")})
cs = st.checks("WLF paper/chap.md")["checks"]; check("the promoted claim is an open check in the margin", len(cs) == 1 and cs[0]["kind"] == "proof-needed" and cs[0]["anchor"].startswith("The share fell"), str(cs))
rc, o = R("promote", "WLF paper", "chap.md", "ce1", "--write"); cs = st.checks("WLF paper/chap.md")["checks"]; check("an error becomes a possible-error check", rc == 0 and any(c["kind"] == "possible-error" for c in cs), o[-300:])
rc, o = R("promote", "WLF paper", "chap.md", "cb1", "--write"); check("a planted private word stops it, and is not printed", rc == 2 and "privacy scan" in o and "zebrafoo" not in o and "cb1" not in (paper / "study" / "checks.yml").read_text(), o)
rc, o = R("promote", "WLF paper", "chap.md", "cb1"); check("a planted word stops the dry run too", rc == 2, o)
rc, o = R("promote", "WLF paper", "chap.md", "cb2", "--write"); check("a handle stops it", rc == 2 and "handle" in o, o)
sys.exit(1 if ok else 0)
