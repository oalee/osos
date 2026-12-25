"""Numbered, server-rendered paper proposals. AI draft, not reviewed by a person."""
from editor_brand import brand
import difflib
import hmac
from html import escape
import json
import re
from typing import NamedTuple
from urllib.parse import parse_qs

import decision as decisions_ui
import accounts
import contributions
import advice
import auth
import copy_publication
import features
import identity
import marks
import paper_tasks
import proposals
import wlf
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


class Reader(NamedTuple):
    paper: dict
    fid: str
    person: features.Identity
    member: bool
    account: bool


def signup_for_copy(store, paper):
    return (features.enabled(store.cfg, "open_copies") and identity.signup_mode(store.cfg) == "open"
            and paper["label"] in dict(contributions.spaces(store)))


def paper_reader(store, user, slug, error, *, listing=False):
    """Resolve the same paper and current grant for the list and each page."""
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
    if not member:
        if paper.get("kind") == "plain":
            raise missing
        # The sign-up link can accompany an empty index even when no numbered
        # page is public. It grants no access to the manuscript or proposals.
        if not (account or features.enabled(store.cfg, "public_copies")
                or listing and user is None and signup_for_copy(store, paper)):
            raise missing
    return Reader(paper, fid, person, bool(member), account)


def reader_role(store, reader, threads, change):
    """None means that even the existence of this proposal is private."""
    paper, _, person, member, account = reader
    label = paper["label"]
    own = (member or account) and change["uid"] == person.id
    if own and not member:
        # A copy-only member may read just their own admitted change.
        with accounts.connect() as db:
            if db.execute("""SELECT 1 FROM intake WHERE ticket=? AND project=? AND uid=?
                          AND kind='proposal' AND state='accepted'""", (change["id"], label, person.id)).fetchone():
                return "contributor"
    if change["status"] == "held" and not own:
        return None
    if not member and not published(store, paper, change, threads):
        return None
    return ("sender" if own else person.role(label)) if member else "public"


def access(store, user, slug, number, error):
    reader = paper_reader(store, user, slug, error)
    with review._LOCK:
        threads = store.threads.load(reader.fid)
    found = [t for t in threads.values() if t["kind"] == "change" and t.get("number") == number]
    if len(found) != 1 or not (role := reader_role(store, reader, threads, found[0])):
        raise error(404, "Not found")
    return reader.fid, threads, found[0], role


def linked_item(store, user, fid, change, role, error):
    # A numbered page alone grants no access to the private paper list.
    if (role in ("author", "sender", "reviewer") and change.get("fixes")
            and change["status"] != "withdrawn" and features.enabled(store.cfg, "issue_lists")
            and features.enabled(store.cfg, "proposal_links")):
        try:
            scoped = store.scoped_user(user.copy(), fid.partition("/")[0])
            return paper_tasks.linked_item(store, scoped, fid, change["fixes"], error)
        except error as exc:
            if exc.code not in (403, 404):
                raise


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


def decline_stamp(store, fid, change, rows):
    # A previous explanation must disappear if a decision is undone and made again.
    data = [fid, change["id"], change.get("head"), [(r["id"], r.get("closed")) for r in rows]]
    return hmac.digest(store.secret.encode(), json.dumps(data).encode(), "sha256").hex()


def public_reason(store, paper, change, threads):
    """An author writes a public explanation separately. Never fall back to reviewer notes."""
    note = change.get("public_decline") or {}
    text = note.get("reason", "")
    fid = paper["label"] + "/" + paper["doc"]
    if (not text or not change.get("head") or proposals.outcome(threads, change)[0] != "declined"
            or note.get("revision") != decline_stamp(store, fid, change, proposals.parts(threads, change))
            or not published(store, paper, change, threads)
            or not store.privacy_ready() or store.privacy_warn(text)):
        return ""
    from say import record_pages
    return text if record_pages.safe(text) and len(text) <= 300 else ""


def public_declines(store, lang, error):
    """Render only currently readable proposals. No private data enters a static release."""
    if not all(features.enabled(store.cfg, key) for key in ("public_copies", "proposal_pages")):
        return []
    from collections import Counter
    import dead_end_proposals as dead
    result = []
    with store.lock:
        for label, paper in store.review_papers.items():
            slug = paper["slug"]
            project = store.projects.get(label, slug)
            if (project not in dead.projects() or not dead.project_join.allowed_project(store, project)
                    or paper.get("kind") != "paper"):
                continue
            try:
                reader = paper_reader(store, None, slug, error)
            except error:
                continue
            threads = store.threads.load(reader.fid)
            numbers = Counter(t.get("number") for t in threads.values() if t.get("kind") == "change")
            for item in threads.values():
                if item.get("kind") != "change" or not item.get("public_decline"):
                    continue
                number = item.get("number")
                if type(number) is not int or not 1 <= number <= 9999999999 or numbers[number] != 1:
                    continue
                if reason := public_reason(store, paper, item, threads):
                    day = max(r["closed"] for r in proposals.parts(threads, item))[:10]
                    row = dict(tried=item["title"], reason=reason, who=item["author"], date=day,
                               evidence=[f"/edit/{lang}/papers/{slug}/changes/{number}/"],
                               ai_draft=item.get("made_by") == "ai")
                    title = dead.records.title(project, dead.projects()[project], lang)
                    result.append(dict(project=project, html=dead.records.article(project, title, row, lang, decline=True)))
    return result


