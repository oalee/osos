"""Project participation. All authority comes from the current accounts transaction."""
import os
from pathlib import Path
import re
import sqlite3
import time

import accounts
import auth
import contributions
import copy_publication
import features
import following
import for_you
import identity
import proposals
from say import join_requests as joins

ROUTE = joins.PROJECT_ROUTE
QUERY = re.compile(r"project=([a-z][a-z0-9-]{0,79})")
MISSING = "This project is unavailable."
STALE = "Someone already acted on this task or request. Open the project again."
INVALID = "Check your answers. Leave out private details, local paths and internal references."
DENIED = "You cannot take this action."
UNAVAILABLE = "Project tasks are temporarily unavailable. Try again later."


def allowed_project(store, slug):
    roots = [label for label, project in store.projects.items() if project == slug]
    return (re.fullmatch(r"[a-z][a-z0-9-]{0,79}", slug)
            and not (set(roots) & (store.blind | store.private))
            and not proposals.forbidden(slug, *roots, *(store.roots.get(k) for k in roots)))


def catalogue(store):
    """The build's allowlist only narrows the current public release."""
    if not features.enabled(store.cfg, "project_join") or not store.cfg.get("project_join_projects"):
        return {}
    directory = Path(store.cfg.get("follow_release_api") or "")
    if not directory.is_absolute():
        return {}
    rows = following.read_release(directory.resolve(strict=True), "projects")["projects"]
    result = {}
    seen = set()
    for row in rows:
        slug = row["slug"]
        if not joins.offered(store.cfg, slug):
            continue
        if slug in seen:
            raise ValueError
        seen.add(slug)
        title = for_you.safe_title(row["title"])
        if (title and following.visible(row) and not row.get("wlf_text")
                and allowed_project(store, slug) and not proposals.forbidden(title)):
            result[slug] = title
    return result


def destination(store, url):
    match = QUERY.fullmatch(url.removeprefix(ROUTE + "?"))
    return bool(url.startswith(ROUTE + "?") and match and joins.offered(store.cfg, match[1]))


def active(db, store, slug, uid):
    person = identity.person(db, uid)
    if not contributions.member(person) or not db.execute(
            "SELECT 1 FROM accounts WHERE id=? AND NOT pending", (uid,)).fetchone():
        return None
    blocked = set(person["blocked_papers"])
    if (blocked & {slug, "project:" + slug, "record:" + slug}
            or any(store.projects.get(label) == slug for label in blocked)):
        return None
    return person


def lead_ids(db, store, slug):
    """Shared with record decisions. Maintaining the record is independent of task rollout."""
    if not allowed_project(store, slug):
        return set()
    return {uid for uid, in db.execute("""SELECT uid FROM roles
            WHERE project=? AND role IN ('maintainer','author')""", ("project:" + slug,))
            if active(db, store, slug, uid)}


def _members(db, store, slug):
    return {uid for uid, in db.execute("SELECT uid FROM project_members WHERE project=?", (slug,))
            if active(db, store, slug, uid)}


def member_ids(db, store, slug):
    """Private WRITE-COLLAB input, including leads. Never grants editor access."""
    try:
        if slug in catalogue(store):
            return lead_ids(db, store, slug) | _members(db, store, slug)
    except (OSError, sqlite3.Error, KeyError, ValueError, TypeError):
        pass
    return set()


def text(store, raw, size, error, *, sentence=False):
    if not store.privacy_ready():
        raise error(503, UNAVAILABLE)
    value = joins.field(raw, size)
    if (not value or copy_publication.INTERNAL.search(value) or re.search(r"[/\\@]|file:", value, re.I)
            or store.privacy_warn(value) or proposals.forbidden(value)):
        raise error(422, INVALID)
    if sentence and len(re.findall(r"[^\W\d_]+", value)) < 2:
        raise error(400, "Give a reason in at least one sentence.")
    return value


def number(raw):
    if not re.fullmatch("[1-9][0-9]{0,17}", raw):
        raise ValueError
    return int(raw)


def is_lead(user, slug):
    return user["roles"].get("project:" + slug) in ("author", "maintainer")


