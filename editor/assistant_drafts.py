"""Private, person-owned drafts. Bearer credentials can only call deposit()."""
from contextlib import contextmanager
from html import escape
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time

import accounts
import auth
import contributions
import decisions
import features
import identity
import proposals
from say import evidence, join_requests, journeys, note_form, notes, receipts, status_page

DAY = 86400
DAILY = contributions.NEW_DAILY
SITE_DAILY = contributions.QUEUE
LIFETIME = 7 * DAY
FIELDS = {
    "error": ("text", "source"),
    "unclear": ("text",),
    "fault": ("text",),
    "wording": ("old", "text"),
    "source": ("text", "source", "location", "relation"),
}


def enabled(store):
    return bool(accounts.DB) and all(features.enabled(store.cfg, key) for key in
        ("assistant_drafts", "journeys", "reader_reports", "inbox", "inbox_decisions"))


def eligible(user):
    return (isinstance(user, auth.PersonSession) and contributions.member(user)
            and status_page.public_text(user.get("name")) and not features.identity(user).test
            and os.getenv("OSOS_MADE_BY", "person") == "person")


def kinds(store):
    settings = notes.settings(None)
    allowed = store.cfg.get("assistant_kinds")
    if (not enabled(store) or not isinstance(allowed, list) or not os.getenv("OSOS_NOTE_PUBLIC")
            or settings.get("journeys") is not True):
        return set()
    return notes.enabled(settings).intersection(allowed, FIELDS)


def scope(store, user, target):
    if (not target.startswith("/en/") or notes.target(target, "en", "") != target
            or proposals.forbidden(target) or target not in store.cfg.get("journey_targets", {})):
        raise PermissionError
    path, _, anchor = target.partition("#")
    if path.startswith("/en/papers/"):
        slug = path.split("/")[3]
        if not anchor or not any(sp["slug"] == slug for _, sp in contributions.papers(store, user)):
            raise PermissionError
    quote = note_form.Reading(path).parts[anchor].strip()
    if not quote:
        raise ValueError
    return quote


