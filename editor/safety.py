"""Private Safety lane. Mutations run under the editor lock and BEGIN IMMEDIATE."""
from dataclasses import dataclass
import sys
from pathlib import Path
import hmac
import json
import os
import secrets
import time

import auth
import contributions
import copy_publication as pub
import features
import identity
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # repo root, for the say package
from say import receipts  # noqa: E402

REASONS = {
    "names-a-person": "Names a person",
    "could-identify-you": "Could identify you",
    "advertisement": "Advertisement",
    "insult-or-threat": "Insult or threat",
    "off-record": "Off the record",
    "already-said": "Already said",
}
PRIVACY = ("names-a-person", "could-identify-you")
POSTS = ("comment", "reply", "proposal-comment", "discussion", "discussion-reply")


def enabled(store):
    return features.enabled(store.cfg, "moderation")


def upgrade(db):
    db.execute("""CREATE TABLE IF NOT EXISTS safety_roles(
        uid TEXT PRIMARY KEY REFERENCES accounts, issuer TEXT REFERENCES accounts,
        active INTEGER DEFAULT 0)""")
    db.execute("""CREATE TABLE IF NOT EXISTS safety_cases(
        ref TEXT PRIMARY KEY, target TEXT, owner TEXT, project TEXT, kind TEXT,
        original TEXT, revision TEXT, phase TEXT, version INTEGER DEFAULT 1,
        hidden INTEGER DEFAULT 0, outcome TEXT, reason TEXT, appealed INTEGER DEFAULT 0)""")
    db.execute("CREATE INDEX IF NOT EXISTS safety_target ON safety_cases(target,hidden)")
    db.execute("""CREATE TABLE IF NOT EXISTS safety_reports(
        receipt TEXT PRIMARY KEY, ref TEXT REFERENCES safety_cases, reporter TEXT,
        code TEXT, note TEXT, created REAL)""")
    db.execute("CREATE INDEX IF NOT EXISTS safety_group ON safety_reports(ref)")
    db.execute("""CREATE TABLE IF NOT EXISTS safety_history(
        ref TEXT, actor TEXT, action TEXT, reason TEXT, created REAL)""")
    db.execute("CREATE INDEX IF NOT EXISTS safety_record ON safety_history(ref)")


def person(db, user, session):
    if (not isinstance(user, auth.PersonSession) or not contributions.member(user)
            or os.getenv("OSOS_MADE_BY", "person") != "person"):
        raise PermissionError
    uid = user["id"]
    if not db.execute("""SELECT 1 FROM sessions JOIN accounts ON uid=id WHERE digest=?
            AND uid=? AND expires>? AND NOT pending""",
            (identity.digest(session), uid, time.time())).fetchone():
        raise PermissionError
    fresh = identity.person(db, uid)
    if not contributions.member(fresh):
        raise PermissionError
    return auth.PersonSession(fresh)


def admin(user):
    return features.identity(user).role("*") == "author"


def role(db, uid):
    row = db.execute("SELECT active FROM safety_roles WHERE uid=?", (uid,)).fetchone()
    return ("active" if row[0] else "offered") if row else None


def grant(db, user, op, handle):
    uid = user["id"]
    if op == "join":
        if not db.execute("UPDATE safety_roles SET active=1 WHERE uid=? AND active=0", (uid,)).rowcount:
            raise PermissionError
        return
    if not admin(user):
        raise PermissionError
    row = db.execute("SELECT id FROM accounts WHERE handle=?", (handle,)).fetchone()
    if not row or row[0] == uid:
        raise ValueError
    candidate = row[0]
    if op == "revoke":
        db.execute("DELETE FROM safety_roles WHERE uid=?", (candidate,))
    elif (op == "offer" and contributions.member(identity.person(db, candidate))
          and db.execute("""SELECT 1 FROM intake WHERE uid=? AND state IN ('accepted','resolved')
                        AND kind IN ('comment','reply','proposal-comment','proposal')""", (candidate,)).fetchone()):
        db.execute("INSERT OR IGNORE INTO safety_roles(uid,issuer) VALUES(?,?)", (candidate, uid))
    else:
        raise ValueError


def edition_key(c):
    # Reposting the same revision cannot clear a hold. Never use a mutable
    # handle alone, or apply a decision to a different edition.
    return identity.digest(json.dumps([c["kind"], c["root"], c["uid"], c["public_head"]]))


