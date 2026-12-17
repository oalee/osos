"""Propose a change (design 2026-12-17, tickets W1 to W4). Stdlib only; used by server.py. AI draft, not reviewed by a person.

SAMPLE ONLY in this slice: it works on the practice room (the sandbox root of editor/config.json) and on nothing else. The switch is
    "proposals": true          (or {"dir": "/path/for/copies"})   in editor/config.json, and it needs "sandbox" to be set.
There is no way to name another root: a real paper never gets "Propose a change" from this code.

W1  Your copy: a Git branch `copy/<pen-name>/<id>` of the practice room's repository, checked out as its own working folder (git worktree)
    under `dir`. The editor opens that folder as one more root ("Copy by <pen name>"), visible to its owner only. One copy per person.
W2  Send for review: one thread of type `change` (kind `change`) in the thread files of the sample document; it pins `base` (the commit the
    copy started from) and `head` (the commit that "Send for review" made on the copy, trailer `Change: request`).
W3  Each changed paragraph becomes a suggestion mark `{~~old~>new~~}{>>sXXXXXX<<}` in the practice text, made from the PINNED head, never
    from the working folder. A paragraph that both sides changed shows both wordings.
W4  `Suggested-by:` and `Change-request:` on the accept commit (server.py), and blame names the proposer.
A claim is tied to the paragraphs it supports; a claim of a declined paragraph is "not accepted" and only accepted claims can become records.
"""
import difflib, json, os, re, secrets, shutil, subprocess, threading, time
from pathlib import Path

import review

LOCK = threading.RLock()
EVIDENCE = ("source", "result", "needs")
AFFECTS = ("main result", "abstract", "table or figure", "method", "wording")
SEP = re.compile(r"(\n[ \t]*\n\s*)")


class Refused(Exception):
    def __init__(self, msg, code=400):
        super().__init__(msg); self.msg, self.code = msg, code


def cfg_of(cfg, sandbox_cfg, review_dir):
    p = cfg.get("proposals")
    if not p or not sandbox_cfg:
        return None
    d = p.get("dir") if isinstance(p, dict) else None
    return {"root": sandbox_cfg["root"], "dir": Path(d or Path(review_dir).parent / "osos-copies"), "max": int(p.get("max", 100)) if isinstance(p, dict) else 100}


def _git(cwd, *a, check=True, env=None):
    r = subprocess.run(["git", "-C", str(cwd), "-c", "commit.gpgsign=false", *a], capture_output=True, text=True,
                       env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **(env or {})})
    if check and r.returncode:
        raise Refused((r.stderr or r.stdout).strip()[:200] or "git failed", 500)
    return r


def slug(n):
    return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-") or "writer"


# ---- the registry of copies: review_dir/copies.json ------------------------------------------------------------------------------
def _file(rd):
    return Path(rd) / "copies.json"


def load(rd):
    try:
        return json.loads(_file(rd).read_text())
    except Exception:
        return {}


def _save(rd, d):
    f = _file(rd); tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(d, indent=1)); os.replace(tmp, f)


def mine(reg, uid):
    for label, c in reg.items():
        if c["uid"] == uid:
            return label, c
    return None, None


def create(rd, pc, root_path, root_label, uid, pen):
    """W1. Returns (label, record, created). One open copy per person."""
    with LOCK:
        reg = load(rd)
        label, c = mine(reg, uid)
        if c and Path(c["dir"]).is_dir():
            return label, c, False
        if c:
            reg.pop(label)
        if len(reg) >= pc["max"]:
            raise Refused("There are too many copies open for now. Try again later.", 503)
        cid = secrets.token_hex(3)
        label = "Copy by " + pen
        if label in reg:
            label += " " + cid
        branch = f"copy/{slug(pen)}/{cid}"
        wdir = Path(pc["dir"]) / cid
        Path(pc["dir"]).mkdir(parents=True, exist_ok=True)
        base = _git(root_path, "rev-parse", "HEAD").stdout.strip()
        _git(root_path, "worktree", "add", "-q", "-b", branch, str(wdir), base)
        ident = {"GIT_AUTHOR_NAME": pen, "GIT_AUTHOR_EMAIL": f"{slug(pen)}@editor.osos.local", "GIT_COMMITTER_NAME": "OSOS editor", "GIT_COMMITTER_EMAIL": "editor@osos.local"}
        for f in _git(wdir, "ls-files", "*.md").stdout.splitlines():   # the copy starts without other people's comments and suggestions
            p = wdir / f; t = p.read_text("utf-8"); s = review.strip(t)
            if s != t:
                p.write_text(s, "utf-8")
        _git(wdir, "add", "-A")
        _git(wdir, "commit", "-q", "--allow-empty", "-m", "Your copy starts here\n\nChange: copy\nMade-by: person", env=ident)
        c = {"id": cid, "uid": uid, "pen": pen, "root": root_label, "root_path": str(root_path), "dir": str(wdir), "branch": branch, "base": base,
             "start": _git(wdir, "rev-parse", "HEAD").stdout.strip(), "created": review.now(), "change": None}
        reg[label] = c
        _save(rd, reg)
        return label, c, True


