"""Public discussion. Intake owns every message, including revisions.

The index assigns reader-facing numbers only on human admission. No private
review thread, queue key or draft is a public address.
"""
import hmac
import json
import re
import time
from urllib.parse import urlencode

import accounts
import comments
import contributions
import features
import for_you
import identity
import proposals
import safety

ROUTE = "/account/discuss/"
KINDS = ("discussion", "discussion-reply", "discussion-edit")
OUTCOMES = ("Answered", "Became a change", "Became a problem", "Set aside")
PAGE = 10
REPLIES = 20
WINDOW = 600


def enabled(store):
    return features.enabled(store.cfg, "proposal_comments") and safety.enabled(store)


def upgrade(db):
    db.execute("""CREATE TABLE IF NOT EXISTS discussion_posts(
        number INTEGER PRIMARY KEY AUTOINCREMENT, ticket TEXT UNIQUE REFERENCES intake,
        url TEXT NOT NULL, root INTEGER, reply_to INTEGER, mention TEXT,
        shown REAL NOT NULL, answer INTEGER, outcome TEXT, explanation TEXT)""")
    db.execute("CREATE INDEX IF NOT EXISTS discussion_page ON discussion_posts(url,root,number)")
    db.execute("CREATE INDEX IF NOT EXISTS discussion_replies ON discussion_posts(root,number)")
    db.execute("CREATE INDEX IF NOT EXISTS discussion_target ON discussion_posts(reply_to)")
    db.execute("CREATE INDEX IF NOT EXISTS discussion_mentions ON discussion_posts(mention)")
    db.execute("""CREATE TABLE IF NOT EXISTS discussion_follows(
        uid TEXT REFERENCES accounts, root INTEGER REFERENCES discussion_posts,
        since REAL NOT NULL, PRIMARY KEY(uid,root))""")


def address(url, **values):
    return ROUTE + "?" + urlencode(dict(on=url, **values))


def catalogue(store, user):
    release = for_you.Release(store, discussion=True)
    papers = {release.papers[sp["slug"]]: (label, sp)
              for label, sp in (contributions.papers(store, user) if user else contributions.spaces(store))
              if sp["slug"] in release.papers}
    return {url: (kind, title, *papers.get(url, ("*", None)))
            for url, (kind, title) in release.targets.items()
            if kind in ("idea", "problem", "question", "project") or url in papers}


def topic(store, user, url, error):
    if not enabled(store):
        raise error(404, "Discussion is closed.")
    try:
        return catalogue(store, user)[url]
    except (KeyError, ValueError, OSError, TypeError):
        raise error(404, "Discussion is unavailable.") from None


def paragraphs(sp, error):
    if not sp:
        return []
    try:
        return comments.paragraphs(proposals.released_text(sp))
    except proposals.Refused:
        raise error(503, "This paper is unavailable.") from None


def words(store, value, limit, error):
    try:
        text = identity.public(value, limit)
    except identity.Refused:
        text = ""
    if not text or not store.privacy_ready() or store.privacy_warn(text):
        raise error(400, "Check the length. Leave out names, handles and private details.")
    return text


def number(value, error):
    if not re.fullmatch("[1-9][0-9]{0,14}", str(value)):
        raise error(400, "Check the discussion link.")
    return int(value)


def lookup(db, url, n, error):
    row = db.execute("""SELECT p.ticket,i.uid,i.state,i.payload,p.root,p.number
        FROM discussion_posts p JOIN intake i USING(ticket)
        JOIN discussion_posts r ON r.number=coalesce(p.root,p.number)
        JOIN intake first ON first.ticket=r.ticket
        WHERE p.url=? AND p.number=? AND i.state IN ('accepted','resolved')
          AND first.state IN ('accepted','resolved')""", (url, number(n, error))).fetchone()
    if not row:
        raise error(409, "Refresh the discussion.")
    return row


def editable(db, ticket, owner, uid, post, error, *, sending):
    if owner != uid or (sending and not 0 <= time.time() - post["since"] < WINDOW):
        raise error(403, "You can edit your own message for ten minutes.")
    if db.execute("SELECT 1 FROM safety_cases WHERE target=?", (ticket,)).fetchone():
        raise error(409, "This message has been reported.")