@contextmanager
def ledger():
    # BEGIN IMMEDIATE covers the quota check, consumption and receipt claim.
    with journeys.ledger(join_requests.DEFAULT_PENDING) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS assistant_keys(
            ref TEXT PRIMARY KEY, digest TEXT UNIQUE, uid TEXT, model TEXT, target TEXT, created REAL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS assistant_drafts(
            ref TEXT PRIMARY KEY, uid TEXT, model TEXT, target TEXT, kind TEXT,
            body TEXT, created REAL, sent REAL, receipt TEXT UNIQUE)""")
        db.execute("CREATE INDEX IF NOT EXISTS assistant_owner ON assistant_drafts(uid,created)")
        now = time.time()
        db.execute("DELETE FROM assistant_keys WHERE created<=?", (now-LIFETIME,))
        db.execute("DELETE FROM assistant_drafts WHERE created<=? AND (sent IS NULL OR sent<=?)",
                   (now-LIFETIME, now-DAY))
        yield db


def issue(db, store, user, model, target):
    model = join_requests.field(model, 80)
    if not status_page.public_text(model) or not kinds(store):
        raise ValueError
    scope(store, user, target)
    notes.scan(dict(ai_model=model))
    if db.execute("SELECT count(*) FROM assistant_keys WHERE uid=?", (user["id"],)).fetchone()[0] >= 5:
        raise OverflowError
    token = "assistant." + secrets.token_urlsafe(32)
    db.execute("INSERT INTO assistant_keys VALUES(?,?,?,?,?,?)",
               (secrets.token_hex(16), auth.h(token), user["id"], model, target, time.time()))
    return token


def validate(store, user, row, fields):
    kind = row["kind"]
    if kind == "error":
        fields.setdefault("source", "")
    if kind not in kinds(store) or set(fields) != set(FIELDS[kind]):
        raise PermissionError
    quote = scope(store, user, row["target"])
    data = {k: join_requests.field(v.replace("\r\n", "\n"), 2000, k == "text") for k, v in fields.items()}
    _, values = evidence.validate(kind, dict(data, ai="yes", model=row["model"]), quote)
    values.update(credit=user["name"], uid=user["id"], ai=True)
    notes.scan(dict(values, target=row["target"]))
    return quote, values


def deposit(store, token, body):
    if (not enabled(store) or not isinstance(body, dict)
            or not all(isinstance(v, str) for v in body.values())):
        raise PermissionError
    with ledger() as db:
        key = db.execute("SELECT * FROM assistant_keys WHERE digest=?", (auth.h(token),)).fetchone()
        if not key:
            raise PermissionError
        uid = key["uid"]
        with accounts.connect() as people:
            owner = identity.person(people, uid)
            if (not contributions.member(owner) or features.identity(owner).test
                    or not people.execute("SELECT 1 FROM accounts WHERE id=? AND NOT pending AND NOT deleted",
                                          (uid,)).fetchone()):
                raise PermissionError
        now = time.time()
        recent, pending = db.execute("""SELECT count(*) FILTER(WHERE created>?),
            count(body) FROM assistant_drafts WHERE uid=?""", (now-DAY, uid)).fetchone()
        if (recent >= DAILY or pending >= 20
                or db.execute("SELECT count(*) FROM assistant_drafts WHERE created>?",
                              (now-DAY,)).fetchone()[0] >= SITE_DAILY):
            raise OverflowError
        body = body.copy()
        kind = body.pop("kind")
        validate(store, owner, dict(key, kind=kind), body)
        db.execute("INSERT INTO assistant_drafts VALUES(?,?,?,?,?,?,?,NULL,?)",
                   (secrets.token_hex(16), uid, key["model"], key["target"], kind,
                    json.dumps(body), now, receipts.digest(receipts.issue())))


def receive(request, store):
    headers = request.headers
    if not enabled(store):
        return request.send(404, {})
    if ("Cookie" in headers or len(headers.get_all("Authorization", [])) != 1
            or not re.fullmatch(r"Bearer assistant\.[\w-]{43}", headers["Authorization"], re.ASCII)
            or "Transfer-Encoding" in headers or len(headers.get_all("Content-Length", [])) != 1
            or not re.fullmatch(r"[0-9]{1,5}", headers["Content-Length"])
            or not 0 < int(headers["Content-Length"]) <= 32768
            or headers.get_content_type() != "application/json"):
        return request.send(403, {})
    try:
        raw = request.rfile.read(int(headers["Content-Length"]))
        if len(raw) != int(headers["Content-Length"]):
            raise ValueError
        data = json.loads(raw.decode(), object_pairs_hook=join_requests.unique)
        deposit(store, headers["Authorization"][7:], data)
    except OverflowError:
        return request.send(429, {})
    except (ValueError, KeyError, TypeError, RecursionError, OSError, sqlite3.Error):
        return request.send(403, {})
    return request.send(201, {"drafted": True})


def handle(store, session, form):
    if not enabled(store):
        raise PermissionError
    with ledger() as db:
        user = auth.user_for_cookie(session)
        if not eligible(user):
            raise PermissionError
        uid = user["id"]
        op = form.pop("op")
        if op == "issue" and set(form) == {"model", "target"}:
            return issue(db, store, user, **form)
        ref = form.pop("ref")
        if op == "revoke" and not form:
            if not db.execute("DELETE FROM assistant_keys WHERE uid=? AND ref=?", (uid, ref)).rowcount:
                raise PermissionError
            return
        row = db.execute("SELECT * FROM assistant_drafts WHERE uid=? AND ref=? AND body IS NOT NULL",
                         (uid, ref)).fetchone()
        if not row:
            raise PermissionError
        if op == "discard" and not form:
            db.execute("UPDATE assistant_drafts SET body=NULL WHERE ref=?", (ref,))
            return
        now = time.time()
        if op == "send":
            until = int(form.pop("until"))
            proof = form.pop("proof")
            if form.pop("confirm") != "yes" or not now < until <= now + 600:
                raise PermissionError
        elif op == "review":
            until = int(now) + 600
        else:
            raise ValueError
        quote, values = validate(store, user, row, form)
        signature = decisions.sign(store, "assistant", decisions.digest(
            [session, ref, until, row["kind"], row["target"], quote, values]))
        if op == "review":
            return row, quote, user["name"], dict(form, ref=ref, until=str(until), proof=signature)
        if not hmac.compare_digest(signature.encode(), proof.encode()):
            raise PermissionError
        if (db.execute("SELECT count(*) FROM assistant_drafts WHERE uid=? AND sent>?",
                       (uid, now-DAY)).fetchone()[0] >= DAILY
                or db.execute("SELECT count(*) FROM assistant_drafts WHERE sent>?",
                              (now-DAY,)).fetchone()[0] >= SITE_DAILY):
            raise OverflowError
        pending = Path(join_requests.DEFAULT_PENDING)
        # Reconcile a queue append that survived a failed ledger commit.
        key = row["receipt"]
        if not receipts.queue_row(pending, key, False):
            notes.append_private(pending, "en", row["kind"], row["target"], values, receipt_hash=key)
        journeys.claim(db, pending, key, uid, user["name"])
        db.execute("UPDATE assistant_drafts SET body=NULL,sent=? WHERE ref=?", (now, ref))


def hidden(**fields):
    return "".join(f'<input type="hidden" name="{key}" value="{escape(value)}">'
                   for key, value in fields.items())


def describe(row):
    return (f'<bdi>{escape(row["model"])}</bdi> · <bdi>{escape(row["target"])}</bdi>')


def field_labels(t):
    return dict(text=t("Draft text"), source=t("Source"), old=t("Original wording"),
                location=t("Location in the source"), relation=t("How it relates to the claim"))


def panel(store, user, t, form):
    if not enabled(store) or not eligible(user):
        return ""
    body = '<section id="assistants"><h2>' + t("Drafts from my assistant") + '</h2>'
    allowed = kinds(store)
    if allowed:
        body += form("assistant", hidden(op="issue") + '<p>' +
            t("One public page per token. Tokens and private drafts expire after seven days. "
              "You can receive and send up to {limit} drafts each in 24 hours across all tokens.").format(limit=DAILY)
            + '</p><label>' + t("Model name") + '<input required name="model" dir="auto" maxlength="80"></label>'
            + '<label>' + t("Public page path including the paragraph link") +
            '<input required name="target" dir="ltr" maxlength="400" placeholder="/en/…/#p-…"></label>',
            t("Create draft-only token"))
    else:
        body += '<p>' + t("AI-assisted contributions paused") + '</p>'
    labels = field_labels(t)
    with ledger() as db:
        for key in db.execute("SELECT * FROM assistant_keys WHERE uid=? ORDER BY created", (user["id"],)):
            body += form("assistant", hidden(op="revoke", ref=key["ref"]) + describe(key),
                         t("Revoke token"))
        for row in db.execute("""SELECT * FROM assistant_drafts WHERE uid=? AND body IS NOT NULL
                              ORDER BY created""", (user["id"],)):
            body += '<details><summary>' + escape(row["kind"]) + ' · ' + describe(row) + '</summary>'
            data = json.loads(row["body"])
            if row["kind"] in allowed:
                fields = hidden(op="review", ref=row["ref"])
                for key in FIELDS[row["kind"]]:
                    fields += (f'<label>{labels[key]}<textarea name="{key}" dir="auto">'
                               f'{escape(data[key])}</textarea></label>')
                body += form("assistant", fields, t("Review my edited draft"))
            else:
                body += '<p>' + t("AI-assisted contributions paused") + '</p>'
            body += form("assistant", hidden(op="discard", ref=row["ref"]), t("Discard draft")) + '</details>'
    return body + '</section>'


def response(result, t, csrf, suffix, lang):
    if isinstance(result, str):
        title = t("Draft-only token")
        content = ('<p>' + t("Copy this once. Give the assistant only this token. Keep your session private.")
                   + '</p><code dir="ltr">' + escape(result) + '</code>')
    else:
        row, quote, name, fields = result
        title = t("Check this contribution")
        content = ('<p>' + t("AI: {model}, checked by {name}").format(
            model='<bdi>' + escape(row["model"]) + '</bdi>', name='<bdi>' + escape(name) + '</bdi>') +
            '</p><p>' + escape(row["kind"]) + ' · <bdi>' + escape(row["target"]) +
            '</bdi></p><blockquote dir="auto">' + escape(quote) + '</blockquote>')
        for key in FIELDS[row["kind"]]:
            content += f'<bdi>{field_labels(t)[key]}</bdi><pre dir="auto">{escape(fields[key])}</pre>'
        content += (f'<form method="post" action="/account/assistant/{suffix}">'
                    + hidden(op="send", csrf=csrf, **fields)
                    + '<button name="confirm" value="yes">' + t("I have read this and I stand behind it: send")
                    + '</button></form>')
    return (f'<!doctype html><html lang="{lang}" dir="{t("ltr","rtl")}"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{title}</title><link rel="stylesheet" href="/account/style.css">'
            f'<main><h1>{title}</h1>{content}<a href="/account/{suffix}#assistants">' +
            t("Back to my drafts") + '</a></main></html>').encode()
