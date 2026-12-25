"""Member intake. Automatic paper access never grants access to the shared editor."""
from contextlib import nullcontext
import json
import os
import secrets
import shutil
import time

import accounts
import auth
import features
import identity
import proposals
import plain_texts
import review
import wlf

DAY = 86400
NEW_DAILY = 5
COPY_LIMIT = "You can have one copy per paper. Open your copy or delete it to start again."
DAILY = 50
QUEUE = 500
SITE_SUBMISSIONS = 500
FIRST = "new contributor, first contribution"


def upgrade(db):
    import safety
    safety.upgrade(db)
    import discuss
    discuss.upgrade(db)
    # Also runs on existing platform databases. Keep sessions and grants intact.
    db.execute("""CREATE TABLE IF NOT EXISTS self_registered(
        uid TEXT PRIMARY KEY REFERENCES accounts, admitted INTEGER DEFAULT 0,
        removed INTEGER DEFAULT 0)""")
    db.execute("""CREATE TABLE IF NOT EXISTS paper_blocks(
        uid TEXT REFERENCES accounts, project TEXT, PRIMARY KEY(uid,project))""")
    db.execute("""CREATE TABLE IF NOT EXISTS moderation_log(created REAL,actor TEXT REFERENCES accounts,
        uid TEXT REFERENCES accounts,project TEXT,operation TEXT,reason TEXT)""")
    db.execute("""CREATE TABLE IF NOT EXISTS intake(
        ticket TEXT PRIMARY KEY, uid TEXT REFERENCES accounts, project TEXT NOT NULL,
        kind TEXT NOT NULL, created REAL NOT NULL, first INTEGER NOT NULL,
        state TEXT NOT NULL, payload TEXT NOT NULL, actor TEXT REFERENCES accounts,
        reason TEXT, parent TEXT, reporter TEXT REFERENCES accounts)""")
    db.execute("CREATE INDEX IF NOT EXISTS intake_author ON intake(uid,created)")
    db.execute("CREATE INDEX IF NOT EXISTS intake_queue ON intake(state,project,kind)")


def spaces(store, *, released=True):
    """Allow only explicitly open canonical manuscripts, even for privileged users."""
    for label, sp in (store.proposals or {}).get("spaces", {}).items():
        if (sp["kind"] != "paper" or (released and not sp.get("released_version"))
                or sp.get("wlf_text") or label in store.blind | store.private
                or not proposals.manuscript(sp["doc"])
                or sp["docs"] != [sp["doc"]] or sp["main"].resolve() != store.roots.get(label)
                or (sp["main"] / sp["doc"]).is_symlink()
                or proposals.forbidden(label, sp["main"], sp["main"] / sp["doc"],
                                       sp["slug"], store.projects.get(label))):
            continue
        yield label, sp


def member(user):
    return bool(user and user.get("account") and not features.identity(user).ai
                and not any(user.get(k) for k in ("revoked", "guest", "sandbox", "disabled", "local")))


def papers(store, user):
    if member(user):
        for label, sp in spaces(store):
            # A room-only grant never implicitly opens an academic manuscript.
            person = features.identity(user)
            if plain_texts.LABEL in person.roles and not person.role(label):
                continue
            if label not in user.get("blocked_papers", ()):
                yield label, sp


def copy_spaces(store, user):
    """Opening copies does not change comment access, grants or moderation."""
    for label, sp in papers(store, user):
        role = features.identity(user).role(label)
        owner = wlf.author(user) if label in wlf.SECTIONS else role == "author"
        if role == "reviewer" or (not owner and features.enabled(store.cfg, "open_copies")):
            yield label, sp


SAVE_BYTES = 512_000
DAILY_BYTES = 128 << 20
SITE_BYTES = 1 << 30
MIN_FREE = 1 << 30


def check_size(text):
    if (len(text.encode()) > SAVE_BYTES or text.count("\n") > 10000
            or sum(1 for _ in proposals.SEP.finditer(text)) >= 2000):
        raise proposals.Refused("Please shorten the manuscript.", 413)