def admit(store, db, contributor, scope, ticket, kind, post, error):
    """Called only by contributions.decision inside its checked transaction."""
    url = post["url"]
    _, _, label, sp = topic(store, contributor, url, error)
    if scope != label:
        raise error(409, "The discussion changed.")
    if contributor.get("test"):
        raise error(403, "Test messages stay private.")
    words(store, post["text"], 2000, error)
    uid = contributor["id"]
    if kind == "discussion-edit":
        key, owner, _, raw, _, _ = lookup(db, url, post["edit"], error)
        old = json.loads(raw)
        editable(db, key, owner, uid, old, error, sending=False)
        history = old.setdefault("history", [])
        if post["version"] != len(history):
            raise error(409, "The message changed.")
        history.append(dict(text=old["text"], at=old.get("edited", old["since"])))
        old.update(text=post["text"], edited=post["sent"])
        db.execute("UPDATE intake SET payload=? WHERE ticket=?", (json.dumps(old), key))
        return
    root = post.get("root")
    if root:
        _, _, state, _, parent, _ = lookup(db, url, root, error)
        target = lookup(db, url, post["to"], error)
        if state != "accepted" or parent or (target[4] or target[5]) != root:
            raise error(409, "This thread changed.")
    elif sp:
        check_paragraph(post, sp, error)
    mention = None
    if post.get("mention"):
        mention = lookup(db, url, post["mention"], error)[1]
        if not contributions.member(identity.person(db, mention)):
            raise error(409, "Check the person you mentioned.")
    db.execute("""INSERT INTO discussion_posts(ticket,url,root,reply_to,mention,shown)
                  VALUES(?,?,?,?,?,?)""", (ticket, url, root, post.get("to"), mention, time.time()))


def check_paragraph(post, sp, error):
    rows = [r for r in paragraphs(sp, error) if r["anchor"] == post["anchor"]]
    if len(rows) != 1 or identity.digest(rows[0]["text"]) != post["digest"]:
        raise error(409, "The paragraph changed. Check it again.")


def mentioned(db, url, value, error):
    _, uid, _, _, _, n = lookup(db, url, value, error)
    if n not in dict(participants(db, url)):
        raise error(409, "Check the person you mentioned.")
    return uid, n


def submit(store, db, actor, label, sp, data, error):
    uid, op, url = actor["id"], data.get("op"), data["on"]
    now = time.time()
    text = words(store, data.get("text", ""), 2000, error)
    post = dict(url=url, text=text, since=now, sent=now)
    parent = None
    if op == "edit":
        key, owner, _, raw, _, n = lookup(db, url, data.get("post"), error)
        old = json.loads(raw)
        editable(db, key, owner, uid, old, error, sending=True)
        version = len(old.get("history", []))
        if str(version) != data.get("version"):
            raise error(409, "The message changed.")
        post.update(edit=n, version=version)
        parent, kind = key, "discussion-edit"
    elif op == "revise":
        # Replace a waiting ticket, so a stale first-look form cannot
        # approve words the moderator has never seen.
        key, kind, raw, parent = pending(db, uid, url, error, data.get("draft"))
        post = json.loads(raw)
        post.update(text=text, sent=now)
        db.execute("UPDATE intake SET state='superseded' WHERE ticket=?", (key,))
    else:
        if data.get("mention"):
            post["mention"] = mentioned(db, url, data["mention"], error)[1]
        if op == "create":
            kind = "discussion"
            post["kind"] = data.get("kind", "question")
            if post["kind"] not in ("question", "idea", "error", "comment"):
                raise error(400, "Choose a discussion type.")
            if sp:
                post.update(anchor=data.get("at"), digest=data.get("digest"))
                check_paragraph(post, sp, error)
        else:
            kind = "discussion-reply"
            _, _, _, raw, root, n = lookup(db, url, data.get("post"), error)
            root = root or n
            parent, _, state, *_ = lookup(db, url, root, error)
            if state != "accepted":
                raise error(409, "This thread is resolved.")
            post.update(root=root, to=n)
            if data.get("quote"):
                version = len(json.loads(raw).get("history", []))
                if str(version) != data.get("version"):
                    raise error(409, "The quote changed.")
                post["quote_version"] = version
    contributions.admit(db, actor, label, kind, post, error, parent=parent)


def pending(db, uid, url, error, draft=None):
    rows = db.execute("""SELECT ticket,kind,payload,parent FROM intake WHERE uid=? AND state='held'
        AND kind IN ('discussion','discussion-reply') AND created>? AND json_extract(payload,'$.url')=?
        ORDER BY created DESC""", (uid, time.time()-WINDOW, url))
    result = []
    for row in rows:
        post = json.loads(row[2])
        if 0 <= time.time() - post["since"] < WINDOW:
            proof = hmac.digest(identity.ATTEMPT_KEY, row[0].encode(), "sha256").hex()
            if draft == proof:
                return row
            result.append((proof, post["text"]))
    if draft is not None:
        raise error(409, "The edit window closed. Refresh the discussion.")
    return result


