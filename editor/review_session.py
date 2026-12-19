"""One proposal at a time, using the existing inbox grants and decision lock."""
import hashlib
import json

import features
import proposals
import sentence_review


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


def detail(store, fid, path, threads, change):
    parts = proposals.parts(threads, change)
    if not outstanding(change):
        return {"done": change["status"] == "decided"}
    result = store.request_status(threads, change)
    result["revision"] = revision(fid, store.document(fid, path), change, parts)
    result.update(author=change["author"], test_account=bool(change.get("test_account")), ai=bool(change.get("ai")), number=change.get("number"),
                  slug=store.review_papers[fid.partition("/")[0]]["slug"])
    for row, part in zip(result["paragraphs"], parts):
        row.update({k: part[k] for k in ("id", "conflict", "beside", "unplaced", "theirs", "mine",
                                         "links_before", "links_after") if k in part})
        if sentence_review.eligible(store, fid) and (choices := sentence_review.choices(part)):
            row["choices"] = choices
    for row, claim in zip(result["claims"], change["claims"]):
        row.update({k: claim[k] for k in ("source", "source_url", "settle", "unmapped") if claim.get(k)})
    return result
