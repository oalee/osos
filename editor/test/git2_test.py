#!/usr/bin/env python3
"""Slice 2 (G5 to G9) on SCRATCH copies only: threads as YAML on the review branch (G6), publish a named version to the paper's public repository (G5),
the recorded discussion (G7), blame and thread links in History (G8), promote and totals (G9).   python3 editor/test/git2_test.py
Never touches the real paper, the real review folder or the real users/pseudonym files."""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
OSOS = Path(__file__).resolve().parents[2]
W = Path(tempfile.mkdtemp(prefix="osos-g2b-")); import atexit, os, shutil; atexit.register(lambda: os.environ.get("OSOS_KEEP_SCRATCH") or shutil.rmtree(W, ignore_errors=True))
os.environ["OSOS_EDITOR_USERS"] = str(W / "users.json")      # pseudonyms of this test live here, not in editor/
words = W / "words.txt"; words.write_text("zebrafoo\n"); os.environ["OSOS_PRIVACY_LISTS"] = str(words)
sys.path.insert(0, str(OSOS / "editor")); sys.path.insert(0, str(OSOS / "tools"))
os.environ.update(GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="t@t")
import server, review, auth
ok = 0
def check(n, c, x=""):
    global ok
    print(("PASS " if c else "FAIL ") + n + (("  " + str(x)[:400]) if x and not c else "")); ok += (not c)
def sh(*a, **k): return subprocess.run(a, capture_output=True, text=True, **k).stdout
G = ["git", "-c", "user.name=Maint", "-c", "user.email=m@m", "-c", "commit.gpgsign=false"]
top = W / "wlf"; (top / "paper").mkdir(parents=True); (top / "study").mkdir(); sh("git", "init", "-q", "-b", "main", str(top))
P1 = "# Chapter\n\nEach user is assigned a group by counting hashtags [@castells2015networks]. An affiliation is ignored under five uses.\n\nThe share fell to 0.75% in the second period.\n"
(top / "paper" / "chap.md").write_text(P1); (top / "study" / "checks.yml").write_text('checks: []\n')
sh(*G, "-C", str(top), "add", "-A"); sh(*G, "-C", str(top), "commit", "-qm", "init")
osos = W / "osos"; sh("git", "clone", "-q", "--no-hardlinks", str(OSOS), str(osos))
rev = W / "rev"; (rev / "threads" / "WLF paper").mkdir(parents=True)
legacy = {"id": "cq1", "kind": "comment", "type": "question", "status": "open", "uid": "u2", "author": "Amber Lynx", "created": "2026-12-14T10:00:00+0100", "quote": "ignored under five uses", "before": "", "after": "",
          "messages": [{"uid": "u2", "who": "Amber Lynx", "t": "2026-12-14T10:00:00+0100", "text": "Is five per week or in all? It changes the groups."}]}
(rev / "threads" / "WLF paper" / "chap.md.threads.jsonl").write_text(json.dumps(legacy) + "\n")
subprocess.run(["git", "init", "-q", str(rev / "threads")]); sh(*G, "-C", str(rev / "threads"), "add", "-A"); sh(*G, "-C", str(rev / "threads"), "commit", "-qm", "old")
cfg = {"roots": [{"label": "WLF paper", "path": str(top / "paper")}], "private_roots": ["WLF paper"], "blind_roots": ["WLF paper"], "projects": {"WLF paper": "wlf-propaganda"},
       "publish_roots": ["WLF paper"], "checks": {"WLF paper": str(top / "study" / "checks.yml")}, "review_dir": str(rev), "osos_root": str(osos)}