def discard(rd, label):
    """"Throw my copy away": the working folder, the branch and its threads. The main text and other copies are not touched."""
    with LOCK:
        reg = load(rd); c = reg.pop(label, None)
        if not c:
            return False
        r = _git(c["root_path"], "worktree", "remove", "--force", c["dir"], check=False)
        shutil.rmtree(c["dir"], ignore_errors=True)
        _git(c["root_path"], "worktree", "prune", check=False)
        _git(c["root_path"], "branch", "-D", c["branch"], check=False)
        shutil.rmtree(Path(rd) / "threads" / label, ignore_errors=True)
        _save(rd, reg)
        return True


def discard_uids(rd, uids):
    reg = load(rd)
    return sum(discard(rd, l) for l, c in list(reg.items()) if c["uid"] in uids)


def wipe(rd):
    """Daily reset of the practice room: every copy goes (the repository is made again by sandbox.reset)."""
    with LOCK:
        reg = load(rd)
        for label, c in reg.items():
            shutil.rmtree(c["dir"], ignore_errors=True)
            shutil.rmtree(Path(rd) / "threads" / label, ignore_errors=True)
        _save(rd, {})
        return len(reg)


# ---- paragraphs ------------------------------------------------------------------------------------------------------------------
def blocks(text):
    """(blocks, separators): text == the two interleaved, exactly"""
    parts = SEP.split(text)
    return parts[0::2], parts[1::2]


def join(bl, seps):
    out = []
    for i, b in enumerate(bl):
        out.append(b)
        if i < len(seps): out.append(seps[i])
    return "".join(out)


def norm(b):
    return " ".join(review.strip(b).split())


def show(rd_or_root, rev, rel):
    r = _git(rd_or_root, "show", f"{rev}:{rel}", check=False)
    return r.stdout if r.returncode == 0 else ""


def md_changed(wdir, base, head):
    return [f for f in _git(wdir, "diff", "--name-only", "--no-renames", base, head, "--", "*.md").stdout.splitlines() if f]


def units(base_clean, head_clean, plain):
    """The changed paragraphs of a copy against its base, in paper words: [{n, kind, before, after, bi, cj}] (n starts at 1)."""
    B, _ = blocks(base_clean); C, _ = blocks(head_clean)
    nb, nc = [norm(x) for x in B], [norm(x) for x in C]
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, nb, nc, autojunk=False).get_opcodes():
        if op == "equal": continue
        for k in range(max(i2 - i1, j2 - j1)):
            bi = i1 + k if i1 + k < i2 else None
            cj = j1 + k if j1 + k < j2 else None
            out.append({"kind": "sub" if bi is not None and cj is not None else "add" if cj is not None else "del", "bi": bi, "cj": cj,
                        "before": plain(B[bi]) if bi is not None else "", "after": plain(C[cj]) if cj is not None else ""})
    for n, u in enumerate(out, 1):
        u["n"] = n
    return out


def _marks(kind, old, new, sid):
    return {"sub": "{~~%s~>%s~~}", "add": "{++%s++}", "del": "{--%s--}"}[kind] % ((old, new) if kind == "sub" else (new,) if kind == "add" else (old,)) + "{>>%s<<}" % sid