def write(store, user, session, data, error):
    url, op = data.get("on", ""), data.get("op")
    with store.lock, accounts.connect(write=True) as db:
        try:
            actor = safety.person(db, user, session)
        except PermissionError:
            raise error(403, "Sign in again.") from None
        import record_merge
        url = record_merge.current_url(db, url)
        data = dict(data, on=url)
        kind, _, label, sp = topic(store, actor, url, error)
        uid = actor["id"]
        if op in ("create", "reply", "edit", "revise"):
            if actor.get("test"):
                raise error(403, "Test messages stay private.")
            if op == "revise" and not data.get("draft"):
                raise error(400, "Refresh the discussion.")
            submit(store, db, actor, label, sp, data, error)
            return address(url, sent=1, **({"at": data["at"]} if sp and op == "create" else {}))
        _, _, _, _, root, n = lookup(db, url, data.get("post"), error)
        key, _, state, _, _, thread = lookup(db, url, root or n, error)
        if op in ("resolve", "reopen", "answer") and actor.get("test"):
            raise error(403, "Test accounts cannot decide.")
        if op == "follow":
            if not features.enabled(store.cfg, "notifications"):
                raise error(404, "Notifications are off.")
            db.execute("INSERT OR IGNORE INTO discussion_follows VALUES(?,?,?)", (uid, thread, time.time()))
        elif op == "unfollow":
            db.execute("DELETE FROM discussion_follows WHERE uid=? AND root=?", (uid, thread))
        elif label not in contributions.moderators(store, actor):
            raise error(403, "Only the author can decide.")
        elif op == "answer" and kind == "question" and root:
            db.execute("UPDATE discussion_posts SET answer=? WHERE number=?", (n, thread))
        elif op == "resolve" and state == "accepted" and data.get("outcome") in OUTCOMES:
            reason = words(store, data.get("reason", ""), 300, error)
            db.execute("UPDATE discussion_posts SET outcome=?,explanation=? WHERE number=?",
                       (data["outcome"], reason, thread))
            db.execute("UPDATE intake SET state='resolved' WHERE ticket=?", (key,))
        elif op == "reopen" and state == "resolved":
            db.execute("UPDATE intake SET state='accepted' WHERE ticket=?", (key,))
        else:
            raise error(409, "Refresh the discussion.")
        if op not in ("follow", "unfollow"):
            db.execute("INSERT INTO moderation_log VALUES(?,?,?,?,?,?)",
                       (time.time(), uid, None, label, op + " " + str(n), data.get("reason", "")[:300]))
        return address(url, thread=thread)


def threads(db, url, anchor, thread, sort, page, uid):
    """One grouped query, with a second bounded query only for an open thread."""
    order = ("marked DESC, i.state='resolved' DESC, participants DESC, "
             if sort == "helpful" else "")
    return db.execute(f"""SELECT p.number,i.uid,a.display_name,a.test,i.payload,i.state,
             p.outcome,p.explanation,f.uid,p.answer,count(child.ticket),
             max(CASE WHEN child.ticket IS NOT NULL AND c.number=p.answer THEN 1 ELSE 0 END) marked,
             count(DISTINCT child.uid) participants
        FROM discussion_posts p JOIN intake i USING(ticket) JOIN accounts a ON a.id=i.uid
        LEFT JOIN discussion_follows f ON f.root=p.number AND f.uid=?
        LEFT JOIN discussion_posts c ON c.root=p.number
        LEFT JOIN intake child ON child.ticket=c.ticket AND child.state='accepted'
        WHERE p.url=? AND p.root IS NULL AND i.state IN ('accepted','resolved')
          AND (? IS NULL OR p.number=?) AND (? IS NULL OR json_extract(i.payload,'$.anchor')=?)
        GROUP BY p.number ORDER BY {order}p.number DESC LIMIT ? OFFSET ?""",
        (uid, url, thread, thread, anchor, anchor, PAGE+1, (page-1)*PAGE)).fetchall()


def replies(db, thread, page):
    return db.execute("""SELECT p.number,i.uid,a.display_name,a.test,i.payload,
             p.reply_to,quoted.payload
        FROM discussion_posts p JOIN intake i USING(ticket) JOIN accounts a ON a.id=i.uid
        JOIN discussion_posts q ON q.number=p.reply_to
        LEFT JOIN intake quoted ON quoted.ticket=q.ticket AND quoted.state IN ('accepted','resolved')
        WHERE p.root=? AND i.state='accepted'
        ORDER BY p.number LIMIT ? OFFSET ?""", (thread, REPLIES+1, (page-1)*REPLIES)).fetchall()


