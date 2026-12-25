"""Private, paper-scoped setup links. No retrieval operation for an issued link."""
from html import escape
import json
import os
import re
import secrets
import time

import accounts
import auth
import contributions
import wlf
import features
import identity
import writing


def papers(store, user):
    if (features.enabled(store.cfg, "owner_invites") and contributions.member(user)
            and isinstance(user, auth.PersonSession) and os.getenv("OSOS_MADE_BY") == "person"):
        for label, space in contributions.spaces(store, released=False):
            if label in wlf.SECTIONS:
                continue
            if label not in user.get("blocked_papers", ()) and features.identity(user).role(label) == "author":
                yield label, space


def change(db, store, session, form):
    from tools.accounts import issue_invitation

    row = db.execute("""SELECT uid FROM sessions JOIN accounts ON uid=id
                        WHERE digest=? AND expires>? AND NOT pending""",
                     (identity.digest(session), time.time())).fetchone()
    user = row and identity.person(db, row[0])
    if not user:
        raise PermissionError()
    label = form.get("project")
    space = dict(papers(store, auth.PersonSession(user))).get(label)
    if not space:
        raise PermissionError()
    if set(form) == {"project", "revoke"}:
        revoke(db, label, form["revoke"])
        return
    role, request = form.get("role"), form.get("request", "")
    section = form.get("section", "").strip()
    if (set(form) - {"section"} != {"project", "role", "request"} or role not in ("reviewer", "co_writer")
            or bool(section) != (role == "co_writer")
            or role == "co_writer" and not features.enabled(store.cfg, "co_writers")
            or not re.fullmatch("[a-f0-9]{32}", request)
            or db.execute("SELECT 1 FROM paper_invitations WHERE request=?", (request,)).fetchone()):
        raise PermissionError()
    host = store.cfg.get("public_host", "")
    if not re.fullmatch(r"[a-zA-Z0-9.-]+(?::[0-9]{1,5})?", host):
        raise PermissionError()
    if db.execute("SELECT count(*) FROM paper_invitations WHERE issuer=? AND created>?",
                  (user["id"], time.time()-3600)).fetchone()[0] >= 20:
        raise OverflowError()
    uid, code = issue_invitation(db, role, [label])
    db.execute("INSERT INTO paper_invitations VALUES(?,?,?,?,?,?,NULL)",
               (request, user["id"], uid, label, role, time.time()))
    if role == "co_writer":
        writing.invite(db, label, space, section, request)
    return "https://" + host + "/edit/i/" + code


def revoke(db, label, request):
    row = db.execute("""SELECT uid,role FROM paper_invitations
                        WHERE request=? AND project=? AND revoked IS NULL""", (request, label)).fetchone()
    if not row:
        raise PermissionError()
    uid, role = row
    if not db.execute("DELETE FROM roles WHERE uid=? AND project=? AND role=?", (uid, label, role)).rowcount:
        raise PermissionError()
    db.execute("UPDATE paper_invitations SET revoked=? WHERE request=?", (time.time(), request))
    db.execute("DELETE FROM invites WHERE uid=?", (uid,))
    db.execute("DELETE FROM sessions WHERE uid=?", (uid,))
    db.execute("INSERT OR IGNORE INTO paper_blocks VALUES(?,?)", (uid, label))
    # Keep credit and unrelated grants. Remove this root from the legacy projection too.
    profile = json.loads(db.execute("SELECT profile FROM grants WHERE uid=?", (uid,)).fetchone()[0])
    profile["roots"] = [root for root in profile["roots"] if root != label]
    profile.get("roles", {}).pop(label, None)
    if not profile["roots"]:
        profile["role"] = "reader"
    db.execute("UPDATE grants SET profile=? WHERE uid=?", (json.dumps(profile), uid))
    db.execute("UPDATE accounts SET dirty=1 WHERE id=? AND handle IS NOT NULL", (uid,))


def screen(store, user, t, form, link):
    roles = {"reviewer": t("Reviewer", "بازبین"), "co_writer": t("Co-writer", "هم‌نویس")}
    body = ""
    if link:
        body += ('<p role="status">' + t("Copy this link now. It is shown once and works once for 24 hours.",
                                        "اکنون پیوند را کپی کنید. فقط یک بار نشان داده می‌شود و تا ۲۴ ساعت یک بار کاربرد دارد.") +
                 '</p><p><code dir="ltr">' + escape(link) + '</code></p>')
    with accounts.connect() as db:
        for label, space in papers(store, user):
            body += '<h2><bdi>' + escape(label) + '</bdi></h2>'
            scope = f'<input type="hidden" name="project" value="{escape(label)}">'
            fields = scope + f'<input type="hidden" name="request" value="{secrets.token_hex(16)}">'
            for role, name in roles.items():
                if role == "co_writer" and not features.enabled(store.cfg, "co_writers"):
                    continue
                checked = " checked" if role == "reviewer" else ""
                fields += f'<label><input type="radio" name="role" value="{role}"{checked}>{name}</label>'
            if features.enabled(store.cfg, "co_writers"):
                hint = t("Section for co-writers only. Use the same name to share a draft.")
                fields += f'<label>{hint}<input name="section" dir="auto" maxlength="100"></label>'
            body += form("invitations", fields, t("Make invitation link", "ساختن پیوند دعوت"))
            for key, role, name, expires, revoked, created, section, test, ai in db.execute("""
                    SELECT p.request,role,display_name,expires,revoked,p.created,r.title,a.test,a.ai
                    FROM paper_invitations p JOIN accounts a ON p.uid=a.id
                    LEFT JOIN writing_grants g ON g.request=p.request
                    LEFT JOIN writing_rooms r ON r.room=g.room
                    LEFT JOIN invites i ON i.uid=p.uid WHERE p.project=? ORDER BY p.created DESC""", (label,)):
                if revoked:
                    state = t("Revoked", "لغو شده")
                elif name:
                    state = escape(name) + (" · " + t("AI agent") if ai else " · " + t("Test account") if test else "")
                elif expires and expires > time.time():
                    state = t("Waiting", "در انتظار")
                else:
                    state = t("Expired", "منقضی شده")
                when = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(created))
                scope_name = f' · <bdi>{escape(section)}</bdi>' if section else ""
                text = f'<p>{roles[role]}{scope_name} · <bdi>{state}</bdi> · <bdi>{when}</bdi></p>'
                if revoked or not (name or expires and expires > time.time()):
                    body += text
                else:
                    body += form("invitations", text + scope + f'<input type="hidden" name="revoke" value="{key}">',
                                 t("Revoke access and sign out", "لغو دسترسی و خروج از حساب"))
    return body