def explain_decline(store, user, fid, threads, change, role, data, error, require_decider):
    require_decider(user, fid)
    paper = store.review_papers[fid.partition("/")[0]]
    if (role != "author" or user["id"] == change["uid"] or features.identity(user).test
            or proposals.outcome(threads, change)[0] != "declined"
            or not published(store, paper, change, threads)):
        raise error(403, "Unavailable")
    rows = proposals.parts(threads, change)
    revision = decline_stamp(store, fid, change, rows)
    expected = stamp(store, user, fid, change, rows) + revision
    if not hmac.compare_digest(expected.encode(), data.get("revision", "").encode()):
        raise error(409, "Reload the proposal.")
    from say import record_pages
    text = data.get("reason", "").strip()
    if (not 1 <= len(text) <= 300 or not record_pages.safe(text) or not any(c.isalnum() for c in text)
            or not store.privacy_ready() or store.privacy_warn(text)):
        raise error(422, "Check the public reason.")

    def update(th):
        current = th[change["id"]]
        if (current.get("public_decline", {}).get("revision") == revision or
                decline_stamp(store, fid, current, proposals.parts(th, current)) != revision):
            raise error(409, "Reload the proposal.")
        current["public_decline"] = dict(reason=text, revision=revision)

    store.threads.update(fid, update, store.nm(user, fid), "Explain a public decline")


def scheduled_decision(store, fid, change, rows):
    # The inbox imports the proposal routes during server startup.
    import decisions
    return decisions.proposal_scheduled(store, fid, change, rows)


def act(store, user, fid, threads, change, role, data, error, require_decider, *, english=True):
    if data.get("action") == "explain-decline":
        return explain_decline(store, user, fid, threads, change, role, data, error, require_decider)
    if data.get("action") == "comment":
        return comment(store, user, fid, threads, change, data, error)
    if note := advice.NOTE_ACTION.fullmatch(data.get("action", "")):
        if not english or not advice.notes_enabled(store, fid, user, change, role):
            raise error(404, "Not found")
        rows = proposals.parts(threads, change)
        expected = stamp(store, user, fid, change, rows)
        if not hmac.compare_digest(expected.encode(), data.get("revision", "").encode()):
            raise error(409, "Reload the proposal.")
        return advice.note_action(store, user, fid, rows, change, role, note, data, error)
    if role == "contributor":
        raise error(403, "Unavailable")
    if role != "public" and (data.get("action") == "ask" or data.get("action") in advice.VERDICTS):
        expected = stamp(store, user, fid, change, proposals.parts(threads, change))
        if not hmac.compare_digest(expected.encode(), data.get("revision", "").encode()):
            raise error(409, "Reload the proposal.")
        store.scoped_user(user, fid.partition("/")[0])
        return advice.act(store, user, fid, change, role, data, error, require_decider, english=english)
    if not features.enabled(store.cfg, "proposal_rounds") or role == "public":
        raise error(404, "Not found")
    rows = proposals.parts(threads, change)
    action = data.get("action", "")
    match = re.fullmatch(r"(accept|decline)-(all|[0-9]{1,6})", action)
    if match:
        require_decider(user, fid)
        if role != "author" or change["uid"] == user["id"]:
            raise error(403, "Unavailable")
        bulk = match[2] == "all"
        if (change["status"] != "open" or not rows or (not bulk and int(match[2]) >= len(rows))
                or not hmac.compare_digest(stamp(store, user, fid, change, rows).encode(),
                                            data.get("revision", "").encode())):
            raise error(409, "Reload the proposal.")
        # Never silently skip a conflict, an earlier decision or an unrelated edit.
        selected = rows if bulk else [rows[int(match[2])]]
        if bulk and any(tid not in threads for tid in change["suggestions"]):
            raise error(409, "Reload the proposal.")
        if any(row.get("change") != change["id"] or not straightforward(row) for row in selected):
            raise error(409, "Review this paragraph in the editor.")
        if scheduled_decision(store, fid, change, rows):
            raise error(409, "A decision is already scheduled.")
        store.scoped_user(user, fid.partition("/")[0])
        reason = data.get("reason", "")
        if not (bulk and match[1] == "accept") and not reason.strip():
            raise error(400, decisions_ui.SPEC["reason"])
        shown = {row["id"]: row["new_plain"] for row in selected}
        return store.change_decide(fid, user, dict(status="accepted" if match[1] == "accept" else "rejected",
                                                  tids=list(shown), shown=shown, reason=reason))
    if change["status"] not in ("open", "returned", "held") or any(
            row["status"] in ("accepted", "rejected", "partial") for row in rows):
        raise error(409, "A decision has already been made.")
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


