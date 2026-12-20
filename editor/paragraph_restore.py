"""One historical paragraph as a private, version-pinned change request."""
from collections import Counter
import difflib
import hashlib
import re
import secrets

import comments
import paper_tasks
import proposals
import review


def version(text):
    return hashlib.sha1(text.encode()).hexdigest()


def candidates(store, old, current):
    # Compare complete blocks, keeping raw offsets so only the selected words
    # change. Leave moves, repeated text, splits, markup and metadata alone.
    def split(text):
        body = store.without_metadata(text)
        blocks, gaps = proposals.blocks(body)
        start = len(text) - len(body)
        offsets = []
        for i, block in enumerate(blocks):
            offsets.append(start)
            start += len(block) + (len(gaps[i]) if i < len(gaps) else 0)
        prose = Counter(p["text"] for p in comments.paragraphs(body))
        return [s.rstrip() for s in blocks], offsets, prose

    past, _, old_prose = split(old)
    now, offsets, prose = split(current)
    for op, i, end, j, stop in difflib.SequenceMatcher(None, past, now, autojunk=False).get_opcodes():
        if op != "replace" or end - i != stop - j:
            continue
        for n in range(j, stop):
            before, after = now[n], past[i + n - j]
            a, b = proposals.norm(before), proposals.norm(after)
            if (prose[a] != 1 or old_prose[b] != 1 or a in old_prose or b in prose
                    or review.RE.search(before) or review.RE.search(after)
                    or store.privacy_warn(after)):
                continue
            yield dict(n=n + 1, start=offsets[n], before=before, after=after)


def request(store, user, data, write, error):
    fid, rev = data.get("id"), data.get("rev")
    _, _, path = paper_tasks.require(store, user, fid, "paragraph_restore", error)
    if (not isinstance(rev, str) or not re.fullmatch("[0-9a-f]{40}", rev)
            or not any(c["hash"] == rev for c in store.history(fid, user)["commits"])):
        raise error(404, "Choose a save from this paper’s history.")
    if not store.privacy_ready():
        raise error(503, "Privacy check unavailable.")
    old = store.read(fid, rev, user)["text"]
    with store.lock:
        current = store.document(fid, path)
        base = version(current)
        if write and base != data.get("version"):
            raise error(409, "The paper changed. Review the paragraph again.")
        choices = list(candidates(store, old, current))
        if not write:
            return dict(version=base, paragraphs=[dict(n=p["n"], before=p["before"], after=p["after"])
                                                  for p in choices])
        choice = next((p for p in choices if p["n"] == data.get("n")), None)
        if not choice:
            raise error(409, "This paragraph cannot be matched safely.")
        fixes = data.get("fixes")
        if fixes is not None:
            paper_tasks.lookup(store, user, fid, fixes, error)
        before, after = choice["before"], choice["after"]
        # The save may have edited only a neighbour. Trace the actual author
        # of these words, including earlier accepted suggestions.
        credits = [p for p in store.blame(fid, user, rev)["paragraphs"] if p["plain"] == store.plain(after)]
        if len(credits) != 1:
            raise error(409, "The original credit is ambiguous.")
        credit = credits[0]
        cid, sid = "x" + secrets.token_hex(6), "s" + secrets.token_hex(4)
        stamp = review.now()
        pen = store.nm(user, fid)
        common = dict(uid=user["id"], author=pen, status="open", created=stamp,
                      messages=[], before="", after="", ai=credit["ai"])
        summary = "Restore a paragraph by " + credit["author"] + " from " + credit["date"]

        def add(th):
            if cid in th or sid in th:
                raise error(409, "Try again.")
            th[cid] = dict(common, id=cid, kind="change", type="change", summary=summary, quote="",
                           sent_at=stamp, sent=1, suggestions=[sid], claims=[], affects=[], wording_only=False)
            if fixes:
                th[cid]["fixes"] = fixes
            th[sid] = dict(common, id=sid, kind="suggestion", change=cid, para=choice["n"],
                           key=sid, quote=before, old=before, new=after, solo=True,
                           old_plain=store.plain(before), new_plain=store.plain(after),
                           links_before=proposals.links_of(before), links_after=proposals.links_of(after),
                           account_credit=bool(user.get("account")), original_author=credit["author"],
                           restore=dict(version=base, rev=rev, start=choice["start"]))
        store.threads.update(fid, add, pen, "Proposed restoring a paragraph")
        return {"id": cid, "paragraphs": 1}


def apply(store, text, row, error):
    location = row.get("ai_location") or row["restore"]
    start = location["start"]
    if version(text) != location["version"] or not text.startswith(row["old"], start):
        raise error(409, "The paper changed. Propose the restore again.", stale=True)
    if not store.privacy_ready() or store.privacy_warn(row["new"]):
        raise error(409, "Check the proposed paragraph for private words.")
    return text[:start] + row["new"] + text[start + len(row["old"]):]
