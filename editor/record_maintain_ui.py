"""One English record at a time, with a public adoption notice and private controls."""
from datetime import datetime, timezone
from html import escape
from urllib.parse import urlencode
import time

import decision as decisions_ui
import accounts
import record_edit
import features
import record_maintain as care
from say import record_maintenance as pages


def date(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%d %b %Y %H:%M UTC")


def screen(store, actor, session, query, form, t, wrap, error):
    post = form is not None
    if post and query or not post and not query.startswith("record="):
        raise error(404, t(care.MISSING))
    key = form.get("record", "") if post else query[len("record="):]
    entry, owner = care.source(store.cfg, key, error)
    if actor and not post:
        care.sync_credit(store, actor)
    with accounts.connect(write=True) as db:
        user = care.actor(db, actor, key, session, error) if actor or post else None
        state = care.refresh(db, store.cfg, key, error)
        if post:
            if form.get("op") == "reopen":
                number = form.get("number", "")
                if not number.isascii() or not number.isdigit() or len(number) > 9:
                    raise error(400, care.MISSING)
                care.reopen(db, store.cfg, key, int(number), actor, session, error)
            else:
                care.change(db, store, key, user, state, form, error)
            return pages.address(key)
        uid = user and user["id"]
        leads, former, request = state["leads"], state["former"], state["request"]

        def name(who):
            row = db.execute("""SELECT display_name FROM accounts WHERE id=?
                             AND NOT deleted AND NOT disabled""", (who,)).fetchone()
            text = row[0] if row and pages.public(row[0]) else t("Former member")
            return '<bdi>' + escape(text) + '</bdi>'

        common = (f'<input type="hidden" name="record" value="{key}">'
                  f'<input type="hidden" name="revision" value="{state["revision"]}">')
        words = decisions_ui.statuses(t)

        def action(op, label, extra=""):
            hidden = common + f'<input type="hidden" name="op" value="{op}">'
            return wrap("maintain", hidden + extra + decisions_ui.reason(t, 400), label)

        title = escape(entry["versions"][-1]["parts"]["title"])
        body = record_edit.navigation(store, entry["url"], t, key)
        body += f'<p><a href="{entry["url"]}"><bdi>{title}</bdi></a></p>'
        body += '<p>' + t("Written by") + ' <bdi>' + escape(entry["writer"]) + '</bdi></p>'
        if leads:
            body += '<p>' + t("Maintained by") + ' ' + ', '.join(sorted(map(name, leads))) + '</p>'
            if uid in leads:
                if len(leads) < 3:
                    body += action("name", t("Add a maintainer"), '<label>' + t("Profile address") +
                                   '<input name="handle" dir="ltr" maxlength="32" required></label>')
                body += action("step", t("I step back"))
        else:
            body += '<h2>' + t("No maintainer.") + '</h2><p>' + t(
                "You can still propose changes. Changes of meaning wait for a maintainer.") + '</p>'
            if request:
                applicant, start, reason, objection, _ = request
                body += '<h3>' + t("Adoption request") + '</h3><p>' + name(applicant) + '</p>'
                if pages.public(reason):
                    body += '<p dir="auto">' + escape(reason) + '</p>'
                body += '<p>' + t("Open for answers until") + ' <bdi>' + date(start + care.WEEK) + '</bdi></p>'
                if objection:
                    body += '<p>' + t("Contested. A steward will decide.") + '</p>'
                    if (user and care.steward(store.cfg, user) and uid not in former
                            and uid != applicant and time.time() >= start + care.WEEK):
                        body += '<p>' + t("Your reason will appear in the public history.") + '</p>'
                        body += decisions_ui.form(t, lambda fields, save: wrap("maintain", fields, save),
                                                  common, limit=400, values={"accept": "grant", "return": "return",
                                                                             "decline": "decline"})
                elif uid in former and uid != applicant:
                    body += action("answer", t("Answer")) + action("object", t("Object to adoption"))
            else:
                body += '<h3>' + t("Adopt this record") + '</h3><p>' + t(
                    "You need one accepted proposal anywhere. Your request is public for seven days. "
                    "If nobody objects, you become the maintainer.") + '</p>'
                if uid and care.accepted(db, uid):
                    body += action("ask", t("Ask to adopt"))
        if user:
            closed = db.execute("""SELECT number FROM record_wait w JOIN intake i USING(ticket)
                WHERE w.record=? AND w.state='undecided' AND i.uid=? AND i.state!='removed'
                ORDER BY w.touched LIMIT 1""", (key, uid)).fetchone()
            if closed:
                number = closed[0]
                body += '<p>' + t("Proposal %d · Not decided") % number + '</p>'
                body += wrap("maintain", f'<input type="hidden" name="record" value="{key}">'
                             f'<input type="hidden" name="number" value="{number}">'
                             '<input type="hidden" name="op" value="reopen">', t("Reopen proposal"))
        if not user:
            link = "/account/login/?" + urlencode({"next": pages.address(key)})
            body += f'<p><a href="{link}">' + t("Sign in to take part") + '</a></p>'
        if user and care.steward(store.cfg, user):
            body += '<p>' + t("Steward queue") + f' ({care.queue_size(db)})</p>'
            contested = db.execute("""SELECT record FROM record_adoptions WHERE objection IS NOT NULL
                                    AND requested<=? ORDER BY requested LIMIT 1""", (time.time()-care.WEEK,)).fetchone()
            if contested and contested[0] != key and pages.source(store.cfg, contested[0]):
                body += f'<a href="{pages.address(contested[0])}">' + t("Review a contested adoption") + '</a>'
        if user and features.enabled(store.cfg, "record_proposals") and care.accepted(db, uid):
            for first in (True, False):
                item = next(care.topic_queue(db, store.cfg, owner["topic"], actor, session, error,
                                             first_look=first), None)
                if item:
                    record, number, fix = item
                    label = (t("Give a proposal its first look") if first else
                             t("Review a typo in this topic") if fix == "typo" else t("Review a dead link in this topic"))
                    body += f'<p><a href="/account/records/?record={record}&amp;proposal={number}">{label}</a></p>'
        labels = dict(name=t("Added a maintainer"), step=t("Stepped back"), ask=t("Asked to adopt"),
                      answer=t("Answered"), object=t("Objected"), grant=words["accepted"],
                      decline=words["declined"], adopted=t("Adopted"), timeout=t("A proposal waited 30 days."),
                      grants=t("Maintainer access changed."), lapsed=t("Adoption is no longer available."))
        labels["return"] = words["returned"]
        history = ""
        for at, who, op, target, reason in db.execute("""SELECT created,actor,action,target,reason
                FROM record_care_history WHERE record=? AND action!='reopen'
                ORDER BY created DESC,rowid DESC LIMIT 20""", (key,)):
            line = labels[op]
            if who:
                line += " · " + name(who)
            if target:
                line += " · " + name(target)
            history += f'<p>{line}<br><small>{date(at)}</small></p>'
            if who and pages.public(reason):
                history += '<p dir="auto">' + escape(reason) + '</p>'
        if history:
            body += '<h2>' + t("Recent changes") + '</h2>' + history
        return t("Maintainers and adoption"), body