def plan(base_clean, head_clean, main_raw, plain, new_id=None):
    """The marked text of the practice document and the suggestions, from the pinned head.
    Returns (new_main_text, items); an item: {n, id, kind, old, new, conflict, theirs, mine}. A paragraph that both the copy and the main text
    changed is a conflict: the mark offers the copy's words in place of the main text's, and the item keeps both wordings."""
    new_id = new_id or (lambda: "s" + secrets.token_hex(3))
    B, _ = blocks(base_clean); C, _ = blocks(head_clean); M, seps = blocks(main_raw)
    nb, nm = [norm(x) for x in B], [norm(x) for x in M]
    where = {}   # B index -> (M index, same text?)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, nb, nm, autojunk=False).get_opcodes():
        if op == "equal":
            for k in range(i2 - i1): where[i1 + k] = (j1 + k, True)
        elif op == "replace" and i2 - i1 == j2 - j1:
            for k in range(i2 - i1): where[i1 + k] = (j1 + k, False)
    repl, after, items = {}, {}, []
    anchor_of = lambda bi: where[bi][0] if bi is not None and bi in where else None
    for u in units(base_clean, head_clean, plain):
        bi, cj = u["bi"], u["cj"]
        mi, same = where.get(bi, (None, False)) if bi is not None else (None, False)
        if cj is not None and bi is not None and mi is not None and not same and norm(M[mi]) == norm(C[cj]):
            continue   # both sides made the same change: nothing to decide
        if bi is not None and mi is not None and repl.get(mi) is not None:
            continue
        if bi is None:   # an added paragraph goes after the main text's counterpart of the paragraph before it
            mi = None
            prev = [anchor_of(x) for x in range(min(len(B) - 1, _prev_b(base_clean, head_clean, cj)), -1, -1) if x in where]
            at = prev[0] if prev else -1
            sid = new_id(); after.setdefault(at, []).append("{++%s++}{>>%s<<}" % (C[cj].rstrip(), sid))
            items.append({**u, "id": sid, "old": "", "new": u["after"], "conflict": False})
            continue
        if cj is None:   # a deleted paragraph
            if mi is None:
                continue   # the main text dropped it already
            if review.RE.search(M[mi]):
                continue   # holds other people's marks: nothing can wrap it (a limit of this slice)
            core = M[mi].rstrip(); sid = new_id()
            repl[mi] = "{--%s--}{>>%s<<}" % (core, sid) + M[mi][len(core):]
            items.append({**u, "id": sid, "old": plain(M[mi]), "new": "", "conflict": not same, "theirs": plain(M[mi]) if not same else None, "mine": "" if not same else None})
            continue
        if mi is None:   # the main text dropped or rewrote it beyond recognition: offered as an added paragraph
            sid = new_id(); at = max([v[0] for k, v in where.items() if k < bi] or [-1])
            after.setdefault(at, []).append("{++%s++}{>>%s<<}" % (C[cj].rstrip(), sid))
            items.append({**u, "id": sid, "old": "", "new": u["after"], "conflict": True, "theirs": "", "mine": u["after"]})
            continue
        if review.RE.search(M[mi]):   # the main text's paragraph holds other people's marks: a mark cannot sit inside a mark, so the copy's words are offered as an added paragraph beside it
            sid = new_id(); after.setdefault(mi, []).append("{++%s++}{>>%s<<}" % (C[cj].rstrip(), sid))
            items.append({**u, "id": sid, "old": "", "new": u["after"], "conflict": True, "theirs": plain(M[mi]), "mine": u["after"]})
            continue
        core = M[mi].rstrip(); sid = new_id()
        repl[mi] = "{~~%s~>%s~~}{>>%s<<}" % (core, C[cj].rstrip(), sid) + M[mi][len(core):]
        items.append({**u, "id": sid, "old": plain(M[mi]), "new": u["after"], "conflict": not same, "theirs": plain(M[mi]) if not same else None, "mine": u["after"] if not same else None})
    out = ["\n\n".join(after[-1]) + "\n\n"] if -1 in after else []
    for i, b in enumerate(M):
        out.append(repl.get(i, b))
        sep = seps[i] if i < len(seps) else ""
        if after.get(i):
            out.append("\n\n" + "\n\n".join(after[i]) + (sep or "\n"))
        else:
            out.append(sep)
    text = "".join(out)
    return text, items


def _prev_b(base_clean, head_clean, cj):
    """index in the base of the paragraph that comes before head paragraph cj (the nearest equal one), or -1"""
    B, _ = blocks(base_clean); C, _ = blocks(head_clean)
    nb, nc = [norm(x) for x in B], [norm(x) for x in C]
    best = -1
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, nb, nc, autojunk=False).get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                if j1 + k < cj: best = i1 + k
    return best


def unmark(text, ids):
    """The text with the given suggestions taken back (declined, with their marks removed): what the main text was before they were offered."""
    out, pos = [], 0
    for m in review.RE.finditer(text):
        if m.group(5) is not None or m.group(7) is not None:
            continue
        nxt = review.ID_MARK.match(text, m.end())
        if not nxt or nxt.group(1) not in ids:
            continue
        out.append(text[pos:m.start()])
        rep = m.group(2) if m.group(2) is not None else m.group(3) if m.group(3) is not None else ""
        out.append(rep)
        pos = nxt.end()
        if not rep:   # an added paragraph leaves no gap behind
            gap = SEP.match(text, pos)
            if gap: pos = gap.end()
    out.append(text[pos:])
    return "".join(out)


