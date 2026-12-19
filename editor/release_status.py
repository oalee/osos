"""Private acceptance ledger. Only exact, pinned manuscript bytes count as released."""
from collections import Counter, defaultdict
import hashlib
import subprocess

import features
import marks
import proposals


def paper(store, fid):
    if not features.enabled(store.cfg, "release_status"):
        return
    label, _, doc = fid.partition("/")
    sp = store.review_papers.get(label)
    if (sp and sp["kind"] == "paper" and doc == sp["doc"] and not sp.get("wlf_text")
            and label not in store.private | store.blind
            and not proposals.forbidden(fid, sp["slug"], store.projects.get(label), store.roots[label] / doc)):
        return sp


def digest(text):
    return hashlib.sha256(marks.clean(text).encode()).hexdigest()


def snapshot(before, after):
    # A later acceptance may supersede this one before release. Track only
    # hashes of changed blocks, including deletions, in the private sidecar.
    def blocks(text):
        return Counter(hashlib.sha256(b.encode()).hexdigest() for b in proposals.blocks(marks.clean(text))[0])

    left, right = blocks(before), blocks(after)
    return dict(before_file=digest(before), accepted_file=digest(after),
                changed_blocks=sorted((left - right).keys() | (right - left).keys()))


def released(sp):
    version = sp.get("released_version")
    if type(version) is not int or version <= 0:
        return None
    ref = f"refs/tags/paper/{sp['slug']}/v{version}:./{sp['doc']}"
    try:
        # Keep line endings and all bytes. No cleaning or working-tree fallback.
        result = subprocess.run(["git", "-C", str(sp["main"]), "show", ref],
                                capture_output=True, timeout=5)
        if not result.returncode:
            return hashlib.sha256(result.stdout).hexdigest()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return None


def listing(sp, threads):
    accepted = [r for r in threads.values() if r["kind"] == "suggestion"
                and r["status"] in ("accepted", "partial") and r.get("change")]
    target = released(sp) if accepted else None
    # Multiple decisions can land in one release. Walk only uninterrupted
    # chains of exact clean-file snapshots ending at the approved artifact.
    previous = defaultdict(list)
    for row in accepted:
        if row.get("accepted_file"):
            previous[row["accepted_file"]].append(row)
    matches, seen, touched = set(), set(), set()
    while target in previous and target not in seen:
        seen.add(target)
        batch = previous[target]
        parents = {r["before_file"] for r in batch}
        changes = {key for r in batch for key in r["changed_blocks"]}
        if not touched.intersection(changes) and (changes or len(seen) == 1):
            matches.add(target)
        if len(parents) != 1 or not changes:
            break
        touched.update(changes)
        target = parents.pop()
    return [dict(number=threads.get(r["change"], {}).get("number"), paragraph=r.get("para"),
                 text=r.get("landed", ""), version=sp.get("released_version")
                 if r.get("accepted_file") in matches else None)
            for r in accepted]
