"""A mixed decision is one save against an exact, private proposal preview."""
from difflib import SequenceMatcher
from itertools import zip_longest
import re

import features
import proposals
import review


def eligible(store, fid):
    if not features.enabled(store.cfg, "sentence_review"):
        return False
    label, _, doc = fid.partition("/")
    paper = store.review_papers.get(label)
    return bool(paper and paper["kind"] == "paper" and doc == paper["doc"]
                and not paper.get("wlf_text") and label not in store.private | store.blind
                and not proposals.forbidden(fid, paper["slug"], store.projects.get(label), store.roots[label] / doc))


def split(raw):
    # Keep separators with their sentences, including soft line breaks.
    return re.split(r'(?<=[.!?…])(?=\s+\S)', raw) if raw else []


def plan(row):
    if (row.get("kind") != "suggestion" or not row.get("change") or row["status"] != "open"
            or row.get("solo") or row.get("conflict") or row.get("restore")):
        return
    mark = review.RE.fullmatch(row.get("mark") or "")
    if not mark or mark.group(5) is not None or mark.group(7) is not None:
        return
    old, new = mark.group(2) or mark.group(3) or "", mark.group(1) or mark.group(4) or ""
    for raw, key in ((old, "old_plain"), (new, "new_plain")):
        # Never cut through inline markup, link targets or structured blocks.
        if (" ".join(raw.split()) != row.get(key) or re.search(r'[<>{}\[\]*`$|\\~]|^\s*[:#>]', raw, re.M)):
            return
    left, right = split(old), split(new)
    if max(len(left), len(right)) > 100:
        return
    a, b = [s.strip() for s in left], [s.strip() for s in right]
    pairs = []
    for op, i, j, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "replace" and j - i != l - k:
            return  # ambiguous alignment
        pairs.extend(zip_longest(left[i:j], right[k:l], fillvalue=""))
    if sum(x.strip() != y.strip() for x, y in pairs) >= 2:
        return pairs


def choices(row):
    return [dict(before=x.strip(), after=y.strip()) for x, y in plan(row) or [] if x.strip() != y.strip()]


def decide(text, row, indices, error):
    pairs = plan(row)
    if not pairs or review.ID_MARK.findall(text).count(row["id"]) != 1:
        raise error(409, "Refresh to review the current text.", stale=True)
    count = sum(x.strip() != y.strip() for x, y in pairs)
    if (not isinstance(indices, list) or not 0 < len(indices) < count
            or any(type(i) is not int or not 0 <= i < count for i in indices)
            or len(set(indices)) != len(indices)):
        raise error(400, "Choose some changes to accept and some to decline.")
    applied, decisions = "", []
    for old, new in pairs:
        chosen = old
        if old.strip() != new.strip():
            accept = len(decisions) in indices
            if accept:
                chosen = new
            decisions.append(dict(before=old.strip(), after=new.strip(),
                                  state="accepted" if accept else "declined"))
        if chosen:
            if applied and not chosen[0].isspace():
                applied += " "
            applied += chosen if applied else chosen.lstrip()
    if not applied or applied.strip() in (review.strip(row["mark"]), review.strip(row["mark"], True)):
        raise error(409, "Review the whole paragraph.")
    landed = " ".join(d["after"] for d in decisions if d["state"] == "accepted" and d["after"])
    return applied, dict(sentences=decisions, landed=landed, applied=" ".join(applied.split()))
