"""Private, append-only project proposals. AI draft, not reviewed by a person."""
from datetime import date
import difflib
from functools import lru_cache
from html import escape as esc
import json
import os
import re
import time

import yaml

import accounts
import auth
import contributions
import features
import identity
import project_join
from say import record_structure
from tools import board_sync, brand, dead_ends as records

ROUTE = "/account/dead-ends/"
QUERY = re.compile(r"project=([a-z][a-z0-9-]{0,79})(&lang=fa)?")
INVALID = "Check your answers, date and public evidence. Leave out private details."
DENIED = "This action is unavailable."


@lru_cache(maxsize=1)
def projects():
    moved = record_structure.redirects("project")
    return {slug: brand.expand(item["title"]) for slug, item in board_sync.public_projects().items()
            if f"/en/projects/{slug}/" not in moved}


def destination(store, url):
    m = QUERY.fullmatch(url.removeprefix(ROUTE + "?"))
    return (features.enabled(store.cfg, "dead_end_proposals") and url.startswith(ROUTE + "?")
            and m and m[1] in projects() and project_join.allowed_project(store, m[1]))


def checked(store, row, error):
    try:
        records.validate(row)
    except ValueError:
        raise error(422, INVALID) from None
    if (row["date"] > date.today().isoformat() or not store.privacy_ready()
            or store.privacy_warn(json.dumps(row, ensure_ascii=False))):
        raise error(422, INVALID)
    return row


def owner(user, slug):
    return user["roles"].get("project:" + slug) == "author" and not features.identity(user).test


def change(db, store, user, slug, form, error):
    uid = user["id"]
    scope = "dead-end:" + slug
    op = form.get("op")
    if op == "send":
        if form.get("consent") != "yes" or form.get("draft") not in ("ai", "person"):
            raise error(400, INVALID)
        values = {k: form.get(k, "").strip() for k in records.FIELDS}
        row = checked(store, dict(**values, date=form.get("date"), ai_draft=form["draft"] == "ai",
                                  evidence=form.get("evidence", "").strip().splitlines()), error)
        if db.execute("""SELECT 1 FROM intake WHERE project=? AND uid=? AND kind='dead-end'
                          AND state='held'""", (scope, uid)).fetchone():
            raise error(409, "Wait for a decision on your previous record.")
        contributions.admit(db, user, scope, "dead-end", row, error)
        return
    if not owner(user, slug):
        raise error(403, DENIED)
    if op == "patch":
        return release_patch(db, store, slug, error)
    if op not in ("accept", "decline"):
        raise error(400, INVALID)
    ticket = form.get("ticket", "")
    item = db.execute("""SELECT uid,payload FROM intake WHERE project=? AND ticket=?
                         AND kind='dead-end' AND state='held'""", (scope, ticket)).fetchone()
    if not item:
        raise error(409, "Refresh to see the latest decision.")
    if item[0] == uid:
        raise error(403, DENIED)
    if op == "accept":
        sender = project_join.active(db, store, slug, item[0])
        if not sender or features.identity(sender).test:
            raise error(403, DENIED)
        checked(store, json.loads(item[1]), error)
    try:
        reason = project_join.text(store, form.get("reason", ""), 300, error)
    except ValueError:
        raise error(400, INVALID) from None
    db.execute("UPDATE intake SET state=?,actor=?,reason=? WHERE ticket=?",
               ("accepted" if op == "accept" else "declined", uid, reason, ticket))


def release_patch(db, store, slug, error):
    """Apply with git apply. No writes in the service, no private ancestry or decision notes."""
    path = board_sync.project_file(slug, "dead-ends.yml")
    old = path.read_text() if path.exists() else ""
    rows = records.load(slug)
    new = old if rows else ""
    for raw, uid in db.execute("""SELECT payload,uid FROM intake WHERE project=? AND kind='dead-end'
            AND state='accepted' AND actor IS NOT NULL AND uid!=actor ORDER BY created,rowid""",
            ("dead-end:" + slug,)):
        sender = project_join.active(db, store, slug, uid)
        if not sender or features.identity(sender).test:
            continue
        row = checked(store, json.loads(raw), error)
        if row not in rows:
            rows.append(row)
            new += yaml.safe_dump([row], allow_unicode=True, sort_keys=False, width=110)
    if not new or new == old or yaml.safe_load(new) != rows:
        raise error(409, "No new records are ready.")
    name = f"site/projects/{slug}/dead-ends.yml"
    return "".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                        "a/" + name if old else "/dev/null", "b/" + name)).encode()


def screen(store, actor, session, query, form, t, wrap, error):
    post = form is not None
    if (not isinstance(actor, auth.PersonSession) or not contributions.member(actor)
            or os.getenv("OSOS_MADE_BY", "person") != "person"):
        raise error(403, DENIED)
    if post:
        if query not in ("", "lang=fa"):
            raise error(400, INVALID)
        query = "project=" + form.get("project", "") + ("&lang=fa" if query else "")
    url = ROUTE + "?" + query
    if not destination(store, url):
        raise error(404, DENIED)
    slug = QUERY.fullmatch(query)[1]
    with accounts.connect(write=post) as db:
        user = project_join.active(db, store, slug, actor["id"])
        if not user or not db.execute("SELECT 1 FROM sessions WHERE uid=? AND digest=? AND expires>?",
                (actor["id"], identity.digest(session), time.time())).fetchone():
            raise error(403, DENIED)
        if post:
            return change(db, store, user, slug, form, error) or url
        return show(db, user, slug, t, wrap)


