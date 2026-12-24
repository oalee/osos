"""Private account notifications projected from current, authorized records."""
from editor_brand import brand
from collections import Counter
from datetime import datetime, timezone
from email.message import EmailMessage
from html import escape
import json
import os
import re
import secrets
import smtplib
import ssl
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import accounts
import advice
import auth
import contributions
import decision as decisions_ui
import features
import identity
import inbox
import mentions
import proposals
import review

ROUTE = "/account/notifications/"
STOP = ROUTE + "unsubscribe/"
KINDS = {
    "accepted": "Your proposal was accepted",
    "declined": "Your proposal was declined",
    "returned": "Changes requested on your proposal",
    "reply": "Someone replied to your comment",
    "proposal": "New proposal on your paper",
    "request": "You were asked to review a proposal",
}
DISCUSSION = {
    "mention": "Someone mentioned you in a discussion",
    "discussion": "New reply in a thread you follow",
}
PERIOD = {"daily": 86400, "weekly": 604800}


def enabled(store, user):
    return (features.enabled(store.cfg, "notifications") and contributions.member(user)
            and not auth.expired(user) and user.get("id") not in (None, "local"))


DOMAIN = re.compile(r"(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}")


def mailbox(address):
    if not isinstance(address, str) or len(address) > 254:
        return False
    local, _, domain = address.partition("@")
    return (len(local) <= 64 and re.fullmatch(r"[a-zA-Z0-9_+-]+(?:\.[a-zA-Z0-9_+-]+)*", local)
            and DOMAIN.fullmatch(domain))


def mail_enabled(store):
    return (features.enabled(store.cfg, "notifications") and features.enabled(store.cfg, "email_digest")
            and identity.EMAIL and bool(os.getenv("OSOS_SMTP_HOST")) and bool(mailbox(os.getenv("OSOS_SMTP_FROM")))
            and bool(DOMAIN.fullmatch(store.cfg.get("public_host") or "")))


def confirmed(user, address):
    # The private account field alone does not establish mailbox ownership.
    try:
        recipients = json.loads(os.getenv("OSOS_DIGEST_RECIPIENTS", "{}"))
    except ValueError:
        return False
    return (not user.get("test") and isinstance(recipients, dict) and bool(address)
            and bool(mailbox(address))
            and recipients.get(user["account"]) == address)


def schema(db):
    # Created only on the first explicit preference or read action.
    db.execute("""CREATE TABLE IF NOT EXISTS notification_settings(
        uid TEXT PRIMARY KEY REFERENCES accounts ON DELETE CASCADE,
        kinds TEXT NOT NULL, cadence TEXT, due REAL, stop_key TEXT UNIQUE)""")
    db.execute("""CREATE TABLE IF NOT EXISTS notification_state(
        uid TEXT REFERENCES accounts ON DELETE CASCADE, event TEXT, opened INTEGER DEFAULT 0,
        mailed INTEGER DEFAULT 0, PRIMARY KEY(uid,event))""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS notification_reset AFTER UPDATE ON accounts
        WHEN NEW.deleted OR NEW.email IS NOT OLD.email BEGIN
        UPDATE notification_settings SET cadence=NULL,due=NULL,stop_key=NULL WHERE uid=NEW.id;
        DELETE FROM notification_settings WHERE uid=NEW.id AND NEW.deleted;
        DELETE FROM notification_state WHERE uid=NEW.id AND NEW.deleted;
        END""")


def initialized(db):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='notification_settings'").fetchone()


def choices(store):
    import discuss
    return KINDS | DISCUSSION if discuss.enabled(store) else KINDS


def settings(db, uid):
    row = initialized(db) and db.execute(
        "SELECT kinds,cadence FROM notification_settings WHERE uid=?", (uid,)).fetchone()
    return (set(json.loads(row[0])), row[1]) if row else (set(KINDS) | set(DISCUSSION), None)