def change(db, store, slug, user, form, error):
    uid = user["id"]
    lead = is_lead(user, slug)
    member = lead or bool(db.execute("SELECT 1 FROM project_members WHERE project=? AND uid=?",
                                     (slug, uid)).fetchone())
    op = form.get("op")
    fields = form.keys() - {"op", "project"}
    now = time.time()
    if op in ("add", "answer") and not lead:
        raise error(403, DENIED)
    if op == "add" and fields in ({"what", "done"}, {"what", "done", "all"}):
        if form.get("all", "yes") != "yes":
            raise ValueError
        db.execute("""INSERT INTO project_tasks(project,creator,what,done_when,open_all)
                      VALUES(?,?,?,?,?)""", (slug, uid, text(store, form["what"], 120, error),
                                              text(store, form["done"], 320, error), "all" in form))
    elif op == "take" and fields == {"task"}:
        if not db.execute("""UPDATE project_tasks SET taken_by=?
                WHERE project=? AND number=? AND taken_by IS NULL AND (open_all OR ?)""",
                (uid, slug, number(form["task"]), member)).rowcount:
            raise LookupError
    elif op == "finish" and fields == {"task"}:
        if not db.execute("""UPDATE project_tasks SET finished=?
                WHERE project=? AND number=? AND taken_by=? AND finished IS NULL AND (open_all OR ?)""",
                (now, slug, number(form["task"]), uid, member)).rowcount:
            raise LookupError
    elif op == "ask" and fields == {"plan", "task"}:
        if member:
            raise error(403, DENIED)
        task = number(form["task"]) if form["task"] else None
        plan = text(store, form["plan"], 420, error, sentence=True) if form["plan"].strip() else ""
        if not task and not plan:
            raise error(400, "Say what you will do or choose a task you took.")
        if db.execute("SELECT count(*) FROM project_requests WHERE decision IS NULL").fetchone()[0] >= contributions.QUEUE:
            raise error(429, UNAVAILABLE)
        joins.ask(db, slug, uid, plan, task, now)
    elif op == "answer" and fields == {"request", "decision", "reason"}:
        def eligible(applicant):
            person = active(db, store, slug, applicant)
            return person and not is_lead(person, slug)
        joins.answer(db, slug, number(form["request"]), uid, form["decision"],
                     text(store, " ".join(form["reason"].splitlines()), 420, error, sentence=True), now, eligible)
    else:
        raise ValueError


def screen(store, actor, session, query, form, t, wrap, error):
    from project_join_ui import board
    post = form is not None
    match = QUERY.fullmatch("project=" + form.get("project", "") if post else query)
    if not match or (post and query):
        raise error(404, MISSING)
    slug = match[1]
    if (not isinstance(actor, auth.PersonSession) or not contributions.member(actor)
            or os.getenv("OSOS_MADE_BY", "person") != "person"):
        raise error(403, DENIED)
    try:
        title = catalogue(store).get(slug)
        if not title:
            raise error(404, MISSING)
        with accounts.connect(write=post) as db:
            user = active(db, store, slug, actor["id"])
            if not user or not db.execute("SELECT 1 FROM sessions WHERE uid=? AND digest=? AND expires>?",
                    (actor["id"], identity.digest(session), time.time())).fetchone():
                raise error(403, DENIED)
            if post:
                try:
                    change(db, store, slug, user, form, error)
                except ValueError:
                    raise error(400, INVALID)
                except LookupError:
                    raise error(409, STALE)
                return ROUTE + "?project=" + slug
            return board(db, store, slug, title, user, lead_ids(db, store, slug),
                         _members(db, store, slug), t, wrap)
    except (OSError, sqlite3.Error, KeyError, TypeError, ValueError):
        raise error(503, UNAVAILABLE)


def inbox(store, actor):
    """Only the applicant and active leads see request links. No private text in alerts."""
    if not isinstance(actor, auth.PersonSession) or not contributions.member(actor):
        return []
    result = []
    try:
        with accounts.connect() as db:
            for slug, title in catalogue(store).items():
                uid = actor["id"]
                user = active(db, store, slug, uid)
                if not user:
                    continue
                count = 0
                if is_lead(user, slug):
                    count = sum(1 for other, in db.execute("""SELECT uid FROM project_requests
                        WHERE project=? AND decision IS NULL AND uid!=?""", (slug, uid))
                        if active(db, store, slug, other))
                url = ROUTE + "?project=" + slug
                if count:
                    result.append((count, title, url, "review"))
                own = db.execute("""SELECT decision FROM project_requests WHERE project=? AND uid=?
                                    ORDER BY number DESC LIMIT 1""", (slug, uid)).fetchone()
                if own:
                    result.append((0, title, url, own[0] or "open"))
    except (OSError, sqlite3.Error, KeyError, TypeError, ValueError):
        return []
    return result
