"""Numbered, server-rendered paper proposals. AI draft, not reviewed by a person."""
import difflib
import hmac
from html import escape
import json
import re
from urllib.parse import parse_qs

import accounts
import contributions
import advice
import auth
import copy_publication
import features
import identity
import marks
import proposals
import proposal_checks
import plain_texts
import review
import release_status


ROUTE = re.compile(r"/(en|fa)/(?:papers/([a-z0-9][a-z0-9-]*)|texts)/changes/([1-9][0-9]{0,9})/")
TABS = ("changes", "discussion", "checks", "rounds")


def published(store, paper, change, threads):
    """FP-07 may clear one explicit revision. Never infer consent from a pen name,
    a previous pass, membership, or the existence of a public paper.
    """
    if (not features.enabled(store.cfg, "public_copies") or change["status"] == "held"
            or change.get("test_account") or change.get("test")):
        return False
    copy = proposals.load(store.review_dir).get(change.get("copy"), {})
    if copy.get("edition"):
        # The admitted member ticket lives in intake, separate from the
        # working copy's private change pointer. Require the exact branch too.
        edition = copy["edition"]
        if (edition.get("proposal") != change["id"] or edition.get("proposal_title") != change.get("title")
                or copy.get("branch") != change.get("branch") or not any(
                key == change["copy"] for key, _ in copy_publication.visible(store, paper, False))):
            return False
    elif copy.get("change") != change["id"]:
        return False
    if not (copy.get("visibility") == "public" and copy.get("uid") == change["uid"]
            and copy.get("root") == paper["label"]
            and copy.get("public_head") and copy["public_head"] == change.get("head")):
        return False
    if change["status"] == "withdrawn":
        return True
    # Public text is limited to the cleared snapshot. No private discussion,
    # earlier submissions, review reasons, paths, links or editor identifiers.
    try:
        for value in [change["title"], change["author"]] + [
                row[k] for row in proposals.parts(threads, change) for k in ("old_plain", "new_plain")]:
            identity.public(value, 20000)
            if re.search(r"\b[xcs][0-9a-f]{6}\b", value, re.I):
                return False
    except identity.Refused:
        return False
    return True


def access(store, user, slug, number, error):
    missing = error(404, "Not found")
    if not features.enabled(store.cfg, "proposal_pages"):
        raise missing
    papers = [sp for sp in store.review_papers.values() if sp["slug"] == slug]
    if len(papers) != 1:
        raise missing
    paper = papers[0]
    label, doc = paper["label"], paper["doc"]
    if (label in store.private | store.blind or paper.get("wlf_text")
            or proposals.forbidden(label, doc, slug, store.projects.get(label), store.roots[label] / doc)):
        raise missing
    fid = label + "/" + doc
    person = features.identity(user)
    member = (person.id and person.id != "local" and not person.ai
              and not auth.expired(user)
              and not any(user.get(k) for k in ("local", "sandbox", "guest", "revoked", "disabled"))
              and person.role(label) in ("author", "reviewer")
              and store.can_open(user, label) and not store.hidden_for(user, label, doc))
    account = (isinstance(user, auth.PersonSession) and not auth.expired(user)
               and label in dict(contributions.papers(store, user)))
    if not member and (paper.get("kind") == "plain" or not (account or features.enabled(store.cfg, "public_copies"))):
        raise missing
    with review._LOCK:
        threads = store.threads.load(fid)
    found = [t for t in threads.values() if t["kind"] == "change" and t.get("number") == number]
    if len(found) != 1:
        raise missing
    change = found[0]
    own = (member or account) and change["uid"] == person.id
    if own and not member:
        # A copy-only member may read just their own admitted change.
        with accounts.connect() as db:
            if db.execute("""SELECT 1 FROM intake WHERE ticket=? AND project=? AND uid=?
                          AND kind='proposal' AND state='accepted'""", (change["id"], label, person.id)).fetchone():
                return fid, threads, change, "contributor"
    if change["status"] == "held" and not own:
        raise missing
    if not member and not published(store, paper, change, threads):
        raise missing
    role = ("sender" if own else person.role(label)) if member else "public"
    return fid, threads, change, role


