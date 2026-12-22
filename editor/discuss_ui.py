"""No-script reader and account controls for a single released object."""
from datetime import datetime, timezone
from html import escape as esc
import json
import time
from urllib.parse import parse_qs, urlencode

import accounts
import record_edit
from say.record_structure import provenance
import contributions
import discuss as d
import identity
import features
from safety_ui import hidden


def when(stamp):
    return datetime.fromtimestamp(stamp, timezone.utc).strftime("%d %b %Y · %H:%M UTC")


def disclosure(label, body, *, expanded=False):
    state = " open" if expanded else ""
    return f'<details{state}><summary>{label}</summary>{body}</details>'


def text_box(label, text="", name="text", limit=2000):
    return (f'<label>{label}<textarea dir="auto" name="{name}" required maxlength="{limit}">'
            + esc(text) + '</textarea></label>')


def select(t, label, name, options):
    return f'<label>{label}<select name="{name}">' + "".join(
        f'<option value="{value}">{t(word)}</option>' for value, word in options) + '</select></label>'


def screen(store, user, query, t, form, error):
    args = parse_qs(query)
    if any(len(v) != 1 for v in args.values()):
        raise error(400, "Check the discussion link.")
    q = {k: v[0] for k, v in args.items()}
    import record_merge
    with accounts.connect() as db:
        url = record_merge.current_url(db, q.get("on", ""))
    kind, title, label, sp = d.topic(store, user, url, error)
    uid = user["id"] if contributions.member(user) else None
    author = label in contributions.moderators(store, user)
    thread = d.number(q["thread"], error) if "thread" in q else None
    page = d.number(q.get("page", "1"), error)
    sort = "helpful" if q.get("sort") == "helpful" else "newest"
    anchor = q.get("at")
    rows = d.paragraphs(sp, error)
    by_anchor = {r["anchor"]: r for r in rows}
    if anchor and (anchor not in by_anchor or thread):
        raise error(404, "Check the paragraph link.")

    def link(text, **params):
        return f'<a href="{esc(d.address(url, **params))}">{text}</a>'

    def send(op, caption, fields="", **params):
        inputs = hidden("on", url) + hidden("op", op)
        inputs += "".join(hidden(k, v) for k, v in params.items())
        return form("discuss", inputs + fields, caption)

    body = record_edit.navigation(store, url, t)
    body += f'<p><a href="{esc(url)}"><bdi>{esc(title)}</bdi></a></p>'
    if user and user.get("test"):
        uid, author = None, False
        body += '<p>' + t("Test messages stay private.") + '</p>'
    if q.get("sent") == "1":
        body += '<p role="status" tabindex="-1" autofocus>' + t("Sent for a first look.") + '</p>'
    with accounts.connect() as db:
        roots = d.threads(db, url, anchor, thread, sort, 1 if thread else page, uid)
        # A direct paragraph link can open a single matching conversation.
        # Keep explicit list pages and threads on earlier wording separate.
        direct = anchor and set(q) == {"on", "at"}
        digest = identity.digest(by_anchor[anchor]["text"]) if anchor else None
        if direct and len(roots) == 1 and json.loads(roots[0][4])["digest"] == digest:
            thread = roots[0][0]
        if thread and not roots:
            raise error(404, "This thread is unavailable.")
        focus = d.number(q["focus"], error) if "focus" in q else None
        if thread and focus and focus != thread:
            offset = db.execute("""SELECT count(*) FROM discussion_posts p JOIN intake i USING(ticket)
                WHERE p.root=? AND p.number<? AND i.state='accepted'""", (thread, focus)).fetchone()[0]
            page = offset // d.REPLIES + 1
        replies = d.replies(db, thread, page) if thread else []
        mentions = {n for row in roots + replies if (n := json.loads(row[4]).get("mention"))}
        names = d.mentioned_names(db, url, mentions)
        people = d.participants(db, url) if uid else []
        pending = d.pending(db, uid, url, error) if uid else []

    mention = ""
    if people:
        mention = ('<label>' + t("Mention a person, optional") + '<select name="mention">'
                   '<option value="">' + t("No mention") + '</option>' +
                   "".join(f'<option value="{n}">{esc(name)}</option>' for n, name in people) +
                   '</select></label>')
    context = dict(at=anchor) if anchor else {}
    if not user:
        login = "/account/login/?" + urlencode(dict(next=d.address(url, **context)))
        body += f'<a href="{esc(login)}">' + t("Sign in to take part") + '</a>'
    elif uid:
        body += '<p>' + t("A person checks each message before it appears here with your pen name.") + '</p>'
        for proof, text in pending:
            body += disclosure(t("Waiting for review") + " · " + esc(text[:45]),
                               send("revise", t("Send edit"), text_box(t("Edit message"), text), draft=proof))
    if thread or anchor:
        body += link(t("All threads"))
    if anchor:
        body += '<blockquote dir="auto">' + esc(store.plain(by_anchor[anchor]["text"])) + '</blockquote>'
    elif sp and not thread:
        body += disclosure(t("Choose a paragraph"), '<ol>' + "".join(
            '<li>' + link(esc(store.plain(r["text"])[:96]), at=r["anchor"]) + '</li>' for r in rows) + '</ol>')
    if uid and (anchor or (not thread and not sp)):
        fields = select(t, t("What are you raising?"), "kind", [
            ("question", "Question"), ("idea", "Idea"), ("error", "Error"), ("comment", "Comment")])
        if anchor:
            fields += hidden("at", anchor) + hidden("digest", digest)
        body += disclosure(t("Start a thread"), send("create", t("Send for review"),
                           fields + text_box(t("Your message")) + mention), expanded=direct and not roots)
    if not thread:
        links = [f'<a href="{esc(d.address(url, sort=k, **context))}"' +
                 (' aria-current="page"' if k == sort else '') + '>' + t(word) + '</a>'
                 for k, word in (("newest", "Newest"), ("helpful", "Most helpful"))]
        body += '<nav aria-label="' + t("Sort threads") + '">' + " ".join(links) + '</nav>'
        if sort == "helpful":
            body += '<small>' + t("Marked answers first, then resolved threads, then more people replying.") + '</small>'
        if not roots:
            body += '<p>' + t("No threads yet.") + '</p>'

    def message(n, owner, name, test, post, heading, open_thread, quote="", marked=False):
        attrs = ' tabindex="-1" autofocus' if n == focus else ""
        out = f'<article id="post-{n}"{attrs}><h{heading}><bdi>{esc(name)}</bdi>'
        if test:
            out += " · " + t("Test account")
        out += f'</h{heading}><small>{when(post["since"])}</small>'
        if post.get("merged"):
            out += '<p>' + provenance(t) + '</p>'
        if marked:
            out += '<strong> · ' + t("Marked answer") + '</strong>'
        out += quote
        if post.get("mention") in names:
            person, origin = names[post["mention"]]
            out += '<p>' + t("Mentions") + " " + link(esc(person), thread=origin, focus=post["mention"]) + '</p>'
        out += '<p dir="auto">' + esc(post["text"]) + '</p>'
        history = post.get("history", [])
        if history:
            out += disclosure(t("Edited") + " · " + when(post["edited"]), '<ol>' + "".join(
                f'<li>{when(v["at"])}<p dir="auto">{esc(v["text"])}</p></li>' for v in history) + '</ol>')
        if uid:
            if owner == uid and time.time() - post["since"] < d.WINDOW:
                out += disclosure(t("Edit within ten minutes"), send("edit", t("Send edit"),
                                  text_box(t("Edit message"), post["text"]), post=n, version=len(history)))
            if open_thread:
                check = '<label><input type="checkbox" name="quote" value="yes">' + t("Quote this message") + '</label>'
                out += disclosure(t("Reply to %s") % esc(name), send("reply", t("Send for review"),
                                  check + text_box(t("Your reply")) + mention, post=n, version=len(history)))
            if uid != owner:
                out += f'<a href="/account/report/?post=discussion-{n}">' + t("Report this message") + '</a>'
            if heading == 3 and author and kind == "question" and not marked:
                out += send("answer", t("Mark as answer"), post=n)
        return out + '</article>'

    for n, owner, name, test, raw, state, outcome, reason, followed, answer, count, marked, _ in roots[:d.PAGE]:
        post = json.loads(raw)
        opened = state == "accepted"
        body += '<section><strong>' + t(post["kind"].capitalize()) + " · " + t("Open" if opened else "Resolved") + '</strong>'
        if sp:
            row = by_anchor.get(post["anchor"])
            if row and identity.digest(row["text"]) == post["digest"]:
                if not anchor:
                    body += ' · ' + link(esc(store.plain(row["text"])[:75]), at=post["anchor"])
            else:
                body += " · " + t("The paragraph changed.")
        body += message(n, owner, name, test, post, 2, opened)
        if not opened:
            body += f'<p><strong>{t(outcome)}</strong> · <bdi>{esc(reason)}</bdi></p>'
        if not thread:
            body += link(t("Read thread") + " · " + t("Replies") + f" ({count})", thread=n)
            if marked:
                body += " · " + link(t("Marked answer"), thread=n, focus=answer)
        else:
            if uid and (followed or features.enabled(store.cfg, "notifications")):
                body += (send("unfollow", t("Unfollow thread"), post=n) if followed else
                         send("follow", t("Follow thread"), post=n))
            if author:
                body += (disclosure(t("Resolve thread"), send("resolve", t("Resolve thread"),
                         select(t, t("Outcome"), "outcome", [(v, v) for v in d.OUTCOMES]) +
                         text_box(t("Public reason"), name="reason", limit=300), post=n))
                         if opened else send("reopen", t("Reopen thread"), post=n))
            body += '<h2>' + t("Replies") + f' ({count})</h2>'
            for num, writer, pen, test, raw, target, original in replies[:d.REPLIES]:
                reply = json.loads(raw)
                quote = '<p>' + t("In reply to") + " "
                if original:
                    prior = json.loads(original)
                    quote += link(esc(prior["text"][:48]), thread=n, focus=target) + "</p>"
                    if "quote_version" in reply:
                        quote += '<blockquote dir="auto">' + esc(
                            (prior.get("history", []) + [prior])[reply["quote_version"]]["text"]) + '</blockquote>'
                else:
                    quote += t("a removed message") + '</p>'
                body += message(num, writer, pen, test, reply, 3, opened, quote, num == answer)
        body += '</section>'
    more = len(replies) > d.REPLIES if thread else len(roots) > d.PAGE
    context = dict(thread=thread) if thread else dict(context, sort=sort)
    if page > 1:
        body += link(t("Previous page"), page=page-1, **context)
    if more:
        body += link(t("Next page"), page=page+1, **context)
    return t("Discussion"), body