def proof(target):
    # A short-lived form check for the rendered revision, never a public
    # identifier for the private case or Git object.
    return hmac.digest(identity.ATTEMPT_KEY, target.revision.encode(), "sha256").hex()


def blocked(db, c):
    # An emergency rollback of the UI switch must not republish a held copy.
    return (db.execute("SELECT 1 FROM sqlite_master WHERE name='safety_cases'").fetchone()
            and db.execute("SELECT 1 FROM safety_cases WHERE target=? AND hidden",
                           (edition_key(c),)).fetchone())


@dataclass
class Target:
    key: str
    owner: str
    project: str
    kind: str
    original: str
    revision: str
    text: str


def resolve(store, db, user, fields):
    handle = fields.get("handle", "")
    if "post" in fields:
        if not user:
            raise PermissionError
        key = fields["post"]
        if key.startswith("discussion-"):
            import discuss
            error = lambda *_: LookupError()
            n = discuss.number(key.removeprefix("discussion-"), error)
            match = db.execute("SELECT url FROM discussion_posts WHERE number=?", (n,)).fetchone()
            if not match:
                raise LookupError
            url = match[0]
            label = discuss.topic(store, user, url, error)[2]
            ticket, uid, state, raw, root, _ = discuss.lookup(db, url, n, error)
            return Target(ticket, uid, label, "discussion-reply" if root else "discussion",
                          state, identity.digest(raw), discussion_evidence(raw))
        row = db.execute("""SELECT uid,project,kind,state,payload,parent FROM intake WHERE ticket=?
                           AND state IN ('accepted','resolved')""", (key,)).fetchone()
        if not row or row[2] not in ("comment", "reply", "proposal-comment") or row[1] not in dict(contributions.papers(store, user)):
            raise LookupError
        uid, label, kind, state, raw, parent = row
        post = json.loads(raw)
        if kind == "proposal-comment":
            import proposal_page
            sp = store.review_papers[label]
            fid = label + "/" + sp["doc"]
            threads = store.threads.load(fid)
            change = threads.get(post["change"])
            if (not change or change["head"] != post["head"]
                    or not proposal_page.discussion_open(store, user, fid, threads, change)):
                raise LookupError
        elif not store.paragraph_comments or (parent and not db.execute(
                "SELECT 1 FROM intake WHERE ticket=? AND state IN ('accepted','resolved')",
                (parent,)).fetchone()):
            raise LookupError
        return Target(key, uid, label, kind, state, identity.digest(raw), post["text"])
    if not identity.valid_handle(handle):
        raise ValueError
    if "copy" in fields:
        if not features.enabled(store.cfg, "public_copies") or fields.get("type") not in ("copy", "paper"):
            raise LookupError
        sp = pub.space(store, fields["copy"])
        for _, c in pub.visible(store, sp, fields["type"] == "paper"):
            if c["edition"]["handle"] == handle:
                key = edition_key(c)
                return Target(key, c["uid"], sp["label"], "edition", "public", key, handle)
        raise LookupError
    # Do not confirm registration. A handle is never authority to suppress
    # an account or everything its owner has written.
    row = db.execute("SELECT id FROM accounts WHERE handle=? AND NOT deleted", (handle,)).fetchone()
    return Target("account:" + handle, row[0] if row else None, "*", "account", "", "", handle)


def lookup(db, ref):
    cursor = db.execute("SELECT * FROM safety_cases WHERE ref=?", (ref,))
    row = cursor.fetchone()
    if not row:
        raise LookupError
    return dict(zip((col[0] for col in cursor.description), row))


def event(db, ref, actor, action, reason):
    db.execute("INSERT INTO safety_history VALUES(?,?,?,?,?)", (ref, actor, action, reason, time.time()))


