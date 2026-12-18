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
def FORM(u=None, **k):
    """the form as the screen sends it: claims name paragraphs by their stable key, and the form carries the fingerprint of the copy it was made from"""
    u = u or A; cs = st.copy_status(u, None); ks = cs["outstanding"] or [c["key"] for c in cs["changes"]]
    return {"copy": None, "fingerprint": cs["fingerprint"], "summary": "Brighter lamps, earlier birds", "claims": [
        {"statement": "Bright lamps start the song earlier.", "evidence": "source", "source": "Smith 2020", "source_url": "https://example.org/s", "paragraphs": [ks[0]]},
        {"statement": "The effect is the same in spring.", "evidence": "needs", "settle": "a second season of recordings", "paragraphs": [ks[-1]]}], "affects": ["main result"], "ai": False, **k}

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
e = raises(lambda: st.send_change(A, {**FORM(), "copy": la, "claims": [{"statement": "X is so.", "evidence": "source", "source": "", "paragraphs": FORM()["claims"][0]["paragraphs"]}]}), 400)
check("W2 refused: a claim with no evidence unless marked 'needs evidence'", e and "source" in e.msg, e and e.msg)
e = raises(lambda: st.send_change(A, {**FORM(), "copy": la, "claims": [{"statement": "", "evidence": "needs", "paragraphs": FORM()["claims"][0]["paragraphs"]}]}), 400)
check("W2 refused: a claim with no sentence", e is not None)
e = raises(lambda: st.send_change(A, {**FORM(), "copy": la, "claims": []}), 400)
check("W2 refused: no claim and not 'only wording'", e is not None)
e = raises(lambda: st.send_change(A, {**FORM(), "copy": la, "summary": "See @someone about it"}), 422)
check("W2 the privacy check runs on the form (a handle)", e is not None)
e = raises(lambda: st.send_change(A, {**FORM(), "copy": la, "claims": [{"statement": "A zebrafoo claim.", "evidence": "needs", "paragraphs": FORM()["claims"][0]["paragraphs"]}]}), 422)
check("W2 the privacy check runs on every claim (word list)", e is not None)
check("W2 nothing was written by the refusals", not any(t.get("kind") == "change" for t in st.threads.load(DOC).values()) and (room / sandbox.START).read_text() == main_before)
r = st.send_change(A, {**FORM(), "copy": la})
th = st.threads.load(DOC); ch = th[r["id"]]
check("W2 one thread of type change", ch["kind"] == "change" and ch["type"] == "change" and ch["status"] == "open" and r["paragraphs"] == 2, ch)
for k in ("branch", "base", "head", "summary", "claims", "affects", "made_by"):
    check("W2 the file has " + k, k in ch)
f = next((W / "rev" / "practice-threads" / "Sandbox" / sandbox.START).glob(r["id"] + ".yml"))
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
rb2 = st.send_change(B, {**FORM(B), "copy": lb, "claims": [], "wording_only": True, "summary": "Wording only"})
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
r1 = st.change_decide(DOC, B, {"status": "accepted", "tids": [e1["id"]]})   # one operation: the text, the decision and the credit together
r2 = st.change_decide(DOC, B, {"status": "rejected", "tids": [e2["id"]], "reason": "Not enough evidence for the spring claim yet."})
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
st.change_undo(DOC, B, r2["undo"])
check("claims: undoing a decision puts the claim back to open", st.threads.load(DOC)[r["id"]]["claims"][1]["state"] == "open")
st.change_decide(DOC, B, {"status": "rejected", "tids": [e2["id"]], "reason": "Not enough evidence for the spring claim yet."})

# ---- W4
log = sh("git", "-C", str(room), "log", "-6", "--format=%H%x1f%B%x1e")
accept = [c for c in log.split("\x1e") if "Change: accept" in c]
check("W4 the accept commit has Suggested-by and Change-request", accept and f"Suggested-by: {A['name']}" in accept[0] and f"Change-request: {r['id']}" in accept[0], accept)
check("W4 the commit that declined carries no credit", not [c for c in log.split("\x1e") if "Change: decline" in c and "Suggested-by" in c])
check("W1 the practice threads are in a disposable store with no Git history of its own", (W / "rev" / "practice-threads").is_dir() and not (W / "rev" / "practice-threads" / ".git").exists())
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
r3 = st.send_change(B, {**FORM(B), "copy": lb, "claims": [], "wording_only": True, "summary": "Wording only, again"})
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
try:
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(st, 0, "x.example"))
except PermissionError:  # Offline sandbox without loopback sockets. Exercise the same HTTP handler in memory.
    srv = None
port = srv.server_address[1] if srv else 8230
H = server.make_handler(st, port, "x.example")
if srv:
    srv.RequestHandlerClass = H
    threading.Thread(target=srv.serve_forever, daemon=True).start()