def events(store, user):
    """No copied content. Scope admission and private review separately."""
    if not enabled(store, user):
        return {}
    uid = user["id"]
    copies = dict(contributions.copy_spaces(store, user))
    papers = dict(contributions.papers(store, user))
    # A reviewer may open their own proposal even with the review inbox off.
    docs = dict(inbox.allowed(store, user, notifications=True))
    rows = {}

    def add(kind, key, at, url, detail=""):
        event = inbox.event_key(uid, [kind, key])
        rows[event] = dict(kind=kind, at=at, url=url, detail=detail)

    with accounts.connect() as db:
        kinds, _ = settings(db, uid)
        state = {}
        if initialized(db):
            state = {key: (opened, mailed) for key, opened, mailed in db.execute(
                "SELECT event,opened,mailed FROM notification_state WHERE uid=?", (uid,))}
        admitted = set()
        for ticket, label, status, at in db.execute("""SELECT ticket,project,state,created FROM intake
                WHERE uid=? AND kind='proposal' AND parent IS NULL""", (uid,)):
            if label in copies:
                if status == "declined":
                    add("declined", ticket, at, "/account/inbox/", "First look")
                elif status == "accepted":
                    admitted.add((label, ticket))
        import discuss
        discuss.events(store, db, user, add)
        if store.paragraph_comments:
            for ticket, label, at in db.execute("""SELECT r.ticket,r.project,r.created FROM intake c
                    JOIN intake r ON r.parent=c.ticket AND r.project=c.project
                    WHERE c.uid=? AND r.uid!=? AND c.kind='comment' AND r.kind='reply'
                    AND c.state IN ('accepted','resolved') AND r.state='accepted'""", (uid, uid)):
                if label in papers:
                    add("reply", ticket, at, "/en/papers/" + papers[label]["slug"] + "/")

    labels = {fid.partition("/")[0] for fid in docs} | {label for label, _ in admitted}
    for label in labels:
        paper = store.review_papers.get(label) or copies[label]
        if (paper.get("kind") == "plain" or paper.get("wlf_text") or label in store.private | store.blind
                or label in user.get("blocked_papers", ()) or proposals.forbidden(label, paper["slug"], paper["doc"])):
            continue
        fid = label + "/" + paper["doc"]
        if (paper.get("label") != label or paper.get("kind") != "paper"
                or label in copies and paper["doc"] != copies[label]["doc"]):
            continue
        role = docs.get(fid)
        with store.lock, review._LOCK:
            if role:
                store.resolve(fid, dict(user, role=role))
            threads = store.threads.load(fid)
            paragraphs = (list(inbox.paragraphs(store, fid))
                          if role and label in papers and store.paragraph_comments else [])
        for thread in [*threads.values(), *paragraphs]:
            if thread["status"] in ("held", "withdrawn"):
                continue
            tid = thread["id"]
            if thread["kind"] != "change":
                if role and thread["kind"] in ("paragraph", "comment", "discussion"):
                    for recipient, event in inbox.events(fid, thread):
                        if recipient == uid and event["state"] == "reply":
                            add("reply", [fid, tid, event["position"]], event["at"], "/edit/")
                continue
            own = thread["uid"] == uid
            if not role and not (own and (label, tid) in admitted):
                continue
            url = "/edit/" if role else "/account/inbox/"
            number = thread.get("number")
            if number and features.enabled(store.cfg, "proposal_pages"):
                url = f'/edit/en/papers/{paper["slug"]}/changes/{number}/'
            key = [fid, tid, thread.get("sent", 1)]
            if own:
                for sub in thread.get("submissions", []):
                    if sub.get("returned"):
                        add("returned", [fid, tid, sub["n"]], inbox.stamp(sub["returned"]["at"]), url)
                outcome = proposals.outcome(threads, thread)[0]
                if outcome in ("accepted", "declined", "partial"):
                    at = max((part.get("closed") or thread["created"] for part in proposals.parts(threads, thread)),
                             default=thread["created"])
                    add("accepted" if outcome == "partial" else outcome, key, inbox.stamp(at), url,
                        "partial" if outcome == "partial" else "")
            elif role == "author":
                add("proposal", key, inbox.stamp(thread.get("sent_at") or thread["created"]), url)
            elif (role == "reviewer" and number and advice.enabled(store, fid)
                  and mentions.allowed(store, fid, user) and (ask := advice.pending(thread, uid)) and not ask["ai"]):
                add("request", [fid, tid, ask["event"]], inbox.stamp(ask["at"]), url)
    return {key: dict(row, read=state.get(key, (0, 0))[0], mailed=state.get(key, (0, 0))[1])
            for key, row in rows.items() if row["kind"] in kinds}


