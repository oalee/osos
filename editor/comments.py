"""Paragraph review in the editor's private per-document Git tree."""
from collections import Counter
from difflib import SequenceMatcher
import hashlib
import json
import re
import secrets

import auth
import contributions
import features
import mentions
import proposals
import review


def paragraphs(markdown):
    """Match tools/papers.manuscript's restricted Markdown and numbering."""
    section, n = "intro", 0
    body = review.strip(markdown).split("\n---\n", 1)[-1]
    result = []
    for block in body.strip().split("\n\n"):
        if block.startswith("## "):
            title = block[3:]
            number = re.match(r"(\d+)\.", title)
            section = number[1] if number else re.sub("[^a-z0-9]+", "-", title.lower().split(". ")[0]).strip("-") or "section"
            n = 0
            continue
        if (block.startswith(("# ", "### ", "```", "|", "> ")) or re.match(r"\[\d+\] .+", block, re.S)
                or all(re.match(r"([-*]|\d+\.) ", line) for line in block.split("\n"))):
            continue
        n += 1
        text = " ".join(block.split())
        if text:
            anchor = f"p-{section}-{n}"
            digest = hashlib.sha256(text.encode()).hexdigest()[:20]
            result.append(dict(anchor=anchor, id=f"{anchor}-{digest}", text=text))
    return result


def locate(thread, rows):
    """Keep the original selector forever. A split belongs to its first fragment."""
    quote = thread["quote"]
    for row in rows:
        if row["id"] == thread["paragraph"] and quote in row["text"]:
            return row["anchor"], "exact"
    # A moved paragraph may contain a phrase also found elsewhere.
    fingerprint = thread["paragraph"].rsplit("-", 1)[1]
    moved = [r for r in rows if r["id"].endswith("-" + fingerprint) and quote in r["text"]]
    if len(moved) == 1:
        return moved[0]["anchor"], "exact"
    full = " ".join(row["text"] for row in rows)
    pos = full.find(quote)
    if pos >= 0:
        if full.find(quote, pos + 1) >= 0:
            return None, "lost"
        for row in rows:
            if pos < len(row["text"]):
                return row["anchor"], "exact"
            pos -= len(row["text"]) + 1

    # Compare against a local window so a merge doesn't dilute a short quote.
    # Require a clear winner. A recycled paragraph number alone proves nothing.
    q = quote.casefold()
    scores = []
    if len(q) >= 10:
        for i, row in enumerate(rows):
            original = row["text"].casefold()
            text = original
            if i + 1 < len(rows):
                text += " " + rows[i + 1]["text"].casefold()[:len(q)]
            matcher = SequenceMatcher(None, q, text)
            match = matcher.find_longest_match(0, len(q), 0, len(text))
            start = max(0, match.b - match.a)
            if match.size < 4 or start >= len(original):
                continue
            window = text[start:start + len(q)]
            score = SequenceMatcher(None, q, window).ratio()
            if start == 0 and len(original) >= .7 * len(q):
                # An edited standalone paragraph can be shorter than its quote.
                score = max(score, SequenceMatcher(None, q, original).ratio())
            scores.append((score, row["anchor"]))
    scores.sort(reverse=True)
    if scores and scores[0][0] >= .75 and (len(scores) == 1 or scores[0][0] - scores[1][0] >= .08):
        return scores[0][1], "fuzzy"
    return None, "lost"