def participants(db, url):
    # A specific visible post addresses its writer, never an account lookup.
    return db.execute("""SELECT max(p.number),a.display_name FROM discussion_posts p
        JOIN intake i USING(ticket) JOIN accounts a ON a.id=i.uid
        JOIN discussion_posts r ON r.number=coalesce(p.root,p.number)
        JOIN intake first ON first.ticket=r.ticket
        WHERE p.url=? AND i.state IN ('accepted','resolved') AND first.state IN ('accepted','resolved')
        AND NOT a.ai AND NOT a.deleted AND NOT a.disabled
        GROUP BY a.display_name HAVING count(DISTINCT i.uid)=1 ORDER BY max(p.number) DESC LIMIT 50""",
        (url,)).fetchall()


def mentioned_names(db, url, posts):
    if not posts:
        return {}
    slots = ",".join("?" for _ in posts)
    return {n: (name, root) for n, name, root in db.execute(f"""
        SELECT p.number,a.display_name,r.number FROM discussion_posts p
        JOIN intake i USING(ticket) JOIN accounts a ON a.id=i.uid
        JOIN discussion_posts r ON r.number=coalesce(p.root,p.number)
        JOIN intake first ON first.ticket=r.ticket
        WHERE p.url=? AND p.number IN ({slots}) AND i.state IN ('accepted','resolved')
          AND first.state IN ('accepted','resolved')""", (url, *posts))}


def events(store, db, user, add):
    if not enabled(store):
        return
    uid = user["id"]
    rows = db.execute("""WITH candidates(number) AS (
        SELECT number FROM discussion_posts WHERE mention=?
        UNION SELECT p.number FROM intake mine JOIN discussion_posts q USING(ticket)
            JOIN discussion_posts p ON p.reply_to=q.number WHERE mine.uid=?
        UNION SELECT p.number FROM discussion_follows f JOIN discussion_posts p ON p.root=f.root
            WHERE f.uid=? AND f.since<=p.shown)
        SELECT p.number,p.url,p.shown,r.number,p.mention,recipient.uid,f.uid
        FROM candidates JOIN discussion_posts p USING(number) JOIN intake i USING(ticket)
        JOIN discussion_posts r ON r.number=coalesce(p.root,p.number)
        JOIN intake first ON first.ticket=r.ticket
        LEFT JOIN discussion_posts target ON target.number=p.reply_to
        LEFT JOIN intake recipient ON recipient.ticket=target.ticket
            AND recipient.state IN ('accepted','resolved')
        LEFT JOIN discussion_follows f ON f.root=r.number AND f.uid=? AND f.since<=p.shown
        WHERE i.state IN ('accepted','resolved') AND first.state IN ('accepted','resolved')
          AND i.uid!=? AND (p.mention=? OR recipient.uid=? OR f.uid IS NOT NULL)""",
        (uid, uid, uid, uid, uid, uid, uid)).fetchall()
    if not rows:
        return
    try:
        targets = catalogue(store, user)
    except (OSError, KeyError, TypeError, ValueError):
        return
    for n, url, at, root, mention, recipient, following in rows:
        if url not in targets:
            continue
        quiet = user.get("quiet", ())
        if uid == mention and "mention" not in quiet:
            kind = "mention"
        elif uid == recipient and "reply" not in quiet:
            kind = "reply"
        elif following:
            kind = "discussion"
        else:
            continue
        add(kind, ["discussion", n], at, address(url, thread=root, focus=n))


def inbox(store, user):
    """One outstanding public reply per thread, independent of follows and alerts."""
    if not enabled(store) or not contributions.member(user) or user.get("test"):
        return []
    uid = user["id"]
    with accounts.connect() as db:
        # A new contribution from me clears earlier replies. Include nested
        # replies on my threads and direct replies to my posts elsewhere.
        rows = db.execute("""WITH mine AS (
                SELECT coalesce(p.root,p.number) AS thread, max(p.number) AS latest
                FROM intake i JOIN discussion_posts p USING(ticket)
                WHERE i.uid=? AND i.state='accepted' GROUP BY coalesce(p.root,p.number))
            SELECT r.url,r.number,max(p.number)
            FROM mine JOIN discussion_posts r ON r.number=mine.thread
            JOIN intake first ON first.ticket=r.ticket AND first.state='accepted'
            JOIN discussion_posts p ON p.root=r.number AND p.number>mine.latest
            JOIN intake child ON child.ticket=p.ticket AND child.state='accepted'
            JOIN discussion_posts q ON q.number=p.reply_to
            JOIN intake target ON target.ticket=q.ticket AND target.state='accepted'
            WHERE child.uid!=? AND (first.uid=? OR target.uid=?)
            GROUP BY r.number ORDER BY max(p.number) DESC""", (uid, uid, uid, uid)).fetchall()
    if not rows:
        return []
    try:
        targets = catalogue(store, user)
    except for_you.UNAVAILABLE:
        return []
    return [(address(url, thread=root, focus=n), targets[url][1])
            for url, root, n in rows if url in targets]