MARK = "/home/secret-marker-xyzzy/private"
def boom(*a, **k): raise RuntimeError("storage failed at " + MARK)
_save0, _list0 = st.save, st.list
st.list = boom; st.save = boom
log = io.StringIO()
def call(method, path, body=None):
    if not srv:
        payload = json.dumps(body).encode() if body else b""
        raw = (f"{method} {path} HTTP/1.0\r\nHost: 127.0.0.1:{port}\r\nX-OSOS-Editor: 1\r\n"
               f"Content-Type: application/json\r\nContent-Length: {len(payload)}\r\n\r\n").encode() + payload
        response = io.BytesIO()
        class Request:
            def makefile(self, *args): return io.BytesIO(raw)
            def sendall(self, data): response.write(data)
        H(Request(), ("127.0.0.1", 1), None)
        head, data = response.getvalue().split(b"\r\n\r\n", 1)
        return int(head.split()[1]), data.decode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode() if body is not None else None, method=method, headers={"X-OSOS-Editor": "1", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r: return r.status, r.read().decode()
    except urllib.error.HTTPError as e: return e.code, e.read().decode()
with contextlib.redirect_stderr(log):
    g = call("GET", "/api/files"); p = call("POST", "/api/save", {"id": DOC, "text": "x", "base_version": "v"})
check("errors: GET returns 500 with a constant message and no marker or type", g[0] == 500 and "xyzzy" not in g[1] and "RuntimeError" not in g[1] and json.loads(g[1])["error"] == server.PUBLIC_500, g)
check("errors: POST returns 500 with a constant message and no marker or type", p[0] == 500 and "xyzzy" not in p[1] and "RuntimeError" not in p[1] and json.loads(p[1])["error"] == server.PUBLIC_500, p)
check("errors: the details went to the private log", log.getvalue().count("xyzzy") >= 2)
if srv: srv.shutdown()


# =====================================================================================================================================
# REVIEW-W1 (Codex): regressions for each finding. A fresh text per scenario.
# =====================================================================================================================================
st.save, st.list = _save0, _list0
import auth, privacy_scan
AU = guest("author1")
def newroom(text):
    (room / sandbox.START).write_text(text); sh(*G, "-C", str(room), "add", "-A"); sh(*G, "-C", str(room), "commit", "-qm", "scenario text"); st.reconcile()
def mk(u): return st.copy_start(u)["copy"]
def ed(u, lab, old, new): edit(lab, f"{lab}/{sandbox.START}", old, new, u)
def snd(u, **k): return st.send_change(u, {**FORM(u), "copy": None, **k})
def thr(): return st.threads.load(DOC)
def sug_of(rid): return [t for t in thr().values() if t.get("change") == rid and t["kind"] == "suggestion" and t["status"] != "withdrawn"]
def txt(): return (room / sandbox.START).read_text()
def rlog(): return [c for c in sh("git", "-C", str(room), "log", "main", "--format=%B%x1e").split("\x1e") if c.strip()]
def put(text): st.save(DOC, text, st.read(DOC)["version"], None, AU, None); st.flush(DOC)
def nm(u): return u["name"]

# ---- 2, 11: Accept applies exactly the submitted words, once, and says so when it cannot
N2 = len(rlog())
newroom("# Paper\n\nOne: the lamps are bright.\n\nTwo: the birds sing early.\n\nThree: the nights are long.\n")
p1, p2 = guest("p1"), guest("p2")
l1 = mk(p1); ed(p1, l1, "lamps are bright", "lamps are very bright")
r = snd(p1, claims=[], wording_only=True); s1 = sug_of(r["id"])[0]["id"]
put(txt().replace("~>One: the lamps are very bright.~~", "~>One: the lamps are extremely bright.~~"))
e = raises(lambda: st.change_decide(DOC, AU, {"status": "accepted", "tids": [s1]}), 409)
check("2 an edited mark is refused: 'This paragraph changed. Review the latest wording before deciding.'", e and e.msg == "This paragraph changed. Review the latest wording before deciding.", e and e.msg)
check("2 refused means nothing happened: open, not applied, no credit", thr()[s1]["status"] == "open" and "extremely" in txt() and not any("Suggested-by" in c for c in rlog()[:len(rlog()) - N2 - 1]))
put(txt().replace("extremely bright", "very bright"))
e = raises(lambda: st.change_decide(DOC, AU, {"status": "accepted", "tids": [s1], "shown": {s1: "something else"}}), 409)
check("2 the wording on the screen must be the one that is pinned", e and "changed" in e.msg, e and e.msg)
ok = st.change_decide(DOC, AU, {"status": "accepted", "tids": [s1], "shown": {s1: thr()[s1]["new_plain"]}})
check("2 accept applies exactly the submitted words, decided, credited, committed in one", "very bright" in txt() and "extremely" not in txt() and thr()[s1]["status"] == "accepted" and f"Suggested-by: {nm(p1)}" in rlog()[0] and ok["commit"])
e = raises(lambda: st.change_decide(DOC, AU, {"status": "accepted", "tids": [s1]}), 409)
check("3 a second decision on an already decided item is stale", e and e.get("stale") if False else (e is not None and e.extra.get("stale")), e and e.msg)
e = raises(lambda: st.change_decide(DOC, AU, {"status": "rejected", "tids": [s1], "reason": "x"}), 409)
check("3 a decline of an already accepted item is stale and carries no credit", e is not None and thr()[s1]["status"] == "accepted")
# a failed save leaves nothing behind
l2 = mk(p2); ed(p2, l2, "birds sing early", "birds sing earlier")
r2 = snd(p2, claims=[], wording_only=True); s2 = sug_of(r2["id"])[0]["id"]
orig, calls = st.save, {"n": 0}
def flaky(*a, **k):
    calls["n"] += 1
    if calls["n"] == 1: raise server.Api(500, "disk full")
    return orig(*a, **k)
before = txt(); nsb = sum("Suggested-by" in c for c in rlog()); st.save = flaky
e = raises(lambda: st.change_decide(DOC, AU, {"status": "accepted", "tids": [s2]}), 500); st.save = orig
check("2 a failed save leaves the decision open, the text as it was and no credit", e and thr()[s2]["status"] == "open" and txt() == before and thr()[r2["id"]]["claims"] == [] and sum("Suggested-by" in c for c in rlog()) == nsb)
e = raises(lambda: st.change_decide(DOC, AU, {"status": "rejected", "tids": [s2]}), 400)
check("11 a decline needs a reason: 'Why are you declining this change?'", e and e.msg == "Why are you declining this change?", e and e.msg)
e = raises(lambda: st.thread_action(DOC, AU, {"action": "decide", "tid": s2, "status": "accepted"}), 409)
e2 = raises(lambda: st.decide_many(DOC, AU, [(s2, "accepted", None)]), 409)
check("2 the old routes cannot decide a proposed change (they would use the editable mark)", e and e2)
e = raises(lambda: st.thread_action(DOC, AU, {"action": "undo_decide", "tids": [s1]}), 409)
check("2 the old Undo cannot reopen a proposed change either", e is not None)
good = st.change_decide(DOC, AU, {"status": "rejected", "tids": [s2], "reason": "Not yet."})
put(txt() + "\nSomething typed later.\n")
e = raises(lambda: st.change_undo(DOC, AU, good["undo"]), 409)
check("2 Undo is refused when the text changed after the decision", e is not None and thr()[s2]["status"] == "rejected")

# ---- 3, 4: credit is per decision and exact
newroom("# Paper\n\nAlpha base.\n\nBeta base.\n\nGamma base.\n\nDelta base.\n\nEps base.\n\nZeta base.\n")
N3 = len(rlog()); Q = [guest("q%d" % i) for i in range(1, 7)]; LQ = [mk(u) for u in Q]
ed(Q[0], LQ[0], "Alpha base.", "High light."); ed(Q[1], LQ[1], "Beta base.", "light.")
ed(Q[2], LQ[2], "Gamma base.", "Gamma two."); ed(Q[3], LQ[3], "Delta base.", "Delta two.")
ed(Q[4], LQ[4], "Eps base.", "Eps two."); ed(Q[5], LQ[5], "Zeta base.", "Zeta two.")
R = [snd(u) for u in Q]; S = [sug_of(x["id"])[0]["id"] for x in R]
st.change_decide(DOC, AU, {"status": "accepted", "tids": [S[0], S[1]]})
bl = {p["plain"]: p for p in st.blame(DOC, AU)["paragraphs"]}
check("4 two accepted together: each paragraph names its own proposer, not the last match", bl["High light."]["author"] == nm(Q[0]) and bl["light."]["author"] == nm(Q[1]), {k: v["author"] for k, v in bl.items()})
st.change_decide(DOC, AU, {"status": "accepted", "tids": [S[2]]}); st.change_decide(DOC, AU, {"status": "accepted", "tids": [S[3]]})
st.change_decide(DOC, AU, {"status": "accepted", "tids": [S[4]]}); st.change_decide(DOC, AU, {"status": "rejected", "tids": [S[5]], "reason": "No."})
acc = [c for c in rlog()[:len(rlog()) - N3 - 1] if "Change: accept" in c]; dec = [c for c in rlog()[:len(rlog()) - N3 - 1] if "Change: decline" in c]
who = lambda c: sorted(l[len("Suggested-by: "):] for l in c.splitlines() if l.startswith("Suggested-by: "))
check("3 each accept is its own commit with exactly its own credit (nothing lost, nothing shared)", sorted(map(tuple, map(who, acc))) == sorted([(nm(Q[0]), nm(Q[1])) if nm(Q[0]) < nm(Q[1]) else (nm(Q[1]), nm(Q[0])), (nm(Q[2]),), (nm(Q[3]),), (nm(Q[4]),)]), [who(c) for c in acc])
check("3 a decline commit never carries credit or a change request", dec and all(not who(c) and "Change-request" not in c for c in dec[:1]), dec[:1])
check("4 an accepted paragraph is credited to its proposer only", {p["plain"]: p["author"] for p in st.blame(DOC, AU)["paragraphs"]}["Gamma two."] == nm(Q[2]))
# the same words from two people: nobody is named
newroom("# Paper\n\nOne base.\n\nTwo base.\n")
D1, D2 = guest("d1"), guest("d2"); ld1, ld2 = mk(D1), mk(D2)
ed(D1, ld1, "One base.", "Same words."); ed(D2, ld2, "Two base.", "Same words.")
a1, a2 = snd(D1), snd(D2); st.change_decide(DOC, AU, {"status": "accepted", "tids": [sug_of(a1["id"])[0]["id"], sug_of(a2["id"])[0]["id"]]})
check("4 two proposers of identical words: no name is guessed", all(p["author"] not in (nm(D1), nm(D2)) for p in st.blame(DOC, AU)["paragraphs"] if p["plain"] == "Same words."))

# ---- 5: claims bind to paragraphs by key; a changed copy is refused; zero selection is refused
newroom("# Paper\n\nThe lamp paragraph.\n\nA second paragraph.\n")
F = guest("f1"); lf = mk(F); ed(F, lf, "The lamp paragraph.", "The lamp paragraph, brighter.")
cs0 = st.copy_status(F, None); form0 = FORM(F, claims=[{"statement": "Lamps are bright.", "evidence": "needs", "paragraphs": [cs0["changes"][0]["key"]]}])
ed(F, lf, "# Paper", "# New heading")   # the heading is now the first changed paragraph
cs1 = st.copy_status(F, None)
check("5 the key of a changed paragraph stays when another one changes, its number does not", cs1["changes"][1]["key"] == cs0["changes"][0]["key"] and cs1["changes"][1]["n"] == 2 and cs0["changes"][0]["n"] == 1)
e = raises(lambda: st.send_change(F, {**form0, "copy": None}), 409)
check("5 the old form is refused: 'Your copy changed. Check which paragraphs each claim belongs to.'", e and e.msg == "Your copy changed. Check which paragraphs each claim belongs to.", e and e.msg)
e = raises(lambda: st.send_change(F, {**FORM(F), "copy": None, "claims": [{"statement": "X.", "evidence": "needs", "paragraphs": []}]}), 400)
check("5 a claim with no paragraph chosen is refused, never 'all of them'", e and e.msg == "Choose at least one paragraph for this claim.", e and e.msg)
e = raises(lambda: st.send_change(F, {**FORM(F), "copy": None, "claims": [{"statement": "X.", "evidence": "needs"}]}), 400)
check("5 an absent selection is refused as well", e is not None)
e = raises(lambda: st.send_change(F, {**FORM(F), "copy": None, "claims": [{"statement": "X.", "evidence": "needs", "paragraphs": ["nope"]}]}), 409)
check("5 an unknown paragraph is refused", e is not None)
ok = st.send_change(F, {**FORM(F), "copy": None, "claims": [{"statement": "Lamps are bright.", "evidence": "needs", "paragraphs": [cs1["changes"][1]["key"]]}]})
cl = thr()[ok["id"]]["claims"][0]; sp = thr()[cl["supports"][0]]
check("5 the claim supports the lamp paragraph, not the heading", "lamp" in sp["new_plain"], sp["new_plain"])

# ---- 6: accept all keeps the paper's order; declining an insertion leaves no extra blank lines
base6 = "# Paper\n\nAlpha.\n\nBeta.\n"; newroom(base6)
X = guest("x1"); lx = mk(X); ed(X, lx, "Alpha.", "Xray.\n\nYank.")
rx = snd(X, claims=[], wording_only=True); ids = [t["id"] for t in sorted(sug_of(rx["id"]), key=lambda t: t["para"])]
st.change_decide(DOC, AU, {"status": "accepted", "tids": ids})
check("6 accept all: X, Y, B in the paper's order", txt() == "# Paper\n\nXray.\n\nYank.\n\nBeta.\n", repr(txt()))
newroom(base6); X2 = guest("x2"); lx2 = mk(X2); ed(X2, lx2, "Alpha.", "Alpha.\n\nNew between.")
rx2 = snd(X2, claims=[], wording_only=True); i2 = [t["id"] for t in sug_of(rx2["id"])]
check("6 the insertion is placed between A and B", "Alpha.\n\n{++New between.++}" in txt() and txt().index("New between") < txt().index("Beta."))
st.change_decide(DOC, AU, {"status": "rejected", "tids": i2, "reason": "Not needed."})
check("6 declining the insertion gives back the text exactly", txt() == base6, repr(txt()))
tm, its = proposals.plan("A\n\nB\n", "X\n\nY\n\nB\n", "A\n\nB\n", lambda s: review.strip(s).strip())
check("6 round trip through the decision renderer: accept all = head, decline all = base", proposals.apply(tm, {i["id"]: True for i in its}) == "X\n\nY\n\nB\n" and proposals.apply(tm, {i["id"]: False for i in its}) == "A\n\nB\n")
tm, its = proposals.plan("A\n\nB\n", "A\n\nB\n\nZ\n", "A\n\nB\n", lambda s: review.strip(s).strip())
check("6 an insertion at the end round-trips too", proposals.apply(tm, {i["id"]: False for i in its}) == "A\n\nB\n" and proposals.apply(tm, {i["id"]: True for i in its}) == "A\n\nB\n\nZ\n")

# ---- 7: sending again keeps the evidence trail
newroom("# Paper\n\nOne base.\n\nTwo base.\n\nThree base.\n")
Y = guest("y1"); ly = mk(Y); ed(Y, ly, "One base.", "One new."); ed(Y, ly, "Two base.", "Two new.")
ry = snd(Y); sy = sorted(sug_of(ry["id"]), key=lambda t: t["para"])
st.change_decide(DOC, AU, {"status": "accepted", "tids": [sy[0]["id"]]}); st.change_decide(DOC, AU, {"status": "accepted", "tids": [sy[1]["id"]]})
states = lambda: [c["state"] for c in thr()[ry["id"]]["claims"]]
check("7 both claims accepted before the resend", states() == ["accepted", "accepted"], states())
e = raises(lambda: st.send_change(Y, {**FORM(Y), "copy": None, "claims": [], "wording_only": True}), 400)
check("7 sending the same copy again: 'No new changes to send.' and nothing was written", e and e.msg == "No new changes to send." and states() == ["accepted", "accepted"] and thr()[ry["id"]]["sent"] == 1, e and e.msg)
cs = st.copy_status(Y, None)
check("7 the form tells 'Already accepted' from 'Waiting for review'", [c["state"] for c in cs["changes"]] == ["accepted", "accepted"] and cs["outstanding"] == [])
ed(Y, ly, "Three base.", "Three new.")
r7 = snd(Y); t7 = thr()[ry["id"]]
check("7 a later send keeps both earlier claims accepted with their links, and adds the new ones", r7["id"] == ry["id"] and r7["sent"] == 2 and len(t7["submissions"]) == 2 and states()[:2] == ["accepted", "accepted"] and len(t7["claims"]) == 4 and all(c["supports"] for c in t7["claims"]), t7["claims"])
check("7 only the new paragraph is outstanding on the second send", len(r7.get("paragraphs") and [1] * r7["paragraphs"]) == 1)
check("7 the browser sees no pinned heads of the submissions", all("head" not in s for s in [t for t in st.thread_list(DOC) if t["id"] == ry["id"]][0]["submissions"]))

# ---- 10: claim status: at least one accepted supporting paragraph
newroom("# Paper\n\nOne base.\n\nTwo base.\n")
Z = guest("z1"); lz = mk(Z); ed(Z, lz, "One base.", "One new."); ed(Z, lz, "Two base.", "Two new.")
cz = st.copy_status(Z, None)["changes"]; kz = [c["key"] for c in cz]
rz = snd(Z, claims=[{"statement": "Both are so.", "evidence": "source", "source": "Smith", "paragraphs": kz}, {"statement": "Two only.", "evidence": "needs", "paragraphs": [kz[1]]}])
sz = sorted(sug_of(rz["id"]), key=lambda t: t["para"]); cst = lambda: {c["statement"]: c for c in thr()[rz["id"]]["claims"]}
st.change_decide(DOC, AU, {"status": "accepted", "tids": [sz[0]["id"]]})
check("10 one accepted paragraph makes the claim eligible while the other is still open", cst()["Both are so."]["state"] == "accepted" and cst()["Two only."]["state"] == "open")
st.change_decide(DOC, AU, {"status": "rejected", "tids": [sz[1]["id"]], "reason": "Not this one."})
rec = proposals.records(thr()[rz["id"]])
check("10 a mixed accepted/declined claim is accepted and keeps only the accepted reference", cst()["Both are so."]["state"] == "accepted" and rec[0]["claim"]["refs"] == [sz[0]["id"]] and cst()["Two only."]["state"] == "not accepted" and len(rec) == 1, rec)
check("10 a claim whose paragraphs are all declined is 'not accepted'; a claim with open paragraphs stays open", proposals.claim_state({"supports": ["a", "b"]}, {"a": {"status": "rejected"}, "b": {"status": "open"}}) == "open" and proposals.claim_state({"supports": ["a"]}, {"a": {"status": "rejected"}}) == "not accepted")

# ---- 12: overlaps are never duplicated or dropped silently
newroom("# Paper\n\nOne base.\n\nTwo base.\n")
put(txt().replace("One base.", "{~~One base.~>One changed by a reviewer.~~}{>>s11111<<}"))
O1, O2 = guest("o1"), guest("o2"); lo1, lo2 = mk(O1), mk(O2)
check("12 the copy starts without the reviewer's mark", "One base." in (st.roots[lo1] / sandbox.START).read_text() and "{~~" not in (st.roots[lo1] / sandbox.START).read_text())
ed(O1, lo1, "One base.\n\n", ""); ed(O2, lo2, "One base.", "One by a visitor.")
ro1 = snd(O1, claims=[], wording_only=True); ro2 = snd(O2, claims=[], wording_only=True)
u1 = sug_of(ro1["id"]); u2 = sug_of(ro2["id"])
check("12 a deletion over a marked paragraph becomes an unplaced item, not nothing", len(u1) == 1 and u1[0]["unplaced"] and u1[0]["solo"] and ro1["unplaced"] == 1, u1)
e = raises(lambda: st.change_decide(DOC, AU, {"status": "accepted", "tids": [u1[0]["id"]]}), 409)
check("12 an unplaced item cannot be accepted: 'Lost its place. Choose where this belongs.'", e and e.msg == "Lost its place. Choose where this belongs.", e and e.msg)
st.change_decide(DOC, AU, {"status": "rejected", "tids": [u1[0]["id"]], "reason": "Keep it."})
check("12 keeping the current wording changes no text and keeps the other person's mark", "{>>s11111<<}" in txt() and thr()[u1[0]["id"]]["status"] == "rejected")
check("12 words offered beside a marked paragraph are flagged: solo (not in 'Accept all') and beside", len(u2) == 1 and u2[0]["solo"] and u2[0]["beside"] and u2[0]["conflict"], u2)

# ---- 15: AI disclosure reaches the accepted paragraph and its commit
newroom("# Paper\n\nOne base.\n\nTwo base.\n")
I1, I2 = guest("i1"), guest("i2"); li1, li2 = mk(I1), mk(I2)
ed(I1, li1, "One base.", "One by a model."); ed(I2, li2, "Two base.", "Two by a person.")
ri1 = snd(I1, claims=[], wording_only=True, ai=True, ai_model="Some Model 3"); ri2 = snd(I2, claims=[], wording_only=True)
si1, si2 = sug_of(ri1["id"])[0], sug_of(ri2["id"])[0]
check("15 the paragraph itself carries the AI disclosure and the model", si1["ai"] and si1["ai_model"] == "Some Model 3" and not si2["ai"])
st.change_decide(DOC, AU, {"status": "accepted", "tids": [si1["id"]]}); st.change_decide(DOC, AU, {"status": "accepted", "tids": [si2["id"]]})
cm = [c for c in rlog() if "Change: accept" in c]
check("15 the commit says AI-help and the model; the decision stays 'Made-by: person'", "AI-help: yes (Some Model 3)" in cm[1] and "Made-by: person" in cm[1] and "AI-help" not in cm[0], cm)
pb = {p["plain"]: p for p in st.blame(DOC, AU)["paragraphs"]}
check("15 Who wrote this marks the AI paragraph only", pb["One by a model."]["ai"] and not pb["Two by a person."]["ai"])
check("15 the request badge stays", thr()[ri1["id"]]["ai"])

# ---- 16: no word list, no sending
newroom("# Paper\n\nOne base.\n")
W16 = guest("w16"); lw = mk(W16); ed(W16, lw, "One base.", "One new.")
emptyl = W / "empty-words.txt"; emptyl.write_text("# nothing\n"); saved = privacy_scan.LISTS
privacy_scan.LISTS = [emptyl]
form16 = FORM(W16, claims=[], wording_only=True)
e = raises(lambda: st.send_change(W16, {**form16, "copy": None}), 503)
privacy_scan.LISTS = saved
check("16 an empty or missing word list refuses sending: 'Privacy check unavailable. Please try again later.'", e and e.msg == "Privacy check unavailable. Please try again later." and not any(t.get("kind") == "change" and t["author"] == nm(W16) for t in thr().values()), e and e.msg)
privacy_scan.LISTS = [W / "does-not-exist.txt"]
e = raises(lambda: st.send_change(W16, {**form16, "copy": None}), 503); privacy_scan.LISTS = saved
check("16 a missing list file is the same", e is not None)
check("16 with the list back, sending works", st.send_change(W16, {**FORM(W16), "copy": None, "claims": [], "wording_only": True})["ok"])

# ---- 8: an expiry never interrupts another person's work (real guests, real revocation)
newroom("# Paper\n\nOne base.\n\nTwo base.\n")
sc = st.sandbox
uidA, tokA, nameA = sandbox.create(sc, st.review_dir); uidB, tokB, nameB = sandbox.create(sc, st.review_dir)
GA, GB = {**guest(uidA), "name": nameA}, {**guest(uidB), "name": nameB}
lA, lB = mk(GA), mk(GB); ed(GA, lA, "One base.", "One edit of A."); ed(GB, lB, "Two base.", "Two edit of B.")
st.save(f"{lA}/{sandbox.START}", (st.roots[lA] / sandbox.START).read_text() + "\npending A\n", st.read(f"{lA}/{sandbox.START}")["version"], None, GA)   # unsaved to Git
auth.revoke(uidA); gone = sandbox.cleanup(st.review_dir)
check("8 the expired guest's copy and files are removed", gone >= 1 and not (Path(proposals.load(st.review_dir).get(lA, {"dir": "/nonexistent"})["dir"])).exists() and lA not in proposals.load(st.review_dir))
try:
    st.flush(); okf = True
except Exception as ex:
    okf = False
check("8 a global flush does not fail for the others", okf)
cs8 = None
try: cs8 = st.copy_status(GB, None)
except Exception as ex: cs8 = str(ex)
check("8 the other guest's copy still answers (no 404)", isinstance(cs8, dict) and len(cs8["changes"]) == 1, cs8)
check("8 the running store forgot the removed copy: root, cache, pending", lA not in st.roots and lA not in st.copies and not [k for k in st.pending if k[0].startswith(lA)])
send8 = snd(GB, claims=[], wording_only=True)
check("8 and the other guest can still send", send8["ok"])
# a cleanup that fails is retried, not forgotten
uidC, tokC, nameC = sandbox.create(sc, st.review_dir); GC = {**guest(uidC), "name": nameC}; lC = mk(GC)
real_rmtree, real_git = proposals.shutil.rmtree, proposals._git
proposals.shutil.rmtree = lambda *a, **k: None   # removal fails silently
proposals._git = lambda cwd, *a, **k: (subprocess.CompletedProcess([], 1, "", "") if a[:2] == ("worktree", "remove") else real_git(cwd, *a, **k))
auth.revoke(uidC); sandbox.cleanup(st.review_dir)
proposals.shutil.rmtree, proposals._git = real_rmtree, real_git
check("8 a failed cleanup keeps the copy registered", lC in proposals.load(st.review_dir))
sandbox.cleanup(st.review_dir)
check("8 the next cleanup retries it and succeeds", lC not in proposals.load(st.review_dir))

# ---- the daily reset wipes copies
n = sandbox.reset(str(room), str(W / "rev"), "Sandbox")
check("reset: every copy is gone with the room", not list((W / "copies").glob("*")) and proposals.load(W / "rev") == {})
st.reconcile()
allh = sh("git", "-C", str(W / "rev" / "threads"), "log", "--all", "--name-only", "--format=%H")
tree = sh("git", "-C", str(W / "rev" / "threads"), "ls-tree", "-r", "--name-only", "HEAD")
check("1 reset removes the submitted words from the practice store, current and historical", not (W / "rev" / "practice-threads").exists() and "Sandbox" not in allh + tree and "Copy by" not in allh + tree, allh[:300])
check("1 nothing of the practice room was ever in the persistent thread repository", "try-me" not in allh and ".yml" not in allh)
check("8 after the reset the running store forgot every copy, cached root and pending save", not [l for l in st.copies] and not [l for l in st.roots if l.startswith("Copy by")] and not [k for k in st.pending if k[0].startswith("Copy by")])

# ======================================================================================================================
# WORKSPACE-2A: the allow-list, the open paper for invited people, and the WLF deny that no config can override
# ======================================================================================================================
def refused(fn):
    try: fn(); return None
    except proposals.Refused as e: return e
G2 = ["git", "-c", "user.name=M", "-c", "user.email=m@m", "-c", "commit.gpgsign=false"]
main = W / "osos-main"; pdir = main / "site" / "projects" / "open-paper"; pdir.mkdir(parents=True)
PAPER = "# Open paper\n\n## 1. Why\n\nFirst paragraph: science is open.\n\nSecond paragraph: reviews take long.\n\nThird paragraph: nothing to change.\n"
(pdir / "open-paper.md").write_text(PAPER); (pdir / "paper.yml").write_text("title: x\n"); (main / "unrelated.txt").write_text("1\n")
sh("git", "init", "-q", "-b", "main", str(main)); sh(*G2, "-C", str(main), "add", "-A"); sh(*G2, "-C", str(main), "commit", "-qm", "Paper")
(main / "unrelated.txt").write_text("2 dirty, another builder's file\n")
wlf = W / "wlf-propaganda" / "paper"; wlf.mkdir(parents=True); (wlf / "wlf-paper-1.md").write_text("# WLF\n\nA paragraph.\n"); sh("git", "init", "-q", str(W / "wlf-propaganda"))
cfg2 = {"roots": [{"label": "Sandbox", "path": str(room)}, {"label": "Open science paper", "path": str(pdir)}, {"label": "WLF paper", "path": str(wlf)},
                  {"label": "Study files", "path": str(wlf)}, {"label": "Plain name", "path": str(pdir)}],
        "private_roots": ["WLF paper"], "review_dir": str(W / "rev3"), "sandbox": {"root": "Sandbox"},
        "proposals": {"dir": str(W / "copies3"), "allow": ["Sandbox", "Open science paper", "WLF paper", "Study files", "Plain name"],
                      "papers": {"Open science paper": {"slug": "open-paper", "doc": "open-paper.md"}, "WLF paper": {"slug": "open-paper", "doc": "open-paper.md"},
                                 "Study files": {"slug": "study", "doc": "wlf-paper-1.md"}, "Plain name": {"slug": "wlf-propaganda", "doc": "open-paper.md"}}}}
st2 = server.Store(cfg2)
print("--- WORKSPACE-2A")
check("2A the allow-list holds the practice room and the open paper, and nothing else", sorted(st2.proposals["spaces"]) == ["Open science paper", "Sandbox"], sorted(st2.proposals["spaces"]))
check("2A WLF is denied even when the config names it (label, private root, folder, file name, slug)", set(st2.proposals["denied"]) == {"WLF paper", "Study files", "Plain name"}, st2.proposals["denied"])
check("2A the deny is code: forbidden() sees the label, any part of a path, the file name", all(proposals.forbidden(x) for x in ("WLF paper", "/x/osos-projects/wlf-propaganda/paper", "wlf-paper-5.md", "wlf-propaganda", "My Wlf notes")) and not proposals.forbidden("Open science paper", "open-science-civic-tech", "x/site/projects/open-science-civic-tech"))
no_wlf = {"roots": [{"label": "WLF paper", "path": str(wlf)}], "private_roots": [], "review_dir": str(W / "rev4"), "sandbox": None, "proposals": {"dir": str(W / "c4"), "allow": ["WLF paper"], "papers": {"WLF paper": {"slug": "x", "doc": "wlf-paper-1.md"}}}}
check("2A a config that allows only WLF gives no proposals at all", server.Store(no_wlf).proposals is None)
e = refused(lambda: proposals.create(W / "rev3", st2.proposals, wlf, "WLF paper", "uw", "Pen"))
check("2A even called directly, create() refuses a WLF label or path", e is not None)
e = refused(lambda: proposals.create(W / "rev3", st2.proposals, wlf, "Fine label", "uw", "Pen"))
check("2A ...and a WLF folder under a harmless label", e is not None)
e = refused(lambda: proposals.mirror_sync({"label": "Open science paper", "main": wlf, "slug": "ok", "docs": ["wlf-paper-1.md"], "path": W / "m"}))
check("2A the mirror refuses WLF names too", e is not None)
check("2A the reviewer of the WLF paper cannot propose there", st2.space_for({"id": "uw", "role": "reviewer", "name": "R", "roots": ["WLF paper"], "color": "#0"}) is None and
      raises(lambda: st2.copy_start({"id": "uw", "role": "reviewer", "name": "R", "roots": ["WLF paper"], "color": "#0"}), 404) is not None and
      "WLF paper" not in st2.proposals["spaces"] and not any(proposals.forbidden(l, sp["main"], sp["path"]) for l, sp in st2.proposals["spaces"].items()))

OWNER = {"id": "uo", "role": "author", "name": "Ola Owner", "roots": ["*"], "color": "#111"}
REV = {"id": "ur", "role": "reviewer", "name": "Dana Reviewer", "roots": ["Open science paper"], "color": "#222", "guest": False}
GUEST = {"id": "ug", "role": "reviewer", "name": "Guest Quiet Heron", "roots": ["Open science paper"], "color": "#333", "guest": True}
STRANGER = {"id": "us", "role": "reviewer", "name": "Sam Other", "roots": ["Sandbox"], "color": "#444", "guest": False}
check("2A a guest can never open the open paper, even with the root in her invitation", not st2.can_open(GUEST, "Open science paper") and st2.space_for(GUEST) is None and raises(lambda: st2.read("Open science paper/open-paper.md", user=GUEST), 403))
check("2A a person invited to something else has no copy of it", st2.space_for(STRANGER) is None and raises(lambda: st2.copy_start(STRANGER), 404) is not None)
check("2A the owner edits the paper itself: no copy for her", st2.space_for(OWNER) is None and raises(lambda: st2.copy_start(OWNER), 404) is not None)
ci = st2.copy_info(REV)
check("2A an invited reviewer is offered the paper's copy (me.proposals)", ci and ci["of"] == "Open science paper" and ci["kind"] == "paper" and ci["slug"] == "open-paper" and ci["copy"] is None, ci)
branches0 = sh("git", "-C", str(main), "branch", "--list")
r2 = st2.copy_start(REV); lr = r2["copy"]
check("2A the copy uses the same pen name as the paper", lr == "Copy by " + st2.nm(REV, "Open science paper"))
check("2A her copy starts at the paper's document, in a repository of its own", r2["created"] and r2["start"].endswith("/open-paper.md") and (W / "copies3" / "_mirror" / "open-paper" / ".git").exists(), r2)
check("2A the main repository got no branch and no working folder", sh("git", "-C", str(main), "branch", "--list") == branches0 and "copies3" not in sh("git", "-C", str(main), "worktree", "list"))
check("2A the copy is hers alone", st2.can_open(REV, lr) and not st2.can_open(OWNER, lr) is False and not st2.can_open(STRANGER, lr))
frv = r2["start"]; fm = "Open science paper/open-paper.md"
vv = st2.read(frv, user=REV)["version"]
p0 = st2.roots[lr] / "open-paper.md"
check("2A in her copy a reviewer combines direct edits with Suggesting", bool(st2.save(frv, p0.read_text().replace("science is open", "science is open{++ to everybody++}").replace("reviews take long", "reviews take {~~long~>months~~}"), vv, None, REV)))
e = raises(lambda: st2.save(fm, (pdir / "open-paper.md").read_text().replace("science is open", "science is closed"), st2.read(fm, user=REV)["version"], None, REV), 403)
check("2A on the paper itself a reviewer still cannot change the text", e is not None)
cs = st2.copy_status(REV, lr)
check("2A the copy shows two changed paragraphs in paper words", [c["n"] for c in cs["changes"]] == [1, 2], cs["changes"])
ks = cs["outstanding"]
form = {"copy": lr, "fingerprint": cs["fingerprint"], "summary": "Say who may read, and how long reviews take", "claims": [
    {"statement": "Open science is open to everybody.", "evidence": "source", "source": "UNESCO 2021", "source_url": "https://example.org/u", "paragraphs": [ks[0]]},
    {"statement": "Reviews take months.", "evidence": "needs", "settle": "a count", "paragraphs": [ks[1]]}], "affects": ["wording"], "ai": False}
sent = st2.send_change(REV, form)
request = st2.copy_status(REV, lr)["request"]
first, second = request["paragraphs"]
check("WRITER-01 status shows proposed words from pinned copy", request["id"] == sent["id"] and
      "everybody" not in first["before"] and "open to everybody" in first["after"] and
      "take long" in second["before"] and "take months" in second["after"] and second["state"] == "open")
raw = st2.read(fm, user=REV)["text"]
check("2A main stays clean while waiting", (pdir / "open-paper.md").read_text() == PAPER)
check("2A sending writes marks into the paper's text and one change thread", sent["paragraphs"] == 2 and raw.count("{~~") == 2 and any(t["kind"] == "change" for t in st2.thread_list(fm)), raw)
sg2 = sorted([t for t in st2.thread_list(fm) if t.get("change") == sent["id"]], key=lambda t: t["para"])
check("2A the invited reviewer sees the change request on the paper (Q3)", any(t["kind"] == "change" for t in st2.thread_list(fm)) and len(sg2) == 2)
e = raises(lambda: st2.change_decide(fm, REV, {"status": "accepted", "tids": [sg2[0]["id"]]}), 403)
check("2A a reviewer cannot accept", e is not None)
last_before = sh("git", "-C", str(main), "rev-parse", "HEAD").strip()
st2.change_decide(fm, OWNER, {"status": "accepted", "tids": [sg2[0]["id"]]})
accepted_entry = st2.history(fm, REV)["commits"][0]
check("2A History credits both people", accepted_entry.get("proposer") == REV["name"] and accepted_entry["author"] == OWNER["name"], accepted_entry)
check("2A Who wrote this credits the same proposer", any(x["author"] == REV["name"] and "everybody" in x["plain"] for x in st2.blame(fm, REV)["paragraphs"]))
raw2 = (pdir / "open-paper.md").read_text()
check("2A the owner accepts one paragraph: its words are in the paper, the other is still waiting", "science is open to everybody." in raw2 and raw2.count("{~~") == 0 and st2.read(fm, user=REV)["text"].count("{~~") == 1 and "reviews take long" in raw2)
body = sh("git", "-C", str(main), "log", "-1", "--format=%B")
check("2A it is a commit on main with Suggested-by, Change-request and Made-by", sh("git", "-C", str(main), "rev-parse", "HEAD").strip() != last_before and "Suggested-by: Dana Reviewer" in body and ("Change-request: " + sent["id"]) in body and "Made-by: person" in body and "Change: accept" in body, body)
check("2A only the paper's file was committed (another builder's dirty file was not)", sh("git", "-C", str(main), "show", "--name-only", "--format=", "HEAD").split() == ["site/projects/open-paper/open-paper.md"] and "dirty" in (main / "unrelated.txt").read_text(), sh("git", "-C", str(main), "show", "--name-only", "--format=", "HEAD"))
sys.path.insert(0, str(OSOS / "tools")); import strip_critic
check("2A what the site builds from the file has no marks, and the waiting paragraph keeps its old words", "{~~" not in strip_critic.strip(raw2) and "{>>" not in strip_critic.strip(raw2) and "reviews take long" in strip_critic.strip(raw2))
st2.change_decide(fm, OWNER, {"status": "rejected", "tids": [sg2[1]["id"]], "reason": "Needs a count first."})
cs2 = st2.copy_status(REV, lr)
check("2A resend only lists the declined paragraph with reason", cs2["outstanding"] == [ks[1]] and cs2["changes"][1]["reason"] == "Needs a count first.")
check("2A she sees what became of each paragraph and why", [p["state"] for p in cs2["request"]["paragraphs"]] == ["accepted", "declined"] and cs2["request"]["paragraphs"][1]["reason"] == "Needs a count first.", cs2.get("request"))
check("2A the practice room's daily reset leaves her copy and its folder alone", sandbox.reset(str(room), str(W / "rev3"), "Sandbox") is not None and lr in proposals.load(W / "rev3") and Path(st2.copies[lr]["dir"]).is_dir())
check("2A after the reset she can still read what became of her request", st2.copy_status(REV, lr)["request"] is not None)
check("WRITER-01 status rejects another invited reviewer", raises(lambda: st2.proposal_status(dict(REV, id="other"), sent["id"]), 404))
check("WRITER-01 status requires a current grant", raises(lambda: st2.proposal_status(STRANGER, sent["id"]), 404))
st2.copy_discard(REV, lr)
check("WRITER-01 status survives discard", st2.proposal_status(REV, sent["id"]) == cs2["request"])
print("\n--- end WORKSPACE-2A")

print("\nFAILED: %d" % bad if bad else "\nall passed")
sys.exit(1 if bad else 0)
