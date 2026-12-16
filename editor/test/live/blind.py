import os, sys, json, http.client, subprocess, time
"""Double-blind checks against the scratch service started by run.py (python3 run.py blind.py): no real name in any answer, thread history or git log,
presence limited to the caller's roots, guests cannot escalate, reveal flips the names and is logged."""
D = os.environ["WORK"]
os.environ["OSOS_EDITOR_USERS"] = D + "/users.json"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import auth, blind, pseudonym
uid, tok = auth.create("Alice Realname", "author", roots=["*"])
gid, gtok = auth.create_guest("reviewer", roots=["Scratch"])
_, ck = auth.redeem(tok); _, gck = auth.redeem(gtok)
leaks = []
def call(cookie, method, path, body=None):
    c = http.client.HTTPConnection("127.0.0.1", 8230)
    h = {"Cookie": "osos_ed=" + cookie, "X-OSOS-Editor": "1", "Content-Type": "application/json"}
    c.request(method, path, json.dumps(body) if body is not None else None, h); r = c.getresponse(); raw = r.read().decode()
    if "Alice" in raw or "Realname" in raw: leaks.append(path)
    return r.status, (json.loads(raw) if raw else {})
FAILS = []
def ok(n, c, x=""):
    print(("PASS " if c else "FAIL ") + n, x)
    if not c: FAILS.append(n)
st, me = call(ck, "GET", "/api/me"); pa = auth.pseudonym_of(auth.load()["users"][uid], "Scratch")   # the author has one pen name (the profile), as on the site
ok("author shown under pseudonym in /api/me", me["name"] == pa and me["blind"], me["name"])
st, f = call(ck, "GET", "/api/file?id=Scratch/note.md"); ok("file me_name is pseudonym", f["me_name"] == pa)
# comment as author, reply as guest reviewer
call(ck, "POST", "/api/save", {"id": "Scratch/note.md", "text": f["text"].replace("alpha.", "alpha.{==x==}{>>cabcde<<}"), "base_version": f["version"], "base": f["text"]})
st, r = call(ck, "POST", "/api/thread", {"id": "Scratch/note.md", "action": "new", "tid": "cabcde", "quote": "x", "before": "alpha.", "after": "", "text": "Check this"})
st, r = call(gck, "POST", "/api/thread", {"id": "Scratch/note.md", "action": "reply", "tid": "cabcde", "text": "ok"})
th = r["threads"][0]; ok("thread author + reply names are pseudonyms", th["author"] == pa and th["messages"][1]["who"] == pseudonym.get("Scratch", gid), th["author"] + " / " + th["messages"][1]["who"])
call(ck, "POST", "/api/presence", {"id": "Scratch/note.md", "para": 0, "section": ""}); st, p = call(gck, "POST", "/api/presence", {"id": "Scratch/note.md", "para": 0, "section": ""})
ok("presence shows pseudonyms", {x["name"] for x in p["presence"]} >= {pa}, str([x["name"] for x in p["presence"]]))
call(ck, "POST", "/api/save", {"id": "Scratch/note.md", "text": f["text"] + "\nmore\n", "base_version": None, "base": None, "named": True, "message": "Draft v1", "force": True})
st, h = call(ck, "GET", "/api/history?id=Scratch/note.md")
pset = set(pseudonym.mapping("Scratch").values()) | {"Earlier author", pa}
ok("history authors are pseudonyms (old commits too)", all(c["author"] in pset for c in h["commits"]), str({c["author"] for c in h["commits"]}))
log = subprocess.run(["git", "-C", D + "/scratch", "log", "--format=%an %ae %s"], capture_output=True, text=True).stdout
ok("git log has no real name", "Alice" not in log and "Realname" not in log)
# presence: Alice is in the NOT blind root (real name there); the guest of the blind root must not see her at all
call(ck, "POST", "/api/presence", {"id": "Open/open.md", "para": 0, "section": ""}); leaks.clear() if leaks == ["/api/presence"] else None   # she sees herself by name in the open root: legitimate
st, p = call(gck, "POST", "/api/presence", {"id": "Scratch/note.md", "para": 0, "section": ""})
ok("guest does not see people of other roots", all(x["file"].startswith("Scratch/") for x in p["presence"]) and "Alice" not in json.dumps(p), str([x["file"] for x in p["presence"]]))
tl = subprocess.run(["git", "-C", D + "/review/threads", "log", "--format=%an %s"], capture_output=True, text=True).stdout
ok("thread history has no real name", "Alice" not in tl and "Realname" not in tl)
ok("no response leaked the real name", not leaks, str(leaks))
# guest invites
gaid, gatok = auth.create_guest("author", roots=["Scratch"]); _, gack = auth.redeem(gatok)
ok("a guest author cannot invite", call(gack, "POST", "/api/guest", {"role": "reviewer", "root": "Scratch"})[0] == 403)
ok("invite without a root is refused", call(ck, "POST", "/api/guest", {"role": "reviewer"})[0] == 400)
ok("invite for an unknown root is refused", call(ck, "POST", "/api/guest", {"role": "reviewer", "root": "Nope"})[0] == 400)
ok("author can invite into the open document's root", call(ck, "POST", "/api/guest", {"role": "reviewer", "root": "Scratch"})[0] == 200)
auth.revoke(gaid)
st, _ = call(gck, "POST", "/api/guest", {"role": "reviewer", "root": "Scratch"}); ok("a reviewer guest cannot invite", st == 403)
# reveal
blind.reveal("Scratch", D + "/config.json", by="test")
st, me2 = call(ck, "GET", "/api/me"); ok("after reveal the author is shown by name", me2["name"] == "Alice Realname", me2["name"])
call(ck, "POST", "/api/save", {"id": "Scratch/note.md", "text": f["text"] + "\nmore\nlater\n", "base_version": None, "base": None, "named": True, "message": "Draft v2 after publication", "force": True})
st, h = call(ck, "GET", "/api/history?id=Scratch/note.md")
authors = [c["author"] for c in h["commits"]]
ok("after reveal: new save under real name, old saves keep pseudonym", authors[0] == "Alice Realname" and pa in authors, str(authors[:3]))
ok("mapping note present", h["note"] and h["note"]["map"].get(pa) == "Alice Realname", h["note"]["text"] if h["note"] else "")
print(open(D + "/review/reveal.log").read().strip())
print("modes:", oct(os.stat(D + "/review/blind.json").st_mode & 0o777), oct(os.stat(D + "/pseudonyms.local.json").st_mode & 0o777))
auth.revoke(uid); auth.revoke(gid)

sys.exit(1 if FAILS else 0)