def unread(rows):
    return sum(not row["read"] for row in rows.values())


def record(db, uid, keys, column):
    db.executemany(f"""INSERT INTO notification_state(uid,event,{column}) VALUES(?,?,1)
        ON CONFLICT(uid,event) DO UPDATE SET {column}=1""", ((uid, key) for key in keys))


def update(store, user, form):
    if not enabled(store, user):
        raise PermissionError
    uid = user["id"]
    rows = events(store, user)
    with accounts.connect(write=True) as db:
        schema(db)
        if "read" in form:
            key = form["read"]
            if key != "all" and key not in rows:
                raise ValueError
            record(db, uid, rows if key == "all" else [key], "opened")
            return "read"
        if form.get("save") != "yes":
            raise ValueError
        kinds = [k for k in choices(store) if form.get(k) == "yes"]
        cadence = form.get("digest") or None
        account = db.execute("SELECT email FROM accounts WHERE id=? AND NOT disabled AND NOT deleted",
                             (uid,)).fetchone()
        if not account or (cadence and (cadence not in PERIOD or not mail_enabled(store)
                                        or not confirmed(user, account[0]))):
            raise ValueError
        previous = settings(db, uid)[1]
        db.execute("""INSERT INTO notification_settings(uid,kinds) VALUES(?,?)
                      ON CONFLICT(uid) DO UPDATE SET kinds=excluded.kinds""", (uid, json.dumps(kinds)))
        if cadence != previous:
            if cadence and not previous:
                record(db, uid, rows, "mailed")
            db.execute("""UPDATE notification_settings SET cadence=?,due=?,
                stop_key=CASE WHEN ? IS NULL THEN NULL ELSE stop_key END WHERE uid=?""",
                (cadence, time.time()+PERIOD[cadence] if cadence else None, cadence, uid))
    return "saved"


def preferences(store, user, email, t, form):
    with accounts.connect() as db:
        kinds, cadence = settings(db, user["id"])
    content = '<fieldset id="notifications"><legend>' + t("Notification settings") + '</legend>'
    content += '<a href="' + ROUTE + '">' + t("Open notifications") + '</a>'
    content += '<input type="hidden" name="save" value="yes">'
    for key, text in choices(store).items():
        check = " checked" if key in kinds else ""
        content += f'<label><input type="checkbox" name="{key}" value="yes"{check}>{t(text)}</label>'
    if mail_enabled(store) and confirmed(user, email):
        content += '<label>' + t("Email digest of new unread notifications") + '<select name="digest">'
        for key, label in (("", "Off"), ("daily", "Daily"), ("weekly", "Weekly")):
            selected = " selected" if key == cadence else ""
            content += f'<option value="{key}"{selected}>{t(label)}</option>'
        content += '</select></label>'
    elif mail_enabled(store) and email:
        content += '<p>' + t("Digests require a confirmed email address.") + '</p>'
    elif mail_enabled(store):
        content += '<p>' + t("Save a private email above to enable a digest.") + '</p>'
    else:
        content += '<p>' + t("Email digests are off.") + '</p>'
    return form("notifications", content + '</fieldset>', t("Save notification settings"))


