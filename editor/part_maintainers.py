"""Acceptance of submitted paragraphs by a human reviewer of named paper sections."""
from collections import Counter
import os
import re

import auth
import features
import marks
import proposals
import review


def sections(store, user, fid):
    if (not user or not features.enabled(store.cfg, "part_maintainers")
            or not isinstance(user, auth.PersonSession) or not user.get("account")
            or os.environ.get("OSOS_MADE_BY") != "person" or not isinstance(fid, str)):
        return set()
    label, _, doc = fid.partition("/")
    paper = store.review_papers.get(label)
    person = features.identity(user)
    if (person.ai or person.test or auth.expired(user) or not person.id or user.get("role") != "reviewer"
            or user.get("roles", {}).get(label) != "reviewer"
            or any(user.get(k) for k in ("revoked", "disabled", "guest", "sandbox"))
            or not paper or paper["kind"] != "paper" or paper["doc"] != doc
            or label in store.copies or label in store.blind or label in store.private
            or proposals.forbidden(fid, paper["slug"], store.roots.get(label), store.projects.get(label))
            or not store.can_open(user, label) or store.hidden_for(user, label, doc)):
        return set()
    names = store.cfg.get("part_grants", {}).get(person.id, {}).get(fid, [])
    return {s for s in names if isinstance(s, str) and s.strip()} if isinstance(names, list) else set()


# Only ordinary body paragraphs under unique Markdown headings. A subheading
# starts its own scope. Structural edits and ambiguous locations stay with owners.
HEADING = re.compile(r"^ {0,3}#{1,6}(?:[ \t]+(.*))?$")
BOUNDARY = re.compile(r"^\s*(?:#|=+\s*$|-+\s*$|```|~~~|<|:::|\[.*\]:)", re.M)


def locations(text):
    heading = fence = None
    counts, result = Counter(), {}
    front = text.startswith("---\n")
    for i, line in enumerate(text.splitlines()):
        if front:
            if i and line in ("---", "..."):
                front = False
        elif fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{%d,}\\s*" % len(fence), line):
                fence = None
        elif match := re.match(r"^ {0,3}(`{3,}|~{3,})", line):
            fence = match[1]
        elif match := HEADING.fullmatch(line):
            heading = re.sub(r"[ \t]+#+$", "", match[1] or "").strip()
            counts[heading] += 1
        elif BOUNDARY.match(line):
            heading = None
        elif heading:
            if line.startswith("OSOS-PART-"):
                result[line] = None if line in result else heading
    return result, counts


def eligible(text, threads, user, names):
    if not names or not text:
        return set()
    # Resolve on the clean, pre-accept manuscript. Preserve even deletion
    # and insertion positions with standalone markers while stripping reviews.
    candidates = {}
    hooks = Counter(review.ID_MARK.findall(text))
    blocks, seps = proposals.blocks(text)
    for i, block in enumerate(blocks):
        mark = review.RE.match(block)
        if not mark or mark[5] is not None or mark[7] is not None:
            continue
        hook = review.ID_MARK.fullmatch(block.rstrip(), mark.end())
        if not hook:
            continue
        tid = hook[1]
        t = threads.get(tid, {})
        parent = threads.get(t.get("change"), {})
        if (t.get("kind") != "suggestion" or t.get("status") != "open" or t.get("restore")
                or t.get("mark") != mark[0] or parent.get("kind") != "change"
                or parent.get("status") != "open" or tid not in parent.get("suggestions", ())
                or user["id"] in (t.get("uid"), parent.get("uid"))
                or any(BOUNDARY.search(s or "") for s in mark.groups()[:4])):
            continue
        marker = "OSOS-PART-" + tid
        if marker in text or hooks[tid] != 1:
            continue
        blocks[i] = marker + block[len(block.rstrip()):]
        candidates[tid] = marker
    try:
        positions, counts = locations(marks.clean(proposals.join(blocks, seps)))
    except marks.Conflict:
        return set()
    return {tid for tid, marker in candidates.items()
            if positions.get(marker) in names and counts[positions[marker]] == 1}


def owners(store, fid, text):
    """Show only active section grants, by pen name, on the invited manuscript."""
    import accounts
    import mentions

    if not accounts.enabled() or not features.enabled(store.cfg, "part_maintainers"):
        return {}
    candidates = [uid for uid, grants in store.cfg.get("part_grants", {}).items() if fid in grants]
    if not candidates:
        return {}
    _, counts = locations(review.strip(text))
    result = {}
    for person in mentions.people(candidates):
        if not person:
            continue
        # Apply the same role, paper and revocation checks as the decision path.
        for heading in sections(store, auth.PersonSession(person), fid):
            if counts[heading] == 1:
                result.setdefault(heading, []).append(store.nm(person, fid))
    return result