def comparison_url(handler, store, user, slug, change):
    """The comparison route opens today's copy, which may have been replaced."""
    if not (contributions.member(user) and user["id"] == change.get("uid")
            and any(features.enabled(store.cfg, key) for key in ("open_copies", "public_copies"))):
        return None
    try:
        paper = copy_publication.space(store, slug)
        key, copy = copy_publication.mine(store, paper, user, own=False)
    except copy_publication.Refused:
        return None
    if (copy and key == change.get("copy") and change.get("branch")
            and copy.get("branch") == change["branch"] and store.can_open(user, key)
            and type(copy.get("base_version")) is int and 0 < copy["base_version"] <= paper["released_version"]):
        return editor_url(handler, f"/en/papers/{slug}/copies/make/compare/")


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
            fields = parse_qs(raw.decode(), max_num_fields=4,
                              keep_blank_values=True, strict_parsing=True, errors="strict")
            if any(len(v) != 1 for v in fields.values()):
                raise ValueError
            if len(fields) > 3 and set(fields) != {"action", "revision", "text", "wording"}:
                raise ValueError
        except ValueError:
            raise error(400, "Check the form.")
        data = {k: v[0] for k, v in fields.items()}
    if lang == "en" and getattr(store, "latex", None):
        import latex_propose
        for label in store.latex:
            if latex_propose.slug(store, label) == slug and latex_propose.available(store, label):
                return latex_propose.handle(handler, store, label, int(number), user, data if post else None,
                                            error, require_decider)
    with store.lock:
        fid, threads, change, role = access(store, user, slug, int(number), error)
        item = None
        compare = None
        if not post and lang == "en" and role in ("sender", "contributor") and change["status"] != "withdrawn":
            compare = comparison_url(handler, store, user, slug, change)
        if post:
            if lang != "en" and data.get("action") in ("accept-all", "decline-all", "comment-only"):
                raise error(404, "Not found")
            if lang == "en" and role == "author" and data.get("action") == "return":
                # The scheduler calls act directly when delivering its own return.
                if scheduled_decision(store, fid, change, proposals.parts(threads, change)):
                    raise error(409, "A decision is already scheduled.")
            act(store, user, fid, threads, change, role, data, error, require_decider, english=lang == "en")
        elif lang == "en":
            item = linked_item(store, user, fid, change, role, error)
    if post:
        suffix = "?tab=discussion" if data.get("action") == "comment" else ""
        if note := advice.NOTE_ACTION.fullmatch(data.get("action", "")):
            if note[1] == "use":
                return handler.send(303, b"", "text/plain", [("Location", f"/edit/?lang=en#copy={slug}")])
            suffix = "?tab=changes"
        return handler.send(303, b"", "text/plain", [("Location", editor_url(handler, match[0]) + suffix)])
    default = "overview" if lang == "en" else "changes"
    tab = parse_qs(handler.path.partition("?")[2]).get("tab", [default])[0]
    if tab not in TABS and tab != default:
        raise error(404, "Not found")
    body = render(store, user, lang, slug, fid, threads, change, role, tab, linked=item, compare=compare)
    return handler.send(200, body.encode(), "text/html; charset=utf-8", [
        ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'")])


def explanation(reason):
    if not reason:
        return ""
    return '<p><b>Why the proposer made this change</b><br><bdi>' + escape(reason) + '</bdi></p>'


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
textarea,select,button{font:inherit;border:1px solid #246065;border-radius:8px;padding:.5em .8em;max-width:100%}
textarea,select{min-height:44px;display:block;width:100%;margin-block:.75em}button{background:#175c60;color:white;cursor:pointer}
main :focus-visible{outline:3px solid #145c63;outline-offset:3px}
@media(prefers-color-scheme:dark){
 body{background:#14171a;color:#e8e6e1;color-scheme:dark}
 article,aside,form{background:#1b1f23;border-color:#626970}
 a,aside h2{color:#92d8d2}small,time{color:#b4c3c6}
 strong{background:#204440;color:#bef5ed}
 del{background:#502b28;color:#ffd2cd}ins{background:#163e30;color:#b9f4d0}
 textarea,select{color:#e8e6e1;background:#14171a}
 textarea,select,button{border-color:#92d8d2}
 main :focus-visible{outline-color:#92d8d2}
}
@media(max-width:700px){a,button,summary{min-width:44px}section{display:block}nav{gap:0 .25em}}
"""

OVERVIEW_STYLE = """
.opening,.decision{padding:1em;border:1px solid #799d9d;border-radius:12px;margin-block:1em}
.opening p,.decision p{margin-block:.5em}
.timeline{list-style:none;border-inline-start:2px solid #799d9d;margin-inline-start:.6em}
.timeline li{position:relative}
.timeline li:before{content:"";position:absolute;inset-inline-start:-1.65em;top:.55em;
width:.6em;height:.6em;border-radius:50%;background:#568786}
.timeline p{margin-block:.3em}
.paragraph-note{border-inline-start:3px solid #799d9d;padding-inline-start:1em;margin-block:1em}
.paragraph-note p{white-space:pre-wrap;margin-block:.4em}
.paragraph-note form{padding:0;border:0;margin-block:.5em}
.verdict{display:inline-block;margin-block:.4em}
.earlier{color:#526367}
.earlier .verdict{background:transparent;border:1px solid;color:inherit}
@media(prefers-color-scheme:dark){.earlier{color:#b4c3c6}}
aside ul{padding-inline-start:1.2em}
aside form{border:0;padding:0;margin-block:.6em}
.decision form{margin:0;padding:0;border:0;background:transparent}
.actions{display:flex;flex-wrap:wrap;gap:.6em}
.actions button:not(.primary){background:transparent;color:inherit}
aside h2:not(:first-child){border-block-start:1px solid #799d9d;padding-block-start:.8em;margin-block-start:.8em}
"""


def status_words(t):
    return {
        "held": t(decisions_ui.SPEC["status"]["held"], "در انتظار نگاه نخست"),
        "open": t(decisions_ui.SPEC["status"]["open"], "فرستاده شد؛ در انتظار"),
        "returned": t(decisions_ui.SPEC["status"]["returned"], "به شما برگردانده شد"),
        "withdrawn": t(decisions_ui.SPEC["status"]["withdrawn"], "پس گرفته شد"),
        "partial": t(decisions_ui.SPEC["status"]["partial"], "بخشی از آن پذیرفته شد"),
        "accepted": t(decisions_ui.SPEC["status"]["accepted"], "پذیرفته شد"),
        "declined": t(decisions_ui.SPEC["status"]["declined"], "پذیرفته نشد"),
        "changes": t("What changed", "چه تغییر کرد"),
        "discussion": t("Discussion", "گفت‌وگو"),
        "checks": t("Checks", "بررسی‌ها"),
        "rounds": t("Rounds", "دورها"),
    }


def change_kind(change):
    """One explicit send-form choice. Never guess from claims or free text."""
    for choice in change.get("affects", []):
        if choice in proposals.AFFECTS:
            return choice
    return "wording" if change.get("wording_only") is True else ""


def kind_tag(kind):
    return (f'<small class="proposal-kind" style="border:1px solid currentColor;border-radius:1em;'
            f'padding:.1em .6em">{escape(kind)}</small>') if kind else ""


def heading(lang, slug, change, state, accepted, count, tabs, tab, *, code=False, results=None, paragraph_count=None, public=False, back_url=None):
    fa = lang == "fa"
    def t(en, persian=None):
        return persian if fa and persian else en

    def num(value):
        return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")) if fa else str(value)

    words = status_words(t)
    if "overview" in tabs:
        words["overview"] = "Overview"
    status = words[state]
    if state == "partial":
        status += f' · {num(accepted)} {t("of", "از")} {num(count)}'
    number = change["number"]
    label = t("Proposal ", "پیشنهاد ") + num(number)
    back = f"/{lang}/contribute/tasks/" if code else wlf.reader(slug).replace("/en/", f"/{lang}/")
    if back_url:
        back = escape(back_url)
    kind = t("Platform", "سکو") if code else t("Paper", "مقاله")
    unit = t("Files", "پرونده‌ها") if code else t("Paragraphs", "بندها")
    direction = t("ltr", "rtl")
    back_link = ('<a href="/edit/?lang=fa&amp;paper=farsi-texts">متن‌های سادهٔ فارسی</a>'
                 if slug == plain_texts.SLUG else f'<a href="{back}">{kind}</a>')
    extra_style = ("figure{margin:1em 0}figure a{display:block;cursor:zoom-in}figure img{display:block;width:100%;border:1px solid #cedad9}"
                   ".diff{font:0.94rem/1.6 ui-monospace,monospace}del+ins{margin-left:.3em}.actions button{background:#175c60;color:white}"
                   if back_url else "")
    page = f"""<!doctype html><html lang="{lang}" dir="{direction}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{label} · {escape(t(brand.EN, brand.FA))}</title>
<style>{STYLE}{OVERVIEW_STYLE if "overview" in tabs else ""}{extra_style}</style><main>{back_link}
"""
    if state == "withdrawn":
        return page + f"<h1>{label} · {status}</h1></main></html>", tab, t, num, words
    page += f"<p>{label} · <strong>{status}</strong></p>"
    if tab not in tabs:
        tab = "changes"
    tag = kind_tag(change_kind(change)) if not (fa or code or public) else ""
    page += f"""<h1 dir="auto">{escape(change["title"])}</h1>{tag}
<p>{t("Test account") + " · " if change.get("test_account") else ""}<bdi>{escape(change["author"])}</bdi> · {unit} {num(count if paragraph_count is None else paragraph_count)}
 · <time>{num(change['sent_at'][:10])}</time></p>"""
    if change.get("ai"):
        page += "<p>" + t("An AI helped write this", "هوش مصنوعی در نوشتن این متن کمک کرد") + "</p>"
    if results:
        words["checks"] += " " + num(sum(bool(v) for v in results.values())) + "/" + num(len(results))
    elif not code:
        words["checks"] += " · " + (t("Unavailable") if results is None else t("Pending"))
    if tabs:
        page += f'<nav aria-label="{label}">'
    for key in tabs:
        if key == "checks" and lang == "en" and not code and not results:
            continue
        active = ' aria-current="page"' if key == tab else ""
        extra = " " + num(change["sent"]) if key == "rounds" else ""
        if key == "changes" and "overview" in tabs:
            extra = " " + num(paragraph_count)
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


def straightforward(row):
    # Conflicts and special edits require the editor's additional context.
    return (row["status"] == "open" and row.get("mark") is not None
            and not any(row.get(k) for k in ("unplaced", "conflict", "beside", "restore", "ai_location", "solo")))


class Event(NamedTuple):
    at: str
    who: str
    text: str
    report: str = ""
    paragraph: tuple[int, int] | None = None
    decision: str = ""
    verdict: str = ""
    earlier: bool = False


def paragraph_ref(row):
    # A revision can reuse a paragraph number while keeping another earlier edit.
    sent, para = row.get("sent_n"), row.get("para")
    if type(sent) is int and type(para) is int and sent > 0 and para > 0:
        return sent, para


def discussion_events(change, rows, words, english, *, private=True, threads=None):
    """Derive decisions from the current edits so undo and replacement leave no stale events."""
    for message in change.get("messages", []) if private else ():
        yield Event(message["t"], message["who"], message["text"])
    outcomes = {"accepted": "accepted", "rejected": "declined", "partial": "partial"}
    for row in rows:
        ref = paragraph_ref(row) if english else None
        # Fetch current messages, so replies and withdrawals follow the editor.
        if private and threads:
            for tid in row.get("editor_threads", []):
                thread = threads.get(tid, {})
                if thread.get("kind") == "comment" and thread.get("status") in ("open", "resolved"):
                    for message in thread["messages"]:
                        yield Event(message["t"], message["who"], message["text"], paragraph=ref)
        for message in row.get("messages", []) if private else ():
            yield Event(message["t"], message["who"], message["text"], paragraph=ref)
        if english and (decision := outcomes.get(row["status"])) and row.get("closed"):
            # The copy-only receipt for a sentence split omits the decider's name.
            by = row.get("closed_by", "") if private or decision != "partial" else ""
            yield Event(row["closed"], by, row.get("reason", ""),
                        paragraph=ref, decision=words[decision])


def opening_post(change, addresses):
    """Use the submitted statements, never the accumulated claim records or live copy."""
    latest = change["submissions"][-1]
    post = ('<div class="opening"><h2>What changed and why does it help?</h2>'
            f'<p dir="auto">{escape(change["summary"])}</p>')
    if latest.get("wording_only"):
        post += '<p>Only wording, no new claim.</p>'
    elif latest.get("claims"):
        post += '<h2>Claims this touches</h2><ul>'
        post += "".join(f'<li dir="auto">{escape(text)}</li>' for text in latest["claims"])
        post += '</ul>'
    return post + addresses + '</div>'


def checks_summary(results):
    if not results:
        return "Checks pending"
    passed = sum(bool(value) for value in results.values())
    mark = "✓ " if passed == len(results) else ""
    return f"{mark}Checks: {passed} of {len(results)}"


def decision_box(rows, reviews, results, base, version, revision, scheduled, *, latex=False):
    """Only the deciding author receives a form revision. Reviews are advisory."""
    box = '<div class="decision"><h2>Ready to decide?</h2>'
    if reviews is not None:
        right, needs = advice.counts(reviews)
        box += (f'<p>✓ {right} {"review says" if right == 1 else "reviews say"} Looks right · '
                f'✗ {needs} {"says" if needs == 1 else "say"} Needs changes</p>')
    if results is not None:
        box += f'<p>{checks_summary(results)}</p>'
    if base and type(version) is int and version >= base:
        if base == version:
            box += f'<p>✓ Up to date with version {version}</p>'
        else:
            box += f'<p>The paper changed since version {base}. The proposer can update the copy.</p>'
    elif not latex:
        box += '<p>Version comparison unavailable</p>'
    if scheduled:
        return box + '<p>A decision is already scheduled.</p></div>'
    if not revision:
        return box + '<p>The paper’s author decides.</p></div>'

    count = len(rows)
    remaining = sum(row["status"] == "open" for row in rows)
    available = remaining if latex else sum(straightforward(row) for row in rows)
    scope = f'{remaining} paragraph{"s" if remaining != 1 else ""}'
    whole = remaining == count
    bulk = available == count
    choices = decisions_ui.SPEC["choices"]
    # A separate GET works without script and never puts a reason or revision in the URL.
    if available:
        box += '<form id="choose-paragraphs" method="get"></form>'
    if whole:
        reason_for = "request changes or decline" if bulk else "request changes"
        box += (f'<form method="post"><input type="hidden" name="revision" value="{revision}">'
                f'<p id="scope">Give a reason to {reason_for}. This applies to {scope}.</p>'
                + decisions_ui.reason(str, 300))
    else:
        box += f'<p id="scope">Review the remaining {scope} individually.</p>'
    box += '<div class="actions">'
    if bulk:
        label = f'all {scope}' if count > 1 else scope
        box += f'<button class="primary" name="action" value="accept-all" formnovalidate>{choices["accept"]} {label}</button>'
    if available:
        box += (f'<button form="choose-paragraphs" name="tab" value="changes" aria-describedby="scope">'
                f'{choices["accept"]} some…</button>')
    if whole:
        box += f'<button name="action" value="return" aria-describedby="scope">{choices["return"]}</button>'
    if bulk:
        box += f'<button name="action" value="decline-all" aria-describedby="scope">{choices["decline"]} with a reason</button>'
    box += '</div>' + ('</form>' if whole else '')
    if available < remaining:
        box += '<p>Some paragraphs need review in the editor.</p>'
    return box + '</div>'


def render(store, user, lang, slug, fid, threads, change, role, tab, *, linked=None, compare=None):
    state, accepted, count = proposals.outcome(threads, change)
    public = role == "public"
    rows = proposals.parts(threads, change)
    rounds = features.enabled(store.cfg, "proposal_rounds")
    discussion = discussion_open(store, user, fid, threads, change)
    private = role not in ("public", "contributor")
    if lang == "en":
        tabs = ("overview", "changes") + (("rounds",) if rounds and not public else ()) + ("checks",)
        if tab == "discussion":  # Preserve older links and comment redirects.
            tab = "overview"
    else:
        tabs = tuple(key for key in TABS if key in ("changes", "checks")
                     or key == "discussion" and (discussion or rounds and private)
                     or key == "rounds" and rounds and not public)
    results = None
    if state != "withdrawn" and role in ("sender", "author") and features.enabled(store.cfg, "proposal_checks"):
        if lang == "en":
            checked = list(proposal_checks.by_round(store, fid, threads, change,
                                                    history=rounds and tab == "checks"))
            results = checked[0].results if checked else {}
        else:
            results = proposal_checks.submitted(store, fid, change, rows)
    page, tab, t, num, words = heading(lang, slug, change, state, accepted, count, tabs, tab,
                                      results=results, paragraph_count=len(rows), public=public)
    if state == "withdrawn":
        return page

    def base_version(sub):
        # A link to a release is reserved for edits confirmed to be in it.
        version = sub.get("base_version")
        if type(version) is int and version > 0:
            return version

    if public and lang == "en" and features.enabled(store.cfg, "moderation"):
        edition = proposals.load(store.review_dir).get(change.get("copy"), {}).get("edition")
        if edition:
            page += (f'<a href="/account/report/?copy={escape(slug)}&amp;type=copy&amp;handle={escape(edition["handle"])}">'
                     + t("Report this contribution") + "</a>")
    overview = tab == "overview"
    addresses = ""
    if private and linked:
        state_label = "Open" if linked["state"] == "open" else "Resolved"
        addresses = (f'<h2>Addresses</h2><p>{escape(linked["kind"].capitalize())} · {state_label}</p>'
                     f'<p dir="auto">{escape(linked["text"])}</p>'
                     f'<a href="/edit/?lang=en#paper={slug}&amp;fixes={change["number"]}">Open in the paper list</a>')
    if overview and not public:
        page += opening_post(change, addresses)
    if role in ("sender", "contributor") and (credit := private_credit(threads, change, user, t)):
        page += '<p dir="auto">' + escape(credit) + '</p>'
    status = words[state]
    if state == "partial":
        status += f' · {num(accepted)} {t("of", "از")} {num(count)}'
    steps, events = [], []
    reviewers = private and advice.enabled(store, fid)
    show_advice = overview and reviewers and rounds
    notes = lang == "en" and advice.notes_enabled(store, fid, user, change, role)
    annotate = notes and tab == "changes" and advice.can_note(store, fid, user, change, role)
    note_form = (f'<form method="post"><input type="hidden" name="revision" '
                 f'value="{stamp(store, user, fid, change, rows)}">') if notes else ""

    def step(at, label):
        steps.append((at, label))
        if (overview and at) or (private and tab == "discussion"):
            events.append(Event(at, "", label))

    for sub in change["submissions"][-1:] if public else change["submissions"]:
        what = words["held"] if state == "held" else t("Sent", "فرستاده شد")
        if not public:
            what = t("Round ", "دور ") + num(sub["n"]) + " · " + what
        step(sub["at"], what)
        if not public and sub.get("reply"):
            events.append(Event(sub["at"], change["author"], sub["reply"]))
        if show_advice:
            for answer in advice.round_answers(change, sub):
                label = t("Round ") + num(sub["n"]) + " · " + advice.answer_label(answer["answer"], t)
                events.append(Event(answer["answered"], answer["name"], answer.get("summary", ""),
                                    verdict=label, earlier=sub["n"] != change["sent"]))
        if not public and (request := sub.get("returned")):
            step(request["at"], t("Asked for changes", "درخواست تغییر"))
            events.append(Event(request["at"], request["by"], request["reason"]))
    if overview and not rounds:
        # Keep the current receipt, without exposing earlier requests or private threads.
        events = []
    elif (overview and not public) or (private and tab == "discussion"):
        linked_threads = threads if private and features.enabled(store.cfg, "proposal_links") else None
        events.extend(discussion_events(change, rows, words, lang == "en",
                                        private=private, threads=linked_threads))
    if state == "declined" and features.enabled(store.cfg, "public_copies"):
        paper = store.review_papers[fid.partition("/")[0]]
        if reason := public_reason(store, paper, change, threads):
            page += '<p>' + t("Public reason", "دلیل عمومی") + ' · <bdi>' + escape(reason) + '</bdi></p>'
        elif (role == "author" and lang == "en" and not features.identity(user).test
              and change.get("public_decline", {}).get("revision") != decline_stamp(store, fid, change, rows)
              and published(store, paper, change, threads)):
            revision = stamp(store, user, fid, change, rows) + decline_stamp(store, fid, change, rows)
            page += (f'<form method="post"><input type="hidden" name="revision" value="{revision}">'
                     '<label>Explain the decision in the public record. Review notes stay private.'
                     '<textarea name="reason" required maxlength="300" dir="auto"></textarea></label>'
                     '<button name="action" value="explain-decline">Publish reason</button></form>')
    if state in ("declined", "accepted", "partial"):
        step(max(r["closed"] for r in rows), status)
    edition = None
    if lang == "en" and features.enabled(store.cfg, "paper_release") and accepted:
        import paper_release
        paper = store.review_papers[fid.partition("/")[0]]
        edition = paper_release.since(paper_release.credit_map(store, paper), change, rows)
        if edition:
            page += f'<p><bdi>{escape(change["author"])}</bdi> · in the paper since version {edition}</p>'
        if role == "author" and paper_release.eligible(store, paper):
            page += f'<a href="/edit/en/papers/{slug}/release/">Review the next edition</a>'
    if not edition and not public and (sp := release_status.paper(store, fid)):
        for item in release_status.listing(sp, threads):
            if item["number"] != change["number"]:
                continue
            version = item["version"]
            result = (f'<a href="/en/papers/{slug}/versions/#v{version}">' +
                      t("Released in version ") + num(version) + "</a>"
                      if version else t("Accepted, not yet released"))
            step("", t("Paragraph", "بند") + " " + num(item["paragraph"]) + " · " + result)
    elif not features.enabled(store.cfg, "release_status") and type(change.get("released_version")) is int and accepted:
        version = change["released_version"]
        label = t("In the paper since version ", "از نگارش ") + num(version)
        if version > 0 and slug != plain_texts.SLUG:
            label = f'<a href="/en/papers/{slug}/versions/#v{version}">{label}</a>'
        step("", label)

    def card(n, old, new, result="", *, row=None):
        why = explanation(row.get("proposer_reason")) if row and lang == "en" and not public else ""
        anchor = ""
        if row and not public and lang == "en" and tab != "rounds" and (ref := paragraph_ref(row)):
            sent, para = ref
            anchor = f' id="round-{sent}-paragraph-{para}" tabindex="-1"'
        return (f'<article><h2{anchor}>{t("Paragraph", "بند")} {num(n)}</h2>'
                + diff(old, new) + why + result + "</article>")

    def paragraph_note(sub, index, note, row=None):
        number = sub["n"]
        earlier = number != change["sent"]
        css = " earlier" if earlier else ""
        key = f"{number}-{index}"
        html = (f'<div class="paragraph-note{css}" id="note-{key}">'
                f'<bdi>{escape(note["author"])}</bdi> · on round {number}')
        if earlier and row is None:
            html += f'<p dir="auto"><q>{escape(note["quote"])}</q></p>'
        html += f'<p dir="auto">{escape(note["text"])}</p>'
        if note.get("wording"):
            html += f'<b>Suggested wording</b><p dir="auto">{escape(note["wording"])}</p>'
        if note["state"] == "resolved":
            html += "<strong>Settled</strong>"
        elif tab == "changes":
            if row and advice.can_use(change, role, row, note, number):
                html += (note_form + '<p>This saves the paragraph in your copy only. '
                         'Send your copy again to start the next round.</p>'
                         f'<button name="action" value="use-{key}">Use this wording</button></form>')
            if advice.can_settle(role, user, note):
                html += note_form + f'<button name="action" value="settle-{key}">Mark settled</button></form>'
        return html + "</div>"

    def row_notes(sub, row):
        return "".join(paragraph_note(sub, i, note, row)
                       for i, note in enumerate(sub.get("paragraph_comments", []))
                       if note["paragraph"] == row["id"])

    can_decide = rounds and role == "author" and state == "open"
    scheduled = False
    if lang == "en" and can_decide:
        scheduled = scheduled_decision(store, fid, change, rows)
        can_decide = not scheduled
    can_return = can_decide and all(r["status"] == "open" for r in rows)

    def decision_form(values, context=""):
        revision = stamp(store, user, fid, change, rows)
        def wrap(fields, save):
            return (f'<form method="post"><input type="hidden" name="revision" value="{revision}">'
                    f'{fields}<button type="submit">{save}</button></form>')
        hint = '<p>' + t(decisions_ui.SPEC["round"]) + '</p>' if "return" in values else ""
        return decisions_ui.form(t, wrap, hint, name="action", limit=300, values=values, context=context)

    def conversation():
        html = ""
        comment_form = ""
        if discussion:
            with accounts.connect() as db:
                posts = db.execute("""SELECT state,payload,ticket,uid FROM intake WHERE project=? AND kind='proposal-comment'
                    AND (state='accepted' OR (state='held' AND uid=?))
                    AND json_extract(payload,'$.change')=? AND json_extract(payload,'$.head')=?""",
                    (fid.partition("/")[0], user["id"], change["id"], change["head"])).fetchall()
            for visibility, raw, ticket, uid in posts:
                post = json.loads(raw)
                who = post["author"] + (" · " + words["held"] if visibility == "held" else "")
                report = (ticket if lang == "en" and visibility == "accepted" and uid != user["id"]
                          and features.enabled(store.cfg, "moderation") else "")
                events.append(Event(post["time"], who, post["text"], report))
            comment_form = (f'<form method="post"><input type="hidden" name="revision" value="{stamp(store, user, fid, change, rows)}">'
                     f'<label>{t("Comment for signed-in members")}<textarea dir="auto" name="text" required maxlength="2000"></textarea></label>'
                     f'<button name="action" value="comment">{t("Send comment")}</button></form>')
        if overview:
            html += '<h2>' + words["discussion"] + '</h2><ol class="timeline">'
        else:
            html += comment_form
        # Preserve round order for events recorded in the same second.
        for event in sorted(events, key=lambda event: event.at):
            if overview:
                html += "<li>"
                if not event.who and not event.paragraph and not event.decision:
                    html += f'<time>{escape(event.at[:10])}</time> · {escape(event.text)}</li>'
                    continue
            html += f'<article><time>{num(event.at[:10])}</time> <bdi>{escape(event.who)}</bdi>'
            if event.paragraph:
                sent, para = event.paragraph
                html += (f'<div><a href="?tab=changes#round-{sent}-paragraph-{para}">'
                         f'Round {sent} · Paragraph {para}</a></div>')
            if event.decision:
                html += '<b>' + escape(event.decision) + '</b>'
            if event.verdict:
                css = ' class="earlier"' if event.earlier else ''
                html += f'<div{css}><strong class="verdict">{escape(event.verdict)}</strong></div>'
            if event.text:
                html += f'<p dir="auto">{escape(event.text)}</p>'
            if event.report:
                html += f'<a href="/account/report/?post={escape(event.report)}">' + t("Report this") + "</a>"
            html += "</article>"
            if overview:
                html += "</li>"
        if overview:
            # Release records have no timestamp. Keep them last, with the verified link.
            html += "".join(f"<li>{label}</li>" for at, label in steps if not at)
            html += "</ol>" + comment_form
        return html

    inline = False
    if tab == "changes" or overview:
        if not public and (not overview or not rounds):
            if state == "returned":
                page += '<article dir="auto">' + escape(change["submissions"][-1]["returned"]["reason"]) + '</article>'
            if reply := change["submissions"][-1].get("reply"):
                page += '<article dir="auto">' + escape(reply) + '</article>'
            if not overview:
                page += '<p dir="auto">' + escape(change["summary"]) + '</p>'
        if overview:
            page += conversation()
            if notes and (total := sum(len(s.get("paragraph_comments", [])) for s in change["submissions"])):
                label = "paragraph note" if total == 1 else "paragraph notes"
                page += f'<a href="?tab=changes">Read {total} {label}</a>'
            page += '<details><summary>Review the proposed wording</summary>'
        for index, row in enumerate(rows):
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
            if notes and not overview:
                result += row_notes(change["submissions"][-1], row)
                if annotate and row["status"] == "open":
                    result += ('<details><summary>Add a note</summary>' + note_form
                               + '<label>Note for the proposer<textarea name="text" dir="auto" '
                               'maxlength="1000" required></textarea></label>')
                    if row["new_plain"]:
                        result += ('<label>Suggested wording (optional)<textarea name="wording" dir="auto" '
                                   'maxlength="4000" rows="4"></textarea></label>'
                                   '<p>Write the whole paragraph, including any links.</p>')
                    result += f'<button name="action" value="note-{index}">Post note</button></form></details>'
            if can_decide and lang == "en" and straightforward(row):
                values = {"accept": f"accept-{index}", "decline": f"decline-{index}"}
                if can_return:
                    values["return"] = "return"
                result += decision_form(values, t("Paragraph") + " " + num(row["para"]))
                inline = True
            page += card(row["para"], row["old_plain"], row["new_plain"], result, row=row)
        if notes and not overview:
            earlier = "".join(paragraph_note(sub, i, note) for sub in reversed(change["submissions"][:-1])
                              for i, note in enumerate(sub.get("paragraph_comments", [])))
            if earlier:
                page += "<h2>Notes on earlier rounds</h2>" + earlier
        if overview:
            page += '</details>'
    elif tab == "rounds":
        for sub, changes in reversed(list(proposals.rounds(threads, change))):
            expanded = " open" if sub["n"] == change["sent"] else ""
            page += f'<details{expanded}><summary>{t("Round", "دور")} {num(sub["n"])} · {num(sub["at"][:10])}</summary>'
            if not public and (request := sub.get("returned")):
                if lang == "en":
                    page += (f'<b>Asked for changes by <bdi>{escape(request["by"])}</bdi></b> · '
                             f'<time>{escape(request["at"][:10])}</time>')
                page += '<p dir="auto">' + escape(request["reason"]) + '</p>'
            if not public and sub.get("reply"):
                page += '<p dir="auto">' + escape(sub["reply"]) + '</p>'
            if lang == "en":
                if sub["n"] > 1:
                    previous = sub["n"] - 1
                    page += f'<details><summary>What changed since round {previous}</summary>'
                    page += "".join(card(*row) for row in changes) or "<p>No wording changed.</p>"
                    page += "</details>"
                page += "<p>Full proposal compared with the paper at submission</p>"
                if base := base_version(sub):
                    page += f"<p>Copy based on version {base}.</p>"
                page += "".join(card(row["para"], proposals.round_wording(row, False),
                                     proposals.round_wording(row, True), row_notes(sub, row) if notes else "", row=row)
                                for row in proposals.round_parts(threads, sub).values()) or t("No wording changed.")
            else:
                page += "".join(card(*change_row) for change_row in changes) or t("No wording changed.", "واژه‌ها تغییر نکردند.")
            page += "</details>"
    elif tab == "discussion":
        page += conversation()
    elif results:
        version = store.review_papers[fid.partition("/")[0]].get("released_version")

        def check_list(checks, current):
            items = "<ul>"
            for line in proposal_checks.lines(checks, lang, version):
                mark = (t("Unavailable") if line.get("unavailable") else
                        t("Pass", "تأیید") if line["passed"] else t("Failed", "نیاز به بررسی"))
                text = line["text"]
                if lang == "en" and line["check"] == "version" and not line["passed"]:
                    text = f"The current version is {version}."
                items += f'<li data-check="{line["check"]}"><b>{mark}</b> · {escape(text)}'
                if (current and line["check"] == "version" and not line["passed"] and role == "sender"
                        and features.enabled(store.cfg, "copy_updates") and type(version) is int):
                    copy = proposals.load(store.review_dir).get(change.get("copy"), {})
                    if (copy.get("uid") == user["id"] and copy.get("branch") == change.get("branch")
                            and copy.get("slug") == slug and type(copy.get("base_version")) is int
                            and 0 < copy["base_version"] < version):
                        items += f' <a href="/edit/?lang={lang}&amp;update=1#copy={slug}">{t("Update my copy")}</a>'
                items += "</li>"
            return items + "</ul>"

        if lang == "en":
            page += "<p>The privacy check must pass before sending. The other checks guide the paper’s author, who decides.</p>"
            for sub, checks, full in checked:
                current = sub["n"] == change["sent"]
                expanded = " open" if current else ""
                passed = sum(bool(v) for v in checks.values())
                page += (f'<details{expanded}><summary>Round {num(sub["n"])} · '
                         f'{passed} of {len(checks)} passed</summary>')
                if not full:
                    page += ("<p>Checked the saved changes and claims for this round. "
                             "References outside those passages may be missing.</p>")
                if type(version) is not int or version <= 0:
                    page += "<p>The current version is unavailable.</p>"
                elif "version" not in checks:
                    page += "<p>The starting version was not recorded.</p>"
                elif base := base_version(sub):
                    page += f"<p>Copy based on version {base}.</p>"
                page += check_list(checks, current) + "</details>"
        else:
            page += check_list(results, True)
    elif results is not None:
        page += "<p>" + t("Checks are running. Reload this page for results.") + "</p>"
    else:
        if lang == "en":
            page += "<h2>" + words["checks"] + "</h2>"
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
    if can_return and not inline and lang == "en" and not overview:
        page += decision_form({"return": "return"})
    if (rounds and ((lang == "fa" and role == "author" and state == "open") or
                    (role == "sender" and state in ("held", "open", "returned")))
            and not any(r["status"] in ("accepted", "rejected", "partial") for r in rows)):
        returning = role == "author"
        action = "return" if returning else "withdraw"
        button = (t(decisions_ui.SPEC["choices"]["return"], "درخواست تغییر") if returning
                  else t("Take this proposal back", "پس‌گرفتن این پیشنهاد"))
        page += f'<form method="post"><input type="hidden" name="revision" value="{stamp(store, user, fid, change, rows)}">'
        if not returning:
            page += '<p>' + t("Take it back before the first paragraph decision. Your copy and published versions stay unchanged. Deleting your account does not withdraw this proposal.") + '</p>'
        if returning:
            page += f'<label>{t(decisions_ui.SPEC["reason"], "چه چیزی باید تغییر کند؟")}<textarea dir="auto" name="reason" required maxlength="300"></textarea></label>'
        page += f'<button name="action" value="{action}">{button}</button></form>'
    if overview and state == "open":
        answers = advice.human_answers(change) if show_advice else None
        base = base_version(change["submissions"][-1]) if not public else None
        version = store.review_papers[fid.partition("/")[0]].get("released_version")
        revision = stamp(store, user, fid, change, rows) if can_decide and rows else None
        page += decision_box(rows, answers, results, base, version, revision, scheduled)

    page += '</div><aside>'
    panel = ""
    if reviewers:
        panel = advice.panel(store, user, fid, change, role, stamp(store, user, fid, change, rows), t,
                             english=lang == "en")
    if lang == "en":
        page += panel + addresses
        if results:
            page += f'<h2>Checks</h2><a href="?tab=checks">{checks_summary(results)}</a>'
    page += f'<h2>{t("Where it stands", "وضعیت")}</h2><ol>'
    for at, what in steps:
        page += f'<li>{what} <time>{num(at[:10])}</time></li>'
    page += "</ol>"
    if lang == "fa":
        page += panel
    page += "<h2>" + t("Who decides", "چه کسی تصمیم می‌گیرد") + "</h2><p>"
    page += t("The paper’s author decides. Only a separate release makes a change public.",
              "نگه‌دار متن تصمیم می‌گیرد. تغییر تنها پس از انتشار نگارش تازه عمومی می‌شود.")
    page += "</p>"
    if lang == "en" and not public and change["submissions"]:
        latest = change["submissions"][-1]
        base = base_version(latest)
        if base or compare:
            page += "<h2>The copy</h2>"
        if base:
            page += f'<p>Round {num(latest["n"])} was based on version {base}.</p>'
        if compare:
            page += (f'<a href="{escape(compare)}">Compare my copy with the original</a>'
                     '<p>The comparison includes any edits you saved after sending this proposal.</p>')
    return page + "</aside></section></main></html>"


def render_code(lang, row, tab, result=None, release=''):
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
    if state == 'accepted' and release:
        page += '<li>' + escape(release) + '</li>'
    page += '</ol><h2>' + t('Who decides', 'چه کسی تصمیم می‌گیرد') + '</h2><p>'
    page += t('The person responsible for the code decides. Only the owner can publish the change.',
              'نگه‌دارندهٔ کد تصمیم می‌گیرد. تنها مالک تغییر را منتشر می‌کند.')
    return page + '</p></aside></section></main></html>'