def copy_budget(user, directory, text=None, *, transaction=None):
    """Reserve before creating a worktree or saving a changed member draft.
    The existing attempts ledger persists across restarts and discards.
    """
    if not member(user):
        raise proposals.Refused("Account unavailable.", 403)
    if text is not None:
        check_size(text)
    try:
        if shutil.disk_usage(directory).free < MIN_FREE:
            raise proposals.Refused("Storage is full. Keep a local draft.", 503)
    except OSError:
        raise proposals.Refused("Storage unavailable.", 503) from None
    with (accounts.connect(write=True) if transaction is None else nullcontext(transaction)) as db:
        uid = user["id"]
        if not identity.person(db, uid):
            raise proposals.Refused("Account unavailable.", 403)
        if text is None:
            allowed = (identity.throttle(db, "start:" + uid, 12, period=DAY)
                       and identity.throttle(db, "start:all", 250, period=DAY))
        else:
            cost = len(text.encode()) + 4096
            allowed = (identity.throttle(db, "save:" + uid, DAILY_BYTES, cost=cost, period=DAY)
                       and identity.throttle(db, "save:all", SITE_BYTES, cost=cost, period=DAY))
    if not allowed:
        raise proposals.Refused("Daily copy limit reached. Keep a local draft.", 429)


def moderators(store, user):
    """Read from the authenticated grant, never from a role in the form."""
    if not member(user) or not isinstance(user, auth.PersonSession):
        return set()
    person = features.identity(user)
    projects = {label for label, _ in papers(store, user) if person.role(label) == "author"
                and (label not in wlf.SECTIONS or wlf.author(user))}
    if person.role("*") == "author":
        projects.add("*")
    return projects


def waiting(db, scopes, *, count=False):
    if not scopes:
        return []
    q = ",".join("?" for _ in scopes)
    fields = "count(*)" if count else "ticket,handle,project,kind,first,payload,test"
    rows = db.execute(f"""SELECT {fields} FROM intake
        JOIN accounts ON accounts.id=intake.uid WHERE state='held' AND project IN ({q})
        ORDER BY intake.created,intake.rowid LIMIT 20""", tuple(scopes)).fetchall()
    return rows[0][0] if count else rows