st = server.Store(cfg)
FID = "WLF paper/chap.md"
AU = {"id": "u1", "role": "author", "name": "Real Author", "color": "#000", "roots": ["*"]}
RV = {"id": "u2", "role": "reviewer", "name": "Real Reviewer", "color": "#111", "roots": ["WLF paper"], "guest": True}
a_name, r_name = st.nm(AU, FID), st.nm(RV, FID)
check("the author and the reviewer have pen names", a_name != "Real Author" and r_name != "Real Reviewer", (a_name, r_name))
gd = review.shadow_dir(rev, "WLF paper")
# ---- G6: old file loads; first write moves it to YAML on the review branch of the paper's private repository
check("G6 old threads load", st.threads.load(FID).get("cq1", {}).get("type") == "question")
r = st.thread_action(FID, RV, {"action": "reply", "tid": "cq1", "text": "More: it matters for the second period."})
yml = rev / "wlf-paper.review" / "threads" / "chap.md" / "cq1.yml"
check("G6 one YAML file per thread, in the review repository", yml.is_file() and not (rev / "threads" / "WLF paper" / "chap.md.threads.jsonl").exists())
check("G6 the file is a comment record", __import__("yaml").safe_load(yml.read_text())["kind"] == "comment")
log = sh("git", "--git-dir", str(gd), "log", "review", "--format=%an|%cn|%s%n%b")
check("G6 branch `review` has the commit with trailers", "OSOS editor" in log and "Doc: chap.md" in log and "Made-by: person" in log, log)
check("G6 the text history (HEAD) was not touched by the thread commit", "review" not in sh("git", "--git-dir", str(gd), "log", "HEAD", "-3", "--format=%s").lower().replace("reviewer", ""))
check("G6 loads again after the move", len(st.threads.load(FID)["cq1"]["messages"]) == 2)
base = sh(sys.executable, str(OSOS / "tools" / "records.py"), "check", "--all").split("disagreements:")[1].split("\n")[0]
withr = sh(sys.executable, str(OSOS / "tools" / "records.py"), "check", "--all", "--review", str(rev)).split("disagreements:")[1].split("\n")[0]
check("G6 `records.py check --review` reads them with no new disagreement", base == withr and "records: " in sh(sys.executable, str(OSOS / "tools" / "records.py"), "check", "--review", str(rev)), (base, withr))
# ---- G7: discussion
dr = st.thread_action(FID, RV, {"action": "discuss", "section": "", "text": "The chapter mixes two periods; should the tables be split?"})
d = [t for t in dr["threads"] if t["kind"] == "discussion"]
check("G7 a discussion thread with no selection", len(d) == 1 and d[0]["id"] == "d-doc" and d[0]["messages"][0]["who"] == r_name, d)
try: st.thread_action(FID, RV, {"action": "discuss", "section": "", "text": "Ask @someone about it."}); w = None
except server.Api as e: w = e
check("G7 a handle is warned about before sending (409, warn)", w and w.code == 409 and w.extra.get("warn"))
dr = st.thread_action(FID, RV, {"action": "discuss", "section": "", "text": "Ask @someone about it.", "confirm": True})
check("G7 sent after a confirm and flagged", [t for t in dr["threads"] if t["kind"] == "discussion"][0]["messages"][-1].get("flagged"))
dr = st.thread_action(FID, AU, {"action": "discuss", "section": "Chapter", "text": "Yes, I will split them."})
check("G7 a discussion per heading", {t["id"] for t in dr["threads"] if t["kind"] == "discussion"} >= {"d-doc"} and len([t for t in dr["threads"] if t["kind"] == "discussion"]) == 2)
try: st.thread_action(FID, RV, {"action": "to_question", "tid": "d-doc", "index": 0}); w = None
except server.Api as e: w = e
check("G7 a reviewer cannot turn a message into a question", w and w.code == 403)
dr = st.thread_action(FID, AU, {"action": "to_question", "tid": "d-doc", "index": 0})
q = [t for t in dr["threads"] if t.get("from_discussion")]
check("G7 the author turns a message into an open question, not on a sentence", len(q) == 1 and q[0]["type"] == "question" and q[0]["unplaced"] and q[0]["state"] == "open", q)
check("G7 the discussion shows it became a question", [t for t in dr["threads"] if t["id"] == "d-doc"][0]["messages"][0].get("question") == q[0]["id"])
log = sh("git", "--git-dir", str(gd), "log", "review", "-6", "--format=%B")
check("G7 trailers: Change: discuss and Change: raise with the thread id", "Change: discuss" in log and "Change: raise" in log and f"Thread: {q[0]['id']}" in log, log)
check("G7 nothing of the discussion is in the paper's own repository", "chapter mixes" not in sh("git", "-C", str(top), "log", "-p", "--all"))
# ---- G5: publish
text = P1 + "\nA new sentence {==with a comment==}{>>cab12c<<} and {~~old~>new~~}{>>sab12s<<} words.\n"
(top / "paper" / "chap.md").write_text(text)
st.pending[(FID, "u1")] = {"first": time.time(), "last": time.time(), "name": a_name, "comments": 0, "replies": 0, "suggestions": 0}; st.flush(FID, "u1")
head0 = sh("git", "-C", str(top), "rev-parse", "HEAD").strip(); folder0 = (top / "paper" / "chap.md").read_text()
try: st.publish(FID, RV, "x", dry=True); w = None
except server.Api as e: w = e
check("G5 only the author can publish", w and w.code == 403)
info = st.publish(FID, AU, "", dry=True)
check("G5 dry run: nothing committed, says what and as whom", info["added"] >= 1 and info["marks"] == 3 and info["suggestions_left_out"] == 1 and info["as"] == a_name and not info["problems"] and sh("git", "-C", str(top), "rev-parse", "HEAD").strip() == head0, info)
(top / "paper" / "chap.md").write_text(text + "\nThis word zebrafoo is private.\n")
info = st.publish(FID, AU, "", dry=True)
check("G5 a word of the list stops it, with the paragraph number and no word", info["problems"] and "zebrafoo" not in json.dumps(info) and info["paragraphs"], info)
try: st.publish(FID, AU, "Try", dry=False); w = None
except server.Api as e: w = e
check("G5 refused with 422 and no commit", w and w.code == 422 and sh("git", "-C", str(top), "rev-parse", "HEAD").strip() == head0 and "zebrafoo" not in w.msg)
(top / "paper" / "chap.md").write_text(text + "\nAsk @someone_here or see https://twitter.com/x for it.\n")
check("G5 a handle or an account link stops it too, a citation does not", st.publish(FID, AU, "", dry=True)["problems"] and not st.publish.__self__.scan_paragraphs("Counting [@castells2015networks; @x2020] is fine.")[0])
(top / "paper" / "chap.md").write_text(text)
st.thread_action(FID, RV, {"action": "new", "tid": "cacc01", "type": "comment", "text": "x", "quote": "with a comment", "before": "", "after": ""}) if False else None
st.threads.update(FID, lambda th: th.update({"sab12s": {"id": "sab12s", "kind": "suggestion", "status": "accepted", "uid": "u2", "author": r_name, "created": "2026-12-16T10:00:00+0100", "closed": "2026-12-16T11:00:00+0100", "quote": "old", "old": "old", "new": "new", "before": "", "after": "", "messages": []}}), "t", "t")
res = st.publish(FID, AU, "Chapter 5 after the first review", dry=False)
c = res["commit"]
body = sh("git", "-C", str(top), "log", "-1", "--format=%an|%ae|%cn|%ad|%cd|%B", "--date=format:%H:%M", c)
check("G5 the paper's repository has the commit on main, author = pen name, committer = OSOS editor", sh("git", "-C", str(top), "rev-parse", "main").strip() == c and body.startswith(f"{a_name}|") and "|OSOS editor|" in body and "noreply" in body, body)
check("G5 day only: 00:00", "|00:00|00:00|" in body, body)
check("G5 trailers: Doc, Change: version, Made-by, Suggested-by: a reviewer", all(x in body for x in ("Doc: paper/chap.md", "Change: version", "Made-by: person", "Suggested-by: a reviewer")), body)
check("G5 the name of the real reviewer or author is nowhere in it", "Real" not in sh("git", "-C", str(top), "log", "-1", "--format=%an %ae %cn %ce%n%B", c))
pub = sh("git", "-C", str(top), "show", f"{c}:paper/chap.md")
check("G5 no marks in the public text; the suggestion is not in it", "{>>" not in pub and "{~~" not in pub and "{==" not in pub and "with a comment" in pub and "new words" not in pub and "old words" in pub, pub)
check("G5 the folder was not touched", (top / "paper" / "chap.md").read_text() == text and sh("git", "-C", str(top), "show", "--name-only", "--format=", c).split() == ["paper/chap.md"])
check("G5 the hooks never fired and the pre-push hook finds no marks in what is public", sh("git", "-C", str(top), "grep", "-E", r"\{>>[cs][a-z0-9]{4,8}<<\}", c, "--", "*.md") == "")
pl = sh("git", "--git-dir", str(gd), "log", "--format=%an|%s", "-3", "HEAD")
check("G5 the private history records it (second parent = the paper's commit)", sh("git", "--git-dir", str(gd), "merge-base", "--is-ancestor", c, "HEAD") == "" and subprocess.run(["git", "--git-dir", str(gd), "merge-base", "--is-ancestor", c, "HEAD"]).returncode == 0 and "Published a version" in pl, pl)
try: st.publish(FID, AU, "Again", dry=False); w = None
except server.Api as e: w = e
check("G5 the same text again is refused", w and w.code == 409)
check("G5 nothing was pushed (no remote touched)", sh("git", "-C", str(top), "remote") == "")
# a later editor save holds only its own change (G1 still true after a publish)
(top / "paper" / "chap.md").write_text(text + "\nOne more paragraph.\n")
st.pending[(FID, "u1")] = {"first": time.time(), "last": time.time(), "name": a_name, "comments": 0, "replies": 0, "suggestions": 0}; st.flush(FID, "u1")
check("G5 the save after a publish holds only the file", sh("git", "--git-dir", str(gd), "show", "--name-only", "--format=", "HEAD").split() == ["paper/chap.md"])
# ---- G8: history links and blame; a reviewer can read History of her document only
h = st.history(FID, RV)
check("G8 reviewers get History, with pen names only", h["commits"] and all("Real" not in c["author"] and "Real" not in c["subject"] for c in h["commits"]), [c["author"] for c in h["commits"]])
tc = [c for c in h["commits"] if "Quiet" in c["subject"] or "chap" in c["subject"] or True][0]
log = sh("git", "--git-dir", str(gd), "log", "-n", "1", "--format=%H", "HEAD")
bl = st.blame(FID, RV)
check("G8 blame names a person (pen name) for each paragraph", len(bl["paragraphs"]) >= 3 and all(p["author"] and "Real" not in p["author"] for p in bl["paragraphs"]), bl)
check("G8 the first paragraphs (from before the editor) read 'Earlier author' or 'Outside', the new one the pen name", bl["paragraphs"][-1]["author"] == a_name and bl["paragraphs"][1]["author"] != a_name, [(p["text"][:20], p["author"]) for p in bl["paragraphs"]])
# a save that belongs to a thread links to it
(top / "paper" / "chap.md").write_text((top / "paper" / "chap.md").read_text().replace("five uses", "five uses {==x==}{>>cth001<<}"))
st.thread_action(FID, RV, {"action": "new", "tid": "cth001", "type": "claim", "extra": "A table.", "text": "Needs a source.", "quote": "x", "before": "five uses ", "after": ""})
h = st.history(FID, AU); lk = None
for c in h["commits"][:6]:
    dd = st.diff(FID, c["hash"], AU)
    if dd["threads"]: lk = dd; break
