"""Private reply addressing. The committed message is the delivery record."""
from collections import defaultdict
import re
import secrets
import time
import unicodedata

import accounts
import auth
import features
import identity
import proposals


# Brackets delimit multiword pens. Ordinary emails, URLs and parts of longer
# handles do not address anybody. Never accept a recipient id from a client.
ADDRESS = re.compile(r"(?<!\S)@(?:(draft)?\[([^\[\]\n@]{1,80})\]|([\w-]{1,80}))(?=$|\s|[,!?،؟]|\.(?:\s|$))")


def key(name):
    return unicodedata.normalize("NFKC", " ".join(name.split())).casefold()


def enabled(store, fid, flag="mentions"):
    if not all(features.enabled(store.cfg, flag) for flag in (flag, "inbox")):
        return False
    label, _, doc = fid.partition("/")
    paper = store.review_papers.get(label)
    return bool(paper and doc == paper["doc"] and label not in store.private | store.blind
                and not paper.get("wlf_text") and not proposals.forbidden(
                    fid, paper["slug"], store.projects.get(label), store.roots[label] / doc))


def allowed(store, fid, user):
    person = features.identity(user)
    if (not person.id or person.id == "local" or person.ai or auth.expired(user)
            or (user.get("flags") or {}).get("disabled")
            or any(user.get(k) for k in ("revoked", "disabled", "guest", "sandbox", "local"))):
        return False
    label, _, doc = fid.partition("/")
    role = person.role(label)
    return ((role == "author" or role == "reviewer" and features.enabled(store.cfg, "inbox_invited"))
            and store.can_open(user, label) and not store.hidden_for(user, label, doc))


def people(visible):
    if not accounts.enabled():
        users = auth.load()["users"]
        return [users[uid] for uid in visible if uid in users]
    with accounts.connect() as db:
        return [identity.person(db, uid) for uid in visible if db.execute(
            """SELECT 1 FROM accounts WHERE id=? AND NOT pending AND NOT disabled
               AND NOT deleted AND NOT ai""", (uid,)).fetchone()]


def sources(store, fid):
    import inbox
    yield from store.threads.load(fid).values()
    if store.paragraph_comments:
        yield from inbox.paragraphs(store, fid)


def agents(store, label):
    # Explicit, paper-specific pen names only. No directory of service identities.
    configured = store.cfg.get("mention_agents", {}).get(label, {})
    if configured and accounts.DB:
        with accounts.connect() as db:
            active = {r[0] for r in db.execute("""SELECT id FROM agents WHERE project=?
                AND expires>? AND NOT revoked AND remaining>0""", (label, time.time()))}
        for name, uid in configured.items():
            if uid in active:
                yield name, uid


def directory(store, user, fid, *, flag="mentions"):
    if not enabled(store, fid, flag) or not allowed(store, fid, user):
        return {}
    # Only names already shown on this paper, bound to the same person.
    # No enumeration of accounts, unused invitations or previous pen names.
    visible = set()
    for t in sources(store, fid):
        if t["status"] in ("held", "withdrawn"):
            continue
        visible.add((t.get("uid"), t.get("author")))
        visible.update((m.get("uid"), m.get("who")) for m in t.get("messages", []))
    # The paper owner already knows approved applicants from the private queue.
    # Let them ask for a first review before the reviewer has written a comment.
    label = fid.partition("/")[0]
    if (flag == "review_requests" and features.enabled(store.cfg, "reviewers")
            and features.identity(user).role(label) == "author" and accounts.enabled()):
        import reviewers
        with accounts.connect() as db:
            for uid, in db.execute("""SELECT uid FROM reviewer_applications
                                      WHERE project=? AND state='approved'""", (label,)):
                try:
                    candidate = reviewers.human(db, uid)
                except PermissionError:
                    continue
                if allowed(store, fid, candidate):
                    visible.add((uid, store.nm(candidate, fid)))
    by_name = defaultdict(list)
    for u in people({uid for uid, _ in visible if uid}):
        if u and allowed(store, fid, u) and (flag == "mentions" or features.identity(u).role(fid.partition("/")[0]) == "reviewer"):
            name = store.nm(u, fid)
            if (u["id"], name) in visible:
                by_name[key(name)].append((name, u["id"], False))
    for name, uid in agents(store, fid.partition("/")[0]):
        by_name[key(name)].append((name, uid, True))
    return {k: rows[0] for k, rows in by_name.items() if len(rows) == 1
            and rows[0][1] != user["id"] and re.fullmatch(r"[^\[\]\n@]{1,80}", rows[0][0])}


def picker(store, user, fid):
    if not enabled(store, fid):
        return {}
    options = directory(store, user, fid)
    tests = {u["id"] for u in people({uid for _, uid, draft in options.values() if not draft})
             if u and features.identity(u).test}
    return {"mentions": [dict(name=name, draft=draft, **({"test_account": True} if uid in tests else {}))
                         for name, uid, draft in sorted(options.values())]}


def address(store, user, fid, text):
    if "@" not in text or not enabled(store, fid):
        return {}
    names = directory(store, user, fid)
    recipients, drafts = set(), set()
    for match in ADDRESS.finditer(text):
        row = names.get(key(match[2] or match[3]))
        if row and row[2] == bool(match[1]):
            (drafts if row[2] else recipients).add(row[1])
    if not recipients and not drafts:
        return {}
    return {"delivery": dict(event=secrets.token_hex(16), people=sorted(recipients), drafts=sorted(drafts))}


def draft_requests(store, fid, agent):
    """Private operator projection for one agent. Never give it paper or session access."""
    if not enabled(store, fid) or agent not in dict(agents(store, fid.partition("/")[0])).values():
        return []
    return [dict(kind="draft", event=m["delivery"]["event"], at=m["t"])
            for t in sources(store, fid) if t["status"] == "open"
            for m in t.get("messages", []) if agent in m.get("delivery", {}).get("drafts", [])]