def report(store, db, user, fields, client):
    code, note = fields.get("code"), fields.get("note", "").strip()
    if code not in REASONS or len(note) > 300:
        raise ValueError
    uid = user and user["id"]
    if (not identity.throttle(db, "safety:" + (uid or identity.client_key(client)), 3)
            or not identity.throttle(db, "safety:all", 40)
            or db.execute("""SELECT count(*) FROM safety_reports JOIN safety_cases USING(ref)
                              WHERE phase!='closed'""").fetchone()[0] >= contributions.QUEUE):
        raise OverflowError
    target = resolve(store, db, user, fields)
    if target.kind != "account" and (target.owner == uid or fields.get("revision") != proof(target)):
        raise LookupError
    prior = db.execute("""SELECT ref FROM safety_cases WHERE target=? AND phase!='closed'""",
                       (target.key,)).fetchone()
    if prior:
        ref = prior[0]
        if lookup(db, ref)["revision"] != target.revision:
            raise LookupError
        db.execute("UPDATE safety_cases SET version=version+1 WHERE ref=?", (ref,))
    else:
        ref = secrets.token_hex(16)
        db.execute("""INSERT INTO safety_cases(ref,target,owner,project,kind,original,revision,phase)
            VALUES(?,?,?,?,?,?,?,'waiting')""", (ref, target.key, target.owner, target.project,
                                                target.kind, target.original, target.revision))
    receipt = receipts.issue()
    db.execute("INSERT INTO safety_reports VALUES(?,?,?,?,?,?)",
               (receipts.digest(receipt), ref, uid, code, note, time.time()))
    if code in PRIVACY and target.kind != "account":
        visibility(db, lookup(db, ref), True)
        event(db, ref, None, "hold", code)
    return receipt


def visibility(db, case, hide):
    if case["kind"] in POSTS:
        row = db.execute("SELECT state FROM intake WHERE ticket=?", (case["target"],)).fetchone()
        if not row or row[0] not in ("accepted", "resolved", "hidden"):
            raise LookupError
        if hide and row[0] != "hidden":
            db.execute("UPDATE safety_cases SET original=? WHERE ref=?", (row[0], case["ref"]))
            db.execute("UPDATE intake SET state='hidden' WHERE ticket=?", (case["target"],))
        elif not hide and row[0] == "hidden":
            db.execute("UPDATE intake SET state=? WHERE ticket=?", (case["original"], case["target"]))
    db.execute("UPDATE safety_cases SET hidden=? WHERE ref=?", (hide, case["ref"]))


def appeal(db, case, uid, receipt):
    ref = case["ref"]
    if (not uid or uid != case["owner"]) and not db.execute("""SELECT 1 FROM safety_reports
            WHERE ref=? AND (receipt=? OR reporter=?)""", (ref, receipts.digest(receipt), uid)).fetchone():
        raise PermissionError
    if (case["phase"] != "closed" or case["appealed"] or db.execute(
            "SELECT 1 FROM safety_cases WHERE target=? AND rowid>(SELECT rowid FROM safety_cases WHERE ref=?)",
            (case["target"], ref)).fetchone()):
        raise LookupError
    db.execute("UPDATE safety_cases SET phase='appeal',appealed=1,version=version+1 WHERE ref=?", (ref,))
    event(db, ref, uid, "appeal", "")


def discussion_evidence(raw):
    post = json.loads(raw)
    return "\n".join([post["text"], *(v["text"] for v in reversed(post.get("history", [])))])


def evidence(store, db, case):
    """Only the reported public revision or the one member post, never a draft."""
    kind, key, label = case["kind"], case["target"], case["project"]
    if kind == "account":
        return key.partition(":")[2]
    sp = dict(contributions.spaces(store)).get(label)
    if not sp and not kind.startswith("discussion"):
        raise LookupError
    if kind == "edition":
        if not features.enabled(store.cfg, "public_copies"):
            raise LookupError
        for own in (False, True):
            for _, c in pub.visible(store, sp, own, include_hidden=True):
                if edition_key(c) == key:
                    return "\n".join(pub.words(store, pub.read(c, c["public_head"])))
        raise LookupError
    row = db.execute("""SELECT payload FROM intake WHERE ticket=? AND project=? AND uid=?
                     AND kind=? AND state IN ('accepted','resolved','hidden')""",
                     (key, label, case["owner"], kind)).fetchone()
    if not row or identity.digest(row[0]) != case["revision"]:
        raise LookupError
    return discussion_evidence(row[0]) if kind.startswith("discussion") else json.loads(row[0])["text"]