def centre(store, user, t, form, result):
    rows = events(store, user)
    count = unread(rows)
    message = {"saved": t("Notification settings saved."), "read": t("Marked as read.")}.get(result, "")
    body = f'<p role="status" tabindex="-1" autofocus>{message} {t("Unread")} · {count}</p>'
    body += '<a href="/account/#notifications">' + t("Notification settings") + '</a>'
    if count:
        body += form("notifications", '<input type="hidden" name="read" value="all">', t("Mark all as read"))
    if not rows:
        return body + '<p>' + t("No notifications yet.") + '</p>'
    body += '<ol class="notices">'
    for key, row in sorted(rows.items(), key=lambda item: -item[1]["at"]):
        when = datetime.fromtimestamp(row["at"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        outcome = "partial" if row["detail"] == "partial" else row["kind"]
        label = t(decisions_ui.SPEC["status"].get(outcome, choices(store)[row["kind"]]))
        if row["detail"] == "First look":
            label += " · " + t("First look")
        status = t("Read") if row["read"] else t("Unread")
        body += f'<li><small>{status} · {when}</small><a href="{escape(row["url"])}">{label}</a>'
        if not row["read"]:
            body += form("notifications", f'<input type="hidden" name="read" value="{key}">', t("Mark as read"))
        body += '</li>'
    return body + '</ol>'


def unsubscribe(value):
    # This capability can only turn mail off. Never confirm account existence.
    if re.fullmatch(r"[a-zA-Z0-9_-]{43}", value):
        with accounts.connect(write=True) as db:
            if initialized(db):
                db.execute("""UPDATE notification_settings SET cadence=NULL,due=NULL,stop_key=NULL
                              WHERE stop_key=?""", (value,))


def smtp(message):
    with smtplib.SMTP_SSL(os.environ["OSOS_SMTP_HOST"], int(os.getenv("OSOS_SMTP_PORT", "465")),
                          timeout=15, context=ssl.create_default_context()) as client:
        if os.getenv("OSOS_SMTP_USER"):
            client.login(os.environ["OSOS_SMTP_USER"], os.environ["OSOS_SMTP_PASSWORD"])
        client.send_message(message)


def deliver(store, uid, now, mailer):
    with accounts.connect() as db:
        person = identity.person(db, uid)
    if not mail_enabled(store) or not person or not enabled(store, person) or person.get("test"):
        return
    rows = events(store, auth.PersonSession(person))
    # Claim the period in a short transaction. No locks across SMTP.
    with accounts.connect(write=True) as db:
        sub = db.execute("""SELECT cadence,email,stop_key,kinds FROM notification_settings
            JOIN accounts ON id=uid WHERE uid=? AND due<=? AND NOT pending AND NOT disabled
            AND NOT deleted AND NOT test AND NOT ai""", (uid, now)).fetchone()
        if not sub or identity.person(db, uid) != person:
            return
        cadence, address, key, kinds = sub
        if not confirmed(person, address):
            return
        key = key or secrets.token_urlsafe(32)
        if not re.fullmatch(r"[a-zA-Z0-9_-]{43}", key) or cadence not in PERIOD:
            return
        allowed = set(json.loads(kinds))
        pending = {k: r["kind"] for k, r in rows.items() if r["kind"] in allowed and not r["url"].startswith("/account/discuss/")}
        for (event,) in db.execute("SELECT event FROM notification_state WHERE uid=? AND (opened OR mailed)", (uid,)):
            pending.pop(event, None)
        due = now + PERIOD[cadence]
        db.execute("UPDATE notification_settings SET due=?,stop_key=? WHERE uid=?", (due, key, uid))
    if not pending:
        return
    origin = "https://" + store.cfg["public_host"]
    stop = origin + STOP + "?key=" + key
    msg = EmailMessage()
    msg["From"] = os.environ["OSOS_SMTP_FROM"]
    msg["To"] = address
    msg["Subject"] = f"{brand.EN} · {cadence} digest"
    msg["List-Unsubscribe"] = f"<{stop}>"
    msg["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
    lines = [f"{KINDS[kind]} · {n}" for kind, n in Counter(pending.values()).items()]
    msg.set_content("\n".join(lines + ["", origin + ROUTE, "", "Unsubscribe", stop]))
    try:
        mailer(msg)
    except Exception:
        with accounts.connect(write=True) as db:
            db.execute("UPDATE notification_settings SET due=? WHERE uid=? AND due=? AND stop_key=?",
                       (now+3600, uid, due, key))
        raise
    with accounts.connect(write=True) as db:
        if db.execute("SELECT 1 FROM notification_settings WHERE uid=? AND stop_key=?", (uid, key)).fetchone():
            record(db, uid, pending, "mailed")


def send_due(store, mailer=smtp):
    if not mail_enabled(store):
        return
    now = time.time()
    with accounts.connect() as db:
        if not initialized(db):
            return
        due = db.execute("SELECT uid FROM notification_settings WHERE due<=?", (now,)).fetchall()
    failures = 0
    for (uid,) in due:
        try:
            deliver(store, uid, now, mailer)
        except Exception:
            failures += 1
    if failures:
        raise RuntimeError("Digest delivery unavailable")


def worker(store):
    while True:
        try:
            send_due(store)
        except Exception:
            print("Notification digest unavailable", flush=True)
        time.sleep(900)