# ---- the form, W2 ---------------------------------------------------------------------------------------------------------------
def one_line(s, n):
    return " ".join(str(s or "").split())[:n]


def check_form(d, n_units, warn):
    """Validate the "Send for review" form. `warn(text)` is the privacy check (handles, word list); every field goes through it.
    Returns the clean fields or raises Refused. Two things are required: what changed (one line), and per claim its sentence with evidence or the honest "needs evidence"."""
    summary = one_line(d.get("summary"), 300)
    if not summary:
        raise Refused("Say in one line what you changed.")
    wording = bool(d.get("wording_only"))
    claims = []
    for c in d.get("claims") or []:
        st = one_line(c.get("statement"), 300)
        if not st:
            raise Refused("Each claim needs a sentence. Remove the empty claim or write it.")
        ev = c.get("evidence")
        if ev not in EVIDENCE:
            raise Refused("Say for each claim: a source or a link, a result in this paper, or that it still needs evidence.")
        src, url, settle = one_line(c.get("source"), 300), one_line(c.get("source_url"), 300), one_line(c.get("settle"), 300)
        if ev == "source" and not (src or url):
            raise Refused('A claim with a source needs the source or a link. If you have none, choose "It still needs evidence".')
        if ev == "result" and not src:
            raise Refused('Say which result of this paper the claim rests on, or choose "It still needs evidence".')
        if url and not re.match(r"https?://[^\s]+$", url):
            raise Refused("A link must start with http:// or https://.")
        sup = [int(x) for x in (c.get("paragraphs") or []) if str(x).isdigit() and 1 <= int(x) <= n_units]
        claims.append({"statement": st, "evidence": ev, "source": src if ev != "needs" else "", "source_url": url if ev == "source" else "", "settle": settle if ev == "needs" else "",
                       "paragraphs": sorted(set(sup)) or list(range(1, n_units + 1))})
    if wording and claims:
        raise Refused('You ticked "Only wording": remove the claims, or untick it.')
    if not wording and not claims:
        raise Refused('Add a claim, or tick "Only wording: no new claim".')
    affects = [a for a in (d.get("affects") or []) if a in AFFECTS]
    for t in [summary] + [x for c in claims for x in (c["statement"], c["source"], c["source_url"], c["settle"])]:
        if t and warn(t):
            raise Refused("This looks like it holds a handle, a link to an account, or a word from the private list. Take it out and send again.", 422)
    return {"summary": summary, "claims": claims, "affects": affects, "wording_only": wording, "ai": bool(d.get("ai"))}


def claim_state(claim, sugg):
    """accepted: every paragraph it supports was accepted; not accepted: one of them was declined (or taken back); open: otherwise.
    A wording-only change has no claims. A claim that supports no paragraph can never be accepted."""
    sts = [sugg[s]["status"] for s in claim.get("supports", []) if s in sugg]
    if not sts:
        return "open"
    if any(x in ("rejected", "withdrawn") for x in sts):
        return "not accepted"
    return "accepted" if all(x == "accepted" for x in sts) else "open"


def refresh(th, cid):
    """After a decision: the state of each claim and of the request. Works on the dict of threads of the document, in place."""
    t = th.get(cid)
    if not t or t.get("kind") != "change":
        return
    sugg = {s: th[s] for s in t.get("suggestions", []) if s in th}
    for c in t.get("claims", []):
        c["state"] = claim_state(c, sugg)
    sts = [x["status"] for x in sugg.values()]
    t["status"] = "open" if not sts or any(x == "open" for x in sts) else "decided"


def records(t):
    """What an accepted claim becomes later (slice 4 does the writing): a `claim` record when it has a source or a result, a `proof-needed` check when it
    needs evidence. Only claims of ACCEPTED paragraphs are listed; a declined paragraph leaves nothing behind."""
    out = []
    for c in t.get("claims", []):
        if c.get("state") != "accepted":
            continue
        if c["evidence"] == "needs":
            out.append({"check": {"kind": "proof-needed", "text": c["statement"], "settle": c.get("settle") or "", "state": "open"}})
        else:
            out.append({"claim": {"statement": c["statement"], "source": c.get("source") or "", "source_url": c.get("source_url") or "",
                                  "note": "a change request of " + t.get("author", "a proposer")}})
    return out
