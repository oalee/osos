"""One proposal at a time, using the existing inbox grants and decision lock."""
import hashlib
import json
from datetime import datetime, timedelta, timezone

import features
import proposals
import sentence_review
from say import server as say


def eligible(store, fid):
    label, _, doc = fid.partition("/")
    paper = store.review_papers.get(label)
    return (features.enabled(store.cfg, "review_session") and features.enabled(store.cfg, "inbox")
            and paper and paper.get("kind") == "paper" and doc == paper["doc"]
            and not paper.get("wlf_text") and label not in store.private | store.blind
            and not proposals.forbidden(fid, paper["slug"], store.projects.get(label), store.roots[label] / doc))


def outstanding(change):
    return change["status"] == "open" or (change["status"] == "decided" and any(
        c.get("state", "open") == "open" for c in change.get("claims", [])))


def revision(fid, text, change, parts):
    return hashlib.sha256(json.dumps([fid, text, change, parts], sort_keys=True).encode()).hexdigest()


def earlier_proposals(threads, change):
    """Only admitted proposals on this manuscript. A new round is the same proposal."""
    if not change.get("uid") or not change.get("created"):
        return None

    def order(row):
        return datetime.fromisoformat(row["created"]).timestamp(), row.get("number") or 0

    start = order(change)
    return sum(1 for other in threads.values()
               if other["kind"] == "change" and other["id"] != change["id"]
               and other.get("uid") == change["uid"] and other.get("created")
               and other["status"] in ("open", "returned", "decided") and order(other) < start)


def response_target(change):
    # Match the group inbox's UTC calendar and effective (meter-adjusted) promise.
    days = say.answer_days()
    if not days:
        return None
    sent = datetime.fromisoformat(change.get("sent_at") or change["created"]).astimezone(timezone.utc)
    due = sent.date() + timedelta(days=days)
    return dict(days=days, due=due.isoformat(), late=due < datetime.now(timezone.utc).date())


def can_return(store, change, parts):
    return bool(change.get("number") and change["status"] == "open" and change.get("submissions")
                and all(features.enabled(store.cfg, key) for key in ("proposal_pages", "proposal_rounds"))
                and all(part["status"] == "open" for part in parts))


def detail(store, fid, path, threads, change):
    parts = proposals.parts(threads, change)
    if not outstanding(change):
        return {"done": change["status"] == "decided"}
    result = store.request_status(threads, change)
    result.update(previous=earlier_proposals(threads, change), target=response_target(change),
                  can_return=can_return(store, change, parts))
    result["revision"] = revision(fid, store.document(fid, path), change, parts)
    result.update(author=change["author"], test_account=bool(change.get("test_account")), ai=bool(change.get("ai")),
                  number=change.get("number") if features.enabled(store.cfg, "proposal_pages") else None,
                  slug=store.review_papers[fid.partition("/")[0]]["slug"])
    for row, part in zip(result["paragraphs"], parts):
        row.update({k: part[k] for k in ("id", "conflict", "beside", "unplaced", "theirs", "mine",
                                         "links_before", "links_after") if k in part})
        if sentence_review.eligible(store, fid) and (choices := sentence_review.choices(part)):
            row["choices"] = choices
    for row, claim in zip(result["claims"], change["claims"]):
        row.update({k: claim[k] for k in ("source", "source_url", "settle", "unmapped") if claim.get(k)})
    return result
