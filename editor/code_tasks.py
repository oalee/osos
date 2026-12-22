"""Private, expiring reservations for the English developer task list."""
from datetime import datetime, timezone
from functools import lru_cache
from html import escape
import sqlite3
import time

import yaml

import accounts
import auth
import decisions
import identity
from platform_proposals import eligible, enabled
from tools import tasks

ROUTE = "/account/code-task/"
TTL = 14 * 86400


@lru_cache(maxsize=1)
def catalogue():
    # The same release inputs as the static task pages, never a user's title.
    return tasks.reservable(tasks.groups_for(tasks.ROOT))


def destination(store, url):
    prefix = ROUTE + "?task="
    try:
        return url.startswith(prefix) and enabled(store.cfg) and url[len(prefix):] in catalogue()
    except (OSError, ValueError, yaml.YAMLError):
        return False


def member(db, uid):
    person = identity.person(db, uid)
    return eligible(person) and db.execute(
        "SELECT 1 FROM accounts WHERE id=? AND NOT pending", (uid,)).fetchone() is not None


def screen(actor, session, slug, form, form_html, error):
    if not eligible(actor) or not decisions.human_session(actor):
        raise error(403, "Sign in with a personal account.")
    post = form is not None
    uid = actor["id"]
    try:
        title = catalogue().get(slug)
        if not title:
            raise error(404, "Task unavailable.")
        # BEGIN IMMEDIATE serializes the availability check and the write.
        with accounts.connect(write=post) as db:
            now = time.time()
            if not member(db, uid) or not db.execute(
                    "SELECT 1 FROM sessions WHERE uid=? AND digest=? AND expires>?",
                    (uid, auth.h(session), now)).fetchone():
                raise error(403, "Sign in again.")
            claim = db.execute("SELECT uid, expires FROM code_task_claims WHERE task=? AND expires>?",
                               (slug, now)).fetchone()
            if claim and not member(db, claim[0]):
                claim = None
            mine = claim is not None and claim[0] == uid
            if post:
                if set(form) != {"task", "op"} or form["op"] not in ("take", "renew", "release"):
                    raise error(400, "Check the task and try again.")
                allowed = claim is None if form["op"] == "take" else mine
                if not allowed:
                    raise error(409, "Availability changed. Check this task again.")
                db.execute("DELETE FROM code_task_claims WHERE expires<=? OR task=?", (now, slug))
                if form["op"] != "release":
                    db.execute("INSERT INTO code_task_claims(task,uid,expires) VALUES(?,?,?)",
                               (slug, uid, now + TTL))
                return ROUTE + "?task=" + slug
    except (OSError, sqlite3.Error, ValueError, yaml.YAMLError):
        raise error(503, "We can’t check this task right now. Try again later.") from None

    def button(op, label):
        return form_html("code-task", f'<input type="hidden" name="task" value="{escape(slug)}">'
                         f'<input type="hidden" name="op" value="{op}">', label)

    body = '<p><a href="/en/contribute/tasks/">Back to tasks</a></p>'
    if not claim:
        body += ("<p>This task is available. You can reserve it for 14 days. "
                 "Others will see that it’s taken. Your name stays private.</p>")
        body += button("take", "I’m taking this")
    elif mine:
        until = datetime.fromtimestamp(claim[1], timezone.utc).strftime("%d %B %Y at %H:%M UTC")
        body += (f"<p>You reserved this task until {until}. Renew to start another 14 days.</p>"
                 '<p><a href="/en/contribute/tasks/send/">Prepare a patch</a></p>')
        body += button("renew", "Renew for 14 days") + button("release", "Release task")
    else:
        body += "<p>Someone is working on this task. Choose another task or check back later.</p>"
    return escape(title), body