def discussion_open(store, user, fid, threads, change):
    label = fid.partition("/")[0]
    return (features.enabled(store.cfg, "proposal_comments") and isinstance(user, auth.PersonSession)
            and change["status"] != "withdrawn" and not auth.expired(user)
            and label in dict(contributions.papers(store, user))
            and published(store, store.review_papers[label], change, threads))


def comment(store, user, fid, threads, change, data, error):
    if not discussion_open(store, user, fid, threads, change):
        raise error(404, "Discussion unavailable")
    expected = stamp(store, user, fid, change, proposals.parts(threads, change))
    if not hmac.compare_digest(expected.encode(), data.get("revision", "").encode()):
        raise error(409, "Reload the proposal.")
    text = data.get("text", "").strip()
    if not 1 <= len(text) <= 2000 or not store.privacy_ready() or store.privacy_warn(text):
        raise error(400, "Check your comment and remove private details.")
    payload = dict(author=user["name"], text=text, time=review.now(), change=change["id"],
                   number=change["number"], head=change["head"])
    with accounts.connect(write=True) as db:
        contributions.admit(db, user, fid.partition("/")[0], "proposal-comment", payload, error)


def stamp(store, user, fid, change, parts):
    # Bind the form to this person and the exact submission and decision state.
    data = [user["id"], fid, change["id"], change["status"], change.get("head"), change.get("sent"),
            [(p["id"], p["status"]) for p in parts]]
    return hmac.digest(store.secret.encode(), json.dumps(data).encode(), "sha256").hex()


def act(store, user, fid, threads, change, role, data, error, require_decider):
    if data.get("action") == "comment":
        return comment(store, user, fid, threads, change, data, error)
    if role == "contributor":
        raise error(403, "Unavailable")
    if role != "public" and data.get("action") in ("ask", "right", "needs"):
        expected = stamp(store, user, fid, change, proposals.parts(threads, change))
        if not hmac.compare_digest(expected.encode(), data.get("revision", "").encode()):
            raise error(409, "Reload the proposal.")
        store.scoped_user(user, fid.partition("/")[0])
        return advice.act(store, user, fid, change, role, data, error, require_decider)
    if not features.enabled(store.cfg, "proposal_rounds") or role == "public":
        raise error(404, "Not found")
    rows = proposals.parts(threads, change)
    if change["status"] not in ("open", "returned", "held") or any(
            row["status"] in ("accepted", "rejected", "partial") for row in rows):
        raise error(409, "A decision has already been made.")
    action = data.get("action")
    store.scoped_user(user, fid.partition("/")[0])
    _, _, path = store.resolve(fid, user)
    if action == "return" and role == "author":
        require_decider(user, fid)
        if change["status"] != "open":
            raise error(409, "Reload the proposal.")
        reason = proposals.one_line(data.get("reason"), 300)
        if not any(c.isalnum() for c in reason):
            raise error(400, "Say what needs to change.")
        if not store.privacy_ready() or store.privacy_warn(reason):
            raise error(422, "Check the reason for private details.")
    elif action != "withdraw" or role != "sender":
        raise error(403, "Unavailable")
    if not hmac.compare_digest(stamp(store, user, fid, change, rows).encode(), data.get("revision", "").encode()):
        raise error(409, "Reload the proposal.")
    name = store.nm(user, fid)
    now = review.now()
    # Only remove the original private marks. Never rewrite a changed paragraph.
    before = store.document(fid, path)
    for row in rows:
        if row["status"] == "open" and proposals.mark_of(before, row["id"]) != row.get("mark"):
            raise error(409, "The paper changed. Review it again.")
    after = proposals.unmark(before, {r["id"] for r in rows})
    if marks.clean(before) != marks.clean(after):
        raise error(409, "The paper changed. Review it again.")

    def update(th):
        t = th[change["id"]]
        for sid in t["suggestions"]:
            row = th[sid]
            if action == "withdraw":
                th[sid] = dict(id=sid, kind="suggestion", status="withdrawn", created=row["created"],
                               author=row["author"], uid=row["uid"], messages=[], change=t["id"])
            elif row["status"] == "open":
                row["status"] = "returned"
        if action == "return":
            t["status"] = "returned"
            t["submissions"][-1]["returned"] = dict(at=now, by=name, reason=reason)
        else:
            stub = {k: t[k] for k in ("id", "kind", "number", "uid", "author", "created", "copy", "head") if k in t}
            stub["sent_at"] = t.get("sent_at", t["created"])
            th[t["id"]] = dict(stub, status="withdrawn", withdrawn=now, summary="", messages=[],
                               claims=[], affects=[], suggestions=[], submissions=[])

    if before != after:
        store.write_document(fid, path, before, after)
    try:
        store.threads.update(fid, update, name, f"{name}: {action} proposal {change['number']}")
    except Exception:
        if before != after:
            store.write_document(fid, path, after, before)
        raise