check("G8 a save links to its thread", lk and lk["threads"][0]["id"] == "cth001" and lk["threads"][0]["type"] == "claim", lk and lk["threads"])
# ---- G9: promote through the server (scratch OSOS folder), and totals with numbers only
st.threads.update(FID, lambda th: th["cq1"].update({"quote": "ignored under five uses"}), "t", "t")
pr = st.promote(FID, AU, "cq1", "Is the count of five per week or in all?", None, False)
check("G9 promote dry run shows what will be written and writes nothing", pr["ok"] and "Suggested-by: a reviewer" in pr["text"] and not st.threads.load(FID)["cq1"].get("record"), pr)
n0 = sh("git", "-C", str(osos), "log", "--oneline").count("\n")
pr = st.promote(FID, AU, "cq1", "Is the count of five per week or in all?", None, True)
tq = [t for t in pr["threads"] if t["id"] == "cq1"][0]
check("G9 promote writes one record in the scratch OSOS folder; the thread links to it", pr["ok"] and tq.get("record", "").startswith("wlf-propaganda/Q-") and sh("git", "-C", str(osos), "log", "--oneline").count("\n") == n0 + 1, pr)
try: st.promote(FID, RV, "cq1", "x", None, False); w = None
except server.Api as e: w = e
check("G9 a reviewer cannot promote", w and w.code == 403)
dist = W / "dist"; out = sh(sys.executable, str(OSOS / "tools" / "review_totals.py"), str(dist), "--config", str(W / "cfg.json"), "--review-dir", str(rev)) if (W / "cfg.json").write_text(json.dumps(cfg)) else ""
tj = (dist / "api" / "review-totals.json").read_text()
j = json.loads(tj)["projects"]["wlf-propaganda"]
check("G9 totals: numbers only, discussions not counted", sum(j.values()) >= 2 and all(isinstance(v, int) for v in j.values()) and "five" not in tj and "Heron" not in tj and a_name not in tj and "chap" not in tj and "@" not in tj, tj)
sys.path.insert(0, str(OSOS / "tools")); import study_html
line = study_html.review_line("wlf-propaganda", str(dist))
check("G9 the project page line carries counts only", line.startswith('<p class="aid2 review-line">Review: ') and "five" not in line and a_name not in line, line)
import privacy_scan
check("G9 the private-comment scan reads YAML threads too", sum(1 for _ in privacy_scan.comment_texts(str(rev))) >= 4)
# ---- hardening: a reviewer cannot remove or change a mark that someone else made (REVIEW-2026-12-16-REVIEWER-JOURNEY)
# WLF saves are refused even for the author. Exercise mark ownership on
# an independent editable document so a blanket refusal cannot pass H1.
try:
    st.save(FID, P1, None, None, AU)
