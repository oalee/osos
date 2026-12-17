#!/usr/bin/env python3
"""W1 to W4 (docs/DESIGN-2026-12-17-PAPER-WORKSPACE.md, slice 1) on a SCRATCH practice room only.   python3 editor/test/proposals_test.py
Plus the three additions of the review: practice room only, a pinned head, claims tied to paragraphs.
Never touches the real review folder, the real users file or the real sandbox."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
OSOS = Path(__file__).resolve().parents[2]
W = Path(tempfile.mkdtemp(prefix="osos-w1-")); import atexit; atexit.register(lambda: os.environ.get("OSOS_KEEP_SCRATCH") or shutil.rmtree(W, ignore_errors=True))
os.environ["OSOS_EDITOR_USERS"] = str(W / "users.json")
words = W / "words.txt"; words.write_text("zebrafoo\n"); os.environ["OSOS_PRIVACY_LISTS"] = str(words)
os.environ.update(GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="t@t")
sys.path.insert(0, str(OSOS / "editor")); sys.path.insert(0, str(OSOS / "tools"))
import server, review, sandbox, proposals
bad = 0
def check(n, c, x=""):
    global bad
    print(("PASS " if c else "FAIL ") + n + (("  " + str(x)[:500]) if x and not c else "")); bad += (not c)
def sh(*a): return subprocess.run(a, capture_output=True, text=True).stdout
def raises(fn, code=None):
    try: fn(); return None
    except server.Api as e: return e if code is None or e.code == code else None

SAMPLE = "# Practice\n\nAlpha paragraph: the lamps are bright.\n\nBeta paragraph: the birds sing early.\n\nGamma paragraph: nothing changes here.\n\nDelta paragraph: the lamps are old.\n"
room = W / "room"; room.mkdir(); (room / sandbox.START).write_text(SAMPLE)
sh("git", "init", "-q", "-b", "main", str(room)); G = ["git", "-c", "user.name=M", "-c", "user.email=m@m", "-c", "commit.gpgsign=false"]
sh(*G, "-C", str(room), "add", "-A"); sh(*G, "-C", str(room), "commit", "-qm", "Sample document")
# an old comment mark by somebody: the copy must start without it
cfg = {"roots": [{"label": "Sandbox", "path": str(room)}, {"label": "Site", "path": str(W / "site")}], "review_dir": str(W / "rev"), "sandbox": {"root": "Sandbox"}, "proposals": {"dir": str(W / "copies")}}
(W / "site").mkdir(); (W / "site" / "a.md").write_text("# A\n\ntext\n"); sh("git", "init", "-q", str(W / "site"))
st = server.Store(cfg)
DOC = "Sandbox/" + sandbox.START
def guest(uid):
    return {"id": uid, "role": "author", "name": "Guest " + __import__("pseudonym").get("Sandbox", uid), "color": "#000", "roots": ["Sandbox"], "sandbox": True, "guest": True}
A, B = guest("ua"), guest("ub")
FORM = lambda **k: {"copy": None, "summary": "Brighter lamps, earlier birds", "claims": [
    {"statement": "Bright lamps start the song earlier.", "evidence": "source", "source": "Smith 2020", "source_url": "https://example.org/s", "paragraphs": [1]},
    {"statement": "The effect is the same in spring.", "evidence": "needs", "settle": "a second season of recordings", "paragraphs": [2]}], "affects": ["main result"], "ai": False, **k}

# ---- scope: the sample only
check("scope: proposals need the practice room; none without it", server.Store({"roots": cfg["roots"], "review_dir": str(W / "rev2"), "proposals": True}).proposals is None)
check("scope: the switch can only name the practice room", st.proposals["root"] == "Sandbox")
check("scope: a signed-in person who is not a practice guest cannot propose", raises(lambda: st.copy_start({"id": "x", "role": "author", "name": "Real", "roots": ["*"], "color": "#0"}), 404))

# ---- W1
r = st.copy_start(A); la = r["copy"]
check("W1 a copy for A: its own folder and branch", r["created"] and (W / "copies").is_dir() and sh("git", "-C", str(room), "branch", "--list", "copy/*").count("copy/") == 1, r)
check("W1 one open copy per person", st.copy_start(A)["copy"] == la and not st.copy_start(A)["created"])
rb = st.copy_start(B); lb = rb["copy"]
check("W1 two people, two copies", lb != la and sh("git", "-C", str(room), "branch", "--list", "copy/*").count("copy/") == 2)
check("W1 A opens hers, not B's", st.can_open(A, la) and not st.can_open(A, lb) and la in [l for l in st.roots if st.can_open(A, l)] and raises(lambda: st.read(f"{lb}/{sandbox.START}", user=A), 403))
check("W1 files of A list only her copy and the practice room", {f["root"] for f in st.list(A)} == {"Sandbox", la})
fa, fb = f"{la}/{sandbox.START}", f"{lb}/{sandbox.START}"
t = (W / "copies").glob("*");
def edit(label, fid, old, new, who):
    p = st.roots[label] / sandbox.START; txt = p.read_text(); assert old in txt
    st.save(fid, txt.replace(old, new), st.read(fid)["version"], None, who, None); st.flush(fid)
main_before = (room / sandbox.START).read_text()
edit(la, fa, "lamps are bright", "lamps are very bright", A)
edit(la, fa, "birds sing early", "birds sing earlier", A)
check("W1 a save in a copy changes neither the main text nor the other copy", (room / sandbox.START).read_text() == main_before and "very" not in (st.roots[lb] / sandbox.START).read_text())
h = st.history(fa, A)["commits"]
check("W1 History of a copy shows only her saves", len(h) >= 1 and all("Sample document" not in c["subject"] and "Your copy starts here" not in c["subject"] for c in h), [c["subject"] for c in h])
check("W1 the copy's own branch has her commits, main has none", sh("git", "-C", str(room), "log", "main", "--format=%s").count("\n") == 1)
check("W1 a new copy status lists two changed paragraphs in paper words", [c["n"] for c in st.copy_status(A, la)["changes"]] == [1, 2] and "very bright" in st.copy_status(A, la)["changes"][0]["after"])

# ---- W2
e = raises(lambda: st.send_change(A, {**FORM(), "copy": la, "summary": ""}), 400)
check("W2 refused: no one-line summary", e and "one line" in e.msg, e and e.msg)
e = raises(lambda: st.send_change(A, {**FORM(), "copy": la, "claims": [{"statement": "X is so.", "evidence": "source", "source": ""}]}), 400)
check("W2 refused: a claim with no evidence unless marked 'needs evidence'", e and "source" in e.msg, e and e.msg)
e = raises(lambda: st.send_change(A, {**FORM(), "copy": la, "claims": [{"statement": "", "evidence": "needs"}]}), 400)
check("W2 refused: a claim with no sentence", e is not None)
e = raises(lambda: st.send_change(A, {**FORM(), "copy": la, "claims": []}), 400)
check("W2 refused: no claim and not 'only wording'", e is not None)
e = raises(lambda: st.send_change(A, {**FORM(), "copy": la, "summary": "See @someone about it"}), 422)
check("W2 the privacy check runs on the form (a handle)", e is not None)
e = raises(lambda: st.send_change(A, {**FORM(), "copy": la, "claims": [{"statement": "A zebrafoo claim.", "evidence": "needs"}]}), 422)
check("W2 the privacy check runs on every claim (word list)", e is not None)
check("W2 nothing was written by the refusals", not any(t.get("kind") == "change" for t in st.threads.load(DOC).values()) and (room / sandbox.START).read_text() == main_before)
r = st.send_change(A, {**FORM(), "copy": la})
th = st.threads.load(DOC); ch = th[r["id"]]
check("W2 one thread of type change", ch["kind"] == "change" and ch["type"] == "change" and ch["status"] == "open" and r["paragraphs"] == 2, ch)
for k in ("branch", "base", "head", "summary", "claims", "affects", "made_by"):
    check("W2 the file has " + k, k in ch)
f = next((W / "rev" / "threads" / "Sandbox" / sandbox.START).glob(r["id"] + ".yml"))
y = __import__("yaml").safe_load(f.read_text())
check("W2 stored as a record with the thread whole in it", y["extra"]["thread"]["id"] == r["id"] and y["title"].startswith("Brighter"))
c1, c2 = ch["claims"]
check("W2 claim shape: statement, source, source_url as a claim record", c1["statement"] and c1["source"] == "Smith 2020" and c1["source_url"].startswith("https://") and c1["evidence"] == "source")
check("W2 claim shape: needs evidence has `settle` as a proof-needed check", c2["evidence"] == "needs" and c2["settle"] and not c2["source"])
check("W2 the commit on the copy: Change: request and Change-request", "Change: request" in sh("git", "-C", str(W / "copies" / st.copies[la]["id"]), "log", "-1", "--format=%B") and ("Change-request: " + r["id"]) in sh("git", "-C", str(room), "log", st.copies[la]["branch"], "-1", "--format=%B"))
tl = [t for t in st.thread_list(DOC) if t["id"] == r["id"]][0]
check("W2 the browser sees no branch, base or head, and only an opaque handle", not any(k in tl for k in ("branch", "base", "head", "copy")) and tl["uid"] != "ua" and '"ua"' not in json.dumps(tl))

# ---- pinned head (addition 2)
pin = ch["head"]
check("pin: base and head are both commits, and they differ", len(pin) == 40 and len(ch["base"]) == 40 and pin != ch["base"] and sh("git", "-C", str(room), "rev-parse", st.copies[la]["branch"]).strip() == pin)
edit(la, fa, "birds sing earlier", "birds sing at dawn", A)   # later work in the copy, not sent
sg = [t for t in st.thread_list(DOC) if t.get("change") == r["id"]]
check("pin: later edits in the copy do not change what the author is shown", {t["new_plain"] for t in sg} == {"Alpha paragraph: the lamps are very bright.", "Beta paragraph: the birds sing earlier."}, [t["new_plain"] for t in sg])
check("pin: the marks in the practice text are from the head", "sing at dawn" not in (room / sandbox.START).read_text() and "sing earlier" in (room / sandbox.START).read_text())
check("pin: a stored head the working folder has left behind", sh("git", "-C", str(room), "rev-parse", st.copies[la]["branch"]).strip() != pin)

# ---- W3: both sides changed the Beta paragraph in the main text meanwhile
e1 = [t for t in sg if t["para"] == 1][0]; e2 = [t for t in sg if t["para"] == 2][0]
check("W3 each paragraph is a suggestion under the change's id", all(t["kind"] == "suggestion" and t["change"] == r["id"] and t["author"] == A["name"] for t in sg))
check("W3 plain paragraph, no conflict on the first", not e1["conflict"] and e1["old_plain"].endswith("bright.") and e1["new_plain"].endswith("very bright."))
# reset the story for a three-way case: B proposes after the main text of Beta changed
mt = (room / sandbox.START).read_text()
edit_main = mt.replace("the birds sing early.\n", "the birds sing early, and late.\n"); edit_main = review.strip(edit_main) if False else edit_main
# the author wrote in the Delta paragraph of the main text meanwhile; B's copy was made before
rbm = (room / sandbox.START); rbm.write_text(rbm.read_text().replace("Delta paragraph: the lamps are old.", "Delta paragraph: the lamps are old and yellow."))
edit(lb, fb, "lamps are old.", "lamps are new.", B)
edit(lb, fb, "birds sing early", "birds sing at first light", B)
edit(lb, fb, "Gamma paragraph: nothing changes here.", "Gamma paragraph: nothing changes here, at all.", B)
rb2 = st.send_change(B, {**FORM(), "copy": lb, "claims": [], "wording_only": True, "summary": "Wording only"})
thb = st.thread_list(DOC); sb = [t for t in thb if t.get("change") == rb2["id"]]
beta = [t for t in sb if "lamps are new" in t["new_plain"]][0]
first = [t for t in sb if "first light" in t["new_plain"]][0]
check("W3 a paragraph that holds A's open suggestion is offered beside it, flagged", first["conflict"] and first["kind"] == "suggestion" and "(room / sandbox.START)" and (room / sandbox.START).read_text().count("{++Beta paragraph: the birds sing at first light") == 1)
check("W3 a paragraph both sides changed shows both wordings", beta["conflict"] and "old and yellow" in beta["theirs"] and "lamps are new" in beta["mine"], beta)
check("W3 the unchanged-on-main paragraph is not a conflict", not [t for t in sb if "at all" in t["new_plain"]][0]["conflict"])
check("W3 both texts sit in the practice text as marks", (room / sandbox.START).read_text().count("{>>s") >= 4)
root_author = A   # the sample is played by a guest: author on both sides
# accept the first paragraph of A, decline the second with a reason; Beta of B stays open
txt = (room / sandbox.START).read_text()
def apply(txt, ids_status):
    out, pos = [], 0
    for m in review.RE.finditer(txt):
        if m.group(5) is not None or m.group(7) is not None: continue
        nx = review.ID_MARK.match(txt, m.end())
        if not nx or nx.group(1) not in ids_status: continue
        out.append(txt[pos:m.start()]); acc = ids_status[nx.group(1)]
        new = m.group(1) if m.group(1) is not None else (m.group(4) or ""); old = m.group(2) if m.group(2) is not None else (m.group(3) or "")
        out.append(new if acc else old); pos = nx.end()
    out.append(txt[pos:]); return "".join(out)
st.decide_many(DOC, B, [(e1["id"], "accepted", None)])   # a guest of the practice room plays the author too
newt = apply(txt, {e1["id"]: True})
st.save(DOC, newt, st.read(DOC)["version"], None, B, None); cm = st.flush(DOC)
st.decide_many(DOC, B, [(e2["id"], "rejected", "Not enough evidence for the spring claim yet.")])
newt = apply((room / sandbox.START).read_text(), {e2["id"]: False})
st.save(DOC, newt, st.read(DOC)["version"], None, B, None); st.flush(DOC)
now = (room / sandbox.START).read_text()
check("W3 the main text ends as expected: A's first paragraph in, second out, B's beta still open", "very bright" in now and "sing earlier" not in now and "first light" in now and "sing early" in now and "old and yellow" in now, now)
th = st.threads.load(DOC)
check("W3 decline kept its reason", th[e2["id"]]["reason"].startswith("Not enough") and th[e2["id"]]["status"] == "rejected" and th[e1["id"]]["status"] == "accepted")

# ---- claims tied to paragraphs (addition 3)
chs = th[r["id"]]
cl = {c["statement"][:10]: c for c in chs["claims"]}
check("claims: each claim lists the suggestions it supports", cl["Bright lam"]["supports"] == [e1["id"]] and cl["The effect"]["supports"] == [e2["id"]], chs["claims"])
check("claims: a claim of an accepted paragraph is accepted", cl["Bright lam"]["state"] == "accepted")
check("claims: a claim of a declined paragraph is not accepted", cl["The effect"]["state"] == "not accepted")
rec = proposals.records(chs)
check("claims: only the accepted claim can become a record", len(rec) == 1 and rec[0]["claim"]["statement"].startswith("Bright lamps") and not any("check" in x for x in rec), rec)
check("claims: the request is decided only when every paragraph is", chs["status"] == "decided")
check("claims: a claim with no paragraph is never accepted", proposals.claim_state({"supports": []}, {}) == "open")
st.thread_action(DOC, B, {"action": "undo_decide", "tids": [e2["id"]]})
check("claims: undoing a decision puts the claim back to open", st.threads.load(DOC)[r["id"]]["claims"][1]["state"] == "open")
st.decide_many(DOC, B, [(e2["id"], "rejected", "Not enough evidence for the spring claim yet.")])

# ---- W4
log = sh("git", "-C", str(room), "log", "-6", "--format=%H%x1f%B%x1e")
accept = [c for c in log.split("\x1e") if "Change: accept" in c]
check("W4 the accept commit has Suggested-by and Change-request", accept and f"Suggested-by: {A['name']}" in accept[0] and f"Change-request: {r['id']}" in accept[0], accept)
check("W4 the commit that declined carries no credit", not [c for c in log.split("\x1e") if "Change: decline" in c and "Suggested-by" in c])
rev_log = sh("git", "-C", str(W / "rev" / "threads"), "log", "-8", "--format=%B")
check("W4 the thread commit of the accept has them too", f"Suggested-by: {A['name']}" in rev_log and f"Change-request: {r['id']}" in rev_log)
bl = {p["plain"]: p for p in st.blame(DOC, B)["paragraphs"]}
acc = [p for p in bl.values() if "very bright" in p["plain"]][0]
check("W4 'Who wrote this' names the proposer for the accepted paragraph", acc["author"] == A["name"] and acc["proposed"], acc)
dec = [p for p in bl.values() if "birds sing early" in p["plain"]][0]
check("W4 the declined paragraph does not name her", dec["author"] != A["name"] and not dec["proposed"], dec)
check("W4 the unrelated paragraph is not hers", [p for p in bl.values() if "Gamma" in p["plain"]][0]["author"] != A["name"])
st.mark_seen(A, fa);
import time as _t
seen = st.seen_load(); seen[A["id"]][fa] = "2000-01-01T00:00:00+0000"; st.seen_file.write_text(json.dumps(seen))
sn = st.since(A, fa)
check("W4 'since your last visit' tells her: 1 accepted, 1 declined, with the reason", sn and sn["mine"]["accepted"] == 1 and sn["mine"]["declined"] == 1 and sn["reasons"] and "evidence" in sn["reasons"][0], sn)
cs = st.copy_status(A, la)
check("W4 her copy shows what became of each paragraph and claim", {p["state"] for p in cs["request"]["paragraphs"]} == {"accepted", "declined"} and {c["state"] for c in cs["request"]["claims"]} == {"accepted", "not accepted"}, cs.get("request"))
check("rules: the browser never gets the internal id of a proposer", '"ua"' not in json.dumps(st.thread_list(DOC)) and '"ub"' not in json.dumps(st.thread_list(DOC)))
# the author's rule: a reviewer-role person cannot accept
RV = {**B, "id": "ur", "role": "reviewer"}
check("rules: only the author role can accept", raises(lambda: st.decide_many(DOC, RV, [(beta["id"], "accepted", None)]), 403))

# ---- send again: earlier open paragraphs are taken back and replaced; the pinned head moves
edit(lb, fb, "lamps are new", "lamps are new today", B)
r3 = st.send_change(B, {**FORM(), "copy": lb, "claims": [], "wording_only": True, "summary": "Wording only, again"})
th = st.threads.load(DOC)
check("resend: same request id, sent twice, new head", r3["id"] == rb2["id"] and r3["sent"] == 2 and th[r3["id"]]["head"] != "")
check("resend: the earlier open paragraph is withdrawn, not left in the text", th[beta["id"]]["status"] == "withdrawn" and beta["id"] not in (room / sandbox.START).read_text())

# ---- throw my copy away
check("W1 'throw my copy away' removes folder, branch and copy; others stay", st.copy_discard(B, lb)["ok"] and not (W / "copies" / st.copies.get(lb, {"id": "none"})["id"]).exists() and lb not in st.roots and la in st.roots and "copy/" in sh("git", "-C", str(room), "branch", "--list", "copy/*"))
check("W1 B can start a new copy afterwards", st.copy_start(B)["created"])

# ---- isolation of copies: nobody else can reach them; a copy never targets a real root
rA = st.copy_start(A); rB = st.copy_start(B); la, lb = rA["copy"], rB["copy"]; fa, fb = f"{la}/{sandbox.START}", f"{lb}/{sandbox.START}"
edit(la, fa, "very bright", "quite bright", A)
before = (st.roots[la] / sandbox.START).read_text()
check("isolation: B cannot read A's copy", raises(lambda: st.read(fa, user=B), 403))
check("isolation: B cannot list, poll or see its history", fa not in [f["id"] for f in st.list(B)] and raises(lambda: st.history(fa, B), 403) and raises(lambda: st.poll(B, fa), 403) and raises(lambda: st.blame(fa, B), 403))
check("isolation: B cannot write A's copy", raises(lambda: st.save(fa, before + "\nvandal\n", st.read(fa)["version"], None, B), 403) and (st.roots[la] / sandbox.START).read_text() == before)
check("isolation: B cannot comment in or decide in A's copy", raises(lambda: st.thread_action(fa, B, {"action": "new", "tid": "c12345", "text": "hi"}), 403))
check("isolation: B cannot submit A's copy (B's own is the only one B can send)", raises(lambda: st.send_change(B, {**FORM(), "copy": la}), 404))
check("isolation: B cannot discard A's copy", raises(lambda: st.copy_discard(B, la), 404) and la in st.roots and (st.roots[la] / sandbox.START).is_file())
check("isolation: B cannot read A's copy status", raises(lambda: st.copy_status(B, la), 404))
C0 = guest("uc")
check("isolation: a person with no copy cannot send or discard", raises(lambda: st.send_change(C0, {**FORM(), "copy": la}), 404) and raises(lambda: st.copy_discard(C0, la), 404))
chA = st.send_change(A, {**FORM(), "copy": la, "claims": [], "wording_only": True, "summary": "Wording"})
check("isolation: a revision of A's copy cannot be read through B's copy", raises(lambda: st.read(fb, rev=st.copies[la]["head"], user=B), 404) and raises(lambda: st.diff(fb, st.copies[la]["head"], B), 404))
check("isolation: A can read her own old revision", st.read(fa, rev=st.copies[la]["head"], user=A)["text"])
check("scope: a practice guest cannot open the real root, so no copy can start from it", raises(lambda: st.read("Site/a.md", user=A), 403) and not st.can_open(A, "Site"))
check("scope: the config cannot name another root", server.Store({**cfg, "review_dir": str(W / "rev3"), "proposals": {"root": "Site", "dir": str(W / "c3")}}).proposals["root"] == "Sandbox")
check("scope: a path in 'doc' cannot leave the room", st.copy_start(A, "../site/a.md")["start"].endswith("/" + sandbox.START))
check("scope: a copy's folder is a worktree of the practice room only", all(Path(c["root_path"]).resolve() == room.resolve() for c in proposals.load(W / "rev").values()))

# ---- errors: a constant message, the details only in the log
import threading, urllib.request, urllib.error, io, contextlib
from http.server import ThreadingHTTPServer
srv = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(st, 0, "x.example")); port = srv.server_address[1]
H = server.make_handler(st, port, "x.example")
srv.RequestHandlerClass = H
threading.Thread(target=srv.serve_forever, daemon=True).start()
MARK = "/home/secret-marker-xyzzy/private"
def boom(*a, **k): raise RuntimeError("storage failed at " + MARK)
st.list = boom; st.save = boom
log = io.StringIO()
def call(method, path, body=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode() if body is not None else None, method=method, headers={"X-OSOS-Editor": "1", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r: return r.status, r.read().decode()
    except urllib.error.HTTPError as e: return e.code, e.read().decode()
with contextlib.redirect_stderr(log):
    g = call("GET", "/api/files"); p = call("POST", "/api/save", {"id": DOC, "text": "x", "base_version": "v"})
check("errors: GET returns 500 with a constant message and no marker or type", g[0] == 500 and "xyzzy" not in g[1] and "RuntimeError" not in g[1] and json.loads(g[1])["error"] == server.PUBLIC_500, g)
check("errors: POST returns 500 with a constant message and no marker or type", p[0] == 500 and "xyzzy" not in p[1] and "RuntimeError" not in p[1] and json.loads(p[1])["error"] == server.PUBLIC_500, p)
check("errors: the details went to the private log", log.getvalue().count("xyzzy") >= 2)
srv.shutdown()

# ---- the daily reset wipes copies
n = sandbox.reset(str(room), str(W / "rev"), "Sandbox")
check("reset: every copy is gone with the room", not list((W / "copies").glob("*")) and proposals.load(W / "rev") == {})
print("\nFAILED: %d" % bad if bad else "\nall passed")
sys.exit(1 if bad else 0)
