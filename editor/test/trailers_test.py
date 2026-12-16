#!/usr/bin/env python3
"""G2 test: the trailers of a save, a comment, an accept, a restore-style edit and a named version (scratch repository).  python3 editor/test/trailers_test.py"""
import subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server, review
W = Path(tempfile.mkdtemp(prefix="osos-g2-")); import atexit, os, shutil; atexit.register(lambda: os.environ.get("OSOS_KEEP_SCRATCH") or shutil.rmtree(W, ignore_errors=True)); repo = W / "r"; repo.mkdir()
def sh(*a): return subprocess.run(a, capture_output=True, text=True, check=True).stdout
sh("git", "init", "-q", str(repo)); (repo / "a.md").write_text("one\n\ntwo\n")
sh("git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A"); sh("git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
st = server.Store({"roots": [{"label": "S", "path": str(repo)}], "review_dir": str(W / "rev")})
U = {"id": "u1", "role": "author", "name": "Quiet Heron", "color": "#000", "roots": ["*"]}
def pend(**k): st.pending[("S/a.md", "u1")] = {"first": time.time(), "last": time.time(), "name": "Quiet Heron", "comments": 0, "replies": 0, "suggestions": 0, **k}
def last(): return sh("git", "-C", str(repo), "log", "-1", "--format=%an|%cn|%B").strip()
def check(label, want, text):
    for w in want: assert w in text, (label, w, text)
    print("ok", label)
(repo / "a.md").write_text("one\n\ntwo edited\n"); pend(); st.flush("S/a.md", "u1"); check("edit", ["Doc: a.md", "Change: edit", "Made-by: person", "Quiet Heron|OSOS editor"], last())
(repo / "a.md").write_text("one {==x==}{>>c4k2m<<}\n\ntwo edited\n"); pend(comments=1, change="comment", thread="c4k2m"); st.flush("S/a.md", "u1"); check("comment", ["Change: comment", "Thread: c4k2m"], last())
(repo / "a.md").write_text("one x\n\ntwo edited\n"); pend(decided=1, change="accept", thread="s4x9q"); st.flush("S/a.md", "u1"); check("accept", ["Change: accept", "Thread: s4x9q"], last())
pend(); st.flush("S/a.md", "u1", named="Sent to the supervisor"); check("version", ["Version: Sent to the supervisor", "Change: version", "File: a.md", "Doc: a.md"], last())
d = st.diff("S/a.md", sh("git", "-C", str(repo), "rev-parse", "HEAD").strip(), U)
assert "Doc:" not in d["message"] and "Change:" not in d["message"] and "File:" not in d["message"], d["message"]; print("ok history hides trailers:", repr(d["message"]))
st.threads.update("S/a.md", lambda th: th.update({"c1": {"id": "c1"}}), "Quiet Heron", "Quiet Heron: comment", server.trailers("a.md", "comment", "c1"))
check("thread commit", ["Change: comment", "Thread: c1", "Made-by: person", "|OSOS editor|"], sh("git", "-C", str(W / "rev" / "threads"), "log", "-1", "--format=%an|%cn|%B"))