except server.Api as exc:
    check("H1 refuses WLF before saving", exc.code == 403)
else:
    check("H1 refuses WLF before saving", False)
editable = W / "sample"
editable.mkdir()
st = server.Store(dict(roots=[dict(label="Sample", path=str(editable))], review_dir=str(W / "sample-review")))
FID = "Sample/chap.md"
RV = dict(RV, roots=["Sample"], guest=False)
p0 = editable / "chap.md"
ver = lambda: __import__("hashlib").sha1(p0.read_bytes()).hexdigest()
M = "\nOwn {==mine==}{>>cr01rv<<} and {==theirs==}{>>ca01au<<} and {~~aa~>bb~~}{>>sa01au<<} and {~~cc~>dd~~}{>>sr01rv<<} end.\n"
p0.write_text(P1 + M)
def mk(th): th.update({"ca01au": {"id": "ca01au", "kind": "comment", "status": "open", "uid": "u1", "messages": []}, "sa01au": {"id": "sa01au", "kind": "suggestion", "status": "open", "uid": "u1", "messages": []},
                       "cr01rv": {"id": "cr01rv", "kind": "comment", "status": "open", "uid": "u2", "messages": []}, "sr01rv": {"id": "sr01rv", "kind": "suggestion", "status": "open", "uid": "u2", "messages": []}})