def admit(db, user, label, kind, payload, error, *, parent=None, record_cfg=None):
    """Under BEGIN IMMEDIATE. Count across papers, including rejected and removed work."""
    uid = user["id"]
    now = time.time()
    row = db.execute("""SELECT created FROM accounts WHERE id=? AND NOT disabled
        AND NOT pending AND NOT ai AND NOT EXISTS
        (SELECT 1 FROM paper_blocks WHERE uid=id AND project=?)""", (uid, label)).fetchone()
    if not row or not member(user) or not identity.person(db, uid):
        raise error(403, "Account unavailable")
    count, approved = db.execute("""SELECT count(*) FILTER(WHERE created>?),max(state IN ('accepted','resolved'))
        FROM intake WHERE uid=? AND kind!='report'""", (now-DAY, uid)).fetchone()
    limit = NEW_DAILY if now - row[0] < 7 * DAY else DAILY
    if record_cfg is not None:
        import record_maintain
        limit, hold_record = record_maintain.intake_policy(db, record_cfg, uid, kind, error)
    elif kind == "record":
        # Admission to paper review is not an acceptance of wording.
        sent, screened, credited = db.execute("""SELECT count(*),
            max(state IN ('screened','credited')), max(state='credited')
            FROM intake WHERE uid=? AND kind='record'""", (uid,)).fetchone()
        if credited:
            limit = DAILY
        elif limit == NEW_DAILY and sent >= NEW_DAILY:
            raise error(429, f"First week limit reached. You can send {NEW_DAILY} proposals until one is accepted.")
    if count >= limit:
        raise error(429, f"Limit reached. You can send {limit} contributions in 24 hours.")
    # No bypass by racing a second message, waiting seven days or having a first one declined.
    first = not approved
    # Admission is per proposal. Only the server can attach a revision to
    # an already admitted proposal on the same private branch.
    held = first or kind.startswith("discussion") or kind in ("error", "project-start", "dead-end") or (kind == "proposal" and parent is None)
    if record_cfg is not None:
        first = held = hold_record
    elif kind == "record":
        first = held = not screened
    if held and db.execute("SELECT count(*) FROM intake WHERE state='held'").fetchone()[0] >= QUEUE:
        raise error(503, "Review inbox full. Try again later.")
    if kind == "proposal" and db.execute("""SELECT 1 FROM intake WHERE uid=? AND project=?
            AND kind='proposal' AND state='held'""", (uid, label)).fetchone():
        raise error(409, "One proposal at a time per paper. Your copy is still editable.")
    ticket = secrets.token_hex(16)
    raw = json.dumps(payload, ensure_ascii=False)
    size = len(raw.encode())
    if size > 1_000_000:
        raise error(413, "Please send a smaller change.")
    # Include admitted rounds and comments that never occupy a held slot.
    # Reserve in the same transaction as intake, across papers and accounts.
    if (not identity.throttle(db, "intake:all", SITE_SUBMISSIONS)
            or not identity.throttle(db, "intake:bytes", SITE_BYTES, period=DAY,
                                     cost=size + 4096)):
        raise error(429, "Review inbox full. Try again later.")
    state = "held" if held else "accepted"
    if kind == "error":
        state = "recorded"
    elif (kind == "record" or record_cfg is not None) and not held:
        state = "screened"
    db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload,parent)
        VALUES(?,?,?,?,?,?,?,?,?)""", (ticket, uid, label, kind, now, first, state, raw, parent))
    if record_cfg is not None and kind == "merge":
        db.execute("INSERT INTO record_requests(ticket) VALUES(?)", (ticket,))
    return ticket, held


def report(db, user, handle, reason):
    """Return no indication of whether a target exists or has already been reported."""
    if not member(user) or not 1 <= len(reason.strip()) <= 1000:
        return False
    if not identity.throttle(db, "report:" + user["id"], 3) or not identity.throttle(db, "reports", 40):
        return False
    if db.execute("SELECT count(*) FROM intake WHERE state='held'").fetchone()[0] >= QUEUE:
        return False
    db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload,reporter)
        SELECT ?,id,'*','report',?,0,'held',?,? FROM accounts
        WHERE handle=? AND NOT deleted AND id!=?""",
        (secrets.token_hex(16), time.time(), json.dumps(dict(text=reason.strip())),
         user["id"], identity.account_names.login_key(handle), user["id"]))
    return True


def check_discussion(store, db, contributor, scope, kind, payload, parent, error):
    if kind in ("comment", "reply") and not store.paragraph_comments:
        raise error(403, "Unavailable")
    if parent and not db.execute("""SELECT 1 FROM intake WHERE ticket=? AND project=?
                               AND state='accepted'""", (parent, scope)).fetchone():
        raise error(409, "Discussion unavailable")
    if kind == "proposal-comment":
        import proposal_page
        item = json.loads(payload)
        sp = store.review_papers[scope]
        fid = scope + "/" + sp["doc"]
        threads = store.threads.load(fid)
        change = threads.get(item["change"])
        if (not features.enabled(store.cfg, "proposal_pages") or not change
                or change.get("head") != item["head"] or not proposal_page.discussion_open(
                    store, auth.PersonSession(contributor), fid, threads, change)):
            raise error(409, "Discussion unavailable")