def save(base, path, thread, pen):
    """Caller holds review._LOCK, shared with the existing YAML writer."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rel = str(path.relative_to(base))
    old = path.read_bytes() if path.exists() else None
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(thread, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    try:
        if old is None:
            proposals._git(base, "add", "-N", "--", rel)
        proposals._git(base, "commit", "--only", "-qm", "Paragraph review", "--", rel,
                       env={"GIT_AUTHOR_NAME": pen, "GIT_AUTHOR_EMAIL": "review@osos.local",
                            "GIT_COMMITTER_NAME": "OSOS editor", "GIT_COMMITTER_EMAIL": "editor@osos.local"})
    except Exception:
        if old is None:
            path.unlink()
            proposals._git(base, "rm", "--cached", "--", rel, check=False)
        else:
            path.write_bytes(old)
        raise


def change(store, user, fid, folder, rows, threads, data, error):
    action = data.get("action")
    pen = store.nm(user, fid)
    stamp = dict(author=pen, time=review.now())
    if auth.test_account(user):
        stamp["test_account"] = True
    if features.enabled(store.cfg, "inbox"):
        stamp["uid"] = user["id"]
    if action in ("create", "reply"):
        body = data.get("text")
        if not isinstance(body, str) or not 1 <= len(body.strip()) <= 4000:
            raise error(400, "Check the message length and remove private words or handles.")
        # Check the words even inside an address. The response cannot depend
        # on whether an address resolves to an active participant.
        scan = body
        if action == "reply" and mentions.enabled(store, fid):
            scan = mentions.ADDRESS.sub(lambda match: match[0][1:], body)
        if store.privacy_warn(scan):
            raise error(400, "Check the message length and remove private words or handles.")
        stamp["text"] = body.strip()
    if action == "create":
        row = next((r for r in rows if r["id"] == data.get("paragraph")), None)
        if not row:
            raise error(409, "The paragraph changed. Refresh and check your quote.")
        quote = data.get("quote", row["text"])
        kind = data.get("kind", "question")
        if (not isinstance(quote, str) or not quote.strip() or
                (quote not in row["text"] and quote not in store.plain(row["text"]))):
            raise error(400, "Quote words from this paragraph.")
        if kind not in ("comment", "question", "error", "claim", "idea"):
            raise error(400, "Unknown comment type")
        thread = dict(stamp, id=secrets.token_hex(12), paragraph=row["id"], quote=quote,
                      kind=kind, replies=[], state="open")
        thread["uid"] = user["id"]
        threads.append(thread)
    else:
        thread = next((t for t in threads if t["id"] == data.get("thread")), None)
        if not thread:
            raise error(404, "Unknown thread")
        if action == "reply" and thread["state"] == "open":
            stamp.update(mentions.address(store, user, fid, stamp["text"]))
            thread["replies"].append(stamp)
        elif action in ("resolve", "reopen"):
            author = features.identity(user).role(fid.partition("/")[0]) == "author"
            # Older threads without a stored opener remain author-only.
            if not author and (action != "resolve" or thread.get("uid") != user["id"]):
                raise error(403, "You cannot change this thread's review state.")
            if thread["state"] != ("open" if action == "resolve" else "resolved"):
                raise error(409, "Check the thread and try again.")
            thread.update(state="resolved" if action == "resolve" else "open", decision=stamp)
        else:
            raise error(409, "Check the thread and try again.")
    save(store.threads.base, folder / (thread["id"] + ".json"), thread, pen)
    if features.enabled(store.cfg, "inbox"):
        import inbox
        inbox.record(store, fid, [inbox.paragraph(thread)])


def request(store, user, data, write, error):
    if not store.paragraph_comments or not store.proposals:
        raise error(404, "Paragraph comments are off")
    if not invited(user) or features.identity(user).ai:
        raise error(403, "Invitation required")
    if not isinstance(data, dict):
        raise error(400, "Expected a comment")
    if write and any(key in data for key in ("uid", "author", "test_account", "ai", "ai_model", "made_by", "reviewed")):
        raise error(400, "Comment identity comes from your account.")
    counts = not write and "paper" in data
    for label, sp in store.proposals["spaces"].items():
        if sp["kind"] not in ("paper", "plain"):
            continue
        fid = label + "/" + sp["doc"]
        if (sp["slug"] == data.get("paper") if counts else fid == data.get("id")):
            break
    else:
        raise error(404, "Unknown paper")
    if hasattr(store, "scoped_user"):
        user = store.scoped_user(user, label)
    shared = eligible(store, user, label)
    if sp["kind"] == "plain" and write and not store.privacy_ready():
        raise error(503, "Privacy check unavailable. Please try again later.")
    member = sp["kind"] == "paper" and contributions.member(user)
    if member and label not in dict(contributions.papers(store, user)):
        raise error(403, "Paper unavailable")
    if shared:
        _, root, source = store.resolve(fid, user)
    elif member:
        root = sp["main"]
        source = root / sp["doc"]
    else:
        raise error(403, "Invitation required")
    if proposals.forbidden(label, root, source, sp["slug"], *sp["docs"], store.projects.get(label)):
        raise error(403, "Paper unavailable")
    held = False
    with store.lock:
        try:
            # Reviewers also post into member discussion. Never copy a quote
            # from an unreleased working draft into that channel.
            rows = paragraphs(proposals.released_text(sp) if member else source.read_text("utf-8"))
        except proposals.Refused as exc:
            raise error(exc.code, exc.msg)
        threads = []
        # Existing invitation-only conversations stay private. New member posts
        # and replies to them pass through the account intake and its limits.
        member_write = member and write and (not shared or data.get("action") == "create"
                        or len(str(data.get("thread"))) == 32)
        if member:
            threads, held = contributions.comments(store, user, label, rows, data, member_write, error)
        if shared:
            base = store.threads.base
            folder = base / fid / "paragraphs"
            if not folder.resolve().is_relative_to(base.resolve()) or not (base / ".git").is_dir():
                raise error(503, "Private review history unavailable")
            with review._LOCK:
                private = [json.loads(p.read_text("utf-8")) for p in sorted(folder.glob("*.json"))]
                if write and not member_write:
                    change(store, user, fid, folder, rows, private, data, error)
                threads.extend(private)
    for thread in threads:
        thread.setdefault("mine", thread.get("uid") == user["id"])
        for post in (thread, *thread["replies"], thread.get("decision", {})):
            post.pop("uid", None)
            post.pop("delivery", None)
        thread["anchor"], thread["match"] = locate(thread, rows)
        if not thread["anchor"]:
            plain = [dict(p, text=store.plain(p["text"])) for p in rows]
            thread["anchor"], thread["match"] = locate(thread, plain)
    if counts:
        return {"counts": Counter(t["anchor"] for t in threads if t["anchor"] and t["state"] == "open")}
    if data.get("discussion"):
        import paper_work
        if shared:
            text = store.document(fid, source)
            threads.extend(t for t in paper_work.inline(store, user, fid, text, rows) if t["kind"] != "change")
        for p in rows:
            p["plain"] = store.plain(p["text"])
    result = dict(paragraphs=rows, threads=sorted(threads, key=lambda t: t["time"]))
    if shared:
        result.update(mentions.picker(store, user, fid))
    if held:
        result["held"] = True
    return result


def invited(user):
    person = features.identity(user)
    return (bool(person.id) and person.id != "local" and not person.ai and not user.get("revoked")
            and not user.get("guest") and not user.get("sandbox"))


def eligible(store, user, label):
    role = features.identity(user).role(label)
    return role in ("author", "maintainer", "reviewer") or (
        role in ("co_writer", "co-writer") and features.enabled(store.cfg, "co_writers"))


def available(store, user):
    if not store.paragraph_comments or not store.proposals or not invited(user):
        return []
    member = contributions.member(user)
    released = [label + "/" + sp["doc"] for label, sp in contributions.papers(store, user)]
    return released + [label + "/" + sp["doc"] for label, sp in store.proposals["spaces"].items()
            if (sp["kind"] == "plain" or (not member and sp["kind"] == "paper")) and eligible(store, user, label) and store.can_open(user, label)
            and not store.hidden_for(user, label, sp["doc"])
            and not proposals.forbidden(label, sp["main"], sp["slug"], *sp["docs"], store.projects.get(label))]