def editor_url(handler, path):
    """Keep dynamic pages under the editor mount, separate from static paper history."""
    return ("/edit" if handler.prefix() == "/edit" else "") + path


def handle(handler, store, match, user, error, require_decider):
    lang, slug, number = match.groups()
    if slug is None:
        if lang != "fa":
            raise error(404, "Not found")
        slug = plain_texts.SLUG
    elif slug == plain_texts.SLUG:
        raise error(404, "Not found")
    post = handler.command == "POST"
    if post:
        if handler.headers.get("Origin") != "https://" + handler.headers.get("Host", ""):
            raise error(403, "Bad origin")
        if (handler.headers.get_content_type() != "application/x-www-form-urlencoded"
                or handler.headers.get("Transfer-Encoding") or len(handler.headers.get_all("Content-Length", [])) != 1):
            raise error(400, "Check the form.")
        try:
            size = int(handler.headers["Content-Length"])
            if not 0 < size <= 8192:
                raise error(413, "Check the form.")
            raw = handler.rfile.read(size)
            if len(raw) != size:
                raise ValueError
            fields = parse_qs(raw.decode(), max_num_fields=3,
                              keep_blank_values=True, strict_parsing=True, errors="strict")
            if any(len(v) != 1 for v in fields.values()):
                raise ValueError
        except ValueError:
            raise error(400, "Check the form.")
        data = {k: v[0] for k, v in fields.items()}
    with store.lock:
        fid, threads, change, role = access(store, user, slug, int(number), error)
        if post:
            act(store, user, fid, threads, change, role, data, error, require_decider)
    if post:
        suffix = "?tab=discussion" if data.get("action") == "comment" else ""
        return handler.send(303, b"", "text/plain", [("Location", editor_url(handler, match[0]) + suffix)])
    tab = parse_qs(handler.path.partition("?")[2]).get("tab", ["changes"])[0]
    if tab not in TABS:
        raise error(404, "Not found")
    body = render(store, user, lang, slug, fid, threads, change, role, tab)
    return handler.send(200, body.encode(), "text/html; charset=utf-8", [
        ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'")])


def diff(before, after):
    split = lambda s: re.findall(r"\s+|\S+", s)
    left, right = split(before), split(after)
    out = []
    for op, i, j, a, b in difflib.SequenceMatcher(None, left, right).get_opcodes():
        old, new = escape("".join(left[i:j])), escape("".join(right[a:b]))
        if op == "equal":
            out.append(old)
        else:
            if old:
                out.append(f"<del>{old}</del>")
            if new:
                out.append(f"<ins>{new}</ins>")
    return '<p dir="auto" class="diff">' + "".join(out) + "</p>"


STYLE = """
*{box-sizing:border-box;min-width:0}body{margin:auto;max-width:70rem;padding:14px;padding:clamp(14px,4vw,48px);
font:1rem/1.6 system-ui,sans-serif;color:#1b303a;background:#fafbf9;overflow-wrap:anywhere}
a{color:#145c63;text-underline-offset:.2em}h1{font-size:clamp(1.6rem,4vw,2.4rem);line-height:1.3;margin:.4em 0}
h2{font-size:1.1rem;margin:0}aside h2{color:#245e61}small,time{color:#526367}
nav{display:flex;flex-wrap:wrap;gap:0 .5em;border-block-end:1px solid #becdce;margin-block:1.3em}
summary{cursor:pointer;min-height:44px;font-weight:bold}
a,button{display:inline-flex;align-items:center;min-height:44px;max-width:100%}
nav a{padding:0 .4em;text-decoration:none}a[aria-current]{font-weight:bold;border-block-end:3px solid}
section{display:grid;grid-template-columns:minmax(0,1fr) minmax(15rem,30%);gap:1.2em}
article,aside,form{padding:1em;border:1px solid #cedad9;border-radius:12px;background:white;margin-block-end:1em}
aside{align-self:start}ol{padding-inline-start:1.3em}li{margin-block:.75em}
strong{background:#e5f1ee;padding:.25em .6em;border-radius:1em;color:#185451}
pre{white-space:pre-wrap;overflow-wrap:anywhere;overflow:auto;max-width:100%;text-align:left}
.diff{font:1.15rem/1.8 Georgia,serif;white-space:pre-wrap}
del{color:#882e1f;background:#ffe8e5}ins{background:#dff4e9;color:#125b40}
textarea,button{font:inherit;border:1px solid #246065;border-radius:8px;padding:.5em .8em;max-width:100%}
textarea{display:block;width:100%;margin-block:.75em}button{background:#175c60;color:white;cursor:pointer}
main :focus-visible{outline:3px solid #145c63;outline-offset:3px}
@media(prefers-color-scheme:dark){
 body{background:#14171a;color:#e8e6e1;color-scheme:dark}
 article,aside,form{background:#1b1f23;border-color:#626970}
 a,aside h2{color:#92d8d2}small,time{color:#b4c3c6}
 strong{background:#204440;color:#bef5ed}
 del{background:#502b28;color:#ffd2cd}ins{background:#163e30;color:#b9f4d0}
 textarea{color:#e8e6e1;background:#14171a}
 textarea,button{border-color:#92d8d2}
 main :focus-visible{outline-color:#92d8d2}
}
@media(max-width:700px){a,button,summary{min-width:44px}section{display:block}nav{gap:0 .25em}}
"""


def heading(lang, slug, change, state, accepted, count, tabs, tab, *, code=False, results=None, paragraph_count=None):
    fa = lang == "fa"
    def t(en, persian=None):
        return persian if fa and persian else en

    def num(value):
        return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")) if fa else str(value)

    words = {
        "held": t("Waiting for a first look", "در انتظار نگاه نخست"),
        "open": t("Sent, waiting" if code else "Waiting for the author to review your proposal", "فرستاده شد؛ در انتظار"),
        "returned": t("Returned to you", "به شما برگردانده شد"),
        "withdrawn": t("Taken back", "پس گرفته شد"),
        "partial": t("Accepted in part", "بخشی از آن پذیرفته شد"),
        "accepted": t("Accepted", "پذیرفته شد"),
        "declined": t("Not accepted", "پذیرفته نشد"),
        "changes": t("What changed", "چه تغییر کرد"),
        "discussion": t("Discussion", "گفت‌وگو"),
        "checks": t("Checks", "بررسی‌ها"),
        "rounds": t("Rounds", "دورها"),
    }
    status = words[state]
    if state == "partial":
        status += f' · {num(accepted)} {t("of", "از")} {num(count)}'
    number = change["number"]
    label = t("Proposal ", "پیشنهاد ") + num(number)
    back = f"/{lang}/contribute/tasks/" if code else f"/{lang}/papers/{slug}/"
    kind = t("Platform", "سکو") if code else t("Paper", "مقاله")
    unit = t("Files", "پرونده‌ها") if code else t("Paragraphs", "بندها")
    direction = t("ltr", "rtl")
    back_link = ('<a href="/edit/?lang=fa&amp;paper=farsi-texts">متن‌های سادهٔ فارسی</a>'
                 if slug == plain_texts.SLUG else f'<a href="{back}">{kind}</a>')
    page = f"""<!doctype html><html lang="{lang}" dir="{direction}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{label} · OSOS</title>
<style>{STYLE}</style><main>{back_link}
"""
    if state == "withdrawn":
        return page + f"<h1>{label} · {status}</h1></main></html>", tab, t, num, words
    page += f"<p>{label} · <strong>{status}</strong></p>"
    if tab not in tabs:
        tab = "changes"
    page += f"""<h1 dir="auto">{escape(change["title"])}</h1>
<p>{t("Test account") + " · " if change.get("test_account") else ""}<bdi>{escape(change["author"])}</bdi> · {unit} {num(count if paragraph_count is None else paragraph_count)}
 · <time>{num(change['sent_at'][:10])}</time></p>"""
    if lang == "en":
        page += "<small>" + t("In software, this proposal is called pull request #%s.") % number + "</small>"
    else:
        page += f"""<small>{t("In software terms", "در زبان نرم‌افزار")} · <bdi dir="ltr">pull request #{number}</bdi></small>"""
    if change.get("ai"):
        page += "<p>" + t("An AI helped write this", "هوش مصنوعی در نوشتن این متن کمک کرد") + "</p>"
    if results:
        words["checks"] += " " + num(sum(bool(v) for v in results.values())) + "/" + num(len(results))
    elif not code:
        words["checks"] += " · " + (t("Unavailable") if results is None else t("Pending"))
    if tabs:
        page += f'<nav aria-label="{label}">'
    for key in tabs:
        active = ' aria-current="page"' if key == tab else ""
        extra = " " + num(change["sent"]) if key == "rounds" else ""
        prefix = f"lang={lang}&amp;" if code else ""
        page += f'<a href="?{prefix}tab={key}"{active}>{words[key]}{extra}</a>'
    page += ("</nav>" if tabs else "") + "<section><div>"
    return page, tab, t, num, words


def private_credit(threads, change, user, t):
    """Derive the sender's receipt from current decisions, including undo."""
    if not contributions.member(user) or change.get("uid") != user["id"]:
        return ""
    edits = [row for row in proposals.parts(threads, change)
             if row.get("account_credit") and row.get("uid") == user["id"]
             and row["status"] in ("accepted", "partial")]
    if not edits:
        return ""
    names = ", ".join(dict.fromkeys(row["author"] for row in edits))
    return (t("Thank you for improving the paper.") + " " + t("Accepted edits credited to %s.") % names + " " +
            t("Your credit will appear when we next publish updated profiles on the site."))


def render(store, user, lang, slug, fid, threads, change, role, tab):
    state, accepted, count = proposals.outcome(threads, change)
    public = role == "public"
    rows = proposals.parts(threads, change)
    rounds = features.enabled(store.cfg, "proposal_rounds")
    discussion = discussion_open(store, user, fid, threads, change)
    private = role not in ("public", "contributor")
    tabs = tuple(key for key in TABS if key in ("changes", "checks")
                 or key == "discussion" and (discussion or rounds and private)
                 or key == "rounds" and rounds and not public)
    results = None
    if role in ("sender", "author") and features.enabled(store.cfg, "proposal_checks"):
        results = proposal_checks.submitted(store, fid, change, rows)
    page, tab, t, num, words = heading(lang, slug, change, state, accepted, count, tabs, tab, results=results, paragraph_count=len(rows))
    if state == "withdrawn":
        return page

    if public and lang == "en" and features.enabled(store.cfg, "moderation"):
        edition = proposals.load(store.review_dir).get(change.get("copy"), {}).get("edition")
        if edition:
            page += (f'<a href="/account/report/?copy={escape(slug)}&amp;type=copy&amp;handle={escape(edition["handle"])}">'
                     + t("Report this contribution") + "</a>")
    if role in ("sender", "contributor") and (credit := private_credit(threads, change, user, t)):
        page += '<p dir="auto">' + escape(credit) + '</p>'
    status = words[state]
    if state == "partial":
        status += f' · {num(accepted)} {t("of", "از")} {num(count)}'
    steps, events = [], []
    for sub in change["submissions"][-1:] if public else change["submissions"]:
        what = words["held"] if state == "held" else t("Sent", "فرستاده شد")
        if not public:
            what = t("Round ", "دور ") + num(sub["n"]) + " · " + what
        steps.append((sub["at"], what))
        if not public and sub.get("reply"):
            events.append((sub["at"], change["author"], sub["reply"]))
        if not public and (request := sub.get("returned")):
            steps.append((request["at"], t("Asked for changes", "درخواست تغییر")))
            events.append((request["at"], request["by"], request["reason"]))
    if state in ("declined", "accepted", "partial"):
        steps.append((max(r["closed"] for r in rows), status))
    if not public and (sp := release_status.paper(store, fid)):
        for item in release_status.listing(sp, threads):
            if item["number"] != change["number"]:
                continue
            version = item["version"]
            result = (f'<a href="/en/papers/{slug}/versions/#v{version}">' +
                      t("Released in version ") + num(version) + "</a>"
                      if version else t("Accepted, not yet released"))
            steps.append(("", t("Paragraph", "بند") + " " + num(item["paragraph"]) + " · " + result))
    elif not features.enabled(store.cfg, "release_status") and type(change.get("released_version")) is int and accepted:
        version = change["released_version"]
        label = t("In the paper since version ", "از نگارش ") + num(version)
        if version > 0 and slug != plain_texts.SLUG:
            label = f'<a href="/en/papers/{slug}/versions/#v{version}">{label}</a>'
        steps.append(("", label))

    def card(n, old, new, result=""):
        return (f'<article><h2>{t("Paragraph", "بند")} {num(n)}</h2>'
                + diff(old, new) + result + "</article>")

    if tab == "changes":
        if not public:
            if state == "returned":
                page += '<article dir="auto">' + escape(events[-1][2]) + '</article>'
            if reply := change["submissions"][-1].get("reply"):
                page += '<article dir="auto">' + escape(reply) + '</article>'
            page += '<p dir="auto">' + escape(change["summary"]) + '</p>'
        for row in rows:
            result = ""
            if row["status"] == "partial":
                result = words["partial"]
                if not public:
                    for part in row["sentences"]:
                        result += '<div>' + words[part["state"]] + diff(part["before"], part["after"]) + '</div>'
                    result += '<p dir="auto">' + escape(row["reason"]) + '</p>'
            elif row["status"] in ("accepted", "rejected"):
                result = words["accepted" if row["status"] == "accepted" else "declined"]
                if not public:
                    result += ' · ' + escape(row["closed_by"]) + '<p dir="auto">' + escape(row.get("reason", "")) + "</p>"
            if not public and row.get("links_before") != row.get("links_after"):
                result += diff(" ".join(row["links_before"]), " ".join(row["links_after"]))
            page += card(row["para"], row["old_plain"], row["new_plain"], result)
    elif tab == "rounds":
        for sub, changes in reversed(list(proposals.rounds(threads, change))):
            expanded = " open" if sub["n"] == change["sent"] else ""
            page += f'<details{expanded}><summary>{t("Round", "دور")} {num(sub["n"])} · {num(sub["at"][:10])}</summary>'
            if not public and (request := sub.get("returned")):
                page += '<p dir="auto">' + escape(request["reason"]) + '</p>'
            if not public and sub.get("reply"):
                page += '<p dir="auto">' + escape(sub["reply"]) + '</p>'
            page += "".join(card(*change_row) for change_row in changes) or t("No wording changed.", "واژه‌ها تغییر نکردند.")
            page += "</details>"
    elif tab == "discussion":
        if private:
            events.extend((at, "", what) for at, what in steps)
            for thread in [change, *rows]:
                events.extend((m["t"], m["who"], m["text"]) for m in thread.get("messages", []))
        if discussion:
            with accounts.connect() as db:
                posts = db.execute("""SELECT state,payload,ticket,uid FROM intake WHERE project=? AND kind='proposal-comment'
                    AND (state='accepted' OR (state='held' AND uid=?))
                    AND json_extract(payload,'$.change')=? AND json_extract(payload,'$.head')=?""",
                    (fid.partition("/")[0], user["id"], change["id"], change["head"])).fetchall()
            for visibility, raw, ticket, uid in posts:
                post = json.loads(raw)
                who = post["author"] + (" · " + t("Waiting for a first look") if visibility == "held" else "")
                report = (ticket if lang == "en" and visibility == "accepted" and uid != user["id"]
                          and features.enabled(store.cfg, "moderation") else "")
                events.append((post["time"], who, post["text"], report))
            page += (f'<form method="post"><input type="hidden" name="revision" value="{stamp(store, user, fid, change, rows)}">'
                     f'<label>{t("Comment for signed-in members")}<textarea dir="auto" name="text" required maxlength="2000"></textarea></label>'
                     f'<button name="action" value="comment">{t("Send comment")}</button></form>')
        for at, who, text, *report in sorted(events):
            page += f'<article><time>{num(at[:10])}</time> <bdi>{escape(who)}</bdi><p dir="auto">{escape(text)}</p>'
            if report and report[0]:
                page += f'<a href="/account/report/?post={escape(report[0])}">' + t("Report this") + "</a>"
            page += "</article>"
    elif results:
        page += "<ul>"
        version = store.review_papers[fid.partition("/")[0]].get("released_version")
        for line in proposal_checks.lines(results, lang, version):
            mark = (t("Unavailable") if line.get("unavailable") else
                    t("Pass", "تأیید") if line["passed"] else t("Failed", "نیاز به بررسی"))
            page += f'<li data-check="{line["check"]}"><b>{mark}</b> · {escape(line["text"])}'
            if (line["check"] == "version" and not line["passed"] and role == "sender"
                    and features.enabled(store.cfg, "copy_updates") and type(version) is int):
                copy = proposals.load(store.review_dir).get(change.get("copy"), {})
                if (copy.get("uid") == user["id"] and copy.get("branch") == change.get("branch")
                        and copy.get("slug") == slug and type(copy.get("base_version")) is int
                        and 0 < copy["base_version"] < version):
                    page += f' <a href="/edit/?lang={lang}&amp;update=1#copy={slug}">{t("Update my copy")}</a>'
            page += "</li>"
        page += "</ul>"
    elif results is not None:
        page += "<p>" + t("Checks are running. Reload this page for results.") + "</p>"
    else:
        page += "<p>" + t("Checks are unavailable here. You have nothing to do.", "نتیجهٔ بررسی‌ها در دسترس نیست.") + "</p>"
    if role == "author" and state == "open":
        page += f'<a href="/edit/?lang={lang}#review={slug}">{t("Review in editor", "بررسی در ویرایشگر")}</a>'
    if role in ("sender", "contributor") and state in ("declined", "partial") and lang == "en" and contributions.member(user):
        info = store.copy_info(user, slug)
        if (info and info["copy"] and info["copy"] == change.get("copy")
                and store.copies.get(info["copy"], {}).get("branch") == change.get("branch")):
            page += "<p>" + t("Your edits stay in your copy. To try again, revise the declined wording and send a new proposal. Unchanged declined edits are left out.") + "</p>"
            page += f'<a href="/edit/?lang={lang}#copy={slug}">{t("Revise my copy")}</a>'
    if role in ("sender", "contributor") and state == "returned":
        if lang == "en" and rounds:
            page += "<p>" + t("Revise your copy or reply to the author, then send the next round from your copy.") + "</p>"
        page += f'<a href="/edit/?lang={lang}#copy={slug}">{t("Go to my copy", "رفتن به نسخه‌ام")}</a>'
    if (rounds and ((role == "author" and state == "open") or
                    (role == "sender" and state in ("held", "open", "returned")))
            and not any(r["status"] in ("accepted", "rejected", "partial") for r in rows)):
        returning = role == "author"
        action = "return" if returning else "withdraw"
        button = (t("Ask for changes", "درخواست تغییر") if returning
                  else t("Take this proposal back", "پس‌گرفتن این پیشنهاد"))
        page += f'<form method="post"><input type="hidden" name="revision" value="{stamp(store, user, fid, change, rows)}">'
        if not returning:
            page += '<p>' + t("Take it back before the first paragraph decision. Your copy and published versions stay unchanged. Deleting your account does not withdraw this proposal.") + '</p>'
        if returning:
            page += f'<label>{t("What needs to change?", "چه چیزی باید تغییر کند؟")}<textarea dir="auto" name="reason" required maxlength="300"></textarea></label>'
        page += f'<button name="action" value="{action}">{button}</button></form>'
    page += f'</div><aside><h2>{t("Where it stands", "وضعیت")}</h2><ol>'
    for at, what in steps:
        page += f'<li>{what} <time>{num(at[:10])}</time></li>'
    page += "</ol>"
    if private and advice.enabled(store, fid):
        page += advice.panel(store, user, fid, change, role, stamp(store, user, fid, change, rows), t)
    page += "<h2>" + t("Who decides", "چه کسی تصمیم می‌گیرد") + "</h2><p>"
    page += t("The paper’s author decides. Only a separate release makes a change public.",
              "نگه‌دار متن تصمیم می‌گیرد. تغییر تنها پس از انتشار نگارش تازه عمومی می‌شود.")
    return page + "</p></aside></section></main></html>"


def render_code(lang, row, tab, result=None):
    """Use the same status, heading, tabs and layout for the private Code lane."""
    n = row['number']
    current = row['round']
    state = result['state'] if result else ('returned' if row.get('returned') else 'open')
    count = len(set(re.findall(r'^diff --git a/(\S+)', row.get('new', ''), re.M)))
    change = dict(number=n, sent=current, title=row['title'], author=row['credit'], sent_at=row['time'])
    page, tab, t, num, words = heading(lang, '', change, state, 0, count, TABS if not result else (), tab, code=True)
    label = t('Round ', 'دور ')
    if result:
        page += '<p dir="auto">' + escape(result['outcome'].get('note', '')) + '</p>'
    else:
        def files(diff):
            blocks = re.split(r'(?m)(?=^diff --git )', diff)
            return ''.join(f'<article><h2 dir="ltr">{escape(block.split(" ")[2][2:])}</h2>'
                           f'<pre dir="ltr">{escape(block)}</pre></article>' for block in blocks if block)

        if tab == 'changes':
            if row.get('returned'):
                page += '<article dir="auto">' + escape(row['returned']) + '</article>'
            page += '<p dir="auto">' + escape(row['text']) + '</p>' + files(row['new'])
            page += f'<a href="?lang={lang}&amp;download=1">' + t('Download as a patch', 'دریافت پچ') + '</a>'
        elif tab == 'checks':
            page += '<ul>'
            for check in [t('Applied in an isolated copy', 'در نسخهٔ جداگانه اعمال شد'),
                          t('Offline tests passed', 'آزمون‌های آفلاین موفق بود') if row['tests']
                          else t('Offline tests failed', 'آزمون‌های آفلاین ناموفق بود'),
                          t('Privacy scan passed', 'بررسی حریم خصوصی موفق بود'),
                          t('Pen name only', 'فقط نام مستعار') + ' · ' + escape(row['author']) + ' · 00:00 UTC',
                          t('Farsi wording needs human review', 'متن فارسی نیاز به بررسی انسانی دارد')]:
                page += '<li>' + check + '</li>'
            page += '</ul>'
        else:
            for item in reversed([*row['history'], row]):
                page += f'<article><h2>{label}{num(item["round"])} · {num(item["time"])}</h2>'
                page += '<p dir="auto">' + escape(item['text']) + '</p>'
                if item.get('returned'):
                    page += '<p dir="auto">' + escape(item['returned']) + '</p>'
                if tab == 'rounds':
                    page += files(item['new'])
                page += '</article>'
    page += '</div><aside><h2>' + t('Where it stands', 'وضعیت') + '</h2><ol>'
    page += ''.join(f'<li>{label}{num(i)}</li>' for i in range(1, current+1))
    page += '<li>' + words[state] + '</li>'
    if state == 'accepted' and result['outcome'].get('ref'):
        page += '<li>' + t('Live in a release', 'منتشر شد') + '</li>'
    page += '</ol><h2>' + t('Who decides', 'چه کسی تصمیم می‌گیرد') + '</h2><p>'
    page += t('The person responsible for the code decides. Only the owner can publish the change.',
              'نگه‌دارندهٔ کد تصمیم می‌گیرد. تنها مالک تغییر را منتشر می‌کند.')
    return page + '</p></aside></section></main></html>'
