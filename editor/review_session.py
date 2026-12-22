"""One proposal at a time, using the existing inbox grants and decision lock."""
import hashlib
import json
from datetime import datetime, timedelta, timezone

import features
import proposals
import review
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
        proposals.claim_state(c, change) == "open" for c in proposals.current_claims(change)))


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
    claims = proposals.current_claims(change)
    result = store.request_status(threads, dict(change, claims=claims))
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
    for row, claim in zip(result["claims"], claims):
        if change["status"] == "decided" and row["state"] == "open":
            row["edits"] = [dict(text=p["after"] or p["before"], status=p["state"])
                            for p in result["paragraphs"] if p["id"] in claim.get("supports", [])]
            row["can_assess"] = assessments_enabled(store) and bool(proposals.claim_revision(change, claim))
        row.update({k: claim[k] for k in ("source", "source_url", "settle", "unmapped") if claim.get(k)})
    return result


def assessments_enabled(store):
    config = store.cfg.get("proposals")
    return isinstance(config, dict) and config.get("claim_assessments") is True


def assess(store, user, data, Api):
    """Separate private action. Only a human paper author can assess a pinned claim."""
    import inbox  # inbox imports this module for its queue projection

    fid = data.get("id")
    if not assessments_enabled(store) or not isinstance(fid, str) or not eligible(store, fid):
        raise Api(404, "Not found")
    store.require_decider(user, fid)
    if (not inbox.available(store, user) or dict(inbox.allowed(store, user)).get(fid) != "author"
            or features.identity(user).test):
        raise Api(404, "Not found")
    if set(data) != {"id", "proposal", "review_revision", "claim", "verdict", "reason"}:
        raise Api(400, "Check the assessment.")
    reason = data["reason"]
    if not isinstance(reason, str) or len(reason) > 300 or not any(c.isalnum() for c in reason):
        raise Api(400, "Give a short reason.")
    if not store.privacy_ready() or store.privacy_warn(reason):
        raise Api(422, "Check the reason for private details.")
    _, _, path = store.resolve(fid, user)

    def save(threads):
        change = threads.get(str(data["proposal"]))
        if (not change or change["kind"] != "change" or change["status"] != "decided"
                or change.get("uid") == user["id"]
                or data["review_revision"] != revision(fid, store.document(fid, path), change,
                                                       proposals.parts(threads, change))):
            raise Api(409, "Refresh to review the current text.", stale=True)
        claims = proposals.current_claims(change)
        index = data["claim"]
        if type(index) is not int or not 0 <= index < len(claims):
            raise Api(400, "Choose one claim.")
        claim = claims[index]
        if proposals.claim_state(claim, change) != "open":
            raise Api(409, "This claim was already assessed.")
        landed = [sid for sid in claim.get("supports", []) if threads.get(sid, {}).get("status") == "accepted"]
        assessment = dict(by="person", reviewer=user["id"], at=review.now(),
                          reason=reason.strip(), verdict=data["verdict"], landed=landed,
                          revision=proposals.claim_revision(change, claim))
        state = proposals.claim_state(dict(claim, assessment=assessment), change)
        if state == "open":
            raise Api(400, "Check the evidence verdict.")
        claim.update(assessment=assessment, state=state)

    with store.lock:
        store.threads.update(fid, save, store.nm(user, fid), "Assess evidence for a proposal")