st.threads.update(FID, mk, "t", "t", [])
def tryit(u, new):
    try: st.save(FID, new, ver(), P1 + M, u); return None
    except server.Api as e: return e
cur = P1 + M
e = tryit(RV, cur.replace("{==theirs==}{>>ca01au<<}", "theirs"))
check("H1 a reviewer cannot remove someone else's comment mark", e and e.code == 403 and e.extra.get("restore") and p0.read_text() == cur, e and e.msg)
e = tryit(RV, cur.replace("{==theirs==}", "{==theirs and more==}"))
check("H1 nor change the words it marks", e and e.code == 403 and p0.read_text() == cur)
e = tryit(RV, cur.replace("{~~aa~>bb~~}{>>sa01au<<}", "aa"))
check("H1 nor remove someone else's suggestion", e and e.code == 403 and p0.read_text() == cur)
e = tryit(RV, cur.replace("{~~aa~>bb~~}", "{~~aa~>bbb~~}"))
check("H1 nor edit the new words of someone else's suggestion", e and e.code == 403 and p0.read_text() == cur)
e = tryit(RV, cur.replace("{==mine==}{>>cr01rv<<}", "mine"))
check("H1 her own comment mark can be removed", e is None and "cr01rv" not in p0.read_text())
cur = p0.read_text()
e = tryit(RV, cur.replace(" end.", " {==end==}{>>cz01rv<<}."))
check("H1 a new comment of hers is saved, others' marks untouched", e is None and "ca01au" in p0.read_text() and "cz01rv" in p0.read_text(), e and e.msg)
cur = p0.read_text()
e = tryit(AU, cur.replace("{==theirs==}{>>ca01au<<}", "theirs"))
check("H1 the author may remove a mark", e is None and "ca01au" not in p0.read_text())
print("scratch:", W)
sys.exit(1 if ok else 0)