def show(db, user, slug, t, wrap):
    lang = t("en", "fa")
    words = records.LABELS[lang]
    project = records.title(slug, projects()[slug], lang)
    head = f'<input type="hidden" name="project" value="{slug}">'
    body = (f'<p><a href="/{lang}/dead-ends/?project={slug}"><bdi>{esc(project)}</bdi></a>'
            f' · {words["draft"]}</p>')
    lead = owner(user, slug)
    states = {"held": t("Waiting for the project owner", "در انتظار بررسی صاحب پروژه"),
              "declined": t("Declined", "رد شد"),
              "accepted": t("Accepted for release", "برای انتشار پذیرفته شد")}
    waiting = False
    ready = lead and db.execute("""SELECT 1 FROM intake WHERE project=? AND kind='dead-end'
                                  AND state='accepted'""", ("dead-end:" + slug,)).fetchone()
    for ticket, uid, state, raw, reason in db.execute("""SELECT ticket,uid,state,payload,reason
            FROM intake WHERE project=? AND kind='dead-end' AND (uid=? OR ?)
            AND state IN ('held','accepted','declined') ORDER BY state='held' DESC,uid=? DESC,created DESC LIMIT 20""",
            ("dead-end:" + slug, user["id"], lead, user["id"])):
        row = json.loads(raw)
        body += f'<h2>{states[state]}</h2>' + records.article(slug, project, row, lang)
        if reason:
            body += f'<p dir="auto">{esc(reason)}</p>'
        if state != "held":
            continue
        if uid == user["id"]:
            waiting = True
        elif lead:
            content = (head + f'<input type="hidden" name="ticket" value="{esc(ticket)}">'
                       + '<label>' + t("Private reason", "دلیل خصوصی")
                       + '<textarea name="reason" dir="auto" required maxlength="300"></textarea></label>'
                       + '<label>' + t("Decision", "تصمیم") + '<select required name="op"><option value=""></option>'
                       + '<option value="accept">' + t("Accept for release", "پذیرش برای انتشار") + '</option>'
                       + '<option value="decline">' + t("Decline", "رد کردن") + '</option></select></label>')
            body += wrap("dead-ends", content, t("Save decision", "ثبت تصمیم"))
    if lead and ready:
        body += wrap("dead-ends", head + '<input type="hidden" name="op" value="patch">',
                     t("Download accepted changes for release", "دریافت تغییرات پذیرفته‌شده برای انتشار"))
    if not waiting:
        fields = head + '<input type="hidden" name="op" value="send">'
        labels = dict(tried=t("What did you try?", "چه چیزی را آزمودید؟"), why=words["why"],
                      happened=words["happened"], rules_out=words["rules_out"],
                      who=t("Who tried it? Use a public name or role.", "چه کسی آزمود؟ نام عمومی یا نقش را بنویسید."))
        for key, label in labels.items():
            fields += (f'<label>{label}<textarea name="{key}" dir="auto" required '
                       f'maxlength="{records.FIELDS[key]}"></textarea></label>')
        fields += ('<label>' + t("Date", "تاریخ") + '<input type="date" name="date" required></label>'
                   + '<label>' + t("Evidence · one public HTTPS link per line, up to five",
                                   "شواهد · در هر خط یک پیوند عمومی امن، حداکثر پنج پیوند")
                   + '<textarea name="evidence" dir="ltr" required maxlength="2510"></textarea></label>'
                   + '<label>' + t("Who drafted the record?", "چه کسی گزارش را نوشت؟")
                   + '<select required name="draft"><option value=""></option><option value="person">'
                   + t("A person", "انسان") + '</option><option value="ai">' + words["draft"] + '</option></select></label>'
                   + '<label><input type="checkbox" required name="consent" value="yes">'
                   + t("All these details can be made public after the project owner accepts and the site is updated.",
                       "همهٔ این اطلاعات پس از پذیرش صاحب پروژه و به‌روزرسانی سایت می‌تواند عمومی شود.") + '</label>')
        body += wrap("dead-ends", fields, t("Send for review", "ارسال برای بررسی"))
    return words["add"], body


def inbox(store, actor):
    with accounts.connect() as db:
        for scope, count in db.execute("""SELECT project,count(*) FROM intake WHERE kind='dead-end'
                AND state='held' AND uid!=? GROUP BY project""", (actor["id"],)):
            slug = scope.removeprefix("dead-end:")
            url = ROUTE + "?project=" + slug
            if destination(store, url):
                user = project_join.active(db, store, slug, actor["id"])
                if user and owner(user, slug):
                    yield url, projects()[slug], count
