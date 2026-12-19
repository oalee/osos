"""Private account panel. Claims bind receipt digests to one authenticated account."""
from html import escape
from pathlib import Path

import contributions
import inbox
import stewards
from say import evidence, join_requests, journeys, notes, receipts, status_page, server as say


def available(store, user):
    return stewards.active(store) and contributions.member(user)


def handle(store, user, form, lang="fa"):
    if not available(store, user):
        raise PermissionError
    uid = user["id"]
    pending = join_requests.DEFAULT_PENDING
    with journeys.ledger(pending) as db:
        if "code" in form:
            if form.get("confirm") != "yes":
                raise ValueError
            journeys.claim(db, pending, receipts.digest(form["code"]), uid, user["name"])
        elif "reply" in form:
            journeys.reply(db, form["ticket"], uid, form["reply"])
        elif "answer" in form:
            if uid not in store.cfg.get("journey_answerers", ()):
                raise PermissionError
            question = questions(lang)[form["answer"]]
            values = notes.validate(dict(text=form["text"], source=form["source"]))
            if not values["source"] or form.get("checked") != "yes":
                raise ValueError
            values.update(credit=user["name"], uid=uid, question=question)
            code = notes.submit(pending, lang, "answer", f"/{lang}/questions/{form['answer']}/", values)
            journeys.claim(db, pending, receipts.digest(code), uid, user["name"])
            return form["answer"]
        else:
            key = form["receipt"]
            if not db.execute("SELECT 1 FROM claims WHERE key=? AND uid=?", (key, uid)).fetchone():
                raise PermissionError
            if form.get("action") == "withdraw" and form.get("confirm") == "yes":
                receipts.queue_row(Path(pending), key, True)
            else:
                journeys.extend(db, key, journeys.receipt(pending, key), form["action"], form["text"])


def questions(lang="fa"):
    return {slug: title for slug, data in evidence.catalog()
            if "wlf" not in slug and "propaganda" not in slug
            and (title := (data if lang == "en" else data.get("fa", {})).get("title"))}


def panel(store, user, t, lang, form, selected=""):
    uid = user["id"]
    body = '<h2>' + t("Your contributions", "مشارکت‌های شما") + '</h2>'
    body += form("contributions", '<label>' + t("Claim a receipt", "پیوند رسید") +
        '<input name="code" autocomplete="off" required maxlength="32"></label><label>'
        '<input name="confirm" type="checkbox" required value="yes">' +
        t("This links the work to your public pen name. Someone could identify you. Older copies may keep the name.",
          "این کار به نام قلمی عمومی شما پیوند می‌خورد. ممکن است شناخته شوید و نام در نسخه‌های قبلی بماند.") +
        '</label>', t("Link to my pen name", "به نام قلمی من پیوند بده"))
    pending = join_requests.DEFAULT_PENDING
    with journeys.ledger(pending) as db:
        for claim in db.execute("SELECT key FROM claims WHERE uid=?", (uid,)):
            key = claim[0]
            row = receipts.queue_row(Path(pending), key, False)
            if not row:
                continue
            row = journeys.extend(db, key, row)
            action = row.pop("request", "")
            waiting = row.pop("withdraw", False)
            kind = row.get("kind") or (row.get("outcome") or {}).get("kind", "")
            body += '<h3>' + status_page.public_text(kind) + '</h3>'
            body += status_page.result(row, lang, say.answer_days(), "", False)
            hidden = f'<input type="hidden" name="receipt" value="{escape(key)}">'
            if action:
                body += form("contributions", hidden + status_page.request_fields(lang, action),
                             status_page.request_label(lang, action))
            elif waiting:
                body += status_page.action_hint(lang, "withdraw")
                body += form("contributions", hidden + '<input type="hidden" name="action" value="withdraw">'
                    '<label><input type="checkbox" name="confirm" value="yes" required>' +
                    t("Delete my words", "نوشته‌ام را پاک کن") + '</label>', t("Take it back", "پس بگیر"))
        body += "<h3>" + t("Asked of you", "از شما خواسته‌اند") + "</h3>"
        for ask in db.execute("SELECT * FROM asks WHERE uid=? AND state='waiting'", (uid,)):
            body += form("contributions", f'<p dir="auto">{escape(ask["text"])}</p>'
                f'<input type="hidden" name="ticket" value="{ask["ticket"]}">'
                '<input type="hidden" name="reply" value="declined">', t("Decline", "رد می‌کنم"))
    if inbox.available(store, user):
        body += '<a href="/edit/inbox/">' + t("Open For you", "برای شما") + '</a>'
        for row in inbox.project(store, user)["yours"]:
            body += '<p>' + escape(" · ".join(str(row.get(k, "")) for k in ("paper","kind","state","reason"))) + '</p>'
    if uid in store.cfg.get("journey_answerers", ()):
        choices = questions(lang)
        options = ''.join(f'<option value="{escape(k)}"{" selected" if selected == k else ""}>{escape(q)}</option>'
                          for k, q in choices.items())
        if lang == "en":
            body += '<h3 id="answers">' + t("Write an answer") + '</h3>'
            if selected in choices:
                body += (f'<p><a href="/en/questions/{escape(selected)}/">' +
                         escape(choices[selected]) + '</a></p>')
            return body + form("contributions",
                '<label>' + t("Question") + f'<select name="answer">{options}</select></label>' +
                '<label>' + t("Answer") + '<textarea name="text" required maxlength="2000"></textarea></label>' +
                '<label>' + t("Source") + '<input name="source" required maxlength="1000"></label>' +
                '<label><input type="checkbox" name="checked" value="yes" required>' +
                t("I checked that the paper supports this answer.") + '</label>', t("Send for review"))
        body += form("contributions", f'''<h3>این پاسخ را بهتر کنید</h3><select name="answer">{options}</select>
        <label>پاسخ<textarea name="text" required maxlength="2000"></textarea></label>
        <label>منبع<input name="source" required></label><label><input type="checkbox" name="checked" value="yes" required>
        این پاسخ چیزی بیش از خودِ مقاله ادعا نمی‌کند</label>''', "برای بررسی بفرست")
    return body