def decision(store, user, form, error, session):
    """Accept for shared review only. The existing paragraph decision still governs merging."""
    scope = form.get("project")
    op = form.get("operation")
    reason = form.get("reason", "").strip()
    if (scope not in moderators(store, user) or os.getenv("OSOS_MADE_BY", "person") != "person"
            or len(reason) > 300 or (not reason and op != "accept") or op not in ("accept", "decline", "block", "remove")):
        raise error(403, "Check your moderator access and give a reason unless accepting.")
    with store.lock, accounts.connect(write=True) as db:
        fresh = identity.person(db, user["id"])
        if (not fresh or scope not in moderators(store, auth.PersonSession(fresh))
                or not db.execute("""SELECT 1 FROM sessions JOIN accounts ON uid=id
                    WHERE digest=? AND uid=? AND expires>? AND NOT pending""",
                    (identity.digest(session), user["id"], time.time())).fetchone()):
            raise error(403, "Grant unavailable")
        # A paper grant is no authority to look up people elsewhere on the site.
        target = db.execute("""SELECT id FROM accounts WHERE handle=? AND
            (?='*' OR EXISTS (SELECT 1 FROM intake WHERE uid=accounts.id AND project=?))""",
            (form.get("handle"), scope, scope)).fetchone()
        if not target or target[0] == user["id"]:
            raise error(400, "Check the account and scope")
        uid = target[0]
        if op in ("block", "remove"):
            if features.enabled(store.cfg, "moderation") and features.enabled(store.cfg, "public_copies"):
                import copy_publication
                if any(c["uid"] == uid for label, sp in spaces(store) if scope in ("*", label)
                       for own in (False, True) for _, c in copy_publication.visible(store, sp, own, include_hidden=True)):
                    raise error(403, "Use Safety to review public copies individually.")
            if features.enabled(store.cfg, "moderation") and db.execute("""
                    SELECT 1 FROM intake WHERE uid=? AND kind IN ('comment','reply','proposal-comment','discussion','discussion-reply')
                    AND state IN ('accepted','resolved','hidden') AND (?='*' OR project=?)""",
                    (uid, scope, scope)).fetchone():
                raise error(403, "Use Safety to review published contributions individually.")
            if db.execute("""SELECT 1 FROM roles WHERE uid=? AND role IN ('author','maintainer')
                          AND (?='*' OR project IN ('*',?))""", (uid, scope, scope)).fetchone():
                raise error(403, "Review privileged grants separately")
            if op == "block":
                if scope == "*":
                    db.execute("UPDATE accounts SET disabled=1 WHERE id=?", (uid,))
                    db.execute("DELETE FROM sessions WHERE uid=?", (uid,))
                    db.execute("DELETE FROM invites WHERE uid=?", (uid,))
                else:
                    db.execute("INSERT OR IGNORE INTO paper_blocks VALUES(?,?)", (uid, scope))
            else:
                # Retire admitted, still-open suggestions as well as held submissions.
                for label, sp in spaces(store):
                    if scope not in ("*", label):
                        continue
                    tickets = {r[0] for r in db.execute("""SELECT ticket FROM intake WHERE uid=?
                        AND project=? AND kind='proposal' AND state='accepted'""", (uid, label))}
                    if tickets:
                        store.withdraw_proposals(user, label + "/" + sp["doc"], uid, tickets)
                db.execute("""UPDATE intake SET state='removed',payload='{}',actor=?,reason=?
                    WHERE uid=? AND kind!='report' AND (?='*' OR project=?)""",
                    (user["id"], reason, uid, scope, scope))
                if scope == "*":
                    db.execute("INSERT OR REPLACE INTO self_registered VALUES(?,0,1)", (uid,))
                    db.execute("UPDATE accounts SET dirty=1 WHERE id=?", (uid,))
            db.execute("INSERT INTO moderation_log VALUES(?,?,?,?,?,?)",
                       (time.time(), user["id"], uid, scope, op, reason))
            return
        row = db.execute("""SELECT kind,payload,parent FROM intake WHERE ticket=? AND uid=?
            AND project=? AND state='held'""", (form.get("ticket"), uid, scope)).fetchone()
        if not row:
            raise error(409, "Refresh the inbox")
        kind, payload, parent = row
        if op == "accept":
            contributor = identity.person(db, uid)
            import discuss
            if kind == "report" or not contributor:
                raise error(403, "Unavailable")
            if kind in discuss.KINDS:
                discuss.admit(store, db, contributor, scope, form["ticket"], kind, json.loads(payload), error)
            elif scope not in dict(papers(store, contributor)):
                raise error(403, "Unavailable")
            if features.enabled(store.cfg, "moderation") and kind in ("comment", "reply", "proposal-comment"):
                post = json.loads(payload)
                if (not store.privacy_ready() or post.get("flagged") or post.get("privacy_hit")
                        or store.privacy_warn(post["text"])):
                    raise error(403, "Safety review required.")
            if kind not in discuss.KINDS:
                check_discussion(store, db, contributor, scope, kind, payload, parent, error)
            if kind == "proposal":
                store.admit_proposal(contributor, scope, form["ticket"], json.loads(payload))
            db.execute("UPDATE self_registered SET admitted=1,removed=0 WHERE uid=?", (uid,))
        db.execute("UPDATE intake SET state=?,actor=?,reason=? WHERE ticket=?",
                   ("accepted" if op == "accept" else "declined", user["id"], reason, form["ticket"]))


