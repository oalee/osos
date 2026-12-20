"""No-script Safety forms inside the account origin, CSRF and session boundary."""
import sys
from pathlib import Path
import time
from html import escape
from urllib.parse import parse_qs

import accounts
import identity
import safety
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # repo root, for the say package
from say import receipts  # noqa: E402


def hidden(key, value):
    return f'<input type="hidden" name="{key}" value="{escape(str(value))}">'


def select(t, name, title, labels):
    choices = "".join(f'<option value="{code}">{t(label)}</option>' for code, label in labels.items())
    return (f'<label>{title}<select required name="{name}"><option value="">{t("Choose one")}</option>'
            + choices + '</select></label>')


def version(case):
    return hidden("ref", case["ref"]) + hidden("version", case["version"])


def result(t, form, case, receipt=""):
    text = {"waiting": "Waiting for a moderator", "second": "Waiting for a second person",
            "appeal": "Appeal awaiting independent review"}
    if case["phase"] != "closed":
        return '<p role="status">' + t(text[case["phase"]]) + '</p>'
    outcome = {"hide": "Removed", "keep": "Kept", "restore": "Restored", "refer": "Sent to the site author"}
    body = ('<p>' + t("Looked at by a moderator") + " · " + t(outcome[case["outcome"]])
            + " · " + t(safety.REASONS[case["reason"]]) + '</p>')
    if not case["appealed"]:
        fields = hidden("receipt", receipt) if receipt else version(case)
        body += form("report", hidden("op", "appeal") + fields, t("Appeal to another person"))
    return body


def report_page(store, db, user, query, data, client, t, form):
    title = t("Report an account")
    if data is not None:
        op = data["op"]
        if op == "send":
            code = safety.report(store, db, user, data, client)
            return t("Report sent privately"), ('<p>' + t("Keep this receipt to check the decision or appeal.")
                    + '</p><strong dir="ltr">' + code + '</strong>')
        if op not in ("status", "appeal"):
            raise ValueError
        receipt = data.get("receipt", "")
        if receipt:
            if not identity.throttle(db, "receipt:" + identity.client_key(client), 30):
                raise OverflowError
            row = db.execute("SELECT ref FROM safety_reports WHERE receipt=?", (receipts.digest(receipt),)).fetchone()
            if not row:
                return t("Check your receipt"), '<p>' + t("No report found.") + '</p>'
            case = safety.lookup(db, row[0])
        elif op == "appeal" and user:
            case = checked(db, data)
        else:
            raise PermissionError
        if op == "appeal":
            safety.appeal(db, case, user and user["id"], receipt)
            return t("Appeal sent"), '<p>' + t("Another person will review the decision.") + '</p>'
        return t("Your report"), result(t, form, case, receipt)
    values = parse_qs(query)
    fields = {k: v[0] for k, v in values.items() if k in ("post", "copy", "type", "handle") and len(v) == 1}
    inputs = hidden("op", "send")
    if "post" in fields or "copy" in fields:
        target = safety.resolve(store, db, user, fields)
        if user and target.owner == user["id"]:
            raise PermissionError
        title = t("Report a contribution")
        inputs += "".join(hidden(k, v) for k, v in fields.items()) + hidden("revision", safety.proof(target))
        inputs += '<blockquote dir="auto">' + escape(target.text[:240]) + '</blockquote>'
    else:
        handle = fields.get("handle", "")
        inputs += ('<label>' + t("Profile address") + '<input required name="handle" maxlength="32" dir="ltr" value="'
                   + escape(handle if identity.valid_handle(handle) else "") + '"></label>')
    body = '<p>' + t("This report is private. Leave out names and contact details.") + '</p>'
    inputs += select(t, "code", t("Why are you reporting this?"), safety.REASONS)
    if "post" in fields or "copy" in fields:
        inputs += '<small>' + t("If the text names or could identify a person, we hide it until someone checks it.") + '</small>'
    inputs += ('<label>' + t("One sentence, optional")
               + '<textarea name="note" dir="auto" maxlength="300"></textarea></label>')
    body += form("report", inputs, t("Send privately"))
    body += '<details><summary>' + t("Check a receipt or appeal") + '</summary>' + form("report",
        hidden("op", "status") + '<label>' + t("Receipt") + '<input name="receipt" dir="ltr" required maxlength="20"></label>',
        t("Check decision")) + '</details>'
    if user:
        uid = user["id"]
        for ref, kind, created in db.execute("""SELECT ref,kind,max(created) FROM safety_cases JOIN safety_reports USING(ref)
                WHERE reporter=? OR (owner=? AND kind!='account') GROUP BY ref ORDER BY max(created) DESC LIMIT 50""",
                (uid, uid)):
            case = safety.lookup(db, ref)
            when = time.strftime("%Y-%m-%d", time.gmtime(created))
            label = t("Account report") if kind == "account" else t("Contribution report")
            body += '<article><h2>' + label + ' · ' + when + '</h2>' + result(t, form, case) + '</article>'
    return title, body


def checked(db, data):
    case = safety.lookup(db, data["ref"])
    if str(case["version"]) != data.get("version"):
        raise LookupError
    return case