def conflicted(store, db, user, case):
    # Do not ask a reviewer to classify a criticism of their own work.
    label = case["project"]
    if features.identity(user).role(label) == "author":
        return True
    if case["kind"] in ("reply", "discussion-reply"):
        return bool(db.execute("""SELECT 1 FROM intake r JOIN intake p ON p.ticket=r.parent
            WHERE r.ticket=? AND p.uid=?""", (case["target"], user["id"])).fetchone())
    if case["kind"] == "proposal-comment":
        row = db.execute("SELECT json_extract(payload,'$.change') FROM intake WHERE ticket=?",
                         (case["target"],)).fetchone()
        change = store.threads.load(label + "/" + store.review_papers[label]["doc"]).get(row[0])
        return not change or change["uid"] == user["id"]
    return bool(db.execute("""SELECT 1 FROM intake WHERE uid=? AND project=?
                           AND kind='proposal' AND state='accepted'""", (user["id"], label)).fetchone())


def eligible(db, uid, case):
    ref = case["ref"]
    if uid == case["owner"] or db.execute("SELECT 1 FROM safety_reports WHERE ref=? AND reporter=?",
                                          (ref, uid)).fetchone():
        return False
    return case["phase"] not in ("second", "appeal") or not db.execute(
        "SELECT 1 FROM safety_history WHERE ref=? AND actor=?", (ref, uid)).fetchone()


def decide(store, db, user, case, action, reason):
    uid, ref = user["id"], case["ref"]
    if role(db, uid) != "active" or not eligible(db, uid, case):
        raise PermissionError
    if reason not in REASONS:
        raise ValueError
    phase = case["phase"]
    if phase == "closed" and not (case["hidden"] and action == "restore"):
        raise LookupError
    evidence(store, db, case)
    if case["kind"] == "account":
        if action not in ("refer", "keep"):
            raise ValueError
    else:
        if action not in ("hide", "restore" if case["hidden"] else "keep"):
            raise ValueError
        if action == "hide" and conflicted(store, db, user, case):
            if phase != "waiting":
                raise PermissionError
            db.execute("UPDATE safety_cases SET phase='second',reason=?,version=version+1 WHERE ref=?",
                       (reason, ref))
            event(db, ref, uid, "request", reason)
            return
        visibility(db, case, action == "hide")
    db.execute("""UPDATE safety_cases SET phase='closed',version=version+1,outcome=?,reason=? WHERE ref=?""",
               (action, reason, ref))
    event(db, ref, uid, action, reason)


def flagged(store, db, user):
    """Only member notes. Never inspect proposals, private offers or review threads."""
    if not store.privacy_ready():
        return
    spaces = dict(contributions.spaces(store))
    for ticket, uid, label, kind, raw in db.execute("""SELECT ticket,uid,project,kind,payload
            FROM intake WHERE state='held' AND kind IN ('comment','reply','proposal-comment')
            AND uid!=? ORDER BY created""", (user["id"],)):
        if label not in spaces:
            continue
        post = json.loads(raw)
        if post.get("privacy_hit") or post.get("flagged") or store.privacy_warn(post["text"]):
            yield Target(ticket, uid, label, kind, "held", identity.digest(raw), post["text"])


def review_note(store, db, user, fields):
    uid, op, reason = user["id"], fields.get("op"), fields.get("reason")
    if role(db, uid) != "active":
        raise PermissionError
    if reason not in REASONS or op not in ("publish", "return", "decline"):
        raise ValueError
    target = next((v for v in flagged(store, db, user) if v.key == fields["ticket"]
                   and v.revision == fields.get("revision")), None)
    if not target:
        raise LookupError
    if op == "publish":
        contributor = identity.person(db, target.owner)
        if (not contributor or target.project not in dict(contributions.papers(store, contributor))
                or store.privacy_warn(target.text)):
            raise PermissionError
        raw, parent = db.execute("SELECT payload,parent FROM intake WHERE ticket=?", (target.key,)).fetchone()
        contributions.check_discussion(store, db, contributor, target.project, target.kind,
                                       raw, parent, lambda *_: LookupError())
        db.execute("UPDATE self_registered SET admitted=1,removed=0 WHERE uid=?", (target.owner,))
    state = {"publish": "accepted", "decline": "declined", "return": "returned"}[op]
    db.execute("UPDATE intake SET state=?,actor=?,reason=? WHERE ticket=?", (state, uid, reason, target.key))
    event(db, target.key, uid, op, reason)
