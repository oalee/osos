#!/usr/bin/env python3
"""Cast SIMULATED votes on the trial conversation. Test data only: every participant is a script.

Three scripted opinion blocks (A: education and deliberation, B: platform rules, C: sceptics) plus 10% noise.
Usage: simulate_participants.py CONVERSATION_ID [BASE_URL]
API vote sign (legacy): agree=-1, disagree=+1, pass=0 (exports show agree=+1).
"""
import json, random, sys, urllib.request

CONV = sys.argv[1]
BASE = (sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8103") + "/api/v3"
AG, DI, PA = -1, 1, 0
random.seed(20261210)

def req(method, path, body=None, tok=None):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    r = urllib.request.Request(BASE + path, method=method, headers=h,
                               data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(r) as f:
        return json.loads(f.read() or "null")

# opinion tendency per block for statements tid 0..11: probability-ish stance (+1 agree, -1 disagree, 0 pass)
S = {
 #      0   1   2   3   4   5   6   7   8   9   10  11
 "A": [ 1,  1,  1,  1,  1,  1,  1,  1, -1,  1, -1,  1],
 "B": [ 1,  1,  1,  0, -1,  0,  1, -1,  1,  1,  1,  1],
 "C": [ 1, -1, -1, -1, -1, -1,  1, -1, -1,  1,  1, -1],
}
NEW = {  # statements added by participants (become tid 9, 10, 11)
 "A": "Anonymous participation must stay possible, because speaking out can put people at risk.",
 "B": "Fact-checking run by the state is just another kind of propaganda.",
 "C": "Everyone should learn to check a source before sharing it.",
}
blocks = ["A"] * 8 + ["B"] * 6 + ["C"] * 6
random.shuffle(blocks)
newtext_by_idx = {0: NEW["A"], 1: NEW["B"], 2: NEW["C"]}

def stance(block, tid):
    s = S[block][tid]
    if random.random() < 0.10:
        s = random.choice([-1, 0, 1])
    return {1: AG, -1: DI, 0: PA}[s]

sessions = []
for b in blocks:
    r = req("POST", "/votes", {"lang": "en", "high_priority": False, "vote": stance(b, 0), "tid": 0,
                               "pid": -1, "conversation_id": CONV, "agid": 1})
    sessions.append((b, r["auth"]["token"], r["currentPid"]))
    tok, pid = sessions[-1][1], sessions[-1][2]
    for tid in range(1, 9):
        req("POST", "/votes", {"lang": "en", "high_priority": False, "vote": stance(b, tid), "tid": tid,
                               "pid": pid, "conversation_id": CONV, "agid": 1}, tok)
# participants 0..2 each write one statement (these become tid 9, 10, 11), then everyone votes on them
new_tids = []
for i in range(3):
    b, tok, pid = sessions[i]
    r = req("POST", "/comments", {"conversation_id": CONV, "pid": pid, "txt": newtext_by_idx[i]}, tok)
    new_tids.append(r["tid"])
for b, tok, pid in sessions:
    for k, tid in enumerate(new_tids):
        req("POST", "/votes", {"lang": "en", "high_priority": False, "vote": stance(b, 9 + k), "tid": tid,
                               "pid": pid, "conversation_id": CONV, "agid": 1}, tok)
print("simulated participants:", len(sessions), "participant statements tids:", new_tids)