def comments(store, user, label, rows, data, write, error):
    """Member discussion is separate from the pre-existing private reviewer threads."""
    with accounts.connect(write=write) as db:
        held = False
        action = data.get("action")
        if write and action in ("create", "reply"):
            body = data.get("text")
            if (not isinstance(body, str) or not 1 <= len(body.strip()) <= 4000
                    or not store.privacy_ready() or store.privacy_warn(body)):
                raise error(400, "Check your comment and remove private details.")
            payload = dict(author=user["name"], text=body.strip(), time=review.now(),
                           test_account=user["test"])
            parent = None
            if action == "create":
                row = next((p for p in rows if p["id"] == data.get("paragraph")), None)
                if not row:
                    raise error(409, "Refresh the paragraph")
                quote = data.get("quote", row["text"])
                kind = data.get("kind", "question")
                if (kind not in ("comment", "question", "claim", "error", "idea")
                        or not isinstance(quote, str) or not quote.strip()
                        or (quote not in row["text"] and quote not in store.plain(row["text"]))):
                    raise error(400, "Check the quote and comment type")
                payload.update(quote=quote, paragraph=row["id"], kind=kind)
            else:
                parent = data.get("thread")
                if not db.execute("""SELECT 1 FROM intake WHERE ticket=? AND kind='comment'
                    AND state='accepted' AND project=?""", (parent, label)).fetchone():
                    raise error(404, "Discussion unavailable")
            _, held = admit(db, user, label, "comment" if not parent else "reply",
                            payload, error, parent=parent)
        elif write:
            if action not in ("resolve", "reopen") or label not in moderators(store, user) or os.getenv("OSOS_MADE_BY", "person") != "person":
                raise error(403, "Author required")
            old, new = ("accepted", "resolved") if action == "resolve" else ("resolved", "accepted")
            if not db.execute("""UPDATE intake SET state=? WHERE ticket=? AND project=? AND kind='comment'
                              AND state=?""", (new, data.get("thread"), label, old)).rowcount:
                raise error(409, "Refresh the discussion")
        threads = {}
        for ticket, uid, state, payload, parent, name, test in db.execute("""
                SELECT ticket,uid,state,payload,parent,display_name,test
                FROM intake JOIN accounts ON uid=id
                WHERE project=? AND state IN ('accepted','resolved') AND kind IN ('comment','reply')
                ORDER BY intake.rowid""", (label,)):
            post = json.loads(payload)
            # Moderation retains the submission. Readers see the current credit.
            post.update(author=name, test_account=bool(test))
            if features.enabled(store.cfg, "moderation") and uid != user["id"]:
                post["report"] = "/account/report/?post=" + ticket
            if parent:
                if parent in threads:
                    threads[parent]["replies"].append(post)
            else:
                threads[ticket] = dict(post, id=ticket, member=True, mine=uid == user["id"],
                                       replies=[], state="resolved" if state == "resolved" else "open")
    return list(threads.values()), held