def decision(t, form, fields, actions):
    fields += select(t, "op", t("Decision"), actions)
    fields += select(t, "reason", t("Reason for the decision"), safety.REASONS)
    return form("safety", fields, t("Record decision"))


def queue(store, db, user, t, form):
    uid = user["id"]
    body = ""
    for ref, in db.execute("""SELECT ref FROM safety_cases WHERE phase!='closed' OR hidden
            ORDER BY phase='closed',hidden DESC,rowid"""):
        case = safety.lookup(db, ref)
        if not safety.eligible(db, uid, case):
            continue
        try:
            text = safety.evidence(store, db, case)
        except LookupError:
            continue
        phase = case["phase"]
        labels = {"second": "Second person needed", "appeal": "Appeal", "closed": "Removed",
                  "waiting": "Hidden pending review" if case["hidden"] else "Waiting"}
        label = "Account" if case["kind"] == "account" else "Contribution"
        body += '<article><h2>' + t(label) + ' · ' + t(labels[phase]) + '</h2>'
        body += '<blockquote dir="auto">' + escape(text) + '</blockquote>'
        for code, note in db.execute("SELECT code,note FROM safety_reports WHERE ref=?", (ref,)):
            body += '<p><b>' + t(safety.REASONS[code]) + '</b> <bdi>' + escape(note) + '</bdi></p>'
        if case["outcome"] and phase == "appeal":
            previous = {"hide": "Removed", "keep": "Kept", "restore": "Restored", "refer": "Sent to the site author"}
            body += '<p>' + t("Decision under appeal") + " · " + t(previous[case["outcome"]]) + '</p>'
        if case["reason"]:
            body += '<p>' + t("Previous reason") + ' · ' + t(safety.REASONS[case["reason"]]) + '</p>'
        if case["kind"] == "account":
            ops = {"keep": "Keep", "refer": "Refer to site author"}
        elif phase == "closed":
            ops = {"restore": "Restore"}
        else:
            ops = {"restore": "Restore"} if case["hidden"] else {"keep": "Keep"}
            if not safety.conflicted(store, db, user, case):
                ops["hide"] = "Remove"
            elif phase == "waiting":
                ops["hide"] = "Request a second review"
        body += decision(t, form, version(case), ops) + '</article>'
    for item in safety.flagged(store, db, user):
        body += '<article><h2>' + t("Privacy check") + '</h2><blockquote dir="auto">' + escape(item.text) + '</blockquote>'
        ops = {"return": "Return for changes", "decline": "Decline"}
        if not store.privacy_warn(item.text):
            ops["publish"] = "Publish"
        body += decision(t, form, hidden("ticket", item.key) + hidden("revision", item.revision), ops) + '</article>'
    return body or '<p>' + t("Nothing needs your review.") + '</p>'


def private(store, db, user, data, t, form):
    role = safety.role(db, user["id"])
    if not role and not safety.admin(user):
        raise PermissionError
    if data is not None:
        op = data["op"]
        if op in ("offer", "revoke", "join"):
            safety.grant(db, user, op, data.get("handle"))
        elif "ticket" in data:
            safety.review_note(store, db, user, data)
        else:
            safety.decide(store, db, user, checked(db, data), op, data.get("reason"))
        return
    body = '<p>' + t("Keep reports private. Review safety only. Disagreement is welcome.") + '</p>'
    if role == "offered":
        body += form("safety", hidden("op", "join") + '<p>' + t("The site author invited you to review reports.")
                     + '</p>', t("Accept moderator role"))
    if role == "active":
        body += queue(store, db, user, t, form)
    if safety.admin(user):
        body += '<h2>' + t("Moderator access") + '</h2>'
        fields = '<label>' + t("Contributor’s profile address") + '<input required name="handle" maxlength="32"></label>'
        fields += select(t, "op", t("Access"), {"offer": "Offer after accepted work", "revoke": "Revoke access"})
        body += form("safety", fields, t("Update access"))
        for ref, target in db.execute("SELECT ref,target FROM safety_cases WHERE outcome='refer' AND phase='closed'"):
            body += '<article><h2>' + t("Referred account") + ' · ' + escape(target.partition(":")[2]) + '</h2>'
            for code, note in db.execute("SELECT code,note FROM safety_reports WHERE ref=?", (ref,)):
                body += '<p>' + t(safety.REASONS[code]) + ' <bdi>' + escape(note) + '</bdi></p>'
            body += '</article>'
    return t("Safety"), body


def summary(db, t):
    counts = dict(db.execute("""SELECT reason,count(*) FROM safety_history WHERE action='hide' GROUP BY reason"""))
    body = '<p>' + t("Removals by reason. Each decision is signed by a moderator. Temporary holds are excluded.") + '</p><ul>'
    for code, label in safety.REASONS.items():
        body += '<li>' + t(label) + ' · ' + str(counts.get(code, 0)) + '</li>'
    return t("Moderation"), body + '</ul>'


def screen(store, action, actor, session, query, data, client, t, form):
    with store.lock, accounts.connect(write=data is not None) as db:
        if action == "moderation":
            return summary(db, t)
        user = safety.person(db, actor, session) if session or action == "safety" else None
        if action == "report":
            return report_page(store, db, user, query, data, client, t, form)
        return private(store, db, user, data, t, form)
