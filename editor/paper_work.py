"""Private, per-paper navigation and lists. The public route returns only a count."""
from collections import Counter
import re

import comments
import features
import mentions
import proposals
import review


def papers(store):
    if not features.enabled(store.cfg, "issue_lists"):
        return
    for label, sp in (store.proposals or {}).get("spaces", {}).items():
        if sp["kind"] != "paper" or sp.get("wlf_text") or label in store.private | store.blind:
            continue
        if proposals.forbidden(label, sp["main"], sp["main"] / sp["doc"], sp["slug"],
                               *sp["docs"], store.projects.get(label)):
            continue
        yield label, sp, label + "/" + sp["doc"]


def grants(store, user):
    person = features.identity(user)
    if (not person.id or person.id == "local" or person.ai or user.get("guest")
            or user.get("sandbox") or user.get("revoked")):
        return
    for label, sp, fid in papers(store):
        role = person.role(label)
        if role in ("author", "maintainer"):
            mode = "shared"
        elif role in ("co_writer", "co-writer") and features.enabled(store.cfg, "co_writers"):
            mode = "shared"
        elif role == "reviewer":
            mode = "copy"
        else:
            continue
        scoped = store.scoped_user(user.copy(), label) if hasattr(store, "scoped_user") else user
        if not store.can_open(scoped, label) or store.hidden_for(scoped, label, sp["doc"]):
            continue
        if mode == "copy" and store.space_for(scoped, sp["slug"]) != sp:
            continue
        yield fid, sp["slug"], mode, scoped


def available(store, user):
    return {fid: slug for fid, slug, _, _ in grants(store, user)}


def waiting(store, slug, error):
    if not features.enabled(store.cfg, "public_waiting_count"):
        raise error(404, "Not found")
    for _, sp, fid in papers(store):
        if slug == sp["slug"]:
            from proposal_page import published
            # Even a 0 → 1 transition discloses a private submission. Legacy
            # unnumbered changes have no public page and can never contribute.
            if not all(features.enabled(store.cfg, key) for key in ("proposal_pages", "public_copies")):
                return {"waiting": 0}
            with store.lock, review._LOCK:
                threads = store.threads.load(fid)
                return {"waiting": sum(1 for t in threads.values()
                                       if t.get("kind") == "change" and t.get("status") == "open"
                                       and type(t.get("number")) is int and 0 < t["number"] < 10**10
                                       and published(store, sp, t, threads))}
    raise error(404, "Not found")


def resume(store, user, fid, slug):
    """Never include private wording, reasons, addresses or identities on the reader."""
    copy = store.copy_info(user, slug)
    request = None
    if copy and copy["copy"]:
        status = store.copy_status(user, copy["copy"], flush=False)
        new = [r for r in status["changes"] if r["state"] == "new"]
        if new:
            return dict(saved=len(new))
        request = status.get("request")
    if not request:
        threads = store.threads.load(fid)
        latest = max((t for t in threads.values() if t.get("kind") == "change" and t.get("uid") == user["id"]),
                     key=lambda t: t.get("sent_at", t["created"]), default=None)
        if not latest:
            return None
        request = store.request_status(threads, latest)
    rows = [s for row in request["paragraphs"] for s in row.get("sentences", [row])]
    return {key: sum(r["state"] == key for r in rows) for key in ("accepted", "declined", "open")}


def request(store, user, query, error):
    for fid, slug, mode, scoped in grants(store, user):
        if query.get("paper") != slug:
            continue
        _, _, source = store.resolve(fid, scoped)
        if query.get("issues") == "1":
            # An opt-in private panel on the project page. Same grants and
            # combined list as the editor, without IDs, identities or replies.
            import paper_tasks
            text = store.document(fid, source)
            rows = inline(store, scoped, fid, text, comments.paragraphs(text))
            items = paper_tasks.items_for(store, scoped, fid, rows, error)
            return {"issues": [{"kind": t["kind"], "text": t["text"]} for t in items.values()
                               if t["state"] == "open"]}
        if query.get("list") == "1":
            text = store.document(fid, source)
            rows = comments.paragraphs(text)
            threads = inline(store, scoped, fid, text, rows)
            result = dict(paragraphs=rows, threads=threads, **mentions.picker(store, scoped, fid))
            if any(features.enabled(store.cfg, key) for key in ("assignments", "proposal_links")):
                import paper_tasks
                result.update(paper_tasks.listing(store, scoped, fid, threads, error))
            if query.get("suggest") == "1" and features.enabled(store.cfg, "proposal_links"):
                # Match the wording returned by copy_status, including Markdown links.
                for row in rows:
                    row["plain"] = store.plain(row["text"])
            return result
        return dict(mode=mode, resume=resume(store, scoped, fid, slug) if mode == "copy" else None)
    raise error(404, "This paper is unavailable for this account.")


def inline(store, user, fid, text, rows):
    """Map shared marks to saved paragraphs. Missing open marks stay lost."""
    marks = {}
    for block in re.split(r"\n\s*\n", text):
        ids = review.mark_ids(block)
        if ids:
            clean = " ".join(review.strip(block).split())
            hits = [p for p in rows if p["text"] == clean]
            if len(hits) == 1:
                marks.update(dict.fromkeys(ids, hits[0]["anchor"]))
    result = []
    for t in store.thread_list(fid, text):
        if t["status"] == "withdrawn" or t["kind"] not in ("comment", "suggestion"):
            continue
        change = t["kind"] == "suggestion"
        quote = t.get("old_plain") or t.get("quote") or t.get("new_plain") or t.get("new", "")
        anchor = marks.get(t["id"])
        if not anchor and (t["status"] != "open" or t.get("original_author")):
            if t["status"] == "partial":
                quote = t["applied"]
            elif t["status"] == "accepted":
                quote = t.get("new_plain") or t.get("new", "")
            hits = [p for p in rows if quote and quote in store.plain(p["text"])]
            if len(hits) == 1:
                anchor = hits[0]["anchor"]
        messages = [dict(text=m["text"], time=m["t"], author=m["who"]) for m in t["messages"]]
        result.append(dict(id=t["id"], inline=True, kind="change" if change else t["type"],
                           anchor=anchor, quote=quote, author=t["author"], time=t["created"],
                           mine=t["uid"] == store.handle(user["id"]), state=t["status"],
                           text=(t.get("new_plain") or t.get("new") or quote) if change else
                           (messages.pop(0)["text"] if messages else quote), replies=messages))
    return result


def comment_links(store, user, fid, text):
    """Pin only shared editor thread references at submission, before the
    suggestion replaces the paragraph. Never read notes from a private copy."""
    rows = comments.paragraphs(text)
    by_anchor = {p["anchor"]: store.plain(p["text"]) for p in rows}
    counts = Counter(by_anchor.values())
    links = {}
    for item in inline(store, user, fid, text, rows):
        wording = by_anchor.get(item["anchor"])
        if item["kind"] == "comment" and wording and counts[wording] == 1:
            links.setdefault(wording, []).append(item["id"])
    return links
